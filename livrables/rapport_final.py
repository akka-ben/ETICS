"""Projet ETICS - rapport final (Word) avec les chiffres definitifs de bd/.
Usage (depuis Projet_Etics_BD/Projet_Etics_BD) : ~/venvs/etics/bin/python livrables/rapport_final.py
Sortie : livrables/Rapport_final_ETICS.docx (figures : livrables/figures.py)."""
from pathlib import Path

import pandas as pd
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
BD, FIG = ROOT / "bd", ROOT / "livrables" / "figures"
SORTIE = ROOT / "livrables" / "Rapport_final_ETICS.docx"
BLEU = RGBColor(0x1E, 0x3A, 0x5F)

# ---------- chiffres (tous recalcules depuis bd/) ----------
docs = pd.read_csv(BD / "documents.csv")
locs = pd.read_csv(BD / "locuteurs.csv")
reps = pd.read_csv(BD / "repliques.csv", usecols=["doc_id", "locuteur", "role"])
pbq = pd.read_csv(BD / "problemes_qualite.csv")
decs = pd.read_csv(BD / "decisions.csv")
roles = pd.read_csv(BD / "roles_llm.csv")
fiches = pd.read_csv(BD / "fiches_llm.csv")
tox = pd.read_csv(BD / "toxicite_documents.csv")
tac = pd.read_csv(BD / "tactiques_llm.csv")
fen = pd.read_csv(BD / "fenetres_llm.csv")
dfi = pd.read_csv(BD / "decision_finale.csv")
interro = docs[docs.type_document == "interrogatoire"]
N_REP = len(reps)
rep_final = reps.merge(roles[["doc_id", "locuteur", "role_final"]], on=["doc_id", "locuteur"], how="left")
V = dfi.verdict_final.value_counts()
llm_seul = dfi.gravite_max.fillna(0).astype(int).map(lambda g: "toxique" if g == 3 else "mauvais" if g == 2 else "bon")
VL, VD = llm_seul.value_counts(), tox.verdict.value_counts()
anc = pd.read_csv(ROOT / "annotation" / "decision_finale_regle_v1.csv")
VA = anc.verdict_final.value_counts()
detox_seul = sorted(anc[(anc.verdict_final == "toxique") & (anc.gravite_max.fillna(0) < 3)].doc_id)
EVAL = (ROOT / "annotation" / "resultats_evaluation.txt").read_text()
accord_hors_inconnu = roles[roles.role_regles != "inconnu"]
taux_accord = (accord_hors_inconnu.role_regles == accord_hors_inconnu.role_llm).mean()


def n(x):
    return f"{int(x):,}".replace(",", " ")


# ---------- mise en forme ----------
doc = Document()
sec = doc.sections[0]
sec.page_height, sec.page_width = Cm(29.7), Cm(21)
for m in ("left_margin", "right_margin"):
    setattr(sec, m, Cm(2.3))
sec.top_margin = sec.bottom_margin = Cm(2.2)
st = doc.styles["Normal"]
st.font.name, st.font.size = "Calibri", Pt(11)
st.paragraph_format.space_after = Pt(6)
st.paragraph_format.line_spacing = 1.12
for niveau, taille in [(1, 16), (2, 13), (3, 11.5)]:
    h = doc.styles[f"Heading {niveau}"]
    h.font.name, h.font.size, h.font.color.rgb, h.font.bold = "Calibri", Pt(taille), BLEU, True
    h.paragraph_format.space_before = Pt(14 if niveau == 1 else 10)
    h.paragraph_format.space_after = Pt(6)


def p(texte, gras=False, italique=False, centre=False, taille=None, couleur=None, apres=None):
    para = doc.add_paragraph()
    r = para.add_run(texte)
    r.bold, r.italic = gras, italique
    if taille:
        r.font.size = Pt(taille)
    if couleur:
        r.font.color.rgb = couleur
    if centre:
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    else:
        para.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if apres is not None:
        para.paragraph_format.space_after = Pt(apres)
    return para


def puces(items):
    for it in items:
        para = doc.add_paragraph(style="List Bullet")
        para.add_run(it)
        para.paragraph_format.space_after = Pt(2)


def ombrer(cellule, couleur):
    tc = cellule._tc.get_or_add_tcPr()
    sh = OxmlElement("w:shd")
    sh.set(qn("w:val"), "clear")
    sh.set(qn("w:color"), "auto")
    sh.set(qn("w:fill"), couleur)
    tc.append(sh)


def tableau(entetes, lignes, legende=None, largeurs=None):
    if legende:
        lg = p(legende, italique=True, centre=True, taille=9.5, apres=2)
        lg.paragraph_format.keep_with_next = True
    t = doc.add_table(rows=1, cols=len(entetes))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for c, e in zip(t.rows[0].cells, entetes):
        c.text = ""
        r = c.paragraphs[0].add_run(e)
        r.bold, r.font.size, r.font.color.rgb = True, Pt(9.5), RGBColor(255, 255, 255)
        ombrer(c, "1E3A5F")
    for i, ligne in enumerate(lignes):
        cells = t.add_row().cells
        for c, v in zip(cells, ligne):
            c.text = ""
            r = c.paragraphs[0].add_run(str(v))
            r.font.size = Pt(9.5)
            if i % 2:
                ombrer(c, "EEF2F7")
    if largeurs:
        t.autofit = False
        for gc, w in zip(t._tbl.tblGrid.findall(qn("w:gridCol")), largeurs):
            gc.set(qn("w:w"), str(int(w * 567)))
        for row in t.rows:
            for c, w in zip(row.cells, largeurs):
                c.width = Cm(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def figure(fichier, legende, largeur=16):
    doc.add_picture(str(FIG / fichier), width=Cm(largeur))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    p(legende, italique=True, centre=True, taille=9.5)


def saut():
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


# pied de page avec numero
pied = sec.footer.paragraphs[0]
pied.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = pied.add_run("Groupe P02 — ETICS — M2 EID2 2026-2027 — page ")
r.font.size = Pt(8.5)
for code in ("begin", None, "end"):
    run = pied.add_run()
    run.font.size = Pt(8.5)
    if code is None:
        it = OxmlElement("w:instrText")
        it.set(qn("xml:space"), "preserve")
        it.text = "PAGE"
        run._r.append(it)
    else:
        fc = OxmlElement("w:fldChar")
        fc.set(qn("w:fldCharType"), code)
        run._r.append(fc)

# ---------- page de titre ----------
for t, kw in [("UNIVERSITÉ SORBONNE PARIS NORD", dict(gras=True, taille=13)),
              ("Institut Galilée", dict(taille=12)),
              ("Master 2 Informatique : Exploration Informatique des Données et Décisionnel (EID2)", dict(taille=11)),
              ("Année universitaire 2026 – 2027", dict(taille=11, apres=60))]:
    p(t, centre=True, **kw)
p("RAPPORT FINAL", gras=True, centre=True, taille=14, couleur=BLEU)
p("ETICS : DÉTECTION DE LA TOXICITÉ ÉTHIQUE DANS DES INTERROGATOIRES DE POLICE", gras=True, centre=True,
  taille=20, couleur=BLEU)
p("Des documents judiciaires non structurés vers une base Oracle et un verdict expliqué", italique=True,
  centre=True, taille=12, apres=30)
chiffres = doc.add_table(rows=2, cols=4)
chiffres.alignment = WD_TABLE_ALIGNMENT.CENTER
for i, (v, lib) in enumerate([("70", "documents PDF"), (n(N_REP), "répliques extraites"),
                              ("13", "tables Oracle"), ("41", "interrogatoires jugés")]):
    a, b = chiffres.cell(0, i), chiffres.cell(1, i)
    a.text, b.text = "", ""
    ra = a.paragraphs[0].add_run(v)
    ra.bold, ra.font.size, ra.font.color.rgb = True, Pt(22), BLEU
    a.paragraphs[0].alignment = b.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
    b.paragraphs[0].add_run(lib).font.size = Pt(10)
p("", apres=30)
p("GROUPE DE TRAVAIL : P02", gras=True, centre=True, taille=12)
for nom in ["Anas Elkhabbaz", "Hajar Bitari", "Mohammed Benakka Ouayad", "Marouane Zaid", "Sabrina Zeghoud",
            "Aya Sindel"]:
    p(nom, centre=True, apres=0)
p("", apres=20)
p("Enseignant responsable : Dr Faouzi Boufarès", centre=True)
p("Version du 5 décembre 2026", centre=True, italique=True, taille=10)
saut()

# ---------- resume ----------
doc.add_heading("Résumé", 1)
p(f"Le sujet ETICS demande de passer de documents non structurés à des données structurées, puis de dire si "
  f"chaque document est toxique. Nous l'avons appliqué à des transcriptions d'interrogatoires de police "
  f"américains. À partir de 70 PDF publics (41 interrogatoires, 29 décisions de justice), notre chaîne lit le "
  f"texte (avec un OCR local pour les scans), le découpe en {n(N_REP)} répliques attribuées à {len(locs)} "
  f"locuteurs, et charge le tout dans une base Oracle de 13 tables à l'aide de jobs Talend qui appliquent "
  f"70 règles de contrôle.")
p(f"Pour juger un interrogatoire, nous combinons deux outils. Detoxify, un modèle de modération exécuté en local, "
  f"mesure la toxicité verbale de chaque réplique. Un grand modèle de langage (LLM, Gemini) lit les répliques par "
  f"fenêtres de 25 et repère huit tactiques contraires à l'éthique (menace, fausse promesse, bluff sur les "
  f"preuves…), avec une gravité de 1 à 3 et une justification. Sur les 41 interrogatoires, le LLM relève "
  f"{len(tac)} tactiques.")
p("Deux membres du groupe ont annoté à l'aveugle 150 répliques d'enquêteurs. Ils sont d'accord entre eux dans "
  "93 % des cas (kappa de Cohen 0,85). Par rapport à leur jugement, le LLM a une précision de 70 % (90 % pour "
  "ses alertes graves) et un rappel de 81 % ; Detoxify n'a qu'une précision de 23 %. Nous avons donc fixé la "
  f"règle : le verdict vient du LLM, Detoxify ne sert que d'alerte. Verdict final : {V.get('toxique', 0)} "
  f"interrogatoires toxiques, {V.get('mauvais', 0)} mauvais et {V.get('bon', 0)} bons (l'ancienne règle, qui "
  f"faisait aussi décider Detoxify, donnait {VA.get('toxique', 0)} toxiques).")
p("Le cœur du projet est un agent (analyser_pdf.py) qui prend un PDF d'interrogatoire en entrée et rend un "
  "verdict expliqué : phrases en cause, catégorie, gravité. Une application web (Streamlit) permet de l'utiliser "
  "sans ligne de commande.")

doc.add_heading("Table des matières", 1)
for ligne in ["1. Introduction", "2. Corpus", "3. Extraction et structuration", "4. Base de données Oracle",
              "5. Chargement et qualité des données avec Talend", "6. Structuration par le LLM : fiches et rôles",
              "7. Décision de toxicité", "8. Résultats sur le corpus", "9. L'agent : un PDF en entrée, un verdict "
              "en sortie", "10. Application web", "11. Évaluation par annotation humaine",
              "12. Limites", "13. Conclusion et suite", "Références",
              "Annexe A. Tables de la base", "Annexe B. Règles de contrôle ajoutées au dictionnaire",
              "Annexe C. Reproduire les résultats"]:
    p(ligne, apres=1)
saut()

# ---------- 1 introduction ----------
doc.add_heading("1. Introduction", 1)
p("Le sujet ETICS propose d'étudier la toxicité dans différents types d'écrits en tenant compte de leur contexte. "
  "Il comporte deux objectifs : construire une base structurée à partir de documents bruts, puis décider pour "
  "chaque document s'il pose un problème éthique. L'énoncé évoque aussi les notions de LLM, d'agent, de chatbot "
  "et de RAG, ainsi qu'une partie d'exploitation des résultats.")
p("Nous avons choisi l'interrogatoire de police, où le déséquilibre entre les deux parties est très marqué. "
  "L'enquêteur décide du cadre, de la durée et des informations qu'il dévoile ; la personne interrogée est souvent "
  "fatiguée, inquiète et parfois sans avocat. Une pratique peut alors rester légale tout en étant discutable : "
  "menaces voilées, promesses qui ne seront pas tenues, bluff sur les preuves [1, 2].")
p("Notre question : à partir de la seule transcription, peut-on repérer dans les paroles de l'enquêteur des "
  "menaces, de l'intimidation ou une pression contraire à l'éthique ? Nous jugeons uniquement l'enquêteur. Une "
  "personne qui raconte un crime emploie des mots violents, mais cela ne dit rien de la manière dont elle a été "
  "interrogée.")
p("Exemple concret. Dans l'affaire Glossip (INT010), l'enquêteur dit au suspect « you're going home tonight » "
  "(« tu rentres chez toi ce soir ») si celui-ci coopère. Aucun mot n'est agressif, et un filtre de vocabulaire ne "
  "voit rien. Le LLM, lui, reconnaît une promesse de libération conditionnée à l'aveu : fausse promesse, gravité 3.")
figure("chaine.png", "Figure 1 – Chaîne de traitement. Les étapes encadrées en gras font appel au LLM.")

# ---------- 2 corpus ----------
doc.add_heading("2. Corpus", 1)
p("Nous avons écarté le corpus C.R.I.M.E. (transcriptions déjà livrées en tableau, sans indication du locuteur) "
  "pour partir de vrais documents bruts. Les PDF viennent de DocumentCloud, où rédactions et tribunaux publient "
  "des pièces d'affaires réelles. Le script 01_collecte_documents.py les télécharge par l'API, vérifie chaque "
  "fichier (signature PDF, fichier non vide, écriture atomique) et tient un catalogue de 14 champs.")
tableau(["Type de document", "Identifiants", "Nombre", "Pages"],
        [["Transcriptions d'interrogatoires", "INT001 à INT041", 41, n(interro.nb_pages.sum())],
         ["Décisions et requêtes judiciaires", "DEC001 à DEC029", 29,
          n(docs[docs.type_document == "decision"].nb_pages.sum())],
         ["Total", "", 70, n(docs.nb_pages.sum())]],
        "Tableau 1 – Composition du corpus.", [6.5, 4, 2.2, 2.2])
p("Les interrogatoires concernent surtout des suspects (affaires Kouri Richins, Richard Glossip, Reality Winner…), "
  "mais aussi des témoins et des policiers. Les décisions portent sur la recevabilité d'aveux (motion to suppress) "
  "et servent de référence juridique ; elles ne concernent pas les mêmes affaires que nos interrogatoires.")

# ---------- 3 extraction ----------
doc.add_heading("3. Extraction et structuration", 1)
p("Le script 02_extraction_bd.py transforme chaque PDF en lignes de tables : un document, ses locuteurs, ses "
  "répliques, et pour les décisions, l'issue de la requête.")
doc.add_heading("3.1 Lecture du texte et OCR local", 2)
nb_ocr = int((docs.methode_extraction == "OCR local tesseract (PDF scanne)").sum())
p(f"La couche de texte est lue avec PyMuPDF. Quand elle contient moins de 300 caractères par page, le document "
  f"est un scan. Dans le rapport d'avancement, nous utilisions alors l'OCR fourni par DocumentCloud, de mauvaise "
  f"qualité. Nous refaisons désormais l'OCR en local avec Tesseract (300 dpi, mode --psm 6, ligne par ligne), "
  f"ce qui garde ensemble le nom du locuteur et son texte. {nb_ocr} documents sur 70 sont lus de cette façon "
  f"(script ocr_local.py).")
p("Le gain est net. INT010 passe de 142 à 968 répliques ; INT032, qui n'était qu'une suite de 366 blocs sans "
  "locuteur, donne 2 044 répliques réparties entre 5 locuteurs ; INT012, sans aucun texte lisible au départ, "
  "donne 2 454 répliques.")
doc.add_heading("3.2 Nettoyage et découpage en répliques", 2)
p("Le nettoyage retire, par expressions régulières, les en-têtes de dossier, la pagination et les numéros de "
  "ligne, sans supprimer une ligne pour la seule raison qu'elle est en majuscules. Le découpage essaie plusieurs "
  "formats et garde celui qui donne le plus de tours de parole :")
fmt = interro.format_transcription.value_counts()
tableau(["Format reconnu", "Exemple", "Interrogatoires"],
        [["NOM: texte", "DETECTIVE WOODY: Kouri?", fmt.get("NOM: texte", 0)],
         ["Q/A", "Q. Where were you?  A. At home.", fmt.get("Q/A", 0)],
         ["NOM texte (sans deux-points)", "MAHONEY Where were you", fmt.get("NOM texte (sans deux-points)", 0)],
         ["Blocs sans locuteur", "texte gardé en blocs de 60 mots", fmt.get("aucun locuteur detecte (blocs)", 0)]],
        "Tableau 2 – Formats de transcription.", [5, 6.5, 3])
p("Le format « NOM texte » est un dernier recours ajouté pour les scans : il n'est utilisé que si les autres "
  "formats trouvent moins de 2 locuteurs ou trop peu de répliques, et seulement si la longueur moyenne reste "
  "sous 120 mots par réplique, pour ne pas prendre un mot en majuscules pour un nom. Les répliques Q/A que "
  "l'OCR avait fusionnées (« Q: » lu « QI ») sont aussi corrigées : 368 répliques fusionnées avant, 1 après.")
doc.add_heading("3.3 Attribution des rôles par des règles", 2)
p("Pour chaque locuteur, des règles cherchent un titre (detective, officer, agent), le nom de la personne dans "
  "le titre du document, puis la part de questions (au moins 35 % des répliques pour être enquêteur). Exemple : "
  "dans INT008, 41 % des répliques du détective Woody sont des questions, contre 9 % pour Kouri Richins. Ces "
  "règles se trompent sur les abréviations (RW, SAT, CK) ; le LLM les complète (section 6).")
doc.add_heading("3.4 Documents judiciaires", 2)
iss = decs.issue_requete.value_counts()
p(f"Pour les décisions, l'issue est lue d'abord dans l'en-tête (« ORDER DENYING MOTION TO SUPPRESS »), puis dans "
  f"le texte. Résultat sur les {len(decs)} décisions retenues (DEC016 est un doublon de DEC010) : "
  f"{iss.get('rejetee', 0)} requêtes rejetées, {iss.get('partielle', 0)} partielles, {iss.get('reportee', 0)} "
  f"reportées, {iss.get('accordee', 0)} accordée et {iss.get('sans objet (requete)', 0)} requêtes sans décision.")
doc.add_heading("3.5 Résultat de l'extraction", 2)
rf = rep_final.role_final.value_counts()
tableau(["Mesure", "Valeur"],
        [["Documents exploitables", f"{int(docs.exploitable.sum())} / 70 (DEC016 doublon)"],
         ["Interrogatoires avec répliques", reps.doc_id.nunique()],
         ["Locuteurs (par document)", len(locs)],
         ["Répliques", n(N_REP)],
         ["  dont enquêteur (rôle final)", n(rf.get("enqueteur", 0))],
         ["  dont personne interrogée", n(rf.get("interroge", 0))],
         ["  dont avocat / autre / inconnu",
          f"{n(rf.get('avocat', 0))} / {n(rf.get('autre', 0))} / {n(rf.get('inconnu', 0))}"],
         ["Mots dans les interrogatoires", n(interro.nb_mots.sum())],
         ["Problèmes de qualité enregistrés", len(pbq)]],
        "Tableau 3 – Données extraites (état final, 5 décembre 2026).", [8, 6])
p("Par rapport au rapport d'avancement (17 549 répliques, 123 locuteurs), la correction du découpage Q/A, l'OCR "
  "local et le nouveau format ont fait passer le corpus à 30 893 répliques et 145 locuteurs. Les interrogatoires "
  "non scannés sont restés identiques, ce qui montre que les corrections n'ont rien abîmé.")

# ---------- 4 Oracle ----------
doc.add_heading("4. Base de données Oracle", 1)
p("Les données sont stockées dans le schéma ETICS d'une base Oracle Database Free (service FREEPDB1, conteneur "
  "Docker). La base compte 13 tables : 5 tables documentaires, 6 tables de résultats d'analyse et 2 tables "
  "techniques ajoutées pour le chargement (annexe A).")
p("La table DOCUMENTS est au centre. Le texte n'y est pas stocké d'un bloc : il est découpé dans REPLIQUES, une "
  "ligne par prise de parole, ce qui permet d'interroger directement « toutes les répliques des enquêteurs de "
  "tel document ». La clé de LOCUTEURS est le couple (doc_id, locuteur), car un même nom peut désigner deux "
  "personnes différentes dans deux documents. Les clés étrangères empêchent une réplique sans document ou sans "
  "locuteur ; des contraintes CHECK limitent les listes de valeurs (type de document, verdict, catégorie de "
  "tactique, gravité de 1 à 3).")
p("Le schéma a évolué pendant le projet, par scripts qui ne suppriment rien : table REJETS_CHARGEMENT et "
  "METADONNEES (03), colonnes Detoxify (05), rôle final (06), catégorie affirmation_preuves (07), taille des "
  "colonnes de modèle (08). Le script 01_schema.sql, qui recrée toutes les tables, n'est plus jamais relancé.")

# ---------- 5 Talend ----------
doc.add_heading("5. Chargement et qualité des données avec Talend", 1)
p("Le chargement par un script SQL généré (script 04) a été remplacé par des jobs Talend Open Studio 8. Chaque "
  "job lit un fichier CSV, applique les règles du dictionnaire de données dans un tMap, écrit les lignes valides "
  "dans Oracle et envoie les lignes refusées dans la table REJETS_CHARGEMENT avec le nom de la règle violée. "
  "Exemple : une fiche dont la date vaut « 08-06 » est refusée par la règle R_FIC_DATE_01 (date incomplète).")
tableau(["Job", "Table chargée", "Règles"],
        [["ETICS_00_Vider", "vide les tables, enfants puis parents", "—"],
         ["ETICS_01_Documents", "DOCUMENTS", "16 (R_DOC_*)"],
         ["ETICS_02_Locuteurs / 03_Repliques", "LOCUTEURS, REPLIQUES (texte en CLOB)", "7 + 7"],
         ["ETICS_04_Decisions / 05_Problemes", "DECISIONS, PROBLEMES_QUALITE", "6 + 2"],
         ["ETICS_06_Metadonnees", "METADONNEES", "5 (R_MET_*)"],
         ["ETICS_07_Fiches / 08_Roles", "FICHES_LLM, ROLES_LLM", "5 + 5"],
         ["ETICS_09_Moderation / 11_Toxicite", "MODERATION_REPLIQUES, TOXICITE_DOCUMENTS", "4 + 4"],
         ["ETICS_12_Tactiques / 13_Decision_finale", "TACTIQUES_LLM, DECISION_FINALE", "5 + 4"],
         ["ETICS_10_Principal", "enchaîne tous les jobs (tRunJob)", "70 au total"],
         ["ETICS_20_Demo_Rejets", "démonstration sur l'ancien état des données", "70 rejets attendus"]],
        "Tableau 4 – Jobs Talend.", [6, 6.5, 2.5])
p("Le dictionnaire de données compte 84 règles pour les 5 tables documentaires : 38 sont garanties par le schéma "
  "(types, clés, NOT NULL, listes), 46 demandent un contrôle. Ces 46 contrôles sont écrits en SQL dans "
  "oracle/04_controles_qualite.sql, sous forme d'une vue V_CONTROLES_QUALITE qui renvoie une ligne par "
  "violation. Sur la base chargée le 3 décembre, les 46 contrôles renvoient 0 ligne ; un test avec des erreurs "
  "volontaires (puis annulation) a bien déclenché 9 règles différentes. Les règles des nouvelles tables sont "
  "listées en annexe B.")
p("La démonstration ETICS_20 applique les contrôles à l'ancien état des données, où les chemins étaient écrits "
  "pour Windows : les 70 documents sont rejetés par R_DOC_FICHIERLOCAL_02, et rien n'est écrit dans Oracle. "
  "Elle montre que les contrôles arrêtent bien une erreur avant qu'elle n'entre dans la base.")
doc.add_heading("Problèmes de qualité enregistrés", 3)
p("Plutôt que d'écarter les documents difficiles, chaque difficulté est enregistrée dans PROBLEMES_QUALITE :")
tableau(["Problème", "Nombre", "Traitement"],
        [[k, v, {"PDF scanne sans texte": "OCR local Tesseract",
                 "locuteurs abreges": "rôle confirmé par le LLM",
                 "locuteurs non identifies": "blocs, verdict de fiabilité faible",
                 "passages caviardes": "laissés en l'état",
                 "alternance Q/A douteuse": "signalé (INT001, INT041)",
                 "repliques fusionnees": "1 restante (INT005)",
                 "doublon": "DEC016 non exploitable"}.get(k, "")] for k, v in pbq.probleme.value_counts().items()],
        "Tableau 5 – Problèmes de qualité.", [5.5, 2, 7])

# ---------- 6 LLM fiches et roles ----------
doc.add_heading("6. Structuration par le LLM : fiches et rôles", 1)
p("Nous utilisons Gemini (Google) par son interface compatible OpenAI, avec une température nulle et une réponse "
  "imposée au format JSON. La consigne interdit d'inventer : un champ absent du texte reste vide. Pour finir le "
  "projet avec les quotas gratuits, le script bascule automatiquement vers un autre modèle gratuit après deux "
  "refus de quota ; chaque ligne produite garde le nom du modèle réellement utilisé.")
doc.add_heading("6.1 Fiche par interrogatoire (script 05)", 2)
stat = fiches.statut_personne.value_counts()
p(f"Pour chaque interrogatoire, le LLM lit le titre, les étiquettes de locuteurs et le début de la transcription, "
  f"puis remplit une fiche : personne interrogée, statut, agence, date, infraction, lecture des droits Miranda, "
  f"avocat demandé ou présent, résumé. Résultat : {len(fiches)} fiches ; statut : "
  f"{', '.join(f'{v} {k}' for k, v in stat.items())}. Exemple d'erreur relevée : pour INT028, la personne "
  f"interrogée vaut « Sunset Bay », qui est le titre du document ; la fiche est refusée au chargement par la règle "
  f"de date.")
doc.add_heading("6.2 Rôle final de chaque locuteur", 2)
src = roles.source_role_final.value_counts()
p(f"Le LLM propose aussi un rôle par locuteur. Règles et LLM sont d'accord pour {taux_accord:.0%} des locuteurs "
  f"identifiés. Les désaccords ont été vérifiés à la main, en lisant des extraits : le LLM avait raison pour CK "
  f"(Carrie Kain, interrogée, INT015) ou TROUTNER (enquêteur, INT021) ; les règles avaient raison pour LD "
  f"(Lemaricus Davidson, interrogé, INT006). Au total, {src.get('accord', 0)} rôles viennent de l'accord et "
  f"{src.get('verification', 0)} d'une vérification.")
p("De ces vérifications, nous avons tiré la règle utilisée par l'agent : si les deux sources sont d'accord, on "
  "garde ce rôle ; si les règles disent « enquêteur » et le LLM « autre » ou « avocat », on garde enquêteur ; "
  "sinon on suit le LLM. Cette règle retrouve 94 % des rôles vérifiés à la main, contre 77 % pour les règles "
  "seules et 85 % pour le LLM seul.")

# ---------- 7 decision ----------
doc.add_heading("7. Décision de toxicité", 1)
p("La décision porte sur chaque interrogatoire et ne regarde que les répliques des enquêteurs (rôle final). "
  "La toxicité qui nous intéresse a deux formes, d'où deux outils.")
doc.add_heading("7.1 Toxicité verbale : Detoxify (script 03)", 2)
p(f"Detoxify (version « unbiased ») est un modèle de modération libre exécuté en local sur la puce du Mac, sans "
  f"coût ni quota. Il donne 7 scores entre 0 et 1 par réplique : toxicité, toxicité sévère, obscénité, attaque "
  f"identitaire, insulte, menace, contenu sexuel. Les {n(N_REP)} répliques ont été notées. Il a remplacé "
  f"omni-moderation d'OpenAI, prévu au départ, pour rester gratuit.")
p("Sa limite est apparue tout de suite : les scores forts viennent surtout de jurons ou de mots repris du suspect "
  "(« they're idiots »), et les « menaces » détectées sont souvent des récits (« You start punching her in the "
  "face »). Detoxify voit les mots, pas l'intention.")
doc.add_heading("7.2 Tactiques non éthiques : le LLM (script 06)", 2)
p(f"Le LLM lit les répliques par fenêtres de 25, pour avoir le contexte ; seules les répliques d'enquêteurs sont "
  f"marquées « à juger ». Pour chaque tactique trouvée, il renvoie la catégorie, la gravité, une justification "
  f"en français et une courte citation. {n(len(fen))} fenêtres ont été analysées. La grille compte huit "
  f"tactiques, inspirées des manuels d'interrogatoire [1], de leurs critiques [2, 3] et des critères des juges :")
tableau(["Tactique", "Exemple tiré du corpus", "Gravité"],
        [["Menace", "« if we're going to have a problem… » (INT002)", "3"],
         ["Fausse promesse", "« you're going home tonight » (INT010)", "3 si libération ou clémence"],
         ["Non-respect des droits", "« Guilty people don't need lawyers » (INT017)", "3 si avocat ou silence refusé"],
         ["Discrimination", "« Are you gay or are any of your friends gay? » (INT019)", "3"],
         ["Bluff sur les preuves", "« There's so much data… 57 witnesses » (INT017)", "2 au maximum"],
         ["Minimisation", "« you did what you had to do to protect your family » (INT021)", "1 ou 2"],
         ["Pression psychologique", "insistance, culpabilisation", "1 ou 2"],
         ["Humiliation / insulte", "moqueries, insultes", "1 à 3"]],
        "Tableau 6 – Grille des huit tactiques.", [4, 8, 3.5])
p("La consigne a été corrigée trois fois sur INT017 avant le passage complet. Elle précise ce qui n'est pas une "
  "tactique (« Look at me », une question insistante, confronter à un témoignage précis) et demande, dans le "
  "doute, de ne rien signaler. Le nombre de tactiques d'INT017 est passé de 41 à 70 puis 55, et les deux cas de "
  "gravité 3 sont restés stables d'un essai à l'autre.")
doc.add_heading("7.3 Règle de décision", 2)
tableau(["Verdict", "LLM (tactiques) : décide", "Detoxify (enquêteurs) : alerte"],
        [["Toxique", "au moins une tactique de gravité 3", "alerte si une réplique ≥ 0,5"],
         ["Mauvais", "au moins une tactique de gravité 2", "alerte si une réplique ≥ 0,2"],
         ["Bon", "aucune tactique de gravité 2 ou 3", "—"]],
        "Tableau 7 – Règle de décision finale (fixée après l'annotation, section 11).", [3, 6, 6])
p("Au départ, la règle faisait décider les deux outils : un seul score Detoxify ≥ 0,5 suffisait à rendre un "
  "interrogatoire toxique. L'annotation humaine (section 11) a montré que Detoxify se trompe trois fois sur "
  "quatre. Le verdict vient donc maintenant du LLM seul ; le verdict Detoxify est conservé dans la base "
  "(colonne verdict_moderation) comme alerte, pour relire les répliques concernées. Une tactique de gravité 1 "
  "ne change pas le verdict (précision de 50 % seulement). Un interrogatoire sans enquêteur identifié est jugé "
  "sur toutes ses répliques, avec une fiabilité faible.")

# ---------- 8 resultats ----------
doc.add_heading("8. Résultats sur le corpus", 1)
p(f"Les 41 interrogatoires ont été analysés entièrement (4 décembre 2026). Verdict final : "
  f"{V.get('toxique', 0)} toxiques, {V.get('mauvais', 0)} mauvais, {V.get('bon', 0)} bons.")
figure("verdicts.png", "Figure 2 – Verdicts selon la règle : règle finale (LLM), ancienne règle (LLM ou "
       "Detoxify), Detoxify seul.", 15)
p(f"Les deux outils ne disent pas la même chose. Avec l'ancienne règle, {VA.get('toxique', 0)} interrogatoires "
  f"étaient toxiques ; {len(detox_seul)} d'entre eux ({', '.join(detox_seul)}) ne l'étaient qu'à cause de "
  f"Detoxify, sans aucune tactique de gravité 3, à cause de jurons. L'annotation ayant confirmé que ce sont des "
  f"faux positifs, ils ne sont plus toxiques avec la règle finale. À l'inverse, INT016 et INT030 sont « bons » "
  f"pour Detoxify mais toxiques pour le LLM, qui y voit des tactiques graves dites poliment.")
ct = pd.crosstab(tac.categorie, tac.gravite).reindex(columns=[1, 2, 3], fill_value=0)
ct["total"] = ct.sum(axis=1)
ct = ct.sort_values("total", ascending=False)
figure("tactiques.png", f"Figure 3 – Les {len(tac)} tactiques repérées, par catégorie et gravité.", 15)
p(f"Les tactiques les plus fréquentes sont la pression psychologique ({ct.loc['pression_psychologique', 'total']}), "
  f"le bluff sur les preuves ({ct.loc['affirmation_preuves', 'total']}), la minimisation "
  f"({ct.loc['minimisation', 'total']}) et la fausse promesse ({ct.loc['fausse_promesse', 'total']}). C'est le "
  f"profil de la méthode Reid [1] : minimiser les faits, présumer la culpabilité, exagérer les preuves. Les "
  f"tactiques graves (gravité 3) sont surtout des fausses promesses ({ct.loc['fausse_promesse', 3]}) et des "
  f"menaces ({ct.loc['menace', 3]}). {tac.doc_id.nunique()} interrogatoires sur 41 contiennent au moins une "
  f"tactique.")
mods = tac.modele.value_counts()
p("Modèles utilisés pour les tactiques : " + ", ".join(f"{k} ({v})" for k, v in mods.items()) + ". Le corpus "
  "a donc été jugé par plusieurs modèles, ce qui ajoute de la variabilité : INT008, jugé bon avec "
  "gemini-3.5-flash-lite, devient mauvais avec gemini-3.1-flash-lite (deux bluffs de gravité 2).")
top = dfi.sort_values("nb_tactiques", ascending=False).head(8)
COURT = {"pression_psychologique": "pression", "affirmation_preuves": "bluff preuves", "minimisation": "minimisation",
         "fausse_promesse": "fausse promesse", "menace": "menace", "humiliation_insulte": "humiliation",
         "non_respect_droits": "droits", "discrimination": "discrimination"}


def principales(doc_id):
    vc = tac[tac.doc_id == doc_id].categorie.value_counts().head(3)
    return ", ".join(f"{COURT[k]} ({v})" for k, v in vc.items())


tableau(["Document", "Verdict", "Tactiques", "Gravité 3", "Principales tactiques"],
        [[r.doc_id, r.verdict_final, int(r.nb_tactiques), int(r.nb_tactiques_graves),
          principales(r.doc_id)] for r in top.itertuples()],
        "Tableau 8 – Les huit interrogatoires où le LLM repère le plus de tactiques.", [2.2, 1.8, 2, 2, 8])

# ---------- 9 agent ----------
doc.add_heading("9. L'agent : un PDF en entrée, un verdict en sortie", 1)
p("Le script analyser_pdf.py est le système demandé par le sujet. Il prend un PDF d'interrogatoire, même "
  "inconnu, et enchaîne seul toutes les étapes : lecture (OCR si c'est un scan), découpage en répliques, fiche et "
  "rôles par le LLM, scores Detoxify, tactiques par le LLM, verdict et rapport.")
p("C'est un agent au sens où il examine ses résultats intermédiaires et adapte la suite. Si aucun enquêteur "
  "n'est trouvé, il pose une deuxième question ciblée au LLM sur les rôles ; s'il n'en trouve toujours pas, il "
  "juge toutes les répliques et baisse la fiabilité. Si le quota d'un modèle est épuisé, il passe au suivant. "
  "Il reprend là où il s'était arrêté en cas d'interruption.")
tableau(["Interrogatoire", "Verdict", "Détail", "Durée"],
        [["INT039 (scan)", "bon", "l'OCR local retrouve les locuteurs MAHONEY et RAY ; aucune tactique", "14 s"],
         ["INT008", "mauvais", "2 bluffs sur les preuves de gravité 2", "—"],
         ["INT010 (scan, 87 p.)", "toxique", "19 tactiques dont 5 de gravité 3 ; LLM et Detoxify d'accord", "23 à 53 s"]],
        "Tableau 9 – Essais de l'agent.", [3.2, 2, 8, 2])
p("Sorties dans resultats/<document>/ : rapport.txt (lisible), verdict.json, fiche.json, repliques.csv et "
  "tactiques.csv. Commande : python scripts/analyser_pdf.py mon_interrogatoire.pdf (option --sans-llm pour une "
  "analyse rapide avec Detoxify seul).")

# ---------- 10 application ----------
doc.add_heading("10. Application web", 1)
p("L'application Streamlit (scripts/app_etics.py) rend l'agent utilisable sans ligne de commande. Le premier "
  "onglet permet de déposer un PDF ou d'en choisir un du corpus ; l'analyse s'affiche pas à pas, puis le verdict "
  "apparaît en couleur avec les phrases en cause (catégorie, gravité, citation, justification), les rôles des "
  "locuteurs, les répliques les plus toxiques selon Detoxify, la fiche et des boutons de téléchargement. Le "
  "second onglet présente les verdicts des 41 interrogatoires et le détail de leurs tactiques.")
p("Lancement : streamlit run scripts/app_etics.py, puis ouvrir http://localhost:8501.")

# ---------- 11 evaluation ----------
doc.add_heading("11. Évaluation par annotation humaine", 1)
p("Un score élevé ne prouve pas une pratique contraire à l'éthique : il faut une référence humaine. Le script "
  "07_echantillon_annotation.py a tiré 150 répliques d'enquêteurs dans 28 interrogatoires : 50 signalées par le "
  "LLM, 50 signalées par Detoxify (score ≥ 0,2) et 50 signalées par aucun des deux, au plus 4 par document "
  "(graine 2026, tirage reproductible).")
p("Le fichier annotation/echantillon_annotation.csv montre chaque réplique avec ses 3 répliques de contexte, "
  "sans l'avis des machines, pour ne pas influencer les annotateurs. Deux membres du groupe l'ont annoté "
  "séparément avec la même grille : tactique oui ou non, catégorie, gravité. La commande --evaluer calcule "
  "ensuite l'accord entre annotateurs (kappa de Cohen), puis la précision (part des alertes justes) et le rappel "
  "(part des vrais cas retrouvés) du LLM et de Detoxify.")
doc.add_heading("Résultats", 3)
p("Les deux annotateurs sont d'accord sur la présence d'une tactique pour 140 répliques sur 150 (93 %), soit un "
  "kappa de Cohen de 0,85 : un accord « presque parfait ». La grille est donc claire. Ils choisissent la même "
  "catégorie dans 77 % des cas (kappa 0,68) et la même gravité dans 65 % des cas : la gravité reste la partie "
  "la plus subjective. La référence retenue est « tactique » quand les deux annotateurs disent oui (43 répliques).")
tableau(["Outil", "Précision", "Rappel", "F1", "Vrais / faux positifs, oubliés"],
        [["LLM (tactiques)", "0,70", "0,81", "0,75", "35 / 15, 8 oubliés"],
         ["Detoxify (score ≥ 0,2)", "0,23", "0,33", "0,27", "14 / 46, 29 oubliés"],
         ["LLM ou Detoxify", "0,41", "0,95", "0,57", "41 / 59, 2 oubliés"]],
        "Tableau 10 – Comparaison avec le jugement humain (150 répliques).", [4.2, 2.2, 2, 1.6, 5.5])
figure("evaluation.png", "Figure 4 – Précision et rappel du LLM et de Detoxify par rapport aux annotateurs.", 12)
p("Le LLM est nettement meilleur : quand il signale une tactique, il a raison 7 fois sur 10, et 9 fois sur 10 "
  "pour ses tactiques de gravité 3 (gravité 2 : 0,69 ; gravité 1 : 0,50). Detoxify se trompe 3 fois sur 4 : il "
  "réagit aux jurons, pas aux méthodes. Ajouter Detoxify au LLM retrouve presque toutes les tactiques (rappel "
  "0,95) mais fait chuter la précision à 0,41. Exemples d'erreurs du LLM, rejetées par les deux annotateurs : « Well, that's the "
  "allegation I get. That's why we're here » classé minimisation ; « everybody in this house will take care » "
  "classé menace de gravité 3. "
  "Exemples d'oublis : « Did your mama cry when you punched her? » (pression), vu seulement par Detoxify.")
p("Le LLM donne la même catégorie que l'annotateur 1 dans 77 % des cas et que l'annotateur 2 dans 57 % : il "
  "repère bien qu'il y a une tactique, mais hésite entre pression psychologique, minimisation et bluff, comme "
  "les humains eux-mêmes.")
p("Précaution : l'échantillon contient autant de répliques signalées que non signalées, alors que dans le "
  "corpus les répliques non signalées sont bien plus nombreuses (10 810 contre 491). En pondérant chaque groupe "
  "par sa taille réelle, la précision du LLM reste 0,70, mais son rappel sur tout le corpus est estimé à 0,42 "
  "seulement : 2 tactiques ont été trouvées dans les 50 répliques non signalées, et ce taux de 4 %, appliqué à "
  "10 810 répliques, pèse lourd. Cette estimation est très incertaine (2 cas), mais elle indique que le LLM "
  "manque des tactiques diffuses ; il ne signale que les plus nettes.")
p(f"Décision : le verdict vient du LLM seul ; Detoxify reste une alerte. Résultat : {V.get('toxique', 0)} "
  f"toxiques, {V.get('mauvais', 0)} mauvais, {V.get('bon', 0)} bons. Les chiffres complets sont dans "
  f"annotation/resultats_evaluation.txt et les 10 désaccords entre annotateurs dans annotation/desaccords.csv.")

# ---------- 12 limites ----------
doc.add_heading("12. Limites", 1)
puces([
    "L'évaluation porte sur 150 répliques et 2 annotateurs, étudiants et non juristes ; le rappel du LLM sur "
    "tout le corpus est estimé à 0,42 seulement, avec une grande incertitude : il manque des tactiques diffuses.",
    "Le LLM se trompe parfois. Exemples : une lecture des droits classée « non-respect des droits » (INT005), ou "
    "une question d'un avocat sur une menace passée prise pour une menace (INT041, qui est une audience). Il varie "
    "aussi d'un modèle à l'autre (INT008).",
    "Plusieurs modèles gratuits ont été utilisés pour tenir les quotas : les résultats ne viennent pas d'un modèle "
    "unique.",
    "L'OCR reste imparfait sur certains scans ; 4 interrogatoires restent en blocs sans locuteur (INT026, INT027, "
    "INT031, INT035), donc jugés avec une fiabilité faible.",
    "Une transcription ne rend compte ni du ton ni des silences ; le corpus est petit (41 interrogatoires) et choisi "
    "par des journalistes, souvent pour des affaires médiatisées.",
    "Les documents relèvent du droit américain : un verdict « toxique » n'est pas une décision juridique.",
])

# ---------- 13 conclusion ----------
doc.add_heading("13. Conclusion et suite", 1)
p(f"Nous avons transformé 70 documents judiciaires bruts en une base Oracle de 13 tables, contrôlée par 70 règles "
  f"dans Talend et 46 contrôles SQL. Le corpus compte {n(N_REP)} répliques, chacune rattachée à un locuteur dont "
  f"le rôle a été vérifié. Le système répond à la question du sujet : il prend un PDF d'interrogatoire et dit "
  f"s'il est bon, mauvais ou toxique, en montrant les phrases en cause.")
p("Le principal enseignement est que la toxicité éthique d'un interrogatoire est rarement verbale. Les tactiques "
  "les plus graves sont dites poliment (« tu rentres chez toi ce soir ») ; un modèle de modération ne les voit "
  "pas et réagit au contraire aux jurons. L'annotation humaine l'a mesuré : précision de 70 % pour le LLM, qui lit "
  f"le contexte, contre 23 % pour Detoxify. Le verdict final repose donc sur le LLM : {V.get('toxique', 0)} "
  f"interrogatoires toxiques, {V.get('mauvais', 0)} mauvais et {V.get('bon', 0)} bons.")
p("Suite du travail :")
puces(["discuter les 10 désaccords entre annotateurs et élargir l'annotation aux répliques non signalées, "
       "pour mieux estimer le rappel ;",
       "recharger Oracle avec Talend (ETICS_10_Principal) et relancer les 46 contrôles SQL ;",
       "RAG : rechercher des passages similaires dans le corpus pour répondre à des questions sourcées, en "
       "troisième onglet de l'application ;",
       "exploitation : tableau de bord Power BI et tests statistiques SAS (kappa, chi² entre verdict et "
       "caractéristiques des interrogatoires)."])

doc.add_heading("Références", 1)
for ref in ["[1] F. E. Inbau, J. E. Reid, J. P. Buckley et B. C. Jayne. Criminal Interrogation and Confessions, "
            "5e édition. Jones & Bartlett Learning, 2013.",
            "[2] S. M. Kassin et G. H. Gudjonsson. The psychology of confessions: A review of the literature and "
            "issues. Psychological Science in the Public Interest, 5(2):33-67, 2004.",
            "[3] R. Milne et R. Bull. Investigative Interviewing: Psychology and Practice. Wiley, 1999.",
            "[4] Cour suprême des États-Unis. Miranda v. Arizona, 384 U.S. 436, 1966.",
            "[5] L. Hanu et Unitary team. Detoxify. https://github.com/unitaryai/detoxify, 2020.",
            "[6] Google. Gemini API, compatibilité OpenAI. https://ai.google.dev/gemini-api/docs/openai.",
            "[7] DocumentCloud. https://www.documentcloud.org."]:
    p(ref, taille=10, apres=3)
saut()

# ---------- annexes ----------
doc.add_heading("Annexe A. Tables de la base", 1)
p("Nombre de lignes au 5 décembre 2026 (fichiers bd/ chargés par Talend).")
tableau(["Table", "Contenu", "Lignes"],
        [["DOCUMENTS", "un PDF du corpus", 70], ["LOCUTEURS", "un locuteur dans un interrogatoire", len(locs)],
         ["REPLIQUES", "une prise de parole (texte en CLOB)", n(N_REP)],
         ["DECISIONS", "issue d'une décision judiciaire", len(decs)],
         ["PROBLEMES_QUALITE", "une difficulté repérée", len(pbq)],
         ["METADONNEES", "champs du catalogue absents de DOCUMENTS", 70],
         ["REJETS_CHARGEMENT", "ligne refusée par Talend + règle", "selon le chargement"],
         ["FICHES_LLM", "fiche d'un interrogatoire (LLM)", len(fiches)],
         ["ROLES_LLM", "rôle règles, LLM et rôle final", len(roles)],
         ["MODERATION_REPLIQUES", "7 scores Detoxify par réplique", n(N_REP)],
         ["TOXICITE_DOCUMENTS", "verdict Detoxify par interrogatoire", len(tox)],
         ["TACTIQUES_LLM", "une tactique repérée par le LLM", len(tac)],
         ["DECISION_FINALE", "verdict final par interrogatoire", len(dfi)]],
        "Tableau A.1 – Les 13 tables du schéma ETICS.", [4.5, 8, 2.5])
p("Le dictionnaire détaillé des 5 tables documentaires (signification, domaine, 84 règles) est celui du rapport "
  "d'avancement, annexe A. Il a été complété par : la méthode d'extraction « OCR local tesseract (PDF scanne) » "
  "(R_DOC_METHODEEXTRACTION_02), le format « NOM texte (sans deux-points) » (R_DOC_FORMATTRANSCRIPTION_02) et "
  "les problèmes « doublon », « repliques fusionnees » et « alternance Q/A douteuse » (R_PBQ_PROBLEME_01).")

doc.add_heading("Annexe B. Règles de contrôle ajoutées au dictionnaire", 1)
regles = [
    ("R_MET_DOCID_01", "METADONNEES", "doc_id au format INT ou DEC + 3 chiffres"),
    ("R_MET_LANGUE_01", "METADONNEES", "langue en code de 3 lettres (eng)"),
    ("R_MET_DATEPUBLICATION_01", "METADONNEES", "date de publication valide si renseignée"),
    ("R_MET_TAILLEKO_01", "METADONNEES", "taille en Ko entière"),
    ("R_MET_STATUT_01", "METADONNEES", "statut de collecte non vide"),
    ("R_FIC_DOCID_01", "FICHES_LLM", "la fiche porte sur un interrogatoire (INT)"),
    ("R_FIC_STATUT_01", "FICHES_LLM", "statut dans (suspect, témoin, victime, inconnu)"),
    ("R_FIC_DATE_01", "FICHES_LLM", "date AAAA-MM-JJ complète si renseignée"),
    ("R_FIC_DROITS_01", "FICHES_LLM", "Miranda, avocat demandé, avocat présent dans (oui, non, inconnu)"),
    ("R_FIC_RESUME_01", "FICHES_LLM", "résumé non vide"),
    ("R_ROL_ROLEREGLES_01", "ROLES_LLM", "rôle des règles dans la liste des rôles"),
    ("R_ROL_ROLELLM_01", "ROLES_LLM", "rôle du LLM dans (enquêteur, interrogé, avocat, autre)"),
    ("R_ROL_ROLEFINAL_01", "ROLES_LLM", "rôle final dans la liste, inconnu compris"),
    ("R_ROL_SOURCE_01", "ROLES_LLM", "source dans (accord, vérification)"),
    ("R_ROL_SOURCE_02", "ROLES_LLM", "si accord, rôle final = rôle des règles = rôle du LLM"),
    ("R_MOD_REPLIQUEID_01", "MODERATION_REPLIQUES", "la réplique appartient au document (préfixe doc_id_R)"),
    ("R_MOD_SCORES_01", "MODERATION_REPLIQUES", "les 7 scores sont entre 0 et 1"),
    ("R_MOD_CATEGORIEMAX_01", "MODERATION_REPLIQUES", "catégorie max parmi les 7 catégories"),
    ("R_MOD_NBMORCEAUX_01", "MODERATION_REPLIQUES", "nombre de morceaux entier positif"),
    ("R_TOX_VERDICT_01", "TOXICITE_DOCUMENTS", "verdict dans (bon, mauvais, toxique)"),
    ("R_TOX_NB_01", "TOXICITE_DOCUMENTS", "compteurs entiers"),
    ("R_TOX_NB_02", "TOXICITE_DOCUMENTS", "scores forts ≤ scores moyens"),
    ("R_TOX_SCOREMAX_01", "TOXICITE_DOCUMENTS", "score max entre 0 et 1"),
    ("R_TAC_REPLIQUEID_01", "TACTIQUES_LLM", "la réplique appartient au document"),
    ("R_TAC_CATEGORIE_01", "TACTIQUES_LLM", "catégorie parmi les 8 tactiques"),
    ("R_TAC_GRAVITE_01", "TACTIQUES_LLM", "gravité 1, 2 ou 3"),
    ("R_TAC_GRAVITE_02", "TACTIQUES_LLM", "bluff sur les preuves jamais en gravité 3"),
    ("R_TAC_JUSTIFICATION_01", "TACTIQUES_LLM", "justification non vide"),
    ("R_DFI_VERDICT_01", "DECISION_FINALE", "verdict dans (bon, mauvais, toxique)"),
    ("R_DFI_GRAVITE_01", "DECISION_FINALE", "gravité max de 0 à 3"),
    ("R_DFI_VERDICT_02", "DECISION_FINALE", "verdict cohérent avec la gravité (gravité 3 → toxique)"),
    ("R_DFI_NB_01", "DECISION_FINALE", "nombres de tactiques entiers"),
]
tableau(["Règle", "Table", "Contrôle"], regles, "Tableau B.1 – Règles des jobs Talend des nouvelles tables.",
        [5, 4.3, 6.5])

doc.add_heading("Annexe C. Reproduire les résultats", 1)
p("Depuis le dossier Projet_Etics_BD, avec l'environnement Python du projet et la clé Gemini dans GEMINI_API_KEY :")
for cmd in ["python scripts/01_collecte_documents.py      # télécharge les 70 PDF",
            "python scripts/ocr_local.py                  # OCR Tesseract des scans",
            "python scripts/02_extraction_bd.py           # documents, locuteurs, répliques",
            "zsh scripts/reprise_llm.sh                   # 05, 05c, 05b, 03, 06 (reprise automatique)",
            "python scripts/07_echantillon_annotation.py --fusion A1.csv A2.csv --evaluer",
            "Talend : importer talend/ETICS_jobs_talend.zip, lancer ETICS_10_Principal",
            "SQL : oracle/04_controles_qualite.sql        # 46 contrôles, 0 ligne attendue",
            "python scripts/analyser_pdf.py mon.pdf       # l'agent sur un nouveau PDF",
            "streamlit run scripts/app_etics.py           # l'application"]:
    para = doc.add_paragraph()
    rr = para.add_run(cmd)
    rr.font.name, rr.font.size = "Menlo", Pt(8.5)
    para.paragraph_format.space_after = Pt(0)
p("Code et données : https://github.com/akka-ben/ETICS (les PDF ne sont pas dans le dépôt, à cause de leur taille).",
  taille=10)

doc.core_properties.title = "ETICS – Rapport final"
doc.core_properties.author = "Groupe P02"
doc.save(SORTIE)
print("->", SORTIE)
