"""Génère hardware/voice-assistant.kicad_sch à partir de design.py (réseaux nommés par étiquettes)."""
import math
import os
import re
import design as D

OUT = os.path.join(os.path.dirname(__file__), "..", "voice-assistant.kicad_sch")
LIBDIR = "/usr/share/kicad/symbols"
MYLIB = os.path.join(os.path.dirname(__file__), "..", "lib", "voice_assistant.kicad_sym")
ROOT = D.uid("root-sheet")
F = lambda v: ("%.4f" % v).rstrip("0").rstrip(".")


def extract(path, name):
    t = open(path).read()
    key = '\t(symbol "%s"' % name
    i = t.index(key)
    d, j, ins = 0, i, False
    while True:
        c = t[j]
        if ins:
            if c == "\\":
                j += 1
            elif c == '"':
                ins = False
        elif c == '"':
            ins = True
        elif c == "(":
            d += 1
        elif c == ")":
            d -= 1
            if d == 0:
                return t[i:j + 1]
        j += 1


def lib_block(libid):
    lib, name = libid.split(":")
    path = MYLIB if lib == "voice_assistant" else f"{LIBDIR}/{lib}.kicad_sym"
    b = extract(path, name)
    b = b.replace('(symbol "%s"' % name, '(symbol "%s"' % libid, 1)
    return b


def parse_pins(block):
    pins = {}
    for m in re.finditer(r'\(pin\s+(\w+)\s+\w+\s*\(at\s+([-\d.]+)\s+([-\d.]+)\s+(\d+)\)\s*\(length\s+([\d.]+)\)', block):
        rest = block[m.end():]
        nm = re.search(r'\(number\s+"([^"]+)"', rest).group(1)
        pins[nm] = (m.group(1), float(m.group(2)), float(m.group(3)), int(m.group(4)))
    return pins


def props(block):
    out = {}
    for m in re.finditer(r'\(property\s+"(\w+)"\s+"[^"]*"\s*\(at\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\)', block):
        out[m.group(1)] = (float(m.group(2)), float(m.group(3)))
    return out


def rot(v, deg):
    """Rotation visuelle antihoraire d'un vecteur écran (y vers le bas)."""
    c, s = round(math.cos(math.radians(deg))), round(math.sin(math.radians(deg)))
    return (v[0] * c + v[1] * s, -v[0] * s + v[1] * c)


class Sch:
    def __init__(self):
        self.lib = {}
        self.items = []
        self.n = 0
        self.pwr = 0
        self.placed = {}
        self.stubs = []   # (ref, pin, net)

    def uid(self, what):
        self.n += 1
        return D.uid(f"sch-{what}-{self.n}")

    def need(self, libid):
        if libid not in self.lib:
            self.lib[libid] = lib_block(libid)
        return self.lib[libid]

    def symbol(self, libid, ref, value, footprint, x, y, angle=0, uid=None, hide_ref=False, extra_props="", in_bom=True,
               on_board=True):
        blk = self.need(libid)
        pins = parse_pins(blk)
        pr = props(blk)
        uid = uid or self.uid("sym")
        pins_txt = "".join(f'\t\t(pin "{n}" (uuid "{self.uid("pin")}"))\n' for n in pins)
        def pos(key):
            ax, ay = pr.get(key, (0, 0))
            dx, dy = rot((ax, -ay), angle)
            return x + dx, y + dy
        rx, ry = pos("Reference")
        vx, vy = pos("Value")
        hide = " (hide yes)" if hide_ref else ""
        self.items.append(f'''\t(symbol (lib_id "{libid}") (at {F(x)} {F(y)} {angle}) (unit 1)
\t\t(exclude_from_sim no) (in_bom {'yes' if in_bom else 'no'}) (on_board {'yes' if on_board else 'no'}) (dnp no)
\t\t(uuid "{uid}")
\t\t(property "Reference" "{ref}" (at {F(rx)} {F(ry)} 0) (effects (font (size 1.27 1.27)){hide}))
\t\t(property "Value" "{value}" (at {F(vx)} {F(vy)} 0) (effects (font (size 1.27 1.27))))
\t\t(property "Footprint" "{footprint}" (at {F(x)} {F(y)} 0) (effects (font (size 1.27 1.27)) (hide yes)))
\t\t(property "Datasheet" "" (at {F(x)} {F(y)} 0) (effects (font (size 1.27 1.27)) (hide yes)))
\t\t(property "Description" "" (at {F(x)} {F(y)} 0) (effects (font (size 1.27 1.27)) (hide yes)))
{pins_txt}\t\t(instances (project "voice-assistant" (path "/{ROOT}" (reference "{ref}") (unit 1))))
\t)
''')
        geo = {}
        for nm, (t, px, py, a) in pins.items():
            dx, dy = rot((px, -py), angle)
            ox, oy = rot((-math.cos(math.radians(a)), math.sin(math.radians(a))), angle)   # vers l'extérieur
            geo[nm] = (x + dx, y + dy, round(ox), round(oy))
        self.placed[ref] = geo
        return geo

    def wire(self, a, b):
        self.items.append(f'\t(wire (pts (xy {F(a[0])} {F(a[1])}) (xy {F(b[0])} {F(b[1])})) '
                          f'(stroke (width 0) (type default)) (uuid "{self.uid("wire")}"))\n')

    def label(self, net, x, y, ox, oy):
        ang = {(1, 0): 0, (0, -1): 90, (-1, 0): 180, (0, 1): 270}[(ox, oy)]
        just = "left bottom" if ang in (0, 90) else "right bottom"
        self.items.append(f'\t(label "{net}" (at {F(x)} {F(y)} {ang}) (effects (font (size 1.27 1.27)) '
                          f'(justify {just})) (uuid "{self.uid("label")}"))\n')

    def noconnect(self, x, y):
        self.items.append(f'\t(no_connect (at {F(x)} {F(y)}) (uuid "{self.uid("nc")}"))\n')

    def power(self, kind, x, y):
        self.pwr += 1
        libid = {"GND": "power:GND", "+5V": "power:+5V", "+3V3": "power:+3V3"}[kind]
        self.symbol(libid, f"#PWR{self.pwr:02d}", kind, "", x, y, 0, hide_ref=True)

    LONG = {("U1", "12"): 10.16, ("J1", "3"): 10.16}

    def connect(self, ref, pin, net, stub=5.08):
        stub = self.LONG.get((ref, pin), stub)
        x, y, ox, oy = self.placed[ref][pin]
        if net is None:
            self.noconnect(x, y)
            return
        ex, ey = x + ox * stub, y + oy * stub
        self.wire((x, y), (ex, ey))
        if net in ("GND", "+5V", "+3V3"):
            # symbole d'alimentation : toujours posé sur le bout du fil, GND vers le bas, +V vers le haut
            self.power(net, ex, ey)
        else:
            self.label(net, ex, ey, ox, oy)

    def text(self, s, x, y, size=1.8, bold=False):
        s = s.replace('"', "'")
        self.items.append(f'\t(text "{s}" (exclude_from_sim no) (at {F(x)} {F(y)} 0) '
                          f'(effects (font (size {size} {size}){" bold" if bold else ""}) (justify left bottom)) '
                          f'(uuid "{self.uid("text")}"))\n')

    def rectangle(self, x0, y0, x1, y1):
        self.items.append(f'\t(rectangle (start {F(x0)} {F(y0)}) (end {F(x1)} {F(y1)}) '
                          f'(stroke (width 0.2) (type dash)) (fill (type none)) (uuid "{self.uid("rect")}"))\n')

    def render(self):
        libs = "".join(self.lib.values())
        libs = "\n".join("\t\t" + l if l.strip() else l for l in libs.splitlines())
        return f'''(kicad_sch
\t(version 20250114)
\t(generator "eeschema")
\t(generator_version "9.0")
\t(uuid "{ROOT}")
\t(paper "A3")
\t(title_block
\t\t(title "Assistant vocal : carte mère (ESP32-S3 Super Mini)")
\t\t(date "2026-12-10")
\t\t(rev "B")
\t\t(comment 1 "Volume interieur 95 x 55 x 21 mm ; carte 63 x 53 mm ; HP au fond")
\t\t(comment 2 "Brochage = firmware/include/pins_esp32_s3_mini.h ; schéma de câblage = docs/wiring-esp32-s3.png")
\t\t(comment 3 "Généré par hardware/scripts/gen_schematic.py à partir de design.py")
\t)
\t(lib_symbols
{libs}
\t)
{"".join(self.items)}\t(sheet_instances (path "/" (page "1")))
\t(embedded_fonts no)
)
'''


def build():
    s = Sch()
    C = D.COMPONENTS
    A = lambda ref, libid=None, **kw: None

    # ------------------------------------------------------------------ ESP32
    ux, uy = 177.8, 114.3
    c = C["U1"]
    s.symbol(c["sym"], "U1", c["value"], c["fp"], ux, uy, 0, uid=c["uid"])
    for pin, net in c["pins"].items():
        s.connect("U1", pin, net)
    for n in ("1", "2", "5"):      # TX, RX, GPIO3 : libres volontairement
        s.connect("U1", n, None)
    s.text("ESP32-S3 Super Mini", 140, 91, 2.0, True)
    s.text("USB-C = alimentation 5 V et programmation", 140, 94, 1.5)
    s.text("GPIO 3, TX et RX libres (strapping / console)", 140, 137, 1.5)
    s.rectangle(134, 86, 224, 140)

    # ------------------------------------------------------------------ R503
    c = C["J1"]
    s.symbol(c["sym"], "J1", c["value"], c["fp"], 63.5, 71.12, 0, uid=c["uid"])
    for pin, net in c["pins"].items():
        s.connect("J1", pin, net)
    s.text("Capteur R503 : 3,3 V UNIQUEMENT", 38, 45, 2.0, True)
    s.text("TX et RX croises : jaune (TX capteur) -> GPIO1, marron (RX capteur) <- GPIO2", 38, 48.5, 1.5)
    s.text("Rouge et blanc (3,3VT) sur 3,3 V ; bleu WAKEUP : haut au repos, bas doigt pose", 38, 51.5, 1.5)
    s.rectangle(36, 41, 106, 90)

    # ------------------------------------------------------------------ micro
    c = C["U3"]
    s.symbol(c["sym"], "U3", c["value"], c["fp"], 63.5, 152.4, 0, uid=c["uid"])
    for pin, net in c["pins"].items():
        s.connect("U3", pin, net)
    s.text("Micro INMP441 : 3,3 V UNIQUEMENT", 38, 126, 2.0, True)
    s.text("L/R a GND (canal gauche) ; orifice acoustique face au couvercle", 38, 129.5, 1.5)
    s.rectangle(36, 122, 106, 182)

    # ------------------------------------------------------------------ ampli + HP
    c = C["U2"]
    s.symbol(c["sym"], "U2", c["value"], c["fp"], 266.7, 76.2, 0, uid=c["uid"])
    for pin, net in c["pins"].items():
        s.connect("U2", pin, net)
    s.connect("U2", "4", None)   # GAIN non connecte : 9 dB
    s.connect("U2", "5", None)   # SD non connecte : ampli actif, mode (G+D)/2
    s.text("Ampli MAX98357A : alimente en 5 V", 232, 46, 2.0, True)
    s.text("GAIN et SD en l'air : 9 dB, mode moyenne (G+D)/2", 232, 49.5, 1.5)
    s.text("Sortie pontee : jamais de borne du HP a la masse", 232, 52.5, 1.5)
    s.text("HP hors carte, pose au fond : fils soudes sur le bornier + / - du module", 232, 55.5, 1.5)
    c = C["LS1"]
    s.symbol(c["sym"], "LS1", c["value"], c["fp"], 330.2, 76.2, 0, uid=c["uid"], on_board=False)
    for pin in ("1", "2"):
        s.connect("LS1", pin, None)   # pas de liaison sur la carte : fils soudes sur le bornier + / - de U2
    s.rectangle(228, 42, 350, 106)

    # ------------------------------------------------------------------ découplage
    c = C["C1"]
    s.symbol(c["sym"], "C1", c["value"], c["fp"], 266.7, 134.62, 0, uid=c["uid"])
    c = C["C2"]
    s.symbol(c["sym"], "C2", c["value"], c["fp"], 287.02, 134.62, 0, uid=c["uid"])
    for ref in ("C1", "C2"):
        s.connect(ref, "1", "+5V", 3.81)
        s.connect(ref, "2", "GND", 3.81)
    s.text("Decouplage de l'ampli (a moins de 3 cm de VIN)", 232, 119, 2.0, True)
    s.text("C1 : 470 uF / 16 V, bande = moins ; C2 : 100 nF X7R", 232, 122.5, 1.5)
    s.rectangle(228, 114, 350, 148)

    # ------------------------------------------------------------------ interface
    s.text("Interface : bouton PTT, LED d'etat, LED de demonstration", 232, 158, 2.0, True)
    for k, (r, d, y) in enumerate((("R1", "D1", 177.8), ("R2", "D2", 203.2))):
        c = C[r]
        s.symbol(c["sym"], r, c["value"], c["fp"], 254, y, 90, uid=c["uid"])
        s.connect(r, "1", c["pins"]["1"])
        s.connect(r, "2", c["pins"]["2"])
        c = C[d]
        s.symbol(c["sym"], d, c["value"], c["fp"], 292.1, y, 0, uid=c["uid"])
        s.connect(d, "1", c["pins"]["1"])
        s.connect(d, "2", c["pins"]["2"])
    c = C["SW1"]
    s.symbol(c["sym"], "SW1", c["value"], c["fp"], 330.2, 177.8, 0, uid=c["uid"])
    s.connect("SW1", "1", c["pins"]["1"])
    s.connect("SW1", "2", c["pins"]["2"])
    s.text("PTT : pull-up interne du GPIO 10", 312, 166, 1.5)
    s.rectangle(228, 154, 350, 214)

    # ------------------------------------------------------------------ trous de fixation
    for i in range(1, 5):
        c = C[f"H{i}"]
        s.symbol(c["sym"], f"H{i}", c["value"], c["fp"], 90 + i * 22, 250, 0, uid=c["uid"], in_bom=False)
    s.text("Trous de fixation M2 aux quatre coins de la carte", 90, 244, 1.5)

    # PWR_FLAG sur la masse (aucune broche « sortie d'alimentation » n'est reliée à GND)
    s.symbol("power:PWR_FLAG", "#FLG01", "PWR_FLAG", "", 139.7, 233.68, 0, hide_ref=True)
    s.power("GND", 139.7, 241.3)
    s.wire((139.7, 233.68), (139.7, 241.3))
    s.text("Masse commune obligatoire. UNE seule broche 3V3, GND et 5V sur la carte ESP32.", 38, 228, 1.8)
    s.text("Cable hors tension (USB debranche). Alimentation 5 V / 2 A.", 38, 231.5, 1.5)
    return s


def main():
    s = build()
    with open(OUT, "w") as fh:
        fh.write(s.render())
    print("écrit", os.path.abspath(OUT))


if __name__ == "__main__":
    main()
