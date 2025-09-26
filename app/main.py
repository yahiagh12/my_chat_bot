from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api import router

app = FastAPI()

# Configuration CORS
origins = [
    "http://localhost:3000",  # Adresse de votre application React en local
    "http://localhost:3000",  # Ajoutez ici l'URL de production si nécessaire
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,  # Autoriser ces origines
    allow_credentials=True,
    allow_methods=["*"],  # Autoriser toutes les méthodes (GET, POST, PUT, DELETE, etc.)
    allow_headers=["*"],  # Autoriser tous les headers
)

app.include_router(router)

@app.get("/")
async def read_root():
    return {"message": "Hello, world!"}
