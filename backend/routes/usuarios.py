import logging

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from database import get_db
from models.usuarios import RolUsuario, Usuario
from schemas.usuarios import (
    UsuarioAdminUpdate,
    UsuarioCreate,
    UsuarioResponse,
)
from security.auth import hash_password
from security.dependencies import get_current_user, require_roles
from security.permissions import SOLO_ADMIN


logger = logging.getLogger(__name__)

router = APIRouter(prefix="/usuarios", tags=["Usuarios"])


def _es_conflicto_de_correo(error: IntegrityError) -> bool:
    origen = error.orig
    diagnostico = getattr(origen, "diag", None)
    columna = getattr(diagnostico, "column_name", None)
    restriccion = getattr(diagnostico, "constraint_name", None)

    if columna == "correo":
        return True
    if restriccion and "correo" in restriccion.lower():
        return True

    mensaje = str(origen).lower()
    if "unique constraint failed:" in mensaje:
        columnas = mensaje.partition(":")[2].strip().split(",")
        if len(columnas) == 1:
            partes = [parte.strip().strip("\"`[]") for parte in columnas[0].split(".")]
            if len(partes) >= 2 and partes[-2:] == ["usuarios", "correo"]:
                return True

    argumentos = getattr(origen, "args", ())
    if not argumentos or argumentos[0] != 1062 or "for key" not in mensaje:
        return False

    clave = mensaje.rsplit("for key", 1)[1].strip().strip(" '\"`)")
    return clave in {
        "correo",
        "usuarios.correo",
        "usuarios_correo_key",
        "uq_usuarios_correo",
    }


def _error_integridad_http(error: IntegrityError) -> HTTPException:
    if _es_conflicto_de_correo(error):
        return HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="El correo ya está registrado",
        )
    return HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail="No se pudo completar la operación por un conflicto de datos",
    )


@router.post("/", response_model=UsuarioResponse, status_code=status.HTTP_201_CREATED)
def crear_usuario(
    datos: UsuarioCreate,
    db: Session = Depends(get_db),
) -> UsuarioResponse:
    correo = str(datos.email).strip().lower()

    try:
        existe = (
            db.query(Usuario)
            .filter(func.lower(Usuario.correo) == correo)
            .first()
        )
        if existe:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="El correo ya está registrado",
            )

        usuario = Usuario(
            nombre=datos.nombre,
            apellido=datos.apellido,
            correo=correo,
            password_hash=hash_password(datos.password),
            ocupacion=datos.ocupacion,
            rol=RolUsuario.USER,
        )
        db.add(usuario)
        db.commit()
        db.refresh(usuario)
        return usuario
    except HTTPException:
        raise
    except IntegrityError as error:
        db.rollback()
        raise _error_integridad_http(error)
    except SQLAlchemyError:
        db.rollback()
        logger.exception("Error al crear el usuario")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al crear el usuario",
        )


@router.get(
    "/",
    response_model=list[UsuarioResponse],
    dependencies=[Depends(require_roles(*SOLO_ADMIN))],
)
def listar_usuarios(db: Session = Depends(get_db)) -> list[UsuarioResponse]:
    try:
        return db.query(Usuario).order_by(Usuario.id).all()
    except SQLAlchemyError:
        logger.exception("Error al listar los usuarios")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al listar los usuarios",
        )


@router.get("/{usuario_id}", response_model=UsuarioResponse)
def obtener_usuario(
    usuario_id: int,
    db: Session = Depends(get_db),
    usuario_actual: Usuario = Depends(get_current_user),
) -> UsuarioResponse:
    if usuario_actual.rol != RolUsuario.ADMIN and usuario_actual.id != usuario_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Usuario no encontrado",
        )

    try:
        usuario = db.get(Usuario, usuario_id)
    except SQLAlchemyError:
        logger.exception("Error al consultar el usuario")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al consultar el usuario",
        )

    if usuario is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Usuario no encontrado",
        )
    return usuario


@router.patch("/{usuario_id}", response_model=UsuarioResponse)
def actualizar_usuario(
    usuario_id: int,
    datos: UsuarioAdminUpdate,
    db: Session = Depends(get_db),
    usuario_actual: Usuario = Depends(get_current_user),
) -> UsuarioResponse:
    es_admin = usuario_actual.rol == RolUsuario.ADMIN
    if not es_admin and usuario_actual.id != usuario_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Usuario no encontrado",
        )

    campos = datos.model_dump(exclude_unset=True)
    if not campos:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Debés indicar al menos un campo para actualizar",
        )

    if not es_admin and {"rol", "activo"}.intersection(datos.model_fields_set):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tenés permiso para modificar el rol o estado de una cuenta",
        )

    for campo in ("nombre", "apellido", "email", "password", "rol", "activo"):
        if campo in campos and campos[campo] is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=f"El campo {campo} no puede ser nulo",
            )

    try:
        usuario = db.get(Usuario, usuario_id)
        if usuario is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Usuario no encontrado",
            )

        if "email" in campos:
            campos["email"] = str(campos["email"]).strip().lower()
            existente = (
                db.query(Usuario)
                .filter(
                    func.lower(Usuario.correo) == campos["email"],
                    Usuario.id != usuario_id,
                )
                .first()
            )
            if existente:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="El correo ya está registrado",
                )

        for campo, valor in campos.items():
            if campo == "email":
                usuario.correo = valor
            elif campo == "password":
                usuario.password_hash = hash_password(valor)
            else:
                setattr(usuario, campo, valor)

        db.commit()
        db.refresh(usuario)
        return usuario
    except HTTPException:
        raise
    except IntegrityError as error:
        db.rollback()
        raise _error_integridad_http(error)
    except SQLAlchemyError:
        db.rollback()
        logger.exception("Error al actualizar el usuario")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al actualizar el usuario",
        )


@router.delete(
    "/{usuario_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
)
def dar_de_baja_usuario(
    usuario_id: int,
    db: Session = Depends(get_db),
    usuario_actual: Usuario = Depends(get_current_user),
) -> Response:
    if usuario_actual.rol != RolUsuario.ADMIN and usuario_actual.id != usuario_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Usuario no encontrado",
        )

    try:
        usuario = db.get(Usuario, usuario_id)
        if usuario is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Usuario no encontrado",
            )

        usuario.activo = False
        db.commit()
    except HTTPException:
        raise
    except SQLAlchemyError:
        db.rollback()
        logger.exception("Error al dar de baja el usuario")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al dar de baja el usuario",
        )

    return Response(status_code=status.HTTP_204_NO_CONTENT)
