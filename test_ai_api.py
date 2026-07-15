import json
import os
from typing import Any

import requests
from dotenv import load_dotenv


# ============================================================
# 환경변수 불러오기
# ============================================================

load_dotenv()

API_KEY = os.getenv("ELICE_API_KEY")
BASE_URL = os.getenv("ELICE_API_BASE_URL")

MODEL_NAME = "openai/gpt-5-mini"


if not API_KEY:
    raise RuntimeError(
        ".env 파일에 ELICE_API_KEY가 설정되지 않았습니다."
    )

if not BASE_URL:
    raise RuntimeError(
        ".env 파일에 ELICE_API_BASE_URL이 설정되지 않았습니다."
    )


API_URL = (
    f"{BASE_URL.rstrip('/')}/v1/chat/completions"
)


# ============================================================
# AI에게 전달할 검색 조건 추출 규칙
# ============================================================

SYSTEM_PROMPT = """
당신은 생존맵의 식당 검색 조건 추출기입니다.

사용자가 입력한 자연어 문장에서 아래 검색 조건만 추출하세요.

반환 필드:
- max_price: 최대 식사 금액. 정수 또는 null
- location: 서울특별시 자치구명. 문자열 또는 null
- category: 음식 카테고리. 문자열 또는 null
- min_rating: 최소 평점. 숫자 또는 null

규칙:
1. 실제 식당 이름이나 존재하지 않는 정보를 만들지 마세요.
2. 식당을 직접 추천하지 마세요.
3. 설명이나 인사말을 작성하지 마세요.
4. 반드시 JSON 객체 하나만 출력하세요.
5. 알 수 없는 조건은 null로 반환하세요.
6. 금액에는 쉼표나 '원'을 포함하지 말고 정수로 반환하세요.
7. '강남', '관악', '송파'처럼 구가 생략되면 각각
   '강남구', '관악구', '송파구'처럼 정규화하세요.
8. 평점이 언급되지 않았다면 min_rating은 null입니다.

반환 예시:
{
  "max_price": 7000,
  "location": "관악구",
  "category": "한식",
  "min_rating": null
}
""".strip()


# ============================================================
# AI 응답에서 JSON 부분만 추출
# ============================================================

def extract_json_object(
    content: str,
) -> dict[str, Any]:
    """
    AI가 JSON 앞뒤에 코드 블록이나 공백을 붙여도
    JSON 객체 부분을 찾아 파싱한다.
    """

    cleaned_content = content.strip()

    if cleaned_content.startswith("```"):
        cleaned_content = cleaned_content.replace(
            "```json",
            "",
            1,
        )

        cleaned_content = cleaned_content.replace(
            "```",
            "",
        )

        cleaned_content = cleaned_content.strip()

    start_index = cleaned_content.find("{")
    end_index = cleaned_content.rfind("}")

    if start_index == -1 or end_index == -1:
        raise ValueError(
            "AI 응답에서 JSON 객체를 찾을 수 없습니다."
        )

    json_text = cleaned_content[
        start_index : end_index + 1
    ]

    parsed_data = json.loads(json_text)

    if not isinstance(parsed_data, dict):
        raise ValueError(
            "AI 응답이 JSON 객체 형식이 아닙니다."
        )

    return parsed_data


# ============================================================
# 검색 조건 정규화 및 검증
# ============================================================

def normalize_conditions(
    raw_conditions: dict[str, Any],
) -> dict[str, Any]:
    """
    AI 응답의 값 형식을 검색 API에서 사용할 수 있도록
    정규화한다.
    """

    max_price = raw_conditions.get("max_price")
    location = raw_conditions.get("location")
    category = raw_conditions.get("category")
    min_rating = raw_conditions.get("min_rating")

    if max_price is not None:
        max_price = int(max_price)

        if max_price <= 0:
            max_price = None

    if location is not None:
        location = str(location).strip() or None

    if category is not None:
        category = str(category).strip() or None

    if min_rating is not None:
        min_rating = float(min_rating)

        if not 0 <= min_rating <= 5:
            min_rating = None

    return {
        "max_price": max_price,
        "location": location,
        "category": category,
        "min_rating": min_rating,
    }


# ============================================================
# Elice GPT API 호출
# ============================================================

def analyze_food_request(
    user_message: str,
) -> dict[str, Any]:
    """
    사용자의 자연어 입력을 생존맵 검색 조건으로 변환한다.
    """

    payload = {
        "model": MODEL_NAME,
        "messages": [
            {
                "role": "system",
                "content": SYSTEM_PROMPT,
            },
            {
                "role": "user",
                "content": user_message,
            },
        ],
        "max_completion_tokens": 1200,
    }

    headers = {
        "accept": "application/json",
        "content-type": "application/json",
        "Authorization": f"Bearer {API_KEY}",
    }

    response = requests.post(
        API_URL,
        json=payload,
        headers=headers,
        timeout=90,
    )

    print(
        "HTTP 상태 코드:",
        response.status_code,
    )

    if not response.ok:
        print("오류 응답:")
        print(response.text)

    response.raise_for_status()

    result = response.json()

    choices = result.get("choices")

    if not choices:
        raise ValueError(
            "API 응답에 choices 데이터가 없습니다."
        )

    first_choice = choices[0]
    message = first_choice.get("message", {})
    content = message.get("content", "")
    finish_reason = first_choice.get(
        "finish_reason"
    )

    if not content:
        if finish_reason == "length":
            raise ValueError(
                "출력 토큰 한도가 부족해 "
                "AI 응답이 비어 있습니다."
            )

        raise ValueError(
            "AI가 빈 응답을 반환했습니다."
        )

    raw_conditions = extract_json_object(content)

    return normalize_conditions(raw_conditions)


# ============================================================
# 단독 실행 테스트
# ============================================================

def main() -> None:
    user_message = (
        "관악구에서 7000원 이하이고 "
        "평점 4점 이상인 한식을 추천해주세요."
    )

    print("사용자 요청:")
    print(user_message)

    try:
        conditions = analyze_food_request(
            user_message
        )

        print("\n추출된 검색 조건:")

        print(
            json.dumps(
                conditions,
                ensure_ascii=False,
                indent=2,
            )
        )

    except requests.Timeout:
        print(
            "\nAPI 응답 시간이 초과되었습니다."
        )

    except requests.HTTPError as error:
        print("\nAPI 요청이 실패했습니다.")
        print(error)

    except requests.RequestException as error:
        print(
            "\n네트워크 요청 중 오류가 발생했습니다."
        )
        print(error)

    except (
        json.JSONDecodeError,
        ValueError,
        TypeError,
    ) as error:
        print(
            "\nAI 응답 처리 중 오류가 발생했습니다."
        )
        print(error)


if __name__ == "__main__":
    main()