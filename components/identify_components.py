"""Disposable component: Identify meal components (LLM).

Reads the parent's free-text description of what the child likes to eat and
returns the separate foods and drinks in it.
Input:  meal_text (str)
Output: list[str] of 1 to 10 food names, without duplicates
Raises ValueError if the input is empty or the model names no foods.

The parent's text is placed between <meal> tags in prompts/identify_components.txt.
Angle brackets are removed first so the text cannot close the tag.
"""
import json
import re
from pathlib import Path

from components.llm import generate, parse_json_object

PROMPT_FILE = Path(__file__).resolve().parent.parent / "prompts" / "identify_components.txt"
MAX_ITEMS = 10


def _naive_split(text):
    """Deterministic stand-in for the model in stub mode."""
    parts = re.split(r",|\band\b", text, flags=re.IGNORECASE)
    return [p.strip() for p in parts if p.strip()]


def identify_components(meal_text):
    if not isinstance(meal_text, str) or not meal_text.strip():
        raise ValueError("meal_text must be a non-empty string")
    meal = re.sub(r"[<>]", " ", meal_text).strip()
    prompt = PROMPT_FILE.read_text(encoding="utf-8").replace("{meal}", meal)
    reply = generate(prompt, stub_reply=json.dumps({"items": _naive_split(meal)}))
    raw = parse_json_object(reply).get("items")
    if not isinstance(raw, list):
        raise ValueError("model reply has no 'items' list")
    items, seen = [], set()
    for entry in raw:
        if not isinstance(entry, str):
            continue
        name = entry.strip()
        if name and name.lower() not in seen:
            seen.add(name.lower())
            items.append(name)
    if not items:
        raise ValueError("no foods were identified")
    return items[:MAX_ITEMS]
