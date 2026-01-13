from fastapi import APIRouter, Query
from app.api.services.city_list import get_cities_by_prefix
from starlette import status

router = APIRouter(prefix="/cities", tags=["City"])


@router.get(
    "/",
    status_code=status.HTTP_200_OK,
    responses={
        200: {
            "description": "Cities found",
            "content": {
                "application/json": {
                    "example": {
                        "count": 3,
                        "data": ["Wadowice", "Walce", "Warszawa"]
                    }
                }
            },
        },
        404: {
            "description": "No cities found for given prefix",
        },
        500: {
            "description": "Internal server error",
        },
    },
)
async def get_cities(
    prefix: str = Query(
        ...,
        min_length=1,
        max_length=50,
        description="City name prefix (case-insensitive)",
        example="Wa",
    ),
):
    cities = await get_cities_by_prefix(prefix)

    return {
        "count": len(cities),
        "data": cities,
    }
