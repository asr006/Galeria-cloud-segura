from datetime import datetime
from typing import Literal

from sqlmodel import Field, SQLModel


class Categorias(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    nombre: str = Field(unique=True)


class CategoriasCreate(SQLModel):
    nombre: str = Field(min_length=1, max_length=50)


class Imagenes(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    titulo: str
    categoria: str
    descripcion: str
    url: str
    autor: str
    fecha: str


class Usuarios(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    nombre: str
    correo: str
    clave: str
    rol: str = "Visitante"
    estado: str = "Activo"
    intentos_fallidos: int = 0
    bloqueado_hasta: datetime | None = None


class Sesiones(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    token: str = Field(unique=True, index=True)
    usuario_id: int = Field(foreign_key="usuarios.id")
    expira: datetime


class UsuariosCreate(SQLModel):
    nombre: str
    correo: str
    clave: str


class UsuariosLogin(SQLModel):
    correo: str
    clave: str


class UsuariosRol(SQLModel):
    rol: Literal["Administrador", "Editor", "Visitante"]


class UsuariosPublico(SQLModel):
    id: int
    nombre: str
    correo: str
    rol: str
    estado: str
