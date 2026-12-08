"""
Projet ETICS (P02, Sujet 3) - Etape 5 : index du RAG (recherche par le sens dans le corpus).

Passages indexes (un vecteur de 384 nombres par passage, modele local intfloat/multilingual-e5-small, sur la puce du Mac) :
  - extrait   : 6 repliques consecutives d'un interrogatoire (pas de 3 : chevauchement), avec locuteur et role final ;
  - tactique  : chaque tactique reperee par le LLM (citation anglaise + categorie, gravite et justification en francais) ;
  - fiche     : la fiche de chaque interrogatoire (personne, statut, infraction, resume) + son verdict ;
  - decision  : chaque decision de justice (nature, issue de la requete, phrase de conclusion).
Le modele est multilingue : une question en francais retrouve un passage en anglais.

Sorties : rag/passages.csv (texte et metadonnees) et rag/embeddings.npy (float16, normalises).
Usage (depuis Projet_Etics_BD/Projet_Etics_BD) : ~/venvs/etics/bin/python scripts/08_rag_index.py
"""
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
BD, OUT = ROOT / "bd", ROOT / "rag"
MODELE = "intfloat/multilingual-e5-small"
TAILLE, PAS = 6, 3            # repliques par extrait, decalage entre deux extraits
MAX_CAR = 260                 # caracteres gardes par replique dans un extrait
CATEGORIES = {
    "menace": "menace", "fausse_promesse": "fausse promesse", "affirmation_preuves": "bluff sur les preuves",
    "minimisation": "minimisation", "pression_psychologique": "pression psychologique",
    "humiliation_insulte": "humiliation ou insulte", "non_respect_droits": "non-respect des droits",
    "discrimination": "discrimination"}
ROLE = {"enqueteur": "enquêteur", "interroge": "interrogé"}


def passages():
    docs = pd.read_csv(BD / "documents.csv").set_index("doc_id")
    reps = pd.read_csv(BD / "repliques.csv", usecols=["doc_id", "rang", "locuteur", "texte"])
    roles = pd.read_csv(BD / "roles_llm.csv")[["doc_id", "locuteur", "role_final"]]
    reps = reps.merge(roles, on=["doc_id", "locuteur"], how="left").sort_values(["doc_id", "rang"])
    lignes = []

    for doc_id, g in reps.groupby("doc_id"):
        g = g.reset_index(drop=True)
        titre = docs.titre.get(doc_id, "")
        for debut in range(0, len(g), PAS):
            bloc = g.iloc[debut:debut + TAILLE]
            if bloc.empty:
                break
            texte = "\n".join(f"{r.locuteur} ({ROLE.get(r.role_final, r.role_final or 'inconnu')}) : "
                              f"{str(r.texte)[:MAX_CAR]}" for r in bloc.itertuples())
            lignes.append({"type": "extrait", "doc_id": doc_id, "titre": titre, "rang_debut": int(bloc.rang.min()),
                           "rang_fin": int(bloc.rang.max()), "texte": f"{doc_id} ({titre})\n{texte}"})
            if debut + TAILLE >= len(g):
                break

    tac = pd.read_csv(BD / "tactiques_llm.csv").drop_duplicates(["replique_id", "categorie"])
    rangs = pd.read_csv(BD / "repliques.csv", usecols=["replique_id", "rang"]).set_index("replique_id").rang
    for r in tac.itertuples():
        rang = int(rangs.get(r.replique_id, 0))
        lignes.append({"type": "tactique", "doc_id": r.doc_id, "titre": docs.titre.get(r.doc_id, ""),
                       "rang_debut": rang, "rang_fin": rang, "gravite": int(r.gravite), "categorie": r.categorie,
                       "texte": f"{r.doc_id} ({docs.titre.get(r.doc_id, '')}). "
                                f"Tactique : {CATEGORIES.get(r.categorie, r.categorie)}, gravité {int(r.gravite)}. "
                                f"Citation : « {r.citation} ». {r.justification}"})

    fiches = pd.read_csv(BD / "fiches_llm.csv").set_index("doc_id")
    dec = pd.read_csv(BD / "decision_finale.csv").set_index("doc_id")
    for doc_id, f in fiches.iterrows():
        v = dec.loc[doc_id] if doc_id in dec.index else None
        verdict = (f"Verdict : {v.verdict_final} ({int(v.nb_tactiques)} tactiques, gravité max {int(v.gravite_max)})."
                   if v is not None else "")
        champs = [f"{k.replace('_', ' ')} : {f[k]}" for k in ["personne_interrogee", "statut_personne", "agence",
                                                            "infraction", "avocat_demande", "avocat_present"]
                  if pd.notna(f[k]) and str(f[k]).strip()]
        lignes.append({"type": "fiche", "doc_id": doc_id, "titre": docs.titre.get(doc_id, ""), "rang_debut": 0,
                       "rang_fin": 0, "texte": f"Fiche de l'interrogatoire {doc_id} ({docs.titre.get(doc_id, '')}). "
                                               + " ; ".join(champs) + f". Résumé : {f.resume} {verdict}"})

    for r in pd.read_csv(BD / "decisions.csv").itertuples():
        lignes.append({"type": "decision", "doc_id": r.doc_id, "titre": docs.titre.get(r.doc_id, ""), "rang_debut": 0,
                       "rang_fin": 0, "texte": f"Décision de justice {r.doc_id} ({docs.titre.get(r.doc_id, '')}). "
                                               f"Nature : {r.nature}. Issue de la requête : {r.issue_requete}. "
                                               f"{str(r.phrase_conclusion)[:600]}"})
    return pd.DataFrame(lignes)


def main():
    from sentence_transformers import SentenceTransformer
    p = passages()
    print("Passages :", p.type.value_counts().to_dict(), "total", len(p))
    debut = time.time()
    modele = SentenceTransformer(MODELE, device="mps")
    emb = modele.encode(["passage: " + t for t in p.texte], batch_size=64, normalize_embeddings=True,
                        show_progress_bar=True)
    OUT.mkdir(exist_ok=True)
    p.to_csv(OUT / "passages.csv", index=False, encoding="utf-8")
    np.save(OUT / "embeddings.npy", emb.astype(np.float16))
    print(f"Index : {emb.shape} en {time.time() - debut:.0f} s -> {OUT}")


if __name__ == "__main__":
    main()
