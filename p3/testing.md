# P3 Testing Report

## Technical checks

I used automated tests with temporary JSON files and mocked API responses to check the application's logic. All 10 tests passed with both `unittest` and pytest. The pytest command was run from the P3 directory in VS Code:

```powershell
..\HW6\.venv\Scripts\python.exe -m pytest -q
```

Result: `10 passed in 0.64s`.

| Check | Result |
|---|---|
| Ingredient matching, synonyms, and coverage | Pass — equivalent names count once, while different ingredients remain separate. |
| Autocomplete and invalid input | Pass — misspellings receive suggestions, and unrecognized names are not saved. |
| Recipe search and product lookup | Pass — candidate IDs are deduplicated, requests are capped, and a confirmed product can participate in recipe matching. |
| JSON storage and favorites | Pass — saved pantry items and favorites persist after restarting, and removal works. |
| Failure handling | Pass — empty input, no results, timeouts, and HTTP errors produce feedback without losing pantry data. |
| Navigation and Python compilation | Pass — routes and links work in the test client, and Python files compile successfully. |

The automated checks use simulated external responses, not live API responses.

## User testing

Three people outside the project tried the application. All three successfully completed their tests. Their feedback revealed the following issues:

| Tester | Result | Finding |
|---|---|---|
| Tester 1 | Pass | They forgot how to spell an ingredient name, which made it difficult to enter the food correctly. |
| Tester 2 | Pass | They felt that the number of recipes displayed was too limited and wanted more control over their preferences, such as filtering for soup or Japanese, Thai, or French cuisine. |
| Tester 3 | Pass | They wanted to filter recipes by how complicated they are to prepare, so they could choose a meal appropriate for their cooking experience and available time. |

## Changes based on testing

I added autocomplete and spelling suggestions after the first tester had difficulty remembering an ingredient's spelling. Users can now select a suggested ingredient instead of having to enter its complete name correctly. This addresses the observed problem, and the automated input-validation test passed.

The other two suggestions would make the recommendations more useful. However, cuisine and dish-type filters would require additional search and ranking logic, and a cooking-complexity filter would require defining difficulty consistently across recipes. I did not implement these features in the current prototype because of their complexity and the project's scope. I included both as next steps in the README.

## Outside-project run check

All three outside testers successfully installed and ran the application. No installation or startup problems were reported, so the outside-project run check passed.
