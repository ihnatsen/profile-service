import pytest

from app.api.schemas.city import CityListResponse


@pytest.mark.parametrize(
    "cities",
    [
        ["Wabienice", "Walce", "Warszawa"],
        ["Wadowice", "Walce", "Warszawa"],
        [],
    ],
)
def test_cities_value_is_preserved(cities):
    response = CityListResponse(cities=cities)
    assert response.cities == cities


@pytest.mark.parametrize(
    "cities",
    [
        ["Wabienice", "Walce", "Warszawa"],
        ["Wadowice", "Walce", "Warszawa"],
        ["Wabienice", "Waganiec", "Wagrowiec", "Walce", "Warszawa"],
    ],
)
def test_serialized_json_shape_exact(cities):
    response = CityListResponse(cities=cities)
    serialized = response.model_dump()

    assert set(serialized.keys()) == {"cities"}
    assert serialized["cities"] == cities
    assert isinstance(serialized["cities"], list)
    assert all(isinstance(city, str) for city in serialized["cities"])
    assert "count" not in serialized
    assert "data" not in serialized
