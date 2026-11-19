"""Disposable component: Retrieve guidelines.

Picks the Dietary Guidelines entries that apply to this child and these foods.
Input:  items (list[str]), nutrients_by_item (dict[str, dict or None]) from
        Summarize nutrients, age (int, whole years), guidelines (list[dict])
        read from data/dietary_guidelines.json by the glue
Output: list[dict], the matching guideline entries in their original order

An entry applies if the child's age is inside its "ages" range and either its
topic is always relevant (whole_foods, dairy) or the foods trigger its topic.
Topics are triggered by keywords in the food name, or by per-100 g nutrient
values at or above the heuristic thresholds below. The thresholds are rough
screens chosen for this project, not values from the Guidelines.
"""

SODIUM_HIGH_MG = 400.0
SUGARS_HIGH_G = 10.0
SAT_FAT_HIGH_G = 5.0

ALWAYS_TOPICS = {"whole_foods", "dairy"}
KEYWORDS = {
    "processed": ("nugget", "fries", "chips", "hot dog", "sausage", "bacon", "candy", "cookie", "pop tart"),
    "beverages": ("soda", "juice", "lemonade", "punch", "sports drink", "energy drink", "sweet tea"),
    "caffeine": ("soda", "cola", "coffee", "tea", "energy drink"),
}


def _triggered_topics(items, nutrients_by_item):
    topics = set(ALWAYS_TOPICS)
    for item in items:
        name = item.lower()
        for topic, words in KEYWORDS.items():
            if any(word in name for word in words):
                topics.add(topic)
        per_100g = (nutrients_by_item.get(item) or {}).get("per_100g", {})
        if (per_100g.get("sodium_mg") or 0) >= SODIUM_HIGH_MG:
            topics.add("sodium")
        if (per_100g.get("sugars_g") or 0) >= SUGARS_HIGH_G:
            topics.add("added_sugars")
        if (per_100g.get("saturated_fat_g") or 0) >= SAT_FAT_HIGH_G:
            topics.add("saturated_fat")
    return topics


def retrieve_guidelines(items, nutrients_by_item, age, guidelines):
    if not isinstance(items, list) or not items:
        raise ValueError("items must be a non-empty list")
    if not isinstance(age, int) or isinstance(age, bool):
        raise ValueError("age must be a whole number of years")
    topics = _triggered_topics(items, nutrients_by_item)
    return [
        entry for entry in guidelines
        if entry["ages"][0] <= age <= entry["ages"][1] and entry["topic"] in topics
    ]
