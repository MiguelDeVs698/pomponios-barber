from datetime import datetime, timedelta
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.db import LOCAL, lock_agenda, now
from app.models import Block, Booking, BookingItem, History, Hours, Service, Settings
from app.notifications import notify, whatsapp_link

ACTIVE = ("pendente", "confirmado")
OCCUPIED = (*ACTIVE, "concluido", "ausente")
TRANSITIONS = {
    "pendente": {"confirmado", "recusado", "cancelado"},
    "confirmado": {"cancelado", "concluido", "ausente"},
}
# Antecedência mínima para pedidos feitos pelo cliente; o barbeiro, no lançamento manual, não tem esse limite.
NOTICE = timedelta(hours=2)


def local_date():
    return now().astimezone(LOCAL).date()


def local_datetime(day, clock):
    return datetime.combine(day, clock, LOCAL)


def check_day(day, manual=False):
    today = local_date()
    if day < today or (not manual and day > today + timedelta(days=14)):
        raise HTTPException(422, "Escolha uma data dentro do período permitido.")


def selected_items(db, ids):
    services = {service.id: service for service in db.scalars(
        select(Service).where(Service.id.in_(ids), Service.active)
    )}
    if len(services) != len(ids):
        raise HTTPException(422, "Um dos serviços selecionados não está disponível.")
    return [BookingItem(service_id=s.id, name=s.name, price=s.price, duration=s.duration)
            for s in (services[i] for i in ids)]


def copy_items(original):
    return [BookingItem(service_id=i.service_id, name=i.name, price=i.price, duration=i.duration)
            for i in original.items]


def totals(items):
    return {"total": str(sum((item.price for item in items), Decimal("0.00"))),
            "duration": sum(item.duration for item in items)}


def overlap(start, end, other_start, other_end):
    return start < other_end and other_start < end


def bounds(day, hours):
    return local_datetime(day, hours.opens), local_datetime(day, hours.closes)


def reservations(db, start, end):
    blocks = db.execute(select(Block.starts, Block.ends)
                        .where(Block.starts < end, Block.ends > start)).all()
    bookings = db.execute(select(Booking.starts, Booking.occupied_until)
                          .where(Booking.status.in_(OCCUPIED), Booking.starts < end,
                                 Booking.occupied_until > start)).all()
    return [*blocks, *bookings]


def available_slots(db, day, items, manual=False):
    check_day(day, manual)
    shop = db.get(Settings, 1)
    hours = db.get(Hours, day.weekday())
    if not hours or not hours.active:
        return []
    opening, closing = bounds(day, hours)
    duration = timedelta(minutes=totals(items)["duration"])
    gap = timedelta(minutes=shop.gap)
    busy = reservations(db, opening, closing + gap)
    stamp = now()
    slots = []
    current = opening
    while current + duration <= closing:
        end = current + duration + gap
        if (current > stamp if manual else current >= stamp + NOTICE) and not any(overlap(current, end, a, b) for a, b in busy):
            slots.append(current.strftime("%H:%M"))
        current += timedelta(minutes=shop.step)
    return slots


def audit(db, booking, actor, status):
    db.add(History(booking_id=booking.id, actor_id=actor.id, before=booking.status, after=status))
    booking.status = status


def create_booking(db, actor, body, customer, original=None, *, manual=False):
    lock_agenda(db)
    check_day(body.day, manual)
    if original:
        db.refresh(original)
        if original.status != "confirmado" or original.starts <= now():
            raise HTTPException(409, "Apenas atendimentos confirmados e futuros podem ser reagendados.")
        if pending_changes(db, original.id):
            raise HTTPException(409, "Já existe um pedido de reagendamento para este atendimento.")
    items = copy_items(original) if original else selected_items(db, body.service_ids)
    starts = local_datetime(body.day, body.start)
    shop = db.get(Settings, 1)
    hours = db.get(Hours, body.day.weekday())
    ends = starts + timedelta(minutes=totals(items)["duration"])
    occupied_until = ends + timedelta(minutes=shop.gap)
    if not hours or not hours.active:
        raise HTTPException(409, "A barbearia está fechada nessa data.")
    opening, closing = bounds(body.day, hours)
    if starts <= now() or starts < opening or ends > closing:
        raise HTTPException(409, "Horário fora do expediente disponível.")
    if not manual and starts < now() + NOTICE:
        raise HTTPException(409, "Pelo site, os horários precisam ser pedidos com pelo menos 2 horas de antecedência.")
    if not manual and (starts - opening).total_seconds() % (shop.step * 60):
        raise HTTPException(422, "Escolha um horário oferecido na agenda.")
    if reservations(db, starts, occupied_until):
        raise HTTPException(409, "Esse intervalo não está mais disponível.")
    status = "confirmado" if manual else "pendente"
    row = Booking(user_id=customer.id, status=status, starts=starts, ends=ends,
                  occupied_until=occupied_until, previous_id=original.id if original else None,
                  items=items)
    db.add(row)
    try:
        db.flush()
    except IntegrityError as error:
        if getattr(error.orig, "sqlstate", None) in {"23P01", "23505"}:
            raise HTTPException(409, "Esse intervalo não está mais disponível.") from None
        raise
    db.add(History(booking_id=row.id, actor_id=actor.id, after=status))
    if manual:
        notify(db, row, "O barbeiro confirmou um atendimento para você.")
    else:
        notify(db, row, "Novo pedido de reagendamento." if original else "Novo pedido de horário.",
               admins=True)
    return row


def pending_changes(db, booking_id):
    return db.scalar(select(Booking).where(Booking.previous_id == booking_id,
                                          Booking.status == "pendente"))


def transition(db, row, actor, target):
    lock_agenda(db)
    db.refresh(row)
    stamp = now()
    if target not in TRANSITIONS.get(row.status, set()):
        raise HTTPException(409, "Essa alteração de status não está disponível.")
    if not actor.admin and (target != "cancelado" or row.starts <= stamp):
        raise HTTPException(403, "Você só pode cancelar os próprios horários futuros.")
    if target in {"concluido", "ausente"} and row.ends > stamp:
        raise HTTPException(409, "Aguarde o término previsto do atendimento.")
    if target == "confirmado" and row.starts <= stamp:
        raise HTTPException(409, "Esse horário já passou. Você pode recusar ou cancelar o pedido.")
    if row.previous_id and target == "confirmado":
        original = db.get(Booking, row.previous_id)
        if original.status != "confirmado" or original.starts <= stamp:
            raise HTTPException(409, "O horário original já passou ou deixou de estar confirmado.")
        audit(db, original, actor, "cancelado")
    if target in {"cancelado", "concluido", "ausente"}:
        change = pending_changes(db, row.id)
        if change:
            audit(db, change, actor, "cancelado")
            notify(db, change, "O pedido de reagendamento foi encerrado com o atendimento original.")
    audit(db, row, actor, target)
    if actor.admin:
        messages = {
            "confirmado": "Seu reagendamento foi aprovado." if row.previous_id else "Seu horário foi aprovado.",
            "recusado": "Seu reagendamento foi recusado." if row.previous_id else "Seu horário foi recusado.",
            "cancelado": "O barbeiro cancelou seu pedido." if row.previous_id
            else "O barbeiro cancelou seu atendimento.",
        }
        if target in messages:
            notify(db, row, messages[target])
    else:
        notify(db, row, "Um cliente cancelou um pedido ou atendimento.", admins=True)
    db.flush()


def booking_data(row, admin=False):
    result = dict(id=row.id, starts=row.starts, ends=row.ends, status=row.status,
                  previous_id=row.previous_id, **totals(row.items),
                  items=[dict(name=i.name, price=str(i.price), duration=i.duration)
                         for i in row.items])
    if admin:
        local = row.starts.astimezone(LOCAL).strftime("%d/%m/%Y às %H:%M")
        result.update(customer=dict(name=row.user.name, phone=row.user.phone),
                      whatsapp=whatsapp_link(row.user.phone,
                                             "Seu horário já foi confirmado com sucesso por Pomponios barber!!\n"
                                             f"{local}\n"
                                             "Local 📍: Rua João Batista maia 107\n"
                                             "Obrigado 🙏 🤝☺️")
                      if row.status == "confirmado" else None)
    return result
