from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers import categorias, imagenes, usuarios
from db import create_all_table


app = FastAPI(lifespan=create_all_table)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["*"],
    allow_private_network=True,
)

app.include_router(categorias.router)
app.include_router(imagenes.router)
app.include_router(usuarios.router)


@app.get("/")
def root():
    return {"mensaje": "API de Galeria Cloud"}
