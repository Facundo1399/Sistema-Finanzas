from enum import Enum as PyEnum

from sqlalchemy import (Column, DateTime, Enum, String, Boolean, func, Integer, CheckConstraint)
from database import Base

class RolUsuario(str, PyEnum):
    ADMIN = "admin"
    USER = "user"


class Usuario(Base):
    __tablename__ = "usuarios"

    __table_args__ = (
        CheckConstraint(
                "activo IN (0, 1)",
                name="ck_usuarios_activo",
            ),
        )

    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(100), nullable=False)
    apellido = Column(String(50), nullable=False)
    correo = Column(String(150), unique=True, nullable=False)
    password_hash = Column(String(255), nullable = False)
    rol = Column(
        Enum(
            RolUsuario,
            name="rol",
            values_callable=lambda enum_cls: [member.value for member in enum_cls]
        ), 
        nullable=False,
        default=RolUsuario.USER,
        server_default="user"
    )
    ocupacion = Column(String(100))
    activo = Column(Boolean, nullable=False, default=True, server_default="1")
    creado_en = Column(
        DateTime,
        nullable=False,
        server_default=func.current_timestamp()
    )
