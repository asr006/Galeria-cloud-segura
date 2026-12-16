import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlmodel import select

from db import SessionDep
from models import Sesiones, Usuarios

bearer = HTTPBearer(auto_error=False)


def cifrar_token(token: str):
    return hashlib.sha256(token.encode()).hexdigest()


def crear_sesion(usuario: Usuarios, session):
    token = secrets.token_urlsafe(32)
    session.add(
        Sesiones(
            token=cifrar_token(token),
            usuario_id=usuario.id,
            expira=datetime.now(timezone.utc) + timedelta(hours=8),
        )
    )
    session.commit()
    return token


def usuario_actual(
    session: SessionDep,
    credenciales: HTTPAuthorizationCredentials | None = Depends(bearer),
):
    error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED, detail="Debes iniciar sesión"
    )
    if not credenciales:
        raise error

    sesion = session.exec(
        select(Sesiones).where(Sesiones.token == cifrar_token(credenciales.credentials))
    ).first()
    if not sesion or sesion.expira < datetime.now(timezone.utc):
        raise error

    usuario = session.get(Usuarios, sesion.usuario_id)
    if not usuario:
        raise error
    return usuario


UsuarioDep = Annotated[Usuarios, Depends(usuario_actual)]


def requiere_rol(*roles: str):
    def verificar(usuario: UsuarioDep):
        if usuario.rol not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, detail="No tienes permiso"
            )
        return usuario

    return Depends(verificar)
