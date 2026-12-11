from enum import Enum as PyEnum

from sqlalchemy import (
    Column,
    Enum,
    String,
    Numeric,
    func,
    Integer,
    UniqueConstraint,
    CheckConstraint,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    DateTime
)
from database import Base

class Tipo(str, PyEnum):
    INGRESO = "ingreso"
    GASTO = "gasto"

class Movimiento(Base):
    __tablename__ = "movimientos"

    __table_args__ = (
        CheckConstraint(
            "monto > 0",
            name="ck_movimientos_monto_positivo"
        ),
        Index("idx_movimientos_usuario_fecha", "usuario_id", "fecha"),
        ForeignKeyConstraint(
            ["categoria_id", "usuario_id", "tipo"],
            ["categorias.id", "categorias.usuario_id", "categorias.tipo"],
            ondelete="RESTRICT",
            name="fk_movimientos_categoria",
        ),
        UniqueConstraint("id", "usuario_id", name="uq_movimiento_usuario")
    )

    id = Column(Integer, primary_key=True, index=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id", ondelete="RESTRICT"), nullable=False)
    categoria_id = Column(Integer, nullable=False)
    tipo = Column(
        Enum(
            Tipo,
            name="tipo",
            values_callable=lambda enum_cls: [member.value for member in enum_cls]
        ),
        nullable=False
    )
    monto = Column(Numeric(10, 2), nullable=False)
    descripcion = Column(String(255))
    fecha = Column(
        DateTime,
        nullable=False,
        server_default=func.current_timestamp()
    )