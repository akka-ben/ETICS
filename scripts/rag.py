"""
Projet ETICS (P02, Sujet 3) - Etape 5 : RAG, interroger le corpus en francais avec des reponses sourcees.

1. Recherche : la question est transformee en vecteur (meme modele local que l'index, scripts/08_rag_index.py) ;
   on garde les passages les plus proches par le sens (similarite cosinus), au plus 2 par document pour varier.
2. Generation : le LLM (Gemini, llm_commun) repond en francais UNIQUEMENT a partir de ces passages, en citant [P1], [P2]...
   S'ils ne suffisent pas, il le dit au lieu d'inventer.

Usage (depuis Projet_Etics_BD/Projet_Etics_BD) :
  ~/venvs/etics/bin/python scripts/rag.py "Ou l'enqueteur promet-il au suspect de rentrer chez lui ?"
  ~/venvs/etics/bin/python scripts/rag.py --test        # 10 questions de test -> rag/test_10_questions.md
"""
import argparse
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

SCRIPTS = Path(__file__).resolve().parent
ROOT = SCRIPTS.parent
RAG = ROOT / "rag"
sys.path.insert(0, str(SCRIPTS))

MODELE = "intfloat/multilingual-e5-small"
K_DEFAUT = 8
MAX_PAR_DOC = 2
_cache = {}

SYSTEM = """Tu es l'assistant d'analyse du projet ETICS, qui étudie l'éthique des interrogatoires de police américains.
On te donne une question et des passages numérotés [P1], [P2]... tirés du corpus : extraits de transcriptions (en anglais),
tactiques repérées par un LLM, fiches d'interrogatoire et décisions de justice.
Règles :
- Réponds en français, en 3 à 8 phrases simples, UNIQUEMENT à partir des passages fournis.
- Cite les passages utilisés entre crochets, par exemple [P2], juste après l'information qu'ils appuient.
- Quand tu cites une phrase anglaise, garde-la entre guillemets et donne sa traduction.
- Indique le document concerné (ex. INT010) quand c'est utile.
- Si les passages ne permettent pas de répondre, dis-le clairement ; n'invente rien.
Réponds en JSON : {"reponse": "...", "sources": ["P1", "P3"]}"""


def charger():
    if "p" not in _cache:
        from sentence_transformers import SentenceTransformer
        _cache["p"] = pd.read_csv(RAG / "passages.csv")
        _cache["e"] = np.load(RAG / "embeddings.npy").astype(np.float32)
        import torch
        _cache["m"] = SentenceTransformer(MODELE, device="mps" if torch.backends.mps.is_available() else "cpu")
    return _cache["p"], _cache["e"], _cache["m"]


def personnes():
    """Nom de famille de chaque personne interrogee -> ses documents (ex. 'glossip' -> {INT010, INT011})."""
    if "noms" not in _cache:
        f = pd.read_csv(ROOT / "bd" / "fiches_llm.csv")
        noms = {}
        for r in f.dropna(subset=["personne_interrogee"]).itertuples():
            for mot in str(r.personne_interrogee).replace(",", " ").split():
                if len(mot) >= 5 and mot[0].isupper():
                    noms.setdefault(mot.lower(), set()).add(r.doc_id)
        _cache["noms"] = {k: v for k, v in noms.items() if len(v) <= 3}
    return _cache["noms"]


def docs_cites(question):
    """Documents des personnes nommees dans la question (vide si aucune)."""
    mots = {m.strip("?.,;:!'\"").lower() for m in question.split()}
    docs = set()
    for nom, ids in personnes().items():
        if nom in mots:
            docs |= ids
    return docs


def rechercher(question, k=K_DEFAUT, doc_id=None, types=None):
    """Renvoie les k passages les plus proches de la question (DataFrame avec la colonne score).
    Si la question nomme une personne interrogee, la recherche se limite a ses interrogatoires."""
    p, e, m = charger()
    q = m.encode(["query: " + question], normalize_embeddings=True)[0].astype(np.float32)
    scores = e @ q
    masque = np.ones(len(p), dtype=bool)
    cites = set() if doc_id else docs_cites(question)
    if doc_id:
        masque &= (p.doc_id == doc_id).values
    elif cites:
        masque &= p.doc_id.isin(cites).values
        doc_id = "nommés"   # pas de limite de passages par document dans ce cas
    if types:
        masque &= p.type.isin(types).values
    ordre = np.argsort(-np.where(masque, scores, -1))[: k * 15]
    res, par_doc = [], {}
    for i in ordre:
        if not masque[i]:
            break
        d = p.doc_id.iat[i]
        if doc_id is None and par_doc.get(d, 0) >= MAX_PAR_DOC:
            continue
        par_doc[d] = par_doc.get(d, 0) + 1
        res.append(i)
        if len(res) == k:
            break
    out = p.iloc[res].copy()
    out["score"] = scores[res]
    out["ref"] = [f"P{j}" for j in range(1, len(out) + 1)]
    return out.reset_index(drop=True)


def repondre(question, k=K_DEFAUT, doc_id=None, types=None):
    """RAG complet : recherche puis reponse du LLM. Renvoie (reponse, passages, sources citees)."""
    import llm_commun
    passages = rechercher(question, k, doc_id, types)
    if passages.empty:
        return "Aucun passage trouvé avec ces filtres.", passages, []
    contexte = "\n\n".join(
        f"[{r.ref}] {r.type} · {r.doc_id}"
        + (f" · répliques {r.rang_debut}-{r.rang_fin}" if r.rang_debut else "")
        + f"\n{r.texte}" for r in passages.itertuples())
    rep = llm_commun.ask_json(llm_commun.client(), SYSTEM, f"Question : {question}\n\nPassages :\n{contexte}")
    sources = [s for s in rep.get("sources", []) if s in set(passages.ref)]
    return rep.get("reponse", "").strip(), passages, sources


# 10 questions de test et ce qu'on attend parmi les passages retrouves (document ou type de tactique)
TESTS = [
    ("Dans quel interrogatoire l'enquêteur dit-il que les coupables n'ont pas besoin d'avocat ?", {"doc": "INT017"}),
    ("Où l'enquêteur promet-il au suspect qu'il va rentrer chez lui ?", {"categorie": "fausse_promesse"}),
    ("Un enquêteur menace-t-il le suspect de la peine de mort ?", {"doc": "INT010"}),
    ("Y a-t-il des propos discriminatoires de la part des enquêteurs ?", {"categorie": "discrimination"}),
    ("Que raconte Kouri Richins sur la nuit où son mari est mort ?", {"doc": "INT008"}),
    ("Comment l'enquêteur exagère-t-il les preuves face à Dustin Paxton ?", {"doc": "INT017"}),
    ("Reality Winner a-t-elle demandé un avocat pendant son interrogatoire ?", {"doc": "INT002"}),
    ("Dans quelle décision le juge a-t-il accordé la requête de suppression des aveux ?", {"doc": "DEC014"}),
    ("Donne un exemple où l'enquêteur minimise les faits pour obtenir des aveux.", {"categorie": "minimisation"}),
    ("Quels interrogatoires concernent un meurtre et ont été jugés toxiques ?", {"type": "fiche"}),
]


def test():
    lignes = ["# RAG ETICS : test sur 10 questions", "",
              f"Modèle de recherche : {MODELE} (local) · {K_DEFAUT} passages par question · réponse : Gemini.", ""]
    trouves = 0
    for n, (q, attendu) in enumerate(TESTS, 1):
        debut = time.time()
        reponse, passages, sources = repondre(q)
        ok = ((("doc" in attendu) and (passages.doc_id == attendu["doc"]).any())
              or (("categorie" in attendu) and (passages.get("categorie") == attendu["categorie"]).any())
              or (("type" in attendu) and (passages.type == attendu["type"]).any()))
        trouves += ok
        attendu_txt = ", ".join(f"{k} = {v}" for k, v in attendu.items())
        lignes += [f"## {n}. {q}", "",
                   f"Attendu parmi les passages : {attendu_txt} → {'trouvé' if ok else 'NON trouvé'} "
                   f"({time.time() - debut:.0f} s)", "", reponse, "", "Passages cités :", ""]
        for r in passages[passages.ref.isin(sources)].itertuples():
            lignes.append(f"- [{r.ref}] {r.type} · {r.doc_id} · score {r.score:.2f} : "
                          f"{r.texte[:220].replace(chr(10), ' / ')}…")
        lignes.append("")
        print(f"{n:2d}. {'OK ' if ok else 'NON'} {q}")
    lignes.insert(3, f"Résultat : le passage attendu est retrouvé pour {trouves} questions sur {len(TESTS)}.")
    lignes.insert(4, "")
    (RAG / "test_10_questions.md").write_text("\n".join(lignes) + "\n", encoding="utf-8")
    print(f"{trouves}/{len(TESTS)} -> {RAG / 'test_10_questions.md'}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("question", nargs="?")
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--doc", help="limiter a un document (ex. INT010)")
    a = ap.parse_args()
    if a.test:
        test()
    elif a.question:
        reponse, passages, sources = repondre(a.question, doc_id=a.doc)
        print(reponse, "\n")
        for r in passages.itertuples():
            print(f"[{r.ref}]{'*' if r.ref in sources else ' '} {r.type:9s} {r.doc_id} {r.score:.2f} "
                  f"{r.texte[:120].replace(chr(10), ' / ')}")
    else:
        ap.print_help()


if __name__ == "__main__":
    main()
