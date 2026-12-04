import re
from datetime import date, time
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator

Status = Literal["pendente", "confirmado", "recusado", "cancelado", "concluido", "ausente"]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Profile(Input):
    name: str = Field(min_length=3, max_length=120, pattern=r"^\S.*\s+\S.*$")
    email: EmailStr = Field(max_length=254)
    phone: str = Field(pattern=r"^\+[1-9][0-9]{7,14}$")

    @field_validator("phone", mode="before")
    @classmethod
    def normalize_phone(cls, value):
        if not isinstance(value, str):
            return value
        value = value.strip()
        if not re.fullmatch(r"\+?[0-9 ().-]{1,32}", value):
            raise ValueError("Informe o DDD e o número do WhatsApp.")
        digits = re.sub(r"[^0-9]", "", value)
        if value.startswith("+"):
            return "+" + digits
        if len(digits) in (10, 11) and digits[0] != "0":
            return "+55" + digits
        if len(digits) in (12, 13) and digits.startswith("55"):
            return "+" + digits
        raise ValueError("Informe o DDD e o número do WhatsApp.")

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value):
        return value.lower()


class Account(Profile):
    password: str = Field(min_length=12, max_length=128)


class Credentials(Input):
    email: EmailStr = Field(max_length=254)
    password: str = Field(min_length=1, max_length=128)


class Password(Input):
    current: str = Field(max_length=128)
    password: str = Field(min_length=12, max_length=128)


class ResetRequest(Input):
    email: EmailStr = Field(max_length=254)


class NewPassword(Input):
    token: str = Field(pattern=r"^[A-Za-z0-9_-]{43}$")
    password: str = Field(min_length=12, max_length=128)


class ServiceInput(Input):
    nome: str = Field(min_length=2, max_length=100, pattern=r"\S")
    preco: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    duracao: int = Field(ge=1, le=720)
    ativo: bool = True


class Selection(Input):
    service_ids: list[int] = Field(min_length=1, max_length=30)

    @field_validator("service_ids")
    @classmethod
    def unique_ids(cls, ids):
        if len(ids) != len(set(ids)) or min(ids) < 1:
            raise ValueError("Selecione serviços distintos.")
        return ids


class Slot(Input):
    day: date
    start: time

    @field_validator("start")
    @classmethod
    def local_minutes(cls, value):
        if value.tzinfo or value.second or value.microsecond:
            raise ValueError("Informe horário local no formato HH:MM.")
        return value


class BookingInput(Selection, Slot):
    pass


class ManualBooking(BookingInput):
    customer_id: int = Field(gt=0)


class Transition(Input):
    status: Status


class WeeklyHours(Input):
    opens: time
    closes: time
    active: bool

    @model_validator(mode="after")
    def validate_hours(self):
        Slot.local_minutes(self.opens)
        Slot.local_minutes(self.closes)
        if self.opens >= self.closes:
            raise ValueError("A abertura precisa anteceder o fechamento.")
        return self


class BlockInput(Input):
    start: Slot
    end: Slot
    reason: str = Field(default="", max_length=250)


class ShopInput(Input):
    name: str = Field(min_length=2, max_length=100, pattern=r"\S")
    contact: str = Field(default="", max_length=250)
    instagram: str = Field(default="", pattern=r"^[A-Za-z0-9._]{0,30}$")
    whatsapp: str = Field(default="", pattern=r"^(\+[1-9][0-9]{7,14})?$")
    logo: str = Field(default="", max_length=512, pattern=r"^(https://[^\s]+)?$")
    gap: int = Field(ge=0, le=120)
    step: int = Field(ge=1, le=60)
