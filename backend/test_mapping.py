from database import engine, Base, SessionLocal
from models.categorias import Categoria

# Comprobar conexión
try:
    with engine.connect() as connection:
        print("Conexión a MySQL correcta")

    # Comprobar que SQLAlchemy reconoce la tabla
    print(Base.metadata.tables.keys())

    # Consultar usuarios
    db = SessionLocal()

    categorias = db.query(Categoria).all()

    print(f"Usuarios encontrados: {len(categorias)}")

except Exception as e:
    print(f"Error: {e}")

finally:
    db.close()