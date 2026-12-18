from datetime import datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from models.movimientos import Tipo


class MovimientoBase(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        str_strip_whitespace=True
    )

    categoria_id: int = Field(..., gt=0)
    tipo: Tipo
    monto: Decimal = Field(..., gt=0, max_digits=10, decimal_places=2)
    descripcion: str | None = Field(None, max_length=255)


class MovimientoCreate(MovimientoBase):
    fecha: datetime | None = None


class MovimientoUpdate(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        str_strip_whitespace=True,
    )

    categoria_id: int | None = Field(None, gt=0)
    tipo: Tipo | None = None
    monto: Decimal | None = Field(
        None,
        gt=0,
        max_digits=10,
        decimal_places=2,
    )
    descripcion: str | None = Field(None, max_length=255)
    fecha: datetime | None = None

    @field_validator("*", mode="before")
    @classmethod
    def rechazar_none_explicito(cls, valor: Any) -> Any:
        if valor is None:
            raise ValueError("El campo no puede ser nulo")
        return valor


class MovimientoResponse(MovimientoBase):
    id: int
    usuario_id: int
    fecha: datetime
