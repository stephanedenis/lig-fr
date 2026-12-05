# Lig-FR

**Un symbole, un son.**

[![build](https://github.com/stephanedenis/lig-fr/actions/workflows/build.yml/badge.svg)](https://github.com/stephanedenis/lig-fr/actions/workflows/build.yml)
[![démo](https://img.shields.io/badge/d%C3%A9mo-en%20ligne-8f3125)](https://stephanedenis.github.io/lig-fr/)
[![police](https://img.shields.io/badge/police-SIL%20OFL%201.1-blue)](OFL.txt)
[![code](https://img.shields.io/badge/code-MIT-green)](LICENSE)

Lig-FR est une **police web française à ligatures**, en trois fontes. Vingt-huit
graphèmes qui notent un son simple — `ph`, `eau`, `an`, `en`, `eu`, `in`… —
sont traités par la fonction OpenType `liga` : soudés dans **Lig-FR**, empilés
verticalement dans **Lig-FR Pile**, ou surmontés de leur transcription API dans
**Lig-FR Superposé**. Les lettres restent reconnaissables : c'est la graphie qui
se resserre, pas le texte qui change.

> **Démo :** <https://stephanedenis.github.io/lig-fr/> — bascule des ligatures,
> spécimen modifiable, table des graphèmes.
> **Tests navigateur :** <https://stephanedenis.github.io/lig-fr/test.html> —
> vérification des 28 ligatures et des blocages, mesurés dans votre navigateur.
> **Famille :** <https://stephanedenis.github.io/fonofonts/> — les trois fontes
> Lig (fr, en, zh) réunies en un site.

> **Version anglaise :** [Lig-EN](https://github.com/stephanedenis/lig-en) —
> la même idée pour l'anglais, avec une couche historique (þ, ȝ, ƿ, ſ).

## Le principe

Le français écrit un même son avec plusieurs lettres. /f/ s'écrit `f` ou `ph` ;
/o/ s'écrit `o`, `au` ou `eau` ; /ɑ̃/ s'écrit `an`, `am`, `en` ou `em`. Le projet
prend au mot le principe **un symbole, un son** : chaque graphème qui note un
son simple devient un glyphe unique.

Cette version réalise le principe par **ligature graphique** : les lettres
sont composées et soudées, elles ne sont pas remplacées par une transcription
API. La fonte Superposé ajoute une transcription dessinée au-dessus des
lettres, sans modifier le texte. La table ci-dessous donne le son visé, parce
que c'est lui qui décide quelles séquences se lient — et lesquelles ne se
lient pas.

> **Un parti pris.** Certains trouveront l'idée **hérétique** : toucher aux
> lettres, souder ce que l'orthographe sépare, remplacer des suites par des
> symboles. D'autres la trouveront **pratique** : un son, un signe, moins
> d'ambiguïté à la lecture.
>
> Prenez le temps d'apprivoiser ce que peut apporter cette police **gratuite et
> libre**. Si vous ne l'aimez pas, n'hésitez pas à proposer des variantes avec
> vos améliorations : le projet est ouvert, les fichiers sont là, et les
> désaccords font souvent les meilleures idées.

## Trois fontes

| Fonte | Ligature | Pour qui |
|---|---|---|
| **Lig-FR** | lettres soudées : hampes superposées, contours fusionnés | lecture courante |
| **Lig-FR Pile** | lettres empilées verticalement, réduites à 62 % ; deux lettres suivent la ligne du haut et dépassent en bas, trois restent sur la ligne de base | apprentissage : chaque lettre reste distincte |
| **Lig-FR Superposé** | deux étages : la transcription API au-dessus (30 %), les lettres du graphème côte à côte en dessous (46 %) | voir le son et l'écriture d'un même coup d'œil |

La fonte Pile garde la même table, les mêmes fonctions `clig`, `calt` et `liga`,
et les mêmes règles contextuelles. Seul le dessin des 28 ligatures change :
`ph` devient un `p` au-dessus d'un `h`, `eau` un `e`, un `a` et un `u`
empilés. L'ascendante du fichier est portée à 2900 unités et la descendante à
−900 pour que les piles tiennent dans la ligne ; prévoir `line-height: 1.9` à
`2.1`.

La fonte Superposé suit la même table et les mêmes règles. `ph` devient un `f`
au-dessus de `p h`, `eau` un `o` au-dessus de `e a u` : les lettres du dessous
restent **côte à côte**, sur une seule ligne. L'ascendante est portée à 2200
unités et la descendante à −500 ; prévoir `line-height: 1.5`.

## Les vingt-huit ligatures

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
| `et` | /e/ | et | en fin de mot, `t` muet (`jouet`) |
| `ez` | /e/ | nez | en fin de mot, `z` muet (`chantez`) |
| `es` | /ɛ/ | les | monosyllabes `les`, `des`, `mes`, `ses`, `ces`, `tes` ; pas dans `tables` |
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

`et` et `ez` sont **contextuels** : ils ne se forment qu'en fin de mot, devant
une espace ou une ponctuation (`et`, `jouet`, `nez`, `chantez`), pas dans
`chouette`. Comme le `œ` de `cœur`, ce sont de vrais glyphes liés, pas une
lettre muette en exposant. Exceptions assumées : `net` et `sept` (le `t` se
prononce), `gaz` (le `z` se prononce).

## Variante historique

La fonction **`ss09`** remplace le `s` non final par le **s long** `ſ` :
`maiſon`, `hiſtoire`, `sons` (le `s` final reste `s`). C'est le symbole que la
typographie limitée a fait disparaître au profit du `s` court. L'option est
disponible dans les trois fontes, se coupe par défaut, et s'active par
`font-feature-settings: "ss09" 1` ou la bascule «&nbsp;Histoire&nbsp;» de la
démo. Le `ss` doublé (`poisson`) n'est pas transformé.

## Le doublage des consonnes

Une consonne doublée note un seul son. Lig-FR la réduit à **une lettre suivie de
deux points de gémination** : deux points sous la lettre, ou au-dessus pour les
descendantes (`p`, `q`, `g`). Diamètre 200, entraxe 300, distance à la lettre
140 unités (0,07 em) : ils ne la touchent pas et restent visibles à petite
taille. `bonne` s'écrit donc avec un seul `n`
marqué, `femme` avec un seul `m`, `ville` avec un seul `l`.

| Doublage | Exemple | Rendu |
|---|---|---|
| `nn` | bonne, année | un `n` + deux points |
| `mm` | femme, pomme | un `m` + deux points |
| `ll` | ville, elle | un `l` + deux points |
| `ss` | poisson, aussi | un `s` + deux points |
| `tt`, `pp`, `rr`, `bb`, `cc`, `dd`, `ff`, `gg`, `zz` | attendre, appeler, arriver, abbaye, accident, addition, affaire, aggraver, jazz | la consonne marquée |

La marque est dans la fonction `clig`, active par défaut ; `clig 0` retrouve
l'orthographe à deux lettres. Elle signale le **doublage orthographique**, pas
une durée : le `ll` de `ville` et celui de `fille` sont marqués de la même
façon.

## Les lettres muettes

La fonction **`calt`** met les lettres muettes finales en exposant : `chat` avec
un petit `t`, `grand` avec un petit `d`, `maisons` avec un petit `s`, `deux`
avec un petit `x`, `beaucoup` avec un petit `p`, `riz` avec un petit `z`,
`blanc` avec un petit `c`, `porte` avec un petit `e`. `et` et `ez` ne sont
**pas** des lettres muettes : ce sont des ligatures /e/ (voir ci-dessus).
`es` non plus : dans `les`, `des`, `mes`, `ses`, `ces`, `tes`, la séquence note
/ɛ/ et forme une ligature. Ailleurs (`tables`, `notes`, `pères`), le `e` et le
`s` restent deux lettres dont le `s` est muet.

La couche traite aussi les finales suivies du `s` du pluriel ou de la 2e
personne : `années` (e + s), `portes`, `tables`, `elles`, `notes`, `vies`,
`pères` ; `grands`, `petits`, `temps`, `enfants`, `blancs`, `poids` (consonne
+ s) ; `longs`, `doigts` (g muet). L'exposant est réduit à
55 % et remonté à hauteur de capitale.

C'est une **heuristique de contexte**, complétée par un petit lexique
d'exceptions :

- `e` final marqué après au moins deux lettres (`porte`, `bonne`, `elle`) ;
  pas dans `le`, `de` ;
- `s`, `t`, `d`, `x`, `p`, `z`, `g` finaux ;
- `e` avant le `s` final : deux consonnes (`portes`, `tables`), voyelle +
  consonne (`notes`, `choses`), voyelle (`années`, `vies`), ou `r` (`pères`,
  `chères`) ;
- consonnes avant le `s` final : `t`, `d`, `p`, `z`, `c` après `n`/`r`, `g` ;
- `g` final ou devant `t`/`s` : `sang`, `long`, `vingt`, `doigt`, `doigts` ;
- `c` final seulement après `n` ou `r` (`blanc`, `porc`), pas dans `avec` ;
- exceptions non traitées : `sens`, `fils`, `ours`, `mars`, `os`, `bus`, `net`,
  `sept`, `but`, `sud`, `donc`, `cap`, `index`, `gaz`, `gang`, `gong`,
  `parking` ; `fêtes`, `bêtes`, `têtes`, `complètes` gardent leur `e`
  prononcé ; `chênes`, `tempêtes`, `crêpes` échappent à la règle du `e` avant
  `s` ;
- la règle a besoin d'une **espace ou d'une ponctuation** après la lettre : le
  dernier mot d'un texte sans ponctuation finale n'est pas traité — `année`
  seul ne montre pas son `e`, `année ` ou `année,` si ;
- les formes verbales en `-ent` absentes de `lexicon.py` gardent le `t` seul en
  exposant et l'`en` nasal.

Le **lexique d'exceptions** (`src/ligfr/lexicon.py`) traite deux familles que
le contexte seul ne peut pas distinguer :

- **`-ent` verbal** : `chantent`, `prennent`, `attendent`… le bloc entier est
  muet (`e.sup n.sup t.sup`) et la ligature `en` est bloquée par `BLOCK_ENT`.
  Les noms et adjectifs homographes — `content`, `vent`, `dent`, `agent`,
  `client`, `souvent`… — gardent leur `en` nasal et leur `t` muet. La liste
  n'est pas exhaustive : on l'étend dans `lexicon.py`.
- **`es` des monosyllabes** : `les`, `des`, `mes`, `ses`, `ces`, `tes` forment
  une ligature /ɛ/ (`ES_LIG`). La règle exige une coupure avant le mot : un
  `les` en tout début de texte reste deux lettres. `liga 0` retrouve le `s`
  muet.

La couche est **active par défaut** (fonction `calt`, fusionnée dans le `calt`
d'Inter) ; `font-feature-settings: "calt" 0` la coupe, ainsi que les
alternatives contextuelles d'Inter. La bascule «&nbsp;Muettes&nbsp;» de la démo
la coupe. `calt 0` retire les exposants, mais `BLOCK_ENT` (dans `liga`)
continue d'empêcher la ligature `en` des verbes du lexique.

## Utilisation

```css
@font-face {
  font-family: "Lig-FR";
  src: url("dist/LigFR-Regular.woff2") format("woff2");
  font-weight: 400;
  font-display: swap;
}

@font-face {
  font-family: "Lig-FR Pile";
  src: url("dist/LigFRPile-Regular.woff2") format("woff2");
  font-weight: 400;
  font-display: swap;
}

@font-face {
  font-family: "Lig-FR Superposé";
  src: url("dist/LigFRSuperpose-Regular.woff2") format("woff2");
  font-weight: 400;
  font-display: swap;
}

.texte {
  font-family: "Lig-FR", system-ui, sans-serif;
  font-feature-settings: "liga" 1, "clig" 1;
}

/* Pour un apprenant : les lettres restent visibles, empilées */
.apprentissage {
  font-family: "Lig-FR Pile", system-ui, sans-serif;
  font-feature-settings: "liga" 1, "clig" 1;
  line-height: 1.9;
}

/* Pour voir le son au-dessus des lettres qui l'écrivent */
.son-ecriture {
  font-family: "Lig-FR Superposé", system-ui, sans-serif;
  font-feature-settings: "liga" 1, "clig" 1;
  line-height: 1.5;
}

/* Variante historique : s long */
.histoire {
  font-family: "Lig-FR", system-ui, sans-serif;
  font-feature-settings: "liga" 1, "clig" 1, "ss09" 1;
}

/* Pour lire sans ligatures, sans doublage ni exposants */
.texte.sans-ligatures {
  font-feature-settings: "liga" 0, "clig" 0, "calt" 0;
}
```

Les fichiers sont dans [`dist/`](dist/) : `LigFR-Regular.woff2`,
`LigFRPile-Regular.woff2` (45 Kio chacun) et `LigFRSuperpose-Regular.woff2`
(47 Kio), avec leurs `.ttf` (130–146 Kio). Les trois fontes sont sous-ensembles
au latin, aux accents français et à la ponctuation utile.

Les ligatures sont une substitution de rendu. Le texte sélectionné, copié,
indexé ou lu par un lecteur d'écran reste `phare`, `beau`, `enfant` — jamais une
transcription. La fonte Superposé la dessine dans le glyphe, mais le texte reste
l'orthographe. C'est aussi ce qui permet de désactiver les ligatures sans perdre
une lettre.

### Bilingue

Les deux projets sont deux familles distinctes. Pour un texte mixte, on change
de famille avec la langue :

```css
:lang(fr) { font-family: "Lig-FR", system-ui, sans-serif; }
:lang(en) { font-family: "Lig-EN", system-ui, sans-serif; }
```

Le `lang` du document ou du fragment (`<html lang="fr">`, `<span lang="en">`)
sélectionne la règle ; le `font-family` décide ensuite de la table de ligatures.
Chaque famille ne connaît que la sienne : `lang` seul ne bascule pas les
ligatures.

## Comment ça marche

1. **Base.** [Inter](https://github.com/rsms/inter) est instanciée à
   `wght=400` et `opsz=14`, puis renommée `Lig-FR` (la police reste sous SIL
   OFL 1.1).
2. **Hampes superposées.** Quand deux lettres ont une hampe verticale au
   contact — `a`+`n`, `u`+`n`, `i`+`n`, `a`+`i`, `g`+`n`, `a`+`u`, `u`+`n` — la
   seconde est décalée pour que les deux hampes aient le même axe. La soudure
   devient **une seule barre** : `an`, `in`, `un` et `ai` partagent leur hampe.
   Les autres paires utilisent un recouvrement de 120 unités (2048/em).
3. **Contours fusionnés.** Les contours des lettres sont réunis par une
   opération booléenne (skia-pathops). Plus de double trait, plus de composants
   superposés : un seul contour, des contre-formes propres. Les contre-formes
   fermées (`a`, `o`, `p`, `q`, `g`, `œ`) sont conservées.
4. **Aperture ouverte.** Les ligatures qui commencent par une lettre à aperture
   (`c`, `e`, `œ`) — `ch`, `en`, `em`, `eu`, `ei`, `eau`, `ein`, `œu`, `et`,
   `ez`, `es` — gardent un **jour de 60 unités en haut** et sont reliées par un
   **pont de pied** de 90 unités : `ch` ne se lit plus comme un `d`, et le `e`
   de `en` garde son ouverture.
5. **Fonction `liga`.** Vingt-huit ligatures : vingt-cinq règles directes et
   trois contextuelles (`et`, `ez`, `es`), qui n'agissent qu'à une position de
   mot précise. La lookup
   `liga` est active par défaut ; HarfBuzz choisit la séquence la plus longue :
   `eau` avant `au`, `ain` avant `ai`.
6. **Doublage.** La fonction `clig` remplace `nn`, `mm`, `ll`, `ss`… par une
   lettre et ses deux points de gémination. Elle passe **avant** `liga` : dans
   `bonne`, `nn` devient `n` marqué, donc `on` ne peut plus se lier.
7. **Lettres muettes.** La fonction `calt` remplace une lettre finale par son
   exposant quand elle est suivie d'une espace ou d'une ponctuation. Elle est
   fusionnée dans le `calt` d'Inter, donc active par défaut ; le `e` exposé
   reste un contexte bloquant pour les nasales (`une` ne devient pas `un`).
   Un petit lexique (`lexicon.py`) traite les `-ent` verbaux et les `es` des
   monosyllabes ; `BLOCK_ENT` empêche leur ligature `en` avant `LIGATURES`.
8. **Contexte nasal.** Un doublon `n.nonnasal` / `m.nonnasal` est substitué
   quand la consonne n'est pas nasale : devant une voyelle (`animal`, `une`),
   devant `n`/`m` (`année`, `bonne`, `femme`), et devant une voyelle de liaison
   (`bon ami`). La ligature ne peut alors plus se former. C'est ce qui distingue
   `grand` de `anne`, `champ` de `ami`, `bon` de `bonne`.
9. **Sous-ensemble.** La police finale ne garde que le latin, les diacritiques
   combinants, la ponctuation et l'euro ; les 1013 à 1069 glyphes restants
   pèsent 45–47 Kio en WOFF2.
10. **Tests.** Le rendu est vérifié avec HarfBuzz : chaque graphème produit bien
    son glyphe, chaque blocage contextuel tient, chaque doublage et chaque lettre muette
    sont traités, et chaque fonte garde sa géométrie propre.

### La fonte Pile

La seconde famille remplace la soudure par une **pile verticale** : les lettres
sont réduites à **62 %**, empilées de haut en bas (première lettre en haut) avec
un écart de **80 unités**. Les piles de **deux lettres suivent la ligne du haut**
(hauteur d'x) et **dépassent sous la ligne de base** ; les piles de trois
lettres restent posées sur la ligne de base et montent (`eau`, `ain`, `ein`,
`aim`). L'avance d'un glyphe empilé est la largeur de sa plus large lettre :
`an` est beaucoup plus étroit que dans la fonte soudée. Le fichier Pile a une
ascendante de 2900 et une descendante de −900 pour que les piles tiennent dans
la ligne ; prévoir `line-height: 1.9` à `2.1`.

### La fonte Superposé

La troisième famille garde les lettres **côte à côte** et ajoute la
transcription API au-dessus. Le dessin est produit par
`add_overlay_ligature_glyphs` :

- **rangée du haut** : la transcription API du son (`f`, `ʃ`, `ɑ̃`…), réduite à
  **30 %** — plus petite que les lettres, c'est une annotation ; le tilde des
  nasales est centré sur l'encre de la voyelle, car Inter n'ancre pas `ɔ` et
  `œ` ;
- **rangée du bas** : les lettres du graphème, réduites à **46 %**, sur une
  seule ligne et dans l'ordre de l'écriture (`p h` sous `f`, `e a u` sous `o`) ;
- les deux rangées sont **centrées** dans la largeur du glyphe ; l'avance est la
  plus large des deux, plus 30 unités de chaque côté ;
- la ligne de base reste celle des lettres : le petit `p h` s'aligne sur le
  reste du mot, la phonétique monte au-dessus ;
- les deux étages ne se touchent pas : la phonétique est plus courte et plus
  haute, les lettres tiennent sous elle ; aucune union booléenne n'est
  nécessaire ;
- l'ascendante est portée à 2200 unités, la descendante à −500 ; prévoir
  `line-height: 1.5`.
- **deux couleurs** : les lettres restent à l'encre, le phonétique passe au
  vermillon (`COLR`/`CPAL`). Le glyphe de base garde la superposition
  monochrome pour les moteurs sans `COLR` : la couleur est un bonus, pas une
  condition de lecture.

## Limites assumées

- **Les fontes soudée et Pile sont des ligatures graphiques.** Les lettres
  restent des lettres ; le son n'est qu'un critère de sélection. La fonte
  Superposé ajoute, elle, une transcription API dessinée dans le glyphe ; le
  texte sélectionné reste toujours l'orthographe.
- **La soudure ferme parfois une aperture.** Dans `en`, `em`, `eu`, `œu` et
  `ch`, la hampe de la consonne suivante ferme l'ouverture du `e` ou du `c`.
  La fusion peut alors ajouter une contre-forme (l'aperture fermée devient un
  creux). C'est la signature de la fusion ; le `c` de `chat` peut se lire comme
  un `o` rapide, et c'est pour cela que les ligatures se désactivent d'un
  réglage.
- **Les deux points de gémination sont une convention.** Ils marquent le
  doublage orthographique, pas la durée phonétique : `ville` et `fille` portent
  la même marque alors que leur `ll` ne se prononce pas pareil.
- **Les lettres muettes sont une heuristique.** `sens`, `net`, `sept`, `donc`,
  `cap`, `index`, `gaz` sont mal traités ; `temps` et `enfants` ne marquent que
  le `s`.
  La couche est active par défaut et se coupe avec `calt 0`.
- **Le lexique d'exceptions est une liste, pas une grammaire.** Les verbes en
  `-ent` absents de `src/ligfr/lexicon.py` gardent l'ancien rendu (`en` nasal,
  `t` seul muet) ; il faut allonger la liste au besoin. `les` n'est reconnu
  qu'après une coupure : en tout début de texte, il reste deux lettres.
  `calt 0` retire les exposants des verbes listés, mais `BLOCK_ENT` continue
  d'empêcher leur `en` nasal.
- **Fin de texte.** Une lettre muette n'est reconnue que suivie d'une espace ou
  d'une ponctuation ; le dernier mot d'un run sans ponctuation reste tel quel.
  C'est pourquoi `année` seul garde son `e` : `année ` ou `année,` le marque.
- **Les exceptions grecques ne sont pas traitées.** `chrétien`, `chœur`,
  `technique` portent un `ch` dur ; `stagner` un `g`+`n`. Ils se lient quand
  même.
- **Les majuscules ne sont pas traitées.** `PHARE` reste `PHARE`.
- **Quelques cas morphologiques échappent au contexte.** `comte` (le `m` devant
  `t`), `bonheur` (le `n` devant `h`), `enivrer` (le `en` initial devant
  voyelle) ne sont pas liés ou le sont à tort.
- **La fonte Pile est une fonte d'apprentissage.** Les lettres y sont à 62 %,
  les piles montent haut ou descendent bas : prévoir un interlignage de 1,9 à
  2,1. Elle sert à voir l'écriture source, pas à composer un long texte.
- **La fonte Superposé est une fonte d'apprentissage.** Les lettres du dessous
  sont à 46 %, la phonétique à 30 % (plus petite que les lettres) et c'est une
  transcription simplifiée. La couleur (vermillon pour le son) n'est peinte que
  par les moteurs qui lisent `COLR` ; sinon le glyphe reste monochrome. `oi` (`wa`,
  deux symboles) y est plus large que la séquence nue : la page de test mesure
  l'écart en valeur absolue pour cette fonte.
- **Ce n'est pas une police de labeur.** C'est une police d'affichage et
  d'expérimentation typographique ; pour lire longtemps, coupez `liga`.

## Tester dans le navigateur

[`test.html`](test.html) vérifie la police **à l'exécution**, sans outil :

1. il attend `document.fonts.load` puis `document.fonts.check` ;
2. pour chaque mot, il mesure la largeur du texte avec `font-feature-settings:
   "liga" 1` / `"liga" 0`, et avec `"clig" 1` / `"clig" 0` pour le doublage ;
3. une ligature ou un doublage doit déplacer la largeur d'au moins 3 % (0,5 %
   pour la fonte Superposé, dont la rangée phonétique peut compenser la
   réduction ; l'écart y est mesuré en valeur absolue), un blocage doit la
   laisser stable à 2 % près ;
4. les lettres muettes se mesurent avec `"calt" 1` / `"calt" 0`, sur un mot
   suivi d'une espace (la règle a besoin d'un caractère après la lettre).

La page couvre 28 ligatures, 12 blocages, 13 doublages et 18 lettres muettes,
**pour les trois fontes** : un sélecteur permet de passer de Lig-FR à Lig-FR
Pile ou à Lig-FR Superposé, et les mêmes scores doivent tenir. La ligne `es`
est mesurée dans `les`, avec une coupure avant le mot.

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
stratégies de dessin, mêmes polices.

## Structure du dépôt

```
assets/          Inter variable + licence OFL
dist/            LigFR-Regular.*, LigFRPile-Regular.*, LigFRSuperpose-Regular.*
src/ligfr/
  table.py       la table des 28 graphèmes et des sons
  lexicon.py     le petit lexique des -ent verbaux et des es monosyllabiques
  geometry.py    hampes, profils de bord, union des contours
  build.py       instanciation, soudures, piles, superposition, GSUB, COLR, sous-ensemble
tools/build.py   point d'entrée
tests/           tests de façonnage HarfBuzz
demo/            page de démonstration (CSS, JS, données générées)
docs/            phonologie et règles de contexte
index.html       la démo, publiée par GitHub Pages
```

## Licence et crédits

- **La police** (`dist/*.ttf`, `dist/*.woff2`) est un dérivé d'Inter et reste
  sous [SIL Open Font License 1.1](OFL.txt). Copyright 2016 The Inter Project
  Authors ; modifications Copyright 2026 Stéphane Denis.
- **Le code** (scripts, page, tests) est sous [licence MIT](LICENSE).
- **Inter** : <https://github.com/rsms/inter>, par Rasmus Andersson.
