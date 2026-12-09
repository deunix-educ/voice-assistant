"""Génère hardware/voice-assistant.kicad_pcb : contour, empreintes placées, routage 2 couches, plans de masse.

Le routage est fait par un routeur A* maison (grille de 0,1 mm, 2 couches, vias) : aucun outil externe. La carte produite
est un point de départ vérifiable (DRC de KiCad), pas un produit fini : l'utilisateur peut la reprendre dans KiCad.
"""
import heapq
import json
import math
import os
import sys

import numpy as np
import pcbnew

import design as D

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "voice-assistant.kicad_pcb")
LIBS = {"voice_assistant": os.path.join(HERE, "..", "lib", "voice_assistant.pretty")}
STD = "/usr/share/kicad/footprints/%s.pretty"
MM = pcbnew.FromMM
V = lambda x, y: pcbnew.VECTOR2I(MM(x), MM(y))
CLEAR = 0.2          # isolement cuivre-cuivre
EDGE = 0.35          # cuivre - bord de carte
VIA_D, VIA_DRILL = 0.8, 0.4
WIDTH = {"+5V": 0.8, "+3V3": 0.5}
DEFAULT_W = 0.25
SILK_W = 0.15        # trait de sérigraphie minimal
HOLE_GAP = 0.35      # bord à bord minimal entre deux trous (Aisler : 0,3 mm), pris avec une marge
G = 0.1              # pas de la grille de routage
GW, GH = int(round(D.BOARD_W / G)) + 1, int(round(D.BOARD_H / G)) + 1


REF_HIDE = {"SW1", "LS1", "H1", "H2", "H3", "H4", "U1", "C2", "D1", "D2"}   # U1 : sa référence tombait hors de la carte ; C2 : chevauchait D1
REF_AT = {}


def load_fp(libid):
    lib, name = libid.split(":")
    path = LIBS.get(lib) or STD % lib
    fp = pcbnew.FootprintLoad(path, name)
    assert fp is not None, libid
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    return fp


# ------------------------------------------------------------------------------------------------ cuivre
class Item:
    """Objet de cuivre pour le routeur : cercle, rectangle ou capsule, sur certaines couches, appartenant à un réseau."""
    def __init__(self, kind, net, layers, a, b=None, r=0.0):
        self.kind, self.net, self.layers, self.a, self.b, self.r = kind, net, layers, a, b, r


def stamp(arr, it, grow):
    """Marque dans arr (H x W) les cellules à moins de `grow` de l'objet."""
    if it.kind == "rect":
        (x0, y0), (x1, y1) = it.a, it.b
        i0, i1 = int(math.floor((x0 - grow) / G)), int(math.ceil((x1 + grow) / G))
        j0, j1 = int(math.floor((y0 - grow) / G)), int(math.ceil((y1 + grow) / G))
        # arrondi aux coins : distance au rectangle
        xs = np.arange(max(i0, 0), min(i1, GW - 1) + 1) * G
        ys = np.arange(max(j0, 0), min(j1, GH - 1) + 1) * G
        if xs.size == 0 or ys.size == 0:
            return
        dx = np.maximum(np.maximum(x0 - xs, xs - x1), 0)[None, :]
        dy = np.maximum(np.maximum(y0 - ys, ys - y1), 0)[:, None]
        m = dx * dx + dy * dy <= grow * grow + 1e-9
        arr[max(j0, 0):min(j1, GH - 1) + 1, max(i0, 0):min(i1, GW - 1) + 1] |= m
        return
    # cercle (b = a) ou capsule (segment a-b)
    ax, ay = it.a
    bx, by = it.b if it.b else it.a
    rr = it.r + grow
    i0, i1 = int(math.floor((min(ax, bx) - rr) / G)), int(math.ceil((max(ax, bx) + rr) / G))
    j0, j1 = int(math.floor((min(ay, by) - rr) / G)), int(math.ceil((max(ay, by) + rr) / G))
    i0, i1, j0, j1 = max(i0, 0), min(i1, GW - 1), max(j0, 0), min(j1, GH - 1)
    if i1 < i0 or j1 < j0:
        return
    xs = (np.arange(i0, i1 + 1) * G)[None, :]
    ys = (np.arange(j0, j1 + 1) * G)[:, None]
    vx, vy = bx - ax, by - ay
    L2 = vx * vx + vy * vy
    if L2 < 1e-12:
        d2 = (xs - ax) ** 2 + (ys - ay) ** 2
    else:
        t = np.clip(((xs - ax) * vx + (ys - ay) * vy) / L2, 0, 1)
        d2 = (xs - (ax + t * vx)) ** 2 + (ys - (ay + t * vy)) ** 2
    arr[j0:j1 + 1, i0:i1 + 1] |= d2 <= rr * rr + 1e-9


def inside_board_mask(margin):
    """Cellules dont le centre est au moins à `margin` du bord (rectangle à coins arrondis)."""
    xs = (np.arange(GW) * G)[None, :]
    ys = (np.arange(GH) * G)[:, None]
    r = D.CORNER_R
    cx = np.clip(xs, r, D.BOARD_W - r)
    cy = np.clip(ys, r, D.BOARD_H - r)
    d = r - np.sqrt((xs - cx) ** 2 + (ys - cy) ** 2)            # >0 : à l'intérieur, distance au bord (coins)
    dedge = np.minimum(np.minimum(xs, D.BOARD_W - xs), np.minimum(ys, D.BOARD_H - ys))
    corner = (np.abs(xs - cx) > 1e-9) | (np.abs(ys - cy) > 1e-9)
    dist = np.where(corner, d, dedge)
    return dist >= margin


class Router:
    def __init__(self):
        self.items = []
        self.tracks = []   # (net, layer, [(x,y)...], width)
        self.vias = []     # (net, x, y)
        self.inside = {}

    def add_item(self, it):
        self.items.append(it)

    def blocked(self, net, width):
        hw = width / 2
        key = round(hw, 3)
        if key not in self.inside:
            self.inside[key] = ~inside_board_mask(EDGE + hw)
        out = [self.inside[key].copy(), self.inside[key].copy()]
        for it in self.items:
            if it.net == net and net is not None:
                continue
            for l in it.layers:
                stamp(out[l], it, CLEAR + hw)
        return out

    def route(self, net, p, q, width, q_layers, p_layers):
        """A* de p à q (points en mm). Renvoie la liste de (couche, ix, iy)."""
        blk = self.blocked(net, width)
        # trous de via : un via bloque les deux couches ; on majore par le rayon du via
        vr = VIA_D / 2
        via_blk = [np.zeros((GH, GW), bool), np.zeros((GH, GW), bool)]
        for l in (0, 1):
            for it in self.items:
                if it.net == net and net is not None:
                    continue
                if l in it.layers:
                    stamp(via_blk[l], it, CLEAR + vr)
        viab = via_blk[0] | via_blk[1] | self.inside.setdefault(("via", round(vr, 3)), ~inside_board_mask(EDGE + vr))

        def cell(pt):
            return int(round(pt[0] / G)), int(round(pt[1] / G))

        def nearest_free(pt, layers):
            ci, cj = cell(pt)
            best = None
            for rad in range(0, 12):
                for dj in range(-rad, rad + 1):
                    for di in range(-rad, rad + 1):
                        if max(abs(di), abs(dj)) != rad:
                            continue
                        i, j = ci + di, cj + dj
                        if not (0 <= i < GW and 0 <= j < GH):
                            continue
                        for l in layers:
                            if not blk[l][j, i]:
                                d = (i * G - pt[0]) ** 2 + (j * G - pt[1]) ** 2
                                if best is None or d < best[0]:
                                    best = (d, l, i, j)
                if best:
                    return best[1:]
            return None

        starts = [s for l in p_layers for s in [nearest_free(p, [l])] if s]
        goals = {g for l in q_layers for g in [nearest_free(q, [l])] if g}
        if not starts or not goals:
            return None
        gx, gy = cell(q)

        def h(i, j):
            dx, dy = abs(i - gx), abs(j - gy)
            return (dx + dy) + (math.sqrt(2) - 2) * min(dx, dy)

        S2 = math.sqrt(2)
        nbr = [(1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0), (1, 1, S2), (-1, 1, S2), (1, -1, S2), (-1, -1, S2)]
        heap, g, came = [], {}, {}
        for (l, i, j) in starts:
            g[(l, i, j, -1)] = 0.0
            heapq.heappush(heap, (h(i, j), 0.0, l, i, j, -1))
        BEND, VIA = 0.6, 25.0
        end = None
        while heap:
            f, gc, l, i, j, d = heapq.heappop(heap)
            if g.get((l, i, j, d), 1e18) < gc - 1e-9:
                continue
            if (l, i, j) in goals:
                end = (l, i, j, d)
                break
            for nd, (di, dj, c) in enumerate(nbr):
                ni, nj = i + di, j + dj
                if not (0 <= ni < GW and 0 <= nj < GH) or blk[l][nj, ni]:
                    continue
                if di and dj and (blk[l][j, ni] or blk[l][nj, i]):
                    continue    # pas de coupe de coin
                ng = gc + c + (BEND if d not in (-1, nd) else 0.0)
                k = (l, ni, nj, nd)
                if ng < g.get(k, 1e18):
                    g[k] = ng
                    came[k] = (l, i, j, d)
                    heapq.heappush(heap, (ng + h(ni, nj), ng, l, ni, nj, nd))
            # via
            ol = 1 - l
            if not viab[j, i] and not blk[ol][j, i]:
                k = (ol, i, j, -1)
                ng = gc + VIA
                if ng < g.get(k, 1e18):
                    g[k] = ng
                    came[k] = (l, i, j, d)
                    heapq.heappush(heap, (ng + h(i, j), ng, ol, i, j, -1))
        if end is None:
            return None
        path = [end]
        while path[-1] in came:
            path.append(came[path[-1]])
        path.reverse()
        return [(l, i, j) for (l, i, j, d) in path]

    def commit(self, net, p, q, path, width):
        """Transforme le chemin en pistes + vias, les ajoute comme obstacles."""
        pts = [(l, i * G, j * G) for (l, i, j) in path]
        # dédoublonne ; coupe aux changements de couche
        segs, cur = [], [pts[0]]
        for a in pts[1:]:
            if a[0] != cur[-1][0]:
                segs.append(cur)
                self.vias.append((net, cur[-1][1], cur[-1][2]))
                self.add_item(Item("circle", net, (0, 1), (cur[-1][1], cur[-1][2]), None, VIA_D / 2))
                cur = [a]
            else:
                cur.append(a)
        segs.append(cur)
        for k, sg in enumerate(segs):
            layer = sg[0][0]
            poly = [(x, y) for (_, x, y) in sg]
            if k == 0:
                poly.insert(0, p)
            if k == len(segs) - 1:
                poly.append(q)
            # simplifie les points alignés
            out = [poly[0]]
            for a, b in zip(poly[1:], poly[2:] + [None]):
                if b is None:
                    out.append(a)
                    break
                v1 = (a[0] - out[-1][0], a[1] - out[-1][1])
                v2 = (b[0] - a[0], b[1] - a[1])
                if abs(v1[0] * v2[1] - v1[1] * v2[0]) > 1e-6:
                    out.append(a)
            out = [o for n, o in enumerate(out) if n == 0 or math.dist(o, out[n - 1]) > 1e-6]
            if len(out) < 2:
                continue
            self.tracks.append((net, layer, out, width))
            for a, b in zip(out, out[1:]):
                self.add_item(Item("seg", net, (layer,), a, b, width / 2))


PRO = os.path.join(HERE, "..", "voice-assistant.kicad_pro")


def fix_project_rules():
    """L'enregistrement de la carte réécrit le .kicad_pro avec les règles par défaut de KiCad : on remet celles du projet
    (espacement de perçages 0,3 mm, texte de sérigraphie 0,15 mm, les deux en erreur ; minimums d'Aisler)."""
    with open(PRO, encoding="utf-8") as f:
        pro = json.load(f)
    bs = pro["board"]["design_settings"]
    bs["rules"]["min_hole_to_hole"] = 0.3
    bs["rules"]["min_text_thickness"] = 0.15
    bs["rule_severities"]["hole_to_hole"] = "error"
    bs["rule_severities"]["text_thickness"] = "error"
    with open(PRO, "w", encoding="utf-8") as f:
        json.dump(pro, f, indent=2, ensure_ascii=False)
        f.write("\n")


# ------------------------------------------------------------------------------------------------ carte
def build():
    board = pcbnew.CreateEmptyBoard()
    nets = {}

    def net(name):
        if name not in nets:
            # les étiquettes locales du schéma donnent des réseaux préfixés par le chemin de la feuille : « /NOM »
            n = pcbnew.NETINFO_ITEM(board, name if name in ("GND", "+5V", "+3V3") else "/" + name)
            board.Add(n)
            nets[name] = n
        return nets[name]

    for n in D.NETS:
        net(n)

    router = Router()
    pads_by_net = {}

    for ref, c in D.COMPONENTS.items():
        fp = load_fp(c["fp"])
        x, y, ang = D.PLACE[ref]
        fp.SetReference(ref)
        fp.SetValue(c["value"])
        fp.SetPosition(V(x, y))
        fp.SetOrientationDegrees(ang)
        fp.SetPath(pcbnew.KIID_PATH("/" + c["uid"]))
        fp.Value().SetVisible(False)
        if ref in REF_HIDE:
            fp.Reference().SetVisible(False)
        elif ref in REF_AT:
            fp.Reference().SetPosition(V(*REF_AT[ref]))
        for g in fp.GraphicalItems():          # sérigraphie : traits et textes d'au moins 0,15 mm (minimum d'Aisler)
            if g.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS):
                if g.GetClass() == "PCB_TEXT":
                    g.SetTextThickness(max(g.GetTextThickness(), MM(SILK_W)))
                else:
                    g.SetWidth(max(g.GetWidth(), MM(SILK_W)))
        fp.Reference().SetTextThickness(max(fp.Reference().GetTextThickness(), MM(SILK_W)))
        board.Add(fp)
        for pad in fp.Pads():
            num = pad.GetNumber()
            nm = c["pins"].get(num)
            if nm:
                pad.SetNet(net(nm))
            elif (ref, num) in D.NC:
                n = pcbnew.NETINFO_ITEM(board, D.NC[(ref, num)])
                board.Add(n)
                pad.SetNet(n)
            pos = pad.GetPosition()
            px, py = pcbnew.ToMM(pos.x), pcbnew.ToMM(pos.y)
            sz = pad.GetSize()
            bb = pad.GetBoundingBox()
            x0, y0, x1, y1 = (pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetTop()), pcbnew.ToMM(bb.GetRight()),
                              pcbnew.ToMM(bb.GetBottom()))
            tht = pad.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH)
            layers = (0, 1) if tht else (0,)
            shape = pad.GetShape()
            if shape == pcbnew.PAD_SHAPE_CIRCLE:
                it = Item("circle", nm, layers, (px, py), None, pcbnew.ToMM(sz.x) / 2)
            else:
                it = Item("rect", nm, layers, (x0, y0), (x1, y1))
            if pad.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                it = Item("circle", None, (0, 1), (px, py), None, pcbnew.ToMM(pad.GetDrillSize().x) / 2 + 0.05)
            router.add_item(it)
            if nm:
                pads_by_net.setdefault(nm, []).append((ref, num, (px, py), layers))

    # --- contour (rectangle à coins arrondis)
    W, H, r = D.BOARD_W, D.BOARD_H, D.CORNER_R

    def seg(a, b, layer=pcbnew.Edge_Cuts, w=0.05):
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(V(*a))
        s.SetEnd(V(*b))
        s.SetLayer(layer)
        s.SetWidth(MM(w))
        board.Add(s)

    def arc(center, start, end, layer=pcbnew.Edge_Cuts, w=0.05):
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_ARC)
        mx, my = (start[0] + end[0]) / 2 - center[0], (start[1] + end[1]) / 2 - center[1]
        n = math.hypot(mx, my)
        mid = (center[0] + mx / n * r, center[1] + my / n * r)
        s.SetArcGeometry(V(*start), V(*mid), V(*end))
        s.SetLayer(layer)
        s.SetWidth(MM(w))
        board.Add(s)

    seg((r, 0), (W - r, 0)); seg((W, r), (W, H - r)); seg((W - r, H), (r, H)); seg((0, H - r), (0, r))
    arc((W - r, r), (W - r, 0), (W, r)); arc((W - r, H - r), (W, H - r), (W - r, H)); arc((r, H - r), (r, H), (0, H - r)); arc((r, r), (0, r), (r, 0))

    # --- réseaux à router, du plus gros au plus fin
    order = ["+5V", "+3V3", "AMP_BCLK", "AMP_LRC", "AMP_DIN", "SPK_P", "SPK_N", "MIC_SCK", "MIC_WS", "MIC_SD",
             "FP_SENSOR_TX", "FP_SENSOR_RX", "FP_TOUCH", "PTT", "LED_STATUS", "LED_STATUS_A", "LED_DEMO",
             "LED_DEMO_A"]
    failed = []
    for name in order:
        pads = pads_by_net.get(name, [])
        if len(pads) < 2:
            continue
        w = WIDTH.get(name, DEFAULT_W)
        done = {0}
        todo = set(range(1, len(pads)))
        while todo:
            best = min(((math.dist(pads[a][2], pads[b][2]), a, b) for a in done for b in todo))
            _, a, b = best
            pa, pb = pads[a], pads[b]
            path = router.route(name, pa[2], pb[2], w, pb[3], pa[3])
            if path is None:
                failed.append((name, pa[:2], pb[:2]))
                todo.discard(b)
                done.add(b)
                continue
            router.commit(name, pa[2], pb[2], path, w)
            todo.discard(b)
            done.add(b)
    # --- écriture des pistes
    for name, layer, poly, w in router.tracks:
        for a, b in zip(poly, poly[1:]):
            t = pcbnew.PCB_TRACK(board)
            t.SetStart(V(*a)); t.SetEnd(V(*b)); t.SetWidth(MM(w))
            t.SetLayer(pcbnew.F_Cu if layer == 0 else pcbnew.B_Cu)
            t.SetNet(net(name))
            board.Add(t)
    for name, x, y in router.vias:
        v = pcbnew.PCB_VIA(board)
        v.SetViaType(pcbnew.VIATYPE_THROUGH)
        v.SetPosition(V(x, y))
        v.SetDrill(MM(VIA_DRILL))
        try:
            v.SetWidth(pcbnew.F_Cu, MM(VIA_D))
        except TypeError:
            v.SetWidth(MM(VIA_D))
        v.SetNet(net(name))
        board.Add(v)

    # --- vias de couture entre les deux plans de masse (grille de 8 mm, là où il y a de la place)
    blk = router.blocked("GND", VIA_D)
    inside = ~inside_board_mask(EDGE + VIA_D / 2)
    vb = [np.zeros((GH, GW), bool), np.zeros((GH, GW), bool)]
    for l in (0, 1):
        for it in router.items:
            if it.net != "GND" and l in it.layers:
                stamp(vb[l], it, CLEAR + VIA_D / 2 + 0.15)
    placed = []
    holes = [(pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y), pcbnew.ToMM(p.GetDrillSize().x))
             for f in board.GetFootprints() for p in f.Pads() if p.GetDrillSize().x > 0]
    holes += [(x, y, VIA_DRILL) for _, x, y in router.vias]
    for gy in np.arange(3.0, D.BOARD_H - 2.0, 4.0):
        for gx in np.arange(3.0, D.BOARD_W - 2.0, 4.0):
            for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
                i, j = int(round((gx + dx) / G)), int(round((gy + dy) / G))
                if inside[j, i] or vb[0][j, i] or vb[1][j, i]:
                    continue
                x, y = i * G, j * G
                if any(math.hypot(x - hx, y - hy) - (hd + VIA_DRILL) / 2 < HOLE_GAP for hx, hy, hd in holes):
                    continue                    # trop près d'un trou existant (espacement trou-trou)
                holes.append((x, y, VIA_DRILL))
                v = pcbnew.PCB_VIA(board)
                v.SetViaType(pcbnew.VIATYPE_THROUGH)
                v.SetPosition(V(x, y))
                v.SetDrill(MM(VIA_DRILL))
                try:
                    v.SetWidth(pcbnew.F_Cu, MM(VIA_D))
                except TypeError:
                    v.SetWidth(MM(VIA_D))
                v.SetNet(net("GND"))
                board.Add(v)
                router.add_item(Item("circle", "GND", (0, 1), (x, y), None, VIA_D / 2))
                stamp(vb[0], router.items[-1], CLEAR + VIA_D / 2)
                stamp(vb[1], router.items[-1], CLEAR + VIA_D / 2)
                break

    # --- plans de masse sur les deux faces
    gnd = net("GND")
    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
        z = pcbnew.ZONE(board)
        z.SetLayer(layer)
        z.SetNet(gnd)
        z.SetLocalClearance(MM(0.25))
        z.SetMinThickness(MM(0.25))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        z.SetThermalReliefGap(MM(0.3))
        z.SetThermalReliefSpokeWidth(MM(0.4))
        m = 0.3
        for (x, y) in ((m, m), (W - m, m), (W - m, H - m), (m, H - m)):
            z.AppendCorner(V(x, y), -1)
        board.Add(z)

    # --- annotations mécaniques (couche User.Drawings) et sérigraphie
    def circ(c, rad, layer=pcbnew.Dwgs_User):
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_CIRCLE)
        s.SetCenter(V(*c))
        s.SetEnd(V(c[0] + rad, c[1]))
        s.SetLayer(layer)
        s.SetWidth(MM(0.15))
        board.Add(s)

    def text(s_, x, y, layer=pcbnew.F_SilkS, size=1.0, ang=0):
        t = pcbnew.PCB_TEXT(board)
        t.SetText(s_)
        t.SetPosition(V(x, y))
        t.SetLayer(layer)
        t.SetTextSize(pcbnew.VECTOR2I(MM(size), MM(size)))
        t.SetTextThickness(MM(0.15))
        t.SetTextAngleDegrees(ang)
        board.Add(t)

    circ(D.SENSOR_C, D.FP_THREAD_D / 2)
    circ(D.SENSOR_C, D.FP_FLANGE_D / 2)
    x0, y0, x1, y1 = D.SPK_BOX
    for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        seg(a, b, pcbnew.Dwgs_User, 0.15)
    text("R503 (axe, filetage M25)", D.SENSOR_C[0], D.SENSOR_C[1] + 6, pcbnew.Dwgs_User, 1.0)
    text("HP 27x30x15 sous le couvercle", (x0 + x1) / 2, (y0 + y1) / 2, pcbnew.Dwgs_User, 1.0)
    text("ASSISTANT VOCAL  rev A", 70.0, 3.0, pcbnew.F_SilkS, 1.0)
    # fonctions des LED (référence + rôle) et du bouton ; le carré est la cathode (GND)
    text("D1 ETAT", 45.0, 29.8, pcbnew.F_SilkS, 0.8)
    text("D2 DEMO", 46.3, 40.8, pcbnew.F_SilkS, 0.8)
    text("PTT", 65.2, 40.05, pcbnew.F_SilkS, 1.0)

    board.Save(OUT)
    b2 = pcbnew.LoadBoard(OUT)          # remplissage des plans sur la carte rechargée (connectivité construite)
    b2.BuildConnectivity()
    pcbnew.ZONE_FILLER(b2).Fill(b2.Zones())
    b2.Save(OUT)
    fix_project_rules()
    return failed, router


if __name__ == "__main__":
    failed, router = build()
    print("pistes :", len(router.tracks), "vias :", len(router.vias))
    for f in failed:
        print("ÉCHEC", f)
    print("écrit", os.path.abspath(OUT))
    sys.exit(1 if failed else 0)
