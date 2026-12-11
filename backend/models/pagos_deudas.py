
from sqlalchemy import (
    Column,
    String,
    Numeric,
    func,
    Integer,
    CheckConstraint,
    ForeignKeyConstraint,
    Index,
    DateTime
)
from database import Base


class PagosDeudas(Base):
    __tablename__ = "pagos_deudas"

    __table_args__ = (
        CheckConstraint(
            "monto_pagado > 0",
            name="ck_pagos_deudas_monto_positivo"
        ),
        Index("idx_pagos_deuda", "deuda_id"),
        ForeignKeyConstraint(
            ["deuda_id", "usuario_id"],
            ["deudas.id", "deudas.usuario_id"],
            ondelete="RESTRICT",
            name="fk_pago_deuda_usuario"
        ),
        ForeignKeyConstraint(
            ["movimiento_id", "usuario_id"],
            ["movimientos.id", "movimientos.usuario_id"],
            ondelete="RESTRICT",
            name="fk_pago_movimiento_usuario"
        ),
    )

    id = Column(Integer, primary_key=True, index=True)

    deuda_id = Column(Integer, nullable=False)
    movimiento_id = Column(Integer, nullable=False, unique=True)
    usuario_id = Column(Integer, nullable=False)

    monto_pagado = Column(Numeric(10, 2), nullable=False)

    fecha_pago = Column(
        DateTime,
        server_default=func.current_timestamp(),
        nullable=False
    )

    nota = Column(String(155))
