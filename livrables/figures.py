"""Projet ETICS - figures du rapport final et de la presentation (lues dans bd/).
Usage (depuis Projet_Etics_BD/Projet_Etics_BD) : ~/venvs/etics/bin/python livrables/figures.py"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import FancyBboxPatch

ROOT = Path(__file__).resolve().parent.parent
BD, FIG = ROOT / "bd", ROOT / "livrables" / "figures"
FIG.mkdir(parents=True, exist_ok=True)
NUIT, BLEU, VERT, OCRE, ROUGE, GRIS = "#0A1A33", "#1D4ED8", "#15803D", "#B45309", "#DC2626", "#94A3B8"
plt.rcParams.update({"font.family": "Arial", "font.size": 11, "axes.spines.top": False,
                     "axes.spines.right": False})

dec = pd.read_csv(BD / "decision_finale.csv")
tox = pd.read_csv(BD / "toxicite_documents.csv")
tac = pd.read_csv(BD / "tactiques_llm.csv")


def verdict_llm(g):
    return "toxique" if g == 3 else "mauvais" if g == 2 else "bon"


# 1. Verdicts : regle finale, LLM seul, Detoxify seul
ancienne = pd.read_csv(ROOT / "annotation" / "decision_finale_regle_v1.csv")
series = {"Règle finale\n(LLM)": dec.gravite_max.fillna(0).astype(int).map(verdict_llm),
          "Ancienne règle\n(LLM ou Detoxify)": ancienne.verdict_final,
          "Detoxify seul": tox.verdict}
fig, ax = plt.subplots(figsize=(8, 3.6))
for i, (nom, s) in enumerate(series.items()):
    gauche = 0
    for v, c in [("bon", VERT), ("mauvais", OCRE), ("toxique", ROUGE)]:
        n = int((s == v).sum())
        ax.barh(i, n, left=gauche, color=c, height=0.6, label=v if i == 0 else None)
        if n:
            ax.text(gauche + n / 2, i, str(n), ha="center", va="center", color="white", fontweight="bold")
        gauche += n
ax.set_yticks(range(len(series)), list(series))
ax.invert_yaxis()
ax.set_xlabel("Nombre d'interrogatoires (41)")
ax.legend(ncol=3, loc="upper center", bbox_to_anchor=(0.5, 1.18), frameon=False)
fig.tight_layout()
fig.savefig(FIG / "verdicts.png", dpi=200)
plt.close(fig)

# 2. Tactiques par categorie et gravite
NOMS = {"pression_psychologique": "Pression psychologique", "affirmation_preuves": "Bluff sur les preuves",
        "minimisation": "Minimisation", "fausse_promesse": "Fausse promesse", "menace": "Menace",
        "humiliation_insulte": "Humiliation / insulte", "non_respect_droits": "Non-respect des droits",
        "discrimination": "Discrimination"}
ct = pd.crosstab(tac.categorie, tac.gravite).reindex(columns=[1, 2, 3], fill_value=0)
ct = ct.loc[ct.sum(axis=1).sort_values().index]
fig, ax = plt.subplots(figsize=(8, 4))
gauche = pd.Series(0, index=ct.index)
for g, c in [(1, GRIS), (2, OCRE), (3, ROUGE)]:
    ax.barh([NOMS[i] for i in ct.index], ct[g], left=gauche, color=c, label=f"gravité {g}", height=0.65)
    gauche += ct[g]
for i, tot in enumerate(gauche):
    ax.text(tot + 2, i, str(int(tot)), va="center")
ax.set_xlabel("Nombre de tactiques repérées (512 au total)")
ax.legend(frameon=False, loc="lower right")
fig.tight_layout()
fig.savefig(FIG / "tactiques.png", dpi=200)
plt.close(fig)

# 2b. Evaluation : precision et rappel sur l'echantillon annote (lu dans annotation/resultats_evaluation.txt)
import re
txt = (ROOT / "annotation" / "resultats_evaluation.txt").read_text()
mes = {k: [float(x) for x in re.search(k + r"\s*: precision ([\d.]+)\s+rappel ([\d.]+)", txt).groups()]
       for k in ("LLM", "Detoxify")}
fig, ax = plt.subplots(figsize=(6.5, 3.4))
x = range(2)
for j, (nom, c) in enumerate([("LLM", BLEU), ("Detoxify", GRIS)]):
    vals = mes[nom]
    b = ax.bar([i + (j - 0.5) * 0.36 for i in x], vals, width=0.36, color=c, label=nom)
    for rect, v in zip(b, vals):
        ax.text(rect.get_x() + rect.get_width() / 2, v + 0.02, f"{v:.0%}", ha="center", fontweight="bold")
ax.set_xticks(list(x), ["Précision\n(alerte juste)", "Rappel\n(tactiques trouvées)"])
ax.set_ylim(0, 1)
ax.set_yticks([0, .25, .5, .75, 1], ["0", "25 %", "50 %", "75 %", "100 %"])
ax.legend(frameon=False, loc="upper right")
fig.tight_layout()
fig.savefig(FIG / "evaluation.png", dpi=200)
plt.close(fig)

# 3. Chaine de traitement
etapes = [("01 Collecte", "70 PDF\nDocumentCloud"), ("02 Extraction", "OCR local, répliques,\nrôles (règles)"),
          ("05 LLM fiches", "fiche + rôles\nrôle final"), ("03 Detoxify", "7 scores par\nréplique"),
          ("06 LLM tactiques", "8 tactiques,\ngravité 1 à 3"), ("Décision", "bon / mauvais\n/ toxique"),
          ("Talend + Oracle", "70 règles de contrôle\n13 tables")]
fig, ax = plt.subplots(figsize=(11, 2.2))
ax.set_xlim(0, len(etapes) * 1.55)
ax.set_ylim(0, 1.2)
ax.axis("off")
for i, (t, s) in enumerate(etapes):
    x = i * 1.55 + 0.05
    llm = "LLM" in t
    ax.add_patch(FancyBboxPatch((x, 0.12), 1.3, 0.95, boxstyle="round,pad=0.02",
                                fc="#E3EAFB" if llm else "#EEF1F5", ec=BLEU if llm else NUIT, lw=1.6 if llm else 0.8))
    ax.text(x + 0.65, 0.82, t, ha="center", va="center", fontweight="bold", fontsize=10, color=NUIT)
    ax.text(x + 0.65, 0.42, s, ha="center", va="center", fontsize=8.5)
    if i < len(etapes) - 1:
        ax.annotate("", xy=(x + 1.53, 0.6), xytext=(x + 1.36, 0.6), arrowprops=dict(arrowstyle="->", color=ROUGE))
fig.tight_layout()
fig.savefig(FIG / "chaine.png", dpi=200)
plt.close(fig)
print("figures ->", FIG)
