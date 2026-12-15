from fastapi import FastAPI

from database import Base, engine
from models import usuarios as usuarios_model
from routes.auth import router as auth_router
from routes.usuarios import router as usuarios_router


app = FastAPI(title="Sistema de Finanzas")

Base.metadata.create_all(bind=engine)
app.include_router(auth_router)
app.include_router(usuarios_router)