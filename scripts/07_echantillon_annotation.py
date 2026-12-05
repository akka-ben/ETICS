"""
Projet ETICS (P02, Sujet 3) - Etape 3 : echantillon d'annotation humaine, puis evaluation (kappa, precision, rappel).

1) Tirage (par defaut) : 150 repliques d'ENQUETEURS, en 3 groupes de 50
     llm       : replique signalee par le LLM (tactiques_llm.csv)
     detoxify  : score Detoxify >= 0,2 (sans signalement LLM)
     aucun     : ni l'un ni l'autre
   On ne tire que dans les fenetres deja analysees par le script 06 (sinon "aucun" voudrait dire "pas analyse").
   Tirage reparti sur les interrogatoires (au plus MAX_PAR_DOC repliques par document et par groupe), graine fixe.
   Sorties dans annotation/ :
     echantillon_annotation.csv  fichier pour les 2 annotateurs (separateur ";", s'ouvre dans Excel)
                                 3 repliques de contexte + la replique a juger, SANS l'avis du LLM ni de Detoxify
     cle_echantillon.csv         groupe de tirage et avis des machines (a ne pas montrer aux annotateurs)

   Consignes aux annotateurs (colonnes a remplir, chacun de son cote) :
     a1_tactique / a2_tactique   oui ou non
     a1_categorie / a2_categorie une des 8 categories de la grille (vide si non)
     a1_gravite / a2_gravite     1, 2 ou 3 (vide si non)

2) Evaluation (--evaluer) une fois le fichier rempli :
   kappa de Cohen entre les 2 annotateurs, puis precision / rappel du LLM, de Detoxify et de leur combinaison
   par rapport a la reference humaine (replique = tactique si les 2 annotateurs disent oui ; desaccords listes).

Usage :
  ~/venvs/etics/bin/python scripts/07_echantillon_annotation.py             # tirage
  ~/venvs/etics/bin/python scripts/07_echantillon_annotation.py --evaluer   # apres annotation
"""
import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
BD = ROOT / "bd"
OUT = ROOT / "annotation"
ECHANTILLON = OUT / "echantillon_annotation.csv"
CLE = OUT / "cle_echantillon.csv"
GRAINE = 2026
PAR_GROUPE = 50
MAX_PAR_DOC = 4
MIN_MOTS = 3                 # on ecarte "Okay.", "Yeah." : rien a juger
CONTEXTE = 3
WINDOW = 25                  # meme decoupage que le script 06
SEUIL_DETOX = 0.2
CATS_DETOX = ["toxicity", "severe_toxicity", "identity_attack", "insult", "threat"]
CATEGORIES = ["menace", "fausse_promesse", "affirmation_preuves", "minimisation", "pression_psychologique",
              "humiliation_insulte", "non_respect_droits", "discrimination"]


def charger():
    reps = pd.read_csv(BD / "repliques.csv")
    roles = pd.read_csv(BD / "roles_llm.csv")
    reps = reps.merge(roles[["doc_id", "locuteur", "role_final"]], on=["doc_id", "locuteur"], how="left")
    reps["role"] = reps.role_final.fillna(reps.role)
    reps = reps.sort_values(["doc_id", "rang"]).reset_index(drop=True)
    reps["pos"] = reps.groupby("doc_id").cumcount()
    reps["fenetre_id"] = reps.doc_id + "_" + (reps.pos // WINDOW * WINDOW).map("{:05d}".format)
    return reps


def tirer(groupe, pool, n, rng_seed):
    """Tire n repliques en limitant le nombre par document (repartition sur le corpus)."""
    pool = pool.sample(frac=1, random_state=rng_seed)
    pool = pool.groupby("doc_id").head(MAX_PAR_DOC)
    if len(pool) < n:
        print(f"  attention : groupe {groupe}, seulement {len(pool)} repliques disponibles sur {n}")
    return pool.head(n).assign(groupe=groupe)


def tirage():
    reps = charger()
    faites = set(pd.read_csv(BD / "fenetres_llm.csv").fenetre_id)
    total = reps.fenetre_id.nunique()
    if len(faites) < total:
        print(f"Attention : script 06 incomplet ({len(faites)}/{total} fenetres). "
              "Le tirage ne porte que sur les fenetres deja analysees ; refaire le tirage a la fin.")
    tac = pd.read_csv(BD / "tactiques_llm.csv")
    mod = pd.read_csv(BD / "moderation_repliques.csv").drop_duplicates("replique_id", keep="last")
    mod["score_detox"] = mod[["score_" + c for c in CATS_DETOX]].max(axis=1)

    enq = reps[(reps.role == "enqueteur") & reps.fenetre_id.isin(faites) & (reps.nb_mots >= MIN_MOTS)]
    enq = enq.merge(mod[["replique_id", "score_detox"]], on="replique_id", how="left")
    enq["llm"] = enq.replique_id.isin(tac.replique_id)
    enq["detox"] = enq.score_detox.fillna(0) >= SEUIL_DETOX

    ech = pd.concat([
        tirer("llm", enq[enq.llm], PAR_GROUPE, GRAINE),
        tirer("detoxify", enq[enq.detox & ~enq.llm], PAR_GROUPE, GRAINE + 1),
        tirer("aucun", enq[~enq.detox & ~enq.llm], PAR_GROUPE, GRAINE + 2),
    ]).sample(frac=1, random_state=GRAINE)      # melange : l'annotateur ne voit pas les groupes
    ech["num"] = range(1, len(ech) + 1)

    lignes = []
    for r in ech.itertuples():
        doc = reps[reps.doc_id == r.doc_id]
        avant = doc[(doc.pos < r.pos) & (doc.pos >= r.pos - CONTEXTE)]
        contexte = "\n".join(f"{x.locuteur} ({x.role}) : {str(x.texte)[:500]}" for x in avant.itertuples())
        lignes.append({"num": r.num, "replique_id": r.replique_id, "contexte_3_repliques": contexte,
                       "locuteur": r.locuteur, "replique_a_juger": str(r.texte)[:1500],
                       "a1_tactique": "", "a1_categorie": "", "a1_gravite": "",
                       "a2_tactique": "", "a2_categorie": "", "a2_gravite": "", "commentaire": ""})
    OUT.mkdir(exist_ok=True)
    pd.DataFrame(lignes).to_csv(ECHANTILLON, sep=";", index=False, encoding="utf-8-sig")

    llm_cat = tac.drop_duplicates("replique_id").set_index("replique_id")
    cle = ech[["num", "replique_id", "doc_id", "groupe", "score_detox", "llm", "detox"]].copy()
    cle["llm_categorie"] = cle.replique_id.map(llm_cat.categorie)
    cle["llm_gravite"] = cle.replique_id.map(llm_cat.gravite)
    cle.sort_values("num").to_csv(CLE, index=False, encoding="utf-8")
    print(f"{len(ech)} repliques tirees dans {ech.doc_id.nunique()} interrogatoires :",
          ech.groupe.value_counts().to_dict())
    print(f"Fichier annotateurs : {ECHANTILLON}\nCle (a garder cachee) : {CLE}")


def oui(s):
    return s.astype(str).str.strip().str.lower().isin(["oui", "o", "yes", "1", "x"])


def kappa(a, b):
    a, b = list(a), list(b)
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    pe = sum((a.count(c) / n) * (b.count(c) / n) for c in set(a) | set(b))
    return (po - pe) / (1 - pe) if pe < 1 else 1.0


def prec_rappel(pred, ref):
    vp = int((pred & ref).sum()); fp = int((pred & ~ref).sum()); fn = int((~pred & ref).sum())
    p = vp / (vp + fp) if vp + fp else 0
    r = vp / (vp + fn) if vp + fn else 0
    f = 2 * p * r / (p + r) if p + r else 0
    return f"precision {p:.2f}  rappel {r:.2f}  F1 {f:.2f}  (VP {vp}, FP {fp}, FN {fn})"


def evaluer():
    if not ECHANTILLON.exists() or not CLE.exists():
        sys.exit("Faire d'abord le tirage.")
    a = pd.read_csv(ECHANTILLON, sep=";", encoding="utf-8-sig", dtype=str).fillna("")
    a = a[(a.a1_tactique != "") & (a.a2_tactique != "")]
    if a.empty:
        sys.exit("Aucune ligne annotee par les deux annotateurs.")
    d = a.merge(pd.read_csv(CLE, dtype={"num": str}), on=["num", "replique_id"])
    o1, o2 = oui(d.a1_tactique), oui(d.a2_tactique)
    print(f"{len(d)} repliques annotees par les deux annotateurs")
    print(f"Accord oui/non : {(o1 == o2).mean():.2%}   kappa de Cohen : {kappa(o1, o2):.2f}")
    deux = d[o1 & o2]
    if len(deux):
        print(f"Kappa sur la categorie (quand les deux disent oui, {len(deux)} cas) : "
              f"{kappa(deux.a1_categorie.str.strip(), deux.a2_categorie.str.strip()):.2f}")
    desacc = d[o1 != o2]
    if len(desacc):
        print(f"\n{len(desacc)} desaccords a trancher ensemble (num) :", ", ".join(desacc.num))

    ref = (o1 & o2).values                         # reference : tactique si les deux disent oui
    llm = d.llm.astype(str).eq("True").values
    detox = d.detox.astype(str).eq("True").values
    print("\nPar rapport a la reference humaine (sur l'echantillon) :")
    print("  LLM        :", prec_rappel(llm, ref))
    print("  Detoxify   :", prec_rappel(detox, ref))
    print("  LLM ou Det.:", prec_rappel(llm | detox, ref))
    print("\nAttention : l'echantillon surrepresente les repliques signalees (50/50/50) ;"
          " le rappel est a ponderer par la taille de chaque groupe dans le corpus.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--evaluer", action="store_true", help="calculer kappa, precision et rappel apres annotation")
    args = ap.parse_args()
    evaluer() if args.evaluer else tirage()


if __name__ == "__main__":
    main()
