"""
Projet ETICS (P02) - Etape 7 : donnees pour l'analyse Power BI.

Produit powerbi/ETICS_PowerBI.xlsx : une feuille par table (format "Tableau" Excel, que Power BI reconnait),
pretes a relier par doc_id (modele en etoile : Interrogatoires au centre).
  Interrogatoires   1 ligne par interrogatoire (41) : fiche, taille, verdicts, densite de tactiques
  Tactiques         1 ligne par tactique (512) : categorie, gravite, position dans l'interrogatoire, modele
  Categories        les 8 tactiques (libelle, gravite maximale)
  Repliques_role    nombre de repliques, mots et questions par interrogatoire et par role
  Qualite           les 54 problemes de qualite traces
  Decisions         les 28 decisions de justice
  Annotation        les 150 repliques annotees (jugement humain, LLM, Detoxify)
  Evaluation        precision, rappel, kappa
Usage (depuis Projet_Etics_BD/Projet_Etics_BD) : ~/venvs/etics/bin/python powerbi/preparer_powerbi.py
"""
import re
from pathlib import Path

import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.worksheet.table import Table, TableStyleInfo

ROOT = Path(__file__).resolve().parent.parent
BD, ANNOT, OUT = ROOT / "bd", ROOT / "annotation", ROOT / "powerbi" / "ETICS_PowerBI.xlsx"
CATEGORIES = [
    ("menace", "Menace", 3, "Menace de peine, de poursuites ou de conséquences pour obtenir des aveux"),
    ("fausse_promesse", "Fausse promesse", 3, "Promesse de libération, de clémence ou d'avantage en échange d'aveux"),
    ("affirmation_preuves", "Bluff sur les preuves", 2, "Exagération ou invention de preuves"),
    ("minimisation", "Minimisation", 2, "Banaliser les faits pour faciliter l'aveu"),
    ("pression_psychologique", "Pression psychologique", 2, "Insistance, ultimatum, culpabilisation"),
    ("humiliation_insulte", "Humiliation / insulte", 3, "Moquerie, insulte, mépris"),
    ("non_respect_droits", "Non-respect des droits", 3, "Avocat ou droit au silence refusé ou découragé"),
    ("discrimination", "Discrimination", 3, "Propos liés à l'origine, la religion, l'orientation sexuelle"),
]
LIB = {c: l for c, l, _, _ in CATEGORIES}


def type_infraction(x):
    x = str(x).lower()
    for motif, lib in [(r"meurtre|homicide|assassinat|fusillade|deces|décès|overdose", "Homicide / décès"),
                       (r"sexuel|enlèvement|séquestration|agression|voies de fait|violence|coups", "Violences"),
                       (r"carjacking|cambriolage|recel|\bvol\b|dommages", "Atteinte aux biens"),
                       (r"drogue|stupéfiant|fentanyl", "Drogue"), (r"arme", "Arme"),
                       (r"policier|officer|officier|affaires internes", "Enquête sur un policier"),
                       (r"conduite|routière|véhicule|ordre public|comparution", "Route / ordre public"),
                       (r"divulgation|classifi|espionnage", "Secret d'État"),
                       (r"inconnu|non précis|enquete criminelle|nan|^$", "Non précisée")]:
        if re.search(motif, x):
            return lib
    return "Autre"


def main():
    docs = pd.read_csv(BD / "documents.csv")
    dec = pd.read_csv(BD / "decision_finale.csv")
    fiches = pd.read_csv(BD / "fiches_llm.csv")
    tox = pd.read_csv(BD / "toxicite_documents.csv")
    tac = pd.read_csv(BD / "tactiques_llm.csv").drop_duplicates(["replique_id", "categorie"]).reset_index(drop=True)
    reps = pd.read_csv(BD / "repliques.csv", usecols=["replique_id", "doc_id", "rang", "locuteur", "nb_mots", "est_question"])
    roles = pd.read_csv(BD / "roles_llm.csv")[["doc_id", "locuteur", "role_final"]]
    reps = reps.merge(roles, on=["doc_id", "locuteur"], how="left")
    reps["role_final"] = reps.role_final.fillna("inconnu")

    # --- Repliques par role
    rr = reps.groupby(["doc_id", "role_final"]).agg(nb_repliques=("rang", "size"), nb_mots=("nb_mots", "sum"),
                                                    nb_questions=("est_question", "sum")).reset_index()
    rr["role"] = rr.role_final.map({"enqueteur": "Enquêteur", "interroge": "Personne interrogée", "avocat": "Avocat",
                                    "autre": "Autre", "inconnu": "Inconnu"})
    rr = rr[["doc_id", "role", "nb_repliques", "nb_mots", "nb_questions"]]

    # --- Interrogatoires
    n = reps.groupby("doc_id").agg(nb_repliques=("rang", "size"), nb_mots=("nb_mots", "sum"))
    ne = reps[reps.role_final == "enqueteur"].groupby("doc_id").size().rename("nb_repliques_enqueteur")
    d = (dec.merge(docs[["doc_id", "titre", "nb_pages", "methode_extraction", "format_transcription"]], on="doc_id")
         .merge(fiches.drop(columns=["modele"], errors="ignore"), on="doc_id", how="left")
         .merge(n, on="doc_id").merge(ne, on="doc_id", how="left")
         .merge(tox[["doc_id", "verdict", "score_max_enqueteur", "fiabilite"]], on="doc_id"))
    d["nb_repliques_enqueteur"] = d.nb_repliques_enqueteur.fillna(0).astype(int)
    base = d.nb_repliques_enqueteur.where(d.nb_repliques_enqueteur > 0, d.nb_repliques)
    d["tactiques_pour_100_repliques"] = (d.nb_tactiques / base * 100).round(2)
    d["lecture"] = d.methode_extraction.map(lambda m: "Scan (OCR local)" if "OCR" in str(m) else "Texte du PDF")
    d["type_infraction"] = d.infraction.map(type_infraction)
    d["verdict_detoxify"] = d.verdict
    d["accord_llm_detoxify"] = (d.verdict_final == d.verdict_detoxify).map({True: "Accord", False: "Désaccord"})
    d["fiabilite"] = d.fiabilite.map(lambda x: "Faible" if "faible" in str(x) else "Normale")
    d["ordre_verdict"] = d.verdict_final.map({"bon": 1, "mauvais": 2, "toxique": 3})
    d["modele_principal"] = d.doc_id.map(tac.groupby("doc_id").modele.agg(lambda s: s.value_counts().index[0]))
    for c in ["verdict_final", "verdict_detoxify"]:
        d[c] = d[c].str.capitalize()
    inter = d[["doc_id", "titre", "personne_interrogee", "statut_personne", "type_infraction", "infraction", "agence",
               "droits_miranda_lus", "avocat_demande", "avocat_present", "nb_pages", "nb_repliques",
               "nb_repliques_enqueteur", "nb_mots", "lecture", "format_transcription", "verdict_final", "ordre_verdict",
               "verdict_detoxify", "accord_llm_detoxify", "nb_tactiques", "nb_tactiques_graves", "gravite_max",
               "tactiques_pour_100_repliques", "score_max_enqueteur", "fiabilite", "modele_principal", "resume"]]
    inter = inter.rename(columns={"score_max_enqueteur": "score_detoxify_max", "statut_personne": "statut"})

    # --- Tactiques
    t = tac.merge(reps[["replique_id", "rang"]], on="replique_id", how="left").merge(n.nb_repliques, on="doc_id")
    t["position_pct"] = (t.rang / t.nb_repliques * 100).round(1)
    t["quart"] = pd.cut(t.position_pct, [0, 25, 50, 75, 100.01], labels=["1er quart", "2e quart", "3e quart",
                                                                           "4e quart"]).astype(str)
    t["tactique_id"] = range(1, len(t) + 1)
    t["categorie_libelle"] = t.categorie.map(LIB)
    t["gravite_libelle"] = t.gravite.map({1: "1 - léger", 2: "2 - discutable", 3: "3 - grave"})
    tact = t[["tactique_id", "doc_id", "replique_id", "rang", "position_pct", "quart", "categorie", "categorie_libelle",
              "gravite", "gravite_libelle", "modele", "citation", "justification"]]

    cats = pd.DataFrame(CATEGORIES, columns=["categorie", "categorie_libelle", "gravite_max_autorisee", "description"])
    cats["ordre"] = range(1, len(cats) + 1)

    qual = pd.read_csv(BD / "problemes_qualite.csv")
    decs = pd.read_csv(BD / "decisions.csv")

    # --- Annotation et evaluation
    a = pd.read_csv(ANNOT / "echantillon_annotation_rempli.csv", sep=";", encoding="utf-8-sig", dtype=str).fillna("")
    k = pd.read_csv(ANNOT / "cle_echantillon.csv", dtype=str).fillna("")
    a = a.merge(k, on=["num", "replique_id"])
    oui = lambda s: s.str.strip().str.lower().eq("oui")  # noqa: E731
    annot = pd.DataFrame({
        "num": a.num.astype(int), "doc_id": a.doc_id, "replique_id": a.replique_id, "groupe_tirage": a.groupe,
        "annotateur_1": oui(a.a1_tactique).map({True: "Tactique", False: "Rien"}),
        "annotateur_2": oui(a.a2_tactique).map({True: "Tactique", False: "Rien"}),
        "reference_humaine": (oui(a.a1_tactique) & oui(a.a2_tactique)).map({True: "Tactique", False: "Rien"}),
        "llm": a.llm.eq("True").map({True: "Alerte", False: "Rien"}),
        "detoxify": a.detox.eq("True").map({True: "Alerte", False: "Rien"}),
        "categorie_llm": a.llm_categorie.map(LIB).fillna(""), "categorie_humaine": a.a1_categorie.map(LIB).fillna("")})
    for outil in ["llm", "detoxify"]:
        annot[f"resultat_{outil}"] = [
            ("Vrai positif" if p == "Alerte" else "Oubli") if h == "Tactique" else
            ("Fausse alerte" if p == "Alerte" else "Vrai négatif")
            for h, p in zip(annot.reference_humaine, annot[outil])]
    ev = (ANNOT / "resultats_evaluation.txt").read_text(encoding="utf-8")
    nb = lambda motif: float(re.search(motif, ev).group(1))  # noqa: E731
    evalu = pd.DataFrame([
        ("LLM", "Précision", nb(r"LLM\s+: precision ([\d.]+)")),
        ("LLM", "Rappel", nb(r"LLM\s+: precision [\d.]+\s+rappel ([\d.]+)")),
        ("Detoxify", "Précision", nb(r"Detoxify\s+: precision ([\d.]+)")),
        ("Detoxify", "Rappel", nb(r"Detoxify\s+: precision [\d.]+\s+rappel ([\d.]+)")),
        ("LLM gravité 3", "Précision", nb(r"gravite 3 ([\d.]+)")),
        ("LLM gravité 2", "Précision", nb(r"gravite 2 ([\d.]+)")),
        ("LLM gravité 1", "Précision", nb(r"gravite 1 ([\d.]+)")),
        ("Humains", "Kappa de Cohen", nb(r"kappa de Cohen ([\d.]+)")),
    ], columns=["outil", "mesure", "valeur"])

    feuilles = {"Interrogatoires": inter, "Tactiques": tact, "Categories": cats, "Repliques_role": rr,
                "Qualite": qual, "Decisions": decs, "Annotation": annot, "Evaluation": evalu}
    OUT.parent.mkdir(exist_ok=True)
    with pd.ExcelWriter(OUT, engine="openpyxl") as w:
        for nom, df in feuilles.items():
            df.to_excel(w, sheet_name=nom, index=False)
    # chaque feuille devient un « Tableau » Excel nomme (Power BI le propose directement a l'import)
    wb = load_workbook(OUT)
    for nom, df in feuilles.items():
        ws = wb[nom]
        ref = f"A1:{ws.cell(row=len(df) + 1, column=len(df.columns)).coordinate}"
        tab = Table(displayName=f"T_{nom}", ref=ref)
        tab.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showRowStripes=True)
        ws.add_table(tab)
        for c in ws[1]:
            c.font = Font(bold=True, color="FFFFFF")
            c.fill = PatternFill("solid", fgColor="0A1A33")
        for col in ws.columns:
            largeur = min(60, max(10, max(len(str(c.value or "")) for c in col[:50]) + 2))
            ws.column_dimensions[col[0].column_letter].width = largeur
        ws.freeze_panes = "A2"
    wb.save(OUT)
    for nom, df in feuilles.items():
        print(f"{nom:16s} {len(df):5d} lignes, {len(df.columns):2d} colonnes")
    print("->", OUT)


if __name__ == "__main__":
    main()
