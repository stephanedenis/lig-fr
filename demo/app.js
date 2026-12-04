(() => {
  "use strict";

  const body = document.body;
  const toggle = document.getElementById("liga");
  const gemination = document.getElementById("gem");
  const silent = document.getElementById("silent");
  const historical = document.getElementById("history");
  const size = document.getElementById("size");
  const sizeValue = document.getElementById("size-value");
  const specimen = document.getElementById("sample");
  const family = document.getElementById("family");

  const apply = () => {
    body.classList.toggle("pile", family.value === "pile");
    body.classList.toggle("overlay", family.value === "overlay");
    const liga = toggle.checked ? 1 : 0;
    const clig = gemination.checked ? 1 : 0;
    const calt = silent.checked ? 1 : 0;
    const ss09 = historical.checked ? 1 : 0;
    document.documentElement.style.setProperty("--liga", String(liga));
    document.documentElement.style.setProperty("--clig", String(clig));
    document.documentElement.style.setProperty("--calt", String(calt));
    document.documentElement.style.setProperty("--ss09", String(ss09));
    document.documentElement.style.setProperty("--size", `${size.value}px`);
    if (specimen) {
      specimen.style.fontFeatureSettings = `"liga" ${liga}, "clig" ${clig}, "calt" ${calt}, "ss09" ${ss09}`;
    }
    sizeValue.textContent = size.value;
    try {
      localStorage.setItem(
        "ligfr",
        JSON.stringify({
          on: toggle.checked,
          gem: gemination.checked,
          silent: silent.checked,
          history: historical.checked,
          family: family.value,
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
      historical.checked = saved.history === true;
      family.value = ["pile", "overlay"].includes(saved.family)
        ? saved.family
        : "fused";
      size.value = saved.size || size.value;
    }
  } catch (_) {
    /* rien à restaurer */
  }

  toggle.addEventListener("change", apply);
  gemination.addEventListener("change", apply);
  silent.addEventListener("change", apply);
  historical.addEventListener("change", apply);
  family.addEventListener("change", apply);
  size.addEventListener("input", apply);
  const params = new URLSearchParams(window.location.search);
  if (params.get("fonte") === "pile") {
    family.value = "pile";
  } else if (["overlay", "superpose"].includes(params.get("fonte"))) {
    family.value = "overlay";
  }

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
    const needsLeading = lig.grapheme === "es";
    const needsTrailing =
      lig.grapheme === "et" || lig.grapheme === "ez" || needsLeading;
    const trigger = (text) =>
      `${needsLeading ? "\u00A0" : ""}${text}${needsTrailing ? "\u00A0" : ""}`;
    const row = document.createElement("tr");
    row.append(
      cell("td", "grapheme", trigger(lig.grapheme)),
      cell("td", "sound", lig.sound),
      cell("td", "example", lig.example),
      cell("td", "rendered", trigger(lig.example)),
      cell("td", "remark", lig.note || "—"),
    );
    tbody.append(row);
  }
})();
