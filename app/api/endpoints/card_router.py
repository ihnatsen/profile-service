from fastapi import APIRouter

router = APIRouter(tags=["profiles"])


@router.get("/")
async def get_profiles():
    return {"message": "profiles placeholder"}
