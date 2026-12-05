"""
Projet ETICS (P02, Sujet 3) - Etape 2 : des PDF (non structures) vers une BD structuree.

Entree : documents/pdf/*/*.pdf + documents/ocr_documentcloud/*.txt + documents/catalogue_documents.csv
Sortie : un CSV par table dans bd/ (chargement dans Oracle : 04_chargement_oracle.py)

Tables
  documents         1 ligne par PDF (metadonnees, methode d'extraction, qualite)
  locuteurs         1 ligne par personne qui parle dans un interrogatoire, avec son role deduit
  repliques         1 ligne par tour de parole (unite d'analyse de la toxicite)
  decisions         1 ligne par decision judiciaire (issue : accordee / rejetee / partielle)
  problemes_qualite problemes rencontres pendant l'extraction, document par document

Usage : python scripts/02_extraction_bd.py   (depuis le dossier "Projet BD Etics")
"""
import csv
import re
import sys
from collections import Counter
from pathlib import Path

import fitz  # PyMuPDF
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "documents"
OUT = ROOT / "bd"

MIN_CHARS_PER_PAGE = 300   # en dessous, le PDF est un scan sans couche texte
MIN_LABEL_COUNT = 5        # une etiquette de locuteur doit revenir au moins 5 fois
MIN_TURNS = 20             # en dessous, le decoupage par locuteur a echoue
MAX_MOTS_REPLIQUE = 120    # garde-fou du format "NOM texte" sans deux-points
CHUNK_WORDS = 60           # taille des blocs quand on ne trouve pas les locuteurs
SEUIL_DOUBLON = 0.90       # deux decisions dont les textes se recouvrent a 90 % sont un doublon
# OCR de DocumentCloud vide : texte refait en local (tesseract, ligne par ligne) dans ocr_documentcloud/
OCR_LOCAL = {"INT012"}
# Issues corrigees apres lecture du texte : l'en-tete ne dit qu'une partie de la decision
CORRECTIONS_ISSUE = {
    "DEC007": ("partielle", "requete principale rejetee, mais la requete complementaire "
                            "ecarte les declarations faites en cellule"),
    "DEC023": ("partielle", "declaration au detective Solomon exclue, declarations aux autres "
                            "detectives conservees"),
}

# Lignes parasites : en-tetes de tribunal, pagination, mentions de bande
NOISE = re.compile(
    r"^\s*(case\s+\d|document\s+\d|page\s+\d+(\s+of\s+\d+)?\s*$|page\s+[a-z\-]+\s*$|tape\s+\w+\s*$|"
    r"pageid|filed\s+\d|for official use only|unclassified|\(side [ab] of tape|pause[\. ]*$)", re.I)
LINE_NUMBER = re.compile(r"^\s*\d{1,5}\s*[\|\]\[\(\)/:]*\s*")
LABEL_COLON = re.compile(r"^([A-Z][A-Za-z\.\'\- ]{0,35}?|[QA]\d?)\s*[:;](?:\s+(.*)|\s*)$")  # "NOM: texte" ou "NOM:" seul
# "Q texte", "A: texte", ou "Q" seul sur sa ligne (le texte suit a la ligne suivante)
LABEL_QA = re.compile(r"^([QA]\d?)[\.:]?(?:\s+(.*)|\s*)$")
# Numero de ligne illisible par l'OCR devant une etiquette : "mo Q Any Mustangs?", "(c) A Okay."
GARBLED_PREFIX = re.compile(r"^\S{1,3}\s+(?=[QA]\d?[\.:]?\s)")
# Variantes OCR de "Q" ou "Q:" (QI, QL, QU, QN, Q|) : meme locuteur que Q
OCR_Q = re.compile(r"^Q[ILUN|l]$")
# "Q" en debut de ligne mal lu par l'OCR : "o", "oo", "0", "@", "(c)" suivis d'une phrase
OCR_Q_LINE = re.compile(r"^(?:\S{1,3}\s+)?(?:o|oo|0|@|©|®)[\.:]?\s+(?=[A-Z‘“'\"(])")
# Etiquette restee au milieu d'une replique apres le decoupage : " Q texte" ou " A: texte"
INLINE_LABEL = re.compile(r"\s(?=(?:Q[\.:]?|A:)\s+\S)")
# "D texte", "MCCALL texte" : etiquette (lettre ou nom en majuscules) suivie du texte, sans deux-points.
# Utilise seulement en dernier recours (voir split_turns) ; "I" est exclu (pronom anglais).
LABEL_SPACE = re.compile(r"^([A-HJ-Z]\d?|[A-Z][A-Z\.\'\-]{2,25})\s+(\S.*)?$")
LABEL_ALONE = re.compile(r"^([A-Z][A-Z\.\' ]{2,30}?)(\s*\(cont'?d\))?\s*$")
NOT_A_SPEAKER = re.compile(
    r"^(page|case|date|time|re|tel|fax|phone|location|place|duration|length|subject|address|"
    r"interview|transcribed|reviewed|property|description|status|control|cps file|indictment|"
    r"note|exhibit|attachment|cc|from|to|by|the court|participants|person\s*in\s*ter|pers\s*on|"
    r"trans\s*cribed|tran\s*scribed|recording|yeah|okay|ok|right|um|uh|yes|no|man)\b", re.I)

ENQUETEUR = re.compile(
    r"\b(det|detective|officer|agent|sa[gt]?|special agent|investigator|inv|sgt|sergeant|lt|"
    r"lieutenant|cpl|trooper|deputy|police|ds|dc|captain|capt|chief|fbi|q\d?)\b\.?", re.I)
INTERROGE = re.compile(r"^(a\d?)$", re.I)


def read_text(pdf_path, ocr_path, n_pages, local_path=None):
    """Texte du PDF ; si le PDF est un scan sans couche texte : OCR local tesseract (documents/ocr_local/,
    fait par ocr_local.py, meilleur decoupage en repliques), sinon OCR DocumentCloud."""
    pdf_text = ""
    try:
        with fitz.open(pdf_path) as d:
            pdf_text = "\n".join(p.get_text() for p in d)
    except Exception:
        pass
    if len(pdf_text) >= MIN_CHARS_PER_PAGE * max(n_pages, 1):
        return pdf_text, "couche texte du PDF"
    if local_path is not None and local_path.exists():
        return local_path.read_text(encoding="utf-8", errors="replace"), "OCR local tesseract (PDF scanne)"
    ocr = ocr_path.read_text(encoding="utf-8", errors="replace") if ocr_path.exists() else ""
    if len(ocr) > len(pdf_text):
        return ocr, "OCR DocumentCloud (PDF scanne)"
    return pdf_text, "couche texte du PDF (faible)"


def clean_lines(text):
    lines = []
    for raw in text.splitlines():
        line = raw.replace(" ", " ").strip()
        if not line or NOISE.search(line):
            continue
        line = LINE_NUMBER.sub("", line).strip()
        if line and not re.fullmatch(r"[\W\d_]+", line):
            lines.append(line)
    return lines


def turns_with(lines, pattern, standalone=False):
    """Decoupe en repliques selon un format d'etiquette ; renvoie [(locuteur, texte)]."""
    candidates = Counter()
    for l in lines:
        m = pattern.match(l)
        if m and not NOT_A_SPEAKER.match(m.group(1)):
            candidates[normalize_label(m.group(1))] += 1
    valid = {k for k, v in candidates.items() if v >= MIN_LABEL_COUNT}
    turns, speaker, buf = [], None, []
    for l in lines:
        m = pattern.match(l)
        label = normalize_label(m.group(1)) if m else None
        if label in valid:
            if speaker and buf:
                turns.append((speaker, " ".join(buf)))
            speaker, buf = label, ([] if standalone or not m.group(2) else [m.group(2)])
        elif speaker:
            buf.append(l)
    if speaker and buf:
        turns.append((speaker, " ".join(buf)))
    return [(s, t.strip()) for s, t in turns if t.strip()]


def normalize_label(label):
    label = re.sub(r"\s+", " ", label.strip(" .")).upper()
    label = re.sub(r"^(BY )", "", label)
    return "Q" if OCR_Q.match(label) else label


def qa_line(line):
    """Prepare une ligne pour le format Q/A : retire un numero de ligne illisible et
    retablit un "Q" mal lu par l'OCR."""
    line = GARBLED_PREFIX.sub("", line)
    return OCR_Q_LINE.sub("Q ", line)


def resplit_inline(turns):
    """Filet de securite pour le format Q/A : une replique qui contient encore " Q ..." ou " A: ..."
    est coupee en plusieurs repliques, chacune attribuee a la bonne etiquette."""
    out = []
    for speaker, text in turns:
        parts = INLINE_LABEL.split(text)
        out.append((speaker, parts[0].strip()))
        for part in parts[1:]:
            m = LABEL_QA.match(part.strip())
            if m and m.group(2):
                out.append((normalize_label(m.group(1)), m.group(2).strip()))
            else:
                out[-1] = (out[-1][0], (out[-1][1] + " " + part).strip())
    return [(s, t) for s, t in out if t]


def split_turns(lines):
    """Essaie les 3 formats de transcription rencontres et garde le meilleur."""
    options = {
        "NOM: texte": turns_with(lines, LABEL_COLON),
        "Q/A": resplit_inline(turns_with([qa_line(l) for l in lines], LABEL_QA)),
        "NOM seul sur sa ligne": turns_with(lines, LABEL_ALONE, standalone=True),
    }
    fmt, turns = max(options.items(), key=lambda kv: (len({s for s, _ in kv[1]}) >= 2, len(kv[1])))
    if len({s for s, _ in turns}) < 2 or len(turns) < MIN_TURNS:
        # Dernier recours (ajoute le 3 dec. 2026 pour l'OCR local) : "A texte / D texte", "MCCALL texte".
        # Seulement quand les autres formats ont echoue : les documents deja bien decoupes ne changent pas.
        # Garde-fou : des repliques de plus de MAX_MOTS_REPLIQUE mots en moyenne = fausses etiquettes (en-tetes).
        espace = turns_with(lines, LABEL_SPACE)
        moyenne = sum(len(t.split()) for _, t in espace) / max(len(espace), 1)
        if len({s for s, _ in espace}) >= 2 and len(espace) >= MIN_TURNS and moyenne <= MAX_MOTS_REPLIQUE:
            return "NOM texte (sans deux-points)", espace
    if len(turns) >= MIN_TURNS:
        return fmt, turns
    words = " ".join(lines).split()   # repli : blocs de texte sans locuteur
    return "aucun locuteur detecte (blocs)", [
        ("INCONNU", " ".join(words[i:i + CHUNK_WORDS])) for i in range(0, len(words), CHUNK_WORDS)]


def assign_roles(turns, title):
    """Role de chaque locuteur : nom present dans le titre du document (= personne interrogee),
    puis mots-cles (DET, AGENT, Q...), puis, a defaut, part de questions posees."""
    title_words = {w for w in re.findall(r"[a-z]{3,}", title.lower())}
    stats = {}
    for s, t in turns:
        st = stats.setdefault(s, {"n": 0, "q": 0, "mots": 0})
        st["n"] += 1
        st["q"] += "?" in t
        st["mots"] += len(t.split())
    roles = {}
    for s, st in stats.items():
        if s == "INCONNU":
            roles[s] = "inconnu"
        elif set(re.findall(r"[a-z]{3,}", s.lower())) & title_words:
            roles[s] = "interroge"
        elif ENQUETEUR.search(s):
            roles[s] = "enqueteur"
        elif INTERROGE.match(s):
            roles[s] = "interroge"
        else:
            roles[s] = "enqueteur" if st["q"] / st["n"] >= 0.35 else "interroge"
    if "enqueteur" not in roles.values() and len(stats) > 1:
        top = max((s for s in stats if s != "INCONNU"), key=lambda s: stats[s]["q"] / stats[s]["n"])
        roles[top] = "enqueteur"
    return roles, stats


def empreinte(lines):
    """Empreinte d'un texte : l'ensemble de ses suites de 5 mots (minuscules, sans ponctuation).
    Deux scans du meme document ont presque la meme empreinte, meme si l'OCR differe un peu."""
    mots = re.findall(r"[a-z]+", " ".join(lines).lower())
    return {" ".join(mots[i:i + 5]) for i in range(len(mots) - 4)}


def similarite(e1, e2):
    """Part des suites de 5 mots communes aux deux textes (indice de Jaccard, entre 0 et 1)."""
    return len(e1 & e2) / max(len(e1 | e2), 1)


DECISION_OUTCOME = re.compile(
    r"(motion[^.]{0,250}?\b(?:is|be|are|was|hereby|shall be)\b[^.]{0,40}?\b"
    r"(granted in part|denied in part|granted|denied|sustained|overruled))", re.I | re.S)


COURT_VERB = re.compile(
    r"(\b(grants?|denies|deny|defers ruling on|recommends? that[^.]{0,60}?be (?:granted|denied))\b"
    r"[^.;]{0,120}?motion to suppress[^.;]{0,60})", re.I | re.S)


CAPTION_START = re.compile(r"^(ORDER|RULING)\b")
# Verbe du juge dans l'en-tete, pour chaque demande : "DENYING MOTION TO SUPPRESS ..."
CAPTION_VERB = re.compile(r"\b(PARTIEL|GRANTING|DENYING|DEFERRING)\b")
CAPTION_CLAUSE = re.compile(r";|\(\d\)|\bAND (?=(?:GRANTING|DENYING|DEFERRING)\b)")


def caption(lines):
    """En-tete de l'ordonnance tel qu'il est ecrit dans le PDF ("ORDER DENYING MOTION TO SUPPRESS ...").
    Le titre du catalogue ne sert pas : il est generique ("Order on Motion to Suppress Statements")."""
    start = next((i for i, l in enumerate(lines[:80]) if CAPTION_START.match(l)), None)
    if start is None:
        return ""
    parts = []
    for l in lines[start:start + 15]:
        letters = [ch for ch in l if ch.isalpha()]
        if parts and letters and sum(ch.isupper() for ch in letters) / len(letters) < 0.7:
            break                       # fin de l'en-tete : retour au texte en minuscules
        parts.append(l)
    return re.sub(r"\s+", " ", " ".join(parts))


def caption_outcome(head):
    """Issue lue dans l'en-tete : verbe de chaque demande qui parle de suppression (SUPPRESS).
    Plusieurs demandes avec des verbes differents (une accordee, une rejetee) donnent "partielle"."""
    head = re.sub(r"GRANTING IN PART AND DENYING IN PART|DENYING IN PART AND GRANTING IN PART", "PARTIEL", head)
    verdicts = set()
    for clause in CAPTION_CLAUSE.split(head):
        m = CAPTION_VERB.search(clause)
        if m and "SUPPRESS" in clause[m.start():]:
            verdicts.add({"PARTIEL": "partielle", "GRANTING": "accordee",
                          "DENYING": "rejetee", "DEFERRING": "reportee"}[m.group(1)])
    if not verdicts:
        return None
    return verdicts.pop() if len(verdicts) == 1 else "partielle"


def decision_outcome(text):
    """Issue de la requete : derniere formule de conclusion trouvee (la decision est en fin de texte)."""
    # Les references "(ECF No. 42)" ou "(D.I. 77)" contiennent un point qui coupait la phrase de conclusion
    text = re.sub(r"\bD\.\s?I\.", "DI", text)
    text = re.sub(r"\b(Nos?)\.", r"\1", text)
    hits = [(m.start(), m.group(1), m.group(2).lower()) for m in DECISION_OUTCOME.finditer(text)]
    hits += [(m.start(), m.group(1), m.group(2).lower()) for m in COURT_VERB.finditer(text)]
    if not hits:
        return "indeterminee", ""
    _, phrase, verdict = max(hits)
    if "part" in verdict:
        issue = "partielle"
    elif "defer" in verdict:
        issue = "reportee"
    elif "grant" in verdict or verdict == "sustained":
        issue = "accordee"
    else:
        issue = "rejetee"
    return issue, re.sub(r"\s+", " ", phrase)[:300]


def main():
    OUT.mkdir(exist_ok=True)
    catalogue = list(csv.DictReader(open(DOCS / "catalogue_documents.csv", encoding="utf-8")))
    documents, locuteurs, repliques, decisions, problemes = [], [], [], [], []
    empreintes = {}   # doc_id -> empreinte des decisions deja vues, pour reperer les doublons
    doublons = []

    for c in catalogue:
        doc_id, n_pages = c["doc_id"], int(c["nb_pages"] or 0)
        text, method = read_text(ROOT / c["fichier_local"], DOCS / "ocr_documentcloud" / f"{doc_id}.txt", n_pages,
                                 DOCS / "ocr_local" / f"{doc_id}.txt")
        if "OCR" in method and doc_id in OCR_LOCAL:
            method = "OCR local tesseract (PDF scanne)"
        lines = clean_lines(text)
        n_words = sum(len(l.split()) for l in lines)

        def probleme(kind, detail):
            problemes.append({"doc_id": doc_id, "probleme": kind, "detail": detail})

        if "OCR" in method:
            source = "un OCR local (tesseract)" if "local" in method else "l'OCR de DocumentCloud"
            probleme("PDF scanne sans texte", f"texte recupere par {source} (erreurs de lecture possibles)")
        if n_words < 200:
            probleme("texte inexploitable", f"{n_words} mots extraits")
        if re.search(r"\[?(redacted|caviard)", text, re.I) or "█" in text:
            probleme("passages caviardes", "informations masquees dans le document")

        doc = {**{k: c[k] for k in ("doc_id", "type_document", "documentcloud_id", "titre", "nb_pages",
                                    "source_declaree", "url_page", "url_pdf", "fichier_local", "date_collecte")},
               "methode_extraction": method, "nb_mots": n_words, "format_transcription": "",
               "nb_locuteurs": 0, "nb_repliques": 0, "exploitable": n_words >= 200}

        # Doublons : on garde la premiere decision, la suivante est marquee et exclue de l'analyse
        if c["type_document"] == "decision" and doc["exploitable"]:
            emp = empreinte(lines)
            original = next((d for d, e in empreintes.items() if similarite(emp, e) >= SEUIL_DOUBLON), None)
            if original:
                sim = similarite(emp, empreintes[original])
                probleme("doublon", f"meme texte que {original} (similarite {sim:.0%}) : exclu de l'analyse")
                doublons.append((doc_id, original, sim))
                doc["exploitable"] = False
            else:
                empreintes[doc_id] = emp

        if c["type_document"] == "interrogatoire" and doc["exploitable"]:
            fmt, turns = split_turns(lines)
            roles, stats = assign_roles(turns, c["titre"])
            if fmt.startswith("aucun"):
                probleme("locuteurs non identifies", "format de transcription non reconnu : texte decoupe en blocs")
            fusionnees = sum(1 for _, t in turns if INLINE_LABEL.search(t))
            if fusionnees:
                probleme("repliques fusionnees", f"{fusionnees} repliques contiennent encore une etiquette Q/A")
            if fmt == "Q/A" and len(turns) > 1:
                # Dans un interrogatoire Q/A, questions et reponses alternent : deux tours de suite du meme
                # locuteur signalent une etiquette illisible (souvent un Q mal lu par l'OCR)
                meme = sum(1 for a, b in zip(turns, turns[1:]) if a[0] == b[0]) / (len(turns) - 1)
                if meme > 0.20:
                    probleme("alternance Q/A douteuse",
                             f"{meme:.0%} des repliques suivent une replique du meme locuteur")
            short = [s for s in stats if len(s) <= 3 and s not in ("Q", "A", "Q1", "Q2", "A1", "A2")]
            if short:
                probleme("locuteurs abreges", ", ".join(sorted(short)[:6]))
            doc.update(format_transcription=fmt, nb_locuteurs=len(stats), nb_repliques=len(turns))
            for s, st in stats.items():
                locuteurs.append({"doc_id": doc_id, "locuteur": s, "role": roles[s], "nb_repliques": st["n"],
                                  "nb_mots": st["mots"], "part_questions": round(st["q"] / st["n"], 2)})
            for i, (s, t) in enumerate(turns, 1):
                repliques.append({"replique_id": f"{doc_id}_R{i:05d}", "doc_id": doc_id, "rang": i,
                                  "locuteur": s, "role": roles[s], "texte": t, "nb_mots": len(t.split()),
                                  "est_question": "?" in t})
        elif c["type_document"] == "decision" and doc["exploitable"]:
            # Une requete d'avocat ("Motion to Suppress") demande, elle ne decide pas : pas d'issue a lire
            is_ruling = bool(re.search(r"order|ruling", c["titre"], re.I))
            # Regle retenue : d'abord l'en-tete de l'ordonnance, le texte seulement si l'en-tete ne dit rien
            head = caption(lines) if is_ruling else ""
            issue_titre = caption_outcome(head) if head else None
            if not is_ruling:
                issue, phrase = "sans objet (requete)", ""
            elif issue_titre:
                issue, phrase = issue_titre, "en-tete : " + head[:285]
            else:
                issue, phrase = decision_outcome(" ".join(lines))
                phrase = "texte : " + phrase if phrase else ""
            if doc_id in CORRECTIONS_ISSUE:
                issue, raison = CORRECTIONS_ISSUE[doc_id]
                phrase = f"correction manuelle : {raison}"
            low = text.lower()
            decisions.append({
                "doc_id": doc_id, "nature": "decision du juge" if is_ruling else "requete d'une partie",
                "issue_requete": issue, "phrase_conclusion": phrase,
                "mentionne_miranda": "miranda" in low,
                "mentionne_involontaire": bool(re.search(r"involuntar|coerc", low)),
                "mentionne_menaces": bool(re.search(r"\bthreat", low)),
                "mentionne_promesses": bool(re.search(r"\bpromis", low)),
                "mentionne_tromperie": bool(re.search(r"deceiv|decept|\blied\b|false evidence|trick", low)),
            })
            if issue == "indeterminee":
                probleme("issue non trouvee", "la phrase de conclusion n'a pas ete reconnue")
        documents.append(doc)

    tables = {"documents": pd.DataFrame(documents), "locuteurs": pd.DataFrame(locuteurs),
              "repliques": pd.DataFrame(repliques), "decisions": pd.DataFrame(decisions),
              "problemes_qualite": pd.DataFrame(problemes)}

    tables["problemes_qualite"].insert(0, "probleme_id", range(1, len(problemes) + 1))

    # Controles d'integrite : memes regles que les cles primaires / etrangeres d'Oracle
    d, r, l = tables["documents"], tables["repliques"], tables["locuteurs"]
    assert d.doc_id.is_unique and r.replique_id.is_unique
    assert not l.duplicated(["doc_id", "locuteur"]).any()
    assert set(r.doc_id) <= set(d.doc_id) and set(l.doc_id) <= set(d.doc_id)
    assert set(zip(r.doc_id, r.locuteur)) <= set(zip(l.doc_id, l.locuteur))
    assert (r.texte.str.len() > 0).all()

    for name, df in tables.items():
        try:
            df.to_csv(OUT / f"{name}.csv", index=False, encoding="utf-8")
        except PermissionError:                  # fichier ouvert dans Excel
            sys.exit(f"{name}.csv est ouvert dans un autre programme (Excel ?) : fermez-le puis relancez.")

    print(f"Tables ecrites dans {OUT}")
    for name, df in tables.items():
        print(f"  {name:18s} {len(df):6d} lignes")
    print("\nInterrogatoires :")
    print(d[d.type_document == "interrogatoire"][["doc_id", "methode_extraction", "format_transcription",
                                                  "nb_locuteurs", "nb_repliques", "exploitable"]].to_string(index=False))
    if len(tables["decisions"]):
        print("\nIssue des decisions :", tables["decisions"].issue_requete.value_counts().to_dict())
    print("\nProblemes :", tables["problemes_qualite"].probleme.value_counts().to_dict())
    print("\nDoublons detectes :", ", ".join(f"{d} = {o} ({s:.0%})" for d, o, s in doublons) or "aucun")


if __name__ == "__main__":
    main()
