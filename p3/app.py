from pathlib import Path
from uuid import uuid4

from dotenv import load_dotenv
from flask import Blueprint, Flask, current_app, jsonify, redirect, render_template, request, url_for

import api_client
from ingredients import IngredientCatalog
import matching
import storage

BASE = Path(__file__).resolve().parent
load_dotenv(BASE / ".env")
PANTRY = BASE / "data" / "pantry.json"
FAVORITES = BASE / "data" / "favorites.json"

# Route functions are defined at the top level, just like HW6.
# A Blueprint groups them so tests can create isolated app instances.
routes = Blueprint("fridge", __name__)


def load_pantry():
    return storage.load_records(current_app.config["PANTRY"])


def save_pantry(pantry):
    storage.save_records(current_app.config["PANTRY"], pantry)


def load_favorites():
    return storage.load_records(current_app.config["FAVORITES"])


def save_favorites(favorites):
    storage.save_records(current_app.config["FAVORITES"], favorites)


def home_page(message="", products=None, ingredient="", suggestions=None):
    return render_template("pantry.html", pantry=load_pantry(), message=message,
                           products=products, ingredient=ingredient,
                           suggestions=suggestions or [])


def find_food_matches(label):
    # Get evidence from Open Food Facts and remember offered choices.
    name = matching.normalize(label)
    catalog = current_app.extensions["ingredient_catalog"]
    product_choices = current_app.extensions["product_choices"]
    matches = api_client.search_products(name)
    results = []
    for result in matches:
        options = catalog.product_options(result, name)
        if not options:
            continue
        token = uuid4().hex
        choice = dict(result, token=token, options=options, query=label)
        product_choices[token] = choice
        results.append(choice)
    while len(product_choices) > 100:
        product_choices.pop(next(iter(product_choices)))
    return results


def storage_error(error):
    return render_template("message.html", message="Saved data could not be read or written. "
                           "Check the data folder and keep a backup of your JSON files."), 500


@routes.route("/")
def home():
    return home_page(request.args.get("message", ""))


@routes.route("/ingredients/suggest")
def ingredient_suggestions():
    catalog = current_app.extensions["ingredient_catalog"]
    query = request.args.get("q", "")[:100]
    return jsonify(catalog.suggest(query))


@routes.route("/ingredients/catalog")
def refresh_ingredients():
    catalog = current_app.extensions["ingredient_catalog"]
    catalog.refresh()
    return jsonify(count=len(catalog.names))


@routes.route("/pantry/add", methods=["POST"])
def add_item():
    catalog = current_app.extensions["ingredient_catalog"]
    product_choices = current_app.extensions["product_choices"]
    # Read the form and validate before saving, like HW6.
    label = request.form.get("ingredient", "").strip()
    name = matching.normalize(label)
    pantry = load_pantry()
    token = request.form.get("product_token", "")
    product = product_choices.get(token) if token else None
    if token and not product:
        return home_page("This food result expired. Search again.", ingredient=label)
    if not name:
        return home_page("Enter a generic ingredient name.")
    if len(name) > 100:
        return home_page("Enter a food name under 100 characters.")
    if product:
        if name not in product["options"]:
            return home_page("Ingredient not recognized. Choose a verified food name.",
                             products=[product], ingredient=product["query"])
    elif not catalog.recognizes(name):
        # One search box: validate uncommon food/product names via OFF.
        try:
            results = find_food_matches(label)
        except api_client.APIError:
            return home_page("Ingredient not recognized. Online food lookup is unavailable; "
                             "try again or choose a suggestion.",
                             ingredient=label, suggestions=catalog.suggest(name))
        if results:
            return home_page("Food matches found. Confirm the ingredient you want to add.",
                             products=results, ingredient=label, suggestions=catalog.suggest(name))
        return home_page("Ingredient not recognized. Check the spelling or choose a suggestion.",
                         ingredient=label, suggestions=catalog.suggest(name))
    if any(item["normalized_name"] == name for item in pantry):
        return home_page("That ingredient is already in your pantry.",
                         ingredient=label, products=[product] if product else None)
    # Assign the next ID and append the item, as in the HW6 pantry.
    next_id = max((item["id"] for item in pantry), default=0) + 1
    item = {"id": next_id, "user_label": label, "normalized_name": name}
    if product:
        item.update(product_name=product["product_name"], brands=product.get("brands") or "")
    pantry.append(item)
    save_pantry(pantry)
    return redirect(url_for("fridge.home", message=f"Added {label}."))


@routes.route("/pantry/remove", methods=["POST"])
def remove_item():
    item_id = request.form.get("id", type=int)
    pantry = load_pantry()
    pantry = [item for item in pantry if item["id"] != item_id]
    save_pantry(pantry)
    return redirect(url_for("fridge.home", message="Pantry updated."))


@routes.route("/recipes")
def recipes():
    pantry = load_pantry()
    if not pantry:
        return home_page("Add an ingredient first.")
    names = [item["normalized_name"] for item in pantry]
    results = []
    try:
        # HW6 searched one ingredient; P3 combines up to three filters.
        meals = api_client.find_meals(names)
        for meal in meals:
            results.append(matching.compare(meal, pantry))
        # As in HW6, recipes needing the fewest extras come first.
        results = matching.rank(results)
    except api_client.APIError:
        return render_template("recipes.html", results=[], names=names[:3],
                               message="Recipe search failed. Your pantry is safe. Please retry.")
    message = "No recipes found. Try different ingredients." if not results else ""
    return render_template("recipes.html", results=results, names=names[:3], message=message)


@routes.route("/recipes/<meal_id>")
def recipe(meal_id):
    try:
        meal = api_client.get_meal(meal_id)
    except api_client.APIError:
        return render_template("message.html", message="Recipe unavailable. Please try again.")
    if meal is None:
        return render_template("message.html", message="Recipe not found."), 404
    saved = any(item["meal_id"] == meal_id for item in load_favorites())
    return render_template("recipe.html", result=matching.compare(meal, load_pantry()),
                           saved=saved, message=request.args.get("message", ""))


@routes.route("/favorites/add", methods=["POST"])
def add_favorite():
    meal_id = request.form.get("meal_id", "")
    records = load_favorites()
    if not any(item["meal_id"] == meal_id for item in records):
        try:
            meal = api_client.get_meal(meal_id)
        except api_client.APIError:
            return render_template("message.html", message="Could not save recipe. Please retry.")
        if not meal:
            return render_template("message.html", message="Recipe not found."), 404
        records.append({"meal_id": meal_id, "title": meal["strMeal"]})
        save_favorites(records)
    return redirect(url_for("fridge.recipe", meal_id=meal_id, message="Recipe saved."))


@routes.route("/favorites")
def favorites():
    return render_template("favorites.html", favorites=load_favorites())


@routes.route("/favorites/remove", methods=["POST"])
def remove_favorite():
    meal_id = request.form.get("meal_id")
    save_favorites([
        item for item in load_favorites() if item["meal_id"] != meal_id
    ])
    return redirect(url_for("fridge.favorites"))


def create_app(data_dir=None):
    app = Flask(__name__)
    # Tests use temporary JSON files; normal use keeps data in p3/data.
    app.config["PANTRY"] = PANTRY if data_dir is None else Path(data_dir) / "pantry.json"
    app.config["FAVORITES"] = FAVORITES if data_dir is None else Path(data_dir) / "favorites.json"
    app.extensions["ingredient_catalog"] = IngredientCatalog()
    app.extensions["product_choices"] = {}
    app.register_blueprint(routes)
    app.register_error_handler(OSError, storage_error)
    app.register_error_handler(ValueError, storage_error)
    return app


app = create_app()

if __name__ == "__main__":
    app.run()
