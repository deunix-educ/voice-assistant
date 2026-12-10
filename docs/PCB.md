# Carte mère (PCB) — schéma KiCad et étude de montage dans 95 × 55 × 21 mm (intérieur)

Branche `fingerprint`, ESP32-S3 Super Mini. Même électronique que [wiring-esp32-s3.png](wiring-esp32-s3.png) : on ne change
aucune broche, on remplace les fils volants par une carte mère sur laquelle les quatre modules se soudent (ou s'enfichent).

| Fichier | Contenu |
|---|---|
| `hardware/voice-assistant.kicad_sch` | schéma (une feuille A3) — aperçu : [pcb-schema.png](pcb-schema.png) |
| `hardware/voice-assistant.kicad_pcb` | carte 63 × 53 mm, 2 couches, routée, plans de masse |
| `hardware/lib/` | symboles et empreintes des modules (`voice_assistant.kicad_sym`, `voice_assistant.pretty/`) |
| `hardware/scripts/` | générateurs : `design.py` est la **source unique** (brochage, cotes, implantation) |
| [pcb-implantation.png](pcb-implantation.png), [pcb-coupe.png](pcb-coupe.png) | implantation vue de dessus, bilan des hauteurs |

**État des vérifications** (KiCad 9.0.2, `kicad-cli`) : ERC du schéma **0 erreur, 0 avertissement** ; DRC de la carte **0
violation, 0 broche non reliée, 0 écart de parité avec le schéma** ; `hardware/scripts/check_pins.py` confirme que chaque réseau
est sur le GPIO attendu par `pins_esp32_s3_mini.h`. **Rien n'a été fabriqué ni essayé sur le banc.**

---

## 1. Choix de conception

**Carte mère à modules, pas de puces à souder.** Les modules déjà validés par le firmware (ESP32-S3 Super Mini, MAX98357A,
INMP441) restent tels quels ; la carte ne porte que le câblage, C1, C2, les deux résistances, les LED et le bouton. Une puce
MAX98357A (QFN 3 × 3) ou un micro MEMS en LGA se soudent mal à la main et obligeraient à valider un deuxième montage : à
réserver à une éventuelle version 2.

**Disposition** (voir [pcb-implantation.png](pcb-implantation.png)) : la carte (63 × 53 mm) occupe les deux tiers de la
longueur de la boîte ; le haut-parleur (27 × 30 × 15 mm) est **posé sur le fond, hors carte**, dans les 31 mm restants, et ses
deux fils sont **soudés directement sur le bornier + / − du module MAX98357A** (la carte ne porte plus de liaison HP). Sur la
carte : le R503 (Ø 28 mm, axe vertical) en bas à gauche, l'ESP32 en haut (USB-C contre la paroi), l'ampli en haut à droite
(bornier côté HP), le micro au centre, C1, les LED et le bouton en bas à droite. Le côté gauche de l'ESP32 (R503, micro) regarde
le capteur, le côté droit (ampli, bouton, LED) regarde l'ampli : seule l'inversion BCLK/LRC de l'ampli oblige à changer de face.

**Sous le capteur** la carte n'a que les 6 plots des fils du R503 (`J1`), sans barrette : les fils tombent droit dessus, on les
soude directement (ou on met une barrette coudée).

## 2. Cotes retenues — à vérifier au pied à coulisse avant de commander

| Pièce | Cotes utilisées | Source |
|---|---|---|
| Volume | 95 × 55 × 21 mm, **cotes intérieures exactes de la boîte** | utilisateur (2026-12-10) |
| Carte | 63 × 53 × 1,6 mm (coupée à 63 mm pour loger le HP au fond), coins R 2, 4 trous M2 (Ø 2,2) à 4 mm des bords | utilisateur + choix (1 mm de jeu en largeur) |
| ESP32-S3 Super Mini | 22,52 × 18 mm, 2 × 9 broches au pas 2,54, **entraxe des rangées 15,24 mm** | fiche vendeur ; entraxe **supposé** |
| MAX98357A | ~17,6 × 18,6 mm, 7 trous au pas 2,54 à 2,1 mm du bord (le bornier n'a plus de trou sur la carte) | **mesuré sur la photo** |
| INMP441 | disque Ø 14, 2 × 3 trous au pas 2,54, **entraxe des rangées 7,62 mm** | fiches vendeurs + photo |
| R503 | filetage M25, collerette Ø 28, hauteur 19 mm dont 15 mm derrière la collerette ; écrou supposé 30 mm sur plats | photo + fiches vendeurs (Ø de perçage 23,5 à 25 selon la source) |
| Haut-parleur | 27 × 30 × 15 mm, deux oreilles (dépassement non coté) | photo |
| C1 | radial Ø 8 × 12 mm (470 µF / 16 V) | docs/BROCHAGE.md §6 |

Les trois mesures marquées « supposé » ou « photo » conditionnent les empreintes : une erreur d'un demi-millimètre sur
l'entraxe de l'ESP32 interdit de l'enficher. Les corriger dans `hardware/scripts/design.py` (constantes `ESP_ROW`, `AMP_*`,
`MIC_*`) puis régénérer (§6). Le micro et l'ampli sont à confirmer **face composants vers le haut** : sur la carte, la rangée
proche de l'ESP32 du micro porte `L/R WS SCK`, l'autre `GND VDD SD` (sérigraphiés). Les 7 trous de l'ampli portent
`LRC BCLK DIN GAIN SD GND VIN` (LRC = plot carré, en haut), sur les deux faces.

## 3. Schéma

Il reprend exactement le schéma de câblage : voir [pcb-schema.png](pcb-schema.png). Rappels qui comptent pour la carte :

- `+3V3` (broche 3V3 de l'ESP32) : INMP441 VDD, R503 rouge et blanc. **Jamais de 5 V sur ces deux-là.**
- `+5V` (broche 5V de l'ESP32, donc l'USB-C) : ampli VIN, C1 (470 µF, + côté 5 V), C2 (100 nF) à 3 cm au plus.
- GAIN et SD de l'ampli en l'air (9 dB, mode moyenne) ; L/R du micro à la masse ; GPIO 3, TX, RX non connectés.
- Le HP n'est jamais relié à la masse (sortie pontée). **Il est hors carte** : ses deux fils se soudent directement sur le
  bornier + / − du module MAX98357A. Au schéma, `LS1` est marqué « hors carte » (broches non connectées, aucune empreinte) et
  le symbole du module n'a plus de broches OUT+ / OUT− ; la carte ne porte aucun réseau HP.
- Alimentation : 5 V / 2 A par l'USB-C de l'ESP32 (pointe de l'ampli ~1,2 A traverse son connecteur et sa broche 5V).

Réseaux et GPIO (vérifiés par `check_pins.py`) : micro 5-6-7, ampli 13-12-11, PTT 10, LED d'état 9, LED démo 8, R503 jaune 1,
marron 2, bleu 4.

## 4. Montage mécanique

### 4.1 Bilan des hauteurs ([pcb-coupe.png](pcb-coupe.png))

Repère : z = 0 au fond intérieur, couvercle à z = 21. Carte sur plots de 1,5 mm → dessus à z = 3,1.

| Élément | Emprise | Hauteur max | Marge sous le couvercle |
|---|---|---|---|
| Haut-parleur (posé sur le fond, hors carte) | x 64-91, y 11,5-41,5 (repère carte) | z 0 → 15 | 6 mm sous le couvercle |
| R503 (axe vertical, collerette sur le couvercle) | Ø 25 en (14,5 ; 38,5) | arrière à **z ≈ 8** (couvercle 2 mm) | **4,9 mm** libres au-dessus des plots `J1` |
| ESP32-S3 (barrettes 2,5 mm) | x 24,5-42,5, y 0,3-22,8 | z ≈ 10,1 (USB-C) | 10,9 mm |
| MAX98357A (barrettes 2,5 mm) | x 43,4-62, y 7,7-25,3 | z ≈ 8,2 | 12,8 mm |
| INMP441 (barrettes 2,5 mm, orifice vers le haut) | Ø 14 en (35,5 ; 36) | z ≈ 7,2 | 13,8 mm |
| C1 | Ø 8 | z = 15,1 | **5,9 mm** |
| Bouton PTT, LED | | z ≈ 8 à 9 | prolongateur ou conduit de lumière imprimé |

Sur **supports femelles** (8,5 mm) au lieu de barrettes mâles, le plus haut reste l'ESP32 à z ≈ 16,1 mm : ça passe encore.

Les 21 mm sont la hauteur **intérieure** (confirmé le 2026-12-10). L'écrou du R503 (30 mm sur plats, supposé) arrive à
0,5 mm de la paroi du côté y = 55 : plats parallèles aux parois obligatoires.

### 4.2 Percements du couvercle et de la paroi

Coordonnées dans le volume 95 × 55 (origine au coin haut-gauche, carte décalée de 1 mm : ajouter 1 mm aux coordonnées carte).

| Élément | Centre (x ; y) mm | Perçage |
|---|---|---|
| R503 | 15,5 ; 39,5 | Ø 25 à 25,5 (à ajuster à la pièce) ; écrou à plats parallèles aux parois |
| Orifice du micro | 36,5 ; 37 | Ø 2 (acoustique : trou court, joint mousse sur le micro) |
| LED d'état / de démo | 47,3 ; 34 / 47,3 ; 38,8 | Ø 3 |
| Bouton PTT | 51,8 ; 46,8 | selon prolongateur (poussoir 6 × 6) |
| Grille du HP | 78,5 ; 27,5 | HP sur le fond, membrane vers le haut : grille Ø ≈ 22 dans le couvercle (6 mm d'air) ; ou membrane vers le bas et grille dans le fond, sur pieds |
| **USB-C** | paroi du côté y = 0, centre x = 34,5 | découpe ≈ 10 × 4,5, entre z 6 et 10,5 |

L'USB-C de l'ESP32 affleure presque le bord de la carte (0,3 mm) : la découpe de la paroi doit laisser passer la fiche (corps
d'environ 12 × 7 mm).

**Câble retenu : USB-C à fiche coudée à 90° (décision du 2026-12-10)**, câble de données USB 2.0 (le firmware n'a pas de mise à
jour par Wi-Fi : la programmation passe par ce port). Coude **latéral** (le câble part le long de la paroi), pas vers le bas
(il buterait sur la table). La partie droite de la fiche, avant le coude, doit dépasser **jeu de 1,3 mm + épaisseur de paroi**
(environ 3,5 mm pour une paroi de 2 mm), sinon le coude bute sur la paroi avant que la fiche soit enfoncée ; mesurer le câble
avant de figer la découpe, et l'ajuster à la section de son surmoulage.

### 4.3 Fixation

Quatre vis M2 aux coins (plots de 1,5 mm imprimés dans le fond). Le HP est collé ou bridé sur le fond, à côté de la carte (1 mm
du bord de carte, 3 mm de la paroi) ; ses fils courts montent au bornier de l'ampli. Le R503 est tenu par le couvercle, qui se
démonte avec ses 6 fils (prévoir 10 cm de mou).

## 5. Carte

2 couches, pistes 0,25 mm (signaux), 0,5 mm (3,3 V), 0,8 mm (5 V), isolement 0,2 mm, vias 0,4/0,8, plan de masse sur les deux
faces cousu par des vias. Routage fait par un routeur maison (A*) puis contrôlé par le DRC de KiCad.

- Les pistes passent sous l'ESP32 et sous l'ampli, dont le dessous est à 2,5 mm de la carte **à condition d'utiliser des
  barrettes à corps plastique** ; si un module est soudé sans entretoise, ses plots de dessous touchent le cuivre.
- Aucune broche de démarrage (0, 3, 45, 46) n'est utilisée ; GPIO 3, TX, RX restent libres (non connectés).
- Courtyards : le DRC les contrôle, aucun recouvrement.

## 6. Régénérer, modifier

Les fichiers KiCad sont directement éditables ; si on retouche les cotes, régénérer plutôt que corriger à la main (le schéma et
la carte sortent du même `design.py`, ce qui garantit leur parité). Il faut `python3` avec `pcbnew` (livré avec KiCad) et `numpy`.

```
cd hardware/scripts
python3 gen_libs.py && python3 gen_schematic.py && python3 gen_pcb.py && python3 check_pins.py && python3 gen_figures.py
python3 gen_pdf.py        # docs/pcb-echelle-1.pdf : carte à l'échelle 1:1 (sans plans de masse) pour essayer les modules sur papier
kicad-cli sch erc voice-assistant.kicad_sch ; kicad-cli pcb drc --schematic-parity voice-assistant.kicad_pcb   # depuis hardware/
```

`gen_pcb.py` écrase la carte : toute retouche manuelle dans KiCad est perdue. Choisir l'un ou l'autre.

## 7. État et reprise (2026-12-10)

**Fait** : schéma, carte routée 2 couches (DRC 0, ERC 0, parité schéma/carte OK, `check_pins.py` OK), PDF 1:1
([pcb-echelle-1.pdf](pcb-echelle-1.pdf), `hardware/scripts/gen_pdf.py`), gerbers prêts dans `hardware/fab/` :
`voice-assistant-eurocircuits.zip` (9 fichiers, 2 couches, épaisseur 1,55 mm côté Eurocircuits), `voice-assistant-aisler.zip`
(HASL sans plomb, **cuivre 35 µm**, pas 70 µm) et `voice-assistant-gerbers.zip` (générique). Carte conforme aux règles d'Aisler
relevées sur leur forum (piste 0,25, isolement 0,2, vias 0,4/0,8, sérigraphie 0,15, trous à 0,3 mm l'un de l'autre, cuivre
rempli à 0,5 mm du bord). **Essai papier fait le 2026-12-10** (PDF imprimé à 100 %, règle à 50 mm) : les modules
correspondent aux empreintes. **Rien n'est commandé, fabriqué ni essayé électriquement.** Fabricant : non choisi (Eurocircuits : contrôle de fichiers et
test électrique, sans doute plus cher ; Aisler : plus simple, 3 cartes minimum ; aucun prix relevé).

**À faire, dans l'ordre**

1. ~~Essai papier~~ : fait le 2026-12-10, modules conformes à l'impression 1:1. Impression : mise à l'échelle « aucune » /
   « taille réelle » (« ajuster à la page » réduit à 96 % : règle mesurée à 48 mm). À refaire après toute régénération de la
   carte.
2. ~~Noms des broches de l'ampli~~ : fait le 2026-12-10, `LRC BCLK DIN GAIN SD GND VIN` sérigraphiés à côté de chaque trou,
   faces avant et arrière (en miroir), comme pour l'ESP32 ; gerbers et PDF ré-exportés.
3. ~~Confirmer les 21 mm~~ : fait le 2026-12-10, boîte de 95 × 55 × 21 mm intérieurs ; carte coupée à 63 × 53 mm, HP posé au
   fond et soudé sur le bornier de l'ampli ; implantation refaite, gerbers et PDF ré-exportés.
4. **Composants** : `hardware/fab/bom-lcsc.csv` (R1, R2, C2, C1, D1, D2, références LCSC à revérifier : stock, pas de 3,5 mm
   de C1) ; à acheter ailleurs : poussoir 6 × 6, barrettes, câble USB-C de données à fiche coudée latérale (§4.2).
5. **Commander la carte** : faire passer les gerbers dans le contrôle du fabricant (Eurocircuits : PCB Checker, qui donne la classe de
   perçage des vias de 0,4 mm ; Aisler : extension KiCad « AISLER Push » en repli) avant de payer.
6. Première carte : contrôles au multimètre de `BROCHAGE.md` §8 avant d'enficher les modules ; ESP32 USB-C alimenté sans
   le haut-parleur d'abord.

**Pièges**

- Les photos des modules (`max98357A.jpg`, `inmp441.jpg`, `r503.jpg`, `HP.jpg`, `esp32-s3-super-mini-board.jpg`) sont dans
  `~/Téléchargements/`, pas dans le dépôt : les cotes « photo » en viennent.
- `gen_pcb.py` **écrase la carte** et remet les règles du projet dans `voice-assistant.kicad_pro` (`fix_project_rules()` : trous à
  0,3 mm, texte de sérigraphie à 0,15 mm). KiCad ouvert sur le projet peut réécrire ce fichier : le fermer avant de régénérer et de
  commiter. Aucune retouche manuelle de la carte n'est conservée.
- Après toute régénération de la carte, ré-exporter les trois jeux de gerbers et le PDF (commandes dans l'historique git,
  messages des commits `Carte : gerbers…`).
- Points secondaires connus : des pistes passent sous quelques noms de broches de l'ESP32 et sous `MARRON` ; la référence U2 n'est pas sérigraphiée (elle sortait de la carte), le nom du module l'est ; les 223 vias de
  couture ressemblent à des trous sur le PDF (les trous de composants sont les gros plots) ; le plan de masse est à 0,5 mm du bord ;
  pas de modèle 3D (hauteurs d'après les fiches) ; rien d'essayé électriquement.

## 8. Nomenclature

| Réf. | Valeur | Remarque |
|---|---|---|
| U1 | ESP32-S3 Super Mini | 2 barrettes mâles 1 × 9, pas 2,54 |
| U2 | MAX98357A (module) | 1 barrette mâle 1 × 7 ; fils du HP vissés/soudés sur son bornier |
| U3 | INMP441 (module rond) | 2 barrettes mâles 1 × 3 |
| J1 | R503 | fils soudés sur 6 plots (noir, rouge, blanc, jaune, marron, bleu, sérigraphiés) |
| LS1 | HP 4 Ω / 3 W | hors carte, posé au fond ; 2 fils soudés sur le bornier de U2 |
| C1 | 470 µF / 16 V radial Ø 8 | bande = moins |
| C2 | 100 nF X7R, 0805 | |
| R1, R2 | 330 Ω, 0805 | |
| D1, D2 | LED 3 mm | |
| SW1 | poussoir 6 × 6 mm | |
| H1-H4 | trous M2 | |
