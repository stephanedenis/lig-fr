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

# Recouvrement des lettres à l'intérieur d'un glyphe lié, en unités de police
# (Inter : 2048 unités/em). Un léger recouvrement suffit à souder les lettres ;
# les triples graphèmes sont un peu moins serrés pour rester lisibles.
OVERLAP = 45
OVERLAP_TRIPLE = 40

# Surcharges ponctuelles, à ajuster après contrôle du rendu.
OVERLAP_OVERRIDES: dict[str, int] = {}


def by_grapheme() -> dict[str, Ligature]:
    return {lig.grapheme: lig for lig in LIGATURES}


def sorted_for_feature() -> list[Ligature]:
    """Les séquences les plus longues d'abord (``ain`` avant ``ai``)."""
    return sorted(LIGATURES, key=lambda lig: (-len(lig.sequence), lig.grapheme))


def overlap_for(lig: Ligature) -> int:
    if lig.grapheme in OVERLAP_OVERRIDES:
        return OVERLAP_OVERRIDES[lig.grapheme]
    return OVERLAP if len(lig.sequence) == 2 else OVERLAP_TRIPLE
