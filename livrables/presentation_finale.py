"""Projet ETICS - presentation finale : reprend la mise en page de ETICS_presentation_complete_v2.pptx
(19 diapositives) et remplace tout le texte par l'etat final du projet (chiffres de bd/).
Usage (depuis Projet_Etics_BD/Projet_Etics_BD) : ~/venvs/etics/bin/python livrables/presentation_finale.py"""
import copy
from pathlib import Path

import pandas as pd
from pptx import Presentation
from pptx.util import Inches

ROOT = Path(__file__).resolve().parent.parent
BD, FIG = ROOT / "bd", ROOT / "livrables" / "figures"
MODELE = ROOT.parent / "ETICS_presentation_complete_v2.pptx"
SORTIE = ROOT / "livrables" / "ETICS_presentation_finale.pptx"

dfi = pd.read_csv(BD / "decision_finale.csv")
tac = pd.read_csv(BD / "tactiques_llm.csv")
N_REP = len(pd.read_csv(BD / "repliques.csv", usecols=["doc_id"]))
V = dfi.verdict_final.value_counts()
G = dfi.gravite_max.fillna(0)
LLM = {"toxique": int((G == 3).sum()), "mauvais": int((G == 2).sum()), "bon": int((G < 2).sum())}
ANC = pd.read_csv(ROOT / "annotation" / "decision_finale_regle_v1.csv")
DETOX_SEUL = int(((ANC.verdict_final == "toxique") & (ANC.gravite_max.fillna(0) < 3)).sum())
VA = ANC.verdict_final.value_counts()


def n(x):
    return f"{int(x):,}".replace(",", " ")


PIED = "ETICS • Données, LLM et toxicité éthique • Groupe P02 • 5 décembre 2026"

# Chaque diapositive : (surtitre, titre, [(titre carte, texte carte), ...], note du bas) ; "\n" = nouveau paragraphe.
# Une figure remplace les cartes quand la 3e valeur est un nom de fichier.
DIAPOS = [
    ("PROJET ANNUEL DATA • GROUPE P02", "ETICS — toxicité éthique des interrogatoires",
     [("Un PDF en entrée, un verdict expliqué",
       "Collecte • OCR • Oracle • Talend • LLM • Detoxify • Agent • Application web"),
      ("Version finale — 5 décembre 2026",
       "Master 2 EID2 • 2026–2027\nA. Elkhabbaz, H. Bitari, M. Benakka Ouayad, M. Zaid, S. Zeghoud, A. Sindel\n"
       "Enseignant : Dr Faouzi Boufarès")],
     f"41 interrogatoires jugés : {V.get('toxique', 0)} toxiques, {V.get('mauvais', 0)} mauvais, "
     f"{V.get('bon', 0)} bons — {len(tac)} tactiques repérées et justifiées."),
    ("1 • OBJECTIF", "Problématique et périmètre",
     [("Question étudiée", "Les paroles de l'enquêteur contiennent-elles des menaces, de l'intimidation ou une "
                           "pression contraire à l'éthique ?"),
      ("Deux objectifs", "1. Construire une base structurée à partir de PDF bruts.\n2. Dire pour chaque "
                         "interrogatoire : bon, mauvais ou toxique."),
      ("Ce qu'on juge", "Uniquement l'enquêteur. Un suspect qui raconte un crime emploie des mots violents : "
                        "cela ne dit rien de l'interrogatoire.")],
     "Exemple : « you're going home tonight » — aucun mot agressif, mais une fausse promesse de gravité 3."),
    ("2 • CORPUS", "70 documents publics, DocumentCloud",
     [("41 interrogatoires", "INT001 à INT041, environ 2 600 pages, en anglais : Richins, Glossip, "
                             "Reality Winner…"),
      ("29 décisions de justice", "Recevabilité des aveux (motion to suppress). Référence juridique, "
                                  "pas les mêmes affaires."),
      ("Catalogue traçable", "Identifiant, titre, source, URL, pages, date. 70 PDF collectés, "
                             "69 exploitables (DEC016 = doublon de DEC010).")],
     "Collecte par l'API DocumentCloud : PDF vérifiés, écriture atomique, catalogue de 14 champs."),
    ("3 • CHAÎNE DE TRAITEMENT", "Du PDF brut au verdict", "chaine.png",
     "Un script par étape ; l'agent analyser_pdf.py les enchaîne pour un nouveau PDF."),
    ("4 • EXTRACTION", "Lire les scans avec un OCR local",
     [("Couche texte ou scan", "PyMuPDF lit le texte ; sous 300 caractères par page, c'est un scan : "
                               "26 documents sur 70."),
      ("OCR local Tesseract", "300 dpi, ligne par ligne : le nom du locuteur reste avec son texte. "
                              "Remplace l'OCR de DocumentCloud."),
      ("Gain mesuré", "INT010 : 142 → 968 répliques.\nINT032 : 366 blocs → 2 044 répliques.\n"
                      "INT012 : 0 mot → 2 454 répliques.")],
     "Les 16 interrogatoires non scannés sont restés identiques : la correction n'a rien abîmé."),
    ("5 • STRUCTURATION", "Répliques et rôles des locuteurs",
     [("4 formats reconnus", "NOM: texte (29), Q/A (5), NOM texte (3), blocs sans locuteur (4). "
                             "Q/A fusionnées corrigées : 368 → 1."),
      ("Rôles par règles", "Titre (detective, agent), nom dans le titre, part de questions ≥ 35 %. "
                           "Fragiles sur RW, SAT, CK."),
      ("Rôle final", "Règles + LLM + vérification à la main. Règle de l'agent : 94 % d'accord avec les "
                     "rôles vérifiés (règles 77 %, LLM 85 %).")],
     "Une erreur de rôle fausse tout : le récit du suspect serait attribué à l'enquêteur."),
    ("6 • DONNÉES PRODUITES", "Résultat de l'extraction",
     [("69 / 70 documents", "41 interrogatoires découpés, 28 décisions (14 rejetées, 5 partielles, "
                            "3 reportées, 1 accordée, 5 sans objet)."),
      (f"{n(N_REP)} répliques", "145 locuteurs. Rôle final : 14 628 répliques d'enquêteurs, 14 448 de "
                                 "personnes interrogées."),
      ("54 problèmes tracés", "26 scans, 17 locuteurs abrégés, 4 sans locuteur, 3 caviardages, "
                              "2 alternances Q/A douteuses, 1 doublon…")],
     "Rapport d'avancement : 17 549 répliques et 123 locuteurs → aujourd'hui 30 893 et 145."),
    ("7 • ORACLE", "13 tables dans le schéma ETICS",
     [("5 tables documentaires", "DOCUMENTS, LOCUTEURS, REPLIQUES (texte en CLOB), DECISIONS, "
                                 "PROBLEMES_QUALITE."),
      ("6 tables de résultats", "MODERATION_REPLIQUES, TOXICITE_DOCUMENTS, FICHES_LLM, ROLES_LLM, "
                                "TACTIQUES_LLM, DECISION_FINALE."),
      ("2 tables techniques", "METADONNEES (catalogue) et REJETS_CHARGEMENT (ligne refusée + règle "
                              "violée).")],
     "Clés étrangères et CHECK ; le schéma évolue par scripts qui ne suppriment rien (03 à 08)."),
    ("8 • TALEND ET QUALITÉ", "Contrôler avant de charger",
     [("15 jobs Talend", "CSV → tMap (règles) → Oracle. ETICS_10_Principal enchaîne tout ; "
                         "lignes refusées → REJETS_CHARGEMENT."),
      ("70 règles + 46 contrôles SQL", "Dictionnaire : 84 règles (38 par le schéma, 46 contrôlées). "
                                       "Vue V_CONTROLES_QUALITE : 0 violation."),
      ("Démo des rejets", "Ancien état (chemins Windows) : 70 documents rejetés par "
                          "R_DOC_FICHIERLOCAL_02, rien n'entre dans Oracle.")],
     "Exemple : une fiche datée « 08-06 » est refusée par R_FIC_DATE_01 (date incomplète)."),
    ("9 • LLM : STRUCTURATION", "Fiches et rôles (script 05)",
     [("Gemini, gratuit", "Format JSON imposé, température 0, « n'invente rien ». Bascule automatique "
                          "vers un autre modèle si le quota est épuisé."),
      ("Fiche par interrogatoire", "Personne, statut, agence, date, infraction, droits Miranda, avocat, "
                                   "résumé : 41 fiches."),
      ("Rôles proposés", "Accord règles / LLM : 75 %. Désaccords vérifiés à la main : le LLM corrige CK, "
                         "TROUTNER ; les règles LD.")],
     "Erreur repérée : INT028, personne = « Sunset Bay » (titre du document) → fiche rejetée au chargement."),
    ("10 • TOXICITÉ VERBALE", "Detoxify, en local (script 03)",
     [("Modèle libre", "Detoxify « unbiased », exécuté sur le Mac : gratuit, sans quota. Remplace "
                       "omni-moderation d'OpenAI."),
      ("7 scores par réplique", "Toxicité, toxicité sévère, obscénité, attaque identitaire, insulte, "
                                "menace, sexuel. 30 893 répliques notées."),
      ("Sa limite", "Il voit les mots, pas l'intention : jurons, mots repris du suspect, récits de "
                    "violence (« You start punching her »).")],
     "Detoxify sert de filet de sécurité ; il ne voit pas une pression polie."),
    ("11 • LLM : TACTIQUES", "8 tactiques contraires à l'éthique (script 06)",
     [("Grille", "Menace, fausse promesse, bluff sur les preuves, minimisation, pression psychologique, "
                 "humiliation, non-respect des droits, discrimination."),
      ("Méthode", "Fenêtres de 25 répliques pour le contexte ; seules les répliques d'enquêteurs sont "
                  "jugées. 1 254 fenêtres analysées."),
      ("Sortie expliquée", "Catégorie, gravité 1 à 3, justification en français, citation. "
                           "« Dans le doute, ne signale pas ».")],
     "Prompt corrigé 3 fois sur INT017 (41 → 70 → 55 tactiques) ; les cas de gravité 3 restent stables."),
    ("12 • DÉCISION", "Règle finale : le LLM décide",
     [("Toxique", "Au moins une tactique de gravité 3 (menace, promesse de libération, avocat refusé…)."),
      ("Mauvais", "Au moins une tactique de gravité 2 (bluff, minimisation, pression nette)."),
      ("Bon", "Aucune tactique de gravité 2 ou 3. Detoxify ≥ 0,5 = simple alerte : répliques à relire.")],
     "Fixée après l'annotation : avant, un seul score Detoxify ≥ 0,5 suffisait à rendre « toxique »."),
    ("13 • RÉSULTATS", f"{V.get('toxique', 0)} toxiques, {V.get('mauvais', 0)} mauvais, {V.get('bon', 0)} bons",
     "verdicts.png",
     f"Ancienne règle : {VA.get('toxique', 0)} toxiques, dont {DETOX_SEUL} dus à Detoxify seul (jurons) — "
     f"faux positifs confirmés par l'annotation."),
    ("14 • TACTIQUES", f"{len(tac)} tactiques dans {tac.doc_id.nunique()} interrogatoires", "tactiques.png",
     "Profil de la méthode Reid : minimiser, présumer la culpabilité, exagérer les preuves. "
     "Gravité 3 : surtout fausses promesses (64) et menaces (21)."),
    ("15 • AGENT", "analyser_pdf.py : un PDF → un verdict",
     [("Enchaîne tout seul", "Lecture (OCR si scan) → répliques → fiche et rôles → Detoxify → tactiques → "
                             "verdict → rapport."),
      ("S'adapte", "Aucun enquêteur trouvé : 2e question au LLM. Quota épuisé : modèle suivant. "
                   "Interruption : reprise."),
      ("Testé", "INT039 (scan) : bon, 14 s.\nINT008 : mauvais (2 bluffs).\nINT010 : toxique, 19 tactiques "
                "dont 5 graves.")],
     "Sorties : rapport.txt, verdict.json, fiche.json, repliques.csv, tactiques.csv."),
    ("16 • APPLICATION", "Démonstration Streamlit",
     [("Analyser un PDF", "Déposer un PDF ou en choisir un du corpus ; l'analyse s'affiche pas à pas."),
      ("Verdict expliqué", "Verdict en couleur, phrases en cause (gravité, catégorie, citation, "
                           "justification), rôles, top Detoxify."),
      ("Résultats du corpus", "Les 41 verdicts et le détail des tactiques de chaque interrogatoire.")],
     "Démo : INT039 → BON, puis INT010 → TOXIQUE (« you're going home tonight »)."),
    ("17 • ÉVALUATION", "Le LLM validé par 2 annotateurs", "evaluation.png",
     "150 répliques annotées à l'aveugle • accord humain 93 % (kappa 0,85) • LLM : 90 % de précision en "
     "gravité 3."),
    ("18 • LIMITES", "Ce que le système ne garantit pas",
     [("LLM imparfait", "Faux positifs (lecture des droits vue comme non-respect, INT005) ; variation "
                        "selon le modèle (INT008)."),
      ("Rappel incertain", "Sur tout le corpus, le LLM ne trouverait que 42 % des tactiques (estimation "
                           "fragile) : il manque les plus diffuses."),
      ("Portée", "Une transcription ne rend ni le ton ni les silences. « Toxique » n'est pas une "
                 "décision juridique.")],
     "Aussi : OCR imparfait, 4 interrogatoires sans locuteur, plusieurs modèles gratuits utilisés."),
    ("CONCLUSION", "La toxicité d'un interrogatoire est rarement verbale",
     [("Réalisé", "Base Oracle de 13 tables, contrôlée par Talend ; agent PDF → verdict ; application ; "
                  "41 interrogatoires jugés."),
      ("Enseignement", "Les tactiques graves sont dites poliment. Mesuré : LLM 70 % de précision, Detoxify "
                       "23 % (il voit les jurons)."),
      ("Suite", "Désaccords d'annotation, meilleur rappel ; RAG (recherche sourcée) ; Power BI et SAS.")],
     "Code et données : github.com/akka-ben/ETICS"),
]


def ecrire(shape, texte):
    """Remplace le texte d'une zone en gardant la mise en forme du premier paragraphe et de son premier run."""
    tf = shape.text_frame
    modele = copy.deepcopy(tf.paragraphs[0]._p)
    for p in list(tf.paragraphs):
        p._p.getparent().remove(p._p)
    for ligne in texte.split("\n"):
        p = copy.deepcopy(modele)
        tf._txBody.append(p)
        runs = p.findall("{http://schemas.openxmlformats.org/drawingml/2006/main}r")
        for r in runs[1:]:
            p.remove(r)
        if runs:
            runs[0].find("{http://schemas.openxmlformats.org/drawingml/2006/main}t").text = ligne


def dupliquer_derniere(prs):
    """Ajoute a la fin une copie de la derniere diapositive (formes et fond)."""
    src = prs.slides[-1]
    nouv = prs.slides.add_slide(src.slide_layout)
    for s in list(nouv.shapes):
        s._element.getparent().remove(s._element)
    for s in src.shapes:
        nouv.shapes._spTree.append(copy.deepcopy(s._element))
    bg = src._element.cSld.find("{http://schemas.openxmlformats.org/presentationml/2006/main}bg")
    if bg is not None:
        nouv._element.cSld.insert(0, copy.deepcopy(bg))


prs = Presentation(MODELE)
while len(prs.slides) < len(DIAPOS):
    dupliquer_derniere(prs)
assert len(prs.slides) == len(DIAPOS)
for num, (slide, (sur, titre, cartes, note)) in enumerate(zip(prs.slides, DIAPOS), 1):
    zones = [s for s in slide.shapes if s.has_text_frame]
    # ordre : bande, surtitre, titre, [fond, titre carte, texte carte] x k, note, pied, numero
    ecrire(zones[1], sur)
    ecrire(zones[2], titre)
    corps = zones[3:-3]
    ecrire(zones[-3], note)
    ecrire(zones[-2], PIED)
    ecrire(zones[-1], str(num))
    if isinstance(cartes, str):  # figure a la place des cartes
        for s in corps:
            s._element.getparent().remove(s._element)
        haut, bas = Inches(1.95), zones[-3].top - Inches(0.1)
        pic = slide.shapes.add_picture(str(FIG / cartes), 0, haut, height=bas - haut)
        if pic.width > Inches(12.3):
            ratio = Inches(12.3) / pic.width
            pic.width, pic.height = Inches(12.3), int(pic.height * ratio)
        pic.left = int((prs.slide_width - pic.width) / 2)
    else:
        assert len(corps) == 3 * len(cartes), (num, len(corps), len(cartes))
        for k, (t, txt) in enumerate(cartes):
            ecrire(corps[3 * k + 1], t)
            ecrire(corps[3 * k + 2], txt)
prs.save(SORTIE)
print("->", SORTIE)
