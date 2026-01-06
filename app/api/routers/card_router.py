from fastapi import APIRouter

router = APIRouter(prefix="/cards", tags=["cards"])


@router.get("/")
async def get_cards():
    return {"message": "cards placeholder"}
