(() => {
  "use strict";

  const body = document.body;
  const toggle = document.getElementById("liga");
  const size = document.getElementById("size");
  const sizeValue = document.getElementById("size-value");

  const apply = () => {
    body.classList.toggle("liga-off", !toggle.checked);
    body.classList.toggle("liga-on", toggle.checked);
    document.documentElement.style.setProperty("--size", `${size.value}px`);
    sizeValue.textContent = size.value;
    try {
      localStorage.setItem("ligfr", JSON.stringify({ on: toggle.checked, size: size.value }));
    } catch (_) {
      /* stockage indisponible (file://, navigation privée) : sans effet */
    }
  };

  try {
    const saved = JSON.parse(localStorage.getItem("ligfr") || "null");
    if (saved) {
      toggle.checked = saved.on !== false;
      size.value = saved.size || size.value;
    }
  } catch (_) {
    /* rien à restaurer */
  }

  toggle.addEventListener("change", apply);
  size.addEventListener("input", apply);
  apply();

  const tbody = document.getElementById("ligatures");
  if (!tbody || !Array.isArray(window.LIGATURES)) return;

  const cell = (tag, className, text) => {
    const node = document.createElement(tag);
    node.className = className;
    node.textContent = text;
    return node;
  };

  for (const lig of window.LIGATURES) {
    const row = document.createElement("tr");
    row.append(
      cell("td", "grapheme", lig.grapheme),
      cell("td", "sound", lig.sound),
      cell("td", "example", lig.example),
      cell("td", "rendered", lig.example),
      cell("td", "remark", lig.note || "—"),
    );
    tbody.append(row);
  }
})();
