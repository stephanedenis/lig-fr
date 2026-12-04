(() => {
  "use strict";

  const MEASURE_PX = 64;
  const POSITIVE_MIN_DROP = 0.03;
  // Superposé : la rangée phonétique peut compenser la réduction de largeur.
  // `oi` (`wa`, deux symboles) frôle la largeur de la séquence nue ; on se
  // contente d'un écart mesurable pour détecter la substitution.
  const OVERLAY_MIN_DELTA = 0.005;
  const NEGATIVE_MAX_DELTA = 0.02;

  // Mots qui contiennent une séquence trompeuse : la largeur ne doit pas bouger.
  const DOUBLING = [
    ["bonne", "nn"],
    ["année", "nn"],
    ["femme", "mm"],
    ["pomme", "mm"],
    ["ville", "ll"],
    ["appeler", "pp"],
    ["arriver", "rr"],
    ["addition", "dd"],
    ["abbaye", "bb"],
    ["accident", "cc"],
    ["affaire", "ff"],
    ["jazz", "zz"],
    ["attendre", "tt"],
  ];

  const SILENT = [
    ["chat", "t"],
    ["maisons", "s"],
    ["grand", "d"],
    ["deux", "x"],
    ["beaucoup", "p"],
    ["riz", "z"],
    ["blanc", "c"],
    ["porte", "e"],
    ["bonne", "e"],
    ["ville", "e"],
    ["année", "e final"],
    ["années", "e + s"],
    ["portes", "e + s"],
    ["grands", "d + s"],
    ["petits", "t + s"],
    ["temps", "p + s"],
    ["longs", "g + s"],
    ["doigts", "g + t + s"],
  ];

  const NEGATIVE = [
    ["anne", "an devant n"],
    ["année", "an devant n"],
    ["animal", "an devant voyelle"],
    ["banane", "an devant voyelle"],
    ["bonne", "on devant n"],
    ["pomme", "om devant m"],
    ["une", "un devant voyelle"],
    ["vinyle", "in devant y"],
    ["femme", "em devant m"],
    ["ami", "am devant voyelle"],
    ["bon ami", "liaison : le n est prononcé"],
    ["PHARE", "majuscules non traitées"],
  ];

  const $ = (id) => document.getElementById(id);
  const els = {
    status: $("status"),
    statusDot: $("status-dot"),
    statusText: $("status-text"),
    scorePos: $("score-pos"),
    scoreNeg: $("score-neg"),
    scoreGem: $("score-gem"),
    scoreSilent: $("score-silent"),
    run: $("run"),
    copy: $("copy"),
    tbodyPos: $("tbody-pos"),
    tbodyNeg: $("tbody-neg"),
    tbodyGem: $("tbody-gem"),
    tbodySilent: $("tbody-silent"),
    probe: $("probe"),
    probeOn: $("probe-on"),
    probeOff: $("probe-off"),
    probeResult: $("probe-result"),
    detailFamily: $("detail-family"),
    detailCheck: $("detail-check"),
    detailUa: $("detail-ua"),
    family: $("family"),
  };

  let available = false;
  let report = [];
  let lastSummary = { pos: "—", neg: "—", gem: "—", silent: "—" };
  let probeTimer = 0;

  const measure = (text, liga = 1, clig = 1, calt = 1) => {
    const span = document.createElement("span");
    span.className = "measure";
    span.style.fontFeatureSettings =
      `"liga" ${liga ? 1 : 0}, "clig" ${clig ? 1 : 0}, "calt" ${calt ? 1 : 0}`;
    span.textContent = text;
    document.body.append(span);
    const width = span.getBoundingClientRect().width;
    span.remove();
    return width;
  };

  const drop = (on, off) => (off > 0 ? (off - on) / off : 0);
  const fmtPct = (value) =>
    `${value >= 0 ? "+" : ""}${(value * 100).toFixed(1)} %`;
  const fmtPx = (value) => `${value.toFixed(1)} px`;

  const cell = (tag, className, text) => {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  };

  const badge = (ok) => cell("span", `badge ${ok ? "pass" : "fail"}`, ok ? "OK" : "ÉCHEC");

  const setStatus = (kind, text) => {
    els.statusDot.className = `dot ${kind}`;
    els.statusText.textContent = text;
  };

  const addRow = (tbody, cells, ok) => {
    const row = document.createElement("tr");
    for (const [tag, className, text] of cells) {
      row.append(cell(tag, className, text));
    }
    const state = cell("td", "", undefined);
    state.append(badge(ok));
    row.append(state);
    tbody.append(row);
  };

  const positiveCases = () =>
    Array.isArray(window.LIGATURES) ? window.LIGATURES : [];

  const selectedFamily = () => {
    if (document.body.classList.contains("pile")) return "Lig-FR Pile";
    if (document.body.classList.contains("overlay")) return "Lig-FR Superposé";
    return "Lig-FR";
  };

  async function run() {
    els.run.disabled = true;
    const familyName = selectedFamily();
    const overlay = document.body.classList.contains("overlay");
    setStatus("loading", `Chargement de ${familyName}…`);
    els.tbodyPos.replaceChildren();
    els.tbodyNeg.replaceChildren();
    els.tbodyGem.replaceChildren();
    els.tbodySilent.replaceChildren();
    report = [];

    if (!document.fonts || typeof document.fonts.load !== "function") {
      setStatus("error", "Ce navigateur n'expose pas l'API FontFaceSet : test impossible.");
      els.scorePos.textContent = "—";
      els.scoreNeg.textContent = "—";
      els.scoreGem.textContent = "—";
      els.scoreSilent.textContent = "—";
      els.run.disabled = false;
      return;
    }

    try {
      await document.fonts.load(`${MEASURE_PX}px "${familyName}"`);
    } catch (_) {
      /* le test ci-dessous dira si la police est disponible */
    }
    await document.fonts.ready;
    available = document.fonts.check(`${MEASURE_PX}px "${familyName}"`);

    const positives = positiveCases();
    let posPass = 0;
    for (const lig of positives) {
      const needsLeading = lig.grapheme === "es";
      const needsTrailing =
        lig.grapheme === "et" || lig.grapheme === "ez" || needsLeading;
      const trigger = (text) =>
        `${needsLeading ? "\u00A0" : ""}${text}${needsTrailing ? "\u00A0" : ""}`;
      const measured = `${trigger(lig.example)} `;
      const on = measure(measured, true, true, false);
      const off = measure(measured, false, true, false);
      const delta = drop(on, off);
      // Superposé : la rangée phonétique peut élargir le glyphe ; c'est la
      // présence d'une substitution qui compte, pas le sens de l'écart.
      const ok =
        available &&
        (overlay
          ? Math.abs(delta) >= OVERLAY_MIN_DELTA
          : delta >= POSITIVE_MIN_DROP);
      if (ok) posPass += 1;
      addRow(
        els.tbodyPos,
        [
          ["td", "grapheme", trigger(lig.grapheme)],
          ["td", "word", trigger(lig.example)],
          ["td", "sound", lig.sound],
          ["td", "measure-line", `${fmtPx(on)} / ${fmtPx(off)}`],
          ["td", "measure-line", fmtPct(delta)],
        ],
        ok,
      );
      report.push(`${ok ? "OK   " : "ÉCHEC"} ligature ${lig.grapheme} — ${lig.example} : ${fmtPct(delta)}`);
    }

    let negPass = 0;
    for (const [word, reason] of NEGATIVE) {
      const on = measure(word, true);
      const off = measure(word, false);
      const delta = drop(on, off);
      const ok = available && Math.abs(delta) <= NEGATIVE_MAX_DELTA;
      if (ok) negPass += 1;
      addRow(
        els.tbodyNeg,
        [
          ["td", "word", word],
          ["td", "", reason],
          ["td", "measure-line", `${fmtPx(on)} / ${fmtPx(off)}`],
          ["td", "measure-line", fmtPct(delta)],
        ],
        ok,
      );
      report.push(`${ok ? "OK   " : "ÉCHEC"} blocage ${word} : ${fmtPct(delta)}`);
    }

    let gemPass = 0;
    for (const [word, label] of DOUBLING) {
      const on = measure(word, true, true);
      const off = measure(word, true, false);
      const delta = drop(on, off);
      const ok = available && delta >= 0.03;
      if (ok) gemPass += 1;
      addRow(
        els.tbodyGem,
        [
          ["td", "word", word],
          ["td", "", label],
          ["td", "measure-line", `${fmtPx(on)} / ${fmtPx(off)}`],
          ["td", "measure-line", fmtPct(delta)],
        ],
        ok,
      );
      report.push(`${ok ? "OK   " : "ÉCHEC"} doublage ${word} : ${fmtPct(delta)}`);
    }

    let silentPass = 0;
    for (const [word, letter] of SILENT) {
      const on = measure(`${word} `, true, true, true);
      const off = measure(`${word} `, true, true, false);
      const delta = drop(on, off);
      const ok = available && delta >= 0.02;
      if (ok) silentPass += 1;
      addRow(
        els.tbodySilent,
        [
          ["td", "word", `${word}\u00A0`],
          ["td", "sound", letter],
          ["td", "measure-line", `${fmtPx(on)} / ${fmtPx(off)}`],
          ["td", "measure-line", fmtPct(delta)],
        ],
        ok,
      );
      report.push(`${ok ? "OK   " : "ÉCHEC"} lettre muette ${word} : ${fmtPct(delta)}`);
    }

    lastSummary = {
      pos: `${posPass}/${positives.length}`,
      neg: `${negPass}/${NEGATIVE.length}`,
      gem: `${gemPass}/${DOUBLING.length}`,
      silent: `${silentPass}/${SILENT.length}`,
    };
    els.scorePos.textContent = lastSummary.pos;
    els.scoreNeg.textContent = lastSummary.neg;
    els.scoreGem.textContent = lastSummary.gem;
    els.scoreSilent.textContent = lastSummary.silent;

    if (available) {
      const allOk =
        posPass === positives.length &&
        negPass === NEGATIVE.length &&
        gemPass === DOUBLING.length &&
        silentPass === SILENT.length;
      const failures =
        positives.length - posPass +
        (NEGATIVE.length - negPass) +
        (DOUBLING.length - gemPass) +
        (SILENT.length - silentPass);
      setStatus(
        allOk ? "ok" : "error",
        allOk
          ? `${familyName} chargée : ${lastSummary.pos} ligatures, ${lastSummary.neg} blocages, ${lastSummary.gem} doublages, ${lastSummary.silent} muettes.`
          : `Police chargée, mais ${failures} test${failures > 1 ? "s" : ""} échoue${failures > 1 ? "nt" : ""}.`,
      );
    } else {
      setStatus(
        "error",
        "Police non chargée — vérifiez que dist/LigFR-Regular.woff2 est servi par le même site.",
      );
    }

    els.detailFamily.textContent = getComputedStyle(els.probeOn).fontFamily;
    els.detailCheck.textContent = available
      ? `oui — document.fonts.check(« ${familyName} »)`
      : "non — la famille de repli est utilisée";
    els.detailUa.textContent = navigator.userAgent;

    els.run.disabled = false;
    updateProbe();
  }

  function updateProbe() {
    const text = els.probe.value || " ";
    els.probeOn.textContent = text;
    els.probeOff.textContent = text;
    if (!document.fonts) return;
    const on = measure(text, true);
    const off = measure(text, false);
    const delta = drop(on, off);
    if (!available) {
      els.probeResult.textContent = "Police non chargée : le comparateur affiche la famille de repli.";
    } else if (Math.abs(delta) < 0.005) {
      els.probeResult.textContent =
        `Largeur identique (${fmtPx(off)}) : aucune ligature détectée dans ce texte.`;
    } else {
      els.probeResult.textContent =
        `Écart de largeur : ${fmtPct(delta)} (${fmtPx(on)} avec ligatures, ${fmtPx(off)} sans).`;
    }
  }

  async function copyReport() {
    const lines = [
      "Lig-FR — rapport de test navigateur",
      `Date : ${new Date().toISOString()}`,
      `Police chargée : ${available ? "oui" : "non"}`,
      `Famille : ${selectedFamily()}`,
      `Ligatures : ${lastSummary.pos}`,
      `Blocages : ${lastSummary.neg}`,
      `Doublages : ${lastSummary.gem}`,
      `Lettres muettes : ${lastSummary.silent}`,
      `Navigateur : ${navigator.userAgent}`,
      "",
      ...report,
    ].join("\n");
    const original = els.copy.textContent;
    try {
      await navigator.clipboard.writeText(lines);
      els.copy.textContent = "Copié";
    } catch (_) {
      els.copy.textContent = "Copie impossible";
    }
    window.setTimeout(() => {
      els.copy.textContent = original;
    }, 1800);
  }

  els.family.addEventListener("change", () => {
    document.body.classList.toggle("pile", els.family.value === "pile");
    document.body.classList.toggle("overlay", els.family.value === "overlay");
    run();
  });

  const params = new URLSearchParams(window.location.search);
  const fonte = params.get("fonte");
  if (fonte === "pile") {
    els.family.value = "pile";
    document.body.classList.add("pile");
  } else if (fonte === "overlay" || fonte === "superpose") {
    els.family.value = "overlay";
    document.body.classList.add("overlay");
  }

  els.run.addEventListener("click", run);
  els.copy.addEventListener("click", copyReport);
  els.probe.addEventListener("input", () => {
    window.clearTimeout(probeTimer);
    probeTimer = window.setTimeout(updateProbe, 120);
  });

  if (!Array.isArray(window.LIGATURES)) {
    setStatus("error", "demo/ligatures.js n'a pas chargé : la table des graphèmes est absente.");
    els.run.disabled = false;
    return;
  }

  run();
})();
