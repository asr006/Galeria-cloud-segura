import string
from datetime import timedelta

import bcrypt
from sqlmodel import select
from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials

from auditoria import registrar
from config import LOCKOUT_DURATION_MINUTES, MAX_LOGIN_ATTEMPTS
from db import SessionDep
from models import Usuarios, UsuariosCreate, UsuariosLogin, UsuariosPublico, UsuariosRol
from seguridad import UsuarioDep, ahora_utc, bearer, buscar_sesion, crear_sesion, requiere_rol

router = APIRouter(prefix="/usuarios")

LONGITUD_MINIMA = 10
MENSAJE_BLOQUEO = f"Cuenta bloqueada temporalmente por {LOCKOUT_DURATION_MINUTES} minutos"


def validar_clave(clave: str):
    if (
        len(clave) < LONGITUD_MINIMA
        or not any(c.isalpha() for c in clave)
        or not any(c.isdigit() for c in clave)
        or not any(c in string.punctuation for c in clave)
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="La contraseña debe tener mínimo 10 caracteres, con letras, números y un símbolo",
        )
    if len(clave.encode()) > 72:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="La contraseña es muy larga"
        )


@router.get("/", response_model=list[UsuariosPublico], dependencies=[requiere_rol("Administrador")])
def get_usuarios(session: SessionDep):
    return session.exec(select(Usuarios)).all()


@router.post("/", response_model=UsuariosPublico)
def create_usuario(usuario_data: UsuariosCreate, session: SessionDep, request: Request):
    correo = usuario_data.correo.strip().lower()
    validar_clave(usuario_data.clave)

    if session.exec(select(Usuarios).where(Usuarios.correo == correo)).first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="El correo ya está registrado"
        )

    usuario = Usuarios(
        nombre=usuario_data.nombre,
        correo=correo,
        clave=bcrypt.hashpw(usuario_data.clave.encode(), bcrypt.gensalt(rounds=12)).decode(),
    )
    session.add(usuario)
    session.commit()
    session.refresh(usuario)
    registrar("USER_CREATED", request, user=correo, status=200)
    return usuario


@router.post("/login")
def login(datos: UsuariosLogin, session: SessionDep, request: Request):
    correo = datos.correo.strip().lower()
    clave = datos.clave.encode()
    usuario = session.exec(select(Usuarios).where(Usuarios.correo == correo)).first()
    ahora = ahora_utc()

    if usuario and usuario.bloqueado_hasta and usuario.bloqueado_hasta > ahora:
        registrar("LOGIN_BLOCKED", request, user=correo, status=429)
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=MENSAJE_BLOQUEO)

    if not usuario or len(clave) > 72 or not bcrypt.checkpw(clave, usuario.clave.encode()):
        if usuario:
            usuario.intentos_fallidos += 1
            if usuario.intentos_fallidos >= MAX_LOGIN_ATTEMPTS:
                usuario.intentos_fallidos = 0
                usuario.bloqueado_hasta = ahora + timedelta(minutes=LOCKOUT_DURATION_MINUTES)
                registrar("ACCOUNT_LOCKOUT", request, user=correo, status=429)
            session.add(usuario)
            session.commit()
        registrar("LOGIN_FAILED", request, user=correo, status=401)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Correo o contraseña incorrectos"
        )

    usuario.intentos_fallidos = 0
    usuario.bloqueado_hasta = None
    session.add(usuario)
    session.commit()
    registrar("LOGIN_SUCCESS", request, user=correo, role=usuario.rol, status=200)
    return {"token": crear_sesion(usuario, session), "rol": usuario.rol}


@router.post("/logout")
def logout(
    usuario: UsuarioDep,
    session: SessionDep,
    request: Request,
    credenciales: HTTPAuthorizationCredentials = Depends(bearer),
):
    sesion = buscar_sesion(credenciales.credentials, session)
    if sesion:
        session.delete(sesion)
        session.commit()
    registrar("LOGOUT", request, user=usuario.correo, status=200)
    return {"mensaje": "Sesión cerrada"}


@router.patch("/{usuario_id}/rol", response_model=UsuariosPublico)
def cambiar_rol(
    usuario_id: int,
    datos: UsuariosRol,
    session: SessionDep,
    request: Request,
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

    anterior = usuario.rol
    usuario.rol = datos.rol
    session.add(usuario)
    session.commit()
    session.refresh(usuario)
    registrar(
        "ROLE_CHANGED", request, user=admin.correo, target=usuario.correo,
        old_role=anterior, new_role=datos.rol, status=200,
    )
    return usuario
