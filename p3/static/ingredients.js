const catalogUrl = document.currentScript.dataset.catalogUrl;
const refreshSuggestions = [];

document.querySelectorAll(".ingredient-picker").forEach(picker => {
  const input = picker.querySelector("input");
  const suggestions = picker.querySelector(".suggestions");
  const status = picker.querySelector(".suggestion-status");
  let timer;
  let sequence = 0;

  function choose(name) {
    input.value = name;
    sequence++;
    clearTimeout(timer);
    suggestions.replaceChildren();
    suggestions.hidden = true;
    status.textContent = "";
    input.focus();
  }

  suggestions.addEventListener("click", event => {
    const button = event.target.closest(".suggestion");
    if (button) choose(button.textContent);
  });
  suggestions.addEventListener("keydown", event => {
    const buttons = [...suggestions.querySelectorAll("button")];
    const index = buttons.indexOf(document.activeElement);
    if (event.key === "ArrowDown" || event.key === "ArrowRight") {
      event.preventDefault();
      buttons[(index + 1) % buttons.length]?.focus();
    } else if (event.key === "ArrowUp" || event.key === "ArrowLeft") {
      event.preventDefault();
      if (index <= 0) input.focus();
      else buttons[index - 1]?.focus();
    } else if (event.key === "Escape") {
      suggestions.hidden = true;
      input.focus();
    }
  });

  async function update() {
    const query = input.value.trim();
    const requestNumber = ++sequence;
    if (!query) {
      suggestions.replaceChildren();
      suggestions.hidden = true;
      status.textContent = "";
      return;
    }
    try {
      const url = new URL(picker.dataset.suggestUrl, window.location.href);
      url.searchParams.set("q", query);
      const response = await fetch(url);
      if (!response.ok) throw new Error("Suggestion request failed");
      const names = await response.json();
      if (requestNumber !== sequence || input.value.trim() !== query) return;
      suggestions.replaceChildren();
      for (const name of names) {
        const button = document.createElement("button");
        button.type = "button";
        button.className = "suggestion";
        button.textContent = name;
        suggestions.append(button);
      }
      suggestions.hidden = names.length === 0;
      status.textContent = names.length ? "Suggested ingredients" : "No local suggestions. Submit to look up foods online.";
    } catch {
      if (requestNumber === sequence) status.textContent = "Suggestions unavailable. You can still submit a food name.";
    }
  }

  input.addEventListener("input", () => {
    clearTimeout(timer);
    sequence++;
    suggestions.replaceChildren();
    suggestions.hidden = true;
    status.textContent = "";
    timer = setTimeout(update, 150);
  });
  input.addEventListener("keydown", event => {
    if (event.key === "ArrowDown" && !suggestions.hidden) {
      event.preventDefault();
      suggestions.querySelector("button")?.focus();
    } else if (event.key === "Escape") {
      sequence++;
      clearTimeout(timer);
      suggestions.hidden = true;
      status.textContent = "";
    }
  });
  refreshSuggestions.push(() => {
    if (input.value.trim() && document.activeElement === input) update();
  });
});

// Load the wider MealDB vocabulary once in the background. Local suggestions
// remain usable immediately, including if the service is unavailable.
fetch(catalogUrl).then(response => {
  if (response.ok) refreshSuggestions.forEach(refresh => refresh());
}).catch(() => {});
