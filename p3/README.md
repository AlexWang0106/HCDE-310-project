# What's in My Fridge? — HCDE 310 P3

A single-user Flask prototype for students who want to cook with ingredients they already have. Its Many Lenses depth item combines a persistent pantry, TheMealDB recipes, and Open Food Facts product information.

## Who it's for and what they get

I designed What's in My Fridge? for college students who cook for themselves but have limited cooking experience. They may have groceries at home without knowing what meals they can make. Looking through recipes and comparing ingredient lists manually can take a lot of time and effort.

Instead of asking users to search for a recipe they already know, the app starts with the ingredients they have. It finds possible meals, ranks them by how many additional ingredients they need, and explains what they already have and what is missing. This helps students make a cooking decision without separately searching recipe websites and packaged-food databases.

## Design choices, and why

- I chose a web page because users can access the interface directly in a browser on their computer once the local Flask app is running.
- A single ingredient input supports both ordinary ingredients and branded food products, so users do not have to figure out which search tool to use. Autocomplete and spelling suggestions reduce input mistakes.
- Recipe searches happen when the user clicks Find recipes. Matching information appears on each recipe card so that users can compare options before opening detailed instructions.
- The app remembers pantry ingredients and favorite recipes locally so users do not need to enter everything again each time they use it.
- When an API is unavailable, the app keeps saved data and offers an error message or retry option. Empty results, duplicate ingredients and unrecognized names also receive feedback instead of failing silently.

## Technical choices and Many Lenses

TheMealDB provides recipe ingredients, measurements, images and instructions. Open Food Facts helps identify unfamiliar or branded foods that are not recognized by the ingredient catalog. These sources are connected through the user's pantry: a confirmed food name from Open Food Facts becomes an ingredient that the app can compare against TheMealDB recipes. This is the **Many Lenses** depth item.

I kept the JSON storage approach from HW6 because this is a single-user prototype. The pantry file saves ingredient names and optional product information; the favorites file saves recipe IDs and titles. The app retrieves recipe details online when needed. Limiting the search to three ingredients and eight unique recipe detail requests keeps the number of API calls manageable.

## Run in Visual Studio Code (fresh clone)

### 1. Open the project

This guide assumes you already have VS Code installed. You will also need Git, Python 3.11 or newer, and the Microsoft Python extension (search for **Python** in VS Code's Extensions view).

1. Press Ctrl+Shift+P (Cmd+Shift+P on macOS) to open the Command Palette.
2. Choose **Git: Clone**, paste the repository URL, and select a local destination.
3. When the clone finishes, open the repository in VS Code. If you already have a local copy, choose **File → Open Folder** instead.
4. Open **Terminal → New Terminal**. In the integrated terminal, move into the P3 application folder:

```text
cd p3
```

You should see `app.py` and `requirements.txt` in this folder.

### 2. Create the Python environment and install dependencies

Run the following commands in the VS Code terminal. Choose the section for your operating system.

**Windows (PowerShell)**

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

If `py` is unavailable but `python --version` works, use `python -m venv .venv` instead.

**macOS/Linux**

```bash
python3 -m venv .venv
./.venv/bin/python -m pip install -r requirements.txt
cp .env.example .env
```

In VS Code, open the Command Palette and choose **Python: Select Interpreter**. Select the interpreter inside the `p3/.venv` folder. Using a virtual environment keeps P3 dependencies separate from your other projects.

### 3. Start the Flask app

Run the command for your system in the same VS Code terminal:

Windows:

```powershell
.\.venv\Scripts\python.exe app.py
```

macOS/Linux:

```bash
./.venv/bin/python app.py
```

When the terminal displays `Running on http://127.0.0.1:5000`, Ctrl-click (Cmd-click on macOS) the URL or open [http://127.0.0.1:5000](http://127.0.0.1:5000) in your browser. Keep the terminal running while using the website. To stop the app, click the terminal and press Ctrl+C.

If port 5000 is already in use, use the same virtual environment executable with `-m flask --app app run --port 5001` and visit http://127.0.0.1:5001 instead.

TheMealDB defaults to public educational key 1; no private API key is needed. A different authorized key can be placed in the local .env. Open Food Facts uses public reads with an identifying User-Agent. Internet access is required for fresh search results.

## Try the main flow

1. Add egg, chicken breast, tomato or instant noodles (or ingredients you actually own). Type a few letters to see clickable completions; misspellings such as `tomto` suggest `tomato`. Click Add or identify to add a recognized ingredient.
2. In the very same input, enter an unfamiliar food or brand such as Barilla Penne. The app checks the MealDB ingredient catalog and, if no exact match is available, searches Open Food Facts. Choose a matching product and confirm a suggested generic ingredient (e.g. penne). The product and brand remain attached to the ingredient.
3. Click Find recipes. The app filters using up to the first three pantry ingredients, aggregates unique candidate IDs by number of filters matched, and looks up at most eight recipes. It compares details against the entire pantry, ranks by fewest missing ingredients, then coverage, then name.
4. Open a recipe: inspect measurements, matched and missing ingredients, selected packaged products and instructions. Save it and reopen it from Favorites.
5. Stop and restart the app; pantry and favorites persist in local `data/pantry.json` and `data/favorites.json`. These files are generated when first saved and ignored by Git.

## Code map

| File | Purpose |
|---|---|
| app.py | Flask routes and pantry/favorites helpers; a small app factory isolates test data |
| api_client.py | API calls, six-second per-request timeout, ID aggregation, five-minute bounded in-memory cache |
| matching.py | Normalized names and common synonym groups, unique ingredient comparison, coverage and ranking |
| ingredients.py | Local ingredient vocabulary, API catalog refresh, autocomplete and spelling suggestions |
| storage.py | JSON read/write; replace saved file only after writing complete temporary file |
| templates/, static/ | Accessible labeled forms, page navigation and responsive cards |
| tests/test_app.py | Automated checks with temporary data and mocked API responses |

P3 builds directly on the HW6 structure: load the pantry, validate form input, add or remove a record, and save the list. Recipe searches still retrieve candidate meals, loop through ingredient fields and sort by missing ingredients. The additional modules keep the expanded API and matching logic easier to read. A Flask Blueprint groups the route functions so tests can run against a separate app instance without touching the user's saved data.

The unified input validates food names using the TheMealDB ingredient catalog and an offline common-food vocabulary. Unrecognized names trigger a full-text Open Food Facts lookup on submission, rather than sending a search request for every keystroke. Product names, brands and English category tags provide evidence for candidate ingredient names, which users explicitly confirm. Only a verified option from that search is accepted. The wider MealDB catalog loads in the background and refreshes at most once per five minutes. If APIs fail, common foods remain usable. Neither API covers every food, and recognition does not verify safety or guarantee that MealDB has a recipe for it.

The matcher normalizes whitespace and case and recognizes a curated set of equivalent food names (e.g. scallions, spring onions, green onions). Equivalent names count once, and recipe details explain which pantry item matched.

Sources: [TheMealDB API](https://www.themealdb.com/api.php), [Open Food Facts API](https://openfoodfacts.github.io/openfoodfacts-server/api/).

## Limitations

1. **Recipe diversity.** Recommendations are limited to the recipes available in TheMealDB. In my exploration, European and American-style recipes were more common than some of the regional dishes I was looking for. Many local or culturally specific dishes may not be represented, which limits the variety of recommendations.
2. **Ingredient recognition.** There are an enormous number of food ingredients, product variations, regional names and spellings. Even with two APIs, autocomplete and synonym matching, some real food names may be hard to find or may not be recognized. Related ingredients are not automatically treated as substitutes.
3. **Limited recipe selection and preferences.** The app checks a limited set of candidate recipes to reduce API requests. One tester wanted more recommendations and the ability to filter by dish type or cuisine, such as soup, Japanese, Thai, or French food. These filters are not implemented, and live searches depend on the two external services.
4. **Cooking difficulty and prototype scope.** Another tester wanted to filter by how complicated a recipe is to make. The current ranking considers missing ingredients and coverage, not cooking difficulty, preparation time, or the user's experience. It also does not verify quantities, allergens or dietary safety.

## Next steps

1. Add dish-type and cuisine preferences, such as soup, Japanese, Thai, and French dishes. This responds to Tester 2's feedback and would help users find meals that fit their tastes rather than browsing only a small set of recommendations.
2. Develop a cooking-complexity filter based on factors such as preparation steps, time, and ingredient requirements. This responds to Tester 3's feedback and would help inexperienced cooks choose more manageable recipes.
3. Expand ingredient recognition with more regional names and synonyms, and explore additional recipe sources to improve the diversity of available dishes.

The spelling suggestion feature has already been implemented in response to Tester 1's difficulty remembering an ingredient name. The two filtering features remain future work because they would significantly increase the complexity of the current prototype. See [testing.md](testing.md) for the test findings.

Turning this class prototype into a public product would require substantial time to improve food data coverage, refine ingredient recognition, test with a wider variety of users and make the service more reliable.

## Hand-written vs. AI-generated

I defined the problem, audience and design decisions in P1/P2 and directed the P3 improvements; Codex drafted and revised much of the P3 code, automated tests and documentation, with details in [ai_use.md](ai_use.md).


## P3 submission checklist (in progress)

- Working code, dependencies, setup instructions and automated test cases: drafted.
- Three outside-project usability tests: completed; results and findings are in [testing.md](testing.md).
- Outside-project run check: passed; all three testers successfully installed and ran the application.
- Changes based on user feedback: autocomplete and spelling suggestions implemented; additional filters identified as next steps.
- AI disclosure and personal reflection: [ai_use.md](ai_use.md); complete personal reflection after reviewing code.
- Demo video: **TODO: insert shareable URL**. Record the full three-action flow, including the product-to-generic-ingredient connection, recipe ranking/details, saving and reopening, and a brief error or empty state. Check sharing permissions.
- Classroom slides: **TODO: insert shareable URL**. Prepare slides covering problem/audience, Many Lenses, the three actions, code/data flow, observed tests and changes, demo/limitations. Match the instructor's current submission rubric and time limit. Add both final links here.
