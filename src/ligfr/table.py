"""La table des graphèmes français et des sons qu'ils notent.

Principe du projet : **un symbole, un son**. Chaque graphème de plusieurs
lettres qui note un son simple (``ph`` = /f/, ``eau`` = /o/, ``an`` = /ɑ̃/…)
est fondu en un seul glyphe par la fonction OpenType ``liga``.

La colonne ``sound`` est une transcription API simplifiée ; elle sert de
documentation et à la page de démonstration, pas au rendu (les ligatures sont
graphiques : les lettres restent reconnaissables).
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Ligature:
    """Un graphème lié et le son qu'il note."""

    grapheme: str
    sequence: tuple[str, ...]  # noms de glyphes de la police de base
    sound: str  # transcription API simplifiée
    example: str
    note: str = ""

    @property
    def glyph(self) -> str:
        """Nom du glyphe lié, en ASCII (les noms de glyphes n'acceptent pas œ)."""
        slug = self.grapheme.replace("œ", "oe").replace("æ", "ae")
        return f"{slug}.liga"


# L'ordre n'est pas significatif : le moteur trie les séquences de la plus
# longue à la plus courte avant de compiler la fonction.
LIGATURES: tuple[Ligature, ...] = (
    # --- consonnes -------------------------------------------------------
    Ligature("ph", ("p", "h"), "f", "phare"),
    Ligature("ch", ("c", "h"), "ʃ", "chat",
             note="sauf ch dur (chrétien, chœur)"),
    Ligature("gn", ("g", "n"), "ɲ", "montagne",
             note="sauf g+n en hiatus (stagner)"),
    Ligature("qu", ("q", "u"), "k", "quatre"),
    # --- voyelles orales -------------------------------------------------
    Ligature("eau", ("e", "a", "u"), "o", "beau"),
    Ligature("au", ("a", "u"), "o", "aussi"),
    Ligature("ai", ("a", "i"), "ɛ", "maison"),
    Ligature("ei", ("e", "i"), "ɛ", "neige"),
    Ligature("et", ("e", "t"), "e", "et", note="t final muet"),
    Ligature("ez", ("e", "z"), "e", "nez", note="z final muet"),
    Ligature("es", ("e", "s"), "ɛ", "les",
             note="monosyllabes les, des, mes, ses, ces, tes"),
    Ligature("eu", ("e", "u"), "ø", "deux"),
    Ligature("œu", ("oe", "u"), "ø", "cœur"),
    Ligature("ou", ("o", "u"), "u", "loup"),
    Ligature("oi", ("o", "i"), "wa", "roi"),
    # --- voyelles nasales ------------------------------------------------
    Ligature("an", ("a", "n"), "ɑ̃", "grand"),
    Ligature("am", ("a", "m"), "ɑ̃", "champ"),
    Ligature("en", ("e", "n"), "ɑ̃", "enfant"),
    Ligature("em", ("e", "m"), "ɑ̃", "temps"),
    Ligature("in", ("i", "n"), "ɛ̃", "vin"),
    Ligature("im", ("i", "m"), "ɛ̃", "important"),
    Ligature("ain", ("a", "i", "n"), "ɛ̃", "pain"),
    Ligature("ein", ("e", "i", "n"), "ɛ̃", "plein"),
    Ligature("aim", ("a", "i", "m"), "ɛ̃", "faim"),
    Ligature("on", ("o", "n"), "ɔ̃", "bon"),
    Ligature("om", ("o", "m"), "ɔ̃", "ombre"),
    Ligature("un", ("u", "n"), "œ̃", "brun"),
    Ligature("um", ("u", "m"), "œ̃", "parfum"),
)

# Lettres dont la ligature se compose en **superposant les hampes** : le a et le
# n partagent alors une seule barre verticale, le u et le n aussi, etc. Les
# autres ligatures utilisent un recouvrement de boîtes englobantes.
#: Ligatures contextuelles : elles ne se forment qu'à une position de mot
#: précise et passent par des règles dédiées.
CONTEXTUAL = frozenset({"et", "ez", "es"})

STEM_JOINS = frozenset(
    {"gn", "au", "ai", "an", "am", "in", "im", "ain", "aim", "un", "um"}
)

# Recouvrement des lettres sans hampe commune, en unités de police
# (Inter : 2048 unités/em). 120 soude franchement sans fermer les contre-formes.
OVERLAP = 120

# Consonnes dont le doublage est traité par une marque de gémination :
# nn, mm, ll, ss, tt, pp, rr, bb, cc, dd, ff, gg, zz.
GEMINATION = "bcdfglmnprstz"

# Marque de gémination : deux points écartés de la lettre (sous la lettre, ou
# au-dessus pour les descendantes comme p, q, g). Les points ne touchent pas.
GEMINATION_DOT_DIAMETER = 200
GEMINATION_DOT_SPACING = 300
GEMINATION_GAP = 140

# Fonte « Pile » : les lettres d'une ligature sont empilées verticalement,
# réduites à 62 % et écartées. Les piles de deux lettres suivent la ligne du
# haut (hauteur d'x) et dépassent sous la ligne de base ; les piles de trois
# lettres restent posées sur la ligne de base et montent.
STACK_SCALE = 0.62
STACK_GAP = 80
STACK_PADDING = 20

# Fonte « Superposé » : deux étages seulement. La transcription API est en
# haut, les lettres du graphème côte à côte en dessous, réduites. Les lettres
# ne sont jamais empilées : c'est le son qui se superpose à l'écriture.
OVERLAY_SOUND_SCALE = 0.30
OVERLAY_LETTER_SCALE = 0.46
OVERLAY_TOP_BASELINE = 1100
OVERLAY_BOTTOM_BASELINE = 0
OVERLAY_PADDING = 30

# Lettres muettes passées en exposant par la fonction calt : e final, s, t, d,
# x, p, z, c après n/r. La règle est heuristique (voir docs/phonologie.md).
SILENT_LETTERS = "estdxpzcgn"


def by_grapheme() -> dict[str, Ligature]:
    return {lig.grapheme: lig for lig in LIGATURES}


def sorted_for_feature() -> list[Ligature]:
    """Les séquences les plus longues d'abord (``ain`` avant ``ai``)."""
    return sorted(LIGATURES, key=lambda lig: (-len(lig.sequence), lig.grapheme))


def uses_stem_join(lig: Ligature) -> bool:
    return lig.grapheme in STEM_JOINS
