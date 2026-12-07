"""Recognize ingredient names and suggest completions without an AI service."""
from difflib import get_close_matches
import re
from time import monotonic

import api_client
from matching import SYNONYMS, normalize


# Common cooking ingredients remain available even when the API is offline.
# This is a starter vocabulary, not a comprehensive food-safety database.
COMMON = set("""
apple|apricot|avocado|banana|blackberry|blueberry|cherry|coconut|date|grape|grapefruit|kiwi|lemon|lime|mango|orange|peach|pear|pineapple|plum|raspberry|strawberry|watermelon
asparagus|aubergine|eggplant|beetroot|bell pepper|broccoli|brussels sprouts|cabbage|carrot|cauliflower|celery|cherry tomatoes|corn|cucumber|courgette|zucchini|garlic|ginger|green beans|green pepper|kale|leek|lettuce|mushrooms|onion|red onion|peas|potato|potatoes|pumpkin|radish|red pepper|shallots|spinach|spring onions|sweet potato|tomato|tomatoes|turnip|bok choy|napa cabbage|bean sprouts
beef|ground beef|minced beef|beef steak|steak|chicken|chicken breast|chicken thighs|chicken wings|chicken drumsticks|duck|turkey|pork|pork chops|bacon|ham|sausage|lamb|salmon|tuna|cod|shrimp|prawns|crab|sardines|tilapia|mackerel|egg|eggs|tofu|tempeh
milk|soy milk|oat milk|almond milk|butter|cheese|cheddar cheese|mozzarella|parmesan|feta|cream cheese|yogurt|greek yogurt|heavy cream|sour cream|coconut milk
rice|white rice|brown rice|basmati rice|jasmine rice|pasta|penne|spaghetti|macaroni|linguine|fusilli|noodles|rice noodles|instant noodles|ramen|bread|breadcrumbs|flour|plain flour|all-purpose flour|whole wheat flour|corn flour|oats|quinoa|couscous|tortillas|pita bread
black beans|kidney beans|white beans|chickpeas|lentils|red lentils|peanuts|almonds|cashews|walnuts|sesame seeds|pecans|pumpkin seeds
salt|pepper|black pepper|white pepper|sugar|brown sugar|honey|maple syrup|olive oil|vegetable oil|sesame oil|coconut oil|canola oil|soy sauce|fish sauce|oyster sauce|vinegar|rice vinegar|balsamic vinegar|lemon juice|lime juice|mustard|ketchup|mayonnaise|tomato paste|tomato puree|chicken stock|beef stock|vegetable stock|water|baking powder|baking soda|yeast|cornstarch
basil|oregano|thyme|rosemary|parsley|cilantro|coriander|mint|dill|bay leaf|cumin|paprika|cinnamon|turmeric|chili powder|chilli powder|curry powder|nutmeg|cloves|garlic powder|onion powder|vanilla extract|chocolate|dark chocolate|cocoa powder
""".strip().replace("\n", "|").split("|"))


class IngredientCatalog:
    def __init__(self):
        self.names = set(COMMON) | set(SYNONYMS)
        self.next_refresh = 0

    def refresh(self):
        """Extend the local list at most once per five minutes."""
        now = monotonic()
        if now < self.next_refresh:
            return
        self.next_refresh = now + 300
        try:
            self.names.update(api_client.list_ingredients())
        except api_client.APIError:
            pass  # Keep the offline vocabulary and any previously loaded names.

    def recognizes(self, name):
        name = normalize(name)
        if name not in self.names:
            self.refresh()
        return name in self.names

    def suggest(self, query, limit=6):
        query = normalize(query)
        if not query:
            return []
        prefix = sorted(name for name in self.names if name.startswith(query))
        partial = sorted(name for name in self.names if query in name and name not in prefix)
        close = get_close_matches(query, sorted(self.names), n=limit, cutoff=.72) if len(query) >= 3 else []
        return list(dict.fromkeys(prefix + partial + close))[:limit]

    def product_options(self, product, query):
        """Use actual product/category information to suggest food names."""
        def words(value):
            return " ".join(re.findall(r"\w+", normalize(value)))

        title = words(product["product_name"])
        brand = words(product.get("brands") or "")
        categories = product.get("categories_tags") or []
        categories = [words(tag[3:]) for tag in categories
                      if isinstance(tag, str) and tag.startswith("en:")]
        terms = words(query).split()
        evidence = set(" ".join([title, brand, *categories]).split())
        if not terms or not set(terms).issubset(evidence):
            return []

        def appears(name, text):
            return f" {words(name)} " in f" {text} "

        # Prefer the exact requested category, then specific known food names
        # mentioned on the package. Never silently select a recipe ingredient.
        exact = words(query)
        choices = [exact] if exact in categories else []
        known = [name for name in self.names if appears(name, title)
                 or words(name) in categories]
        choices.extend(sorted(known, key=lambda name: (-len(name.split()), -len(name), name)))
        if appears(exact, title) and not any(word in brand.split() for word in exact.split()):
            choices.append(exact)
        # A specific food category can be useful even outside the MealDB catalog.
        choices.extend(category for category in reversed(categories)
                       if len(category.split()) >= 2 and category not in {
                           "plant based foods", "plant based foods and beverages",
                           "food products", "processed foods", "food preparations",
                       })
        return list(dict.fromkeys(choice for choice in choices if 0 < len(choice) <= 100))[:5]
