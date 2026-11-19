"""Disposable component: Summarize nutrients.

Reduces a USDA FoodData Central search response to the top hit and four
nutrients per 100 g, so later steps do not handle the full response.
Input:  fdc_response (dict) from GET /foods/search with pageSize 1
Output: dict {"fdc_id", "description", "data_type", "per_100g": {...}} or None
        if the search found no food. A nutrient the record lacks is None.
Nutrients are matched by FDC nutrient number, then by name.
"""

NUTRIENTS = {
    "energy_kcal": ("208", ("energy",)),
    "sodium_mg": ("307", ("sodium, na", "sodium")),
    "sugars_g": ("269", ("total sugars", "sugars, total", "sugars, total including nlea")),
    "saturated_fat_g": ("606", ("fatty acids, total saturated",)),
}


def _find(food_nutrients, number, names):
    for nutrient in food_nutrients:
        if not isinstance(nutrient, dict):
            continue
        matches_number = str(nutrient.get("nutrientNumber", "")) == number
        matches_name = str(nutrient.get("nutrientName", "")).strip().lower() in names
        if matches_number or matches_name:
            value = nutrient.get("value")
            if isinstance(value, (int, float)):
                return float(value)
    return None


def summarize_nutrients(fdc_response):
    if not isinstance(fdc_response, dict):
        raise ValueError("fdc_response must be a dict")
    foods = fdc_response.get("foods")
    if not isinstance(foods, list) or not foods:
        return None
    top = foods[0]
    food_nutrients = top.get("foodNutrients") or []
    return {
        "fdc_id": top.get("fdcId"),
        "description": top.get("description", ""),
        "data_type": top.get("dataType", ""),
        "per_100g": {
            key: _find(food_nutrients, number, names)
            for key, (number, names) in NUTRIENTS.items()
        },
    }
