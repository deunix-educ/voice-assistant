"""Source unique du matériel : composants, brochage, réseaux, cotes et implantation.

Tout le reste (symboles, empreintes, schéma, carte, étude mécanique) est généré à partir de ce fichier, pour que
schéma et carte ne puissent pas diverger. Les cotes marquées « (photo) » sont relevées sur les images fournies et
DOIVENT être vérifiées au pied à coulisse avant de commander la carte (docs/PCB.md §2).

Repère de la carte : origine au coin haut-gauche, X vers la droite (longueur, 63 mm), Y vers le bas (largeur, 53 mm),
comme dans l'éditeur de carte de KiCad. Unités : mm.
"""
import uuid

NS = uuid.UUID("6f1c2b0e-52a4-4a57-9e3a-0b7e5d1f4a10")


def uid(name):
    """UUID déterministe : régénérer les fichiers ne change jamais les identifiants."""
    return str(uuid.uuid5(NS, name))


# ----------------------------------------------------------------------------- volume et carte
VOLUME = (95.0, 55.0, 21.0)          # L x l x H intérieurs de la boîte (cotes exactes données par l'utilisateur)
BOARD_W, BOARD_H = 63.0, 53.0         # carte : 1 mm de jeu en largeur ; la longueur restante (31 mm) loge le HP posé au fond
BOARD_T = 1.6
CORNER_R = 2.0
HOLES = [(4.0, 4.0), (59.0, 4.0), (4.0, 49.0), (59.0, 49.0)]   # M2, perçage 2,2 mm
HOLE_D = 2.2

# ----------------------------------------------------------------------------- réseaux (broches du firmware)
# Les numéros de GPIO sont ceux de firmware/include/pins_esp32_s3_mini.h.
ESP_LEFT = [  # (numéro de patte, nom sérigraphié, réseau)  — de l'USB vers le bas
    (1, "TX", None), (2, "RX", None),
    (3, "GPIO1", "FP_SENSOR_TX"),      # fil jaune du R503 (TX du capteur)
    (4, "GPIO2", "FP_SENSOR_RX"),      # fil marron (RX du capteur)
    (5, "GPIO3", None),                # libre : broche de « strapping »
    (6, "GPIO4", "FP_TOUCH"),          # fil bleu WAKEUP
    (7, "GPIO5", "MIC_SCK"),
    (8, "GPIO6", "MIC_WS"),
    (9, "GPIO7", "MIC_SD"),
]
ESP_RIGHT = [
    (10, "5V", "+5V"), (11, "GND", "GND"), (12, "3V3", "+3V3"),
    (13, "GPIO13", "AMP_BCLK"), (14, "GPIO12", "AMP_LRC"), (15, "GPIO11", "AMP_DIN"),
    (16, "GPIO10", "PTT"), (17, "GPIO9", "LED_STATUS"), (18, "GPIO8", "LED_DEMO"),
]

# ----------------------------------------------------------------------------- cotes des modules
# ESP32-S3 Super Mini : 22,52 x 18 mm (fiche vendeur), 2 x 9 pattes au pas 2,54, entraxe des rangées 15,24 mm (à vérifier).
ESP_W, ESP_L = 18.0, 22.52
ESP_ROW = 15.24
ESP_PIN0_Y = 1.09                      # première patte à 1,09 mm du bord USB (déduit de 9 pattes centrées)
ESP_USB_W, ESP_USB_H = 9.0, 3.3        # connecteur USB-C : largeur, hauteur au-dessus de la carte

# MAX98357A (photo) : 7 trous au pas 2,54 à 2,1 mm du bord bas, carte ~17,6 x 18,6, bornier 2 trous à 3,6 mm.
AMP_W, AMP_L = 17.6, 18.6
AMP_PIN_X0 = 1.0                       # 1er trou à 1,0 mm du bord gauche
AMP_PIN_EDGE = 2.1                     # rangée de trous à 2,1 mm du bord bas
AMP_TERM_Y = -13.3                     # trous du bornier, vus depuis la rangée de trous (vers le haut)
AMP_TERM_X = (5.5, 9.1)                # OUT- (gauche), OUT+ (droite), par rapport à la patte 1

# INMP441 (fiches vendeur + photo) : disque Ø14, 2 rangées de 3 trous, pas 2,54, entraxe 7,62 mm (photo).
MIC_D = 14.0
MIC_ROW = 7.62

# R503 : Ø28 hors tout (collerette), hauteur 19 mm, filetage M25, perçage conseillé 25 mm (vendeurs / photo).
FP_THREAD_D, FP_FLANGE_D, FP_NUT_AF = 25.0, 28.0, 30.0
FP_H_TOTAL, FP_H_BEHIND = 19.0, 15.0   # hauteur totale ; partie en arrière de la collerette (cote de la photo)

# Haut-parleur (photo) : 27 x 30 x 15 mm, deux oreilles de fixation.
SPK_X, SPK_Y, SPK_H = 27.0, 30.0, 15.0

# Composants discrets
CP_D, CP_H = 8.0, 12.0                 # 470 µF / 16 V radial Ø8
LED_H, SW_H = 5.0, 5.0

# ----------------------------------------------------------------------------- implantation (origine = coin de carte)
ESP_AT = (24.5, 0.3)                   # coin haut-gauche du module ; l'USB-C affleure le bord supérieur de la carte
AMP_P1 = (45.5, 8.71)                  # trou 1 (LRC) de l'ampli ; module tourné de 90 degrés (rangée verticale)
MIC_AT = (35.5, 36.0)                  # centre du disque, tourné de 180 degrés
FP_ROW_AT = (8.15, 32.0)               # plot 1 du connecteur du capteur (rangée horizontale)
SENSOR_C = (14.5, 38.5)                # axe du capteur d'empreinte (R503)
SENSOR_KEEPOUT_R = 13.5                # rayon réservé sous la collerette / l'écrou (pas de pièce haute)
SPK_BOX = (64.0, 11.5, 91.0, 41.5)     # x0, y0, x1, y1 : haut-parleur posé sur le fond, hors carte (repère carte)
                                       # ses fils sont soudés directement sur le bornier + / - du MAX98357A

# ----------------------------------------------------------------------------- composants
# ref -> dict(lib symbole, valeur, empreinte, patte -> réseau)
COMPONENTS = {}


def comp(ref, sym, value, fp, pins, **kw):
    COMPONENTS[ref] = dict(ref=ref, sym=sym, value=value, fp=fp, pins=pins, uid=uid(ref), **kw)


comp("U1", "voice_assistant:ESP32-S3_SuperMini", "ESP32-S3 Super Mini", "voice_assistant:ESP32-S3_SuperMini",
     {str(n): net for n, _, net in ESP_LEFT + ESP_RIGHT if net})
comp("U2", "voice_assistant:MAX98357A_Module", "MAX98357A (I2S, classe D)", "voice_assistant:MAX98357A_Module",
     {"1": "AMP_LRC", "2": "AMP_BCLK", "3": "AMP_DIN", "6": "GND", "7": "+5V"})
comp("U3", "voice_assistant:INMP441_Module", "INMP441 (micro I2S)", "voice_assistant:INMP441_Module",
     {"1": "MIC_SCK", "2": "MIC_WS", "3": "MIC_SD", "4": "GND", "5": "GND", "6": "+3V3"})
comp("J1", "voice_assistant:R503_Fingerprint", "R503 (fils soudés)", "voice_assistant:R503_Wires",
     {"1": "GND", "2": "+3V3", "3": "+3V3", "4": "FP_SENSOR_TX", "5": "FP_SENSOR_RX", "6": "FP_TOUCH"})
comp("LS1", "Device:Speaker", "HP 4 ohm 3 W", "", {}, board=False)   # hors carte : fils soudés sur le bornier du module U2
comp("C1", "Device:C_Polarized", "470uF 16V", "Capacitor_THT:CP_Radial_D8.0mm_P3.50mm", {"1": "+5V", "2": "GND"})
comp("C2", "Device:C", "100nF X7R", "Capacitor_SMD:C_0805_2012Metric", {"1": "+5V", "2": "GND"})
comp("R1", "Device:R", "330", "Resistor_SMD:R_0805_2012Metric", {"1": "LED_STATUS", "2": "LED_STATUS_A"})
comp("R2", "Device:R", "330", "Resistor_SMD:R_0805_2012Metric", {"1": "LED_DEMO", "2": "LED_DEMO_A"})
comp("D1", "Device:LED", "LED etat", "LED_THT:LED_D3.0mm", {"1": "GND", "2": "LED_STATUS_A"})
comp("D2", "Device:LED", "LED demo", "LED_THT:LED_D3.0mm", {"1": "GND", "2": "LED_DEMO_A"})
comp("SW1", "Switch:SW_Push", "PTT", "Button_Switch_THT:SW_PUSH_6mm", {"1": "PTT", "2": "GND"})
for i, (x, y) in enumerate(HOLES, 1):
    comp(f"H{i}", "Mechanical:MountingHole", "M2", "MountingHole:MountingHole_2.2mm_M2", {})

# placement sur la carte : ref -> (x, y, angle en degrés, couche)
PLACE = {
    "U1": (ESP_AT[0], ESP_AT[1], 0),
    "U2": (AMP_P1[0], AMP_P1[1], 270),
    "U3": (MIC_AT[0], MIC_AT[1], 180),
    "J1": (FP_ROW_AT[0], FP_ROW_AT[1], 0),
    "C1": (56.5, 31.5, 0),
    "C2": (48.5, 28.5, 90),
    "R1": (51.5, 33.0, 180),
    "R2": (51.5, 37.8, 180),
    "D1": (45.0, 33.0, 0),
    "D2": (45.0, 37.8, 0),
    "SW1": (47.5, 43.5, 0),
}
# broches volontairement en l'air : (réf, patte) -> nom de réseau que KiCad donne à une broche non connectée
NC = {("U1", "1"): "unconnected-(U1-TX-Pad1)", ("U1", "2"): "unconnected-(U1-RX-Pad2)",
      ("U1", "5"): "unconnected-(U1-GPIO3-Pad5)", ("U2", "4"): "unconnected-(U2-GAIN-Pad4)",
      ("U2", "5"): "unconnected-(U2-SD-Pad5)"}
for i, (x, y) in enumerate(HOLES, 1):
    PLACE[f"H{i}"] = (x, y, 0)

NETS = sorted({n for c in COMPONENTS.values() for n in c["pins"].values()})
