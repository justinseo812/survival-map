from pathlib import Path
import sqlite3
from typing import Any


BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "geojimap.db"


def get_connection() -> sqlite3.Connection:
    """SQLite 데이터베이스 연결을 생성한다."""
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")

    return connection


def init_database() -> None:
    """식당 정보를 저장할 테이블을 생성한다."""
    create_table_sql = """
    CREATE TABLE IF NOT EXISTS restaurants (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        category TEXT NOT NULL,
        address TEXT NOT NULL,
        location TEXT NOT NULL,
        latitude REAL NOT NULL,
        longitude REAL NOT NULL,
        menu_name TEXT NOT NULL,
        price INTEGER NOT NULL CHECK (price > 0),
        rating REAL NOT NULL CHECK (rating >= 0 AND rating <= 5),
        description TEXT,
        created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
    );
    """

    with get_connection() as connection:
        connection.execute(create_table_sql)
        connection.commit()


def get_restaurants(
    max_price: int | None = None,
    category: str | None = None,
    location: str | None = None,
    min_rating: float | None = None,
) -> list[dict[str, Any]]:
    """검색 조건에 맞는 식당 목록을 조회한다."""

    query = """
    SELECT
        id,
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
    FROM restaurants
    """

    conditions: list[str] = []
    parameters: list[Any] = []

    if max_price is not None:
        conditions.append("price <= ?")
        parameters.append(max_price)

    if category:
        conditions.append("category = ?")
        parameters.append(category)

    if location:
        conditions.append("location = ?")
        parameters.append(location)

    if min_rating is not None:
        conditions.append("rating >= ?")
        parameters.append(min_rating)

    if conditions:
        query += " WHERE " + " AND ".join(conditions)

    query += " ORDER BY price ASC, rating DESC, name ASC"

    with get_connection() as connection:
        rows = connection.execute(
            query,
            parameters,
        ).fetchall()

    return [dict(row) for row in rows]


def get_restaurant_by_id(
    restaurant_id: int,
) -> dict[str, Any] | None:
    """식당 ID를 이용해 식당 한 건을 조회한다."""

    query = """
    SELECT
        id,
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
    FROM restaurants
    WHERE id = ?
    """

    with get_connection() as connection:
        row = connection.execute(
            query,
            (restaurant_id,),
        ).fetchone()

    if row is None:
        return None

    return dict(row)


def get_filter_options() -> dict[str, list[str]]:
    """카테고리와 지역 필터 목록을 조회한다."""

    with get_connection() as connection:
        category_rows = connection.execute(
            """
            SELECT DISTINCT category
            FROM restaurants
            ORDER BY category
            """
        ).fetchall()

        location_rows = connection.execute(
            """
            SELECT DISTINCT location
            FROM restaurants
            ORDER BY location
            """
        ).fetchall()

    return {
        "categories": [
            row["category"]
            for row in category_rows
        ],
        "locations": [
            row["location"]
            for row in location_rows
        ],
    }