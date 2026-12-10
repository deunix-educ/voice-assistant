"""Figures de l'étude (docs/pcb-implantation.svg, docs/pcb-coupe.svg), tracées à partir de design.py et de la carte."""
import math
import os

import pcbnew

import design as D

DOCS = os.path.join(os.path.dirname(__file__), "..", "..", "docs")
PCB = os.path.join(os.path.dirname(__file__), "..", "voice-assistant.kicad_pcb")
S = 9.0   # px par mm
MM = pcbnew.ToMM

# hauteurs (mm au-dessus du fond intérieur du boîtier)
Z_STANDOFF = 1.5
Z_PCB_TOP = Z_STANDOFF + D.BOARD_T                 # 3,1
Z_LID = D.VOLUME[2]                                # 21 : face intérieure du couvercle
HEADER = 2.5                                       # barrette mâle au pas 2,54 (corps plastique)
LID_T = 2.0
FP_REAR = Z_LID + LID_T - D.FP_H_BEHIND            # arrière du capteur (collerette posée sur le couvercle)

PARTS = {   # nom: (x0, x1, z0, z1, couleur)
    "ESP32-S3": (D.ESP_AT[0], D.ESP_AT[0] + D.ESP_W, Z_PCB_TOP + HEADER, Z_PCB_TOP + HEADER + 1.2 + D.ESP_USB_H, "#2f6fb0"),
    "MAX98357A": (D.AMP_P1[0] - D.AMP_PIN_EDGE, D.AMP_P1[0] - D.AMP_PIN_EDGE + D.AMP_L, Z_PCB_TOP + HEADER,
                  Z_PCB_TOP + HEADER + 1.6 + 1.0, "#2f9b6a"),
    "INMP441": (D.MIC_AT[0] - D.MIC_D / 2, D.MIC_AT[0] + D.MIC_D / 2, Z_PCB_TOP + HEADER, Z_PCB_TOP + HEADER + 1.6 + 1.0,
                "#8a5fb5"),
    "C1": (D.PLACE["C1"][0] - 2.25, D.PLACE["C1"][0] - 2.25 + D.CP_D, Z_PCB_TOP, Z_PCB_TOP + D.CP_H, "#c28a2c"),
    "SW1": (D.PLACE["SW1"][0] - 1.0, D.PLACE["SW1"][0] + 7.5, Z_PCB_TOP, Z_PCB_TOP + D.SW_H, "#777"),
    "LED": (D.PLACE["D1"][0] - 1.2, D.PLACE["D1"][0] + 3.7, Z_PCB_TOP, Z_PCB_TOP + D.LED_H + 1.0, "#c0392b"),
    "HP": (D.SPK_BOX[0], D.SPK_BOX[2], 0.0, D.SPK_H, "#555"),
}


def top_view():
    b = pcbnew.LoadBoard(PCB)
    ox, oy = 3.0, 3.0
    W, H = (D.VOLUME[0] + 2 * ox) * S, (D.VOLUME[1] + 2 * oy) * S + 120
    X = lambda x: (x + 1.0 + ox) * S     # la carte est centrée dans le volume (1 mm de jeu)
    Y = lambda y: (y + 1.0 + oy) * S
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:.0f}" height="{H:.0f}" viewBox="0 0 {W:.0f} {H:.0f}" '
         f'font-family="DejaVu Sans, sans-serif">',
         '<rect width="100%" height="100%" fill="#fbfbf8"/>',
         f'<text x="{X(-1)}" y="22" font-size="17" font-weight="bold" fill="#1b1b1b">'
         f'Implantation : carte {D.BOARD_W:.0f} × {D.BOARD_H:.0f} mm dans le volume {D.VOLUME[0]:.0f} × {D.VOLUME[1]:.0f} mm (vue de dessus, couvercle ôté)</text>',
         f'<rect x="{X(-1)}" y="{Y(-1)}" width="{D.VOLUME[0] * S}" height="{D.VOLUME[1] * S}" fill="none" stroke="#888" stroke-width="1.5" '
         f'stroke-dasharray="7 4"/>',
         f'<rect x="{X(0)}" y="{Y(0)}" width="{D.BOARD_W * S}" height="{D.BOARD_H * S}" rx="{D.CORNER_R * S}" fill="#1f5a3a" '
         f'stroke="#0d2e1d" stroke-width="2"/>']
    # zones : capteur (cylindre sous la collerette) et haut-parleur
    cx, cy = D.SENSOR_C
    o.append(f'<circle cx="{X(cx)}" cy="{Y(cy)}" r="{D.FP_NUT_AF / 2 * S}" fill="none" stroke="#e8c14a" stroke-width="1.5" '
             f'stroke-dasharray="3 3"/>')
    o.append(f'<circle cx="{X(cx)}" cy="{Y(cy)}" r="{D.FP_THREAD_D / 2 * S}" fill="#e8c14a" fill-opacity="0.18" '
             f'stroke="#e8c14a" stroke-width="2"/>')
    x0, y0, x1, y1 = D.SPK_BOX
    o.append(f'<rect x="{X(x0)}" y="{Y(y0)}" width="{(x1 - x0) * S}" height="{(y1 - y0) * S}" fill="#cfcfcf" fill-opacity="0.25" '
             f'stroke="#d8d8d8" stroke-width="2" stroke-dasharray="6 3"/>')
    o.append(f'<circle cx="{X((x0 + x1) / 2)}" cy="{Y((y0 + y1) / 2)}" r="{11.5 * S}" fill="#444" fill-opacity="0.55" stroke="#ddd"/>')
    # modules
    def rect(x0, y0, x1, y1, col, dash=""):
        o.append(f'<rect x="{X(x0)}" y="{Y(y0)}" width="{(x1 - x0) * S}" height="{(y1 - y0) * S}" fill="{col}" fill-opacity="0.22" '
                 f'stroke="{col}" stroke-width="2" {dash}/>')
    rect(D.ESP_AT[0], D.ESP_AT[1], D.ESP_AT[0] + D.ESP_W, D.ESP_AT[1] + D.ESP_L, "#6fb1ff")
    ux = D.ESP_AT[0] + (D.ESP_W - D.ESP_USB_W) / 2
    rect(ux, D.ESP_AT[1], ux + D.ESP_USB_W, D.ESP_AT[1] + 7.3, "#bbb")
    ax0 = D.AMP_P1[0] - D.AMP_PIN_EDGE
    rect(ax0, D.AMP_P1[1] - D.AMP_PIN_X0, ax0 + D.AMP_L, D.AMP_P1[1] - D.AMP_PIN_X0 + D.AMP_W, "#5fd39b")
    mx, my = D.MIC_AT
    o.append(f'<circle cx="{X(mx)}" cy="{Y(my)}" r="{D.MIC_D / 2 * S}" fill="#b58cf0" fill-opacity="0.22" stroke="#b58cf0" '
             f'stroke-width="2"/>')
    o.append(f'<circle cx="{X(mx)}" cy="{Y(my)}" r="{0.9 * S}" fill="#111" stroke="#fff" stroke-width="1"/>')
    # cuivre : pistes puis pastilles
    for t in b.GetTracks():
        if t.GetClass() == "PCB_VIA":
            p = t.GetPosition()
            o.append(f'<circle cx="{X(MM(p.x))}" cy="{Y(MM(p.y))}" r="{0.4 * S}" fill="#ddd" stroke="#222" stroke-width="0.6"/>')
            continue
        a, e = t.GetStart(), t.GetEnd()
        col = "#ff6b5e" if t.GetLayer() == pcbnew.F_Cu else "#59a6ff"
        o.append(f'<line x1="{X(MM(a.x))}" y1="{Y(MM(a.y))}" x2="{X(MM(e.x))}" y2="{Y(MM(e.y))}" stroke="{col}" '
                 f'stroke-width="{MM(t.GetWidth()) * S:.1f}" stroke-linecap="round"/>')
    for fp in b.GetFootprints():
        for p in fp.Pads():
            q = p.GetPosition()
            if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                o.append(f'<circle cx="{X(MM(q.x))}" cy="{Y(MM(q.y))}" r="{MM(p.GetDrillSize().x) / 2 * S}" fill="#fbfbf8" '
                         f'stroke="#aaa"/>')
                continue
            bb = p.GetBoundingBox()
            w, h = MM(bb.GetWidth()), MM(bb.GetHeight())
            if p.GetShape() == pcbnew.PAD_SHAPE_CIRCLE:
                o.append(f'<circle cx="{X(MM(q.x))}" cy="{Y(MM(q.y))}" r="{w / 2 * S}" fill="#d9b44a"/>')
            else:
                o.append(f'<rect x="{X(MM(q.x) - w / 2)}" y="{Y(MM(q.y) - h / 2)}" width="{w * S}" height="{h * S}" fill="#d9b44a"/>')
            if p.GetDrillSize().x:
                o.append(f'<circle cx="{X(MM(q.x))}" cy="{Y(MM(q.y))}" r="{MM(p.GetDrillSize().x) / 2 * S}" fill="#1f5a3a"/>')
    # étiquettes
    def lab(x, y, s, col="#fff", size=12, anchor="middle", bold=False):
        o.append(f'<text x="{X(x)}" y="{Y(y)}" fill="{col}" font-size="{size}" text-anchor="{anchor}" '
                 f'{"font-weight=\"bold\"" if bold else ""}>{s}</text>')
    lab(cx, cy + 4.0, "R503", "#ffe08a", 15, bold=True)
    lab(cx, cy + 6.0, "Ø25 (M25), arrière à z = %.0f mm" % FP_REAR, "#ffe08a", 11)
    lab(cx, cy + 8.0, "collerette Ø28 au-dessus du couvercle", "#ffe08a", 10)
    lab(D.ESP_AT[0] + D.ESP_W / 2, 15.0, "ESP32-S3", "#cfe5ff", 12, bold=True)
    lab(D.ESP_AT[0] + D.ESP_W / 2, 16.6, "Super Mini", "#cfe5ff", 11)
    lab(D.ESP_AT[0] + D.ESP_W / 2, 4.0, "USB-C", "#222", 11)
    lab(D.AMP_P1[0] + 9, 6.5, "MAX98357A", "#bff3d9", 12, bold=True)
    lab(mx, my - 8.3, "INMP441 (orifice vers le haut)", "#e0ccff", 11)
    lab((x0 + x1) / 2, y1 - 1.6, "HP 27×30×15 posé au fond", "#333", 11)
    lab(D.PLACE["C1"][0] + 3, D.PLACE["C1"][1] + 2.2, "C1", "#ffe", 11)
    lab(D.PLACE["SW1"][0] + 3.25, D.PLACE["SW1"][1] + 4.7, "PTT", "#eee", 11)
    lab(D.PLACE["D1"][0], D.PLACE["D1"][1] - 2.0, "D1", "#eee", 10)
    lab(D.PLACE["D2"][0], D.PLACE["D2"][1] - 2.0, "D2", "#eee", 10)
    # légende
    ly = Y(D.VOLUME[1]) + 22
    items = [("#ff6b5e", "piste face avant"), ("#59a6ff", "piste face arrière"), ("#e8c14a", "zone sous le R503 : pas de pièce haute"),
             ("#cfcfcf", "HP posé au fond (z 0 à 15)")]
    lx = X(-1)
    for col, txt in items:
        o.append(f'<rect x="{lx}" y="{ly - 10}" width="16" height="10" fill="{col}"/>')
        o.append(f'<text x="{lx + 22}" y="{ly}" font-size="12" fill="#333">{txt}</text>')
        lx += 22 + len(txt) * 6.4 + 22
    o.append(f'<text x="{X(-1)}" y="{ly + 22}" font-size="12" fill="#333">Plans de masse sur les deux faces non représentés. '
             f'Cotes en mm ; cotes des modules à vérifier au pied à coulisse (docs/PCB.md §2).</text>')
    o.append("</svg>")
    return "\n".join(o)


def section():
    ox = 6
    W = (D.VOLUME[0] + 2 * ox) * S
    Hh = (D.VOLUME[2] + 14) * S + 130
    top = 62
    X = lambda x: (x + 1 + ox) * S
    Z = lambda z: top + (D.VOLUME[2] + 4 - z) * S + 0
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:.0f}" height="{Hh:.0f}" viewBox="0 0 {W:.0f} {Hh:.0f}" '
         f'font-family="DejaVu Sans, sans-serif">', '<rect width="100%" height="100%" fill="#fbfbf8"/>',
         f'<text x="{X(-1)}" y="22" font-size="17" font-weight="bold" fill="#1b1b1b">'
         f'Bilan des hauteurs : vue de côté (projection sur la longueur, volume {D.VOLUME[0]:.0f} × {D.VOLUME[2]:.0f} mm)</text>']
    # enveloppe
    o.append(f'<rect x="{X(-1)}" y="{Z(Z_LID)}" width="{D.VOLUME[0] * S}" height="{Z_LID * S}" fill="none" stroke="#888" stroke-width="1.5" '
             f'stroke-dasharray="7 4"/>')
    o.append(f'<rect x="{X(-1)}" y="{Z(Z_LID + LID_T)}" width="{D.VOLUME[0] * S}" height="{LID_T * S}" fill="#d8d8d0" stroke="#999"/>')
    o.append(f'<rect x="{X(-1)}" y="{Z(0)}" width="{D.VOLUME[0] * S}" height="{2 * S}" fill="#d8d8d0" stroke="#999"/>')
    o.append(f'<text x="{X(30)}" y="{Z(Z_LID + LID_T) - 5}" font-size="11" fill="#666">couvercle (2 mm supposés)</text>')
    # carte
    o.append(f'<rect x="{X(0)}" y="{Z(Z_PCB_TOP)}" width="{D.BOARD_W * S}" height="{D.BOARD_T * S}" fill="#1f5a3a"/>')
    for hx in sorted({h[0] for h in D.HOLES}):
        o.append(f'<rect x="{X(hx - 2)}" y="{Z(Z_STANDOFF)}" width="{4 * S}" height="{Z_STANDOFF * S}" fill="#999"/>')
    # sensor
    cx = D.SENSOR_C[0]
    o.append(f'<rect x="{X(cx - D.FP_THREAD_D / 2)}" y="{Z(Z_LID + LID_T)}" width="{D.FP_THREAD_D * S}" '
             f'height="{(Z_LID + LID_T - FP_REAR) * S}" fill="#e8c14a" fill-opacity="0.55" stroke="#b8932a" stroke-width="2"/>')
    o.append(f'<rect x="{X(cx - D.FP_FLANGE_D / 2)}" y="{Z(Z_LID + LID_T + 4)}" width="{D.FP_FLANGE_D * S}" height="{4 * S}" '
             f'fill="#e8c14a" stroke="#b8932a" stroke-width="2"/>')
    o.append(f'<rect x="{X(cx - D.FP_NUT_AF / 2)}" y="{Z(Z_LID)}" width="{D.FP_NUT_AF * S}" height="{3 * S}" fill="#c9a43a" '
             f'fill-opacity="0.7" stroke="#b8932a"/>')
    shift = {"MAX98357A": -2, "LED": -16, "SW1": -2, "INMP441": 18}
    for name, (x0, x1, z0, z1, col) in PARTS.items():
        o.append(f'<rect x="{X(x0)}" y="{Z(z1)}" width="{(x1 - x0) * S}" height="{(z1 - z0) * S}" fill="{col}" fill-opacity="0.75" '
                 f'stroke="{col}" stroke-width="1.5"/>')
        if name == "SW1":
            continue
        o.append(f'<text x="{X((x0 + x1) / 2)}" y="{Z(z1) - 4 + shift.get(name, 0)}" font-size="11" fill="#222" '
                 f'text-anchor="middle">{name}</text>')
    # cotes
    def dim(x, z0, z1, txt, dx=0):
        o.append(f'<line x1="{X(x)}" y1="{Z(z0)}" x2="{X(x)}" y2="{Z(z1)}" stroke="#c0392b" stroke-width="1.2"/>')
        o.append(f'<text x="{X(x) + 4 + dx}" y="{(Z(z0) + Z(z1)) / 2 + 4}" font-size="11" fill="#c0392b">{txt}</text>')
    dim(cx + 1, FP_REAR, Z_PCB_TOP, "%.1f mm libres sous le R503" % (FP_REAR - Z_PCB_TOP))
    dim((D.SPK_BOX[0] + D.SPK_BOX[2]) / 2, D.SPK_H, Z_LID, "%.1f mm au-dessus du HP" % (Z_LID - D.SPK_H))
    dim(D.PLACE["C1"][0] + 3, Z_PCB_TOP + D.CP_H, Z_LID, "%.1f mm" % (Z_LID - Z_PCB_TOP - D.CP_H))
    for k, line in enumerate((
            f"z = 0 : fond intérieur. Carte sur plots de {Z_STANDOFF} mm (dessus à z = {Z_PCB_TOP:.1f}). "
            f"Modules sur barrettes mâles de {HEADER} mm.",
            f"Sur supports femelles (8,5 mm), le plus haut reste l'ESP32-S3 à z ≈ {Z_PCB_TOP + 8.5 + 1.2 + D.ESP_USB_H:.1f} mm.",
            f"R503 : hauteur totale 19 mm dont 15 mm derrière la collerette ; arrière à z = {FP_REAR:.0f} mm si le couvercle fait 2 mm.")):
        o.append(f'<text x="{X(-1)}" y="{Z(0) + 44 + 18 * k}" font-size="12" fill="#333">{line}</text>')
    o.append("</svg>")
    return "\n".join(o)


def main():
    for name, svg in (("pcb-implantation", top_view()), ("pcb-coupe", section())):
        p = os.path.join(DOCS, name + ".svg")
        open(p, "w").write(svg)
        png = os.path.join(DOCS, name + ".png")
        try:
            import cairosvg
            cairosvg.svg2png(url=p, write_to=png, scale=1.6, background_color="white")
        except ImportError:   # repli : ImageMagick rend mal les traits épais, mieux vaut installer cairosvg
            os.system(f'convert -density 130 -background white "{p}" -alpha remove "{png}" 2>/dev/null')
        print("écrit", os.path.abspath(p))


if __name__ == "__main__":
    main()
