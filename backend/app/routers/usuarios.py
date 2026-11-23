from sqlmodel import select
from fastapi import APIRouter, HTTPException, status

from db import SessionDep
from models import Usuarios, UsuariosCreate, UsuariosLogin

router = APIRouter(prefix="/usuarios")


@router.get("/")
def get_usuarios(session: SessionDep):
    return session.exec(select(Usuarios)).all()


@router.post("/")
def create_usuario(usuario_data: UsuariosCreate, session: SessionDep):
    usuario = Usuarios.model_validate(usuario_data.model_dump())
    session.add(usuario)
    session.commit()
    session.refresh(usuario)
    return usuario


@router.post("/login")
def login(datos: UsuariosLogin, session: SessionDep):
    usuario = session.exec(
        select(Usuarios).where(Usuarios.correo == datos.correo, Usuarios.clave == datos.clave)
    ).first()
    if not usuario:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Correo o contraseña incorrectos"
        )
    return usuario
