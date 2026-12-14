"""
Projet ETICS - fonctions communes aux etapes LLM (05 et 06), avec Gemini (cle gratuite Google AI Studio).

Gemini accepte le format d'appel d'OpenAI : on utilise la bibliotheque openai avec l'adresse de Gemini.
  Cle    : variable d'environnement GEMINI_API_KEY (ne jamais l'ecrire dans un fichier du projet)
  Modele : variable d'environnement ETICS_LLM_MODEL (ex. un modele "flash" ; voir la liste avec
           ~/venvs/etics/bin/python scripts/llm_commun.py)
  Pause  : variable ETICS_LLM_PAUSE (secondes entre deux appels, 4 par defaut) pour rester sous le quota gratuit.

Usage seul : ~/venvs/etics/bin/python scripts/llm_commun.py   -> affiche les modeles disponibles avec la cle
"""
import json
import os
import re
import sys
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
BD = ROOT / "bd"
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
MODEL = os.environ.get("ETICS_LLM_MODEL", "")
# Modeles de secours (4 dec. 2026) : quand le quota du jour d'un modele est atteint, on passe au suivant.
# ETICS_LLM_MODELS="modele1,modele2,..." (le premier remplace ETICS_LLM_MODEL). Chaque ligne produite garde le nom
# du modele qui l'a vraiment produite (modele_courant()).
MODELES = [m.strip() for m in os.environ.get("ETICS_LLM_MODELS", MODEL).split(",") if m.strip()]
if MODELES:
    MODEL = MODELES[0]
_courant = 0
PAUSE = float(os.environ.get("ETICS_LLM_PAUSE", "4"))
_dernier_appel = 0.0


def client():
    if not os.environ.get("GEMINI_API_KEY"):
        raise RuntimeError("GEMINI_API_KEY absente (en local : export GEMINI_API_KEY=... ; en ligne : secrets de l'hebergeur)")
    from openai import OpenAI
    return OpenAI(api_key=os.environ["GEMINI_API_KEY"], base_url=GEMINI_URL)


def modele_courant():
    return MODELES[_courant] if MODELES else MODEL


def verifier_modele():
    if not MODEL:
        sys.exit("ETICS_LLM_MODEL absente. Choisir un modele dans la liste : "
                 "~/venvs/etics/bin/python scripts/llm_commun.py, puis export ETICS_LLM_MODEL=...")


def lire_json(texte):
    """Reponse du modele -> dict, meme si elle est entouree de ```json ... ```."""
    texte = re.sub(r"^\s*```(?:json)?\s*|\s*```\s*$", "", texte.strip())
    try:
        return json.loads(texte)
    except json.JSONDecodeError:
        # Modeles qui ecrivent leur raisonnement avant le JSON (ex. Gemma : <thought>...</thought>)
        texte = re.sub(r"<thought>.*?</thought>", "", texte, flags=re.S)
        debut, fin = texte.find("{"), texte.rfind("}")
        if debut < 0 or fin < debut:
            raise
        return json.loads(texte[debut:fin + 1])


def ask_json(cli, system, user):
    """Appelle le LLM et renvoie sa reponse en JSON. Pause entre deux appels ; en cas de quota depasse (429),
    attente de plus en plus longue avant de reessayer."""
    global _dernier_appel, _courant
    verifier_modele()
    quota_suite = 0
    essais = int(os.environ.get("ETICS_LLM_ESSAIS", "8"))        # l'app web en met moins : reponse rapide
    attente_max = float(os.environ.get("ETICS_LLM_ATTENTE_MAX", "1e9"))
    for attempt in range(essais):
        attente = PAUSE - (time.time() - _dernier_appel)
        if attente > 0:
            time.sleep(attente)
        try:
            _dernier_appel = time.time()
            resp = cli.chat.completions.create(
                model=modele_courant(), temperature=0, response_format={"type": "json_object"},
                messages=[{"role": "system", "content": system}, {"role": "user", "content": user}])
            return lire_json(resp.choices[0].message.content)
        except Exception as e:
            quota = "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e) or "rate" in str(e).lower()
            # 503 = modele surcharge cote Google (frequent pour flash-lite) : on change aussi de modele
            surcharge = "503" in str(e) or "UNAVAILABLE" in str(e) or "overloaded" in str(e).lower()
            quota_suite = quota_suite + 1 if (quota or surcharge) else 0
            if quota_suite >= 2 and _courant + 1 < len(MODELES):
                _courant += 1
                print(f"  {'quota atteint' if quota else 'modele surcharge'} : passage au modele {modele_courant()}")
                quota_suite = 0
                continue
            wait = 30 * 2 ** attempt if quota else (3 if surcharge else 2 * 2 ** attempt)
            print(f"  erreur LLM ({type(e).__name__}: {str(e)[:200]}) - nouvel essai dans {wait}s")
            time.sleep(min(wait, attente_max))
    raise RuntimeError(f"LLM indisponible apres {essais} essais (quota du jour atteint ?) : relancer plus tard, "
                       "le script reprend la ou il s'est arrete.")


def append_csv(rows, path, columns):
    """Ajoute des lignes a un CSV (reprise possible si le script est interrompu)."""
    if rows:
        pd.DataFrame(rows, columns=columns).to_csv(path, mode="a", index=False, encoding="utf-8",
                                                   header=not path.exists())


def done_ids(path, column):
    return set(pd.read_csv(path)[column]) if path.exists() else set()


if __name__ == "__main__":
    cli = client()
    print("Modeles disponibles avec cette cle :")
    for m in sorted(cli.models.list(), key=lambda m: m.id):
        print("  ", m.id.replace("models/", ""))
