"use strict";

// Runs in the head so the saved or system theme is set before the first paint.
{
  const root = document.documentElement;
  const system = matchMedia("(prefers-color-scheme: dark)");
  let saved = null;
  try { saved = localStorage.getItem("theme"); } catch { /* Storage can be blocked. */ }

  const apply = () => {
    const theme = saved ?? (system.matches ? "dark" : "light");
    root.dataset.bsTheme = theme;
    const button = document.getElementById("theme");
    if (button) button.textContent = theme === "dark" ? "Light mode" : "Dark mode";
  };

  apply();
  system.addEventListener("change", apply);
  document.addEventListener("DOMContentLoaded", () => {
    apply();
    document.getElementById("theme").addEventListener("click", () => {
      saved = root.dataset.bsTheme === "dark" ? "light" : "dark";
      try { localStorage.setItem("theme", saved); } catch { /* The choice lasts until reload. */ }
      apply();
    });
  });
}
