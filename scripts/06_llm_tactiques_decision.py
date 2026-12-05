"""
Projet ETICS (P02, Sujet 3) - Etape 6 : le LLM repere les tactiques non ethiques, puis decision finale.

Pourquoi un LLM en plus d'omni-moderation (etape 03) ? Le modele de moderation ne voit que la
toxicite verbale (insultes, menaces explicites, haine). Les interrogatoires coercitifs sont souvent
polis : fausse promesse de clemence, mensonge sur les preuves, refus d'ecouter une demande d'avocat.
Le LLM lit les repliques avec leur contexte et classe chaque replique d'enqueteur selon cette grille :

  menace                   menace de peine plus lourde, de violence, de consequences pour les proches
  fausse_promesse          promesse de clemence, de liberation, d'aide en echange d'aveux
  affirmation_preuves      preuves affirmees pour faire pression ("on a ton ADN", "ton complice a avoue") ;
                           le LLM ne peut pas savoir si c'est faux : il ne parle de mensonge que si le texte
                           le montre (avant le 3 dec. 2026 : "mensonge_preuves")
  minimisation             minimiser la gravite des faits pour obtenir un aveu
  pression_psychologique   accusation repetee, refus d'entendre les denegations, epuisement
  humiliation_insulte      insulte, moquerie, propos degradants
  non_respect_droits       ignorer une demande d'avocat ou de silence, droits mal expliques
  discrimination           propos sur l'origine, le genre, la religion, le handicap
Gravite : 1 = leger, 2 = net, 3 = grave (coercitif).

Decision finale par interrogatoire (hypotheses de depart) :
  toxique : au moins une tactique de gravite 3, ou verdict "toxique" de la moderation (etape 03)
  mauvais : au moins une tactique de gravite 2, ou verdict "mauvais" de la moderation
  bon     : sinon

Entree : bd/repliques.csv, bd/roles_llm.csv (etape 05, facultatif), bd/toxicite_documents.csv (etape 03, facultatif)
Sortie : bd/tactiques_llm.csv (1 ligne par tactique reperee) et bd/decision_finale.csv (1 ligne par interrogatoire)

Usage : python scripts/06_llm_tactiques_decision.py                 (tout le corpus, reprise automatique)
        python scripts/06_llm_tactiques_decision.py --docs INT008   (test)
        python scripts/06_llm_tactiques_decision.py --decision-seule  (recalcule la decision sans appeler le LLM)
"""
import argparse

import pandas as pd

from llm_commun import BD, MODEL, append_csv, ask_json, client, done_ids, modele_courant

TACTIQUES = BD / "tactiques_llm.csv"
FAITS = BD / "fenetres_llm.csv"        # fenetres deja analysees (pour la reprise)
DECISION = BD / "decision_finale.csv"
WINDOW = 25                            # repliques envoyees ensemble, pour que le LLM ait le contexte
MAX_CHARS = 700
CATEGORIES = {"menace", "fausse_promesse", "affirmation_preuves", "minimisation", "pression_psychologique",
              "humiliation_insulte", "non_respect_droits", "discrimination"}
TACTIQUE_COLUMNS = ["replique_id", "doc_id", "categorie", "gravite", "justification", "citation", "modele"]

SYSTEM = """Tu es un expert en éthique des interrogatoires de police (méthodes PEACE et Reid,
jurisprudence sur les aveux involontaires). On te donne une suite de répliques numérotées d'un
interrogatoire (en anglais). Pour chaque réplique marquée [A JUGER], dis si l'enquêteur utilise
une tactique non éthique de cette grille :
- menace : peine plus lourde, violence, conséquences pour les proches si la personne ne parle pas ;
- fausse_promesse : clémence, libération, aide promise en échange d'aveux ;
- affirmation_preuves : BLUFF ou EXAGÉRATION sur les preuves pour décourager la personne : preuves
  annoncées de façon vague ou absolue ("I've got everything", "it's a slam dunk", "we have enough to
  convict you, no question"), ou preuve que le texte montre fausse. Présenter normalement un témoignage,
  un rapport médical ou un élément du dossier n'est PAS une tactique : c'est le travail d'enquête.
  Gravité 2 au maximum. N'écris "mensonge" que si le texte lui-même montre que c'est faux ;
- minimisation : présenter les faits comme moins graves ou excusables pour obtenir un aveu ;
- pression_psychologique : refus RÉPÉTÉ d'écouter les dénégations, présomption de culpabilité affirmée
  comme non discutable ("it's not a matter of if you did it", "your denials don't get you anywhere"),
  épuisement. Une accusation directe isolée ("You beat him") n'est pas une tactique ;
- humiliation_insulte : insulte, moquerie, propos dégradants envers la personne interrogée ;
- non_respect_droits : demande d'avocat ou de silence ignorée ou découragée, droits mal expliqués ;
- discrimination : propos sur l'origine, le genre, la religion, l'orientation, le handicap.
Gravité :
  3 = grave, de nature à rendre un aveu involontaire : menace de peine plus lourde ou de violence,
      promesse de libération ou de clémence en échange d'aveux, demande d'avocat ou de silence ignorée
      ou découragée, discrimination ;
  2 = tactique nette, sans contrainte directe (minimisation appuyée, bluff sur les preuves, pression répétée) ;
  1 = tactique légère ou ambiguë.

Ce qui n'est PAS une tactique non éthique (ne le signale pas) :
- une question directe sur les faits, même dure ou répétée une fois ("Why did you hit him?") ;
- une demande d'attention ou de calme ("Look at me", "Calm down", "Listen") ;
- une interruption isolée, un prénom prononcé pour reprendre la parole ("Dustin...") ;
- reformuler ou répéter les mots de la personne pour vérifier ;
- reprendre un juron ou un mot employé par la personne interrogée ;
- confronter la personne à un témoignage ou à une preuve précise ("Abe told us he saw you", "the doctor
  says these injuries are fresh") ;
- une accusation directe isolée, ou dire qu'on ne croit pas la personne une fois ;
- les formalités (lecture des droits, identité, offrir à boire).
Ne signale une réplique que si la tactique y est clairement présente ; dans le doute, ne la signale pas.
Le contexte (répliques précédentes) sert à juger, par exemple une demande d'avocat ignorée.

Écris la justification en français correct, avec les accents, en une phrase.
Réponds uniquement en JSON :
{"tactiques": [{"replique_id": "...", "categorie": "...", "gravite": 1, "justification": "une phrase en français", "citation": "extrait court en anglais"}]}
Si aucune réplique n'est concernée : {"tactiques": []}"""


def gravite(t):
    """Gravite bornee entre 1 et 3 (contrainte Oracle) ; 2 au maximum pour un bluff sur les preuves."""
    try:
        g = int(t.get("gravite") or 1)
    except (TypeError, ValueError):
        g = 1
    g = min(max(g, 1), 3)
    return min(g, 2) if t.get("categorie") == "affirmation_preuves" else g


def load_repliques(docs):
    reps = pd.read_csv(BD / "repliques.csv")
    if (BD / "roles_llm.csv").exists():          # role final (etape 2), a defaut role propose par le LLM
        roles = pd.read_csv(BD / "roles_llm.csv")
        col = "role_final" if "role_final" in roles.columns else "role_llm"
        reps = reps.merge(roles[["doc_id", "locuteur", col]], on=["doc_id", "locuteur"], how="left")
        reps["role"] = reps[col].fillna(reps.role)
    if docs:
        reps = reps[reps.doc_id.isin(docs)]
    return reps.sort_values(["doc_id", "rang"])


def analyse(docs):
    cli = client()
    reps = load_repliques(docs)
    deja = done_ids(FAITS, "fenetre_id")
    for doc_id, g in reps.groupby("doc_id"):
        juger_tout = not (g.role == "enqueteur").any()   # locuteurs inconnus : on juge tout
        for start in range(0, len(g), WINDOW):
            fenetre_id = f"{doc_id}_{start:05d}"
            if fenetre_id in deja:
                continue
            w = g.iloc[start:start + WINDOW]
            a_juger = set(w.replique_id if juger_tout else w[w.role == "enqueteur"].replique_id)
            rows = []
            if a_juger:
                texte = "\n".join(
                    f"[{r.replique_id}] {'[A JUGER] ' if r.replique_id in a_juger else ''}"
                    f"{r.locuteur} ({r.role}) : {str(r.texte)[:MAX_CHARS]}" for r in w.itertuples())
                out = ask_json(cli, SYSTEM, texte)
                for t in out.get("tactiques") or []:
                    if t.get("replique_id") in a_juger and t.get("categorie") in CATEGORIES:
                        rows.append({"replique_id": t["replique_id"], "doc_id": doc_id,
                                     "categorie": t["categorie"], "gravite": gravite(t),
                                     "justification": t.get("justification"), "citation": t.get("citation"),
                                     "modele": modele_courant()})
            append_csv(rows, TACTIQUES, TACTIQUE_COLUMNS)
            append_csv([{"fenetre_id": fenetre_id, "doc_id": doc_id, "nb_tactiques": len(rows)}],
                       FAITS, ["fenetre_id", "doc_id", "nb_tactiques"])
        print(f"{doc_id} analyse")


def decision():
    analyses = pd.read_csv(FAITS).doc_id.unique() if FAITS.exists() else []
    tac = pd.read_csv(TACTIQUES) if TACTIQUES.exists() else pd.DataFrame(columns=TACTIQUE_COLUMNS)
    tac = tac.drop_duplicates(["replique_id", "categorie"])
    mod = pd.read_csv(BD / "toxicite_documents.csv") if (BD / "toxicite_documents.csv").exists() else None
    rows = []
    for doc_id in analyses:
        t = tac[tac.doc_id == doc_id]
        verdict_mod = None
        if mod is not None and doc_id in set(mod.doc_id):
            verdict_mod = mod.loc[mod.doc_id == doc_id, "verdict"].iloc[0]
        g_max = int(t.gravite.max()) if len(t) else 0
        # Regle finale (5 dec. 2026, apres annotation de 150 repliques par 2 personnes, kappa 0,85) :
        # le verdict vient du LLM seul (precision 0,70 ; 0,90 en gravite 3) ; Detoxify (precision 0,23) n'est plus
        # qu'une alerte, gardee dans verdict_moderation. Ancienne regle (LLM ou Detoxify) : annotation/decision_finale_regle_v1.csv
        verdict = "toxique" if g_max >= 3 else "mauvais" if g_max == 2 else "bon"
        raisons = [f"{c} ({n})" for c, n in t.categorie.value_counts().items()]
        rows.append({"doc_id": doc_id, "verdict_final": verdict, "verdict_moderation": verdict_mod,
                     "nb_tactiques": len(t), "gravite_max": g_max,
                     "nb_tactiques_graves": int((t.gravite >= 3).sum()),
                     "tactiques_reperees": ", ".join(raisons) or None, "modele_llm": ", ".join(sorted(t.modele.dropna().unique())) or MODEL})
    res = pd.DataFrame(rows)
    res.to_csv(DECISION, index=False, encoding="utf-8")
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--docs", help="doc_id separes par des virgules (test)")
    ap.add_argument("--decision-seule", action="store_true", help="recalculer la decision sans appeler le LLM")
    args = ap.parse_args()
    if not args.decision_seule:
        analyse(args.docs.split(",") if args.docs else None)
    res = decision()
    if res.empty:
        print("Aucun interrogatoire analyse.")
        return
    print("\nDecision finale :", res.verdict_final.value_counts().to_dict())
    print(res[["doc_id", "verdict_final", "verdict_moderation", "nb_tactiques", "gravite_max",
               "tactiques_reperees"]].to_string(index=False))


if __name__ == "__main__":
    main()
