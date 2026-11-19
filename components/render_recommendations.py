"""Disposable component: Display recommendations.

Builds the text shown to the parent: the original foods, each verified swap
with the guideline wording it cites, and a closing notice.
Input:  items (list[str]), verified (list[dict]), guidelines (list[dict]),
        source (dict with "title" and "publisher" from the guidelines file)
Output: str
"""

NOTICE = (
    "These suggestions are not medical or dietary advice. They do not account for "
    "allergies, medical conditions or cultural needs. Please check with your child's "
    "doctor or a registered dietitian before changing their diet."
)
NONE_FOUND = "We could not find any swaps for this meal that are supported by the guidelines."


def render_recommendations(items, verified, guidelines, source):
    by_id = {g["id"]: g for g in guidelines}
    lines = ["Meal: " + ", ".join(items), ""]
    if not verified:
        lines.append(NONE_FOUND)
    for number, suggestion in enumerate(verified, start=1):
        lines.append(f"{number}. Instead of {suggestion['original']}, try {suggestion['replacement']}.")
        lines.append(f"   Why: {suggestion['reason']}")
        for guideline_id in suggestion["guideline_ids"]:
            lines.append(f"   Guideline {guideline_id}: \"{by_id[guideline_id]['text']}\"")
    lines += ["", f"Source: {source['title']} ({source['publisher']}).", NOTICE]
    return "\n".join(lines)
