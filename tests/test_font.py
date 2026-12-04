"""Tests de la police Lig-FR.

Les tests construisent la police dans un dossier temporaire, puis interrogent
le résultat avec HarfBuzz : c'est le rendu réel qui est vérifié, pas seulement
la présence de règles dans le fichier.
"""

from __future__ import annotations

from pathlib import Path

import pytest
import uharfbuzz as hb
from fontTools.ttLib import TTFont

from ligfr.build import DEMO_HEADER, VARIANTS, build, demo_js
from ligfr.table import GEMINATION, LIGATURES, SILENT_LETTERS

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def built(tmp_path_factory) -> dict[str, Path]:
    out = tmp_path_factory.mktemp("ligfr")
    return build(out_dir=out, verbose=False)


@pytest.fixture(scope="session")
def font(built) -> TTFont:
    return TTFont(built["ttf"])


@pytest.fixture(scope="session")
def stacked(tmp_path_factory) -> dict[str, Path]:
    out = tmp_path_factory.mktemp("ligfr-pile")
    return build(out_dir=out, verbose=False, variant=VARIANTS[1])


@pytest.fixture(scope="session")
def stack_font(stacked) -> TTFont:
    return TTFont(stacked["ttf"])


@pytest.fixture(scope="session")
def overlaid(tmp_path_factory) -> dict[str, Path]:
    out = tmp_path_factory.mktemp("ligfr-superpose")
    return build(out_dir=out, verbose=False, variant=VARIANTS[2])


@pytest.fixture(scope="session")
def overlay_font(overlaid) -> TTFont:
    return TTFont(overlaid["ttf"])


class Shaper:
    """Petit façonneur HarfBuzz, avec noms de glyphes lisibles."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self.order = TTFont(path).getGlyphOrder()
        self.blob = hb.Blob.from_file_path(str(path))
        self.face = hb.Face(self.blob)
        self.font = hb.Font(self.face)

    def shape(self, text: str, liga: bool = True, features=None) -> list[str]:
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.font, buf, {"liga": liga} if features is None else features)
        return [self.order[info.codepoint] for info in buf.glyph_infos]

    def width(self, text: str, liga: bool = True, features=None) -> int:
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.font, buf, {"liga": liga} if features is None else features)
        return sum(pos.x_advance for pos in buf.glyph_positions)


@pytest.fixture(scope="session")
def shaper(built) -> Shaper:
    return Shaper(built["ttf"])


@pytest.fixture(scope="session")
def stack_shaper(stacked) -> Shaper:
    return Shaper(stacked["ttf"])


@pytest.fixture(scope="session")
def overlay_shaper(overlaid) -> Shaper:
    return Shaper(overlaid["ttf"])


# ---------------------------------------------------------------------------
# Chaque graphème se lie
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("lig", LIGATURES, ids=[lig.grapheme for lig in LIGATURES])
def test_every_ligature_is_one_glyph(shaper: Shaper, lig) -> None:
    # et/ez sont contextuelles : il leur faut une espace ou une ponctuation.
    # es ne se forme qu'après une coupure et une consonne initiale (les, des…).
    if lig.grapheme == "es":
        assert shaper.shape(" les ") == ["space", "l", "es.liga", "space"]
        return
    if lig.grapheme == "es":
        assert shaper.shape(" les ") == ["space", "l", lig.glyph, "space"]
    else:
        assert shaper.shape(lig.grapheme + " ") == [lig.glyph, "space"]


@pytest.mark.parametrize("lig", LIGATURES, ids=[lig.grapheme for lig in LIGATURES])
def test_ligature_is_narrower(shaper: Shaper, lig) -> None:
    text = " les " if lig.grapheme == "es" else lig.grapheme + " "
    on = shaper.width(text, features={"liga": True, "calt": False})
    off = shaper.width(text, features={"liga": False, "calt": False})
    assert on < off


# ---------------------------------------------------------------------------
# Le match le plus long : eau avant au, ain/ein/aim avant ai
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "word, expected",
    [
        ("beau", ["b", "eau.liga"]),
        ("aussi", ["au.liga", "s.gem", "i"]),
        ("pain", ["p", "ain.liga"]),
        ("plein", ["p", "l", "ein.liga"]),
        ("faim", ["f", "aim.liga"]),
        ("maison", ["m", "ai.liga", "s", "on.liga"]),
    ],
)
def test_longest_match(shaper: Shaper, word: str, expected: list[str]) -> None:
    assert shaper.shape(word) == expected


# ---------------------------------------------------------------------------
# Les nasales ne se lient pas quand elles ne sont pas nasales
# ---------------------------------------------------------------------------


BLOCKED = {
    "anne": {"an.liga"},
    "année": {"an.liga"},
    "banane": {"an.liga"},
    "animal": {"an.liga"},
    "bonne": {"on.liga"},
    "une": {"un.liga"},
    "vinyle": {"in.liga"},
    "automne": {"om.liga"},
    "femme": {"em.liga"},
    "ami": {"am.liga"},
    "bon ami": {"on.liga"},
}


@pytest.mark.parametrize("word, forbidden", BLOCKED.items(), ids=BLOCKED.keys())
def test_nasal_blocking(shaper: Shaper, word: str, forbidden: set[str]) -> None:
    shaped = set(shaper.shape(word))
    assert not (shaped & forbidden), f"{word} ne devrait pas produire {forbidden}"


@pytest.mark.parametrize(
    "word, expected",
    [
        ("grand", "an.liga"),
        ("enfant", "en.liga"),
        ("enfant", "an.liga"),
        ("champ", "am.liga"),
        ("temps", "em.liga"),
        ("vin", "in.liga"),
        ("important", "im.liga"),
        ("bon", "on.liga"),
        ("ombre", "om.liga"),
        ("brun", "un.liga"),
        ("parfum", "um.liga"),
        ("bon jour", "on.liga"),
        ("onze", "on.liga"),
    ],
)
def test_nasal_ligatures(shaper: Shaper, word: str, expected: str) -> None:
    assert expected in shaper.shape(word)


def test_liaison_blocks_nasal(shaper: Shaper) -> None:
    """Devant une voyelle de liaison, le n est prononcé : pas de ligature."""
    assert "on.liga" not in shaper.shape("bon ami")
    assert "on.liga" in shaper.shape("bon jour")


# ---------------------------------------------------------------------------
# Hors ligatures, le texte est intact
# ---------------------------------------------------------------------------


def test_ligatures_can_be_disabled(shaper: Shaper) -> None:
    assert shaper.shape("phare", liga=False) == ["p", "h", "a", "r", "e"]
    assert shaper.shape("anne", features={"clig": False, "liga": False}) == [
        "a",
        "n",
        "n",
        "e",
    ]


def test_uppercase_is_untouched(shaper: Shaper) -> None:
    shaped = shaper.shape("PHARE")
    assert shaped and not any(name.endswith(".liga") for name in shaped)


def test_no_nasal_glyph_leaks_when_disabled(shaper: Shaper) -> None:
    assert shaper.shape("anne", features={"clig": False, "liga": False}) == [
        "a",
        "n",
        "n",
        "e",
    ]


# ---------------------------------------------------------------------------
# Structure de la police
# ---------------------------------------------------------------------------


def test_family_names(font: TTFont) -> None:
    assert font["name"].getDebugName(1) == "Lig-FR"
    assert font["name"].getDebugName(2) == "Regular"
    assert font["name"].getDebugName(6) == "LigFR-Regular"
    assert font["name"].getDebugName(16) == "Lig-FR"


def test_version(font: TTFont) -> None:
    assert font["head"].fontRevision == pytest.approx(0.912, abs=0.001)


def test_default_shaping_applies_ligatures(shaper: Shaper) -> None:
    """Sans réglage explicite, HarfBuzz active liga : c'est le comportement web."""
    assert shaper.shape("phare", features={}) == ["ph.liga", "a", "r", "e"]


def test_clig_feature_exists(font: TTFont) -> None:
    tags = {
        record.FeatureTag
        for record in font["GSUB"].table.FeatureList.FeatureRecord
    }
    assert "clig" in tags


def test_calt_feature_exists(font: TTFont) -> None:
    tags = {
        record.FeatureTag
        for record in font["GSUB"].table.FeatureList.FeatureRecord
    }
    assert "calt" in tags


SILENT = {
    "chat ": ["ch.liga", "a", "t.sup", "space"],
    "maisons ": ["m", "ai.liga", "s", "on.liga", "s.sup", "space"],
    "grand ": ["g", "r", "an.liga", "d.sup", "space"],
    "deux ": ["d", "eu.liga", "x.sup", "space"],
    "beaucoup ": ["b", "eau.liga", "c", "ou.liga", "p.sup", "space"],
    "gaz ": ["g", "a", "z.sup", "space"],
    "blanc ": ["b", "l", "an.liga", "c.sup", "space"],
    "porte ": ["p", "o", "r", "t", "e.sup", "space"],
    "bonne ": ["b", "o", "n.gem", "e.sup", "space"],
    "ville ": ["v", "i", "l.gem", "e.sup", "space"],
    "une ": ["u", "n.nonnasal", "e.sup", "space"],
    "avec ": ["a", "v", "e", "c", "space"],
    "le ": ["l", "e", "space"],
    "année ": ["a", "n.gem", "eacute", "e.sup", "space"],
    "années ": ["a", "n.gem", "eacute", "e.sup", "s.sup", "space"],
    "portes ": ["p", "o", "r", "t", "e.sup", "s.sup", "space"],
    "tables ": ["t", "a", "b", "l", "e.sup", "s.sup", "space"],
    "elles ": ["e", "l.gem", "e.sup", "s.sup", "space"],
    "fêtes ": ["f", "ecircumflex", "t", "e", "s.sup", "space"],
    "pères ": ["p", "egrave", "r", "e.sup", "s.sup", "space"],
    "notes ": ["n", "o", "t", "e.sup", "s.sup", "space"],
    "vies ": ["v", "i", "e.sup", "s.sup", "space"],
    "grands ": ["g", "r", "an.liga", "d.sup", "s.sup", "space"],
    "petits ": ["p", "e", "t", "i", "t.sup", "s.sup", "space"],
    "temps ": ["t", "em.liga", "p.sup", "s.sup", "space"],
    "enfants ": ["en.liga", "f", "an.liga", "t.sup", "s.sup", "space"],
    "blancs ": ["b", "l", "an.liga", "c.sup", "s.sup", "space"],
    "poids ": ["p", "oi.liga", "d.sup", "s.sup", "space"],
    "longs ": ["l", "on.liga", "g.sup", "s.sup", "space"],
    "doigts ": ["d", "oi.liga", "g.sup", "t.sup", "s.sup", "space"],
    "vingt ": ["v", "in.liga", "g.sup", "t.sup", "space"],
    "sang ": ["s", "an.liga", "g.sup", "space"],
    " les ": ["space", "l", "es.liga", "space"],
    "êtes ": ["ecircumflex", "t", "e", "s.sup", "space"],
}


@pytest.mark.parametrize("word, expected", SILENT.items(), ids=SILENT.keys())
def test_silent_letters_in_superscript(shaper: Shaper, word: str, expected: list[str]) -> None:
    assert shaper.shape(word) == expected


def test_et_ez_ligatures(shaper: Shaper) -> None:
    assert shaper.shape("et ") == ["et.liga", "space"]
    assert shaper.shape("nez ") == ["n", "ez.liga", "space"]
    assert shaper.shape("jouet ") == ["j", "ou.liga", "et.liga", "space"]
    assert shaper.shape("chantez ") == ["ch.liga", "an.liga", "t", "ez.liga", "space"]
    assert "et.liga" not in shaper.shape("chouette ")
    assert "ez.liga" not in shaper.shape("gaz ")


def test_es_ligature_is_contextual(shaper: Shaper) -> None:
    """« es » = /ɛ/ dans les monosyllabes, pas dans « tables » ni « notes »."""
    assert shaper.shape(" les ") == ["space", "l", "es.liga", "space"]
    for word in ("des", "mes", "ses", "ces", "tes"):
        assert shaper.shape(f" {word} ") == [
            "space",
            word[0],
            "es.liga",
            "space",
        ]
    assert "es.liga" not in shaper.shape(" tables ")
    assert "es.liga" not in shaper.shape(" notes ")
    assert "es.liga" not in shaper.shape(" pères ")
    # La règle exige une coupure avant le mot, comme les autres contextuelles.
    assert "es.liga" not in shaper.shape("les ")
    assert "es.liga" not in shaper.shape("les")


def test_es_ligature_can_be_disabled(shaper: Shaper) -> None:
    shaped = shaper.shape(" les ", features={"liga": False})
    assert shaped == ["space", "l", "e", "s.sup", "space"]


def test_ent_silent_verbs(shaper: Shaper) -> None:
    """Le bloc « ent » des troisièmes personnes est entièrement muet."""
    assert shaper.shape(" chantent ") == [
        "space",
        "ch.liga",
        "an.liga",
        "t",
        "e.sup",
        "n.sup",
        "t.sup",
        "space",
    ]
    assert shaper.shape(" prennent ") == [
        "space",
        "p",
        "r",
        "e",
        "n.gem",
        "e.sup",
        "n.sup",
        "t.sup",
        "space",
    ]
    assert shaper.shape(" attendent ") == [
        "space",
        "a",
        "t.gem",
        "en.liga",
        "d",
        "e.sup",
        "n.sup",
        "t.sup",
        "space",
    ]
    # Les noms et adjectifs homographes gardent leur « en » nasal et leur t muet.
    assert shaper.shape("content ") == [
        "c",
        "on.liga",
        "t",
        "en.liga",
        "t.sup",
        "space",
    ]
    assert shaper.shape("vent ") == ["v", "en.liga", "t.sup", "space"]


def test_ent_silent_can_be_disabled(shaper: Shaper) -> None:
    shaped = shaper.shape(" chantent ", features={"calt": False})
    assert "e.ent" in shaped
    assert not any(name.endswith(".sup") for name in shaped)


def test_silent_e_needs_a_following_break(shaper: Shaper) -> None:
    """Sans espace ni ponctuation après, le e final n'est pas reconnu."""
    assert shaper.shape("année") == ["a", "n.gem", "eacute", "e"]
    assert shaper.shape("année ") == ["a", "n.gem", "eacute", "e.sup", "space"]


def test_silent_letters_can_be_disabled(shaper: Shaper) -> None:
    assert shaper.shape("chat ", features={"calt": False}) == [
        "ch.liga",
        "a",
        "t",
        "space",
    ]
    assert not any(
        name.endswith(".sup") for name in shaper.shape("maisons ", features={"calt": False})
    )


def test_superscript_is_raised(font: TTFont) -> None:
    glyf = font["glyf"]
    assert glyf["e.sup"].yMin > glyf["e"].yMin
    assert glyf["e.sup"].yMax <= font["OS/2"].sCapHeight


def test_superscript_glyphs_are_not_encoded(font: TTFont) -> None:
    encoded = set(font.getBestCmap().values())
    for letter in SILENT_LETTERS:
        assert f"{letter}.sup" not in encoded, letter


GEMINATED = {
    "anne": ["a", "n.gem", "e"],
    "année": ["a", "n.gem", "eacute", "e"],
    "bonne": ["b", "o", "n.gem", "e"],
    "femme": ["f", "e", "m.gem", "e"],
    "pomme": ["p", "o", "m.gem", "e"],
    "ville": ["v", "i", "l.gem", "e"],
    "appeler": ["a", "p.gem", "e", "l", "e", "r"],
    "arriver": ["a", "r.gem", "i", "v", "e", "r"],
    "addition": ["a", "d.gem", "i", "t", "i", "on.liga"],
    "abbaye": ["a", "b.gem", "a", "y", "e"],
    "accident": ["a", "c.gem", "i", "d", "en.liga", "t"],
    "affaire": ["a", "f.gem", "ai.liga", "r", "e"],
    "jazz": ["j", "a", "z.gem"],
    "attendre": ["a", "t.gem", "en.liga", "d", "r", "e"],
}


@pytest.mark.parametrize("word, expected", GEMINATED.items(), ids=GEMINATED.keys())
def test_gemination_is_default(shaper: Shaper, word: str, expected: list[str]) -> None:
    assert shaper.shape(word, features={}) == expected


def test_gemination_can_be_disabled(shaper: Shaper) -> None:
    assert shaper.shape("bonne", features={"clig": False}) == [
        "b",
        "o",
        "n.nonnasal",
        "n",
        "e",
    ]


def test_gemination_glyph_placement(font: TTFont) -> None:
    glyf = font["glyf"]
    assert glyf["n.gem"].yMin < glyf["n"].yMin
    assert glyf["p.gem"].yMax > glyf["p"].yMax


def test_single_consonant_is_untouched(shaper: Shaper) -> None:
    shaped = shaper.shape("animal")
    assert not any(name.endswith(".gem") for name in shaped)


def test_stack_family_names(stack_font: TTFont) -> None:
    assert stack_font["name"].getDebugName(1) == "Lig-FR Pile"
    assert stack_font["name"].getDebugName(6) == "LigFRPile-Regular"


def test_stack_metrics_fit_the_tallest_pile(stack_font: TTFont) -> None:
    assert stack_font["hhea"].ascent == 2900
    assert stack_font["hhea"].descent == -900
    tallest = max(stack_font["glyf"][lig.glyph].yMax for lig in LIGATURES)
    lowest = min(stack_font["glyf"][lig.glyph].yMin for lig in LIGATURES)
    assert tallest <= stack_font["hhea"].ascent
    assert lowest >= stack_font["hhea"].descent


def test_two_letter_stacks_follow_the_top_line(stack_font: TTFont) -> None:
    x_height = stack_font["OS/2"].sxHeight
    assert abs(stack_font["glyf"]["ph.liga"].yMax - x_height) <= 1
    assert stack_font["glyf"]["ph.liga"].yMin < 0
    assert stack_font["glyf"]["eau.liga"].yMin >= -50


@pytest.mark.parametrize("lig", LIGATURES, ids=[lig.grapheme for lig in LIGATURES])
def test_every_ligature_is_one_glyph_in_the_pile(stack_shaper: Shaper, lig) -> None:
    if lig.grapheme == "es":
        assert stack_shaper.shape(" les ") == ["space", "l", "es.liga", "space"]
        return
    if lig.grapheme == "es":
        assert stack_shaper.shape(" les ") == ["space", "l", lig.glyph, "space"]
    else:
        assert stack_shaper.shape(lig.grapheme + " ") == [lig.glyph, "space"]


@pytest.mark.parametrize("lig", LIGATURES, ids=[lig.grapheme for lig in LIGATURES])
def test_stack_is_taller_and_narrower(font: TTFont, stack_font: TTFont, lig) -> None:
    fused = font["glyf"][lig.glyph]
    piled = stack_font["glyf"][lig.glyph]
    assert (piled.yMax - piled.yMin) > (fused.yMax - fused.yMin)
    assert stack_font["hmtx"][lig.glyph][0] < font["hmtx"][lig.glyph][0]


def test_stack_glyphs_are_simple(stack_font: TTFont) -> None:
    for lig in LIGATURES:
        glyph = stack_font["glyf"][lig.glyph]
        assert glyph.numberOfContours > 0
        assert not getattr(glyph, "components", [])


def test_stack_shaping(stack_shaper: Shaper) -> None:
    assert stack_shaper.shape("phare") == ["ph.liga", "a", "r", "e"]
    assert stack_shaper.shape("pain") == ["p", "ain.liga"]
    assert stack_shaper.shape("bonne ") == ["b", "o", "n.gem", "e.sup", "space"]
    assert stack_shaper.shape("chat ") == ["ch.liga", "a", "t.sup", "space"]
    assert stack_shaper.shape("maisons ") == [
        "m",
        "ai.liga",
        "s",
        "on.liga",
        "s.sup",
        "space",
    ]
    assert stack_shaper.shape("et ") == ["et.liga", "space"]
    assert stack_shaper.shape("nez ") == ["n", "ez.liga", "space"]
    assert stack_shaper.shape("années ") == [
        "a",
        "n.gem",
        "eacute",
        "e.sup",
        "s.sup",
        "space",
    ]
    assert stack_shaper.shape("grands ") == [
        "g",
        "r",
        "an.liga",
        "d.sup",
        "s.sup",
        "space",
    ]


# ---------------------------------------------------------------------------
# La fonte Superposé : phonétique au-dessus, lettres en dessous
# ---------------------------------------------------------------------------


def test_overlay_family_names(overlay_font: TTFont) -> None:
    assert overlay_font["name"].getDebugName(1) == "Lig-FR Superposé"
    assert overlay_font["name"].getDebugName(6) == "LigFRSuperpose-Regular"


def test_overlay_metrics_fit_the_two_tiers(overlay_font: TTFont) -> None:
    assert overlay_font["hhea"].ascent == 2200
    assert overlay_font["hhea"].descent == -500
    tallest = max(overlay_font["glyf"][lig.glyph].yMax for lig in LIGATURES)
    lowest = min(overlay_font["glyf"][lig.glyph].yMin for lig in LIGATURES)
    assert tallest <= overlay_font["hhea"].ascent
    assert lowest >= overlay_font["hhea"].descent


@pytest.mark.parametrize("lig", LIGATURES, ids=[lig.grapheme for lig in LIGATURES])
def test_overlay_glyph_has_two_tiers(overlay_font: TTFont, lig) -> None:
    """Le glyphe a deux zones d'encre séparées : phonétique en haut, lettres en bas."""
    glyph = overlay_font["glyf"][lig.glyph]
    assert glyph.yMax > 1400, lig.glyph
    assert -300 < glyph.yMin <= 0, lig.glyph
    coordinates, _, _ = glyph.getCoordinates(overlay_font["glyf"])
    ys = [point[1] for point in coordinates]
    assert any(y < 700 for y in ys), lig.glyph
    assert any(y > 800 for y in ys), lig.glyph
    # Personne ne traverse la bande vide entre les deux étages : le point du i
    # monte à 708, le ʃ descend à 800.
    assert not any(720 <= y <= 780 for y in ys), lig.glyph


@pytest.mark.parametrize("lig", LIGATURES, ids=[lig.grapheme for lig in LIGATURES])
def test_every_ligature_is_one_glyph_in_the_overlay(overlay_shaper: Shaper, lig) -> None:
    if lig.grapheme == "es":
        assert overlay_shaper.shape(" les ") == ["space", "l", "es.liga", "space"]
        return
    if lig.grapheme == "es":
        assert overlay_shaper.shape(" les ") == ["space", "l", lig.glyph, "space"]
    else:
        assert overlay_shaper.shape(lig.grapheme + " ") == [lig.glyph, "space"]


@pytest.mark.parametrize(
    "lig",
    [lig for lig in LIGATURES if len(lig.sequence) == 3],
    ids=[lig.grapheme for lig in LIGATURES if len(lig.sequence) == 3],
)
def test_three_letter_overlay_is_side_by_side(
    overlay_font: TTFont, stack_font: TTFont, lig
) -> None:
    """Les trois lettres restent côte à côte : plus large et moins haut que la Pile."""
    over = overlay_font["glyf"][lig.glyph]
    piled = stack_font["glyf"][lig.glyph]
    assert (over.yMax - over.yMin) < (piled.yMax - piled.yMin)
    assert overlay_font["hmtx"][lig.glyph][0] > 1.25 * stack_font["hmtx"][lig.glyph][0]


def test_overlay_has_two_colours(overlay_font: TTFont) -> None:
    """COLR : les lettres à l'encre (0), le phonétique au vermillon (1)."""
    assert "COLR" in overlay_font
    assert "CPAL" in overlay_font
    colr = overlay_font["COLR"]
    assert colr.version == 0
    for lig in LIGATURES:
        layers = colr.ColorLayers[lig.glyph]
        assert len(layers) == 2, lig.glyph
        names = [layer.name for layer in layers]
        assert f"{lig.glyph}.letters" in names, lig.glyph
        assert f"{lig.glyph}.sound" in names, lig.glyph
        assert {layer.colorID for layer in layers} == {0, 1}, lig.glyph
    cpal = overlay_font["CPAL"]
    assert len(cpal.palettes) == 1
    assert len(cpal.palettes[0]) >= 2


def test_overlay_sound_is_smaller_than_letters() -> None:
    """Le phonétique est une annotation : il doit rester plus petit que les lettres."""
    from ligfr.table import OVERLAY_LETTER_SCALE, OVERLAY_SOUND_SCALE

    assert OVERLAY_SOUND_SCALE < OVERLAY_LETTER_SCALE


def test_overlay_glyphs_are_simple(overlay_font: TTFont) -> None:
    for lig in LIGATURES:
        glyph = overlay_font["glyf"][lig.glyph]
        assert glyph.numberOfContours > 0, lig.glyph
        assert not getattr(glyph, "components", []), lig.glyph


def test_overlay_glyphs_are_not_encoded(overlay_font: TTFont) -> None:
    encoded = set(overlay_font.getBestCmap().values())
    for lig in LIGATURES:
        assert lig.glyph not in encoded, lig.glyph


def test_overlay_shaping(overlay_shaper: Shaper) -> None:
    assert overlay_shaper.shape("phare") == ["ph.liga", "a", "r", "e"]
    assert overlay_shaper.shape("pain") == ["p", "ain.liga"]
    assert overlay_shaper.shape("bonne ") == ["b", "o", "n.gem", "e.sup", "space"]
    assert overlay_shaper.shape("chat ") == ["ch.liga", "a", "t.sup", "space"]
    assert overlay_shaper.shape("maisons ") == [
        "m",
        "ai.liga",
        "s",
        "on.liga",
        "s.sup",
        "space",
    ]
    assert overlay_shaper.shape("et ") == ["et.liga", "space"]
    assert overlay_shaper.shape("nez ") == ["n", "ez.liga", "space"]
    assert overlay_shaper.shape("années ") == [
        "a",
        "n.gem",
        "eacute",
        "e.sup",
        "s.sup",
        "space",
    ]
    assert overlay_shaper.shape("grands ") == [
        "g",
        "r",
        "an.liga",
        "d.sup",
        "s.sup",
        "space",
    ]


def test_overlay_historical_long_s(overlay_shaper: Shaper) -> None:
    assert "longs" in overlay_shaper.shape("maison", features={"ss09": True})


def test_ss09_feature_exists(font: TTFont) -> None:
    tags = {
        record.FeatureTag
        for record in font["GSUB"].table.FeatureList.FeatureRecord
    }
    assert "ss09" in tags


def test_historical_long_s(shaper: Shaper) -> None:
    assert shaper.shape("maison", features={"ss09": True}) == [
        "m",
        "ai.liga",
        "longs",
        "on.liga",
    ]
    assert shaper.shape("sons", features={"ss09": True}) == ["longs", "on.liga", "s"]
    assert shaper.shape("histoire", features={"ss09": True}) == [
        "h",
        "i",
        "longs",
        "t",
        "oi.liga",
        "r",
        "e",
    ]
    assert "longs" not in shaper.shape("poisson", features={"ss09": True})
    assert shaper.shape("français ", features={"ss09": True})[-2:] == ["s.sup", "space"]


def test_stack_historical_long_s(stack_shaper: Shaper) -> None:
    assert "longs" in stack_shaper.shape("maison", features={"ss09": True})


def test_kerning_is_preserved(font: TTFont) -> None:
    assert "GPOS" in font
    tags = {
        record.FeatureTag
        for record in font["GPOS"].table.FeatureList.FeatureRecord
    }
    assert "kern" in tags


def test_demo_assets_exist() -> None:
    for relative in (
        "index.html",
        "test.html",
        "demo/style.css",
        "demo/test.css",
        "demo/app.js",
        "demo/test.js",
        "demo/ligatures.js",
        "dist/LigFR-Regular.woff2",
        "dist/LigFR-Regular.ttf",
        "dist/LigFRPile-Regular.woff2",
        "dist/LigFRPile-Regular.ttf",
        "dist/LigFRSuperpose-Regular.woff2",
        "dist/LigFRSuperpose-Regular.ttf",
    ):
        assert (ROOT / relative).is_file(), relative


def test_liga_feature_exists(font: TTFont) -> None:
    tags = {
        record.FeatureTag
        for record in font["GSUB"].table.FeatureList.FeatureRecord
    }
    assert "liga" in tags


def test_ligature_glyphs_are_simple_after_union(font: TTFont) -> None:
    """Les contours sont fusionnés : pas de composants superposés."""
    glyf = font["glyf"]
    for lig in LIGATURES:
        glyph = glyf[lig.glyph]
        assert glyph.numberOfContours > 0, lig.glyph
        assert not getattr(glyph, "components", []), lig.glyph


def test_ligature_glyphs_are_not_encoded(font: TTFont) -> None:
    encoded = set(font.getBestCmap().values())
    for lig in LIGATURES:
        assert lig.glyph not in encoded, lig.glyph


def test_all_ligature_glyphs_exist(font: TTFont) -> None:
    order = set(font.getGlyphOrder())
    for lig in LIGATURES:
        assert lig.glyph in order, lig.glyph
    for letter in GEMINATION:
        assert f"{letter}.gem" in order, letter
    for letter in SILENT_LETTERS:
        assert f"{letter}.sup" in order, letter
    assert "n.nonnasal" in order
    assert "m.nonnasal" in order
    assert "e.ent" in order


def test_woff2_is_valid(built) -> None:
    woff2 = TTFont(built["woff2"])
    assert woff2.flavor == "woff2"
    assert len(woff2.getGlyphOrder()) == len(TTFont(built["ttf"]).getGlyphOrder())


def test_subset_keeps_french(font: TTFont) -> None:
    cmap = font.getBestCmap()
    for char in "aàâäéèêëîïôöùûüÿçœæ«»’…€":
        assert ord(char) in cmap, char


# ---------------------------------------------------------------------------
# Données de la démonstration : une seule source de vérité
# ---------------------------------------------------------------------------


def test_demo_data_is_generated_from_table() -> None:
    current = (ROOT / "demo" / "ligatures.js").read_text(encoding="utf-8")
    assert current == DEMO_HEADER + demo_js()
