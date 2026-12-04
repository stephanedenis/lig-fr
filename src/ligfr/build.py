"""Construction de la police Lig-FR à partir d'Inter.

Le script :

1. instancie la variable Inter à ``wght=400`` et ``opsz=14`` ;
2. renomme la famille en ``Lig-FR`` (la police reste sous SIL OFL 1.1) ;
3. compose les glyphes liés (``ph.liga``, ``eau.liga``…) en superposant les
   hampes au contact et en fusionnant les contours (union booléenne) ;
4. traite le doublage des consonnes (``nn``, ``mm``, ``ll``, ``ss``…) par
   deux points de gémination, dans la fonction ``clig`` ;
5. passe les lettres muettes finales en exposant dans la fonction ``calt`` ;
6. ajoute des doublons ``n.nonnasal`` / ``m.nonnasal`` et une passe
   contextuelle qui empêche la ligature des nasales quand elles ne sont pas
   nasales (``anne``, ``animal``, ``bonne``, ``bon ami``…) ;
7. compile les fonctions OpenType ``clig``, ``calt`` et ``liga`` ;
8. sous-ensemble la police au latin, aux accents et à la ponctuation française ;
9. écrit ``dist/LigFR-Regular.ttf`` et ``dist/LigFR-Regular.woff2``.
"""

from __future__ import annotations

import argparse
import copy
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import pathops

from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.subset import Options, Subsetter
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphComponent
from fontTools.ttLib.tables import otTables
from fontTools.ttLib.tables.otTables import FeatureRecord
from fontTools.varLib.instancer import instantiateVariableFont

from .geometry import Geometry, draw_dot, overlap_offsets, stem_offsets, union_glyph
from .table import (
    CONTEXTUAL,
    GEMINATION,
    GEMINATION_DOT_DIAMETER,
    GEMINATION_DOT_SPACING,
    GEMINATION_GAP,
    LIGATURES,
    OVERLAP,
    OVERLAY_BOTTOM_BASELINE,
    OVERLAY_LETTER_SCALE,
    OVERLAY_PADDING,
    OVERLAY_SOUND_SCALE,
    OVERLAY_TOP_BASELINE,
    SILENT_LETTERS,
    STACK_GAP,
    STACK_PADDING,
    STACK_SCALE,
    sorted_for_feature,
    uses_stem_join,
)
from .lexicon import ENT_SILENT_WORDS, ES_WORDS

ROOT = Path(__file__).resolve().parents[2]
BASE_FONT = ROOT / "assets" / "Inter-var.ttf"
DIST = ROOT / "dist"

STYLE = "Regular"
VERSION = "0.912"

#: Métriques verticales de la fonte Pile : la pile la plus haute (trois lettres
#: dont un i pointé) monte à ~2818 unités ; l'ascendante est fixée à 2900.
STACK_ASCENDER = 2900
STACK_DESCENDER = -900
STACK_LINE_GAP = 80

#: Métriques verticales de la fonte Superposé : le ʃ de /ʃ/ monte à 2116
#: unités et descend à 800 ; les lettres du dessous, posées sur la ligne de
#: base, descendent à −239. L'ascendante laisse un peu d'air au-dessus.
OVERLAY_ASCENDER = 2200
OVERLAY_DESCENDER = -500
OVERLAY_LINE_GAP = 0


@dataclass(frozen=True, slots=True)
class Variant:
    key: str
    family: str
    ps_name: str
    stack: bool = False
    overlay: bool = False


VARIANTS = (
    Variant("fused", "Lig-FR", "LigFR-Regular"),
    Variant("stack", "Lig-FR Pile", "LigFRPile-Regular", stack=True),
    Variant(
        "overlay",
        "Lig-FR Superposé",
        "LigFRSuperpose-Regular",
        overlay=True,
    ),
)

#: Glyphes considérés comme des voyelles pour le blocage des nasales.
#: (Noms de glyphes : le lexer FEA n'accepte pas les caractères accentués.)
VOWELS = (
    "a e i o u y "
    "agrave acircumflex adieresis eacute egrave ecircumflex edieresis "
    "icircumflex idieresis ocircumflex odieresis "
    "ugrave ucircumflex udieresis ydieresis oe ae"
)

#: Le e muet passe en exposant (``e.sup``) et doit rester un contexte bloquant.
VOWELS_WITH_SUP = VOWELS + " e.sup"
LETTERS_WITH_SUP = None  # défini après LETTERS_EXCEPT_PB

#: Toutes les lettres moins ``p`` et ``b`` : une consonne nasale suivie de
#: ``p`` ou ``b`` est nasale (champ, ombre) ; suivie d'autre chose, non.
LETTERS_EXCEPT_PB = (
    "a c d e f g h i j k l m n o q r s t u v w x y z "
    "agrave acircumflex adieresis ccedilla "
    "eacute egrave ecircumflex edieresis "
    "icircumflex idieresis ocircumflex odieresis "
    "ugrave ucircumflex udieresis ydieresis oe ae"
)

LETTERS_WITH_SUP = LETTERS_EXCEPT_PB + " e.sup"

#: Plages conservées lors du sous-ensemble.
UNICODE_RANGES = (
    (0x0020, 0x024F),  # latin de base, latin-1, latin étendu A et B
    (0x0300, 0x036F),  # diacritiques combinants
    (0x2000, 0x206F),  # ponctuation générale (tirets, guillemets, espaces)
    (0x20AC, 0x20AC),  # euro
    (0x2116, 0x2116),  # numéro
)

#: Fonctions conservées lors du sous-ensemble (le reste d'Inter est écarté).
LAYOUT_FEATURES = [
    "ccmp",
    "locl",
    "clig",
    "liga",
    "ss09",
    "calt",
    "dlig",
    "kern",
    "mark",
    "mkmk",
    "rlig",
]


def _display(path: Path) -> Path | str:
    try:
        return path.relative_to(ROOT)
    except ValueError:
        return path


def _fixed_timestamp() -> int:
    """Secondes depuis 1904-01-01 (époque TrueType), figées à la version."""
    unix = datetime(2026, 1, 1, tzinfo=timezone.utc).timestamp()
    return int(unix) + 2_082_844_800


def _unicodes() -> list[int]:
    codes: list[int] = []
    for start, end in UNICODE_RANGES:
        codes.extend(range(start, end + 1))
    return codes


def _instantiate(base: Path) -> TTFont:
    font = TTFont(base)
    if "fvar" not in font:
        raise ValueError(f"{base} n'est pas une police variable")
    instantiateVariableFont(
        font, {"wght": 400, "opsz": 14}, inplace=True, updateFontNames=False
    )
    return font


def rename(font: TTFont, variant: Variant) -> None:
    """Donne à la police sa propre identité, sans effacer l'origine OFL."""
    name = font["name"]
    drop = {1, 2, 3, 4, 5, 6, 7, 8, 9, 11, 12, 16, 17, 18, 20, 21, 22, 25}
    for record in list(name.names):
        if record.nameID in drop:
            name.names.remove(record)

    copyright_notice = (
        "Copyright 2026 Stéphane Denis. "
        "Dérivé d'Inter, Copyright 2016 The Inter Project Authors "
        "(https://github.com/rsms/inter), sous SIL Open Font License 1.1."
    )
    records = {
        0: copyright_notice,
        1: variant.family,
        2: STYLE,
        3: f"{VERSION};LIGF;{variant.ps_name}",
        4: f"{variant.family} {STYLE}",
        5: f"Version {VERSION}",
        6: variant.ps_name,
        13: (
            "This Font Software is licensed under the SIL Open Font License, "
            "Version 1.1. This license is available with a FAQ at "
            "https://openfontlicense.org"
        ),
        14: "https://openfontlicense.org",
        16: variant.family,
        17: STYLE,
    }
    for name_id, value in records.items():
        name.setName(value, name_id, 3, 1, 0x409)  # Windows, Unicode, anglais
        name.setName(value, name_id, 1, 0, 0)  # Macintosh, roman

    font["head"].fontRevision = float(VERSION)
    font["OS/2"].achVendID = "LIGF"


def _add_composite(font: TTFont, name: str, parts: list[tuple[str, int]]) -> None:
    """Ajoute un glyphe composite fait de composants placés à des offsets."""
    glyf = font["glyf"]
    glyph = Glyph()
    glyph.numberOfContours = -1
    glyph.components = []
    for base_name, x_offset in parts:
        if base_name not in glyf:
            raise KeyError(f"glyphe de base absent d'Inter : {base_name}")
        component = GlyphComponent()
        component.glyphName = base_name
        component.x = x_offset
        component.y = 0
        component.flags = 0
        glyph.components.append(component)
    glyf[name] = glyph
    glyph.recalcBounds(glyf)
    font["hmtx"][name] = (font["hmtx"][parts[-1][0]][0] + parts[-1][1], glyph.xMin)


#: Lettres dont l'aperture doit rester ouverte dans une ligature soudée.
APERTURE_FIRST = frozenset({"c", "e", "oe"})
APERTURE_GAP = 60
APERTURE_BRIDGE_Y = 90
APERTURE_BRIDGE_THICKNESS = 90


def _nearest_y(profile: dict[int, tuple[float, float]], target: int) -> int:
    return min(profile, key=lambda y: abs(y - target))


def _capsule_path(x0: float, x1: float, y: float, thickness: float):
    """Pleine barre à bouts ronds, comme contour pathops."""
    import math

    radius = thickness / 2
    points = []
    for index in range(13):
        angle = -math.pi / 2 + index * math.pi / 12
        points.append((x1 + radius * math.cos(angle), y + radius * math.sin(angle)))
    for index in range(13):
        angle = math.pi / 2 + index * math.pi / 12
        points.append((x0 + radius * math.cos(angle), y + radius * math.sin(angle)))
    path = pathops.Path()
    path.moveTo(*points[0])
    for point in points[1:]:
        path.lineTo(*point)
    path.close()
    return path


def _aperture_glyph(
    glyph_set,
    glyf,
    sequence: tuple[str, ...],
    geometries: dict[str, Geometry],
    x_height: float,
    hmtx,
):
    """Soude la première paire en laissant l'aperture ouverte, pont au pied."""
    first = geometries[sequence[0]]
    second = geometries[sequence[1]]
    y_top = _nearest_y(first.profile, int(0.82 * x_height))
    y_second = _nearest_y(second.profile, y_top)
    first_right = first.profile[y_top][1]
    second_left = second.profile[y_second][0]
    offsets = [0, round(first_right + APERTURE_GAP - second_left)]
    for index in range(2, len(sequence)):
        offsets.append(
            offsets[-1]
            + glyf[sequence[index - 1]].xMax
            - glyf[sequence[index]].xMin
            - OVERLAP
        )

    y_bridge = _nearest_y(first.profile, APERTURE_BRIDGE_Y)
    y_bridge_second = _nearest_y(second.profile, y_bridge)
    left = first.profile[y_bridge][1] + offsets[0] - 10
    right = second.profile[y_bridge_second][0] + offsets[1] + 10
    x0, x1 = min(left, right), max(left, right)
    bridge = _capsule_path(x0, x1, y_bridge, APERTURE_BRIDGE_THICKNESS)

    paths = []
    for name, dx in zip(sequence, offsets):
        path = pathops.Path()
        glyph_set[name].draw(path.getPen(glyphSet=glyph_set))
        if dx:
            path = path.transform(1, 0, 0, 1, dx, 0)
        paths.append(path)
    paths.append(bridge)

    merged = paths[0]
    for path in paths[1:]:
        merged = pathops.op(merged, path, pathops.PathOp.UNION)
    pen = TTGlyphPen(None)
    merged.draw(pen)
    glyph = pen.glyph()
    glyph.recalcBounds(glyf)
    return glyph, offsets[-1] + hmtx[sequence[-1]][0]


def add_ligature_glyphs(font: TTFont, variant: Variant) -> None:
    """Compose les ligatures : soudées, empilées ou superposées."""
    if variant.stack:
        add_stacked_ligature_glyphs(font)
        return
    if variant.overlay:
        add_overlay_ligature_glyphs(font)
        return
    glyf = font["glyf"]
    hmtx = font["hmtx"]
    glyph_set = font.getGlyphSet()
    x_height = font["OS/2"].sxHeight
    geometries: dict[str, Geometry] = {}

    def geometry(name: str) -> Geometry:
        if name not in geometries:
            if name not in glyf:
                raise KeyError(f"glyphe de base absent d'Inter : {name}")
            geometries[name] = Geometry(glyph_set, name, x_height)
        return geometries[name]

    for lig in LIGATURES:
        for name in lig.sequence:
            geometry(name)
        if lig.sequence[0] in APERTURE_FIRST:
            glyph, advance = _aperture_glyph(
                glyph_set, glyf, lig.sequence, geometries, x_height, hmtx
            )
        else:
            offsets = None
            if uses_stem_join(lig):
                offsets = stem_offsets(lig.sequence, geometries)
            if offsets is None:
                offsets = overlap_offsets(glyf, lig.sequence, OVERLAP)
            glyph = union_glyph(glyph_set, lig.sequence, offsets, glyf)
            advance = offsets[-1] + hmtx[lig.sequence[-1]][0]
        glyf[lig.glyph] = glyph
        hmtx[lig.glyph] = (advance, glyph.xMin)


def _stack_offsets(sequence: tuple[str, ...], glyf, scale: float, gap: int) -> list[float]:
    """Lignes de base des lettres, de haut en bas, la dernière sur la base."""
    baselines = [0.0] * len(sequence)
    for index in range(len(sequence) - 2, -1, -1):
        below = index + 1
        below_top = baselines[below] + scale * glyf[sequence[below]].yMax
        baselines[index] = below_top + gap - scale * glyf[sequence[index]].yMin
    return baselines


def add_stacked_ligature_glyphs(font: TTFont) -> None:
    """Empile les lettres d'une ligature au lieu de les souder."""
    glyf = font["glyf"]
    hmtx = font["hmtx"]
    glyph_set = font.getGlyphSet()
    for lig in LIGATURES:
        widths = [STACK_SCALE * hmtx[name][0] for name in lig.sequence]
        advance = round(max(widths) + 2 * STACK_PADDING)
        baselines = _stack_offsets(lig.sequence, glyf, STACK_SCALE, STACK_GAP)
        if len(lig.sequence) == 2:
            # Deux lettres : le haut de la pile suit la ligne d'x, le bas
            # dépasse sous la ligne de base.
            top = max(
                baseline + STACK_SCALE * glyf[name].yMax
                for name, baseline in zip(lig.sequence, baselines)
            )
            shift = font["OS/2"].sxHeight - top
            baselines = [baseline + shift for baseline in baselines]
        top = max(
            baseline + STACK_SCALE * glyf[name].yMax
            for name, baseline in zip(lig.sequence, baselines)
        )
        bottom = min(
            baseline + STACK_SCALE * glyf[name].yMin
            for name, baseline in zip(lig.sequence, baselines)
        )
        if top > STACK_ASCENDER:
            raise ValueError(
                f"{lig.grapheme} : pile de {top:.0f} unités > {STACK_ASCENDER}"
            )
        if bottom < STACK_DESCENDER:
            raise ValueError(
                f"{lig.grapheme} : pile descend à {bottom:.0f} < {STACK_DESCENDER}"
            )
        pen = TTGlyphPen(None)
        for name, baseline, width in zip(lig.sequence, baselines, widths):
            x = (advance - width) / 2
            recording = DecomposingRecordingPen(glyph_set)
            glyph_set[name].draw(recording)
            recording.replay(
                TransformPen(pen, (STACK_SCALE, 0, 0, STACK_SCALE, x, baseline))
            )
        glyph = pen.glyph()
        glyph.recalcBounds(glyf)
        glyf[lig.glyph] = glyph
        hmtx[lig.glyph] = (advance, glyph.xMin)


def _replay_transformed(pen, glyph_set, name: str, transform) -> None:
    """Dessine un glyphe décomposé dans un autre, avec une transformation."""
    recording = DecomposingRecordingPen(glyph_set)
    glyph_set[name].draw(recording)
    recording.replay(TransformPen(pen, transform))


def _ink_bounds(placements: list[tuple[str, float]], glyf) -> tuple[float, float]:
    """Étendue horizontale de l'encre d'une rangée de glyphes placés."""
    left = min(origin + glyf[name].xMin for name, origin in placements)
    right = max(origin + glyf[name].xMax for name, origin in placements)
    return left, right


def _ipa_placements(font: TTFont, sound: str) -> list[tuple[str, float]]:
    """Glyphes et origines de la transcription API, tilde combinant inclus.

    Le tilde de ``ɑ̃``, ``ɛ̃``, ``ɔ̃`` et ``œ̃`` est centré sur l'encre de la
    voyelle qui précède. Inter ne fournit pas d'ancrage pour ``ɔ`` et ``œ`` :
    le positionnement est donc calculé ici, pas emprunté au GPOS.
    """
    cmap = font.getBestCmap()
    glyf = font["glyf"]
    hmtx = font["hmtx"]
    placements: list[tuple[str, float]] = []
    pen_x = 0.0
    for char in sound:
        if char == "\u0303":
            if not placements:
                raise ValueError(f"tilde combinant sans voyelle : {sound}")
            base_name, base_x = placements[-1]
            base = glyf[base_name]
            name = cmap[ord(char)]
            tilde = glyf[name]
            center = base_x + (base.xMin + base.xMax) / 2
            tilde_x = center - (tilde.xMin + tilde.xMax) / 2
            placements.append((name, tilde_x))
            continue
        name = cmap.get(ord(char))
        if name is None:
            raise KeyError(f"glyphe API absent d'Inter : {char!r} ({sound})")
        placements.append((name, pen_x))
        pen_x += hmtx[name][0]
    return placements


def add_overlay_ligature_glyphs(font: TTFont) -> None:
    """Superpose deux étages : la phonétique au-dessus, les lettres en dessous.

    La rangée du haut est la transcription API du son ; celle du bas est la
    suite de lettres du graphème, côte à côte et réduite. Aucune lettre n'est
    empilée : ``eau`` se lit ``e a u`` sur une seule ligne, sous ``o``.

    Le glyphe de base reste la superposition monochrome (repli des moteurs sans
    ``COLR``) ; le son et les lettres sont aussi dessinés dans deux glyphes
    séparés, et une table ``COLR`` les peint en deux couleurs : l'encre pour les
    lettres, le vermillon pour le phonétique. La couleur ne sert qu'à
    distinguer les deux étages ; le texte, lui, ne change pas.
    """
    from fontTools.colorLib.builder import buildCOLR, buildCPAL

    glyf = font["glyf"]
    hmtx = font["hmtx"]
    glyph_set = font.getGlyphSet()
    color_layers: dict[str, list[tuple[str, int]]] = {}
    for lig in LIGATURES:
        sound = _ipa_placements(font, lig.sound)
        letters: list[tuple[str, float]] = []
        letters_x = 0.0
        for name in lig.sequence:
            if name not in glyf:
                raise KeyError(f"glyphe de base absent d'Inter : {name}")
            letters.append((name, letters_x))
            letters_x += hmtx[name][0]

        sound_min, sound_max = _ink_bounds(sound, glyf)
        letter_min, letter_max = _ink_bounds(letters, glyf)
        sound_width = (sound_max - sound_min) * OVERLAY_SOUND_SCALE
        letter_width = (letter_max - letter_min) * OVERLAY_LETTER_SCALE
        advance = round(max(sound_width, letter_width) + 2 * OVERLAY_PADDING)

        pen = TTGlyphPen(None)
        sound_pen = TTGlyphPen(None)
        letters_pen = TTGlyphPen(None)
        sound_x = (advance - sound_width) / 2 - sound_min * OVERLAY_SOUND_SCALE
        for name, origin in sound:
            transform = (
                OVERLAY_SOUND_SCALE,
                0,
                0,
                OVERLAY_SOUND_SCALE,
                sound_x + origin * OVERLAY_SOUND_SCALE,
                OVERLAY_TOP_BASELINE,
            )
            _replay_transformed(pen, glyph_set, name, transform)
            _replay_transformed(sound_pen, glyph_set, name, transform)
        letter_x = (advance - letter_width) / 2 - letter_min * OVERLAY_LETTER_SCALE
        for name, origin in letters:
            transform = (
                OVERLAY_LETTER_SCALE,
                0,
                0,
                OVERLAY_LETTER_SCALE,
                letter_x + origin * OVERLAY_LETTER_SCALE,
                OVERLAY_BOTTOM_BASELINE,
            )
            _replay_transformed(pen, glyph_set, name, transform)
            _replay_transformed(letters_pen, glyph_set, name, transform)

        sound_name = f"{lig.glyph}.sound"
        letters_name = f"{lig.glyph}.letters"
        for name, target in (
            (lig.glyph, pen),
            (sound_name, sound_pen),
            (letters_name, letters_pen),
        ):
            glyph = target.glyph()
            glyph.recalcBounds(glyf)
            glyf[name] = glyph
            hmtx[name] = (advance, glyph.xMin)
        color_layers[lig.glyph] = [(letters_name, 0), (sound_name, 1)]

    font["COLR"] = buildCOLR(color_layers, version=0)
    font["CPAL"] = buildCPAL(
        [
            [
                (0.11, 0.10, 0.098, 1.0),  # encre
                (0.65, 0.23, 0.17, 1.0),   # vermillon
            ]
        ]
    )


def _apply_overlay_metrics(font: TTFont) -> None:
    """Donne à la fonte Superposé la boîte verticale de ses deux étages."""
    font["hhea"].ascent = OVERLAY_ASCENDER
    font["hhea"].descent = OVERLAY_DESCENDER
    font["hhea"].lineGap = OVERLAY_LINE_GAP
    os2 = font["OS/2"]
    os2.sTypoAscender = OVERLAY_ASCENDER
    os2.sTypoDescender = OVERLAY_DESCENDER
    os2.sTypoLineGap = OVERLAY_LINE_GAP
    # usWin* couvre aussi les accents hauts et bas d'Inter, pour éviter
    # l'écrêtage des capitales accentuées dans les environnements Windows.
    os2.usWinAscent = max(os2.usWinAscent, OVERLAY_ASCENDER)
    os2.usWinDescent = max(os2.usWinDescent, abs(OVERLAY_DESCENDER))
    font["head"].yMax = max(font["head"].yMax, OVERLAY_ASCENDER)
    font["head"].yMin = min(font["head"].yMin, OVERLAY_DESCENDER)


def _apply_stack_metrics(font: TTFont) -> None:
    """Élargit la boîte verticale pour que les piles tiennent dans la ligne."""
    font["hhea"].ascent = STACK_ASCENDER
    font["hhea"].descent = STACK_DESCENDER
    font["hhea"].lineGap = STACK_LINE_GAP
    os2 = font["OS/2"]
    os2.sTypoAscender = STACK_ASCENDER
    os2.sTypoDescender = STACK_DESCENDER
    os2.sTypoLineGap = STACK_LINE_GAP
    os2.usWinAscent = STACK_ASCENDER
    os2.usWinDescent = abs(STACK_DESCENDER)
    font["head"].yMax = max(font["head"].yMax, STACK_ASCENDER)
    font["head"].yMin = min(font["head"].yMin, STACK_DESCENDER)


def _geminated_glyph(font: TTFont, letter: str):
    """Lettre + deux points de gémination, écartés de la lettre."""
    glyf = font["glyf"]
    glyph_set = font.getGlyphSet()
    pen = TTGlyphPen(None)
    recording = DecomposingRecordingPen(glyph_set)
    glyph_set[letter].draw(recording)
    recording.replay(pen)

    advance = font["hmtx"][letter][0]
    x_height = font["OS/2"].sxHeight
    descender = glyf[letter].yMin < -120
    if descender:
        dot_y = x_height + GEMINATION_GAP + GEMINATION_DOT_DIAMETER / 2
    else:
        dot_y = -GEMINATION_GAP - GEMINATION_DOT_DIAMETER / 2

    center_x = advance / 2
    for offset in (-GEMINATION_DOT_SPACING / 2, GEMINATION_DOT_SPACING / 2):
        draw_dot(pen, center_x + offset, dot_y, GEMINATION_DOT_DIAMETER)

    glyph = pen.glyph()
    glyph.recalcBounds(glyf)
    return glyph


def add_gemination_glyphs(font: TTFont) -> None:
    """Crée ``n.gem``, ``m.gem``… pour le doublage des consonnes."""
    glyf = font["glyf"]
    hmtx = font["hmtx"]
    for letter in GEMINATION:
        if letter not in glyf:
            raise KeyError(f"lettre absente d'Inter : {letter}")
        name = f"{letter}.gem"
        glyph = _geminated_glyph(font, letter)
        glyf[name] = glyph
        hmtx[name] = (hmtx[letter][0], glyph.xMin)


def _superscript_glyph(font: TTFont, letter: str):
    """Lettre réduite et remontée, alignée sur la hauteur des capitales."""
    glyf = font["glyf"]
    glyph_set = font.getGlyphSet()
    scale = 0.55
    shift_x = 25
    top = font["OS/2"].sCapHeight - 40
    shift_y = top - scale * glyf[letter].yMax

    pen = TTGlyphPen(None)
    recording = DecomposingRecordingPen(glyph_set)
    glyph_set[letter].draw(recording)
    recording.replay(TransformPen(pen, (scale, 0, 0, scale, shift_x, shift_y)))

    glyph = pen.glyph()
    glyph.recalcBounds(glyf)
    advance = round(scale * font["hmtx"][letter][0]) + shift_x
    return glyph, advance


def add_superscript_glyphs(font: TTFont) -> None:
    """Crée ``e.sup``, ``s.sup``… pour les lettres muettes finales."""
    glyf = font["glyf"]
    hmtx = font["hmtx"]
    for letter in SILENT_LETTERS:
        if letter not in glyf:
            raise KeyError(f"lettre absente d'Inter : {letter}")
        name = f"{letter}.sup"
        glyph, advance = _superscript_glyph(font, letter)
        glyf[name] = glyph
        hmtx[name] = (advance, glyph.xMin)


def add_non_nasal_duplicates(font: TTFont) -> None:
    """Duplicata de ``n`` et ``m`` qui ne déclenchent pas les ligatures."""
    for base_name in ("n", "m"):
        _add_composite(font, f"{base_name}.nonnasal", [(base_name, 0)])


def add_context_duplicates(font: TTFont) -> None:
    """Duplicata de ``e`` pour les ligatures et blocages contextuels."""
    _add_composite(font, "e.et", [("e", 0)])
    _add_composite(font, "e.ez", [("e", 0)])
    _add_composite(font, "e.ent", [("e", 0)])


#: Ponctuations et espaces qui peuvent suivre une lettre muette finale.
SILENT_BREAKS = (
    0x20, 0x00A0, 0x202F, 0x2009,  # espaces
    0x2C, 0x2E, 0x3B, 0x3A, 0x21, 0x3F,  # , . ; : ! ?
    0xAB, 0xBB, 0x2019, 0x201D, 0x2026, 0x29, 0x5D,  # guillemets, apostrophe, …
)


def _glyph_class(font: TTFont, codepoints) -> str:
    cmap = font.getBestCmap()
    return " ".join(sorted({cmap[code] for code in codepoints if code in cmap}))


def _word_glyphs(font: TTFont, word: str, geminate: bool = True) -> list[str]:
    """Noms de glyphes d'un mot, avec ou sans la gémination de ``clig``.

    Selon le moteur, ``clig`` peut passer avant ou après ``calt``. On génère
    donc les deux formes du préfixe : ``p r e n n`` et ``p r e n.gem``.
    """
    cmap = font.getBestCmap()
    names: list[str] = []
    index = 0
    while index < len(word):
        char = word[index]
        if (
            geminate
            and char in GEMINATION
            and index + 1 < len(word)
            and word[index + 1] == char
        ):
            names.append(f"{char}.gem")
            index += 2
            continue
        name = cmap.get(ord(char))
        if name is None:
            raise KeyError(f"glyphe absent d'Inter pour {char!r} dans {word!r}")
        names.append(name)
        index += 1
    return names


def _ent_prefixes(font: TTFont) -> list[str]:
    """Préfixes de glyphes des verbes en ``-ent``, bruts et géminés."""
    prefixes: list[tuple[str, ...]] = []
    seen: set[tuple[str, ...]] = set()
    for word in ENT_SILENT_WORDS:
        if not word.endswith("ent"):
            raise ValueError(f"forme verbale sans -ent : {word!r}")
        for geminate in (False, True):
            glyphs = tuple(_word_glyphs(font, word[:-3], geminate=geminate))
            if glyphs not in seen:
                seen.add(glyphs)
                prefixes.append(glyphs)
    return [" ".join(glyphs) for glyphs in prefixes]


def feature_text(font: TTFont) -> str:
    """Le code FEA compilé dans la table GSUB."""
    ligature_rules = "\n".join(
        f"  sub {' '.join(lig.sequence)} by {lig.glyph};"
        for lig in sorted_for_feature()
        if lig.grapheme not in CONTEXTUAL
    )
    gemination_rules = "\n".join(
        f"  sub {letter} {letter} by {letter}.gem;" for letter in GEMINATION
    )
    breaks = _glyph_class(font, SILENT_BREAKS)
    es_onsets = " ".join(sorted({word[0] for word in ES_WORDS}))
    es_rules = "\n".join(
        f"  sub {break_glyph} [{es_onsets}] e' s' [{breaks}] by es.liga;"
        for break_glyph in breaks.split()
    )
    ent_prefixes = _ent_prefixes(font)
    block_ent_rules = "\n".join(
        f"  sub [{breaks}] {prefix} e' n t [{breaks}] by e.ent;\n"
        f"  sub {prefix} e' n t [{breaks}] by e.ent;"
        for prefix in ent_prefixes
    )
    ent_silent_rules = f"""\
  sub e.ent' n t [{breaks}] by e.sup;
  sub e.sup n' t [{breaks}] by n.sup;"""
    letters = LETTERS_EXCEPT_PB + " p b " + " ".join(f"{letter}.gem" for letter in GEMINATION)
    plain_vowels = " ".join(
        name for name in VOWELS.split() if name not in {"egrave", "ecircumflex"}
    )
    consonants = "b c d f g h j k l m n p q r s t v w x z ccedilla " + " ".join(
        f"{letter}.gem" for letter in GEMINATION
    )
    consonants_no_t = " ".join(name for name in consonants.split() if name != "t")
    silent_rules = f"""\
  # e muet avant le s du pluriel / de la 2e personne
  sub [{plain_vowels}] [{consonants}] e' s [{breaks}] by e.sup;
  sub [{VOWELS}] r e' s [{breaks}] by e.sup;
  sub [egrave ecircumflex] [{consonants_no_t}] e' s [{breaks}] by e.sup;
  sub [{consonants}] [{consonants}] e' s [{breaks}] by e.sup;
  sub [{VOWELS}] e' s [{breaks}] by e.sup;
  # e muet final
  sub [{letters}] [{letters}] e' [{breaks}] by e.sup;
  # consonnes muettes finales, et avant le s du pluriel
  sub s' [{breaks}] by s.sup;
  sub t' s [{breaks}] by t.sup;
  sub d' s [{breaks}] by d.sup;
  sub p' s [{breaks}] by p.sup;
  sub z' s [{breaks}] by z.sup;
  sub [n r] c' s [{breaks}] by c.sup;
  sub g' t s [{breaks}] by g.sup;
  sub g' t [{breaks}] by g.sup;
  sub g' s [{breaks}] by g.sup;
  sub g' [{breaks}] by g.sup;
  sub t' [{breaks}] by t.sup;
  sub d' [{breaks}] by d.sup;
  sub x' [{breaks}] by x.sup;
  sub p' [{breaks}] by p.sup;
  sub z' [{breaks}] by z.sup;
  sub [n r] c' [{breaks}] by c.sup;"""
    return f"""\
languagesystem DFLT dflt;
languagesystem latn dflt;

# Doublage des consonnes : nn, mm, ll… deviennent une lettre + marque.
lookup GEMINATION {{
{gemination_rules}
}} GEMINATION;

feature clig {{
  lookup GEMINATION;
}} clig;

# et, ez : deux lettres finales pour un seul son /e/. Une contextuelle change
# le e en e.et / e.ez devant t/z + fin de mot, puis une ligature les soude.
lookup ET_CONTEXT {{
  sub e' t [{breaks}] by e.et;
  sub e' z [{breaks}] by e.ez;
}} ET_CONTEXT;

lookup ET_LIG {{
  sub e.et t by et.liga;
  sub e.ez z by ez.liga;
}} ET_LIG;

# es : dans les monosyllabes les, des, mes, ses, ces, tes, le es final note
# /ɛ/ ; le s n'est pas une lettre muette. La ligature exige une coupure avant
# le mot (espace ou ponctuation) pour ne pas toucher « tables » ni « notes ».
lookup ES_LIG {{
{es_rules}
}} ES_LIG;

# -ent verbal : le bloc entier est muet (chantent, parlent…). Le lexique évite
# « content », « vent », « dent », « agent », « client », « souvent »… La
# lookup BLOCK_ENT change le e en e.ent pour empêcher la ligature « en » ;
# la couche calt met ensuite le bloc en exposant.
lookup BLOCK_ENT {{
{block_ent_rules}
}} BLOCK_ENT;

lookup ENT_SILENT {{
{ent_silent_rules}
}} ENT_SILENT;

# Lettres muettes finales : e muet (après deux lettres au moins), s, t, d,
# x, p, z, c après n/r. La fonction calt est active par défaut ; ses lookups
# sont fusionnés dans le calt d'Inter. Elle passe avant les ligatures pour
# que le e de « une » et le c de « blanc » soient encore dans leur contexte.
lookup SILENT {{
{silent_rules}
}} SILENT;

feature calt {{
  lookup ENT_SILENT;
  lookup SILENT;
}} calt;


# Variante historique : le s non final devient un s long.
lookup HISTORICAL {{
  sub s' [{letters}] by longs;
}} HISTORICAL;

feature ss09 {{
  lookup HISTORICAL;
}} ss09;

# Empêche la ligature des nasales quand elles ne sont pas nasales :
#   ane, animal, année, banane, bonne, bon ami  -> pas de ligature
#   grand, enfant, onze, bon jour               -> ligature
lookup BLOCK_NASAL {{
  sub [{VOWELS_WITH_SUP}] n' [{VOWELS_WITH_SUP} n m] by n.nonnasal;
  sub [{VOWELS_WITH_SUP}] n' space [{VOWELS_WITH_SUP}] by n.nonnasal;
  sub [{VOWELS_WITH_SUP}] m' [{LETTERS_WITH_SUP}] by m.nonnasal;
}} BLOCK_NASAL;

lookup LIGATURES {{
{ligature_rules}
}} LIGATURES;

feature liga {{
  lookup ES_LIG;
  lookup ET_CONTEXT;
  lookup ET_LIG;
  lookup BLOCK_ENT;
  lookup BLOCK_NASAL;
  lookup LIGATURES;
}} liga;
"""


def _prepare_font(base_font: Path, variant: Variant) -> TTFont:
    """Inter instanciée, renommée, avec les doublons et les ligatures."""
    font = _instantiate(base_font)
    rename(font, variant)
    add_non_nasal_duplicates(font)
    add_context_duplicates(font)
    add_ligature_glyphs(font, variant)
    add_gemination_glyphs(font)
    add_superscript_glyphs(font)
    if variant.stack:
        _apply_stack_metrics(font)
    elif variant.overlay:
        _apply_overlay_metrics(font)
    # Les glyphes ajoutés ont été enregistrés dans l'ordre ; on force la
    # reconstruction du cache inverse utilisé par feaLib.
    font.setGlyphOrder(list(font.getGlyphOrder()))
    return font


def _remap_lookup_records(obj, base: int, seen: set[int] | None = None) -> None:
    """Décale les références de lookups imbriquées (contextuelles) de ``base``."""
    if seen is None:
        seen = set()
    if id(obj) in seen:
        return
    seen.add(id(obj))
    if isinstance(obj, otTables.SubstLookupRecord):
        obj.LookupListIndex += base
        return
    if isinstance(obj, (list, tuple)):
        for item in obj:
            _remap_lookup_records(item, base, seen)
        return
    if hasattr(obj, "__dict__"):
        for value in obj.__dict__.values():
            _remap_lookup_records(value, base, seen)


def merge_features(destination: TTFont, source: TTFont, tags: tuple[str, ...]) -> None:
    """Fusionne des fonctions compilées dans le GSUB d'origine.

    feaLib reconstruit la table GSUB à partir du code FEA et laisse tomber les
    tables GPOS/GDEF d'Inter (crénage, accents). On compile donc les fonctions
    dans un jumeau, puis on les ajoute aux lookups existants.
    """
    dst = destination["GSUB"].table
    src = source["GSUB"].table

    records = [r for r in src.FeatureList.FeatureRecord if r.FeatureTag in tags]
    found = {record.FeatureTag for record in records}
    if found != set(tags):
        raise RuntimeError(f"fonctions non compilées : {set(tags) - found}")

    first_lookup = len(dst.LookupList.Lookup)
    for lookup in src.LookupList.Lookup:
        dst.LookupList.Lookup.append(lookup)
    dst.LookupList.LookupCount = len(dst.LookupList.Lookup)

    # Les contextuelles référencent une lookup imbriquée : on décale toutes
    # les références des lookups ajoutées avant de les accrocher aux fonctions.
    for lookup in dst.LookupList.Lookup[first_lookup:]:
        _remap_lookup_records(lookup, first_lookup)

    existing = {record.FeatureTag: record for record in dst.FeatureList.FeatureRecord}
    feature_indices = []
    for record in records:
        indices = [first_lookup + index for index in record.Feature.LookupListIndex]
        if record.FeatureTag in existing:
            # calt existe déjà chez Inter : on lui ajoute nos lookups.
            existing[record.FeatureTag].Feature.LookupListIndex.extend(indices)
            continue
        feature = FeatureRecord()
        feature.FeatureTag = record.FeatureTag
        feature.Feature = copy.deepcopy(record.Feature)
        feature.Feature.LookupListIndex = indices
        feature_indices.append(len(dst.FeatureList.FeatureRecord))
        dst.FeatureList.FeatureRecord.append(feature)
    dst.FeatureList.FeatureCount = len(dst.FeatureList.FeatureRecord)

    for script_record in dst.ScriptList.ScriptRecord:
        if script_record.ScriptTag not in {"DFLT", "latn"}:
            continue
        script = script_record.Script
        lang_systems = []
        if script.DefaultLangSys is not None:
            lang_systems.append(script.DefaultLangSys)
        lang_systems.extend(lang.LangSys for lang in script.LangSysRecord)
        for lang_sys in lang_systems:
            for feature_index in feature_indices:
                if feature_index not in lang_sys.FeatureIndex:
                    lang_sys.FeatureIndex.append(feature_index)
            lang_sys.FeatureIndex.sort()
            lang_sys.FeatureCount = len(lang_sys.FeatureIndex)


def subset(font: TTFont) -> None:
    options = Options()
    options.layout_features = LAYOUT_FEATURES
    options.name_IDs = ["*"]
    options.name_legacy = True
    options.name_languages = ["*"]
    options.notdef_outline = True
    options.recalc_bounds = True
    options.glyph_names = True
    options.drop_tables = ["DSIG"]
    subsetter = Subsetter(options=options)
    subsetter.populate(unicodes=_unicodes())
    subsetter.subset(font)


def build(
    base_font: Path = BASE_FONT,
    out_dir: Path = DIST,
    do_subset: bool = True,
    verbose: bool = True,
    variant: Variant = VARIANTS[0],
) -> dict[str, Path]:
    """Construit une fonte et renvoie les chemins produits."""
    font = _prepare_font(base_font, variant)
    # feaLib reconstruit GSUB : on compile sur un jumeau puis on fusionne,
    # pour conserver GPOS/GDEF (crénage, accents) d'Inter.
    twin = _prepare_font(base_font, variant)
    addOpenTypeFeaturesFromString(twin, feature_text(twin))
    merge_features(font, twin, ("clig", "calt", "liga", "ss09"))

    if do_subset:
        subset(font)

    out_dir.mkdir(parents=True, exist_ok=True)
    ttf_path = out_dir / f"{variant.ps_name}.ttf"
    # Horodatage figé : deux constructions donnent le même fichier.
    font["head"].modified = _fixed_timestamp()
    font.recalcTimestamp = False
    font.save(ttf_path)

    woff2_font = TTFont(ttf_path, recalcTimestamp=False)
    woff2_font.flavor = "woff2"
    woff2_path = out_dir / f"{variant.ps_name}.woff2"
    woff2_font.recalcTimestamp = False
    woff2_font.save(woff2_path)

    if verbose:
        print(f"{_display(ttf_path)}  ({ttf_path.stat().st_size / 1024:.0f} Kio)")
        print(f"{_display(woff2_path)} ({woff2_path.stat().st_size / 1024:.0f} Kio)")
        print(f"{variant.family} : {len(font.getGlyphOrder())} glyphes, {len(LIGATURES)} ligatures")
    return {"ttf": ttf_path, "woff2": woff2_path}


def demo_js() -> str:
    """Les données de la table, au format attendu par la page de démonstration."""
    rows = [
        {
            "grapheme": lig.grapheme,
            "sound": lig.sound,
            "example": lig.example,
            "note": lig.note,
        }
        for lig in LIGATURES
    ]
    return "window.LIGATURES = " + json.dumps(rows, ensure_ascii=False, indent=2) + ";\n"


DEMO_HEADER = "// Généré par tools/build.py depuis src/ligfr/table.py — ne pas éditer.\n"


def export_demo(path: Path = ROOT / "demo" / "ligatures.js") -> Path:
    path.write_text(DEMO_HEADER + demo_js(), encoding="utf-8")
    return path


def main() -> None:
    parser = argparse.ArgumentParser(description="Construit la police Lig-FR.")
    parser.add_argument("--base", type=Path, default=BASE_FONT)
    parser.add_argument("--out", type=Path, default=DIST)
    parser.add_argument("--no-subset", action="store_true", help="ne pas sous-ensembler")
    args = parser.parse_args()
    for variant in VARIANTS:
        build(args.base, args.out, do_subset=not args.no_subset, variant=variant)
    print(_display(export_demo()))


if __name__ == "__main__":
    main()
