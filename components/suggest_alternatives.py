"""Disposable component: Suggest healthier alternatives (LLM).

Asks the model for practical swaps, each citing the guideline entries (by id)
that support it. The model is told to use only the ids it is given.
Input:  age (int), items (list[str]), nutrients_by_item (dict), guidelines
        (list[dict] from Retrieve guidelines), feedback (list[str] or None:
        reasons earlier suggestions were rejected)
Output: list[dict] with keys original, replacement, reason (str) and
        guideline_ids (list[str]). Shape only is checked here; Verify
        recommendations checks the content.
Raises ValueError if the reply has no "suggestions" list.
"""
import json
from pathlib import Path

from components.llm import generate, parse_json_object

PROMPT_FILE = Path(__file__).resolve().parent.parent / "prompts" / "suggest_alternatives.txt"


def _food_line(item, nutrients):
    if not nutrients:
        return f"- {item} (no nutrient data found)"
    per = nutrients["per_100g"]

    def fmt(label, key, unit):
        value = per.get(key)
        return f"{label} {value:g} {unit}" if value is not None else f"{label} unknown"

    return (f"- {item} (per 100 g: {fmt('sodium', 'sodium_mg', 'mg')}, "
            f"{fmt('sugars', 'sugars_g', 'g')}, {fmt('saturated fat', 'saturated_fat_g', 'g')})")


def _stub_reply(items, guidelines, feedback):
    cited = [guidelines[0]["id"]] if guidelines else []
    suggestions = [{
        "original": items[0],
        "replacement": "[stub] a lower-sodium alternative",
        "reason": "[stub] Placeholder reply used for testing.",
        "guideline_ids": cited,
    }]
    if not feedback:  # first attempt also returns one bad citation, so tests exercise the retry
        suggestions.append({
            "original": items[-1],
            "replacement": "[stub] an alternative",
            "reason": "[stub] Cites a guideline that does not exist.",
            "guideline_ids": ["G99"],
        })
    return json.dumps({"suggestions": suggestions})


def suggest_alternatives(age, items, nutrients_by_item, guidelines, feedback=None):
    if not items:
        raise ValueError("items must not be empty")
    foods = "\n".join(_food_line(i, nutrients_by_item.get(i)) for i in items)
    rules = "\n".join(f"{g['id']}: {g['text']}" for g in guidelines) or "(none)"
    note = ""
    if feedback:
        note = "Your previous suggestions were rejected for these reasons:\n" + "\n".join(f"- {f}" for f in feedback)
    prompt = (PROMPT_FILE.read_text(encoding="utf-8")
              .replace("{age}", str(age)).replace("{foods}", foods)
              .replace("{guidelines}", rules).replace("{feedback}", note))
    reply = generate(prompt, stub_reply=_stub_reply(items, guidelines, feedback))
    raw = parse_json_object(reply).get("suggestions")
    if not isinstance(raw, list):
        raise ValueError("model reply has no 'suggestions' list")
    suggestions = []
    for entry in raw:
        if not isinstance(entry, dict):
            continue
        ids = entry.get("guideline_ids")
        suggestions.append({
            "original": str(entry.get("original", "")).strip(),
            "replacement": str(entry.get("replacement", "")).strip(),
            "reason": str(entry.get("reason", "")).strip(),
            "guideline_ids": [str(i) for i in ids] if isinstance(ids, list) else [],
        })
    return suggestions
