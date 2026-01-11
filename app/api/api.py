from fastapi import FastAPI
from app.api.endpoints import (
    personal_info
)

app = FastAPI()

app.include_router(personal_info.router)