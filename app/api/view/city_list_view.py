from fastapi import APIRouter, Query
from starlette import status
from app.api.services.city_list import get_cities_by_prefix
from app.api.schemas.city import CityListResponse

router = APIRouter(prefix="/api/address/cities", tags=["City"])


@router.get(
    "",
    response_model=CityListResponse,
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
        404: {"description": "No cities found for given prefix"},
        500: {"description": "Internal server error"},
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
) -> CityListResponse:
    cities = await get_cities_by_prefix(prefix)

    return CityListResponse(
        count=len(cities),
        data=cities,
    )
