from pydantic import BaseModel, ConfigDict, Field

from models.categorias import Tipo


class CategoriaBase(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        str_strip_whitespace=True,
    )

    nombre: str = Field(..., min_length=1, max_length=150)
    tipo: Tipo


class CategoriaCreate(CategoriaBase):
    pass


class CategoriaUpdate(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        str_strip_whitespace=True,
    )

    nombre: str | None = Field(None, min_length=1, max_length=150)
    activo: bool | None = None


class CategoriaResponse(CategoriaBase):
    id: int
    usuario_id: int
    activo: bool
