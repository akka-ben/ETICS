"""
Projet ETICS (P02, Sujet 3) - Etape 2 : propositions pour les nouveaux desaccords de roles (regles / LLM).

Quand des documents sont re-extraits (ex. OCR local du 3 dec. 2026), leurs locuteurs changent et les anciennes
decisions de bd/roles_a_verifier.csv ne s'appliquent plus. Ce script ajoute une ligne par nouveau desaccord, avec la
proposition de l'agent (meme regle que analyser_pdf.py, 94 % d'accord avec les 125 roles verifies a la main) :
  regles "inconnu" -> inconnu ; regles "enqueteur" et LLM "autre"/"avocat" -> enqueteur ; sinon -> role du LLM.
La colonne "decision" reste vide : 05b_role_final.py prend alors la proposition. Un humain peut la remplir ensuite.

Usage : ~/venvs/etics/bin/python scripts/05c_propositions_roles.py   puis   scripts/05b_role_final.py
"""
from pathlib import Path

import pandas as pd

BD = Path(__file__).resolve().parent.parent / "bd"
VERIF = BD / "roles_a_verifier.csv"


def role_agent(regle, llm):
    if regle == "inconnu":
        return "inconnu"
    if regle == llm:
        return llm
    if regle == "enqueteur" and llm in ("autre", "avocat"):
        return "enqueteur"
    return llm if llm in ("enqueteur", "interroge", "avocat", "autre") else regle


def main():
    roles = pd.read_csv(BD / "roles_llm.csv")
    verif = pd.read_csv(VERIF, sep=";", encoding="utf-8-sig", keep_default_na=False)
    locs = pd.read_csv(BD / "locuteurs.csv")
    reps = pd.read_csv(BD / "repliques.csv", usecols=["doc_id", "locuteur", "rang", "texte"])
    deja = set(zip(verif.doc_id, verif.locuteur))
    nouvelles = []
    for r in roles[roles.role_regles != roles.role_llm].itertuples():
        if (r.doc_id, r.locuteur) in deja:
            continue
        prop = role_agent(r.role_regles, r.role_llm)
        n = locs[(locs.doc_id == r.doc_id) & (locs.locuteur == r.locuteur)].nb_repliques
        ext = reps[(reps.doc_id == r.doc_id) & (reps.locuteur == r.locuteur)].sort_values("rang").texte.head(2)
        nouvelles.append({
            "doc_id": r.doc_id, "locuteur": r.locuteur, "nb_repliques": int(n.iloc[0]) if len(n) else 0,
            "role_regles": r.role_regles, "role_llm": r.role_llm, "proposition": prop,
            "proposition_comme": "regles" if prop == r.role_regles else "llm" if prop == r.role_llm else "agent",
            "justification": "regle de l'agent (re-extraction OCR local du 3 dec. 2026), a verifier",
            "extrait": " | ".join(str(t)[:150] for t in ext), "decision": ""})
    if nouvelles:
        verif = pd.concat([verif, pd.DataFrame(nouvelles)], ignore_index=True)
        verif.to_csv(VERIF, sep=";", index=False, encoding="utf-8-sig")
    print(f"{len(nouvelles)} nouveau(x) desaccord(s) ajoute(s) a {VERIF.name} (total {len(verif)})")


if __name__ == "__main__":
    main()
