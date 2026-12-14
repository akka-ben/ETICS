"""Mascotte du chatbot ETICS : un inspecteur en pixel art (dessin original), avec chapeau, imperméable et loupe.

svg()      -> le dessin en SVG (les yeux clignent, la loupe brille)
data_uri() -> le même dessin, utilisable comme image de fond en CSS
"""
import base64

PIXEL = 6  # taille d'un pixel à l'écran

# Chaque lettre est un pixel. « . » = transparent.
GRILLE = [
    "......KKKKKKKK..........",
    ".....KHHHHHHHHK.........",
    ".....KHHHHHHHHK.........",
    ".....KRRRRRRRRK.........",
    "..KKKKHHHHHHHHKKKK......",
    ".KHHHHHHHHHHHHHHHHK.....",
    "..KKKKKKKKKKKKKKKK......",
    "....KSSSSSSSSSSK........",
    "....KSSSSSSSSSSK..KKK...",
    "....KSSSSSSSSSSK.KLLLK..",
    "....KsSSSSSSSSsKKLWLLLK.",
    "....KSShhhhhhSSKKLLLLLK.",
    "....KKSSSSSSSSKKKLLLLLK.",
    "...KCCKKSRRSKKCCKKLLLK..",
    "..KCCCCCKRRKCCCCCKKKK...",
    ".KCCCCCCKRRKCCCCCCKBK...",
    ".KCCcCCCCKKCCCCcCKBK....",
    ".KCCcCCCCBCCCCCcKSK.....",
    ".KCCcBBBBBBBBBBcCKK.....",
    ".KCCcCCCCBCCCCCcCCK.....",
    ".KCCcCCCCCCCCCCcCCK.....",
    "..KCCCCCCKKCCCCCCK......",
    "..KKKKKKK..KKKKKKK......",
    "...KDDDK....KDDDK.......",
]

COULEURS = {
    "K": "#14213D",  # contour
    "H": "#7A5230",  # chapeau
    "R": "#C8102E",  # ruban du chapeau et cravate
    "S": "#F4C9A0",  # peau
    "s": "#E3A982",  # joues
    "h": "#5B3A1E",  # moustache
    "C": "#D6B06F",  # imperméable
    "c": "#B38B4A",  # plis de l'imperméable
    "B": "#5A3E1B",  # ceinture et manche de la loupe
    "D": "#2B2B2B",  # chaussures
    "L": "#9FE3FF",  # verre de la loupe
    "W": "#FFFFFF",  # reflet
}

YEUX = [(8, 6), (8, 7), (8, 11), (8, 12), (9, 6), (9, 11)]  # (ligne, colonne)


def svg(taille=PIXEL):
    h, w = len(GRILLE), len(GRILLE[0])
    rects = []
    for y, ligne in enumerate(GRILLE):
        for x, p in enumerate(ligne):
            if p in COULEURS:
                classe = ' class="reflet"' if p == "W" else ""
                rects.append(f'<rect x="{x}" y="{y}" width="1.02" height="1.02" fill="{COULEURS[p]}"{classe}/>')
    yeux = "".join(f'<rect class="oeil" x="{x}" y="{y}" width="1.02" height="1.02" fill="{COULEURS["K"]}"/>'
                   for y, x in YEUX)
    style = ("<style>.oeil{animation:cligne 4.5s infinite}"
             "@keyframes cligne{0%,90%,100%{opacity:1}92%,96%{opacity:0}}"
             ".reflet{animation:brille 2.2s ease-in-out infinite}"
             "@keyframes brille{0%,100%{opacity:1}50%{opacity:.25}}</style>")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w * taille}" height="{h * taille}" '
            f'shape-rendering="crispEdges" role="img" aria-label="Inspecteur ETICS">{style}{"".join(rects)}{yeux}</svg>')


def data_uri(taille=PIXEL):
    return "data:image/svg+xml;base64," + base64.b64encode(svg(taille).encode()).decode()


if __name__ == "__main__":  # aperçu : python scripts/mascotte.py > mascotte.svg
    print(svg())
