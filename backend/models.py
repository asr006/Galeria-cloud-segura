from sqlmodel import Field, SQLModel


class Imagenes(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    titulo: str
    categoria: str
    descripcion: str
    url: str
    autor: str
    fecha: str


class ImagenesCreate(SQLModel):
    titulo: str
    categoria: str
    descripcion: str
    url: str
    autor: str


class Usuarios(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    nombre: str
    correo: str
    clave: str
    rol: str = "Usuario"
    estado: str = "Activo"


class UsuariosCreate(SQLModel):
    nombre: str
    correo: str
    clave: str


class UsuariosLogin(SQLModel):
    correo: str
    clave: str
