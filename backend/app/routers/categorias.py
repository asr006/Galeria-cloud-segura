from sqlmodel import select
from fastapi import APIRouter, HTTPException, status

from db import SessionDep
from models import Categorias, CategoriasCreate
from seguridad import UsuarioDep, requiere_rol

router = APIRouter(prefix="/categorias")


@router.get("/")
def get_categorias(session: SessionDep, usuario: UsuarioDep):
    return session.exec(select(Categorias).order_by(Categorias.nombre)).all()


@router.post("/", dependencies=[requiere_rol("Administrador", "Editor")])
def create_categoria(categoria_data: CategoriasCreate, session: SessionDep):
    nombre = categoria_data.nombre.strip()
    if not nombre:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Escribe un nombre"
        )

    for categoria in session.exec(select(Categorias)).all():
        if categoria.nombre.lower() == nombre.lower():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="La categoría ya existe"
            )

    categoria = Categorias(nombre=nombre)
    session.add(categoria)
    session.commit()
    session.refresh(categoria)
    return categoria
