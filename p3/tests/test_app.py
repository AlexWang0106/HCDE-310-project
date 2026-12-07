import unittest
import re
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import api_client
import matching
import storage
from app import create_app


MEAL = {"idMeal": "42", "strMeal": "Penne dinner", "strIngredient1": "Penne",
        "strMeasure1": "200 g", "strIngredient2": "Tomato", "strMeasure2": "1",
        "strIngredient3": " penne ", "strIngredient4": None,
        "strInstructions": "Cook and serve."}


class ProjectTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        self.client = create_app(self.folder).test_client()

    def test_exact_matching_and_empty_requirements(self):
        result = matching.compare(MEAL, [{"normalized_name": "penne"}])
        self.assertEqual(result["total"], 2)
        self.assertEqual(result["coverage"], .5)
        self.assertEqual([i["name"] for i in result["missing"]], ["Tomato"])
        self.assertIsNone(matching.compare({}, [])["coverage"])

    def test_synonyms_count_once_without_merging_different_foods(self):
        meal = {"idMeal": "43", "strMeal": "Onion noodles",
                "strIngredient1": "Spring Onions", "strMeasure1": "1",
                "strIngredient2": "Scallions", "strMeasure2": "2",
                "strIngredient3": "Onion", "strIngredient4": "Eggs",
                "strIngredient5": "Instant Noodles", "strIngredient6": "Noodles"}
        pantry = [{"normalized_name": "green onions", "user_label": "Green onions"},
                  {"normalized_name": "egg"}, {"normalized_name": "instant noodles"}]
        result = matching.compare(meal, pantry)
        self.assertEqual(result["total"], 5)
        self.assertEqual(result["coverage"], 3 / 5)
        self.assertEqual([item["name"] for item in result["missing"]], ["Onion", "Noodles"])
        self.assertEqual(result["matched"][0]["matched_as"], "Green onions")
        self.assertEqual(result["matched"][0]["measure"], "1 + 2")
        self.assertNotEqual(matching.canonical_name("onion"), matching.canonical_name("spring onions"))
        self.assertIn("scallions", self.client.get("/ingredients/suggest?q=scall").get_json())
        self.client.post("/pantry/add", data={"ingredient": "green onions"})
        with patch.object(api_client, "find_meals", return_value=[meal]), patch.object(api_client, "get_meal", return_value=meal):
            self.assertIn(b"Spring Onions (as green onions)", self.client.get("/recipes").data)
            self.assertIn(b"Matched with your green onions", self.client.get("/recipes/43").data)

    def test_ingredient_completion_and_validation(self):
        self.assertIn("chicken breast", self.client.get("/ingredients/suggest?q=chick").get_json())
        self.assertIn("tomato", self.client.get("/ingredients/suggest?q=tomto").get_json())
        with patch.object(api_client, "list_ingredients", side_effect=api_client.APIError()), patch.object(api_client, "search_products", return_value=[]):
            typo = self.client.post("/pantry/add", data={"ingredient": "tomto"})
            self.assertIn(b"Ingredient not recognized", typo.data)
            self.assertIn(b"tomato", typo.data)
            with patch.object(api_client, "search_products", return_value=[
                {"product_name": "Penne Rigate", "brands": "Barilla", "categories_tags": ["en:pasta"]}
            ]):
                invalid = self.client.post("/pantry/add", data={"ingredient": "keyboard"})
            self.assertIn(b"Ingredient not recognized", invalid.data)
            self.assertEqual(storage.load_records(self.folder / "pantry.json"), [])
        self.client.post("/pantry/add", data={"ingredient": " Tomato "})
        self.assertEqual(storage.load_records(self.folder / "pantry.json")[0]["normalized_name"], "tomato")

    def test_external_ingredient_catalog_and_product_retry(self):
        with patch.object(api_client, "list_ingredients", return_value={"harissa"}):
            self.client.get("/ingredients/catalog")
            self.assertIn("harissa", self.client.get("/ingredients/suggest?q=hari").get_json())
            self.client.post("/pantry/add", data={"ingredient": "Harissa"})
        with patch.object(api_client, "search_products", return_value=[
            {"product_name": "Penne Rigate", "brands": "Barilla", "categories_tags": ["en:penne"]}
        ]):
            response = self.client.post("/pantry/add", data={"ingredient": "Barilla Penne"})
        token = re.search(rb'name="product_token" value="([^"]+)"', response.data).group(1).decode()
        invalid = self.client.post("/pantry/add", data={"ingredient": "pnne", "product_token": token})
        self.assertIn(b"Ingredient not recognized", invalid.data)
        self.assertIn(b"Penne Rigate", invalid.data)
        self.assertIn(b"penne", invalid.data)
        self.assertEqual(len(storage.load_records(self.folder / "pantry.json")), 1)

    def test_product_to_recipe_and_persistence(self):
        with patch.object(api_client, "list_ingredients", return_value=set()), patch.object(api_client, "search_products", return_value=[
            {"product_name": "Penne Rigate", "brands": "Barilla"}
        ]):
            response = self.client.post("/pantry/add", data={"ingredient": "Barilla Penne"})
            self.assertIn(b"Penne Rigate", response.data)
        token = re.search(rb'name="product_token" value="([^"]+)"', response.data).group(1).decode()
        self.client.post("/pantry/add", data={"ingredient": " Penne ", "product_token": token})
        self.client.post("/pantry/add", data={"ingredient": "PENNE"})
        self.assertEqual(len(storage.load_records(self.folder / "pantry.json")), 1)
        with patch.object(api_client, "find_meals", return_value=[MEAL]), patch.object(api_client, "get_meal", return_value=MEAL):
            self.assertIn(b"1/2 available", self.client.get("/recipes").data)
            self.assertIn(b"Selected product: Penne Rigate", self.client.get("/recipes/42").data)
            self.client.post("/favorites/add", data={"meal_id": "42"})
            self.client.post("/favorites/add", data={"meal_id": "42"})
            restarted = create_app(self.folder).test_client()
            self.assertIn(b"Penne Rigate", restarted.get("/").data)
            self.assertIn(b"Penne dinner", restarted.get("/favorites").data)
            self.assertIn(b"Cook and serve.", restarted.get("/recipes/42").data)
        self.assertEqual(len(storage.load_records(self.folder / "favorites.json")), 1)

    def test_empty_and_failures_preserve_pantry(self):
        self.assertIn(b"Add an ingredient first", self.client.get("/recipes").data)
        self.assertIn(b"Enter a generic ingredient", self.client.post("/pantry/add", data={"ingredient": "  "}).data)
        self.client.post("/pantry/add", data={"ingredient": "egg"})
        with patch.object(api_client, "find_meals", side_effect=api_client.APIError()):
            self.assertIn(b"Recipe search failed", self.client.get("/recipes").data)
        with patch.object(api_client, "list_ingredients", return_value=set()), patch.object(api_client, "search_products", side_effect=api_client.APIError()):
            self.assertIn(b"Online food lookup is unavailable", self.client.post("/pantry/add", data={"ingredient": "unknown food"}).data)
        with patch.object(api_client, "find_meals", return_value=[]):
            self.assertIn(b"No recipes found", self.client.get("/recipes").data)
        self.assertEqual(storage.load_records(self.folder / "pantry.json")[0]["normalized_name"], "egg")

    def test_unified_food_lookup_extends_vocabulary(self):
        self.assertEqual(self.client.post("/pantry/add", data={"ingredient": "instant noodles"}).status_code, 302)
        product = {"product_name": "Buckwheat Soba", "brands": "Example", "categories_tags": ["en:soba noodles"]}
        with patch.object(api_client, "list_ingredients", return_value=set()), patch.object(api_client, "search_products", return_value=[product]):
            response = self.client.post("/pantry/add", data={"ingredient": "soba noodles"})
        self.assertIn(b"Food matches found", response.data)
        self.assertIn(b"soba noodles", response.data)
        token = re.search(rb'name="product_token" value="([^"]+)"', response.data).group(1).decode()
        self.assertEqual(self.client.post("/pantry/add", data={"ingredient": "soba noodles", "product_token": token}).status_code, 302)
        self.assertEqual([item["normalized_name"] for item in storage.load_records(self.folder / "pantry.json")],
                         ["instant noodles", "soba noodles"])
        self.assertIn(b"This food result expired", self.client.post("/pantry/add", data={"ingredient": "keyboard", "product_token": "fake"}).data)

    def test_navigation_and_removal_after_refactor(self):
        home = self.client.get("/")
        self.assertEqual(home.status_code, 200)
        self.assertIn(b'action="/pantry/add"', home.data)
        self.assertIn(b'href="/favorites"', home.data)
        self.assertIn(b'data-suggest-url="/ingredients/suggest"', home.data)
        self.client.post("/pantry/add", data={"ingredient": "egg"})
        with patch.object(api_client, "get_meal", return_value=MEAL):
            self.client.post("/favorites/add", data={"meal_id": "42"})
            self.assertIn(b'href="/recipes/42"', self.client.get("/favorites").data)
            self.assertEqual(self.client.get("/recipes/42").status_code, 200)
        self.client.post("/pantry/remove", data={"id": "1"}, follow_redirects=True)
        self.client.post("/favorites/remove", data={"meal_id": "42"}, follow_redirects=True)
        self.assertEqual(storage.load_records(self.folder / "pantry.json"), [])
        self.assertEqual(storage.load_records(self.folder / "favorites.json"), [])

    def test_candidate_deduplication_and_cap(self):
        calls = []
        def mock_api(endpoint, params):
            calls.append((endpoint, params["i"]))
            if endpoint == "filter":
                return [{"idMeal": str(i)} for i in range(12)] + [{"idMeal": "11"}] if params["i"] == "egg" else [{"idMeal": "11"}]
            return [{"idMeal": params["i"], "strMeal": "Meal"}]
        with patch.object(api_client, "meal_api", side_effect=mock_api):
            results = api_client.find_meals(["egg", "penne", "tomato", "salt"])
        self.assertEqual(len(results), 8)
        self.assertEqual(results[0]["idMeal"], "11")
        self.assertEqual(sum(c[0] == "filter" for c in calls), 3)
        self.assertEqual(len({c[1] for c in calls if c[0] == "lookup"}), 8)

    def test_timeout_and_http_error(self):
        for error in [requests.Timeout(), requests.HTTPError("429")]:
            with patch.object(requests, "get", side_effect=error):
                with self.assertRaises(api_client.APIError):
                    api_client.fetch("https://example.invalid", {"i": "test"})


if __name__ == "__main__":
    unittest.main()
