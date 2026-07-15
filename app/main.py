from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.ai_service import (
    AIServiceError,
    analyze_food_request,
)
from app.database import (
    get_filter_options,
    get_restaurant_by_id,
    get_restaurants,
    init_database,
)
from app.seed import seed_database


BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"
UPLOAD_DIR = BASE_DIR / "uploads"

UPLOAD_DIR.mkdir(exist_ok=True)


class RestaurantResponse(BaseModel):
    id: int
    name: str
    category: str
    address: str
    location: str
    latitude: float
    longitude: float
    menu_name: str
    price: int
    rating: float
    description: str | None = None


class FilterOptionsResponse(BaseModel):
    categories: list[str]
    locations: list[str]


class AIRecommendRequest(BaseModel):
    message: str = Field(
        min_length=2,
        max_length=300,
        description="사용자의 자연어 식사 요청",
    )


class AISearchConditionsResponse(BaseModel):
    max_price: int | None = None
    location: str | None = None
    category: str | None = None
    min_rating: float | None = None


class AIRecommendResponse(BaseModel):
    original_message: str
    conditions: AISearchConditionsResponse
    matched_count: int
    recommendations: list[RestaurantResponse]
    summary: str


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    서버 시작 시 데이터베이스와 샘플 데이터를 준비한다.
    """
    init_database()
    seed_database()

    yield


app = FastAPI(
    title="생존맵 API",
    description=(
        "사용자가 설정한 예산 이하의 식당을 검색하고 "
        "AI가 자연어 요청을 분석하는 토이프로젝트 API"
    ),
    version="1.1.0",
    lifespan=lifespan,
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:8000",
        "http://localhost:8000",
        "http://127.0.0.1:5500",
        "http://localhost:5500",
    ],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.mount(
    "/static",
    StaticFiles(directory=STATIC_DIR),
    name="static",
)


def build_ai_summary(
    conditions: dict,
    matched_count: int,
    displayed_count: int,
) -> str:
    """
    AI가 해석한 검색 조건과 결과 개수를 설명한다.
    """
    condition_parts: list[str] = []

    if conditions.get("location"):
        condition_parts.append(
            conditions["location"]
        )

    if conditions.get("max_price") is not None:
        formatted_price = (
            f"{conditions['max_price']:,}원 이하"
        )
        condition_parts.append(formatted_price)

    if conditions.get("category"):
        condition_parts.append(
            conditions["category"]
        )

    if conditions.get("min_rating") is not None:
        condition_parts.append(
            f"평점 {conditions['min_rating']:.1f}점 이상"
        )

    if condition_parts:
        condition_text = ", ".join(condition_parts)
    else:
        condition_text = "별도의 제한이 없는 조건"

    if matched_count == 0:
        return (
            f"AI가 요청을 '{condition_text}'으로 해석했지만, "
            "조건에 맞는 식당을 찾지 못했습니다."
        )

    return (
        f"AI가 요청을 '{condition_text}'으로 해석했습니다. "
        f"총 {matched_count}개 중 {displayed_count}개를 "
        "지도와 목록에 표시했습니다."
    )


@app.get(
    "/",
    include_in_schema=False,
)
def read_index() -> FileResponse:
    """
    메인 HTML 화면을 반환한다.
    """
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/health")
def health_check() -> dict[str, str]:
    """
    서버 정상 작동 여부를 확인한다.
    """
    return {
        "status": "ok",
        "message": "생존맵 서버가 정상 작동 중입니다.",
    }


@app.get(
    "/api/restaurants",
    response_model=list[RestaurantResponse],
)
def read_restaurants(
    max_price: int | None = Query(
        default=None,
        gt=0,
        description="사용자가 설정한 최대 식사 금액",
    ),
    category: str | None = Query(
        default=None,
        description="음식 카테고리",
    ),
    location: str | None = Query(
        default=None,
        description="서울 자치구",
    ),
    min_rating: float | None = Query(
        default=None,
        ge=0,
        le=5,
        description="최소 평점",
    ),
) -> list[dict]:
    """
    조건에 맞는 식당 목록을 조회한다.
    """
    return get_restaurants(
        max_price=max_price,
        category=category,
        location=location,
        min_rating=min_rating,
    )


@app.get(
    "/api/restaurants/options",
    response_model=FilterOptionsResponse,
)
def read_filter_options() -> dict[str, list[str]]:
    """
    화면 필터에 사용할 카테고리와 지역 목록을 조회한다.
    """
    return get_filter_options()


@app.post(
    "/api/ai/recommend",
    response_model=AIRecommendResponse,
)
def recommend_restaurants_with_ai(
    request: AIRecommendRequest,
) -> dict:
    """
    자연어 요청을 검색 조건으로 변환한 뒤
    실제 SQLite 데이터에서 식당을 추천한다.
    """
    filter_options = get_filter_options()

    try:
        conditions = analyze_food_request(
            user_message=request.message,
            allowed_locations=(
                filter_options["locations"]
            ),
            allowed_categories=(
                filter_options["categories"]
            ),
        )
    except AIServiceError as error:
        raise HTTPException(
            status_code=502,
            detail=str(error),
        ) from error

    matched_restaurants = get_restaurants(
        max_price=conditions["max_price"],
        category=conditions["category"],
        location=conditions["location"],
        min_rating=conditions["min_rating"],
    )

    recommendations = matched_restaurants[:5]

    summary = build_ai_summary(
        conditions=conditions,
        matched_count=len(matched_restaurants),
        displayed_count=len(recommendations),
    )

    return {
        "original_message": request.message,
        "conditions": conditions,
        "matched_count": len(matched_restaurants),
        "recommendations": recommendations,
        "summary": summary,
    }


@app.get(
    "/api/restaurants/{restaurant_id}",
    response_model=RestaurantResponse,
)
def read_restaurant(
    restaurant_id: int,
) -> dict:
    """
    식당 상세 정보를 조회한다.
    """
    restaurant = get_restaurant_by_id(
        restaurant_id
    )

    if restaurant is None:
        raise HTTPException(
            status_code=404,
            detail="해당 식당을 찾을 수 없습니다.",
        )

    return restaurant