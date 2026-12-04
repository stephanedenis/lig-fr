"""Petit lexique d'exceptions pour les lettres muettes.

La couche ``calt`` est une heuristique de contexte : elle ne peut pas savoir
qu'un mot est un verbe ou un nom. Deux familles de mots demandent une règle
explicite, parce que leur voisinage immédiat est ambigu :

- ``les``, ``des``, ``mes``, ``ses``, ``ces``, ``tes`` : le ``es`` final note
  /ɛ/ et n'est pas un ``e`` suivi d'un ``s`` muet. Le même ``es`` se retrouve
  dans ``tables`` ou ``notes``, où il ne note pas /ɛ/ ; la règle est donc
  limitée au monosyllabe précédé d'une coupure.
- les troisièmes personnes du pluriel en ``-ent`` : ``chantent``, mais aussi
  ``content``, ``vent``, ``dent``, ``agent``, ``client``… Le ``-ent`` est muet
  dans les verbes, nasal dans les noms et adjectifs. La distinction demande le
  mot ; on dresse donc une liste de formes verbales courantes.

Le lexique est volontairement petit et explicite. Pour ajouter une forme, il
suffit de l'écrire ci-dessous : la construction génère les règles OpenType.
Les mots doivent être en bas de casse, sans trait d'union ni apostrophe.
"""

from __future__ import annotations

#: Monosyllabes où « es » note /ɛ/ (et non « e » + « s » muet).
ES_WORDS: tuple[str, ...] = ("les", "des", "mes", "ses", "ces", "tes")

#: Formes verbales courantes de troisième personne du pluriel. Le « ent »
#: final y est entièrement muet ; la règle est limitée au mot entier, précédé
#: d'une espace ou d'une ponctuation, pour ne pas toucher « content »,
#: « vent », « dent », « agent », « client », « souvent »…
ENT_SILENT_WORDS: tuple[str, ...] = (
    "aiment",
    "aperçoivent",
    "appartiennent",
    "appellent",
    "apprennent",
    "arrivent",
    "arrêtent",
    "attendent",
    "boivent",
    "changent",
    "chantent",
    "cherchent",
    "choisissent",
    "commencent",
    "comprennent",
    "connaissent",
    "contiennent",
    "continuent",
    "croient",
    "déçoivent",
    "demandent",
    "descendent",
    "deviennent",
    "disent",
    "disparaissent",
    "doivent",
    "donnent",
    "dorment",
    "écoutent",
    "écrivent",
    "entendent",
    "entrent",
    "espèrent",
    "étudient",
    "expliquent",
    "finissent",
    "grandissent",
    "habitent",
    "imaginent",
    "jouent",
    "laissent",
    "lisent",
    "mangent",
    "mentent",
    "montent",
    "montrent",
    "naissent",
    "nettoient",
    "notent",
    "obéissent",
    "oublient",
    "ouvrent",
    "paraissent",
    "parlent",
    "partent",
    "passent",
    "pensent",
    "perdent",
    "peuvent",
    "portent",
    "préfèrent",
    "prennent",
    "préparent",
    "présentent",
    "prétendent",
    "punissent",
    "quittent",
    "racontent",
    "reconnaissent",
    "regardent",
    "remplissent",
    "rentrent",
    "répondent",
    "ressemblent",
    "restent",
    "retournent",
    "retrouvent",
    "réussissent",
    "reviennent",
    "rêvent",
    "rougissent",
    "savent",
    "semblent",
    "sentent",
    "sortent",
    "souhaitent",
    "sourient",
    "surprennent",
    "terminent",
    "tiennent",
    "tombent",
    "travaillent",
    "trouvent",
    "utilisent",
    "vendent",
    "vieillissent",
    "viennent",
    "visitent",
    "vivent",
    "veulent",
    "voient",
    "volent",
)
