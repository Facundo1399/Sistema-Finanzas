
import logging

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from database import get_db
from models.deudas import Deuda
from models.pagos_deudas import PagosDeudas
from models.usuarios import Usuario
from schemas.deudas import DeudaCreate, DeudaResponse, DeudaUpdate
from security.dependencies import get_current_user


logger = logging.getLogger(__name__)

router = APIRouter(prefix="/deudas", tags=["Deudas"])


def _error_integridad_http() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail="No se pudo completar la operación por un conflicto de datos"
    )


def _tiene_pagos(db: Session, deuda_id: int) -> bool:
    return (
        db.query(PagosDeudas.id)
        .filter(PagosDeudas.deuda_id == deuda_id)
        .first()
        is not None
    )


@router.post(
    "/",
    response_model=DeudaResponse,
    status_code=status.HTTP_201_CREATED
)
def crear_deuda(
    datos: DeudaCreate,
    db: Session = Depends(get_db),
    usuario_actual: Usuario = Depends(get_current_user)
) -> DeudaResponse:
    valores = datos.model_dump(exclude_unset=True, exclude={"fecha_toma"})

    if datos.fecha_toma is not None:
        valores["fecha_toma"] = datos.fecha_toma

    deuda = Deuda(
        **valores,
        usuario_id=usuario_actual.id,
        monto_restante=datos.monto_original
    )

    try:
        db.add(deuda)
        db.commit()
        db.refresh(deuda)
        return deuda
    except IntegrityError:
        db.rollback()
        raise _error_integridad_http()
    except SQLAlchemyError:
        db.rollback()
        logger.exception("Error al crear la deuda")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al crear la deuda"
        )


@router.get("/", response_model=list[DeudaResponse])
def listar_deudas(
    db: Session = Depends(get_db),
    usuario_actual: Usuario = Depends(get_current_user)
) -> list[DeudaResponse]:
    try:
        return (
            db.query(Deuda)
            .filter(Deuda.usuario_id == usuario_actual.id)
            .order_by(Deuda.fecha_toma.desc(), Deuda.id.desc())
            .all()
        )
    except SQLAlchemyError:
        db.rollback()
        logger.exception("Error al listar las deudas")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al listar las deudas"
        )


@router.get("/{deuda_id}", response_model=DeudaResponse)
def obtener_deuda(
    deuda_id: int,
    db: Session = Depends(get_db),
    usuario_actual: Usuario = Depends(get_current_user)
) -> DeudaResponse:
    try:
        deuda = (
            db.query(Deuda)
            .filter(
                Deuda.id == deuda_id,
                Deuda.usuario_id == usuario_actual.id
            )
            .first()
        )
    except SQLAlchemyError:
        db.rollback()
        logger.exception("Error al consultar la deuda")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al consultar la deuda"
        )

    if deuda is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Deuda no encontrada"
        )

    return deuda


@router.patch("/{deuda_id}", response_model=DeudaResponse)
def actualizar_deuda(
    deuda_id: int,
    datos: DeudaUpdate,
    db: Session = Depends(get_db),
    usuario_actual: Usuario = Depends(get_current_user)
) -> DeudaResponse:
    campos = datos.model_dump(exclude_unset=True)

    if not campos:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Debés indicar al menos un campo para actualizar"
        )

    try:
        deuda = (
            db.query(Deuda)
            .filter(
                Deuda.id == deuda_id,
                Deuda.usuario_id == usuario_actual.id
            )
            .with_for_update()
            .first()
        )

        if deuda is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Deuda no encontrada"
            )

        tiene_pagos = _tiene_pagos(db, deuda.id)

        if tiene_pagos and "monto_original" in campos:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="No se puede modificar el monto original de una deuda con pagos registrados"
            )

        if tiene_pagos and "fecha_toma" in campos:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="No se puede modificar la fecha de toma de una deuda con pagos registrados"
            )

        nuevo_monto_original = campos.get(
            "monto_original",
            deuda.monto_original
        )

        nuevo_monto_restante = deuda.monto_restante

        if not tiene_pagos and "monto_original" in campos:
            nuevo_monto_restante = nuevo_monto_original

        if nuevo_monto_restante > nuevo_monto_original:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="El monto restante no puede superar el monto original"
            )

        nueva_fecha_toma = campos.get("fecha_toma", deuda.fecha_toma)

        nueva_fecha_vencimiento = campos.get(
            "fecha_vencimiento",
            deuda.fecha_vencimiento
        )

        if (
            nueva_fecha_vencimiento is not None
            and nueva_fecha_vencimiento < nueva_fecha_toma
        ):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="La fecha de vencimiento no puede ser anterior a la fecha de toma"
            )

        for campo, valor in campos.items():
            setattr(deuda, campo, valor)

        if not tiene_pagos and "monto_original" in campos:
            deuda.monto_restante = nuevo_monto_restante

        db.commit()
        db.refresh(deuda)
        return deuda

    except HTTPException:
        db.rollback()
        raise
    except IntegrityError:
        db.rollback()
        raise _error_integridad_http()
    except SQLAlchemyError:
        db.rollback()
        logger.exception("Error al actualizar la deuda")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al actualizar la deuda"
        )


@router.delete(
    "/{deuda_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response
)
def eliminar_deuda(
    deuda_id: int,
    db: Session = Depends(get_db),
    usuario_actual: Usuario = Depends(get_current_user)
) -> Response:
    try:
        deuda = (
            db.query(Deuda)
            .filter(
                Deuda.id == deuda_id,
                Deuda.usuario_id == usuario_actual.id
            )
            .with_for_update()
            .first()
        )

        if deuda is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Deuda no encontrada"
            )

        if _tiene_pagos(db, deuda.id):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="No se puede eliminar una deuda con pagos registrados"
            )

        db.delete(deuda)
        db.commit()

    except HTTPException:
        db.rollback()
        raise
    except IntegrityError:
        db.rollback()
        raise _error_integridad_http()
    except SQLAlchemyError:
        db.rollback()
        logger.exception("Error al eliminar la deuda")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al eliminar la deuda"
        )

    return Response(status_code=status.HTTP_204_NO_CONTENT)
