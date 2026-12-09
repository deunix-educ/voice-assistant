"""Génère docs/pcb-echelle-1.pdf : la carte à l'échelle 1:1, pour contrôler l'enfichage des modules sur papier.

Face avant en noir et blanc (pastilles, pistes, perçages réels, sérigraphie, contour, cercles du R503, zone du haut-parleur),
sans les plans de masse : en noir et blanc ils noirciraient la page et masqueraient les pastilles. La carte est décalée de
10 mm du bord de la feuille (marge non imprimable) et une règle de 50 mm sert à vérifier l'échelle à l'impression.

Le PDF est produit à partir d'une copie temporaire de la carte : voice-assistant.kicad_pcb n'est pas modifié.
Il faut `pcbnew` (livré avec KiCad) et `kicad-cli`. Usage : python3 gen_pdf.py [fichier.pdf]
"""
import os
import subprocess
import sys
import tempfile

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.join(HERE, "..", "voice-assistant.kicad_pcb")
OUT = os.path.join(HERE, "..", "..", "docs", "pcb-echelle-1.pdf")
LAYERS = "F.Cu,F.SilkS,Dwgs.User,Edge.Cuts"
MARGIN = 10.0                      # mm entre la carte et le coin de la feuille
RULER_Y, RULER_LEN = 70.0, 50.0    # règle de contrôle sous la carte (mm)

MM = pcbnew.FromMM
P = lambda x, y: pcbnew.VECTOR2I(MM(x), MM(y))


def main(out):
    board = pcbnew.LoadBoard(PCB)
    for z in list(board.Zones()):
        board.Remove(z)
    board.Move(P(MARGIN, MARGIN))

    def seg(a, b):
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetLayer(pcbnew.Dwgs_User)
        s.SetWidth(MM(0.2))
        s.SetStart(P(*a))
        s.SetEnd(P(*b))
        board.Add(s)

    seg((MARGIN, RULER_Y), (MARGIN + RULER_LEN, RULER_Y))
    for i in range(int(RULER_LEN // 10) + 1):                 # un trait tous les 10 mm
        x = MARGIN + 10 * i
        seg((x, RULER_Y - 1), (x, RULER_Y + 1))
    t = pcbnew.PCB_TEXT(board)
    t.SetText("Regle 50 mm : verifier a la regle, imprimer a 100 % (sans 'ajuster a la page')")
    t.SetPosition(P(MARGIN, RULER_Y + 4))
    t.SetLayer(pcbnew.Dwgs_User)
    t.SetTextSize(pcbnew.VECTOR2I(MM(1.5), MM(1.5)))
    t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT)
    board.Add(t)

    with tempfile.TemporaryDirectory() as tmp:
        copy = os.path.join(tmp, "voice-assistant.kicad_pcb")
        board.Save(copy)
        subprocess.run(["kicad-cli", "pcb", "export", "pdf", "--layers", LAYERS, "--mode-single", "--black-and-white",
                        "--drill-shape-opt", "2", "--exclude-value", "-o", out, copy], check=True)
    print("écrit", os.path.normpath(out))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else OUT)
