from enum import Enum as PyEnum

from sqlalchemy import (Column, Enum, String, Boolean, func, Integer, CheckConstraint, ForeignKey, UniqueConstraint)
from database import Base

class Tipo(str, PyEnum):
    INGRESO = "ingreso"
    GASTO = "gasto"

class Categoria(Base):
    __tablename__ = "categorias"

    __table_args__ = (
        CheckConstraint(
            "activo IN (0, 1)",
            name="ck_categorias_activo",
        ),
        UniqueConstraint("usuario_id", "nombre", "tipo", name="uq_usuario_categorias"),
        UniqueConstraint("id", "usuario_id", "tipo", name="uq_categoria_usuario_tipo"),
    )

    id =  Column(Integer, primary_key=True, index=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id", ondelete="RESTRICT"), nullable=False)
    nombre = Column(String(150), nullable=False)
    tipo = Column(
        Enum(
            Tipo,
            name="tipo",
            values_callable=lambda enum_cls: [member.value for member in enum_cls]
        ),
        nullable=False
    )
    activo = Column(Boolean, nullable=False, default=True, server_default="1")