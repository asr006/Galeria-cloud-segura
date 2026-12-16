import bcrypt
from sqlmodel import select
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials

from db import SessionDep
from models import Sesiones, Usuarios, UsuariosCreate, UsuariosLogin, UsuariosPublico, UsuariosRol
from seguridad import UsuarioDep, bearer, cifrar_token, crear_sesion, requiere_rol

router = APIRouter(prefix="/usuarios")


@router.get("/", response_model=list[UsuariosPublico], dependencies=[requiere_rol("Administrador")])
def get_usuarios(session: SessionDep):
    return session.exec(select(Usuarios)).all()


@router.post("/", response_model=UsuariosPublico)
def create_usuario(usuario_data: UsuariosCreate, session: SessionDep):
    correo = usuario_data.correo.strip().lower()
    clave = usuario_data.clave.encode()

    if len(clave) > 72:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="La contraseña es muy larga"
        )
    if session.exec(select(Usuarios).where(Usuarios.correo == correo)).first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="El correo ya está registrado"
        )

    usuario = Usuarios(
        nombre=usuario_data.nombre,
        correo=correo,
        clave=bcrypt.hashpw(clave, bcrypt.gensalt()).decode(),
    )
    session.add(usuario)
    session.commit()
    session.refresh(usuario)
    return usuario


@router.post("/login")
def login(datos: UsuariosLogin, session: SessionDep):
    correo = datos.correo.strip().lower()
    clave = datos.clave.encode()
    usuario = session.exec(select(Usuarios).where(Usuarios.correo == correo)).first()

    if not usuario or len(clave) > 72 or not bcrypt.checkpw(clave, usuario.clave.encode()):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Correo o contraseña incorrectos"
        )
    return {"token": crear_sesion(usuario, session), "rol": usuario.rol}


@router.post("/logout")
def logout(
    usuario: UsuarioDep,
    session: SessionDep,
    credenciales: HTTPAuthorizationCredentials = Depends(bearer),
):
    sesion = session.exec(
        select(Sesiones).where(Sesiones.token == cifrar_token(credenciales.credentials))
    ).first()
    session.delete(sesion)
    session.commit()
    return {"mensaje": "Sesión cerrada"}


@router.patch("/{usuario_id}/rol", response_model=UsuariosPublico)
def cambiar_rol(
    usuario_id: int,
    datos: UsuariosRol,
    session: SessionDep,
    admin: Usuarios = requiere_rol("Administrador"),
):
    if usuario_id == admin.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="No puedes cambiar tu propio rol"
        )

    usuario = session.get(Usuarios, usuario_id)
    if not usuario:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="El usuario no fue encontrado"
        )

    usuario.rol = datos.rol
    session.add(usuario)
    session.commit()
    session.refresh(usuario)
    return usuario
