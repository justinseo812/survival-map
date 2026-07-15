import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_health_check(client: TestClient):
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_get_all_restaurants(client: TestClient):
    response = client.get("/api/restaurants")

    assert response.status_code == 200

    restaurants = response.json()

    assert isinstance(restaurants, list)
    assert len(restaurants) > 0


def test_filter_restaurants_by_max_price(
    client: TestClient,
):
    response = client.get(
        "/api/restaurants?max_price=5000"
    )

    assert response.status_code == 200

    restaurants = response.json()

    assert len(restaurants) > 0

    for restaurant in restaurants:
        assert restaurant["price"] <= 5000


def test_filter_restaurants_by_category(
    client: TestClient,
):
    response = client.get(
        "/api/restaurants?category=한식"
    )

    assert response.status_code == 200

    restaurants = response.json()

    for restaurant in restaurants:
        assert restaurant["category"] == "한식"


def test_filter_restaurants_by_rating(
    client: TestClient,
):
    response = client.get(
        "/api/restaurants?min_rating=4.5"
    )

    assert response.status_code == 200

    restaurants = response.json()

    for restaurant in restaurants:
        assert restaurant["rating"] >= 4.5


def test_invalid_max_price(client: TestClient):
    response = client.get(
        "/api/restaurants?max_price=0"
    )

    assert response.status_code == 422


def test_restaurant_not_found(client: TestClient):
    response = client.get(
        "/api/restaurants/999999"
    )

    assert response.status_code == 404

def test_sample_data_count_and_price_range(
    client: TestClient,
):
    response = client.get("/api/restaurants")

    assert response.status_code == 200

    restaurants = response.json()

    assert len(restaurants) == 1000

    for restaurant in restaurants:
        assert 5000 <= restaurant["price"] <= 10000
        assert restaurant["location"].endswith("구")