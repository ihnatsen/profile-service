from fastapi import FastAPI
from app.api.routers.card_router import router as card_router
from app.api.api import api_router as auth_user

app = FastAPI()

app.include_router(card_router)
app.include_router(auth_user)
