# CC2 Prep — AW

## Function: recipes()

This route loads the saved pantry, sends the first ingredient to TheMealDB, and gets the details of up to five recipes. It compares the recipe ingredients with the pantry, sorts the results by the number of missing ingredients, and displays them in `index.html`.

In the [flowchart](flowchart.png), this starts at Step 4 (`recipes()`), calls the Filter and Lookup APIs in Steps 5–6, sorts the results in Step 7, and displays them in Step 8.

- Input: `pantry` from `pantry.json`.
- Output: `results`, containing recipe titles and missing ingredients.

## Edge cases

- Empty pantry: Step 4 stops and asks the user to add an ingredient.
- API failure or no results: the dashed arrows from Steps 5–6 lead to a message on the page.
- Missing JSON file: `load_pantry()` returns an empty list, so the app handles it like an empty pantry.

## Small change

I could change `meals[:5]` on line 56 of `app.py` to `meals[:3]`. This would reduce the number of recipes sent from Step 5 to Step 6 and require fewer API requests.


## HW5 reflection

In HW5, the API could return `data: null`. The code tried to slice that value like a list, which could crash the app. Next time, I would test a response with a null value as well as an empty list.

My project could have the same problem because TheMealDB can return `meals: null`. In `recipes()`, I use `.get("meals") or []` before slicing the results, so a null response becomes an empty list. The page shows "No recipes found" instead of crashing.
