import json
import os
from typing import Any

import requests
from dotenv import load_dotenv


load_dotenv()


DEFAULT_MODEL_NAME = "openai/gpt-5-mini"


class AIServiceError(RuntimeError):
    """AI API 호출 및 응답 처리 오류입니다."""


def get_api_settings() -> tuple[str, str, str]:
    """환경변수에서 AI API 설정을 불러옵니다."""

    api_key = os.getenv("ELICE_API_KEY")
    base_url = os.getenv("ELICE_API_BASE_URL")
    model_name = os.getenv(
        "ELICE_MODEL_NAME",
        DEFAULT_MODEL_NAME,
    )

    if not api_key:
        raise AIServiceError(
            ".env 파일에 ELICE_API_KEY가 설정되지 않았습니다."
        )

    if not base_url:
        raise AIServiceError(
            ".env 파일에 ELICE_API_BASE_URL이 설정되지 않았습니다."
        )

    api_url = (
        f"{base_url.rstrip('/')}/v1/chat/completions"
    )

    return api_key, api_url, model_name


def build_system_prompt(
    allowed_locations: list[str],
    allowed_categories: list[str],
) -> str:
    """생존맵 검색 조건 추출 프롬프트를 생성합니다."""

    locations_text = ", ".join(allowed_locations)
    categories_text = ", ".join(allowed_categories)

    return f"""
당신은 생존맵의 식당 검색 조건 추출기입니다.

사용자의 자연어 요청에서 검색 조건만 추출하세요.

반드시 아래 형식의 JSON 객체 하나만 출력하세요.

{{
  "max_price": 정수 또는 null,
  "location": 문자열 또는 null,
  "category": 문자열 또는 null,
  "min_rating": 숫자 또는 null
}}

사용 가능한 서울 지역:
{locations_text}

사용 가능한 음식 카테고리:
{categories_text}

규칙:
1. 설명, 인사말, 마크다운을 출력하지 마세요.
2. 실제 식당이나 메뉴를 직접 추천하지 마세요.
3. 반드시 JSON 객체 하나만 출력하세요.
4. 알 수 없는 조건은 null로 반환하세요.
5. 금액은 쉼표와 '원'을 제외한 정수로 반환하세요.
6. '관악', '강남', '송파'처럼 구가 생략되면
   각각 '관악구', '강남구', '송파구'로 변환하세요.
7. location은 사용 가능한 지역 중 하나만 반환하세요.
8. category는 사용 가능한 카테고리 중 하나만 반환하세요.
9. 평점이 언급되지 않았다면 null을 반환하세요.
10. '평점 높은 곳'처럼 숫자가 없다면 4.0을 반환하세요.
""".strip()


def extract_json_object(
    content: str,
) -> dict[str, Any]:
    """AI 응답에서 JSON 객체를 추출합니다."""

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
        raise AIServiceError(
            "AI 응답에서 JSON 객체를 찾을 수 없습니다."
        )

    json_text = cleaned_content[
        start_index : end_index + 1
    ]

    try:
        result = json.loads(json_text)
    except json.JSONDecodeError as error:
        raise AIServiceError(
            "AI가 올바르지 않은 JSON을 반환했습니다."
        ) from error

    if not isinstance(result, dict):
        raise AIServiceError(
            "AI 응답이 JSON 객체 형식이 아닙니다."
        )

    return result


def normalize_text(value: str) -> str:
    """검색 옵션 비교용 문자열로 변환합니다."""

    return value.replace(" ", "").strip().lower()


def match_allowed_option(
    value: Any,
    allowed_options: list[str],
) -> str | None:
    """AI의 값을 실제 DB 필터 값과 연결합니다."""

    if value is None:
        return None

    text_value = str(value).strip()

    if not text_value:
        return None

    normalized_value = normalize_text(text_value)

    for option in allowed_options:
        if normalize_text(option) == normalized_value:
            return option

    for option in allowed_options:
        normalized_option = normalize_text(option)

        if (
            normalized_value in normalized_option
            or normalized_option in normalized_value
        ):
            return option

    return None


def parse_integer(value: Any) -> int | None:
    """AI가 반환한 가격을 정수로 변환합니다."""

    if value is None:
        return None

    if isinstance(value, str):
        value = (
            value.replace(",", "")
            .replace("원", "")
            .strip()
        )

    try:
        parsed_value = int(float(value))
    except (TypeError, ValueError):
        return None

    if parsed_value <= 0:
        return None

    return parsed_value


def parse_rating(value: Any) -> float | None:
    """AI가 반환한 평점을 0~5 범위로 변환합니다."""

    if value is None:
        return None

    if isinstance(value, str):
        value = (
            value.replace("점", "")
            .replace("이상", "")
            .strip()
        )

    try:
        parsed_value = float(value)
    except (TypeError, ValueError):
        return None

    if not 0 <= parsed_value <= 5:
        return None

    return parsed_value


def normalize_conditions(
    raw_conditions: dict[str, Any],
    allowed_locations: list[str],
    allowed_categories: list[str],
) -> dict[str, Any]:
    """AI 응답을 실제 검색 조건으로 변환합니다."""

    return {
        "max_price": parse_integer(
            raw_conditions.get("max_price")
        ),
        "location": match_allowed_option(
            raw_conditions.get("location"),
            allowed_locations,
        ),
        "category": match_allowed_option(
            raw_conditions.get("category"),
            allowed_categories,
        ),
        "min_rating": parse_rating(
            raw_conditions.get("min_rating")
        ),
    }


def analyze_food_request(
    user_message: str,
    allowed_locations: list[str],
    allowed_categories: list[str],
) -> dict[str, Any]:
    """자연어 요청을 생존맵 검색 조건으로 변환합니다."""

    if not user_message.strip():
        raise AIServiceError(
            "AI 추천 요청 내용이 비어 있습니다."
        )

    api_key, api_url, model_name = get_api_settings()

    payload = {
        "model": model_name,
        "messages": [
            {
                "role": "system",
                "content": build_system_prompt(
                    allowed_locations,
                    allowed_categories,
                ),
            },
            {
                "role": "user",
                "content": user_message.strip(),
            },
        ],
        "max_completion_tokens": 1200,
    }

    headers = {
        "accept": "application/json",
        "content-type": "application/json",
        "Authorization": f"Bearer {api_key}",
    }

    try:
        response = requests.post(
            api_url,
            json=payload,
            headers=headers,
            timeout=90,
        )
    except requests.Timeout as error:
        raise AIServiceError(
            "AI API 응답 시간이 초과되었습니다."
        ) from error
    except requests.RequestException as error:
        raise AIServiceError(
            "AI API 연결 중 네트워크 오류가 발생했습니다."
        ) from error

    if not response.ok:
        raise AIServiceError(
            "AI API 요청에 실패했습니다. "
            f"HTTP 상태 코드: {response.status_code}"
        )

    try:
        result = response.json()
    except ValueError as error:
        raise AIServiceError(
            "AI API가 JSON이 아닌 응답을 반환했습니다."
        ) from error

    choices = result.get("choices")

    if not choices:
        raise AIServiceError(
            "AI API 응답에 choices 데이터가 없습니다."
        )

    first_choice = choices[0]
    message = first_choice.get("message", {})
    content = message.get("content", "")
    finish_reason = first_choice.get("finish_reason")

    if not content:
        if finish_reason == "length":
            raise AIServiceError(
                "AI 출력 한도가 부족하여 응답이 비어 있습니다."
            )

        raise AIServiceError(
            "AI가 빈 응답을 반환했습니다."
        )

    raw_conditions = extract_json_object(content)

    return normalize_conditions(
        raw_conditions=raw_conditions,
        allowed_locations=allowed_locations,
        allowed_categories=allowed_categories,
    )