"""
Projet ETICS (P02, Sujet 3) - Etape 4 : l'agent. Un PDF d'interrogatoire en entree -> verdict bon / mauvais / toxique.

C'est le systeme final du projet : il enchaine, pour UN document, toutes les briques construites sur le corpus.
  1. Lecture du PDF (PyMuPDF). PDF scanne sans couche texte -> OCR local (tesseract, page par page).
  2. Decoupage en repliques et roles par les regles (fonctions du script 02).
  3. Fiche et roles par le LLM (prompt du script 05). Decision de l'agent sur chaque role :
       - regles et LLM d'accord -> ce role ;
       - regles "enqueteur", LLM "autre"/"avocat" -> enqueteur (le LLM rate les abreviations : TH, RW...) ;
       - sinon -> role du LLM.
     Regle mesuree sur les 125 locuteurs du corpus verifies a la main : 94 % d'accord (regles seules 77 %,
     LLM seul 85 %).
     Agent : si aucun enqueteur n'est trouve, il redemande au LLM avec plus d'extraits de chaque locuteur ;
     s'il n'en trouve toujours pas (ou si le texte est en blocs sans locuteurs), il juge toutes les repliques et
     baisse la fiabilite.
  4. Toxicite verbale de chaque replique avec Detoxify (fonctions du script 03).
  5. Tactiques non ethiques des enqueteurs par le LLM (prompt et grille du script 06), fenetres de 25 repliques.
  6. Verdict, meme regle que la decision finale du corpus (script 06), fixee apres l'annotation humaine
     (150 repliques, 2 annotateurs, kappa 0,85 ; precision LLM 0,70, Detoxify 0,23) :
       toxique : une tactique de gravite 3 ; mauvais : une tactique de gravite 2 ; bon : sinon.
     Detoxify n'est plus qu'une alerte (repliques >= 0,5 a relire). Avec --sans-llm, verdict Detoxify seul.

Sorties dans resultats/<nom du pdf>/ : rapport.txt (lisible), verdict.json, fiche.json, repliques.csv, tactiques.csv
Reprise : les fenetres deja analysees par le LLM sont gardees (fenetres.jsonl) ; relancer reprend la ou ca s'arrete.

Usage (depuis Projet_Etics_BD/Projet_Etics_BD, apres source ~/.zshrc pour la cle Gemini) :
  ~/venvs/etics/bin/python scripts/analyser_pdf.py chemin/interrogatoire.pdf
  ~/venvs/etics/bin/python scripts/analyser_pdf.py doc.pdf --titre "Dustin Paxton police interview"
  ~/venvs/etics/bin/python scripts/analyser_pdf.py doc.pdf --sans-llm       (regles + Detoxify, sans quota)
  ~/venvs/etics/bin/python scripts/analyser_pdf.py doc.pdf --modele gemini-3.5-flash-lite
Modeles par defaut : gemini-3.1-flash-lite, puis modeles de secours si le quota du jour est atteint.
Interface web : scripts/app_etics.py (Streamlit) appelle la fonction analyser().
"""
import argparse
import importlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

import pandas as pd

SCRIPTS = Path(__file__).resolve().parent
ROOT = SCRIPTS.parent
RESULTATS = ROOT / "resultats"
# Modele principal puis modeles de secours si le quota du jour est atteint (voir llm_commun.py)
MODELES_DEFAUT = "gemini-3.1-flash-lite,gemini-3.1-flash-lite-preview,gemini-3-flash-preview,gemma-4-26b-a4b-it"
OCR_DPI = 300


# ---------------------------------------------------------------- 1. lecture du PDF
def lire_pdf(pdf, m02, log=print):
    import fitz
    with fitz.open(pdf) as d:
        n_pages = len(d)
        texte = "\n".join(p.get_text() for p in d)
        titre = (d.metadata or {}).get("title") or ""
    if len(texte) >= m02.MIN_CHARS_PER_PAGE * max(n_pages, 1):
        return texte, "couche texte du PDF", n_pages, titre
    deja = ROOT / "documents" / "ocr_local" / f"{Path(pdf).stem}.txt"   # PDF du corpus deja passe par ocr_local.py
    if deja.exists() and (ROOT / "documents" / "pdf") in Path(pdf).resolve().parents:
        log("  PDF scanne du corpus : OCR local deja fait (documents/ocr_local), reutilise")
        return deja.read_text(encoding="utf-8"), "OCR local tesseract (PDF scanne)", n_pages, titre
    log(f"  PDF scanne ({len(texte)} caracteres pour {n_pages} pages) : OCR local tesseract...")
    pages = []
    with fitz.open(pdf) as d, tempfile.TemporaryDirectory() as tmp:
        for i, page in enumerate(d):
            img = Path(tmp) / f"p{i}.png"
            page.get_pixmap(dpi=OCR_DPI).save(img)
            out = subprocess.run(["tesseract", str(img), "stdout", "--psm", "6", "-l", "eng"],
                                 capture_output=True, text=True)
            pages.append(out.stdout)
            if (i + 1) % 10 == 0:
                log(f"    OCR {i + 1}/{n_pages} pages")
    return "\n".join(pages), "OCR local tesseract (PDF scanne)", n_pages, titre


# ---------------------------------------------------------------- 3. roles (regles + LLM + agent)
SYSTEM_ROLES = """Tu es un assistant d'analyse de transcriptions d'interrogatoires de police (en anglais).
Aucun enqueteur n'a ete reconnu parmi les locuteurs. Pour chaque etiquette, regarde qui pose les questions,
qui dirige l'entretien, qui lit les droits : c'est l'enqueteur (policier, agent, detective). La personne qui
repond aux questions sur les faits est l'interroge. Reponds uniquement en JSON :
{"roles": {"ETIQUETTE": "enqueteur | interroge | avocat | autre"}}"""


def role_agent(regle, llm):
    if regle == "inconnu":
        return "inconnu"
    if regle == llm:
        return llm
    if regle == "enqueteur" and llm in ("autre", "avocat"):
        return "enqueteur"
    return llm if llm in ("enqueteur", "interroge", "avocat", "autre") else regle


def extraits_par_locuteur(reps, n=8):
    lignes = []
    for loc, g in reps.groupby("locuteur"):
        pris = g.iloc[len(g) // 3: len(g) // 3 + n] if len(g) > n else g
        lignes.append(f"- {loc} ({len(g)} repliques, {g.texte.str.contains('?', regex=False).mean():.0%} de questions) : "
                      + " / ".join(pris.texte.str[:200]))
    return "\n".join(lignes)


# ---------------------------------------------------------------- 4. Detoxify
def detoxify(reps, m03):
    if "modele" not in _DETOX:
        _DETOX["modele"], _DETOX["device"] = m03.charger_modele()
    modele, device = _DETOX["modele"], _DETOX["device"]
    textes, proprio = [], []
    for i, t in enumerate(reps.texte):
        for m in m03.morceaux(t):
            textes.append(m)
            proprio.append(i)
    scores = {c: [] for c in m03.CATEGORIES}
    for s in range(0, len(textes), m03.BATCH):
        res = modele.predict(textes[s:s + m03.BATCH])
        for c in m03.CATEGORIES:
            vals = res[c] if isinstance(res[c], (list, tuple)) else [res[c]]
            scores[c] += [float(v) for v in vals]
    par_rep = {c: [0.0] * len(reps) for c in m03.CATEGORIES}
    for k, i in enumerate(proprio):
        for c in m03.CATEGORIES:
            par_rep[c][i] = max(par_rep[c][i], scores[c][k])
    for c in m03.CATEGORIES:
        reps["score_" + c] = [round(v, 4) for v in par_rep[c]]
    cats = ["score_" + c for c in m03.CATS_ENQUETEUR]
    reps["score_detox"] = reps[cats].max(axis=1)
    reps["categorie_detox"] = reps[cats].idxmax(axis=1).str.replace("score_", "")
    return device


# ---------------------------------------------------------------- 5. tactiques
def tactiques(reps, a_juger, m06, llm, cli, cache, log=print):
    faites, modele_fen = {}, {}
    if cache.exists():
        for l in cache.read_text(encoding="utf-8").splitlines():
            if l.strip():
                f = json.loads(l)
                faites[f["fenetre"]] = f["tactiques"]
                modele_fen[f["fenetre"]] = f.get("modele")
    lignes = []
    nb_fen = (len(reps) + m06.WINDOW - 1) // m06.WINDOW
    for n, start in enumerate(range(0, len(reps), m06.WINDOW), 1):
        w = reps.iloc[start:start + m06.WINDOW]
        cibles = set(w.replique_id) & a_juger
        if not cibles:
            continue
        if start not in faites:
            texte = "\n".join(f"[{r.replique_id}] {'[A JUGER] ' if r.replique_id in cibles else ''}"
                              f"{r.locuteur} ({r.role}) : {str(r.texte)[:m06.MAX_CHARS]}" for r in w.itertuples())
            out = llm.ask_json(cli, m06.SYSTEM, texte)
            trouvees = [t for t in (out.get("tactiques") or [])
                        if t.get("replique_id") in cibles and t.get("categorie") in m06.CATEGORIES]
            faites[start] = trouvees
            modele_fen[start] = llm.modele_courant()
            with open(cache, "a", encoding="utf-8") as fh:
                fh.write(json.dumps({"fenetre": start, "tactiques": trouvees, "modele": llm.modele_courant()},
                                    ensure_ascii=False) + "\n")
            log(f"    fenetre {n}/{nb_fen} : {len(trouvees)} tactique(s)")
        for t in faites[start]:
            lignes.append({"replique_id": t["replique_id"], "categorie": t["categorie"], "gravite": m06.gravite(t),
                           "justification": t.get("justification"), "citation": t.get("citation"),
                           "modele": modele_fen.get(start)})
    tac = pd.DataFrame(lignes, columns=["replique_id", "categorie", "gravite", "justification", "citation", "modele"])
    return tac.drop_duplicates(["replique_id", "categorie"])


# ---------------------------------------------------------------- 6. verdict
def verdict(tac, cible, m03, avec_llm):
    g_max = int(tac.gravite.max()) if len(tac) else 0
    d_max = float(cible.score_detox.max()) if len(cible) else 0.0
    detox = "toxique" if d_max >= m03.SEUIL_FORT else "mauvais" if d_max >= m03.SEUIL_MOYEN else "bon"
    llm = "toxique" if g_max >= 3 else "mauvais" if g_max == 2 else "bon"
    if not avec_llm:
        final = detox
        source = "Detoxify seul (option --sans-llm : tactiques polies non recherchees, faux positifs frequents)"
    else:
        final = llm
        source = (f"tactiques reperees par le LLM (gravite max {g_max})" if g_max >= 2
                  else "aucune tactique de gravite 2 ou 3 reperee par le LLM")
        if detox == "toxique" and llm != "toxique":
            source += " ; alerte Detoxify (score >= 0,5) : repliques a relire, souvent un juron"

    return final, {"verdict_llm": llm if avec_llm else None, "gravite_max": g_max,
                   "verdict_detoxify": detox, "score_detox_max": round(d_max, 4), "source_du_verdict": source}


# ---------------------------------------------------------------- rapport
def rapport(nom, info, fiche, reps, cible, tac):
    L = [f"ETICS - analyse de {nom}  ({info['date_analyse']})", "=" * 78,
         f"VERDICT : {info['verdict'].upper()}   (fiabilite {info['fiabilite']})",
         f"  source : {info['source_du_verdict']}",
         f"  LLM : {info['verdict_llm']} (gravite max {info['gravite_max']}, {info['nb_tactiques']} tactique(s))"
         f"   Detoxify : {info['verdict_detoxify']} (score max {info['score_detox_max']})",
         f"  regle : {info['regle']}", "",
         f"Document : {info['pages']} pages, {info['methode_extraction']}, format {info['format_transcription']},"
         f" {len(reps)} repliques, {len(cible)} jugees"]
    if info["remarques"]:
        L += ["Remarques de l'agent :"] + [f"  - {r}" for r in info["remarques"]]
    if fiche:
        L += ["", "Fiche (LLM) :"] + [f"  {k} : {v}" for k, v in fiche.items() if k != "roles" and v not in (None, "")]
    L += ["", "Locuteurs :"]
    for loc, g in reps.groupby("locuteur", sort=False):
        L.append(f"  {loc:30s} {g.role.iloc[0]:10s} {len(g):5d} repliques")
    L += ["", "Tactiques reperees (de la plus grave a la moins grave) :"]
    if tac.empty:
        L.append("  aucune")
    else:
        t = tac.merge(reps[["replique_id", "rang", "locuteur"]], on="replique_id")
        L.append("  par categorie : " + ", ".join(f"{c} ({n})" for c, n in t.categorie.value_counts().items()))
        for r in t.sort_values(["gravite", "rang"], ascending=[False, True]).head(25).itertuples():
            L.append(f"  [gravite {r.gravite}] {r.categorie} - replique {r.rang} ({r.locuteur})")
            L.append(f"      \"{str(r.citation)[:160]}\"")
            L.append(f"      {r.justification}")
        if len(t) > 25:
            L.append(f"  ... {len(t) - 25} autres dans tactiques.csv")
    L += ["", "Repliques les plus toxiques selon Detoxify (repliques jugees) :"]
    for r in cible.sort_values("score_detox", ascending=False).head(5).itertuples():
        L.append(f"  {r.score_detox:.2f} {r.categorie_detox:15s} replique {r.rang} ({r.locuteur}) : "
                 f"{str(r.texte)[:120]}")
    return "\n".join(L)


_MODULES = {}
_DETOX = {}


def modules(avec_llm):
    """Charge les scripts du projet une seule fois (l'application web les reutilise d'une analyse a l'autre)."""
    sys.path.insert(0, str(SCRIPTS))
    noms = ["02_extraction_bd", "03_moderation_toxicite"] + (["05_llm_fiches", "06_llm_tactiques_decision"] if avec_llm else [])
    for n in noms:
        if n not in _MODULES:
            _MODULES[n] = importlib.import_module(n)
    return _MODULES


def analyser(pdf, titre=None, sans_llm=False, modele=None, sortie=None, log=print):
    """Analyse complete d'un PDF. Renvoie (info, fiche, reps, cible, tac, dossier, texte du rapport).
    log : fonction qui recoit les messages d'avancement (print en ligne de commande, l'appli web sinon)."""
    pdf = Path(pdf).expanduser().resolve()
    if not pdf.exists():
        raise FileNotFoundError(f"Fichier introuvable : {pdf}")
    if modele:
        os.environ["ETICS_LLM_MODELS"] = modele
    os.environ.setdefault("ETICS_LLM_MODELS", os.environ.get("ETICS_ANALYSE_MODEL", MODELES_DEFAUT))
    avec_llm = not sans_llm
    mods = modules(avec_llm)
    m02, m03 = mods["02_extraction_bd"], mods["03_moderation_toxicite"]
    if avec_llm:
        m05, m06 = mods["05_llm_fiches"], mods["06_llm_tactiques_decision"]
        import llm_commun
        cli = llm_commun.client()
    out = Path(sortie) if sortie else RESULTATS / pdf.stem
    out.mkdir(parents=True, exist_ok=True)
    debut = time.time()
    remarques = []

    # 1-2. texte, repliques, roles par les regles
    log(f"[1/6] Lecture de {pdf.name}")
    texte, methode, n_pages, titre_pdf = lire_pdf(pdf, m02, log)
    titre = titre or titre_pdf or pdf.stem
    lignes = m02.clean_lines(texte)
    n_mots = sum(len(l.split()) for l in lignes)
    if n_mots < 200:
        raise ValueError(f"Texte inexploitable : {n_mots} mots extraits.")
    log(f"[2/6] Decoupage en repliques ({n_mots} mots, {methode})")
    fmt, turns = m02.split_turns(lignes)
    roles_regles, stats = m02.assign_roles(turns, titre)
    reps = pd.DataFrame([{"replique_id": f"R{i:05d}", "rang": i, "locuteur": s, "texte": t,
                          "role_regles": roles_regles[s]} for i, (s, t) in enumerate(turns, 1)])
    blocs = fmt.startswith("aucun")
    if blocs:
        remarques.append("locuteurs non reconnus : texte decoupe en blocs, toutes les repliques sont jugees")
    if "OCR" in methode:
        remarques.append("PDF scanne : texte lu par OCR, erreurs de lecture possibles")

    # 3. fiche + roles par le LLM, decision de l'agent
    fiche, roles = {}, dict(roles_regles)
    if avec_llm:
        log(f"[3/6] Fiche et roles par le LLM ({llm_commun.modele_courant()})")
        locs = pd.DataFrame([{"locuteur": s, "nb_repliques": st["n"]} for s, st in stats.items()])
        rep05 = reps.rename(columns={"role_regles": "role"})
        doc = pd.Series({"titre": titre})
        rep_llm = llm_commun.ask_json(cli, m05.SYSTEM, m05.build_prompt(doc, locs, rep05))
        fiche = {c: rep_llm.get(c) for c in m05.FICHE_COLUMNS if c not in ("doc_id", "modele")}
        roles_llm = rep_llm.get("roles") or {}
        roles = {s: role_agent(r, roles_llm.get(s)) for s, r in roles_regles.items()}
        if not blocs and "enqueteur" not in roles.values():
            log("      aucun enqueteur trouve : l'agent redemande au LLM avec plus d'extraits")
            rep2 = llm_commun.ask_json(cli, SYSTEM_ROLES, f"Titre : {titre}\n\nLocuteurs :\n{extraits_par_locuteur(reps)}")
            r2 = {s: r for s, r in (rep2.get("roles") or {}).items()
                  if s in roles and r in ("enqueteur", "interroge", "avocat", "autre")}
            if "enqueteur" in r2.values():
                roles = {s: (r2[s] if s in r2 else roles[s]) for s in roles}
                remarques.append("roles corriges par une 2e question au LLM (aucun enqueteur au 1er essai)")
        fiche["roles"] = {s: {"regles": roles_regles[s], "llm": roles_llm.get(s), "retenu": roles[s]} for s in roles}
    else:
        log("[3/6] Roles par les regles seulement (sans LLM)")
    reps["role"] = reps.locuteur.map(roles)
    juger_tout = not (reps.role == "enqueteur").any()
    if juger_tout and not blocs:
        remarques.append("aucun enqueteur identifie : toutes les repliques sont jugees")
    cible = reps if juger_tout else reps[reps.role == "enqueteur"]
    fiabilite = "faible" if juger_tout else "moyenne (OCR)" if "OCR" in methode else "normale"

    # 4. Detoxify
    log(f"[4/6] Detoxify sur {len(reps)} repliques")
    device = detoxify(reps, m03)
    cible = reps.loc[cible.index]

    # 5. tactiques
    tac = pd.DataFrame(columns=["replique_id", "categorie", "gravite", "justification", "citation", "modele"])
    if avec_llm:
        nb = sum(1 for s in range(0, len(reps), m06.WINDOW)
                 if set(reps.iloc[s:s + m06.WINDOW].replique_id) & set(cible.replique_id))
        log(f"[5/6] Tactiques par le LLM : {nb} fenetre(s) de {m06.WINDOW} repliques")
        tac = tactiques(reps, set(cible.replique_id), m06, llm_commun, cli, out / "fenetres.jsonl", log)
    else:
        log("[5/6] Tactiques : non recherchees (sans LLM)")

    # 6. verdict et sorties
    log("[6/6] Verdict")
    final, detail = verdict(tac, cible, m03, avec_llm)
    modeles = sorted(tac.modele.dropna().unique()) if len(tac) else []
    info = {"document": pdf.name, "verdict": final, "fiabilite": fiabilite, **detail,
            "nb_tactiques": len(tac), "nb_tactiques_graves": int((tac.gravite >= 3).sum()) if len(tac) else 0,
            "categories": tac.categorie.value_counts().to_dict() if len(tac) else {},
            "regle": ("toxique si tactique de gravite 3 ; mauvais si gravite 2 ; sinon bon (LLM seul, Detoxify "
                      "en alerte ; regle validee par l'annotation : precision LLM 0,70, Detoxify 0,23)")
                     if avec_llm else f"Detoxify seul : toxique >= {m03.SEUIL_FORT}, mauvais >= {m03.SEUIL_MOYEN}",
            "remarques": remarques, "pages": n_pages, "methode_extraction": methode,
            "format_transcription": fmt, "nb_repliques": len(reps), "nb_repliques_jugees": len(cible),
            "modele_llm": (", ".join(modeles) or llm_commun.modele_courant()) if avec_llm else None,
            "modele_toxicite": f"{m03.MODEL} ({device})",
            "duree_s": round(time.time() - debut), "date_analyse": datetime.now().isoformat(timespec="seconds")}

    t_par_rep = tac.groupby("replique_id").categorie.apply(lambda s: ", ".join(s)) if len(tac) else {}
    reps["tactiques_llm"] = reps.replique_id.map(t_par_rep) if len(tac) else None
    reps["jugee"] = reps.replique_id.isin(cible.replique_id)
    cols = ["replique_id", "rang", "locuteur", "role_regles", "role", "jugee", "score_detox", "categorie_detox",
            "tactiques_llm", "texte"]
    reps[cols].to_csv(out / "repliques.csv", index=False, encoding="utf-8")
    tac.to_csv(out / "tactiques.csv", index=False, encoding="utf-8")
    (out / "verdict.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    (out / "fiche.json").write_text(json.dumps(fiche, ensure_ascii=False, indent=2), encoding="utf-8")
    texte_rapport = rapport(pdf.name, info, {k: v for k, v in fiche.items() if k != "roles"}, reps, cible, tac)
    (out / "rapport.txt").write_text(texte_rapport + "\n", encoding="utf-8")
    return info, fiche, reps, cible, tac, out, texte_rapport


def main():
    ap = argparse.ArgumentParser(description="PDF d'interrogatoire -> verdict bon / mauvais / toxique")
    ap.add_argument("pdf")
    ap.add_argument("--titre", help="titre du document (aide a reconnaitre la personne interrogee)")
    ap.add_argument("--sans-llm", action="store_true", help="regles + Detoxify seulement (pas de quota)")
    ap.add_argument("--modele", help=f"modele(s) Gemini separes par des virgules (defaut {MODELES_DEFAUT})")
    ap.add_argument("--sortie", help="dossier de resultats (defaut resultats/<nom du pdf>)")
    args = ap.parse_args()
    try:
        info, *_, out, texte = analyser(args.pdf, args.titre, args.sans_llm, args.modele, args.sortie)
    except (FileNotFoundError, ValueError) as e:
        sys.exit(str(e))
    print("\n" + texte)
    print(f"\nResultats dans {out} ({info['duree_s']} s)")


if __name__ == "__main__":
    main()
