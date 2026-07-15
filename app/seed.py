import random
import sys

from app.database import get_connection, init_database


SAMPLE_COUNT = 1000
RANDOM_SEED = 20260714


# 서울 25개 자치구별 샘플 데이터 생성 기준 좌표
# 정확한 식당 주소가 아니라 토이프로젝트용 위치 분산 기준점이다.
SEOUL_DISTRICTS = [
    ("종로구", 37.5735, 126.9790),
    ("중구", 37.5641, 126.9979),
    ("용산구", 37.5326, 126.9900),
    ("성동구", 37.5633, 127.0371),
    ("광진구", 37.5384, 127.0822),
    ("동대문구", 37.5744, 127.0396),
    ("중랑구", 37.6063, 127.0928),
    ("성북구", 37.5894, 127.0167),
    ("강북구", 37.6396, 127.0257),
    ("도봉구", 37.6688, 127.0471),
    ("노원구", 37.6542, 127.0568),
    ("은평구", 37.6027, 126.9291),
    ("서대문구", 37.5791, 126.9368),
    ("마포구", 37.5663, 126.9019),
    ("양천구", 37.5170, 126.8666),
    ("강서구", 37.5509, 126.8495),
    ("구로구", 37.4955, 126.8874),
    ("금천구", 37.4569, 126.8955),
    ("영등포구", 37.5264, 126.8962),
    ("동작구", 37.5124, 126.9393),
    ("관악구", 37.4784, 126.9516),
    ("서초구", 37.4837, 127.0324),
    ("강남구", 37.5172, 127.0473),
    ("송파구", 37.5146, 127.1060),
    ("강동구", 37.5301, 127.1238),
]


MENU_DATA = {
    "한식": [
        "제육백반",
        "불고기백반",
        "비빔밥",
        "김치볶음밥",
        "돼지불백",
    ],
    "분식": [
        "떡볶이 세트",
        "김밥",
        "라볶이",
        "쫄면",
        "순대 세트",
    ],
    "중식": [
        "짜장면",
        "짬뽕",
        "볶음밥",
        "잡채밥",
        "마파두부덮밥",
    ],
    "일식": [
        "카레라이스",
        "가츠동",
        "규동",
        "우동",
        "돈코츠라멘",
    ],
    "양식": [
        "토마토파스타",
        "크림파스타",
        "오므라이스",
        "함박스테이크",
        "버섯리조또",
    ],
    "국밥": [
        "돼지국밥",
        "순대국밥",
        "소고기국밥",
        "콩나물국밥",
        "뼈해장국",
    ],
    "찌개": [
        "김치찌개",
        "된장찌개",
        "순두부찌개",
        "부대찌개",
        "청국장",
    ],
    "덮밥": [
        "제육덮밥",
        "치킨마요덮밥",
        "참치마요덮밥",
        "불고기덮밥",
        "오징어덮밥",
    ],
    "면요리": [
        "잔치국수",
        "비빔국수",
        "칼국수",
        "수제비",
        "냉면",
    ],
    "도시락": [
        "제육도시락",
        "불고기도시락",
        "치킨도시락",
        "돈가스도시락",
        "참치도시락",
    ],
    "샌드위치": [
        "에그샌드위치",
        "햄치즈샌드위치",
        "치킨샌드위치",
        "참치샌드위치",
        "채소샌드위치",
    ],
    "샐러드": [
        "닭가슴살샐러드",
        "두부샐러드",
        "에그샐러드",
        "리코타샐러드",
        "참치샐러드",
    ],
    "버거": [
        "불고기버거",
        "치킨버거",
        "새우버거",
        "치즈버거",
        "채소버거",
    ],
    "치킨": [
        "후라이드치킨",
        "양념치킨",
        "간장치킨",
        "닭강정",
        "치킨텐더",
    ],
    "피자": [
        "치즈피자",
        "페퍼로니피자",
        "고구마피자",
        "불고기피자",
        "채소피자",
    ],
    "베트남식": [
        "소고기쌀국수",
        "닭고기쌀국수",
        "분짜",
        "볶음쌀국수",
        "반미",
    ],
    "태국식": [
        "팟타이",
        "카오팟",
        "그린커리",
        "팟카파오",
        "똠얌볶음밥",
    ],
    "인도식": [
        "치킨커리",
        "달커리",
        "탄두리덮밥",
        "버터치킨커리",
        "채소커리",
    ],
    "멕시칸": [
        "치킨타코",
        "비프타코",
        "부리토",
        "퀘사디아",
        "나초플레이트",
    ],
    "중동식": [
        "치킨케밥",
        "팔라펠",
        "후무스플레이트",
        "샤와르마",
        "케밥라이스",
    ],
    "채식": [
        "두부덮밥",
        "버섯비빔밥",
        "채소카레",
        "콩고기덮밥",
        "비건볶음밥",
    ],
    "퓨전": [
        "김치크림파스타",
        "불고기타코",
        "마라크림우동",
        "치즈제육덮밥",
        "고추장파스타",
    ],
    "죽": [
        "소고기죽",
        "야채죽",
        "참치죽",
        "버섯죽",
        "닭죽",
    ],
    "토스트": [
        "햄치즈토스트",
        "에그토스트",
        "감자토스트",
        "불고기토스트",
        "채소토스트",
    ],
    "돈가스": [
        "등심돈가스",
        "치즈돈가스",
        "고구마돈가스",
        "카레돈가스",
        "매운돈가스",
    ],
}


STORE_PREFIXES = [
    "알뜰",
    "든든",
    "한끼",
    "생존",
    "푸짐",
    "행복",
    "가성비",
    "오늘",
    "소담",
    "정성",
    "착한",
    "매일",
    "우리",
    "골목",
    "청춘",
]


def create_sample_restaurants(
    count: int = SAMPLE_COUNT,
) -> list[dict]:
    """
    서울 25개 자치구에 분산된 가상 식당 데이터를 생성한다.

    가격 범위:
    - 최소 5,000원
    - 최대 10,000원
    - 100원 단위
    """
    random_generator = random.Random(RANDOM_SEED)

    categories = list(MENU_DATA.keys())
    restaurants: list[dict] = []

    for index in range(count):
        district, center_latitude, center_longitude = (
            random_generator.choice(SEOUL_DISTRICTS)
        )

        category = random_generator.choice(categories)
        menu_name = random_generator.choice(
            MENU_DATA[category]
        )

        store_prefix = random_generator.choice(
            STORE_PREFIXES
        )

        # 자치구 기준 좌표 주변 약 600m 범위에 임의 배치
        latitude = (
            center_latitude
            + random_generator.uniform(-0.006, 0.006)
        )

        longitude = (
            center_longitude
            + random_generator.uniform(-0.006, 0.006)
        )

        # 5,000원 이상 10,000원 이하
        price = random_generator.randint(50, 100) * 100

        rating = round(
            random_generator.uniform(3.0, 5.0),
            1,
        )

        road_number = random_generator.randint(1, 300)
        building_number = random_generator.randint(1, 50)

        restaurant = {
            "name": (
                f"{district.removesuffix('구')} "
                f"{store_prefix}{menu_name} "
                f"{index + 1:04d}호점"
            ),
            "category": category,
            "address": (
                f"서울특별시 {district} "
                f"샘플로 {road_number}-{building_number}"
            ),
            "location": district,
            "latitude": round(latitude, 6),
            "longitude": round(longitude, 6),
            "menu_name": menu_name,
            "price": price,
            "rating": rating,
            "description": (
                "생존맵 기능 테스트를 위해 자동 생성된 "
                "가상 식당 데이터입니다."
            ),
        }

        restaurants.append(restaurant)

    return restaurants


def seed_database(
    force_reset: bool = False,
) -> int:
    """
    샘플 식당 데이터를 데이터베이스에 등록한다.

    force_reset=False:
    - 기존 데이터가 있으면 변경하지 않는다.

    force_reset=True:
    - 기존 식당 데이터를 삭제하고
      샘플 식당 1,000개를 다시 생성한다.
    """
    init_database()

    with get_connection() as connection:
        current_count = connection.execute(
            """
            SELECT COUNT(*) AS count
            FROM restaurants
            """
        ).fetchone()["count"]

        if current_count > 0 and not force_reset:
            return 0

        if force_reset:
            connection.execute(
                "DELETE FROM restaurants"
            )

            connection.execute(
                """
                DELETE FROM sqlite_sequence
                WHERE name = 'restaurants'
                """
            )

        sample_restaurants = create_sample_restaurants()

        insert_sql = """
        INSERT INTO restaurants (
            name,
            category,
            address,
            location,
            latitude,
            longitude,
            menu_name,
            price,
            rating,
            description
        )
        VALUES (
            :name,
            :category,
            :address,
            :location,
            :latitude,
            :longitude,
            :menu_name,
            :price,
            :rating,
            :description
        )
        """

        connection.executemany(
            insert_sql,
            sample_restaurants,
        )

        connection.commit()

    return len(sample_restaurants)


if __name__ == "__main__":
    should_reset = "--reset" in sys.argv

    inserted_count = seed_database(
        force_reset=should_reset
    )

    if inserted_count == 0:
        print(
            "기존 식당 데이터가 있어 "
            "샘플 데이터를 추가하지 않았습니다."
        )
    else:
        print(
            f"샘플 식당 {inserted_count}개를 등록했습니다."
        )