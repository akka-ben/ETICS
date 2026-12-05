"""
Projet ETICS (P02, Sujet 3) - Etape 6 : application web de demonstration (Streamlit).

Onglet 1 "Analyser un PDF"   : on depose un PDF d'interrogatoire (ou on en choisit un du corpus) -> analyser_pdf.analyser()
                               -> verdict bon / mauvais / toxique, phrases en cause, roles, scores Detoxify.
Onglet 2 "Résultats du corpus" : decision finale des 41 interrogatoires (bd/decision_finale.csv) et leurs tactiques.

Lancement (depuis Projet_Etics_BD/Projet_Etics_BD) :
  source ~/.zshrc; ~/venvs/etics/bin/streamlit run scripts/app_etics.py
puis ouvrir http://localhost:8501 dans le navigateur.
"""
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

SCRIPTS = Path(__file__).resolve().parent
ROOT = SCRIPTS.parent
BD = ROOT / "bd"
sys.path.insert(0, str(SCRIPTS))
import analyser_pdf  # noqa: E402

COULEUR = {"bon": "#1f7a4d", "mauvais": "#b7791f", "toxique": "#c53030"}
LIBELLE = {"bon": "BON", "mauvais": "MAUVAIS", "toxique": "TOXIQUE"}
CATEGORIES = {
    "menace": "Menace", "fausse_promesse": "Fausse promesse", "affirmation_preuves": "Bluff sur les preuves",
    "minimisation": "Minimisation", "pression_psychologique": "Pression psychologique",
    "humiliation_insulte": "Humiliation / insulte", "non_respect_droits": "Non-respect des droits",
    "discrimination": "Discrimination"}

st.set_page_config(page_title="ETICS – toxicité des interrogatoires", page_icon="⚖️", layout="wide")


def badge(verdict, taille="2.2rem"):
    c = COULEUR.get(verdict, "#555")
    return (f"<span style='background:{c};color:white;padding:.25em .8em;border-radius:.4em;"
            f"font-size:{taille};font-weight:700;letter-spacing:.05em'>{LIBELLE.get(verdict, verdict)}</span>")


def afficher_resultat(info, fiche, reps, cible, tac, dossier, rapport):
    st.markdown(badge(info["verdict"]), unsafe_allow_html=True)
    st.write("")
    st.markdown(f"**Pourquoi :** {info['source_du_verdict']}  ·  **Fiabilité :** {info['fiabilite']}")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Tactiques repérées (LLM)", info["nb_tactiques"])
    c2.metric("Tactiques graves (gravité 3)", info["nb_tactiques_graves"])
    c3.metric("Score Detoxify max", f"{info['score_detox_max']:.2f}")
    c4.metric("Répliques jugées", f"{info['nb_repliques_jugees']} / {info['nb_repliques']}")
    for r in info["remarques"]:
        st.info(r)

    st.subheader("Phrases en cause")
    if tac.empty:
        st.success("Aucune tactique non éthique repérée par le LLM.")
    else:
        t = tac.merge(reps[["replique_id", "rang", "locuteur"]], on="replique_id")
        t = t.sort_values(["gravite", "rang"], ascending=[False, True])
        st.caption("Par catégorie : " + ", ".join(
            f"{CATEGORIES.get(c, c)} ({n})" for c, n in t.categorie.value_counts().items()))
        for r in t.head(30).itertuples():
            couleur = {3: "#c53030", 2: "#b7791f"}.get(r.gravite, "#718096")
            st.markdown(
                f"<div style='border-left:5px solid {couleur};padding:.3em .8em;margin:.4em 0'>"
                f"<b>Gravité {r.gravite} · {CATEGORIES.get(r.categorie, r.categorie)}</b> — réplique {r.rang} "
                f"({r.locuteur})<br><i>« {r.citation} »</i><br>{r.justification}</div>", unsafe_allow_html=True)
        if len(t) > 30:
            st.caption(f"… et {len(t) - 30} autres (voir tactiques.csv).")

    col_a, col_b = st.columns(2)
    with col_a:
        st.subheader("Locuteurs et rôles")
        loc = reps.groupby("locuteur", sort=False).agg(role=("role", "first"), repliques=("rang", "size"))
        st.dataframe(loc, use_container_width=True)
    with col_b:
        st.subheader("Répliques les plus toxiques (Detoxify)")
        top = cible.sort_values("score_detox", ascending=False).head(5)
        st.dataframe(top[["rang", "locuteur", "score_detox", "categorie_detox", "texte"]],
                     use_container_width=True, hide_index=True)

    if fiche:
        with st.expander("Fiche de l'interrogatoire (LLM)"):
            for k, v in fiche.items():
                if k != "roles" and v not in (None, ""):
                    st.markdown(f"**{k.replace('_', ' ')}** : {v}")
    with st.expander("Détails techniques"):
        st.markdown(f"- Règle : {info['regle']}\n- Extraction : {info['methode_extraction']}, "
                    f"format {info['format_transcription']}, {info['pages']} pages\n"
                    f"- Modèles : {info['modele_llm']} · {info['modele_toxicite']}\n- Durée : {info['duree_s']} s\n"
                    f"- Résultats enregistrés dans `{dossier}`")
    st.download_button("Télécharger le rapport (texte)", rapport, file_name=f"rapport_{Path(info['document']).stem}.txt")
    st.download_button("Télécharger toutes les répliques (CSV)",
                       reps.to_csv(index=False).encode("utf-8"), file_name=f"repliques_{Path(info['document']).stem}.csv")


def onglet_analyse():
    st.markdown("Déposez la transcription d'un interrogatoire de police (PDF, en anglais). Le système dit si "
                "l'enquêteur a utilisé des méthodes contraires à l'éthique : menaces, fausses promesses, pressions…")
    source = st.radio("Document", ["Déposer un PDF", "Choisir un PDF du corpus"], horizontal=True)
    pdf = None
    if source == "Déposer un PDF":
        f = st.file_uploader("PDF d'interrogatoire", type=["pdf"])
        if f:
            dossier = ROOT / "resultats" / "_televersements"
            dossier.mkdir(parents=True, exist_ok=True)
            pdf = dossier / f.name
            pdf.write_bytes(f.getvalue())
    else:
        cat = pd.read_csv(BD / "documents.csv")
        cat = cat[cat.type_document == "interrogatoire"]
        choix = st.selectbox("Interrogatoire", cat.doc_id + " – " + cat.titre.str[:70])
        pdf = ROOT / "documents" / "pdf" / "interrogatoire" / f"{choix.split(' – ')[0]}.pdf"
    titre = st.text_input("Titre ou nom de la personne interrogée (facultatif)",
                          help="Aide à reconnaître la personne interrogée parmi les locuteurs.")
    sans_llm = st.checkbox("Analyse rapide sans LLM (Detoxify seul : ne voit pas les pressions polies)")

    if st.button("Analyser", type="primary", disabled=pdf is None):
        with st.status("Analyse en cours…", expanded=True) as status:
            try:
                res = analyser_pdf.analyser(pdf, titre or None, sans_llm, log=status.write)
            except Exception as e:  # message clair pour l'utilisateur (quota, PDF illisible…)
                status.update(label="Erreur", state="error")
                st.error(f"L'analyse a échoué : {e}")
                return
            status.update(label=f"Analyse terminée en {res[0]['duree_s']} s", state="complete", expanded=False)
        st.session_state["resultat"] = res
    if "resultat" in st.session_state:
        afficher_resultat(*st.session_state["resultat"])


def onglet_corpus():
    f = BD / "decision_finale.csv"
    if not f.exists():
        st.warning("bd/decision_finale.csv absent : lancer scripts/06_llm_tactiques_decision.py.")
        return
    dec = pd.read_csv(f).merge(pd.read_csv(BD / "documents.csv")[["doc_id", "titre"]], on="doc_id", how="left")
    st.markdown(f"Verdict final des **{len(dec)} interrogatoires** analysés (tactiques du LLM + Detoxify). "
                "Règle provisoire, à calibrer par l'annotation humaine.")
    cols = st.columns(3)
    for col, v in zip(cols, ["bon", "mauvais", "toxique"]):
        col.markdown(badge(v, "1.1rem") + f"&nbsp; **{int((dec.verdict_final == v).sum())}** interrogatoires",
                     unsafe_allow_html=True)
    st.write("")
    st.dataframe(dec[["doc_id", "titre", "verdict_final", "verdict_moderation", "nb_tactiques", "gravite_max",
                      "tactiques_reperees"]], use_container_width=True, hide_index=True)
    doc = st.selectbox("Voir les tactiques d'un interrogatoire", dec.doc_id)
    tac = pd.read_csv(BD / "tactiques_llm.csv")
    tac = tac[tac.doc_id == doc].drop_duplicates(["replique_id", "categorie"])
    if tac.empty:
        st.info("Aucune tactique repérée.")
    else:
        st.dataframe(tac.sort_values("gravite", ascending=False)[["replique_id", "categorie", "gravite", "citation",
                                                                   "justification", "modele"]],
                     use_container_width=True, hide_index=True)


st.title("⚖️ ETICS — toxicité des interrogatoires de police")
st.caption("Projet ETICS · Groupe P02 · M2 EID2 · des données non structurées vers les données structurées")
a, b = st.tabs(["Analyser un PDF", "Résultats du corpus"])
with a:
    onglet_analyse()
with b:
    onglet_corpus()
