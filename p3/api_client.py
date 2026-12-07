"""External API calls, bounded candidate selection, and short-lived caches."""
import os
import time

import requests
from matching import normalize

MAX_FILTERS = 3
MAX_DETAILS = 8
TIMEOUT = 6
CACHE_SECONDS = 300
_cache = {}


class APIError(Exception):
    pass


def fetch(url, params, headers=None):
    key = (url, tuple(sorted(params.items())))
    now = time.monotonic()
    if key in _cache and now - _cache[key][0] < CACHE_SECONDS:
        return _cache[key][1]
    try:
        response = requests.get(url, params=params, headers=headers, timeout=TIMEOUT)
        response.raise_for_status()
        payload = response.json()
        if not isinstance(payload, dict):
            raise ValueError("Unexpected response")
    except (requests.RequestException, ValueError) as exc:
        raise APIError("The data service is unavailable. Please try again.") from exc
    if len(_cache) >= 128:
        _cache.clear()
    _cache[key] = (now, payload)
    return payload


def meal_api(endpoint, params):
    key = os.getenv("MEALDB_API_KEY") or "1"
    payload = fetch(f"https://www.themealdb.com/api/json/v1/{key}/{endpoint}.php", params)
    meals = payload.get("meals") or []
    if not isinstance(meals, list) or not all(isinstance(meal, dict) for meal in meals):
        raise APIError("Unexpected recipe data. Please try again.")
    return meals


def get_meal(meal_id):
    meals = meal_api("lookup", {"i": meal_id})
    if not meals:
        return None
    if not meals[0].get("idMeal") or not meals[0].get("strMeal"):
        raise APIError("Recipe details are incomplete. Please try again.")
    return meals[0]


def list_ingredients():
    meals = meal_api("list", {"i": "list"})
    return {normalize(item["strIngredient"]) for item in meals
            if isinstance(item.get("strIngredient"), str) and item["strIngredient"].strip()}


def find_meals(names):
    # Count appearances across filters before making any detail requests.
    votes = {}
    for name in names[:MAX_FILTERS]:
        seen = set()
        for meal in meal_api("filter", {"i": name.replace(" ", "_")}):
            meal_id = meal.get("idMeal")
            if meal_id and meal_id not in seen:
                votes[meal_id] = votes.get(meal_id, 0) + 1
                seen.add(meal_id)
    candidates = sorted(votes, key=lambda meal_id: -votes[meal_id])[:MAX_DETAILS]
    results = []
    for meal_id in candidates:
        meal = get_meal(meal_id)
        if meal:
            results.append(meal)
    return results


def search_products(query):
    payload = fetch("https://world.openfoodfacts.org/cgi/search.pl", {
        "search_terms": query, "search_simple": "1", "action": "process",
        "json": "1", "page_size": "5", "fields": "product_name,brands,categories_tags",
    }, headers={"User-Agent": "WhatsInMyFridge-HCDE310/1.0 (student prototype)"})
    products = payload.get("products") or []
    if not isinstance(products, list):
        raise APIError("Unexpected product data. Please try again.")
    return [{"product_name": p["product_name"], "brands": p.get("brands") or "",
             "categories_tags": p.get("categories_tags") or []}
            for p in products[:5] if isinstance(p, dict)
            and isinstance(p.get("product_name"), str) and p["product_name"].strip()]
