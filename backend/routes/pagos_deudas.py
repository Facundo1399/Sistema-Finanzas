
import logging

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from database import get_db
from models.deudas import Deuda
from models.movimientos import Movimiento, Tipo
from models.pagos_deudas import PagosDeudas
from models.usuarios import Usuario
from schemas.pagos_deudas import (
    PagoDeudaCreate,
    PagoDeudaResponse,
    PagoDeudaUpdate,
)
from security.dependencies import get_current_user


logger = logging.getLogger(__name__)

router = APIRouter(prefix="/pagos-deudas", tags=["Pagos de deudas"])


def _error_integridad_http() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail="No se pudo completar la operación por un conflicto de datos"
    )


@router.post(
    "/",
    response_model=PagoDeudaResponse,
    status_code=status.HTTP_201_CREATED
)
def crear_pago_deuda(
    datos: PagoDeudaCreate,
    db: Session = Depends(get_db),
    usuario_actual: Usuario = Depends(get_current_user)
) -> PagoDeudaResponse:
    try:
        # Buscar y bloquear la deuda del usuario.
        deuda = (
            db.query(Deuda)
            .filter(
                Deuda.id == datos.deuda_id,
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

        # Buscar y bloquear el movimiento asociado.
        movimiento = (
            db.query(Movimiento)
            .filter(
                Movimiento.id == datos.movimiento_id,
                Movimiento.usuario_id == usuario_actual.id
            )
            .with_for_update()
            .first()
        )

        if movimiento is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Movimiento no encontrado"
            )

        # Validar el tipo de movimiento.
        if movimiento.tipo != Tipo.GASTO:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="El movimiento asociado al pago debe ser de tipo gasto"
            )

        # Validar que el importe coincida.
        if movimiento.monto != datos.monto_pagado:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="El monto del movimiento debe coincidir con el monto pagado"
            )

        # Validar que el pago no supere el saldo.
        if datos.monto_pagado > deuda.monto_restante:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="El pago no puede superar el saldo restante de la deuda"
            )

        # Validar la fecha del pago.
        fecha_pago = datos.fecha_pago

        if fecha_pago is not None and fecha_pago < deuda.fecha_toma:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="La fecha del pago no puede ser anterior a la fecha de toma de la deuda"
            )

        # Crear el pago.
        pago = PagosDeudas(
            deuda_id=deuda.id,
            movimiento_id=movimiento.id,
            usuario_id=usuario_actual.id,
            monto_pagado=datos.monto_pagado,
            nota=datos.nota
        )

        if fecha_pago is not None:
            pago.fecha_pago = fecha_pago

        # Actualizar el saldo restante.
        deuda.monto_restante -= datos.monto_pagado

        db.add(pago)
        db.commit()
        db.refresh(pago)

        return pago

    except HTTPException:
        db.rollback()
        raise

    except IntegrityError:
        db.rollback()
        raise _error_integridad_http()

    except SQLAlchemyError:
        db.rollback()
        logger.exception("Error al registrar el pago de la deuda")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al registrar el pago de la deuda"
        )


@router.get("/", response_model=list[PagoDeudaResponse])
def listar_pagos_deudas(
    deuda_id: int | None = Query(None, gt=0),
    db: Session = Depends(get_db),
    usuario_actual: Usuario = Depends(get_current_user)
) -> list[PagoDeudaResponse]:
    try:
        consulta = db.query(PagosDeudas).filter(
            PagosDeudas.usuario_id == usuario_actual.id
        )

        if deuda_id is not None:
            deuda_existe = (
                db.query(Deuda.id)
                .filter(
                    Deuda.id == deuda_id,
                    Deuda.usuario_id == usuario_actual.id
                )
                .first()
            )

            if deuda_existe is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Deuda no encontrada"
                )

            consulta = consulta.filter(
                PagosDeudas.deuda_id == deuda_id
            )

        return consulta.order_by(
            PagosDeudas.fecha_pago.desc(),
            PagosDeudas.id.desc()
        ).all()

    except HTTPException:
        db.rollback()
        raise

    except SQLAlchemyError:
        db.rollback()
        logger.exception("Error al listar los pagos de deuda")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al listar los pagos de deuda"
        )


@router.get("/{pago_id}", response_model=PagoDeudaResponse)
def obtener_pago_deuda(
    pago_id: int,
    db: Session = Depends(get_db),
    usuario_actual: Usuario = Depends(get_current_user)
) -> PagoDeudaResponse:
    try:
        pago = (
            db.query(PagosDeudas)
            .filter(
                PagosDeudas.id == pago_id,
                PagosDeudas.usuario_id == usuario_actual.id
            )
            .first()
        )

        if pago is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Pago de deuda no encontrado"
            )

        return pago

    except HTTPException:
        db.rollback()
        raise

    except SQLAlchemyError:
        db.rollback()
        logger.exception("Error al consultar el pago de deuda")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al consultar el pago de deuda"
        )


@router.patch("/{pago_id}", response_model=PagoDeudaResponse)
def actualizar_pago_deuda(
    pago_id: int,
    datos: PagoDeudaUpdate,
    db: Session = Depends(get_db),
    usuario_actual: Usuario = Depends(get_current_user)
) -> PagoDeudaResponse:
    campos = datos.model_dump(exclude_unset=True)

    if not campos:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Debés indicar al menos un campo para actualizar"
        )

    try:
        pago = (
            db.query(PagosDeudas)
            .filter(
                PagosDeudas.id == pago_id,
                PagosDeudas.usuario_id == usuario_actual.id
            )
            .with_for_update()
            .first()
        )

        if pago is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Pago de deuda no encontrado"
            )

        if "nota" in campos:
            pago.nota = campos["nota"]

        db.commit()
        db.refresh(pago)

        return pago

    except HTTPException:
        db.rollback()
        raise

    except IntegrityError:
        db.rollback()
        raise _error_integridad_http()

    except SQLAlchemyError:
        db.rollback()
        logger.exception("Error al actualizar el pago de deuda")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al actualizar el pago de deuda"
        )
