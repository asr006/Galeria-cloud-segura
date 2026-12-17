import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlmodel import select

from auditoria import registrar
from config import JWT_EXPIRE_MINUTES, JWT_SECRET_KEY
from db import SessionDep
from models import Sesiones, Usuarios

ALGORITMO = "HS256"

bearer = HTTPBearer(auto_error=False)


def cifrar_token(token: str):
    return hashlib.sha256(token.encode()).hexdigest()


def ahora_utc():
    return datetime.now(timezone.utc)


def crear_sesion(usuario: Usuarios, session):
    jti = secrets.token_urlsafe(16)
    emitido = datetime.now(timezone.utc)
    expira = emitido + timedelta(minutes=JWT_EXPIRE_MINUTES)
    session.add(
        Sesiones(
            token=cifrar_token(jti),
            usuario_id=usuario.id,
            expira=expira,
        )
    )
    session.commit()
    return jwt.encode(
        {"sub": str(usuario.id), "rol": usuario.rol, "jti": jti, "iat": emitido, "exp": expira},
        JWT_SECRET_KEY,
        algorithm=ALGORITMO,
    )


def buscar_sesion(token: str, session):
    try:
        datos = jwt.decode(token, JWT_SECRET_KEY, algorithms=[ALGORITMO])
    except jwt.PyJWTError:
        return None
    return session.exec(
        select(Sesiones).where(Sesiones.token == cifrar_token(datos.get("jti", "")))
    ).first()


def usuario_actual(
    session: SessionDep,
    credenciales: HTTPAuthorizationCredentials | None = Depends(bearer),
):
    error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED, detail="Debes iniciar sesión"
    )
    if not credenciales:
        raise error

    sesion = buscar_sesion(credenciales.credentials, session)
    if not sesion:
        raise error

    usuario = session.get(Usuarios, sesion.usuario_id)
    if not usuario:
        raise error
    return usuario


UsuarioDep = Annotated[Usuarios, Depends(usuario_actual)]


def requiere_rol(*roles: str):
    def verificar(usuario: UsuarioDep, request: Request):
        if usuario.rol not in roles:
            registrar(
                "RBAC_DENIED",
                request,
                user=usuario.correo,
                role=usuario.rol,
                endpoint=f"{request.method} {request.url.path}",
                status=403,
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Acceso denegado: se requiere rol {' o '.join(roles)} para esta operación",
            )
        return usuario

    return Depends(verificar)
