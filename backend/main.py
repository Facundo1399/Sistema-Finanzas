from fastapi import FastAPI

from database import Base, engine
from routes.categorias import router as categorias_router
from routes.deudas import router as deudas_router
from models import usuarios as usuarios_model
from routes.auth import router as auth_router
from routes.pagos_deudas import router as pagos_deudas_router
from routes.usuarios import router as usuarios_router


app = FastAPI(title="Sistema de Finanzas")

Base.metadata.create_all(bind=engine)
app.include_router(auth_router)
app.include_router(usuarios_router)
app.include_router(categorias_router)
app.include_router(deudas_router)
app.include_router(pagos_deudas_router)