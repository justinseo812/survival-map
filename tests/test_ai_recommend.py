from fastapi.testclient import TestClient

import app.main as main_module
from app.main import app


def test_ai_recommend_endpoint(
    monkeypatch,
):
    def mock_analyze_food_request(
        user_message,
        allowed_locations,
        allowed_categories,
    ):
        return {
            "max_price": 10000,
            "location": None,
            "category": None,
            "min_rating": None,
        }

    monkeypatch.setattr(
        main_module,
        "analyze_food_request",
        mock_analyze_food_request,
    )

    with TestClient(app) as client:
        response = client.post(
            "/api/ai/recommend",
            json={
                "message": (
                    "서울에서 만 원 이하의 "
                    "식당을 추천해주세요."
                )
            },
        )

    assert response.status_code == 200

    result = response.json()

    assert result["conditions"]["max_price"] == 10000
    assert result["matched_count"] > 0
    assert len(result["recommendations"]) == 5

    for restaurant in result["recommendations"]:
        assert restaurant["price"] <= 10000