from datetime import datetime
from decimal import Decimal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    model_validator
)


class DeudaBase(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        str_strip_whitespace=True
    )

    acreedor: str = Field(..., min_length=1, max_length=150)
    monto_original: Decimal = Field(
        ...,
        gt=0,
        max_digits=10,
        decimal_places=2
    )
    monto_restante: Decimal = Field(
        ...,
        ge=0,
        max_digits=10,
        decimal_places=2
    )
    fecha_toma: datetime
    fecha_vencimiento: datetime | None = None

    @model_validator(mode="after")
    def validar_datos_deuda(self) -> "DeudaBase":
        if self.monto_restante > self.monto_original:
            raise ValueError(
                "El monto restante no puede superar el monto original"
            )

        if (
            self.fecha_vencimiento is not None
            and self.fecha_vencimiento < self.fecha_toma
        ):
            raise ValueError(
                "La fecha de vencimiento no puede ser anterior a la fecha de toma"
            )

        return self


class DeudaCreate(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        str_strip_whitespace=True
    )

    acreedor: str = Field(..., min_length=1, max_length=150)
    monto_original: Decimal = Field(
        ...,
        gt=0,
        max_digits=10,
        decimal_places=2
    )
    fecha_toma: datetime | None = None
    fecha_vencimiento: datetime | None = None

    @model_validator(mode="after")
    def validar_fecha_vencimiento(self) -> "DeudaCreate":
        if (
            self.fecha_toma is not None
            and self.fecha_vencimiento is not None
            and self.fecha_vencimiento < self.fecha_toma
        ):
            raise ValueError(
                "La fecha de vencimiento no puede ser anterior a la fecha de toma"
            )

        return self


class DeudaUpdate(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        str_strip_whitespace=True
    )

    acreedor: str | None = Field(None, min_length=1, max_length=150)
    monto_original: Decimal | None = Field(
        None,
        gt=0,
        max_digits=10,
        decimal_places=2
    )
    fecha_toma: datetime | None = None
    fecha_vencimiento: datetime | None = None

    @model_validator(mode="after")
    def validar_campos_nulos(self) -> "DeudaUpdate":
        campos = self.model_fields_set

        for campo in ("acreedor", "monto_original", "fecha_toma"):
            if campo in campos and getattr(self, campo) is None:
                raise ValueError(f"El campo {campo} no puede ser nulo")

        return self


class DeudaResponse(DeudaBase):
    id: int
    usuario_id: int = Field(..., gt=0)
