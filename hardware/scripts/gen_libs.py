"""Génère la bibliothèque de symboles et d'empreintes des quatre modules (hardware/lib/voice_assistant.*)."""
import os
import design as D

ROOT = os.path.join(os.path.dirname(__file__), "..", "lib")
FP_DIR = os.path.join(ROOT, "voice_assistant.pretty")
LIB = "voice_assistant"
F = lambda v: ("%.4f" % v).rstrip("0").rstrip(".")


# --------------------------------------------------------------------------------------------- symboles
def pin(etype, name, num, x, y, ang):
    return (f'\t\t\t(pin {etype} line (at {F(x)} {F(y)} {ang}) (length 2.54)\n'
            f'\t\t\t\t(name "{name}" (effects (font (size 1.27 1.27))))\n'
            f'\t\t\t\t(number "{num}" (effects (font (size 1.27 1.27)))))\n')


def module_symbol(name, ref, value, footprint, descr, left, right, top, bottom, half_w=10.16):
    """left/right/top/bottom : listes de (type électrique, nom, numéro). Broches espacées de 2,54 mm."""
    n_side = max(len(left), len(right), 1)
    half_h = (n_side - 1) * 1.27 + 2.54
    pins = ""
    for i, (t, n, num) in enumerate(left):
        pins += pin(t, n, num, -half_w - 2.54, (n_side - 1) * 1.27 - i * 2.54, 0)
    for i, (t, n, num) in enumerate(right):
        pins += pin(t, n, num, half_w + 2.54, (n_side - 1) * 1.27 - i * 2.54, 180)
    for i, (t, n, num) in enumerate(top):
        pins += pin(t, n, num, -(len(top) - 1) * 1.27 + i * 2.54, half_h + 2.54, 270)
    for i, (t, n, num) in enumerate(bottom):
        pins += pin(t, n, num, -(len(bottom) - 1) * 1.27 + i * 2.54, -half_h - 2.54, 90)
    return f'''\t(symbol "{name}" (exclude_from_sim no) (in_bom yes) (on_board yes)
\t\t(property "Reference" "{ref}" (at 0 {F(half_h + 5.5)} 0) (effects (font (size 1.27 1.27))))
\t\t(property "Value" "{value}" (at 0 {F(-half_h - 5.5)} 0) (effects (font (size 1.27 1.27))))
\t\t(property "Footprint" "{footprint}" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
\t\t(property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
\t\t(property "Description" "{descr}" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
\t\t(symbol "{name}_0_1"
\t\t\t(rectangle (start {F(-half_w)} {F(half_h)}) (end {F(half_w)} {F(-half_h)})
\t\t\t\t(stroke (width 0.254) (type default)) (fill (type background))))
\t\t(symbol "{name}_1_1"
{pins}\t\t))
'''


def symbols():
    esp_t = {"5V": "power_out", "3V3": "power_out", "GND": "power_in"}
    el = [("bidirectional", n, str(k)) for k, n, _ in D.ESP_LEFT]
    # dans le symbole, GND est en bas de la colonne de droite (lisibilité) ; l'ordre physique reste celui de l'empreinte
    order = [10, 12, 13, 14, 15, 16, 17, 18, 11]
    byk = {k: (n, net) for k, n, net in D.ESP_RIGHT}
    er = [(esp_t.get(byk[k][0], "bidirectional"), byk[k][0], str(k)) for k in order]
    out = module_symbol("ESP32-S3_SuperMini", "U", "ESP32-S3 Super Mini", f"{LIB}:ESP32-S3_SuperMini",
                        "Carte ESP32-S3 Super Mini (USB-C, 2 x 9 pattes au pas 2,54)", el, er, [], [])
    out += module_symbol("MAX98357A_Module", "U", "MAX98357A", f"{LIB}:MAX98357A_Module",
                         "Module ampli I2S classe D (7 trous au pas 2,54 ; HP soudé sur le bornier du module)",
                         [("input", "LRC", "1"), ("input", "BCLK", "2"), ("input", "DIN", "3"),
                          ("input", "GAIN", "4"), ("input", "SD", "5")],
                         [],
                         [("power_in", "VIN", "7")], [("power_in", "GND", "6")], half_w=7.62)
    out += module_symbol("INMP441_Module", "U", "INMP441", f"{LIB}:INMP441_Module",
                         "Micro MEMS I2S INMP441, carte ronde, 2 x 3 trous au pas 2,54",
                         [("input", "SCK", "1"), ("input", "WS", "2"), ("input", "L/R", "4")],
                         [("output", "SD", "3")], [("power_in", "VDD", "6")], [("power_in", "GND", "5")],
                         half_w=7.62)
    out += module_symbol("R503_Fingerprint", "J", "R503", f"{LIB}:R503_Wires",
                         "Capteur d'empreinte R503, 6 fils (couleurs du capteur de l'utilisateur)",
                         [("power_in", "ROUGE 3V3", "2"),
                          ("power_in", "BLANC 3V3VT", "3"), ("output", "JAUNE TX", "4"),
                          ("input", "MARRON RX", "5"), ("output", "BLEU WAKEUP", "6"),
                          ("power_in", "NOIR GND", "1")],
                         [], [], [], half_w=10.16)
    return ('(kicad_symbol_lib (version 20241209) (generator "gen_libs.py") (generator_version "9.0")\n'
            + out + ")\n")


# --------------------------------------------------------------------------------------------- empreintes
SILK_W = 0.15       # trait et épaisseur de texte minimaux de la sérigraphie (minimum d'Aisler : 0,15 mm)
class FP:
    def __init__(self, name, descr, attr="through_hole"):
        self.name = name
        self.body = ""
        self.descr = descr
        self.attr = attr

    def line(self, x1, y1, x2, y2, layer, w=0.12):
        w = max(w, SILK_W) if layer.endswith("SilkS") else w
        self.body += (f'\t(fp_line (start {F(x1)} {F(y1)}) (end {F(x2)} {F(y2)}) '
                      f'(stroke (width {w}) (type solid)) (layer "{layer}"))\n')

    def rect(self, x1, y1, x2, y2, layer, w=0.12):
        for a, b, c, d in ((x1, y1, x2, y1), (x2, y1, x2, y2), (x2, y2, x1, y2), (x1, y2, x1, y1)):
            self.line(a, b, c, d, layer, w)

    def circle(self, cx, cy, r, layer, w=0.12):
        w = max(w, SILK_W) if layer.endswith("SilkS") else w
        self.body += (f'\t(fp_circle (center {F(cx)} {F(cy)}) (end {F(cx + r)} {F(cy)}) '
                      f'(stroke (width {w}) (type solid)) (fill no) (layer "{layer}"))\n')

    def text(self, s, x, y, layer="F.SilkS", size=0.8, ang=0, justify=None):
        j = f" (justify {justify})" if justify else ""
        self.body += (f'\t(fp_text user "{s}" (at {F(x)} {F(y)} {ang}) (layer "{layer}") '
                      f'(effects (font (size {size} {size}) (thickness {SILK_W})){j}))\n')

    def pad(self, num, x, y, d=1.7, drill=1.0, square=False):
        shape = "rect" if square else "circle"
        self.body += (f'\t(pad "{num}" thru_hole {shape} (at {F(x)} {F(y)}) (size {F(d)} {F(d)}) (drill {F(drill)}) '
                      f'(layers "*.Cu" "*.Mask") (remove_unused_layers no))\n')

    def render(self, ref_at, val_at):
        return f'''(footprint "{self.name}" (version 20241229) (generator "gen_libs.py") (generator_version "9.0")
\t(layer "F.Cu")
\t(descr "{self.descr}")
\t(attr {self.attr})
\t(property "Reference" "REF**" (at {F(ref_at[0])} {F(ref_at[1])} 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))
\t(property "Value" "{self.name}" (at {F(val_at[0])} {F(val_at[1])} 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))
\t(property "Datasheet" "" (at 0 0 0) (layer "F.Fab") (hide yes) (effects (font (size 1.27 1.27))))
\t(property "Description" "" (at 0 0 0) (layer "F.Fab") (hide yes) (effects (font (size 1.27 1.27))))
{self.body})
'''


def fp_esp():
    f = FP("ESP32-S3_SuperMini", "ESP32-S3 Super Mini monté sur 2 barrettes 1x9 au pas 2,54 ; origine = coin de l'extrémité USB-C")
    x0 = (D.ESP_W - D.ESP_ROW) / 2
    for i in range(9):
        y = D.ESP_PIN0_Y + 2.54 * i
        f.pad(i + 1, x0, y, square=(i == 0))
        f.pad(i + 10, x0 + D.ESP_ROW, y, square=False)
        # noms des broches, à l'intérieur du module (visibles avant l'enfichage, pour poser les barrettes)
        f.text(D.ESP_LEFT[i][1], x0 + 1.4, y, "F.SilkS", 0.8, 0, "left")
        f.text(D.ESP_RIGHT[i][1], x0 + D.ESP_ROW - 1.4, y, "F.SilkS", 0.8, 0, "right")
        # copie face arrière, en miroir (lisible en retournant la carte) : le sens de justification est inversé
        f.text(D.ESP_LEFT[i][1], x0 + 1.4, y, "B.SilkS", 0.8, 0, "right mirror")
        f.text(D.ESP_RIGHT[i][1], x0 + D.ESP_ROW - 1.4, y, "B.SilkS", 0.8, 0, "left mirror")
    f.rect(0, 0, D.ESP_W, D.ESP_L, "F.SilkS")
    f.rect(-0.25, -0.25, D.ESP_W + 0.25, D.ESP_L + 0.25, "F.CrtYd", 0.05)
    ux = (D.ESP_W - D.ESP_USB_W) / 2
    f.rect(ux, 0, ux + D.ESP_USB_W, 7.3, "F.Fab")
    f.text("USB-C", D.ESP_W / 2, 3.5, "F.SilkS", 1.0)
    f.text("ESP32-S3 Super Mini", D.ESP_W / 2, 14.5, "F.SilkS", 0.9, 90)
    return f.render((D.ESP_W / 2, -2.0), (D.ESP_W / 2, D.ESP_L + 2.0))


AMP_PIN_NAMES = ("LRC", "BCLK", "DIN", "GAIN", "SD", "GND", "VIN")   # trous 1 à 7, comme le symbole


def fp_amp():
    f = FP("MAX98357A_Module", "Module MAX98357A (photo) : rangée de 7 trous au pas 2,54 ; origine = trou 1 (LRC). "
                               "Pas de trou sous le bornier : le HP est soudé directement sur le module")
    for i, name in enumerate(AMP_PIN_NAMES):
        f.pad(i + 1, 2.54 * i, 0, square=(i == 0))
        # nom de la broche, à l'intérieur du module, perpendiculaire à la rangée (horizontal une fois le module tourné
        # de 270° sur la carte) : un module enfiché à 180° mettrait le 5 V sur sa masse
        f.text(name, 2.54 * i, -1.4, "F.SilkS", 0.8, 90, "left")
        f.text(name, 2.54 * i, -1.4, "B.SilkS", 0.8, 90, "right mirror")
    x0, x1, y1, y0 = -D.AMP_PIN_X0, D.AMP_W - D.AMP_PIN_X0, D.AMP_PIN_EDGE, D.AMP_PIN_EDGE - D.AMP_L
    f.rect(x0, y0, x1, y1, "F.SilkS")
    f.rect(x0 - 0.25, y0 - 0.25, x1 + 0.25, y1 + 0.25, "F.CrtYd", 0.05)
    f.text("MAX98357A", 7.6, -6.0, "F.SilkS", 0.9)
    return f.render((7.6, y0 - 1.5), (7.6, y1 + 2.5))


def fp_mic():
    f = FP("INMP441_Module", "Micro INMP441, carte ronde Ø14, 2 x 3 trous au pas 2,54 (entraxe 7,62) ; origine = centre. "
                            "Rangée haute : GND VDD SD ; rangée basse : L/R WS SCK")
    r = D.MIC_ROW / 2
    # Un libellé par pastille (et non un texte par rangée) : il suit la pastille quand le module est tourné.
    for num, x, y, lab in ((5, -2.54, -r, "GND"), (6, 0, -r, "VDD"), (3, 2.54, -r, "SD"),
                           (4, -2.54, r, "L/R"), (2, 0, r, "WS"), (1, 2.54, r, "SCK")):
        f.pad(num, x, y, square=(num == 5))
        f.text(lab, x, y + (1.7 if y < 0 else -1.7), "F.SilkS", 0.8)   # côté centre : le cercle (Ø14) croise les libellés extérieurs
    f.circle(0, 0, D.MIC_D / 2, "F.SilkS")
    f.circle(0, 0, D.MIC_D / 2 + 0.25, "F.CrtYd", 0.05)
    f.circle(0, 0, 0.75, "F.Fab")
    return f.render((0, -D.MIC_D / 2 - 1.5), (0, D.MIC_D / 2 + 1.5))


def fp_fp():
    f = FP("R503_Wires", "6 plots au pas 2,54 pour souder les fils du capteur R503 (ou une barrette coudée) ; "
                         "origine = plot 1 (noir)")
    for i, lab in enumerate(("NOIR", "ROUGE", "BLANC", "JAUNE", "MARRON", "BLEU")):
        f.pad(i + 1, 2.54 * i, 0, square=(i == 0))
        f.text(lab, 2.54 * i, 3.8, "F.SilkS", 0.8, 90)
    f.rect(-1.5, -1.5, 2.54 * 5 + 1.5, 1.5, "F.CrtYd", 0.05)
    return f.render((6.35, -2.8), (6.35, 8.5))


def fp_spk():
    f = FP("Speaker_Wires", "2 plots pour les fils du haut-parleur (rouge = +, noir = -) ; origine = plot 1 (+)")
    f.pad(1, 0, 0, square=True)
    f.pad(2, 2.54, 0)
    f.text("HP+", 0, -2.0, "F.SilkS", 0.8)
    f.text("HP-", 2.54, -2.0, "F.SilkS", 0.8)
    f.rect(-1.5, -1.5, 4.04, 1.5, "F.CrtYd", 0.05)
    return f.render((1.27, -3.6), (1.27, 2.5))


def main():
    os.makedirs(FP_DIR, exist_ok=True)
    with open(os.path.join(ROOT, f"{LIB}.kicad_sym"), "w") as fh:
        fh.write(symbols())
    for fn, body in (("ESP32-S3_SuperMini", fp_esp()), ("MAX98357A_Module", fp_amp()), ("INMP441_Module", fp_mic()),
                     ("R503_Wires", fp_fp()), ("Speaker_Wires", fp_spk())):
        with open(os.path.join(FP_DIR, fn + ".kicad_mod"), "w") as fh:
            fh.write(body)
    def table(kind, libs):
        rows = "".join(f'  (lib (name "{n}")(type "KiCad")(uri "{u}")(options "")(descr "{d}"))\n' for n, u, d in libs)
        return f"({kind}\n  (version 7)\n{rows})\n"
    mine = "Modules de l'assistant vocal"
    sym = [(LIB, f"${{KIPRJMOD}}/lib/{LIB}.kicad_sym", mine)] + [
        (n, f"${{KICAD9_SYMBOL_DIR}}/{n}.kicad_sym", "KiCad") for n in ("Device", "power", "Switch", "Mechanical")]
    fpl = [(LIB, f"${{KIPRJMOD}}/lib/{LIB}.pretty", mine)] + [
        (n, f"${{KICAD9_FOOTPRINT_DIR}}/{n}.pretty", "KiCad") for n in
        ("Capacitor_SMD", "Capacitor_THT", "Resistor_SMD", "LED_THT", "Button_Switch_THT", "MountingHole")]
    with open(os.path.join(ROOT, "..", "sym-lib-table"), "w") as fh:
        fh.write(table("sym_lib_table", sym))
    with open(os.path.join(ROOT, "..", "fp-lib-table"), "w") as fh:
        fh.write(table("fp_lib_table", fpl))


if __name__ == "__main__":
    main()
