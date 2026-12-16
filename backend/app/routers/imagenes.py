import uuid
from datetime import datetime

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError
from sqlmodel import select
from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status

from db import SessionDep
from models import Categorias, Imagenes
from seguridad import UsuarioDep, requiere_rol

BUCKET_IMAGENES = "galeria-cloud-segura-imagenes"
REGION = "us-east-1"
TAMANO_MAXIMO = 5 * 1024 * 1024
DURACION_LINK = 3600

s3 = boto3.client("s3", region_name=REGION, config=Config(signature_version="s3v4"))

router = APIRouter(prefix="/imagenes")


def detectar_tipo(contenido: bytes):
    if contenido.startswith(b"\xff\xd8\xff"):
        return "image/jpeg", ".jpg"
    if contenido.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png", ".png"
    if contenido[:4] == b"RIFF" and contenido[8:12] == b"WEBP":
        return "image/webp", ".webp"
    return None


def con_link(imagen: Imagenes):
    datos = imagen.model_dump()
    if not imagen.url.startswith("http"):
        try:
            datos["url"] = s3.generate_presigned_url(
                "get_object",
                Params={"Bucket": BUCKET_IMAGENES, "Key": imagen.url},
                ExpiresIn=DURACION_LINK,
            )
        except (BotoCoreError, ClientError):
            datos["url"] = ""
    return datos


@router.get("/")
def get_imagenes(session: SessionDep, usuario: UsuarioDep, categoria: str = ""):
    consulta = select(Imagenes)
    if categoria:
        consulta = consulta.where(Imagenes.categoria == categoria)
    return [con_link(imagen) for imagen in session.exec(consulta).all()]


@router.get("/{imagen_id}")
def get_imagen_by_id(imagen_id: int, session: SessionDep, usuario: UsuarioDep):
    imagen_db = session.get(Imagenes, imagen_id)
    if not imagen_db:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="La imagen no fue encontrada"
        )
    return con_link(imagen_db)


@router.post("/", dependencies=[requiere_rol("Administrador", "Editor")])
def create_imagen(
    session: SessionDep,
    titulo: str = Form(),
    categoria: str = Form(),
    descripcion: str = Form(),
    autor: str = Form(),
    archivo: UploadFile = File(),
):
    contenido = archivo.file.read(TAMANO_MAXIMO + 1)
    if len(contenido) > TAMANO_MAXIMO:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="La imagen no puede pesar más de 5 MB"
        )

    tipo = detectar_tipo(contenido)
    if not tipo:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Solo se permiten imágenes JPG, PNG o WEBP"
        )

    if not session.exec(select(Categorias).where(Categorias.nombre == categoria)).first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="La categoría no existe"
        )

    content_type, extension = tipo
    carpeta = categoria.replace("/", "-")
    nombre = f"{carpeta}/{uuid.uuid4().hex}{extension}"

    try:
        s3.put_object(
            Bucket=BUCKET_IMAGENES,
            Key=nombre,
            Body=contenido,
            ContentType=content_type,
        )
    except (BotoCoreError, ClientError):
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY, detail="No se pudo subir la imagen a S3"
        )

    imagen = Imagenes(
        titulo=titulo,
        categoria=categoria,
        descripcion=descripcion,
        url=nombre,
        autor=autor,
        fecha=datetime.now().strftime("%d/%m/%Y"),
    )
    session.add(imagen)
    session.commit()
    session.refresh(imagen)
    return con_link(imagen)
