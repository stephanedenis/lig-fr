"""Géométrie des glyphes : profils de bord, hampes verticales, union.

Le dessin des ligatures repose sur deux idées :

1. **Superposer les hampes.** Quand deux lettres ont une hampe verticale au
   contact (``a``+``n``, ``u``+``n``, ``i``+``n``…), on décale la seconde pour
   que les deux hampes aient le même axe. La soudure devient une seule barre.
2. **Fusionner les contours.** Les contours des lettres sont réunis par une
   opération booléenne (skia-pathops) : plus de doubles traits, un seul
   contour, des contre-formes propres.

Quand la superposition n'est pas possible (une des deux lettres n'a pas de
hampe au contact), on retombe sur un recouvrement mesuré.
"""

from __future__ import annotations

from dataclasses import dataclass

import pathops
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.ttGlyphPen import TTGlyphPen

#: Subdivisions des courbes pour l'analyse des profils.
STEPS = 8


@dataclass(frozen=True, slots=True)
class Stem:
    """Une hampe verticale : axe, largeur, étendue verticale."""

    center: float
    width: float
    ymin: float
    ymax: float


def _midpoint(a: tuple[float, float], b: tuple[float, float]) -> tuple[float, float]:
    return ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)


def flatten(glyph_set, name: str) -> list[list[tuple[float, float]]]:
    """Contours du glyphe, composants décomposés et courbes aplaties."""
    recording = DecomposingRecordingPen(glyph_set)
    glyph_set[name].draw(recording)
    contours: list[list[tuple[float, float]]] = []
    current: list[tuple[float, float]] = []
    position: tuple[float, float] | None = None
    start: tuple[float, float] | None = None

    for operator, args in recording.value:
        if operator == "moveTo":
            if current:
                contours.append(current)
            position = start = args[0]
            current = [position]
        elif operator == "lineTo":
            position = args[0]
            current.append(position)
        elif operator == "qCurveTo":
            points = list(args)
            if points[-1] is None:  # contour entièrement hors-courbe (rare)
                raise NotImplementedError(f"qCurveTo fermé sans point sur courbe : {name}")
            end = points[-1]
            controls = points[:-1]
            previous = position
            for index, control in enumerate(controls):
                if index < len(controls) - 1:
                    following = _midpoint(control, controls[index + 1])
                else:
                    following = end
                for step in range(1, STEPS + 1):
                    t = step / STEPS
                    u = 1 - t
                    current.append(
                        (
                            u * u * previous[0] + 2 * u * t * control[0] + t * t * following[0],
                            u * u * previous[1] + 2 * u * t * control[1] + t * t * following[1],
                        )
                    )
                previous = following
            position = end
        elif operator == "curveTo":
            control1, control2, end = args
            origin = position
            for step in range(1, STEPS + 1):
                t = step / STEPS
                u = 1 - t
                current.append(
                    (
                        u**3 * origin[0] + 3 * u * u * t * control1[0] + 3 * u * t * t * control2[0] + t**3 * end[0],
                        u**3 * origin[1] + 3 * u * u * t * control1[1] + 3 * u * t * t * control2[1] + t**3 * end[1],
                    )
                )
            position = end
        elif operator == "closePath":
            if current:
                contours.append(current)
            current = []
            position = start
    if current:
        contours.append(current)
    return contours


def vertical_lines(glyph_set, name: str) -> list[tuple[float, float, float]]:
    """Segments verticaux ``(x, ymin, ymax)`` des contours d'origine."""
    recording = DecomposingRecordingPen(glyph_set)
    glyph_set[name].draw(recording)
    lines: list[tuple[float, float, float]] = []
    position: tuple[float, float] | None = None
    for operator, args in recording.value:
        if operator == "moveTo":
            position = args[0]
        elif operator == "lineTo":
            point = args[0]
            assert position is not None
            if abs(point[0] - position[0]) <= 2 and abs(point[1] - position[1]) >= 80:
                lines.append((position[0], min(position[1], point[1]), max(position[1], point[1])))
            position = point
        elif operator in ("qCurveTo", "curveTo"):
            position = args[-1]
    return lines


def _cluster(lines: list[tuple[float, float, float]]) -> list[tuple[float, float, float]]:
    """Regroupe les segments verticaux qui partagent le même axe."""
    clusters: list[tuple[float, float, float, int]] = []
    for x, ymin, ymax in sorted(lines):
        if clusters and abs(x - clusters[-1][0]) <= 8:
            cx, cymin, cymax, count = clusters[-1]
            clusters[-1] = ((cx * count + x) / (count + 1), min(cymin, ymin), max(cymax, ymax), count + 1)
        else:
            clusters.append((x, ymin, ymax, 1))
    return [(x, ymin, ymax) for x, ymin, ymax, _count in clusters]


def detect_stems(glyph_set, name: str, x_height: float) -> list[Stem]:
    """Paires de segments verticaux qui forment une hampe."""
    axes = _cluster(vertical_lines(glyph_set, name))
    stems: list[Stem] = []
    for first in range(len(axes)):
        for second in range(first + 1, len(axes)):
            x0, y0, _ = axes[first]
            x1, y1, _ = axes[second]
            width = x1 - x0
            if not 50 <= width <= 300:
                continue
            ymin = max(axes[first][1], axes[second][1])
            ymax = min(axes[first][2], axes[second][2])
            if ymax - ymin >= 0.3 * x_height:
                stems.append(Stem(x0 + width / 2, width, ymin, ymax))
    return stems


def sample_profile(
    contours: list[list[tuple[float, float]]], x_height: float
) -> dict[int, tuple[float, float]]:
    """Pour chaque hauteur, l'étendue horizontale de l'encre."""
    profile: dict[int, tuple[float, float]] = {}
    for y in range(0, int(x_height) + 1, 4):
        crossings: list[float] = []
        for contour in contours:
            for index, (x0, y0) in enumerate(contour):
                x1, y1 = contour[(index + 1) % len(contour)]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    crossings.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        if crossings:
            profile[y] = (min(crossings), max(crossings))
    return profile


class Geometry:
    """Contours, profil et hampes d'un glyphe de base."""

    def __init__(self, glyph_set, name: str, x_height: float) -> None:
        self.name = name
        self.x_height = x_height
        self.contours = flatten(glyph_set, name)
        points = [point for contour in self.contours for point in contour]
        if not points:
            raise ValueError(f"glyphe vide : {name}")
        self.x_min = min(point[0] for point in points)
        self.x_max = max(point[0] for point in points)
        self.profile = sample_profile(self.contours, x_height)
        self.stems = detect_stems(glyph_set, name, x_height)

    def pick_stems(self) -> tuple[Stem | None, Stem | None]:
        """Hampe gauche et hampe droite ; une hampe centrale vaut les deux."""
        if not self.stems:
            return None, None
        middle = (self.x_min + self.x_max) / 2
        if len(self.stems) == 1:
            stem = self.stems[0]
            if abs(stem.center - middle) < 0.12 * (self.x_max - self.x_min):
                return stem, stem
            return (stem, None) if stem.center < middle else (None, stem)
        return (
            min(self.stems, key=lambda stem: stem.center),
            max(self.stems, key=lambda stem: stem.center),
        )


def stem_offsets(sequence: tuple[str, ...], geometries: dict[str, Geometry]) -> list[int] | None:
    """Décale chaque lettre pour superposer les hampes au contact."""
    offsets = [0]
    for index in range(1, len(sequence)):
        previous = geometries[sequence[index - 1]]
        current = geometries[sequence[index]]
        _, right = previous.pick_stems()
        left, _ = current.pick_stems()
        if right is None or left is None:
            return None
        offsets.append(offsets[-1] + round(right.center - left.center))
    return offsets


def overlap_offsets(glyf, sequence: tuple[str, ...], overlap: int) -> list[int]:
    """Recouvrement des boîtes englobantes, pour les lettres sans hampe."""
    offsets = [0]
    for index in range(1, len(sequence)):
        offsets.append(
            offsets[-1]
            + (glyf[sequence[index - 1]].xMax - glyf[sequence[index]].xMin - overlap)
        )
    return offsets


def union_glyph(glyph_set, sequence: tuple[str, ...], offsets: list[int], glyf):
    """Fusionne les contours des lettres en un seul glyphe simple."""
    paths = []
    for name, dx in zip(sequence, offsets):
        path = pathops.Path()
        glyph_set[name].draw(path.getPen(glyphSet=glyph_set))
        if dx:
            path = path.transform(1, 0, 0, 1, dx, 0)
        paths.append(path)

    merged = paths[0]
    for path in paths[1:]:
        merged = pathops.op(merged, path, pathops.PathOp.UNION)

    pen = TTGlyphPen(None)
    merged.draw(pen)
    glyph = pen.glyph()
    glyph.recalcBounds(glyf)
    return glyph


def capsule(x0: float, x1: float, y: float, thickness: float) -> list[tuple[float, float]]:
    """Contour d'une barre à extrémités arrondies."""
    import math

    radius = thickness / 2
    points: list[tuple[float, float]] = []
    for index in range(13):
        angle = -math.pi / 2 + index * math.pi / 12
        points.append((x1 + radius * math.cos(angle), y + radius * math.sin(angle)))
    for index in range(13):
        angle = math.pi / 2 + index * math.pi / 12
        points.append((x0 + radius * math.cos(angle), y + radius * math.sin(angle)))
    return points


def draw_capsule(pen, x0: float, x1: float, y: float, thickness: float) -> None:
    points = capsule(x0, x1, y, thickness)
    pen.moveTo(points[0])
    for point in points[1:]:
        pen.lineTo(point)
    pen.closePath()
