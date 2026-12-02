from typing import Protocol
from urllib.parse import quote

from sqlalchemy import select

from app.models import Notification, User


class WhatsAppProvider(Protocol):
    """Contrato para um futuro adaptador da plataforma oficial."""

    def send_template(self, phone: str, template: str, parameters: list[str]) -> str: ...


def whatsapp_link(phone, message=""):
    if not phone:
        return None
    suffix = f"?text={quote(message, safe='')}" if message else ""
    return f"https://wa.me/{phone.removeprefix('+')}{suffix}"


def notify(db, booking, message, *, admins=False):
    recipients = db.scalars(select(User.id).where(User.admin)).all() if admins else [booking.user_id]
    db.add_all(Notification(user_id=user_id, booking_id=booking.id, message=message)
               for user_id in recipients)
