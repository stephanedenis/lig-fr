# Lig-FR

**Un symbole, un son.**

[![build](https://github.com/stephanedenis/lig-fr/actions/workflows/build.yml/badge.svg)](https://github.com/stephanedenis/lig-fr/actions/workflows/build.yml)
[![démo](https://img.shields.io/badge/d%C3%A9mo-en%20ligne-8f3125)](https://stephanedenis.github.io/lig-fr/)
[![police](https://img.shields.io/badge/police-SIL%20OFL%201.1-blue)](OFL.txt)
[![code](https://img.shields.io/badge/code-MIT-green)](LICENSE)

Lig-FR est une **police web française à ligatures**. Vingt-cinq graphèmes qui
notent un son simple — `ph`, `eau`, `an`, `en`, `eu`, `in`… — sont soudés en un
seul signe par la fonction OpenType `liga`. Les lettres restent reconnaissables :
c'est la graphie qui se resserre, pas le texte qui change.

> **Démo :** <https://stephanedenis.github.io/lig-fr/> — bascule des ligatures,
> spécimen modifiable, table des graphèmes.
> **Tests navigateur :** <https://stephanedenis.github.io/lig-fr/test.html> —
> vérification des 25 ligatures et des blocages, mesurés dans votre navigateur.

## Le principe

Le français écrit un même son avec plusieurs lettres. /f/ s'écrit `f` ou `ph` ;
/o/ s'écrit `o`, `au` ou `eau` ; /ɑ̃/ s'écrit `an`, `am`, `en` ou `em`. Le projet
prend au mot le principe **un symbole, un son** : chaque graphème qui note un
son simple devient un glyphe unique.

Cette version 0.1 réalise le principe par **ligature graphique** : les lettres
sont composées et soudées, elles ne sont pas remplacées par une transcription
API. La table ci-dessous donne néanmoins le son visé, parce que c'est lui qui
décide quelles séquences se lient — et lesquelles ne se lient pas.

## Les vingt-cinq ligatures

| Graphème | Son | Exemple | Remarque |
|---|---|---|---|
| `ph` | /f/ | phare | |
| `ch` | /ʃ/ | chat | sauf `ch` dur (chrétien, chœur) |
| `gn` | /ɲ/ | montagne | sauf `g`+`n` en hiatus (stagner) |
| `qu` | /k/ | quatre | |
| `eau` | /o/ | beau | |
| `au` | /o/ | aussi | |
| `ai` | /ɛ/ | maison | |
| `ei` | /ɛ/ | neige | |
| `eu` | /ø/ | deux | |
| `œu` | /ø/ | cœur | |
| `ou` | /u/ | loup | |
| `oi` | /wa/ | roi | |
| `an` | /ɑ̃/ | grand | pas devant voyelle ni `n`/`m` |
| `am` | /ɑ̃/ | champ | devant `p` ou `b` |
| `en` | /ɑ̃/ | enfant | pas devant voyelle ni `n`/`m` |
| `em` | /ɑ̃/ | temps | devant `p` ou `b` |
| `in` | /ɛ̃/ | vin | pas devant voyelle |
| `im` | /ɛ̃/ | important | devant `p` ou `b` |
| `ain` | /ɛ̃/ | pain | |
| `ein` | /ɛ̃/ | plein | |
| `aim` | /ɛ̃/ | faim | |
| `on` | /ɔ̃/ | bon | pas devant voyelle ni `n`/`m` |
| `om` | /ɔ̃/ | ombre | devant `p` ou `b` |
| `un` | /œ̃/ | brun | pas devant voyelle |
| `um` | /œ̃/ | parfum | |

## Utilisation

```css
@font-face {
  font-family: "Lig-FR";
  src: url("dist/LigFR-Regular.woff2") format("woff2");
  font-weight: 400;
  font-display: swap;
}

.texte {
  font-family: "Lig-FR", system-ui, sans-serif;
  font-feature-settings: "liga" 1; /* actif par défaut */
}

/* Pour lire sans ligatures */
.texte.sans-ligatures {
  font-feature-settings: "liga" 0;
}
```

Les fichiers sont dans [`dist/`](dist/) : `LigFR-Regular.woff2` (40 Kio) et
`LigFR-Regular.ttf` (111 Kio). La police est sous-ensemble au latin, aux accents
français et à la ponctuation utile.

Les ligatures sont une substitution de rendu. Le texte sélectionné, copié,
indexé ou lu par un lecteur d'écran reste `phare`, `beau`, `enfant` — jamais une
transcription. C'est aussi ce qui permet de les désactiver sans perdre une
lettre.

## Comment ça marche

1. **Base.** [Inter](https://github.com/rsms/inter) est instanciée à
   `wght=400` et `opsz=14`, puis renommée `Lig-FR` (la police reste sous SIL
   OFL 1.1).
2. **Glyphes liés.** Chaque ligature est un glyphe composite : les lettres de
   base sont posées avec un léger recouvrement — 45 unités pour deux lettres,
   40 pour trois, sur 2048 unités/em. Les contre-formes fermées (le `a`, le `o`,
   le `p`…) sont conservées.
3. **Fonction `liga`.** Vingt-cinq règles de substitution compilent en une
   lookup `liga`, active par défaut dans les navigateurs. HarfBuzz choisit la
   séquence la plus longue : `eau` avant `au`, `ain` avant `ai`.
4. **Contexte nasal.** Un doublon `n.nonnasal` / `m.nonnasal` est substitué
   quand la consonne n'est pas nasale : devant une voyelle (`animal`, `une`),
   devant `n`/`m` (`année`, `bonne`, `femme`), et devant une voyelle de liaison
   (`bon ami`). La ligature ne peut alors plus se former. C'est ce qui distingue
   `grand` de `anne`, `champ` de `ami`, `bon` de `bonne`.
5. **Sous-ensemble.** La police finale ne garde que le latin, les diacritiques
   combinants, la ponctuation et l'euro ; les 984 glyphes restants pèsent 40 Kio
   en WOFF2.
6. **Tests.** Le rendu est vérifié avec HarfBuzz : chaque graphème produit bien
   son glyphe, chaque blocage contextuel tient, chaque ligature est plus étroite
   que la séquence nue.

Les règles de contexte et leurs exceptions sont détaillées dans
[`docs/phonologie.md`](docs/phonologie.md).

## Limites assumées

- **C'est une ligature graphique, pas une transcription phonétique.** Les
  lettres restent des lettres ; le son n'est qu'un critère de sélection.
- **La soudure ferme parfois une aperture.** Dans `en`, `em`, `eu`, `œu` et
  `ch`, la hampe de la consonne suivante ferme l'ouverture du `e` ou du `c`.
  C'est la signature de la fusion ; le `c` de `chat` peut se lire comme un `o`
  rapide, et c'est pour cela que les ligatures se désactivent d'un réglage.
- **Les exceptions grecques ne sont pas traitées.** `chrétien`, `chœur`,
  `technique` portent un `ch` dur ; `stagner` un `g`+`n`. Ils se lient quand
  même.
- **Les majuscules ne sont pas traitées.** `PHARE` reste `PHARE`.
- **Quelques cas morphologiques échappent au contexte.** `comte` (le `m` devant
  `t`), `bonheur` (le `n` devant `h`), `enivrer` (le `en` initial devant
  voyelle) ne sont pas liés ou le sont à tort.
- **Ce n'est pas une police de labeur.** C'est une police d'affichage et
  d'expérimentation typographique ; pour lire longtemps, coupez `liga`.

## Tester dans le navigateur

[`test.html`](test.html) vérifie la police **à l'exécution**, sans outil :

1. il attend `document.fonts.load` puis `document.fonts.check` ;
2. pour chaque mot, il mesure la largeur du texte avec `font-feature-settings:
   "liga" 1` et avec `"liga" 0` ;
3. une ligature doit réduire la largeur d'au moins 3 %, un blocage doit la
   laisser stable à 2 % près.

La page affiche un tableau par catégorie, un score, un comparateur libre et un
bouton « copier le rapport » (utile pour un rapport de bug). Elle est publiée
avec le reste du site à l'adresse ci-dessus.

## Construire et tester

Pré-requis : Python ≥ 3.10. Aucun accès réseau n'est nécessaire : la police de
base est dans `assets/`.

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt

.venv/bin/python tools/build.py   # écrit dist/ et demo/ligatures.js
.venv/bin/python -m pytest        # construit puis vérifie le rendu
```

ou, avec `make` :

```bash
make build   # la police
make test    # pytest
make check   # les deux
```

La construction est reproductible : même Inter, même `table.py`, mêmes
recouvrements, même police.

## Structure du dépôt

```
assets/          Inter variable + licence OFL
src/ligfr/
  table.py       la table des 25 graphèmes et des sons
  build.py       instanciation, composites, GSUB, sous-ensemble
tools/build.py   point d'entrée
tests/           tests de façonnage HarfBuzz
demo/            page de démonstration (CSS, JS, données générées)
dist/            LigFR-Regular.ttf et .woff2
docs/            phonologie et règles de contexte
index.html       la démo, publiée par GitHub Pages
```

## Licence et crédits

- **La police** (`dist/*.ttf`, `dist/*.woff2`) est un dérivé d'Inter et reste
  sous [SIL Open Font License 1.1](OFL.txt). Copyright 2016 The Inter Project
  Authors ; modifications Copyright 2026 Stéphane Denis.
- **Le code** (scripts, page, tests) est sous [licence MIT](LICENSE).
- **Inter** : <https://github.com/rsms/inter>, par Rasmus Andersson.
