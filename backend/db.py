from typing import Annotated
from fastapi import Depends, FastAPI
from sqlalchemy import text
from sqlmodel import SQLModel, Session, create_engine, select

from models import Categorias

sqlite_name = "db.sqlite3"
sqlite_url = f"sqlite:///{sqlite_name}"

engine = create_engine(sqlite_url)


COLUMNAS_NUEVAS = {
    "intentos_fallidos": "INTEGER NOT NULL DEFAULT 0",
    "bloqueado_hasta": "DATETIME",
}


def actualizar_tabla_usuarios():
    with engine.begin() as conexion:
        existentes = {fila[1] for fila in conexion.execute(text("PRAGMA table_info(usuarios)"))}
        for nombre, tipo in COLUMNAS_NUEVAS.items():
            if nombre not in existentes:
                conexion.execute(text(f"ALTER TABLE usuarios ADD COLUMN {nombre} {tipo}"))


def create_all_table(app: FastAPI):
    SQLModel.metadata.create_all(engine)
    actualizar_tabla_usuarios()
    with Session(engine) as session:
        if not session.exec(select(Categorias)).first():
            for nombre in ["Académico", "Eventos", "Proyectos", "Vinculación"]:
                session.add(Categorias(nombre=nombre))
            session.commit()
    yield


def get_session():
    with Session(engine) as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]
