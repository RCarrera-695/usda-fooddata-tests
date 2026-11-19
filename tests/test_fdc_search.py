"""
Protocol: USDA FoodData Central API – Food Search (GET /foods/search)
Citable Source: USDA Agricultural Research Service. FoodData Central API Guide. OpenAPI specification version 1.0.1.
Input -> Output Contract: Food search query (string) -> JSON object containing matching food records, food descriptions, fdcId, and available nutrient information.
Package Versions: requests==2.32.3, pytest==8.2.2
Used by: meal_coach.py (function fdc_search) with pageSize 1, to look up nutrients for each food.
"""

import os
import pytest
import requests

BASE_URL = "https://api.nal.usda.gov/fdc/v1/foods/search"
# Retrieve API key securely from environment variables (populated by GitHub Actions secrets)
API_KEY = os.getenv("MY_KEY", "fallback_test_key")

# Live tests need a real key. They are skipped (not failed) when MY_KEY is unset,
# for example on a fork or a laptop without the key. The invalid-key test needs none.
needs_key = pytest.mark.skipif(not os.getenv("MY_KEY"), reason="MY_KEY is not set")


@pytest.fixture(scope="session")
def api_session():
    """Share a single requests session across all tests to minimize overhead."""
    session = requests.Session()
    yield session
    session.close()


@needs_key
def test_food_search_ordinary_query(api_session):
    params = {"api_key": API_KEY, "query": "cheddar cheese", "pageSize": 1}
    response = api_session.get(BASE_URL, params=params)
    assert response.status_code == 200
    data = response.json()
    assert "foods" in data
    assert "totalHits" in data
    assert isinstance(data["foods"], list)
    assert len(data["foods"]) >= 1
    item = data["foods"][0]
    assert isinstance(item["fdcId"], int)
    assert isinstance(item["description"], str)
    assert len(item["description"]) > 0


@needs_key
def test_food_search_with_data_type_filter(api_session):
    params = {"api_key": API_KEY, "query": "milk", "dataType": ["Foundation"], "pageSize": 5}
    response = api_session.get(BASE_URL, params=params)
    assert response.status_code == 200
    data = response.json()
    assert "foods" in data
    for item in data["foods"]:
        assert item.get("dataType") == "Foundation"


@needs_key
def test_food_search_sorting(api_session):
    params = {
        "api_key": API_KEY,
        "query": "apple",
        "sortBy": "description.keyword",
        "sortOrder": "asc",
        "pageSize": 5,
    }
    response = api_session.get(BASE_URL, params=params)
    assert response.status_code == 200
    data = response.json()
    assert "foods" in data
    descriptions = [item.get("description", "") for item in data["foods"]]
    assert descriptions == sorted(descriptions)


@needs_key
def test_food_search_pagination(api_session):
    params = {"api_key": API_KEY, "query": "apple", "pageSize": 2, "pageNumber": 1}
    response = api_session.get(BASE_URL, params=params)
    assert response.status_code == 200
    data = response.json()
    assert "foods" in data
    assert len(data["foods"]) <= 2
    assert any(k in data for k in ("currentPage", "totalPages", "totalHits"))


@needs_key
def test_food_search_nutrient_info_presence(api_session):
    params = {"api_key": API_KEY, "query": "banana", "pageSize": 1}
    response = api_session.get(BASE_URL, params=params)
    assert response.status_code == 200
    data = response.json()
    assert "foods" in data
    assert len(data["foods"]) >= 1
    item = data["foods"][0]
    assert "foodNutrients" in item
    assert isinstance(item["foodNutrients"], list)
    if len(item["foodNutrients"]) > 0:
        nutrient = item["foodNutrients"][0]
        assert "nutrientName" in nutrient or "value" in nutrient


@needs_key
def test_food_search_empty_result(api_session):
    params = {"api_key": API_KEY, "query": "xyznonexistentfood99999"}
    response = api_session.get(BASE_URL, params=params)
    assert response.status_code == 200
    data = response.json()
    assert data.get("foods") == []
    assert data.get("totalHits") == 0


@pytest.mark.parametrize(
    "params,expected_statuses",
    [
        ({"api_key": "INVALID_KEY_TEST", "query": "banana"}, {401, 403}),
    ],
    ids=["invalid_api_key"],
)
def test_food_search_invalid_api_key(api_session, params, expected_statuses):
    response = api_session.get(BASE_URL, params=params)
    assert response.status_code in expected_statuses


@needs_key
@pytest.mark.parametrize(
    "params,expected_status",
    [
        ({"api_key": API_KEY}, 200),
    ],
    ids=["missing_query_parameter"],
)
def test_food_search_missing_query_parameter(api_session, params, expected_status):
    response = api_session.get(BASE_URL, params=params)
    assert response.status_code == expected_status

@needs_key
def test_food_search_total_hits_drift_check(api_session):
    """Weekly canary: USDA reindexes FoodData Central, so we assert only that the
    count is still large, not an exact number (an exact count broke when data changed)."""
    params = {"api_key": API_KEY, "query": "cheddar cheese", "pageSize": 1}
    response = api_session.get(BASE_URL, params=params)
    assert response.status_code == 200
    assert response.json().get("totalHits", 0) > 1000
