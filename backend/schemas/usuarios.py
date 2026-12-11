
from datetime import datetime
from typing import Annotated

from pydantic import (
    AfterValidator,
    AliasChoices,
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
)

from models.usuarios import RolUsuario


def _validar_password_bytes(password: str) -> str:
    if len(password.encode("utf-8")) > 72:
        raise ValueError("La contraseña no puede superar los 72 bytes en UTF-8")
    return password


Password = Annotated[
    str,
    Field(min_length=8, max_length=72),
    AfterValidator(_validar_password_bytes),
]


class UsuarioBase(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
    )

    nombre: str = Field(..., min_length=1, max_length=100)
    apellido: str = Field(..., min_length=1, max_length=50)
    email: EmailStr = Field(
        validation_alias=AliasChoices("email", "correo"),
        serialization_alias="correo",
    )
    ocupacion: str | None = Field(None, max_length=100)


class UsuarioCreate(UsuarioBase):
    password: Password


class UsuarioUpdate(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
    )

    nombre: str | None = Field(None, min_length=1, max_length=100)
    apellido: str | None = Field(None, min_length=1, max_length=50)
    email: EmailStr | None = Field(
        None,
        validation_alias=AliasChoices("email", "correo"),
        serialization_alias="correo",
    )
    password: Password | None = None
    ocupacion: str | None = Field(None, max_length=100)


class UsuarioAdminUpdate(UsuarioUpdate):
    activo: bool | None = None
    rol: RolUsuario | None = None


class UsuarioResponse(UsuarioBase):
    id: int
    rol: RolUsuario
    activo: bool
    creado_en: datetime
