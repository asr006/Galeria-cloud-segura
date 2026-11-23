from datetime import datetime
from sqlmodel import select
from fastapi import APIRouter, HTTPException, status

from db import SessionDep
from models import Imagenes, ImagenesCreate

router = APIRouter(prefix="/imagenes")


@router.get("/")
def get_imagenes(session: SessionDep, categoria: str = ""):
    if categoria:
        return session.exec(select(Imagenes).where(Imagenes.categoria == categoria)).all()
    return session.exec(select(Imagenes)).all()


@router.get("/{imagen_id}")
def get_imagen_by_id(imagen_id: int, session: SessionDep):
    imagen_db = session.get(Imagenes, imagen_id)
    if not imagen_db:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="La imagen no fue encontrada"
        )
    return imagen_db


@router.post("/")
def create_imagen(imagen_data: ImagenesCreate, session: SessionDep):
    imagen = Imagenes(
        titulo=imagen_data.titulo,
        categoria=imagen_data.categoria,
        descripcion=imagen_data.descripcion,
        url=imagen_data.url,
        autor=imagen_data.autor,
        fecha=datetime.now().strftime("%d/%m/%Y"),
    )
    session.add(imagen)
    session.commit()
    session.refresh(imagen)
    return imagen
