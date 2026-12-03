(() => {
  "use strict";

  const body = document.body;
  const toggle = document.getElementById("liga");
  const gemination = document.getElementById("gem");
  const silent = document.getElementById("silent");
  const size = document.getElementById("size");
  const sizeValue = document.getElementById("size-value");
  const specimen = document.getElementById("sample");

  const apply = () => {
    const liga = toggle.checked ? 1 : 0;
    const clig = gemination.checked ? 1 : 0;
    const calt = silent.checked ? 1 : 0;
    document.documentElement.style.setProperty("--liga", String(liga));
    document.documentElement.style.setProperty("--clig", String(clig));
    document.documentElement.style.setProperty("--calt", String(calt));
    document.documentElement.style.setProperty("--size", `${size.value}px`);
    if (specimen) {
      specimen.style.fontFeatureSettings = `"liga" ${liga}, "clig" ${clig}, "calt" ${calt}`;
    }
    sizeValue.textContent = size.value;
    try {
      localStorage.setItem(
        "ligfr",
        JSON.stringify({
          on: toggle.checked,
          gem: gemination.checked,
          silent: silent.checked,
          size: size.value,
        }),
      );
    } catch (_) {
      /* stockage indisponible (file://, navigation privée) : sans effet */
    }
  };

  try {
    const saved = JSON.parse(localStorage.getItem("ligfr") || "null");
    if (saved) {
      toggle.checked = saved.on !== false;
      gemination.checked = saved.gem !== false;
      silent.checked = saved.silent !== false;
      size.value = saved.size || size.value;
    }
  } catch (_) {
    /* rien à restaurer */
  }

  toggle.addEventListener("change", apply);
  gemination.addEventListener("change", apply);
  silent.addEventListener("change", apply);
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
