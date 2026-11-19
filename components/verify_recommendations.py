"""Disposable component: Verify recommendations.

Checks each suggestion against the guideline entries that were retrieved. This
is a rule check, not a model call. A suggestion passes only if:
  1. its "original" is one of the identified foods,
  2. it has a replacement and a reason, and
  3. it cites at least one guideline id, and every id is in the retrieved set.
It does NOT check that the cited guideline actually supports the swap.

Input:  suggestions (list[dict]), items (list[str]), guidelines (list[dict])
Output: (verified, rejected): verified is a list of suggestions;
        rejected is a list of {"suggestion": dict, "why": str}
"""


def verify_recommendations(suggestions, items, guidelines):
    known_items = {i.strip().lower() for i in items}
    known_ids = {g["id"] for g in guidelines}
    verified, rejected = [], []
    for suggestion in suggestions:
        original = suggestion.get("original", "")
        ids = suggestion.get("guideline_ids", [])
        unknown = [i for i in ids if i not in known_ids]
        if original.strip().lower() not in known_items:
            why = f"'{original}' is not one of the foods the parent listed."
        elif not suggestion.get("replacement") or not suggestion.get("reason"):
            why = f"The suggestion for '{original}' lacks a replacement or a reason."
        elif not ids:
            why = f"The suggestion for '{original}' cites no guideline."
        elif unknown:
            why = (f"The suggestion for '{original}' cites {', '.join(unknown)}, "
                   "which is not in the list of guidelines provided.")
        else:
            verified.append(suggestion)
            continue
        rejected.append({"suggestion": suggestion, "why": why})
    return verified, rejected
