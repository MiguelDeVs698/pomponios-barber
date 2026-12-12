from datetime import date, time, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import joinedload

from app import agenda
from app.auth import admin, current
from app.db import database, lock_agenda, now
from app.models import Block, Booking, History, Hours, Notification, Service, Settings, User
from app.notifications import whatsapp_link
from app.schemas import (
    BlockInput, BookingInput, ManualBooking, Selection, ServiceInput, ShopInput,
    Slot, Status, Transition, WeeklyHours,
)

catalog = APIRouter()
customer = APIRouter(prefix="/api")
manage = APIRouter(prefix="/api/admin", dependencies=[Depends(admin)])


def service_data(service):
    return dict(id=service.id, nome=service.name, preco=str(service.price),
                duracao=service.duration, ativo=service.active)


def save_service(row, body):
    row.name, row.price, row.duration, row.active = body.nome.strip(), body.preco, body.duracao, body.ativo


@catalog.get("/servicos")
def services(db=Depends(database, scope="function")):
    return [service_data(s) for s in db.scalars(select(Service).where(Service.active).order_by(Service.id))]


@catalog.get("/servicos/{servico_id}")
def service(servico_id: int, db=Depends(database, scope="function")):
    row = db.get(Service, servico_id)
    if not row or not row.active:
        raise HTTPException(404, "Serviço não encontrado.")
    return service_data(row)


@catalog.post("/servicos", status_code=201, dependencies=[Depends(admin)])
@manage.post("/services", status_code=201)
def add_service(body: ServiceInput, db=Depends(database, scope="function")):
    lock_agenda(db)
    row = Service()
    save_service(row, body)
    db.add(row)
    db.flush()
    return service_data(row)


@manage.get("/services")
def all_services(db=Depends(database, scope="function")):
    return [service_data(s) for s in db.scalars(select(Service).order_by(Service.id))]


@manage.put("/services/{service_id}")
def edit_service(service_id: int, body: ServiceInput, db=Depends(database, scope="function")):
    lock_agenda(db)
    row = db.get(Service, service_id)
    if not row:
        raise HTTPException(404, "Serviço não encontrado.")
    save_service(row, body)
    db.flush()
    return service_data(row)


def fields(row, *names):
    return {name: getattr(row, name) for name in names}


@customer.get("/shop")
def shop(db=Depends(database, scope="function")):
    row = db.get(Settings, 1)
    if not row:
        raise HTTPException(503, "A barbearia ainda está sendo configurada.")
    hours = db.scalars(select(Hours).order_by(Hours.day))
    return {**fields(row, "name", "contact", "instagram", "whatsapp", "logo", "gap", "step"),
            "whatsapp_link": whatsapp_link(row.whatsapp, "Olá! Gostaria de saber sobre os atendimentos."),
            "hours": [fields(h, "day", "opens", "closes", "active") for h in hours],
            "today": agenda.local_date()}


def get_booking(db, booking_id, user):
    row = db.get(Booking, booking_id)
    if not row or (not user.admin and row.user_id != user.id):
        raise HTTPException(404, "Agendamento não encontrado.")
    return row


@customer.post("/availability/{day}")
def availability(day: date, body: Selection, user=Depends(current), db=Depends(database, scope="function")):
    lock_agenda(db)
    items = agenda.selected_items(db, body.service_ids)
    return {**agenda.totals(items), "slots": agenda.available_slots(db, day, items)}


@customer.get("/bookings")
def bookings(user=Depends(current), db=Depends(database, scope="function")):
    rows = db.scalars(select(Booking).where(Booking.user_id == user.id).order_by(Booking.starts.desc()))
    return [agenda.booking_data(row) for row in rows]


@customer.post("/bookings", status_code=201)
def book(body: BookingInput, user=Depends(current), db=Depends(database, scope="function")):
    return agenda.booking_data(agenda.create_booking(db, user, body, user))


@customer.get("/bookings/{booking_id}")
def booking(booking_id: int, user=Depends(current), db=Depends(database, scope="function")):
    row = get_booking(db, booking_id, user)
    result = agenda.booking_data(row, user.admin)
    changes = db.scalars(select(History).where(History.booking_id == row.id)
                         .order_by(History.id))
    names = ("before", "after", "created_at", "actor_id") if user.admin else (
        "before", "after", "created_at")
    return {**result, "history": [fields(change, *names) for change in changes]}


@customer.patch("/bookings/{booking_id}/status")
def change_status(booking_id: int, body: Transition, user=Depends(current), db=Depends(database, scope="function")):
    row = get_booking(db, booking_id, user)
    agenda.transition(db, row, user, body.status)
    return agenda.booking_data(row, user.admin)


@customer.get("/bookings/{booking_id}/availability/{day}")
def reschedule_slots(booking_id: int, day: date, user=Depends(current), db=Depends(database, scope="function")):
    lock_agenda(db)
    row = get_booking(db, booking_id, user)
    if row.status != "confirmado" or row.starts <= now() or agenda.pending_changes(db, row.id):
        raise HTTPException(409, "Esse atendimento não pode ser reagendado agora.")
    return {**agenda.totals(row.items), "slots": agenda.available_slots(db, day, row.items)}


@customer.post("/bookings/{booking_id}/reschedule", status_code=201)
def reschedule(booking_id: int, body: Slot, user=Depends(current), db=Depends(database, scope="function")):
    row = get_booking(db, booking_id, user)
    return agenda.booking_data(agenda.create_booking(db, user, body, row.user, row))


@customer.get("/notifications")
def notifications(user=Depends(current), db=Depends(database, scope="function")):
    # Só as não lidas: marcada como lida, a notificação sai da lista, mas continua no banco.
    rows = db.scalars(select(Notification).where(Notification.user_id == user.id, ~Notification.read)
                      .order_by(Notification.id.desc()))
    return [fields(row, "id", "booking_id", "message", "created_at", "read") for row in rows]


@customer.patch("/notifications/{notification_id}", status_code=204)
def mark_read(notification_id: int, user=Depends(current), db=Depends(database, scope="function")):
    row = db.get(Notification, notification_id)
    if not row or row.user_id != user.id:
        raise HTTPException(404, "Notificação não encontrada.")
    row.read = True


@manage.get("/customers")
def customers(q: str = Query(min_length=2, max_length=100), db=Depends(database, scope="function")):
    rows = db.scalars(select(User).where(~User.admin, User.name.icontains(q, autoescape=True))
                      .order_by(User.name, User.id).limit(20))
    return [fields(row, "id", "name", "phone") for row in rows]


@manage.post("/bookings", status_code=201)
def manual_book(body: ManualBooking, actor=Depends(admin), db=Depends(database, scope="function")):
    user = db.get(User, body.customer_id)
    if not user or user.admin:
        raise HTTPException(404, "Cliente não encontrado.")
    return agenda.booking_data(agenda.create_booking(db, actor, body, user, manual=True), True)


def day_start(day):
    return agenda.local_datetime(day, time.min)


@manage.get("/bookings")
def admin_bookings(day: date | None = None, days: int = Query(14, ge=1, le=14),
                   status: Status | None = None, db=Depends(database, scope="function")):
    start = day or agenda.local_date()
    query = select(Booking).options(joinedload(Booking.user)).where(
        Booking.starts >= day_start(start), Booking.starts < day_start(start + timedelta(days=days)))
    if status:
        query = query.where(Booking.status == status)
    return [agenda.booking_data(row, True) for row in db.scalars(query.order_by(Booking.starts))]


@manage.get("/dashboard")
def dashboard(db=Depends(database, scope="function")):
    today = agenda.local_date()
    rows = list(db.scalars(select(Booking).options(joinedload(Booking.user)).where(
        (Booking.starts >= day_start(today)) | (Booking.status == "pendente")).order_by(Booking.starts)))
    current_day = [row for row in rows if row.starts.astimezone(agenda.LOCAL).date() == today]
    return dict(today=[agenda.booking_data(row, True) for row in current_day],
                upcoming=[agenda.booking_data(row, True) for row in rows
                          if row.status == "confirmado" and row.starts > now()][:10],
                pending=[agenda.booking_data(row, True) for row in rows if row.status == "pendente"],
                confirmed=sum(row.status == "confirmado" for row in current_day),
                canceled=sum(row.status == "cancelado" for row in current_day),
                completed=sum(row.status == "concluido" for row in current_day))


def future_active(db, statuses=agenda.ACTIVE):
    return list(db.scalars(select(Booking).where(Booking.status.in_(statuses),
                                                 Booking.occupied_until > now()).order_by(Booking.starts)))


def conflict(ids):
    raise HTTPException(409, "Resolva primeiro os conflitos com os agendamentos "
                        + ", ".join(f"#{i}" for i in sorted(set(ids))) + ".")


@manage.put("/hours/{day}")
def edit_hours(day: int, body: WeeklyHours, db=Depends(database, scope="function")):
    lock_agenda(db)
    row = db.get(Hours, day)
    if not row:
        raise HTTPException(404, "Dia da semana inválido.")
    affected = []
    for booking in future_active(db):
        local_day = booking.starts.astimezone(agenda.LOCAL).date()
        if local_day.weekday() == day:
            start, end = agenda.bounds(local_day, body)
            if not body.active or booking.starts < start or booking.ends > end:
                affected.append(booking.id)
    if affected:
        conflict(affected)
    for key, value in body.model_dump().items():
        setattr(row, key, value)
    return fields(row, "day", "opens", "closes", "active")


@manage.get("/blocks")
def blocks(db=Depends(database, scope="function")):
    rows = db.scalars(select(Block).where(Block.ends > now()).order_by(Block.starts))
    return [fields(row, "id", "starts", "ends", "reason") for row in rows]


@manage.post("/blocks", status_code=201)
def add_block(body: BlockInput, db=Depends(database, scope="function")):
    starts = agenda.local_datetime(body.start.day, body.start.start)
    ends = agenda.local_datetime(body.end.day, body.end.start)
    if starts >= ends or ends <= now():
        raise HTTPException(422, "Informe um intervalo válido com término futuro.")
    lock_agenda(db)
    affected = [row.id for row in future_active(db, agenda.OCCUPIED)
                if agenda.overlap(starts, ends, row.starts, row.occupied_until)]
    if affected:
        conflict(affected)
    row = Block(starts=starts, ends=ends, reason=body.reason)
    db.add(row)
    db.flush()
    return fields(row, "id", "starts", "ends", "reason")


@manage.delete("/blocks/{block_id}", status_code=204)
def remove_block(block_id: int, db=Depends(database, scope="function")):
    lock_agenda(db)
    row = db.get(Block, block_id)
    if not row:
        raise HTTPException(404, "Bloqueio não encontrado.")
    db.delete(row)


@manage.put("/shop")
def edit_shop(body: ShopInput, db=Depends(database, scope="function")):
    lock_agenda(db)
    row = db.get(Settings, 1)
    if body.gap != row.gap:
        stamp = now()
        gap = timedelta(minutes=body.gap)
        rows = list(db.scalars(select(Booking).where(
            Booking.status.in_(agenda.OCCUPIED),
            Booking.ends > stamp - timedelta(minutes=max(row.gap, body.gap)),
        ).order_by(Booking.starts)))
        blocked = db.execute(select(Block.starts, Block.ends).where(Block.ends > stamp)).all()
        affected = []
        for i, booking in enumerate(rows):
            end = booking.ends + gap
            if i + 1 < len(rows) and end > rows[i + 1].starts:
                affected.extend((booking.id, rows[i + 1].id))
            if any(agenda.overlap(booking.starts, end, a, b) for a, b in blocked):
                affected.append(booking.id)
        if affected:
            conflict(affected)
        for booking in rows:
            booking.occupied_until = booking.ends + gap
    for key, value in body.model_dump().items():
        setattr(row, key, value)
    db.flush()
    return shop(db)
