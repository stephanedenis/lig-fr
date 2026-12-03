"""Construction de la police Lig-FR à partir d'Inter.

Le script :

1. instancie la variable Inter à ``wght=400`` et ``opsz=14`` ;
2. renomme la famille en ``Lig-FR`` (la police reste sous SIL OFL 1.1) ;
3. crée les glyphes liés (``ph.liga``, ``eau.liga``…) par composition des
   lettres de base, avec un léger recouvrement ;
4. ajoute des doublons ``n.nonnasal`` / ``m.nonnasal`` et une passe
   contextuelle qui empêche la ligature des nasales quand elles ne sont pas
   nasales (``anne``, ``animal``, ``bonne``, ``bon ami``…) ;
5. compile la fonction OpenType ``liga`` ;
6. sous-ensemble la police au latin, aux accents et à la ponctuation française ;
7. écrit ``dist/LigFR-Regular.ttf`` et ``dist/LigFR-Regular.woff2``.
"""

from __future__ import annotations

import argparse
import copy
import json
from datetime import datetime, timezone
from pathlib import Path

from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.subset import Options, Subsetter
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphComponent
from fontTools.ttLib.tables import otTables
from fontTools.ttLib.tables.otTables import FeatureRecord
from fontTools.varLib.instancer import instantiateVariableFont

from .table import LIGATURES, Ligature, overlap_for, sorted_for_feature

ROOT = Path(__file__).resolve().parents[2]
BASE_FONT = ROOT / "assets" / "Inter-var.ttf"
DIST = ROOT / "dist"

FAMILY = "Lig-FR"
STYLE = "Regular"
VERSION = "0.100"
PS_NAME = "LigFR-Regular"

#: Glyphes considérés comme des voyelles pour le blocage des nasales.
#: (Noms de glyphes : le lexer FEA n'accepte pas les caractères accentués.)
VOWELS = (
    "a e i o u y "
    "agrave acircumflex adieresis eacute egrave ecircumflex edieresis "
    "icircumflex idieresis ocircumflex odieresis "
    "ugrave ucircumflex udieresis ydieresis oe ae"
)

#: Toutes les lettres moins ``p`` et ``b`` : une consonne nasale suivie de
#: ``p`` ou ``b`` est nasale (champ, ombre) ; suivie d'autre chose, non.
LETTERS_EXCEPT_PB = (
    "a c d e f g h i j k l m n o q r s t u v w x y z "
    "agrave acircumflex adieresis ccedilla "
    "eacute egrave ecircumflex edieresis "
    "icircumflex idieresis ocircumflex odieresis "
    "ugrave ucircumflex udieresis ydieresis oe ae"
)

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
    "liga",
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


def rename(font: TTFont) -> None:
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
        1: FAMILY,
        2: STYLE,
        3: f"{VERSION};LIGF;{PS_NAME}",
        4: f"{FAMILY} {STYLE}",
        5: f"Version {VERSION}",
        6: PS_NAME,
        13: (
            "This Font Software is licensed under the SIL Open Font License, "
            "Version 1.1. This license is available with a FAQ at "
            "https://openfontlicense.org"
        ),
        14: "https://openfontlicense.org",
        16: FAMILY,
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


def add_ligature_glyphs(font: TTFont) -> None:
    """Compose chaque ligature en soudant les lettres par recouvrement."""
    glyf = font["glyf"]
    hmtx = font["hmtx"]
    for lig in LIGATURES:
        glyph_name = lig.glyph
        overlap = overlap_for(lig)
        parts: list[tuple[str, int]] = []
        x = 0
        for index, base_name in enumerate(lig.sequence):
            if base_name not in glyf:
                raise KeyError(f"glyphe de base absent d'Inter : {base_name}")
            if index:
                previous = lig.sequence[index - 1]
                x = x + (glyf[previous].xMax - glyf[base_name].xMin) - overlap
            parts.append((base_name, x))
        _add_composite(font, glyph_name, parts)
        hmtx[glyph_name] = (x + hmtx[lig.sequence[-1]][0], glyf[glyph_name].xMin)


def add_non_nasal_duplicates(font: TTFont) -> None:
    """Duplicata de ``n`` et ``m`` qui ne déclenchent pas les ligatures."""
    for base_name in ("n", "m"):
        _add_composite(font, f"{base_name}.nonnasal", [(base_name, 0)])


def feature_text() -> str:
    """Le code FEA compilé dans la table GSUB."""
    ligature_rules = "\n".join(
        f"  sub {' '.join(lig.sequence)} by {lig.glyph};"
        for lig in sorted_for_feature()
    )
    return f"""\
languagesystem DFLT dflt;
languagesystem latn dflt;

# Empêche la ligature des nasales quand elles ne sont pas nasales :
#   ane, animal, année, banane, bonne, bon ami  -> pas de ligature
#   grand, enfant, onze, bon jour               -> ligature
lookup BLOCK_NASAL {{
  sub [{VOWELS}] n' [{VOWELS} n m] by n.nonnasal;
  sub [{VOWELS}] n' space [{VOWELS}] by n.nonnasal;
  sub [{VOWELS}] m' [{LETTERS_EXCEPT_PB}] by m.nonnasal;
}} BLOCK_NASAL;

lookup LIGATURES {{
{ligature_rules}
}} LIGATURES;

feature liga {{
  lookup BLOCK_NASAL;
  lookup LIGATURES;
}} liga;
"""


def _prepare_font(base_font: Path) -> TTFont:
    """Inter instanciée, renommée, avec les doublons et les ligatures."""
    font = _instantiate(base_font)
    rename(font)
    add_non_nasal_duplicates(font)
    add_ligature_glyphs(font)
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


def merge_liga(destination: TTFont, source: TTFont) -> None:
    """Fusionne la fonction ``liga`` compilée dans le GSUB d'origine.

    feaLib reconstruit la table GSUB à partir du code FEA et laisse tomber les
    tables GPOS/GDEF d'Inter (crénage, accents). On compile donc la fonction
    dans un jumeau, puis on l'ajoute aux lookups existants.
    """
    dst = destination["GSUB"].table
    src = source["GSUB"].table

    record = next(
        (r for r in src.FeatureList.FeatureRecord if r.FeatureTag == "liga"), None
    )
    if record is None:
        raise RuntimeError("la fonction liga n'a pas été compilée")

    first_lookup = len(dst.LookupList.Lookup)
    for lookup in src.LookupList.Lookup:
        dst.LookupList.Lookup.append(lookup)
    dst.LookupList.LookupCount = len(dst.LookupList.Lookup)

    # Les contextuelles référencent une lookup imbriquée : on décale toutes
    # les références des lookups ajoutées avant de les accrocher à la feature.
    for lookup in dst.LookupList.Lookup[first_lookup:]:
        _remap_lookup_records(lookup, first_lookup)

    feature = FeatureRecord()
    feature.FeatureTag = "liga"
    feature.Feature = copy.deepcopy(record.Feature)
    feature.Feature.LookupListIndex = [
        first_lookup + index for index in record.Feature.LookupListIndex
    ]
    feature_index = len(dst.FeatureList.FeatureRecord)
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
) -> dict[str, Path]:
    """Construit la police et renvoie les chemins produits."""
    font = _prepare_font(base_font)
    # feaLib reconstruit GSUB : on compile sur un jumeau puis on fusionne,
    # pour conserver GPOS/GDEF (crénage, accents) d'Inter.
    twin = _prepare_font(base_font)
    addOpenTypeFeaturesFromString(twin, feature_text())
    merge_liga(font, twin)

    if do_subset:
        subset(font)

    out_dir.mkdir(parents=True, exist_ok=True)
    ttf_path = out_dir / f"{PS_NAME}.ttf"
    # Horodatage figé : deux constructions donnent le même fichier.
    font["head"].modified = _fixed_timestamp()
    font.recalcTimestamp = False
    font.save(ttf_path)

    woff2_font = TTFont(ttf_path, recalcTimestamp=False)
    woff2_font.flavor = "woff2"
    woff2_path = out_dir / f"{PS_NAME}.woff2"
    woff2_font.recalcTimestamp = False
    woff2_font.save(woff2_path)

    if verbose:
        print(f"{_display(ttf_path)}  ({ttf_path.stat().st_size / 1024:.0f} Kio)")
        print(f"{_display(woff2_path)} ({woff2_path.stat().st_size / 1024:.0f} Kio)")
        print(f"{len(font.getGlyphOrder())} glyphes, {len(LIGATURES)} ligatures")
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
    build(args.base, args.out, do_subset=not args.no_subset)
    print(_display(export_demo()))


if __name__ == "__main__":
    main()
