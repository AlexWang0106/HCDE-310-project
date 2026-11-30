import json
import os
from pathlib import Path

import requests
from dotenv import load_dotenv
from flask import Flask, render_template, request, redirect

app = Flask(__name__)
load_dotenv(Path(__file__).parent / ".env")
PANTRY = Path(__file__).parent / "data" / "pantry.json"
API = "https://www.themealdb.com/api/json/v1/" + (os.getenv("MEALDB_API_KEY") or "1")


def load_pantry():
    # Start with an empty pantry when the JSON file does not exist.
    if not PANTRY.exists():
        return []
    with PANTRY.open() as file:
        return json.load(file)


@app.route("/", methods=["GET", "POST"])
def home():
    pantry = load_pantry()
    if request.method == "POST":
        # Add or remove an ingredient, then save the updated list.
        remove = request.form.get("remove")
        if remove:
            pantry = [item for item in pantry if item["normalized_name"] != remove]
        else:
            name = request.form.get("ingredient", "").strip().lower()
            if name and name not in [item["normalized_name"] for item in pantry]:
                next_id = max([item["id"] for item in pantry], default=0) + 1
                pantry.append({"id": next_id, "user_label": name, "normalized_name": name})
        PANTRY.parent.mkdir(exist_ok=True)
        with PANTRY.open("w") as file:
            json.dump(pantry, file, indent=2)
        return redirect("/")
    return render_template("index.html", pantry=pantry)


@app.route("/recipes")
def recipes():
    pantry = load_pantry()
    if not pantry:
        return render_template("index.html", pantry=pantry, message="Add an ingredient first.")

    names = [item["normalized_name"] for item in pantry]
    results = []
    try:
        # Search the first ingredient, then get the details for up to five recipes.
        response = requests.get(API + "/filter.php", params={"i": names[0].replace(" ", "_")}, timeout=10)
        response.raise_for_status()
        meals = response.json().get("meals") or []
        for meal in meals[:5]:
            response = requests.get(API + "/lookup.php", params={"i": meal["idMeal"]}, timeout=10)
            response.raise_for_status()
            details = response.json().get("meals") or []
            if not details:
                continue
            recipe = details[0]
            missing = []
            for i in range(1, 21):
                ingredient = (recipe.get("strIngredient" + str(i)) or "").strip().lower()
                if ingredient and ingredient not in names and ingredient not in missing:
                    missing.append(ingredient)
            results.append({"title": recipe["strMeal"], "missing": missing})
        # Sort so the recipe needing the fewest extra ingredients comes first.
        results.sort(key=lambda recipe: len(recipe["missing"]))
    except (requests.RequestException, ValueError):
        return render_template("index.html", pantry=pantry, message="Could not get recipes. Try again.")

    message = "No recipes found." if not results else ""
    return render_template("index.html", pantry=pantry, results=results, message=message)


if __name__ == "__main__":
    app.run()
