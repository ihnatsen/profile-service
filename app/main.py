from fastapi import FastAPI
from cards.app.routers.card_router import router as card_router

app = FastAPI()

app.include_router(card_router)
