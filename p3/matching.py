"""Pure functions for ingredient comparison and ranking."""

# Only names for the same food belong in one group. Similar foods that may
# be substitutes (e.g. onion and spring onion) stay separate.
SYNONYM_GROUPS = [
    ("spring onions", "spring onion", "scallions", "scallion", "green onions", "green onion"),
    ("onion", "onions"),
    ("egg", "eggs"),
    ("tomato", "tomatoes"),
    ("potato", "potatoes"),
    ("sweet potato", "sweet potatoes"),
    ("eggplant", "aubergine", "eggplants", "aubergines"),
    ("zucchini", "courgette", "zucchinis", "courgettes"),
    ("chickpeas", "chickpea", "garbanzo bean", "garbanzo beans"),
    ("cilantro", "coriander leaves", "fresh coriander"),
    ("arugula", "rocket"),
    ("bell pepper", "bell peppers", "capsicum"),
    ("chili powder", "chilli powder"),
    ("cornstarch", "corn starch"),
    ("instant noodles", "instant noodle"),
    ("noodles", "noodle"),
]
SYNONYMS = {name: group[0] for group in SYNONYM_GROUPS for name in group}


def normalize(name):
    return " ".join(name.casefold().split())


def canonical_name(name):
    normalized = normalize(name)
    return SYNONYMS.get(normalized, normalized)


def compare(meal, pantry):
    # Keep original labels for display, but compare the canonical food name.
    exact = {item["normalized_name"]: item for item in pantry}
    available = {}
    for item in pantry:
        available.setdefault(canonical_name(item["normalized_name"]), item)
    seen = {}
    matched = []
    missing = []
    for number in range(1, 21):
        name = (meal.get(f"strIngredient{number}") or "").strip()
        normalized = canonical_name(name)
        if not normalized:
            continue
        measure = (meal.get(f"strMeasure{number}") or "").strip()
        if normalized in seen:
            # Count aliases once, but retain distinct amounts when the recipe
            # lists different names for that same ingredient.
            previous = seen[normalized]
            if normalize(name) != normalize(previous["name"]) and measure:
                if measure not in previous["measures"]:
                    previous["measures"].append(measure)
                previous["measure"] = " + ".join(previous["measures"])
            continue
        pantry_item = exact.get(normalize(name)) or available.get(normalized)
        ingredient = {
            "name": name,
            "measure": measure,
            "measures": [measure] if measure else [],
            "pantry_item": pantry_item,
            "matched_as": (pantry_item.get("user_label") or pantry_item["normalized_name"])
                if pantry_item and normalize(name) != pantry_item["normalized_name"] else "",
        }
        seen[normalized] = ingredient
        if normalized in available:
            matched.append(ingredient)
        else:
            missing.append(ingredient)
    total = len(seen)
    return {
        "meal": meal, "matched": matched, "missing": missing, "total": total,
        "coverage": len(matched) / total if total else None,
    }


def rank(results):
    return sorted(results, key=lambda item: (
        item["total"] == 0, len(item["missing"]),
        -(item["coverage"] or 0), item["meal"]["strMeal"].casefold(),
    ))
