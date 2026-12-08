"""Projet ETICS - maquette de la page 1 du rapport Power BI (apercu de ce qu'on doit obtenir), a partir du classeur.
Usage : ~/venvs/etics/bin/python powerbi/maquette_powerbi.py  ->  powerbi/maquette_powerbi.png"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import FancyBboxPatch, Rectangle

ICI = Path(__file__).resolve().parent
x = pd.read_excel(ICI / "ETICS_PowerBI.xlsx", sheet_name=None)
i, t, a = x["Interrogatoires"], x["Tactiques"], x["Annotation"]
NAVY, FOND = "#0A1A33", "#F3F5F9"
VC = {"Bon": "#15803D", "Mauvais": "#B45309", "Toxique": "#DC2626"}
GC = {1: "#64748B", 2: "#B45309", 3: "#DC2626"}
ORDRE = ["Bon", "Mauvais", "Toxique"]
plt.rcParams.update({"font.family": "Helvetica", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False})

fig = plt.figure(figsize=(16, 9), facecolor=FOND)
fig.text(0.02, 0.955, "ETICS · Vue d'ensemble", fontsize=22, fontweight="bold", color=NAVY)
fig.text(0.02, 0.925, "Maquette de la page 1 du rapport Power BI (données : ETICS_PowerBI.xlsx)", fontsize=11, color="#64748B")
fig.patches.append(Rectangle((0, 0.905), 1, 0.006, transform=fig.transFigure, color="#F5C400"))

# cartes
vp = ((a.resultat_llm == "Vrai positif").sum() / (a.llm == "Alerte").sum())
cartes = [("Interrogatoires", len(i), NAVY), ("Toxiques", (i.verdict_final == "Toxique").sum(), VC["Toxique"]),
          ("Tactiques repérées", len(t), "#1D4ED8"), ("Précision du LLM", f"{vp:.0%}", VC["Bon"])]
for k, (lib, val, c) in enumerate(cartes):
    ax = fig.add_axes([0.02 + k * 0.245, 0.76, 0.225, 0.13])
    ax.set_facecolor("white")
    ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values():
        s.set_color("#E2E8F0")
    ax.axhline(1, color=c, lw=8)
    ax.text(0.06, 0.45, str(val), fontsize=34, fontweight="bold", color=c, transform=ax.transAxes, va="center")
    ax.text(0.06, 0.12, lib.upper(), fontsize=10, color="#475569", transform=ax.transAxes)

# anneau des verdicts
ax = fig.add_axes([0.02, 0.06, 0.22, 0.62])
v = i.verdict_final.value_counts().reindex(ORDRE)
ax.pie(v, colors=[VC[o] for o in ORDRE], startangle=90, counterclock=False, wedgeprops=dict(width=0.38, edgecolor="white"),
       labels=[f"{o}\n{n}" for o, n in v.items()], textprops=dict(fontsize=11))
ax.text(0, 0, f"{len(i)}\ninterrogatoires", ha="center", va="center", fontsize=12, color=NAVY, fontweight="bold")
ax.set_title("Verdicts", loc="left", fontweight="bold", color=NAVY)

def empile(ax, tab, titre, horizontal=False):
    gauche = pd.Series(0, index=tab.index)
    for o in ORDRE:
        if o not in tab:
            continue
        if horizontal:
            ax.barh(tab.index, tab[o], left=gauche, color=VC[o], label=o)
        else:
            ax.bar(tab.index, tab[o], bottom=gauche, color=VC[o], label=o)
        gauche += tab[o]
    ax.set_title(titre, loc="left", fontweight="bold", color=NAVY)

ax = fig.add_axes([0.29, 0.42, 0.3, 0.27])
tab = pd.crosstab(i.statut, i.verdict_final).reindex(["suspect", "temoin", "victime", "inconnu"]).fillna(0)
tab.index = ["Suspect", "Témoin", "Victime", "Inconnu"]
empile(ax, tab, "Verdict selon le statut de la personne")
ax.legend(frameon=False, ncol=3, fontsize=9)

ax = fig.add_axes([0.45, 0.06, 0.11, 0.28])
tab = pd.crosstab(i.type_infraction, i.verdict_final)
tab = tab.loc[tab.sum(axis=1).sort_values().index]
empile(ax, tab, "Verdict selon l'infraction", horizontal=True)
ax.tick_params(axis="y", labelsize=8)

ax = fig.add_axes([0.66, 0.42, 0.32, 0.27])
q = pd.crosstab(t.quart, t.gravite)
bas = pd.Series(0, index=q.index)
for g in (1, 2, 3):
    ax.bar(q.index, q[g], bottom=bas, color=GC[g], label=f"gravité {g}")
    bas += q[g]
for xk, tot in enumerate(bas):
    ax.text(xk, tot + 3, str(int(tot)), ha="center", fontweight="bold", color=NAVY)
ax.set_title("La pression monte au fil de l'interrogatoire", loc="left", fontweight="bold", color=NAVY)
ax.legend(frameon=False, fontsize=9)

ax = fig.add_axes([0.66, 0.06, 0.32, 0.28])
c = t.groupby("categorie_libelle").size().sort_values()
g3 = t[t.gravite == 3].groupby("categorie_libelle").size().reindex(c.index).fillna(0)
ax.barh(c.index, c, color="#CBD5E1", label="toutes")
ax.barh(c.index, g3, color=GC[3], label="gravité 3")
ax.set_title("Tactiques repérées par le LLM", loc="left", fontweight="bold", color=NAVY)
ax.legend(frameon=False, fontsize=9, loc="lower right")
ax.tick_params(axis="y", labelsize=8)

ax = fig.add_axes([0.27, 0.06, 0.08, 0.28])
ax.axis("off")
ax.text(0, 1, "Segments", fontweight="bold", color=NAVY)
for k, s in enumerate(["Verdict", "Texte / scan", "Statut", "Infraction"]):
    ax.add_patch(FancyBboxPatch((0, 0.8 - k * 0.2), 0.95, 0.13, boxstyle="round,pad=0.01", fc="white", ec="#CBD5E1",
                                transform=ax.transAxes))
    ax.text(0.06, 0.86 - k * 0.2, s, fontsize=9, color="#334155", transform=ax.transAxes, va="center")

fig.savefig(ICI / "maquette_powerbi.png", dpi=130, facecolor=FOND)
print("->", ICI / "maquette_powerbi.png")
