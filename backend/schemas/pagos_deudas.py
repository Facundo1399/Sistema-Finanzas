
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class PagoDeudaBase(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        str_strip_whitespace=True
    )

    deuda_id: int = Field(..., gt=0)
    movimiento_id: int = Field(..., gt=0)
    monto_pagado: Decimal = Field(
        ...,
        gt=0,
        max_digits=10,
        decimal_places=2
    )
    nota: str | None = Field(None, max_length=155)


class PagoDeudaCreate(PagoDeudaBase):
    fecha_pago: datetime | None = None

    @model_validator(mode="after")
    def validar_fecha_pago(self) -> "PagoDeudaCreate":
        if (
            "fecha_pago" in self.model_fields_set
            and self.fecha_pago is None
        ):
            raise ValueError("La fecha de pago no puede ser nula")

        return self


class PagoDeudaUpdate(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        str_strip_whitespace=True
    )

    nota: str | None = Field(None, max_length=155)


class PagoDeudaResponse(PagoDeudaBase):
    id: int
    usuario_id: int = Field(..., gt=0)
    fecha_pago: datetime
