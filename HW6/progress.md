# HW6 Progress

A user can add ingredients to their pantry and find recipes ranked by how many ingredients they are missing.

## Flow diagram

![HW6 data flow diagram](flowchart.png)

## What works

- Add and remove ingredients and save them to JSON.
- Request live recipes from TheMealDB and show missing ingredients.
- Reload saved ingredients when the app restarts.

Tested with beef and egg: five live recipes appeared, and both ingredients remained after restarting. Empty input, duplicate ingredients, no API results and API failure were also checked.

[Screenshot 1: pantry](screenshots/01-pantry.jpg) | [Screenshot 2: recipe results](screenshots/02-recipes.jpg) | [Screenshot 3: after restart](screenshots/03-after-restart.jpg)

## What's left for P3

1. Add Open Food Facts product search and connect it to the recipe recommendations (the Many Lenses depth item). Handle errors from both APIs.
2. Finish the core flow with recipe details and saved favorites. Improve the layout and feedback for empty input and errors.
3. Test with three people from my audience and make at least one change based on their feedback.
4. Write the README explaining the audience, value, design and technical choices, limitations, AI use, and fresh-clone setup. Ask someone outside the team to follow it and fix any setup problems.
5. Complete at least four checks (including a failure and two pytest tests in `test_app.py`) and record results, user testing, and the outside run check in `testing.md`.
6. prepare the class demo slides and 2–3 minute video, and push the final project before submitting the commit link.

## Design decision

For HW6, the app searches five recipes using the first pantry ingredient. This keeps the number of API requests small while testing the main flow. Other saved ingredients are still used to calculate what is missing.

## Test plan

I plan to test with my friend who cooks on a budget, my roommate who recently started cooking, and my roommate who often has leftover food. I will ask them to add ingredients, find recipes, and explain which ingredients are missing. I plan to test November 30–December 3 and make changes December 4–6 before P3 is due December 7.
