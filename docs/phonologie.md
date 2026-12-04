# Phonologie et règles de contexte

> Ce document décrit **pourquoi** et **quand** les ligatures se forment. La
> liste des graphèmes et les instructions de construction sont dans le
> [README](../README.md).

## Le principe appliqué

Un graphème ne se lie que s'il note **un seul son**. `an` dans `grand` note
/ɑ̃/ : il se lie. `an` dans `anne`, `animal`, `banane` note /a.n/ : il ne se
lie pas. La police ne connaît pas la prononciation ; elle approxime le contexte
avec les lettres voisines. Trois règles suffisent pour l'essentiel du français.

## 1. Les nasales devant voyelle

Une voyelle suivie de `n` ou `m` n'est nasale que si la consonne **ferme la
syllabe**. Devant une voyelle, la consonne appartient à la syllabe suivante :

| Séquence | Prononciation | Ligature ? |
|---|---|---|
| `grand` | /ɡʁɑ̃/ | oui |
| `grande` | /ɡʁɑ̃d/ | oui |
| `animal` | /a.ni.mal/ | non |
| `banane` | /ba.nan/ | non |
| `une` | /yn/ | non |
| `vinyle` | /vi.nil/ | non |

Règle compilée : dans `[voyelle] n [voyelle n m]`, le `n` devient
`n.nonnasal`, un doublon qui ne déclenche pas la ligature.

## 2. Les nasales devant `n` ou `m`

Deux consonnes identiques séparent la syllabe : `anne`, `année`, `bonne`,
`femme`, `pomme`. Le `n`/`m` est alors en position d'attaque, pas de coda.

```
bonne  → b o n.nonnasal n e     (pas de on.liga)
femme  → f e m.nonnasal m e     (pas de em.liga)
```

## 3. Les nasales en `m`

Le `m` ne note une nasalisation que devant `p` ou `b` (`champ`, `temps`,
`ombre`, `important`, `humble`) ou en fin de mot (`faim`, `parfum`, `nom`).
Devant toute autre lettre, il est consonantique :

```
ami     → a m.nonnasal i        (pas de am.liga)
image   → i m.nonnasal a g e    (pas de im.liga)
automne → ... o m.nonnasal n e  (pas de om.liga)
```

Règle compilée : dans `[voyelle] m [lettre ≠ p, b]`, le `m` devient
`m.nonnasal`. La classe exclut l'espace et la ponctuation, pour que `faim` et
`parfum` se lient en fin de mot.

## 4. La liaison

Un `n` final devant une voyelle de liaison est prononcé : `bon ami`
/bɔ.n‿a.mi/, `un ami`, `en avant`. La ligature doit donc être bloquée :

```
bon ami  → b o n.nonnasal space a m.nonnasal i
bon jour → b o_n.liga space j ou.liga r
```

Règle compilée : dans `[voyelle] n space [voyelle]`, le `n` devient
`n.nonnasal`.

## Ce que le contexte ne peut pas savoir

La police ne dispose que des glyphes voisins. Tout ce qui demande une
information de mot, de morphème ou de langue lui échappe.

| Mot | Attendu | Rendu | Cause |
|---|---|---|---|
| `comte` | /kɔ̃t/, lier `om` | non lié | `m` devant `t`, traité comme consonantique |
| `bonheur` | /bɔ.nœʁ/, ne pas lier | lié | `n` devant `h`, traité comme coda |
| `enivrer` | /ɑ̃.ni.vʁe/, lier `en` | non lié | `en` initial devant voyelle |
| `chrétien` | /kʁe.tjɛ̃/, `ch` dur | `ch` lié | pas de règle sur les mots grecs |
| `chœur` | /kœʁ/, `ch` dur | `ch` lié | idem |
| `technique` | /tɛk.nik/, `ch` dur | `ch` lié | idem |
| `stagner` | /sta.ɲe/ ou /staɡ.ne/, `gn` | `gn` lié | pas de règle sur `g`+`n` |
| `PHARE` | majuscules | non lié | la table ne couvre que les bas de casse |

Ces cas sont documentés plutôt que corrigés : une correction demanderait un
dictionnaire, et changerait la nature du projet.

## Pourquoi des doublons de glyphes

La solution naturelle serait une règle `ignore sub` dans le code FEA. Dans
feaLib, `ignore sub` compile en une `ChainContextSubst` **sans substitution** :
la lookup ne bloque rien, puisqu'OpenType applique les lookups dans l'ordre et
qu'une contextuelle vide est un no-op. Le blocage est donc obtenu autrement :

1. une lookup `BLOCK_NASAL` substitue `n` → `n.nonnasal` et `m` →
   `m.nonnasal` dans les contextes ci-dessus ;
2. la lookup `LIGATURES` cherche ensuite les séquences ; `n.nonnasal` n'est
   pas `n`, la ligature échoue.

Les deux lookups vivent dans la **même** fonction `liga`, dans cet ordre. Si
`liga` est désactivée, les doublons ne sont pas substitués et le texte
s'affiche avec les lettres d'origine.

Le coût : les mots bloqués utilisent `n.nonnasal` / `m.nonnasal` au lieu de
`n` / `m`. Le dessin est identique, mais le crénage de ces glyphes n'est pas
celui d'Inter. C'est invisible à l'œil sur du texte latin.

## Dessin des ligatures

Chaque ligature est un **glyphe simple** dont les contours ont été fusionnés :

1. **Hampes superposées.** Pour `an`, `am`, `ai`, `au`, `gn`, `in`, `im`, `ain`,
   `aim`, `un`, `um`, la deuxième lettre est décalée pour que sa hampe gauche
   ait le même axe que la hampe droite de la première. Les deux barres
   n'en font plus qu'une ; `in` devient un `n` dont la hampe porte le point du
   `i`, `an` un `a` dont la hampe porte l'arche du `n`.
2. **Recouvrement mesuré.** Pour les autres paires — `ph`, `ch`, `qu`, `eau`,
   `eu`, `ou`, `oi`, `on`, `om`, `œu`, `en`, `em`, `ei`, `ein` — les boîtes
   englobantes se recouvrent de 120 unités (2048/em), ce qui soude franchement
   sans fermer les contre-formes.
3. **Union booléenne.** Les contours sont réunis avec skia-pathops. Le résultat
   n'a plus de doubles traits ni de composants superposés : un seul contour,
   des contre-formes propres.
4. **Aperture ouverte.** Les ligatures dont la première lettre est `c`, `e` ou
   `œ` (`ch`, `en`, `em`, `eu`, `ei`, `eau`, `ein`, `œu`, `et`, `ez`) ne sont
   pas soudées par simple recouvrement : la seconde lettre est décalée pour
   laisser **60 unités de jour en haut** de l'aperture, et un **pont de pied**
   de 90 unités relie les deux lettres. `ch` garde ainsi son `c` lisible et ne
   se confond plus avec un `d`.

Le contrôle automatique compte les composantes connexes et les contre-formes :

- toutes les ligatures sont soudées en un bloc (le point du `i` reste détaché) ;
- les contre-formes fermées du `a`, du `o`, du `p`, du `q`, du `g` et du `œ`
  sont conservées à 100 % de leur surface quand les hampes sont superposées ;
- les apertures de `c`, `e` et `œ` restent ouvertes : le pont de pied ferme le
  bas, jamais le haut.

## La fonte Pile

La seconde famille, `Lig-FR Pile`, ne soude pas les lettres : elle les **empile
verticalement**. Le dessin est produit par `add_stacked_ligature_glyphs` :

- échelle **62 %**, écart vertical de **80** unités, padding horizontal de 20 ;
- première lettre en haut ; l'ordre de lecture reste celui de l'écriture
  (`p` au-dessus de `h`, `e` au-dessus de `a` au-dessus de `u`) ;
- les piles de **deux lettres suivent la ligne du haut** (hauteur d'x) et
  dépassent sous la ligne de base ; celles de **trois lettres** restent posées
  sur la ligne de base et montent ;
- largeur du glyphe = largeur de la plus large lettre (mise à l'échelle) plus
  le padding : `an` est donc bien plus étroit que dans la fonte soudée ;
- l'ascendante du fichier est portée à 2900 unités, la descendante à −900 et
  l'interligne à 80, pour que les piles de trois lettres (`eau`, `ain`, `ein`,
  `aim`, dont le `i` pointé monte haut) et les piles de deux lettres qui
  descendent (`ph`, `ch`) tiennent dans la ligne.

Les fonctions `liga`, `clig` et `calt` sont identiques : seuls les glyphes
`*.liga` changent. Les piles ne se chevauchent pas, il n'y a donc pas d'union
booléenne à faire. Prévoir `line-height: 1.9` à `2.1` pour la composition.

## La fonte Superposé

La troisième famille, `Lig-FR Superposé`, ne soude ni n'empile les lettres :
elle les garde **côte à côte** et place la transcription API au-dessus, sur
**deux étages**. Le dessin est produit par `add_overlay_ligature_glyphs` :

- rangée du haut : la transcription API à **64 %** ; le tilde des nasales est
  centré sur l'encre de la voyelle (Inter n'a pas d'ancrage pour `ɔ` et `œ`) ;
- rangée du bas : les lettres du graphème à **46 %**, côte à côte, dans l'ordre
  de l'écriture (`p h` sous `f`, `e a u` sous `o`) ;
- les deux rangées sont centrées dans la largeur du glyphe ; l'avance est la
  plus large des deux, plus 30 unités de chaque côté ;
- la ligne de base des lettres est conservée : le bas du glyphe s'aligne sur le
  reste du mot, la phonétique monte au-dessus ;
- le `ʃ` descend à 800 unités, le point du `i` du dessous monte à 708 : les deux
  étages ne se touchent pas, il n'y a pas d'union booléenne ;
- l'ascendante est portée à 2200 unités, la descendante à −500 ; prévoir
  `line-height: 1.5`.

Les fonctions `liga`, `clig` et `calt` sont identiques aux deux autres fontes.
La fonte sert à voir le son et l'écriture ensemble ; les lettres du dessous à
46 % ne sont pas prévues pour un long texte.

## et, ez : deux ligatures contextuelles

`et` et `ez` notent /e/ en fin de mot. Ce ne sont pas des lettres muettes à
mettre en exposant, mais de **vraies ligatures**, comme le `œ` de `cœur` :

- une contextuelle change `e` en `e.et` / `e.ez` devant `t`/`z` suivi d'une
  espace ou d'une ponctuation ;
- une ligature soude ensuite `e.et t` en `et.liga` et `e.ez z` en `ez.liga` ;
- la contextuelle exige la fin de mot : `chouette` garde `e` + `t.gem` ;
- exceptions assumées : `net`, `sept` (le `t` se prononce), `gaz` (le `z` se
  prononce).

L'ordre des lookups est : `et`/`ez`, puis les lettres muettes, puis le blocage
nasal et les autres ligatures. C'est ce qui permet à `une` de garder son `e`
dans le contexte du blocage et à `blanc` son `c` après le `n`.

## Variante historique

La fonction `ss09` remplace le `s` non final par le **s long** `ſ`. Elle est
définie avant les ligatures pour que le `s` soit encore un glyphe de base dans
son contexte : `maiſon`, `hiſtoire`, `sons` (le `s` final reste `s`). Le `ss`
doublé est déjà devenu `s.gem` par `clig` et n'est pas transformé. C'est le
symbole typographique que la généralisation du `s` court a effacé. Activer :
`font-feature-settings: "ss09" 1`.

## Le doublage des consonnes

Une consonne doublée note un seul son : `nn` dans `bonne`, `mm` dans `femme`,
`ll` dans `ville`. La fonction `clig` remplace la paire par **une lettre et
deux points de gémination** :

| Position | Lettres | Marque |
|---|---|---|
| sous la lettre | `b c d f l m n r s t z` | deux points sous la ligne de base |
| au-dessus | `g p q` | deux points au-dessus de la hauteur d'x |

Les points ont un diamètre de 200 unités, sont espacés de 300 et placés à
140 unités de la lettre : ils ne la touchent pas et restent visibles.

Règles :

- `sub n n by n.gem;` etc., une règle par consonne ;
- `clig` passe **avant** `liga` : dans `bonne`, `nn` devient `n.gem`, donc
  `on` ne peut plus se lier ; dans `femme`, `mm` devient `m.gem`, donc `em`
  ne peut plus se lier ;
- le doublage ne touche pas une consonne simple : `animal` garde son `n` et son
  `m` ;
- les deux points sont une **convention typographique du projet** : ils
  marquent le doublage orthographique, pas la durée. `ll` de `ville` et `ll`
  de `fille` portent la même marque alors que les sons diffèrent.

La fonction se désactive seule : `font-feature-settings: "clig" 0` retrouve
`nn`, `mm`, `ll`… sans toucher aux ligatures.

## Les lettres muettes

La fonction `calt`, active par défaut, réduit les lettres muettes finales en
exposant : échelle 55 %, haut aligné à 40 unités sous la hauteur des capitales.
Elle est fusionnée dans le `calt` d'Inter ; `calt 0` la coupe.

| Lettre | Condition | Exemple |
|---|---|---|
| `e` | finale, précédée d'au moins deux lettres | `porte`, `bonne`, `elle` |
| `e` | devant le `s` final : deux consonnes, voyelle+consonne, voyelle, ou `r` | `années`, `portes`, `notes`, `vies`, `pères` |
| `s` | finale | `maisons`, `vous` |
| `t` | finale | `chat`, `petit` |
| `d` | finale | `grand`, `pied` |
| `x` | finale | `deux`, `vieux` |
| `p` | finale | `beaucoup`, `loup` |
| `z` | finale | `riz` (dans `nez`, `ez` est la ligature /e/) |
| `c` | finale, précédée de `n` ou `r` | `blanc`, `porc` |
| `t d p z g` | devant le `s` final | `grands`, `petits`, `temps`, `poids`, `longs` |
| `g` | finale, ou devant `t`/`s` | `sang`, `vingt`, `doigt`, `doigts` |

La lettre doit être suivie d'une **espace ou d'une ponctuation** ; la règle est
une substitution contextuelle avec lookahead. Conséquences :

- le `e` final de `le` et `de` n'est pas marqué (une seule lettre avant) ;
- `que` et `une` sont marqués ; le `e` de `une` reste un contexte bloquant
  pour la nasale, donc `une` ne devient pas `un` ;
- `temps` et `enfants` marquent `p`/`t` puis le `s` ;
- `et` et `ez` ne sont pas des lettres muettes : ce sont les ligatures /e/
  ci-dessus ;
- `fêtes`, `bêtes`, `têtes`, `complètes` gardent leur `e` prononcé ; `chênes`,
  `tempêtes`, `crêpes` échappent à la règle du `e` avant `s` ;
- `sens`, `fils`, `ours`, `mars`, `os`, `bus`, `net`, `sept`, `but`, `sud`,
  `donc`, `cap`, `index`, `gaz`, `gang`, `gong`, `parking` sont des exceptions
  non traitées ;
- le dernier mot d'un texte sans ponctuation finale n'est pas traité, faute de
  caractère après la lettre : `année` seul ne marque pas son `e`, `année ` ou
  `année,` si.

Activation : la couche est active par défaut ; `font-feature-settings:
"calt" 0` la coupe. La page de test mesure `"calt" 1` contre `"calt" 0` sur un
mot suivi d'une espace.

## Ajouter un graphème

1. Ajouter une entrée dans `LIGATURES` (`src/ligfr/table.py`) avec sa séquence
   de glyphes, son son API et un exemple.
2. Vérifier que la police de base contient les glyphes de la séquence.
3. Relancer `python tools/build.py` puis `pytest`.
4. Contrôler le rendu : dans la fonte soudée, la ligature doit être soudée,
   plus étroite que la séquence nue et ne pas fermer une contre-forme utile ;
   dans la fonte Superposé, vérifier que la phonétique et les lettres ne se
   touchent pas.
5. Mettre à jour le README et, si le contexte change, ce document.
6. Choisir la stratégie de soudure pour la fonte soudée : ajouter le graphème à
   `STEM_JOINS` dans `table.py` si les deux lettres ont une hampe au contact ;
   si la première lettre est `c`, `e` ou `œ`, l'ouverture d'aperture s'applique
   automatiquement (`APERTURE_FIRST`) ; sinon le recouvrement de 120 unités
   s'applique.

Les séquences plus longues sont compilées d'abord, et HarfBuzz choisit la plus
longue au rendu : `ain` avant `ai`, `eau` avant `au`.
