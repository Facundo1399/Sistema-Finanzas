from sqlalchemy import (
    Column,
    String,
    Numeric,
    func,
    Integer,
    CheckConstraint,
    ForeignKey,
    UniqueConstraint,
    Index,
    DateTime
)
from database import Base

class Deuda(Base):
    __tablename__ = "deudas"

    __table_args__ = (
        CheckConstraint("monto_original > 0", name="ck_deudas_monto_original"),
        CheckConstraint(
            "monto_restante >= 0 AND monto_restante <= monto_original",
            name="ck_deudas_monto_restante",
        ),
        CheckConstraint(
            "fecha_vencimiento IS NULL OR fecha_vencimiento >= fecha_toma",
            name="ck_deudas_fechas",
        ),
        UniqueConstraint("id", "usuario_id", name="uq_deuda_usuario"),
        Index("idx_deudas_usuario", "usuario_id"),
    )

    id = Column(Integer, primary_key=True, index=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id", ondelete="RESTRICT"), nullable=False)
    acreedor = Column(String(150), nullable=False)
    monto_original = Column(Numeric(10, 2), nullable=False)
    monto_restante = Column(Numeric(10, 2), nullable=False)
    fecha_toma = Column(
        DateTime,
        server_default=func.current_timestamp(),
        nullable=False
    )
    fecha_vencimiento = Column(DateTime)
