import logging

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from database import get_db
from models.categorias import Categoria
from models.usuarios import Usuario
from schemas.categorias import CategoriaCreate, CategoriaResponse, CategoriaUpdate
from security.dependencies import get_current_user


logger = logging.getLogger(__name__)

router = APIRouter(prefix="/categorias", tags=["Categorias"])


def _error_integridad_http(error: IntegrityError) -> HTTPException:
    logger.info("Conflicto de integridad al guardar una categoría: %s", error.orig)
    return HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail="No se pudo completar la operación por un conflicto de datos",
    )


@router.post(
    "/",
    response_model=CategoriaResponse,
    status_code=status.HTTP_201_CREATED,
)
def crear_categoria(
    datos: CategoriaCreate,
    db: Session = Depends(get_db),
    usuario_actual: Usuario = Depends(get_current_user),
) -> CategoriaResponse:
    try:
        existente = (
            db.query(Categoria.id)
            .filter(
                Categoria.usuario_id == usuario_actual.id,
                Categoria.tipo == datos.tipo,
                func.lower(Categoria.nombre) == datos.nombre.lower(),
            )
            .first()
        )
        if existente:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Ya existe una categoría de ese tipo con ese nombre",
            )

        categoria = Categoria(
            usuario_id=usuario_actual.id,
            nombre=datos.nombre,
            tipo=datos.tipo,
        )
        db.add(categoria)
        db.commit()
        db.refresh(categoria)
        return categoria
    except HTTPException:
        raise
    except IntegrityError as error:
        db.rollback()
        raise _error_integridad_http(error)
    except SQLAlchemyError:
        db.rollback()
        logger.exception("Error al crear la categoría")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al crear la categoría",
        )


@router.get("/", response_model=list[CategoriaResponse])
def listar_categorias(
    db: Session = Depends(get_db),
    usuario_actual: Usuario = Depends(get_current_user),
) -> list[CategoriaResponse]:
    try:
        return (
            db.query(Categoria)
            .filter(Categoria.usuario_id == usuario_actual.id)
            .order_by(Categoria.id)
            .all()
        )
    except SQLAlchemyError:
        logger.exception("Error al listar las categorías")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al listar las categorías",
        )


@router.get("/{categoria_id}", response_model=CategoriaResponse)
def obtener_categoria(
    categoria_id: int,
    db: Session = Depends(get_db),
    usuario_actual: Usuario = Depends(get_current_user),
) -> CategoriaResponse:
    try:
        categoria = (
            db.query(Categoria)
            .filter(
                Categoria.id == categoria_id,
                Categoria.usuario_id == usuario_actual.id,
            )
            .first()
        )
    except SQLAlchemyError:
        logger.exception("Error al consultar la categoría")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al consultar la categoría",
        )

    if categoria is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Categoría no encontrada",
        )
    return categoria


@router.patch("/{categoria_id}", response_model=CategoriaResponse)
def actualizar_categoria(
    categoria_id: int,
    datos: CategoriaUpdate,
    db: Session = Depends(get_db),
    usuario_actual: Usuario = Depends(get_current_user),
) -> CategoriaResponse:
    campos = datos.model_dump(exclude_unset=True)
    if not campos:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Debés indicar al menos un campo para actualizar",
        )

    for campo, valor in campos.items():
        if valor is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"El campo {campo} no puede ser nulo",
            )

    try:
        categoria = (
            db.query(Categoria)
            .filter(
                Categoria.id == categoria_id,
                Categoria.usuario_id == usuario_actual.id,
            )
            .first()
        )
        if categoria is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Categoría no encontrada",
            )

        if "nombre" in campos:
            duplicada = (
                db.query(Categoria.id)
                .filter(
                    Categoria.usuario_id == usuario_actual.id,
                    Categoria.tipo == categoria.tipo,
                    func.lower(Categoria.nombre) == campos["nombre"].lower(),
                    Categoria.id != categoria_id,
                )
                .first()
            )
            if duplicada:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Ya existe una categoría de ese tipo con ese nombre",
                )

        for campo, valor in campos.items():
            setattr(categoria, campo, valor)

        db.commit()
        db.refresh(categoria)
        return categoria
    except HTTPException:
        raise
    except IntegrityError as error:
        db.rollback()
        raise _error_integridad_http(error)
    except SQLAlchemyError:
        db.rollback()
        logger.exception("Error al actualizar la categoría")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al actualizar la categoría",
        )


@router.delete(
    "/{categoria_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
)
def dar_de_baja_categoria(
    categoria_id: int,
    db: Session = Depends(get_db),
    usuario_actual: Usuario = Depends(get_current_user),
) -> Response:
    try:
        categoria = (
            db.query(Categoria)
            .filter(
                Categoria.id == categoria_id,
                Categoria.usuario_id == usuario_actual.id,
            )
            .first()
        )
        if categoria is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Categoría no encontrada",
            )

        categoria.activo = False
        db.commit()
    except HTTPException:
        raise
    except SQLAlchemyError:
        db.rollback()
        logger.exception("Error al dar de baja la categoría")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al dar de baja la categoría",
        )

    return Response(status_code=status.HTTP_204_NO_CONTENT)
