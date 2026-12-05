"""
Projet ETICS (P02, Sujet 3) - Etape 2 : role final de chaque locuteur (regles de l'etape 02 + LLM de l'etape 05).

Regle :
  - regles et LLM d'accord           -> ce role (source "accord")
  - desaccord                        -> decision de la verification manuelle dans bd/roles_a_verifier.csv
                                        (colonne "decision", sinon la "proposition") (source "verification")
Roles possibles : enqueteur, interroge, avocat, autre (personne presente ou faux locuteur : en-tete, bruit d'OCR),
                  inconnu (blocs sans locuteur, ou etiquette qui melange enqueteur et suspect).

Entree : bd/roles_llm.csv (etape 05), bd/roles_a_verifier.csv (verification des desaccords)
Sortie : bd/roles_llm.csv complete avec les colonnes role_final et source_role_final

Usage : ~/venvs/etics/bin/python scripts/05b_role_final.py
"""
import sys
from pathlib import Path

import pandas as pd

BD = Path(__file__).resolve().parent.parent / "bd"
ROLES_FINAUX = {"enqueteur", "interroge", "avocat", "autre", "inconnu"}


def main():
    roles = pd.read_csv(BD / "roles_llm.csv")
    roles = roles.drop(columns=[c for c in ("role_final", "source_role_final") if c in roles.columns])
    verif = pd.read_csv(BD / "roles_a_verifier.csv", sep=";", encoding="utf-8-sig", keep_default_na=False)
    verif["choix"] = verif.decision.where(verif.decision.str.strip() != "", verif.proposition).str.strip()
    choix = {(d, l): c for d, l, c in zip(verif.doc_id, verif.locuteur, verif.choix)}

    finaux, sources, manquants = [], [], []
    for d, l, r, m in zip(roles.doc_id, roles.locuteur, roles.role_regles, roles.role_llm):
        if r == m:
            finaux.append(r)
            sources.append("accord")
        elif (d, l) in choix:
            finaux.append(choix[(d, l)])
            sources.append("verification")
        else:
            finaux.append(None)
            sources.append(None)
            manquants.append(f"{d}/{l}")
    if manquants:
        sys.exit("Desaccords sans decision dans roles_a_verifier.csv : " + ", ".join(manquants))
    inconnus = set(finaux) - ROLES_FINAUX
    if inconnus:
        sys.exit(f"Roles non reconnus : {inconnus}")

    roles["role_final"], roles["source_role_final"] = finaux, sources
    roles.to_csv(BD / "roles_llm.csv", index=False, encoding="utf-8")
    print(f"{len(roles)} locuteurs : {roles.source_role_final.value_counts().to_dict()}")
    print("Roles finaux :", roles.role_final.value_counts().to_dict())


if __name__ == "__main__":
    main()
