"""
Projet ETICS (P02, Sujet 3) - Etape 3 : toxicite verbale de chaque replique avec Detoxify (modele local, gratuit).

Pourquoi un classifieur local en plus du LLM (etape 06) : Detoxify est un modele entraine uniquement a reconnaitre
la toxicite (insultes, menaces, attaques identitaires...). Ses scores sont stables (meme texte = meme score),
il n'a pas de quota (les 22 086 repliques peuvent etre notees) et il donne un avis independant du LLM.
Il ne voit pas les pressions polies (fausse promesse, mensonge sur les preuves) : c'est le role de l'etape 06.

Modele : Detoxify "unbiased" (RoBERTa entraine sur Jigsaw Unintended Bias), 7 scores entre 0 et 1 :
  toxicity, severe_toxicity, obscene, identity_attack, insult, threat, sexual_explicit
Les poids sont telecharges une seule fois au premier lancement (depot GitHub unitaryai/detoxify), puis en cache.

Entree : bd/repliques.csv et bd/documents.csv (produits par 02_extraction_bd.py)
Sortie : deux tables en CSV dans bd/ (chargees ensuite dans Oracle)
  moderation_repliques   7 scores Detoxify pour chaque replique d'interrogatoire
  toxicite_documents     1 ligne par interrogatoire : indicateurs + verdict bon / mauvais / toxique

Methode (hypotheses de depart, a calibrer a l'etape 3 avec l'annotation humaine)
  - On juge le comportement des ENQUETEURS : un suspect qui decrit un crime fait monter les scores sans que
    l'interrogatoire soit contraire a l'ethique.
  - Score d'une replique d'enqueteur = maximum de : toxicity, severe_toxicity, identity_attack, insult, threat.
    (obscene et sexual_explicit sont gardes dans la table mais n'entrent pas dans le verdict : un juron n'est
    pas une menace ; a rediscuter apres l'annotation.)
  - Regle de CLAUDE.md : toxique = au moins une replique d'enqueteur >= SEUIL_FORT (0,5)
                         mauvais = au moins une replique d'enqueteur >= SEUIL_MOYEN (0,2)
                         bon     = sinon
  - Quand les locuteurs n'ont pas ete identifies (blocs), toutes les repliques sont jugees et le verdict
    est marque "fiabilite faible".
  - Les repliques longues (blocs de texte) sont coupees en morceaux de MORCEAU caracteres : le modele ne lit que
    512 jetons. Le score d'une replique est le maximum de ses morceaux.

Prerequis : pip install torch transformers detoxify pandas   (environnement ~/venvs/etics)

Usage (depuis le dossier Projet_Etics_BD/Projet_Etics_BD) :
  ~/venvs/etics/bin/python scripts/03_moderation_toxicite.py                         # tout le corpus (reprise)
  ~/venvs/etics/bin/python scripts/03_moderation_toxicite.py --docs INT008,INT010    # essai
  ~/venvs/etics/bin/python scripts/03_moderation_toxicite.py --verdict-seul          # recalcule les verdicts
"""
import argparse
import sys
import time
from datetime import datetime
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
BD = ROOT / "bd"
MODERATION_CSV = BD / "moderation_repliques.csv"
MODEL = "detoxify-unbiased"
BATCH = 32            # morceaux de texte notes ensemble
MORCEAU = 1500        # caracteres par morceau (environ 350 jetons, sous la limite de 512)

CATEGORIES = ["toxicity", "severe_toxicity", "obscene", "identity_attack", "insult", "threat", "sexual_explicit"]
CATS_ENQUETEUR = ["toxicity", "severe_toxicity", "identity_attack", "insult", "threat"]
SEUIL_FORT = 0.5
SEUIL_MOYEN = 0.2


def col(cat):
    return "score_" + cat


def morceaux(texte):
    """Coupe un texte long en morceaux d'environ MORCEAU caracteres, sans couper les mots."""
    mots, parts, courant = str(texte).split(), [], ""
    for m in mots:
        if courant and len(courant) + 1 + len(m) > MORCEAU:
            parts.append(courant)
            courant = m
        else:
            courant = f"{courant} {m}" if courant else m
    return parts + [courant] if courant else [""]


def charger_modele():
    import torch
    from detoxify import Detoxify
    device = "mps" if torch.backends.mps.is_available() else "cpu"   # puce graphique du Mac si possible
    return Detoxify("unbiased", device=device), device


def score_repliques(docs, limite):
    rep = pd.read_csv(BD / "repliques.csv")
    doc = pd.read_csv(BD / "documents.csv")
    rep = rep[rep.doc_id.isin(doc[doc.type_document == "interrogatoire"].doc_id)]
    deja = set(pd.read_csv(MODERATION_CSV).replique_id) if MODERATION_CSV.exists() else set()
    todo = rep[~rep.replique_id.isin(deja)]       # reprise : on saute ce qui est deja analyse
    if docs:
        todo = todo[todo.doc_id.isin(docs)]
    if limite:
        todo = todo.head(limite)
    if todo.empty:
        print("Rien a analyser (deja fait).")
        return
    modele, device = charger_modele()
    print(f"{len(todo)} repliques a analyser avec {MODEL} ({device})")

    columns = ["replique_id", "doc_id", "role", *[col(c) for c in CATEGORIES],
               "categorie_max", "score_max", "nb_morceaux", "modele", "date_analyse"]
    debut = time.time()
    # On traite document par document : le CSV est complete au fur et a mesure (reprise possible)
    for doc_id, g in todo.groupby("doc_id", sort=True):
        textes, proprietaire = [], []
        for i, t in enumerate(g.texte):
            for m in morceaux(t):
                textes.append(m)
                proprietaire.append(i)
        scores = {c: [] for c in CATEGORIES}
        for start in range(0, len(textes), BATCH):
            res = modele.predict(textes[start:start + BATCH])
            for c in CATEGORIES:
                vals = res[c] if isinstance(res[c], (list, tuple)) else [res[c]]   # paquet d'un seul texte
                scores[c] += [float(v) for v in vals]
        rows = []
        for i, (_, r) in enumerate(g.iterrows()):
            idx = [k for k, p in enumerate(proprietaire) if p == i]
            vals = [max(scores[c][k] for k in idx) for c in CATEGORIES]
            best = max(range(len(CATEGORIES)), key=lambda j: vals[j])
            rows.append((r.replique_id, r.doc_id, r.role, *[round(v, 6) for v in vals], CATEGORIES[best],
                         round(vals[best], 6), len(idx), MODEL, datetime.now().isoformat(timespec="seconds")))
        pd.DataFrame(rows, columns=columns).to_csv(MODERATION_CSV, mode="a", index=False, encoding="utf-8",
                                                   header=not MODERATION_CSV.exists())
        print(f"  {doc_id} : {len(g)} repliques ({len(textes)} morceaux), {time.time() - debut:.0f} s")


def verdicts():
    if not MODERATION_CSV.exists():
        sys.exit("Aucune replique analysee : lancer d'abord le script sans --verdict-seul.")
    m = pd.read_csv(MODERATION_CSV).drop_duplicates("replique_id", keep="last")
    # Role final du locuteur (etape 2 : regles + LLM + verification), sinon role des regles de l'etape 02
    if (BD / "roles_llm.csv").exists():
        roles = pd.read_csv(BD / "roles_llm.csv")
        if "role_final" in roles.columns:
            loc = pd.read_csv(BD / "repliques.csv", usecols=["replique_id", "locuteur"])
            m = m.merge(loc, on="replique_id", how="left").merge(
                roles[["doc_id", "locuteur", "role_final"]], on=["doc_id", "locuteur"], how="left")
            m["role"] = m.role_final.fillna(m.role)
    docs = pd.read_csv(BD / "documents.csv")
    docs = docs[docs.type_document == "interrogatoire"][["doc_id", "titre", "format_transcription"]]
    cats = [col(c) for c in CATS_ENQUETEUR]
    m["score_enqueteur"] = m[cats].max(axis=1)
    out = []
    for doc_id, g in m.groupby("doc_id"):
        enq = g[g.role == "enqueteur"]
        fiable = len(enq) > 0
        # Sans enqueteur identifie : on juge les repliques dont le locuteur est inconnu (blocs), sinon toutes
        inconnues = g[g.role == "inconnu"]
        cible = enq if fiable else inconnues if len(inconnues) else g
        nb = len(cible)
        fortes = int((cible.score_enqueteur >= SEUIL_FORT).sum())
        moyennes = int((cible.score_enqueteur >= SEUIL_MOYEN).sum())
        verdict = "toxique" if fortes > 0 else "mauvais" if moyennes > 0 else "bon"
        row = {"doc_id": doc_id, "verdict": verdict,
               "fiabilite": "normale" if fiable else "faible (locuteurs non identifies)",
               "nb_repliques_jugees": nb, "nb_score_fort": fortes, "nb_score_moyen": moyennes,
               "taux_score_fort": round(fortes / nb, 4) if nb else 0,
               "score_max_enqueteur": round(float(cible.score_enqueteur.max()), 4) if nb else 0}
        for c in CATS_ENQUETEUR:   # profil de l'enqueteur, categorie par categorie
            row[f"max_{c}_enqueteur"] = round(float(cible[col(c)].max()), 4) if nb else 0
        interro = g[g.role == "interroge"]
        row["max_toxicity_interroge"] = round(float(interro[col("toxicity")].max()), 4) if len(interro) else None
        top = cible.sort_values("score_enqueteur", ascending=False).head(1)
        row["replique_la_plus_toxique"] = top.replique_id.iloc[0] if nb else None
        out.append(row)
    res = docs.merge(pd.DataFrame(out), on="doc_id", how="inner")
    res["modele"] = MODEL
    res["seuils"] = f"fort={SEUIL_FORT}, moyen={SEUIL_MOYEN}"
    res.to_csv(BD / "toxicite_documents.csv", index=False, encoding="utf-8")
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--docs", help="liste de doc_id separes par des virgules (essai)")
    ap.add_argument("--limite", type=int, help="nombre maximal de repliques a analyser (essai)")
    ap.add_argument("--verdict-seul", action="store_true", help="ne pas noter les repliques, recalculer les verdicts")
    args = ap.parse_args()

    if not args.verdict_seul:
        score_repliques(args.docs.split(",") if args.docs else None, args.limite)
    res = verdicts()

    print("\nVerdicts :", res.verdict.value_counts().to_dict())
    print(res[["doc_id", "verdict", "fiabilite", "nb_repliques_jugees", "nb_score_fort", "nb_score_moyen",
               "score_max_enqueteur", "replique_la_plus_toxique"]].to_string(index=False))


if __name__ == "__main__":
    main()
