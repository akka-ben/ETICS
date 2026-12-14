"""
Projet ETICS (P02, Sujet 3) - Etape 6 : application web de demonstration (Streamlit), habillage « unite de police ».

Onglet 1 « Analyser un dossier » : deposer un PDF, en choisir un du corpus, ou rouvrir une analyse deja faite
                                   -> analyser_pdf.analyser() -> verdict (tampon), scelles (tactiques), transcription annotee,
                                   courbe de tension, roles, fiche.
Onglet 2 « Registre des affaires » : les 41 interrogatoires du corpus (bd/), graphiques interactifs, dossier detaille.
Onglet 3 « Fiabilite » : resultats de l'annotation humaine (kappa, precision, rappel) et regle de decision.
Chatbot « Inspecteur ETICS » (mascotte en bas a droite, sur toutes les pages) : RAG (scripts/rag.py), questions en
francais, reponses sourcees. Mascotte en pixel art : scripts/mascotte.py.

Lancement (depuis Projet_Etics_BD/Projet_Etics_BD) :
  source ~/.zshrc; ~/venvs/etics/bin/streamlit run scripts/app_etics.py   puis http://localhost:8501
Habillage : scripts/app_style.py (CSS, illustrations SVG originales) et .streamlit/config.toml (theme).
"""
import html
import json
import re
import sys
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

SCRIPTS = Path(__file__).resolve().parent
ROOT = SCRIPTS.parent
BD, RESULTATS, ANNOT = ROOT / "bd", ROOT / "resultats", ROOT / "annotation"
sys.path.insert(0, str(SCRIPTS))
import os  # noqa: E402
# En ligne (Streamlit Community Cloud) : la cle Gemini vient des « secrets » de l'hebergeur, jamais du depot
try:
    if "GEMINI_API_KEY" in st.secrets:
        os.environ.setdefault("GEMINI_API_KEY", st.secrets["GEMINI_API_KEY"])
except Exception:  # pas de fichier de secrets en local : la cle vient de ~/.zshrc
    pass
# Ordre des modeles gratuits : le plus fiable d'abord ; bascule automatique si quota ou surcharge (llm_commun)
os.environ.setdefault("ETICS_LLM_ESSAIS", "5")         # dans l'app : abandonner vite plutot que bloquer
os.environ.setdefault("ETICS_LLM_ATTENTE_MAX", "8")
os.environ.setdefault("ETICS_LLM_MODELS", "gemini-3-flash-preview,gemini-3.1-flash-lite,gemini-3.1-flash-lite-preview,"
                                          "gemma-4-26b-a4b-it")
import analyser_pdf  # noqa: E402
import app_style as S  # noqa: E402
import mascotte  # noqa: E402

CATEGORIES = {
    "menace": "Menace", "fausse_promesse": "Fausse promesse", "affirmation_preuves": "Bluff sur les preuves",
    "minimisation": "Minimisation", "pression_psychologique": "Pression psychologique",
    "humiliation_insulte": "Humiliation / insulte", "non_respect_droits": "Non-respect des droits",
    "discrimination": "Discrimination"}
LIBELLE = {"bon": "BON", "mauvais": "MAUVAIS", "toxique": "TOXIQUE"}
SOUS_TAMPON = {"bon": "aucune méthode contraire à l'éthique", "mauvais": "pratique discutable (gravité 2)",
               "toxique": "méthode coercitive (gravité 3)"}

st.set_page_config(page_title="ETICS · Unité d'analyse des interrogatoires", page_icon=":material/local_police:",
                   layout="wide", initial_sidebar_state="collapsed")
st.markdown(S.CSS, unsafe_allow_html=True)


ROLE_AFFICHE = {"enqueteur": "enquêteur", "interroge": "interrogé", "avocat": "avocat", "autre": "autre",
                "inconnu": "inconnu"}


def joli(texte):
    """Remet les accents dans les messages produits par analyser_pdf.py (ecrits sans accents)."""
    for a, b in [("reperees", "repérées"), ("gravite", "gravité"), ("enqueteur", "enquêteur"), ("regle", "règle"),
                 ("repliques", "répliques"), ("a relire", "à relire"), ("non recherchees", "non recherchées"),
                 ("frequents", "fréquents"), ("scanne", "scanné"), ("decoupe", "découpé"), ("jugees", "jugées"),
                 ("validee", "validée"), ("precision", "précision"), ("reconnus", "reconnus")]:
        texte = str(texte).replace(a, b)
    return texte


def esc(x):
    return html.escape(str(x)) if x is not None and not (isinstance(x, float) and pd.isna(x)) else ""


# ======================================================================= donnees
@st.cache_data(show_spinner=False)
def corpus():
    docs = pd.read_csv(BD / "documents.csv")
    dec = pd.read_csv(BD / "decision_finale.csv").merge(docs[["doc_id", "titre", "nb_pages", "methode_extraction"]],
                                                        on="doc_id", how="left")
    tac = pd.read_csv(BD / "tactiques_llm.csv").drop_duplicates(["replique_id", "categorie"])
    tox = pd.read_csv(BD / "toxicite_documents.csv")[["doc_id", "score_max_enqueteur"]]
    dec = dec.merge(tox, on="doc_id", how="left")
    fiches = pd.read_csv(BD / "fiches_llm.csv")
    return dec, tac, fiches


@st.cache_data(show_spinner=False)
def repliques_corpus(doc_id):
    reps = pd.read_csv(BD / "repliques.csv", usecols=["replique_id", "doc_id", "rang", "locuteur", "texte"])
    reps = reps[reps.doc_id == doc_id]
    roles = pd.read_csv(BD / "roles_llm.csv")
    reps = reps.merge(roles[roles.doc_id == doc_id][["locuteur", "role_final"]], on="locuteur", how="left")
    reps["role"] = reps.role_final.fillna("inconnu")
    mod = pd.read_csv(BD / "moderation_repliques.csv",
                      usecols=["replique_id", "score_toxicity", "score_severe_toxicity", "score_identity_attack",
                               "score_insult", "score_threat"])
    mod = mod[mod.replique_id.str.startswith(doc_id + "_")]
    mod["score_detox"] = mod.drop(columns="replique_id").max(axis=1)
    return reps.merge(mod[["replique_id", "score_detox"]], on="replique_id", how="left").sort_values("rang")


def analyses_faites():
    if not RESULTATS.exists():
        return []
    return sorted(p.name for p in RESULTATS.iterdir() if (p / "verdict.json").exists())


def charger_analyse(nom):
    d = RESULTATS / nom
    info = json.loads((d / "verdict.json").read_text(encoding="utf-8"))
    fiche = json.loads((d / "fiche.json").read_text(encoding="utf-8")) if (d / "fiche.json").exists() else {}
    reps = pd.read_csv(d / "repliques.csv")
    tac = pd.read_csv(d / "tactiques.csv") if (d / "tactiques.csv").exists() else pd.DataFrame(
        columns=["replique_id", "categorie", "gravite", "justification", "citation", "modele"])
    cible = reps[reps.jugee.astype(str) == "True"] if "jugee" in reps else reps
    rapport = (d / "rapport.txt").read_text(encoding="utf-8") if (d / "rapport.txt").exists() else ""
    return info, fiche, reps, cible, tac, d, rapport


def evaluation():
    f = ANNOT / "resultats_evaluation.txt"
    if not f.exists():
        return None
    t = f.read_text(encoding="utf-8")
    num = lambda motif: float(re.search(motif, t).group(1))  # noqa: E731
    return {"kappa": num(r"kappa de Cohen ([\d.]+)"), "accord": num(r"oui/non ([\d.]+)%"),
            "llm_p": num(r"LLM\s+: precision ([\d.]+)"), "llm_r": num(r"LLM\s+: precision [\d.]+\s+rappel ([\d.]+)"),
            "det_p": num(r"Detoxify\s+: precision ([\d.]+)"),
            "det_r": num(r"Detoxify\s+: precision [\d.]+\s+rappel ([\d.]+)"),
            "g3": num(r"gravite 3 ([\d.]+)"), "g2": num(r"gravite 2 ([\d.]+)"), "g1": num(r"gravite 1 ([\d.]+)")}


# ======================================================================= composants
def dossier_verdict(verdict, onglet, pourquoi, etiquettes, gravite_max):
    c = S.VERDICT_COULEUR.get(verdict, "#475569")
    tags = "".join(f"<div class='etiquette'><b>{esc(v)}</b><span>{esc(k)}</span></div>" for k, v in etiquettes)
    jauge = "".join(f"<i style='background:{S.GRAVITE_COULEUR[g] if g <= gravite_max else '#E5E7EB'}'></i>"
                    for g in (1, 2, 3))
    st.markdown(f"""<div class="dossier" data-onglet="{esc(onglet)}">
<div style="display:flex;gap:28px;align-items:center;flex-wrap:wrap">
 <div class="tampon" style="color:{c}">{LIBELLE.get(verdict, verdict.upper())}<small>{SOUS_TAMPON.get(verdict, '')}</small></div>
 <div style="flex:1;min-width:280px"><div style="font-size:.78rem;letter-spacing:.12em;color:#6B5B36;text-transform:uppercase">
 Motif du classement</div><div style="font-size:1.02rem;color:#1F2937;margin-top:2px">{esc(pourquoi)}</div>
 <div style="margin-top:10px;font-size:.78rem;letter-spacing:.12em;color:#6B5B36;text-transform:uppercase">
 Gravité maximale : {gravite_max} / 3</div><div class="jauge">{jauge}</div></div></div>
<div class="etiquettes">{tags}</div></div>""", unsafe_allow_html=True)


def scelles(tac, reps):
    if tac.empty:
        st.markdown("<div class='carte'><h4>Aucune pièce à conviction</h4>Le LLM n'a repéré aucune tactique contraire "
                    "à l'éthique dans les paroles des enquêteurs.</div>", unsafe_allow_html=True)
        return
    t = tac.merge(reps[["replique_id", "rang", "locuteur"]], on="replique_id", how="left")
    c1, c2 = st.columns([3, 2])
    cats = c1.multiselect("Filtrer par tactique", sorted(t.categorie.unique()), format_func=lambda c: CATEGORIES.get(c, c),
                          placeholder="Toutes les tactiques", key=f"cats_{len(t)}_{t.replique_id.iloc[0]}")
    gmin = c2.select_slider("Gravité minimale", options=[1, 2, 3], value=1, key=f"g_{len(t)}_{t.replique_id.iloc[0]}")
    if cats:
        t = t[t.categorie.isin(cats)]
    t = t[t.gravite >= gmin].sort_values(["gravite", "rang"], ascending=[False, True])
    st.caption(f"{len(t)} pièce(s) affichée(s) sur {len(tac)}")
    for i, r in enumerate(t.itertuples(), 1):
        c = S.GRAVITE_COULEUR.get(int(r.gravite), "#64748B")
        st.markdown(f"""<div class="scelle"><div class="bande" style="background:{c}"></div>
<div class="tete"><span class="pastille" style="background:{c}">Gravité {int(r.gravite)}</span>
<b>{esc(CATEGORIES.get(r.categorie, r.categorie))}</b> · réplique {esc(int(r.rang)) if pd.notna(r.rang) else '?'}
 · {esc(r.locuteur)}<span class="num">SCELLÉ N° {i:02d}</span></div>
<div class="cit">« {esc(r.citation)} »</div><div class="just">{esc(r.justification)}</div></div>""",
                    unsafe_allow_html=True)


def transcription(reps, tac, cle):
    marque = {}
    for r in tac.itertuples():
        g = int(r.gravite)
        if r.replique_id not in marque or g > marque[r.replique_id][0]:
            marque[r.replique_id] = (g, CATEGORIES.get(r.categorie, r.categorie), r.justification)
    c1, c2 = st.columns([2, 3])
    mode = c1.radio("Afficher", ["Autour des pièces à conviction", "Toute la transcription"], horizontal=False,
                    key=f"mode_{cle}", label_visibility="collapsed")
    cherche = c2.text_input("Rechercher un mot dans la transcription", key=f"q_{cle}",
                            placeholder="ex. lawyer, home, kids…")
    r = reps.reset_index(drop=True)
    if cherche:
        garder = r.texte.astype(str).str.contains(re.escape(cherche), case=False)
    elif mode.startswith("Autour") and marque:
        idx = r.index[r.replique_id.isin(marque)]
        garder = pd.Series(False, index=r.index)
        for i in idx:
            garder.loc[max(0, i - 2): i + 1] = True
    else:
        garder = pd.Series(True, index=r.index)
    morceaux, prec = [], None
    for i, x in r[garder].head(600).iterrows():
        if prec is not None and i > prec + 1:
            morceaux.append("<div class='coupure'>· · ·</div>")
        prec = i
        classe = {"enqueteur": "enq", "interroge": "int"}.get(x.role, "aut")
        texte = esc(x.texte)
        if cherche:
            texte = re.sub(f"({re.escape(esc(cherche))})", r"<mark>\1</mark>", texte, flags=re.I)
        alerte, tag = "", ""
        if x.replique_id in marque:
            g, cat, just = marque[x.replique_id]
            alerte = " alerte"
            tag = f"<div class='tag' title='{esc(just)}'>Gravité {g} · {esc(cat)}</div>"
        sc = x.get("score_detox")
        detox = (f"<div class='detox' title='Detoxify {sc:.2f}'><i style='width:{min(sc, 1) * 100:.0f}%'></i></div>"
                 if pd.notna(sc) and classe == "enq" else "")
        morceaux.append(f"<div class='bulle {classe}{alerte}'><div class='qui'>{esc(x.locuteur)} · {esc(ROLE_AFFICHE.get(x.role, x.role))}"
                        f" · n° {int(x.rang)}</div>{texte}{tag}{detox}</div>")
    if not morceaux:
        morceaux = ["<div class='coupure'>aucune réplique</div>"]
    st.markdown(f"<div class='transcript'>{''.join(morceaux)}</div>", unsafe_allow_html=True)
    st.caption("Bleu : enquêteur · gris : personne interrogée · contour rouge : tactique repérée par le LLM (survoler "
               "l'étiquette pour l'explication) · barre jaune : score Detoxify.")


def courbe_tension(reps, tac):
    d = reps.dropna(subset=["score_detox"])
    if (d.role == "enqueteur").any():
        d = d[d.role == "enqueteur"]
    d = d[["rang", "score_detox", "locuteur"]]
    if d.empty:
        return
    t = tac.merge(reps[["replique_id", "rang"]], on="replique_id", how="left").dropna(subset=["rang"])
    t["tactique"] = t.categorie.map(CATEGORIES)
    base = alt.Chart(d).mark_area(color=S.TAPE, opacity=.55, line={"color": "#A16207"}).encode(
        x=alt.X("rang:Q", title="Déroulé de l'interrogatoire (n° de réplique)"),
        y=alt.Y("score_detox:Q", title="Toxicité verbale de l'enquêteur", scale=alt.Scale(domain=[0, 1])),
        tooltip=["rang", "locuteur", alt.Tooltip("score_detox:Q", format=".2f")])
    couches = [base]
    if not t.empty:
        couches.append(alt.Chart(t).mark_rule(strokeWidth=3).encode(
            x="rang:Q", color=alt.Color("gravite:O", title="Gravité (LLM)",
                                        scale=alt.Scale(domain=[1, 2, 3], range=[S.GRAVITE_COULEUR[g] for g in (1, 2, 3)])),
            tooltip=["rang", "tactique", "gravite", "citation"]))
    st.altair_chart(alt.layer(*couches).properties(height=230).interactive(bind_y=False), width="stretch")
    st.caption("Zone jaune : ce que voit Detoxify (les mots). Traits verticaux : ce que voit le LLM (les méthodes). "
               "Les deux ne coïncident presque jamais : c'est le cœur du projet.")


def roles_tableau(reps):
    loc = reps.groupby("locuteur", sort=False).agg(role=("role", "first"), repliques=("rang", "size")).reset_index()
    st.dataframe(loc, width="stretch", hide_index=True,
                 column_config={"repliques": st.column_config.ProgressColumn("répliques", format="%d",
                                                                             min_value=0, max_value=int(loc.repliques.max()))})


# ======================================================================= onglet 1
def afficher_resultat(info, fiche, reps, cible, tac, dossier, rapport):
    dossier_verdict(
        info["verdict"], f"DOSSIER {Path(info['document']).stem} · {info.get('pages', '?')} PAGES",
        joli(f"{info['source_du_verdict']} — fiabilité {info['fiabilite']}"),
        [("tactiques repérées", info["nb_tactiques"]), ("tactiques graves", info["nb_tactiques_graves"]),
         ("Detoxify max", f"{info['score_detox_max']:.2f}"),
         ("répliques jugées", f"{info['nb_repliques_jugees']} / {info['nb_repliques']}"),
         ("durée", f"{info.get('duree_s', '?')} s")], int(info.get("gravite_max") or 0))
    for r in info.get("remarques", []):
        st.info(joli(r))
    st.write("")
    a, b, c, d = st.tabs(["Pièces à conviction", "Transcription annotée", "Courbe de tension", "Fiche et rôles"])
    with a:
        scelles(tac, reps)
    with b:
        transcription(reps, tac, Path(info["document"]).stem)
    with c:
        courbe_tension(reps, tac)
    with d:
        g, h = st.columns(2)
        with g:
            st.markdown("<div class='carte'><h4>Fiche établie par le LLM</h4>" + "".join(
                f"<div style='padding:3px 0'><span style='color:#64748B'>{esc(k.replace('_', ' '))}</span> : "
                f"{esc(v)}</div>" for k, v in (fiche or {}).items() if k != "roles" and v not in (None, ""))
                + "</div>", unsafe_allow_html=True)
        with h:
            roles_tableau(reps)
    with st.expander("Détails techniques et téléchargements"):
        st.markdown(f"- Règle : {joli(info['regle'])}\n- Extraction : {info['methode_extraction']}, format "
                    f"{info['format_transcription']}\n- Modèles : {info['modele_llm']} · {info['modele_toxicite']}\n"
                    f"- Résultats enregistrés dans `{dossier}`")
        x, y = st.columns(2)
        x.download_button("Télécharger le rapport (texte)", rapport,
                          file_name=f"rapport_{Path(info['document']).stem}.txt", width="stretch")
        y.download_button("Télécharger les répliques (CSV)", reps.to_csv(index=False).encode("utf-8"),
                          file_name=f"repliques_{Path(info['document']).stem}.csv", width="stretch")


def onglet_analyse():
    gauche, droite = st.columns([3, 2], gap="large")
    with gauche:
        st.markdown("### Ouvrir un dossier")
        st.markdown("Déposez la transcription d'un interrogatoire (PDF, en anglais). L'unité lit le document, identifie "
                    "l'enquêteur et la personne interrogée, puis recherche les méthodes contraires à l'éthique : menaces, "
                    "fausses promesses, droits refusés, pressions.")
        sources = ["Déposer un PDF", "Corpus (41 dossiers)", "Analyses déjà faites"]
        if not (ROOT / "documents" / "pdf" / "interrogatoire").exists():  # en ligne : PDF du corpus absents du depot
            sources.remove("Corpus (41 dossiers)")
        source = st.segmented_control("Source", sources,
                                      default="Déposer un PDF", label_visibility="collapsed")
        pdf, ancienne = None, None
        if source == "Déposer un PDF":
            f = st.file_uploader("PDF d'interrogatoire", type=["pdf"], label_visibility="collapsed")
            if f:
                dossier = RESULTATS / "_televersements"
                dossier.mkdir(parents=True, exist_ok=True)
                pdf = dossier / f.name
                pdf.write_bytes(f.getvalue())
        elif source == "Corpus (41 dossiers)":
            dec, _, _ = corpus()
            choix = st.selectbox("Interrogatoire", dec.sort_values("doc_id").doc_id + " – " +
                                 dec.sort_values("doc_id").titre.str[:70])
            pdf = ROOT / "documents" / "pdf" / "interrogatoire" / f"{choix.split(' – ')[0]}.pdf"
        else:
            faites = analyses_faites()
            if not faites:
                st.info("Aucune analyse enregistrée pour l'instant.")
            else:
                ancienne = st.selectbox("Analyse enregistrée (ouverture immédiate, sans appel au LLM)", faites)
        if source != "Analyses déjà faites":
            titre = st.text_input("Nom de la personne interrogée (facultatif)",
                                  help="Aide à reconnaître la personne interrogée parmi les locuteurs.")
            sans_llm = st.toggle("Analyse rapide sans LLM (Detoxify seul : ne voit pas les pressions polies)")
            if st.button("Lancer l'analyse", type="primary", disabled=pdf is None):
                with st.status("Analyse du dossier en cours…", expanded=True) as status:
                    try:
                        res = analyser_pdf.analyser(pdf, titre or None, sans_llm, log=status.write)
                    except Exception as e:  # quota, PDF illisible : message clair
                        status.update(label="Erreur", state="error")
                        st.error(f"L'analyse a échoué : {e}")
                        return
                    status.update(label=f"Dossier classé en {res[0]['duree_s']} s", state="complete", expanded=False)
                st.session_state["resultat"] = res
        elif ancienne and st.button("Ouvrir le dossier", type="primary"):
            st.session_state["resultat"] = charger_analyse(ancienne)
    with droite:
        st.markdown(f"<div class='carte'><h4>Procédure de l'agent</h4>"
                    + "".join(f"<div class='etape'><div class='num'>{i}</div><div><b>{t}</b><br>"
                              f"<span style='color:#475569;font-size:.88rem'>{d}</span></div></div>"
                              for i, (t, d) in enumerate([
                                  ("Lecture", "couche texte, ou OCR local si le PDF est scanné"),
                                  ("Découpage", "répliques et locuteurs (NOM:, Q/A…)"),
                                  ("Rôles", "règles + LLM : qui est l'enquêteur ?"),
                                  ("Toxicité verbale", "Detoxify, réplique par réplique"),
                                  ("Tactiques", "le LLM lit par fenêtres de 25 répliques"),
                                  ("Verdict", "gravité 3 toxique, 2 mauvais, sinon bon")], 1))
                    + "</div>", unsafe_allow_html=True)
    if "resultat" in st.session_state:
        st.markdown(S.ruban("DOSSIER CLASSÉ"), unsafe_allow_html=True)
        afficher_resultat(*st.session_state["resultat"])
    else:
        st.markdown(f"<div class='vide'>{S.DOSSIERS}<h3>Aucun dossier ouvert</h3>Choisissez un PDF ci-dessus. Astuce "
                    f"pour la démo : « Analyses déjà faites » ouvre un dossier instantanément.</div>",
                    unsafe_allow_html=True)


# ======================================================================= onglet 2
def onglet_corpus():
    dec, tac, fiches = corpus()
    n = dec.verdict_final.value_counts()
    k = st.columns(4)
    for col, (lib, val, c) in zip(k, [("interrogatoires jugés", len(dec), S.NAVY),
                                      ("toxiques", n.get("toxique", 0), S.RED),
                                      ("mauvais", n.get("mauvais", 0), S.VERDICT_COULEUR["mauvais"]),
                                      ("bons", n.get("bon", 0), S.VERDICT_COULEUR["bon"])]):
        col.markdown(f"<div class='carte' style='border-top:5px solid {c}'><div style='font-family:Oswald;font-size:2.4rem;"
                     f"color:{c};line-height:1'>{val}</div><div style='text-transform:uppercase;letter-spacing:.1em;"
                     f"font-size:.78rem;color:#475569'>{lib}</div></div>", unsafe_allow_html=True)
    st.write("")
    g, d = st.columns([3, 2], gap="large")
    t = tac.copy()
    t["tactique"] = t.categorie.map(CATEGORIES)
    with g:
        st.markdown("#### Tactiques par interrogatoire")
        sel = alt.selection_point(fields=["doc_id"], name="doc")
        ordre = dec.sort_values("nb_tactiques", ascending=False).doc_id.tolist()
        barres = alt.Chart(t).mark_bar().encode(
            x=alt.X("doc_id:N", sort=ordre, title=None, axis=alt.Axis(labelAngle=-60)),
            y=alt.Y("count():Q", title="tactiques"),
            color=alt.Color("gravite:O", title="Gravité",
                            scale=alt.Scale(domain=[1, 2, 3], range=[S.GRAVITE_COULEUR[i] for i in (1, 2, 3)])),
            opacity=alt.condition(sel, alt.value(1), alt.value(.35)),
            tooltip=["doc_id", "tactique", "gravite", alt.Tooltip("count():Q", title="nombre")]
        ).add_params(sel).properties(height=300)
        ev = st.altair_chart(barres, width="stretch", on_select="rerun", key="barres_corpus")
        st.caption("Cliquez sur une barre pour ouvrir le dossier correspondant ci-dessous.")
    with d:
        st.markdown("#### Quelles méthodes ?")
        st.altair_chart(alt.Chart(t).mark_bar(cornerRadiusEnd=4).encode(
            y=alt.Y("tactique:N", sort="-x", title=None), x=alt.X("count():Q", title="tactiques"),
            color=alt.Color("gravite:O", legend=None,
                            scale=alt.Scale(domain=[1, 2, 3], range=[S.GRAVITE_COULEUR[i] for i in (1, 2, 3)])),
            tooltip=["tactique", "gravite", alt.Tooltip("count():Q", title="nombre")]).properties(height=300),
            width="stretch")
    st.markdown("#### LLM contre Detoxify")
    nuage = alt.Chart(dec).mark_circle(size=160, opacity=.92, stroke="#0B1730", strokeWidth=.6).encode(
        x=alt.X("score_max_enqueteur:Q", title="Score Detoxify maximal des enquêteurs (les mots)",
                scale=alt.Scale(domain=[0, 1.02])),
        y=alt.Y("nb_tactiques:Q", title="Tactiques repérées par le LLM (les méthodes)"),
        color=alt.Color("verdict_final:N", title="Verdict", scale=alt.Scale(
            domain=["bon", "mauvais", "toxique"], range=[S.VERDICT_COULEUR[v] for v in ("bon", "mauvais", "toxique")])),
        tooltip=["doc_id", "titre", "verdict_final", "verdict_moderation", "nb_tactiques",
                 alt.Tooltip("score_max_enqueteur:Q", format=".2f")]).properties(height=280)
    st.altair_chart(nuage, width="stretch")
    st.caption("À droite mais en bas : beaucoup de jurons, peu de méthodes (faux positifs de Detoxify). "
               "En haut à gauche : méthodes graves dites poliment, invisibles pour Detoxify.")

    st.markdown(S.ruban("REGISTRE DES AFFAIRES"), unsafe_allow_html=True)
    choisi = None
    try:
        pts = ev.selection["doc"]
        if pts:
            choisi = pts[0]["doc_id"]
    except (AttributeError, KeyError, TypeError, IndexError):
        pass
    ids = dec.sort_values("doc_id").doc_id.tolist()
    doc = st.selectbox("Dossier", ids, index=ids.index(choisi) if choisi in ids else 0,
                       format_func=lambda i: f"{i} – {dec.set_index('doc_id').titre.get(i, '')[:80]}")
    ligne = dec.set_index("doc_id").loc[doc]
    tdoc = tac[tac.doc_id == doc]
    dossier_verdict(ligne.verdict_final, f"DOSSIER {doc} · {int(ligne.nb_pages)} PAGES",
                    f"{esc(ligne.titre)} — Detoxify seul aurait dit « {ligne.verdict_moderation} »",
                    [("tactiques repérées", int(ligne.nb_tactiques)), ("tactiques graves", int(ligne.nb_tactiques_graves)),
                     ("Detoxify max", f"{ligne.score_max_enqueteur:.2f}"), ("modèle", str(ligne.modele_llm)[:28])],
                    int(ligne.gravite_max))
    reps = repliques_corpus(doc)
    a, b, c = st.tabs(["Pièces à conviction", "Transcription annotée", "Courbe de tension"])
    with a:
        scelles(tdoc, reps)
    with b:
        transcription(reps, tdoc, doc)
    with c:
        courbe_tension(reps, tdoc)
    with st.expander("Tableau complet des 41 verdicts"):
        st.dataframe(dec[["doc_id", "titre", "verdict_final", "verdict_moderation", "nb_tactiques", "gravite_max",
                          "tactiques_reperees"]], width="stretch", hide_index=True)


# ======================================================================= onglet 3
def onglet_fiabilite():
    e = evaluation()
    if e is None:
        st.warning("annotation/resultats_evaluation.txt absent : lancer 07_echantillon_annotation.py --evaluer.")
        return
    st.markdown("### Le système a-t-il raison ? Contrôle par deux enquêteurs humains")
    st.markdown("Deux membres du groupe ont relu à l'aveugle **150 répliques d'enquêteurs** (50 signalées par le LLM, 50 "
                "par Detoxify, 50 par aucun des deux), sans voir l'avis des machines. Leur jugement sert de référence.")
    k = st.columns(4)
    for col, (val, lib, c) in zip(k, [(f"{e['accord']:.0f} %", "accord entre les 2 humains", S.NAVY),
                                      (f"{e['kappa']:.2f}".replace(".", ","), "kappa de Cohen (presque parfait)", S.BLUE),
                                      (f"{e['llm_p'] * 100:.0f} %", "précision du LLM", S.VERDICT_COULEUR["bon"]),
                                      (f"{e['det_p'] * 100:.0f} %", "précision de Detoxify", S.RED)]):
        col.markdown(f"<div class='carte' style='border-top:5px solid {c}'><div style='font-family:Oswald;font-size:2.3rem;"
                     f"color:{c};line-height:1'>{val}</div><div style='font-size:.8rem;color:#475569'>{lib}</div></div>",
                     unsafe_allow_html=True)
    st.write("")
    g, d = st.columns([3, 2], gap="large")
    with g:
        df = pd.DataFrame([("LLM", "Précision", e["llm_p"]), ("LLM", "Rappel", e["llm_r"]),
                           ("Detoxify", "Précision", e["det_p"]), ("Detoxify", "Rappel", e["det_r"])],
                          columns=["outil", "mesure", "valeur"])
        df["barre"] = df.mesure + " · " + df.outil
        st.altair_chart(alt.Chart(df).mark_bar(cornerRadiusEnd=4).encode(
            x=alt.X("valeur:Q", scale=alt.Scale(domain=[0, 1]), axis=alt.Axis(format="%"), title=None),
            y=alt.Y("barre:N", title=None, sort=list(df.barre)),
            color=alt.Color("outil:N", legend=None, scale=alt.Scale(domain=["LLM", "Detoxify"], range=[S.BLUE, "#94A3B8"])),
            tooltip=["outil", "mesure", alt.Tooltip("valeur:Q", format=".0%")]).properties(height=170),
            width="stretch")
        g3 = pd.DataFrame({"gravité": ["1", "2", "3"], "précision": [e["g1"], e["g2"], e["g3"]]})
        st.altair_chart(alt.Chart(g3).mark_bar(cornerRadiusEnd=4).encode(
            x=alt.X("gravité:N", title="Gravité donnée par le LLM", axis=alt.Axis(labelAngle=0)),
            y=alt.Y("précision:Q", axis=alt.Axis(format="%"), scale=alt.Scale(domain=[0, 1])),
            color=alt.Color("gravité:N", legend=None,
                            scale=alt.Scale(domain=["1", "2", "3"], range=[S.GRAVITE_COULEUR[i] for i in (1, 2, 3)])),
            tooltip=["gravité", alt.Tooltip("précision:Q", format=".0%")]).properties(
            height=220, title="Plus le LLM juge grave, plus il a raison"), width="stretch")
    with d:
        st.markdown(f"""<div class='carte'><h4>Règle de décision retenue</h4>
<div class='etape'><div class='num' style='color:#fff;background:{S.RED}'>3</div><div><b>TOXIQUE</b><br>
au moins une tactique de gravité 3 (menace, promesse de libération, avocat refusé, discrimination)</div></div>
<div class='etape'><div class='num' style='color:#fff;background:{S.VERDICT_COULEUR['mauvais']}'>2</div><div><b>MAUVAIS</b><br>
au moins une tactique de gravité 2 (bluff, minimisation, pression nette)</div></div>
<div class='etape' style='border:none'><div class='num' style='color:#fff;background:{S.VERDICT_COULEUR['bon']}'>0</div>
<div><b>BON</b><br>aucune tactique de gravité 2 ou 3</div></div>
<p style='font-size:.88rem;color:#475569;margin-top:8px'>Detoxify ne décide plus : il se trompe 3 fois sur 4, car il réagit
aux jurons et non aux méthodes. Il reste une alerte qui signale des répliques à relire.</p></div>""",
                    unsafe_allow_html=True)


# ======================================================================= chatbot RAG
QUESTIONS_DEMO = [
    "Dans quel interrogatoire l'enquêteur dit-il que les coupables n'ont pas besoin d'avocat ?",
    "Où l'enquêteur promet-il au suspect qu'il va rentrer chez lui ?",
    "Un enquêteur menace-t-il le suspect de la peine de mort ?",
    "Y a-t-il des propos discriminatoires de la part des enquêteurs ?",
    "Comment l'enquêteur exagère-t-il les preuves face à Dustin Paxton ?",
    "Dans quelle décision le juge a-t-il accordé la requête de suppression des aveux ?",
]
TYPE_LIBELLE = {"extrait": "Extrait de transcription", "tactique": "Tactique repérée", "fiche": "Fiche d'interrogatoire",
                "decision": "Décision de justice"}


@st.cache_resource(show_spinner="Chargement du moteur de recherche (une seule fois)…")
def moteur_rag():
    import rag
    rag.charger()
    return rag


def afficher_sources(passages, sources, court=False):
    for r in passages.itertuples():
        cite = r.ref in sources
        c = S.RED if cite else "#94A3B8"
        rangs = f" · répliques {int(r.rang_debut)}-{int(r.rang_fin)}" if r.rang_debut else ""
        st.markdown(f"""<div class="scelle" style="opacity:{1 if cite else .7}"><div class="bande" style="background:{c}"></div>
<div class="tete"><span class="pastille" style="background:{c}">{r.ref}</span><b>{esc(TYPE_LIBELLE.get(r.type, r.type))}</b>
 · {esc(r.doc_id)}{rangs} · proximité {r.score:.2f}<span class="num">{'CITÉ' if cite else ''}</span></div>
<div class="just" style="white-space:pre-wrap;margin-top:6px">{esc(r.texte[:300 if court else 900])}</div></div>""", unsafe_allow_html=True)


def bulle_reponse(texte):
    t = esc(texte)
    pastille = rf"<span class='pastille' style='background:{S.BLUE};font-size:.7rem'>\1</span>"
    t = re.sub(r"\[((?:P\d+)(?:\s*,\s*P\d+)*)\]",
               lambda m: " ".join(re.sub(r"(P\d+)", pastille, x.strip()) for x in m.group(1).split(",")), t)
    return f"<div style='font-size:1rem;line-height:1.55'>{t}</div>"


MASCOTTE = mascotte.data_uri()
MASCOTTE_PETITE = mascotte.data_uri(2)
NOMS_DEMO = ["Avocat refusé ?", "Promesse de rentrer chez soi", "Menace de peine de mort", "Propos discriminatoires",
             "Bluff face à Dustin Paxton", "Aveux écartés par un juge"]

CSS_CHAT = f"""<style>
@keyframes flotte {{0%,100%{{transform:translateY(0)}}50%{{transform:translateY(-7px)}}}}
@keyframes apparait {{from{{opacity:0;transform:translateY(12px) scale(.97)}}to{{opacity:1;transform:none}}}}
@keyframes vague {{0%,100%{{transform:rotate(0)}}20%{{transform:rotate(-4deg)}}40%{{transform:rotate(3deg)}}}}
.st-key-chat_lanceur {{position:fixed; right:26px; bottom:18px; z-index:1000; width:auto !important;}}
.st-key-chat_bouton button {{width:112px; height:112px; border:none !important; background:url("{MASCOTTE}") no-repeat
  center/contain !important; box-shadow:none !important; font-size:0 !important; color:transparent !important;
  animation:flotte 3.2s ease-in-out infinite; filter:drop-shadow(0 8px 10px rgba(20,33,61,.35)); cursor:pointer;}}
.st-key-chat_bouton button:hover {{animation:vague .9s ease-in-out; transform:scale(1.06);}}
.st-key-chat_bouton button:focus:not(:active) {{border:none !important;}}
.chat-bulle {{position:fixed; right:146px; bottom:92px; z-index:1000; background:#fff; color:#14213D;
  border:2px solid #14213D; border-radius:16px 16px 4px 16px; padding:9px 14px; font-size:.9rem; line-height:1.3;
  box-shadow:4px 4px 0 #14213D; animation:apparait .5s ease-out both; max-width:230px;}}
.chat-bulle b {{color:#C8102E;}}
.st-key-chat_panneau {{position:fixed; right:26px; bottom:142px; z-index:1001; width:430px !important;
  max-width:calc(100vw - 40px); background:#fff; border-radius:18px; border:2px solid #14213D;
  box-shadow:0 18px 48px rgba(20,33,61,.35); padding:0 14px 12px; gap:.55rem; animation:apparait .25s ease-out both;
  max-height:calc(100vh - 160px); overflow:hidden; flex-wrap:nowrap;}}
.st-key-chat_panneau > div {{flex-shrink:0;}}
.st-key-chat_panneau > div:has(.st-key-chat_fil) {{flex-shrink:1; min-height:0; display:flex;}}
.chat-tete {{margin:0 -14px; padding:12px 16px; background:#14213D; color:#fff; border-radius:16px 16px 0 0;
  display:flex; align-items:center; gap:12px; background-image:repeating-linear-gradient(135deg,#14213D 0 14px,#1a2a4d 14px 28px);}}
.chat-tete img {{width:48px; height:48px; image-rendering:pixelated; background:#F3F5F9; border-radius:12px; padding:3px;}}
.chat-tete .nom {{font-family:Oswald, sans-serif; letter-spacing:.06em; font-size:1.05rem;}}
.chat-tete .etat {{font-size:.76rem; color:#CBD5E1;}}
.chat-tete .etat:before {{content:""; display:inline-block; width:8px; height:8px; border-radius:50%; background:#22C55E;
  margin-right:6px; box-shadow:0 0 0 3px rgba(34,197,94,.25);}}
.st-key-chat_fermer {{position:absolute; top:14px; right:12px; z-index:2;}}
.st-key-chat_fermer button {{background:transparent !important; color:#fff !important; border:1px solid #fff5 !important;}}
.st-key-chat_fil {{background:#F3F5F9; border-radius:12px; flex:1 1 auto; height:auto !important;
  max-height:360px; min-height:120px; overflow-y:auto;}}
.st-key-chat_panneau [data-testid="stChatMessage"] {{padding:.4rem .5rem; font-size:.9rem;}}
.st-key-chat_panneau .scelle .just {{font-size:.8rem;}}
.chat-accueil {{background:#fff; border:1px solid #E2E8F0; border-left:4px solid #C8102E; border-radius:10px;
  padding:10px 12px; font-size:.88rem; color:#1F2937;}}
[data-testid="stMainBlockContainer"] {{padding-bottom:140px;}}
.st-key-chat_panneau [data-testid="stHorizontalBlock"] {{flex-wrap:nowrap !important;}}
.st-key-chat_panneau [data-testid="stHorizontalBlock"] > div {{min-width:0 !important;}}
@media (max-width:640px) {{
  .chat-bulle {{display:none;}}
  .st-key-chat_lanceur {{right:12px; bottom:12px;}}
  .st-key-chat_bouton button {{width:76px; height:76px;}}
  .st-key-chat_panneau {{left:8px; right:8px; bottom:96px; width:auto !important; max-width:none;
    max-height:calc(100dvh - 110px); padding:0 10px 10px;}}
  .chat-tete {{margin:0 -10px; padding:10px 12px;}}
  .chat-tete img {{width:40px; height:40px;}}
  .st-key-chat_fermer {{top:16px; right:10px;}}
  .st-key-chat_fermer button p {{display:none;}}
  .chat-tete .etat {{padding-right:44px;}}
  .st-key-chat_fil {{max-height:none;}}
  [data-testid="stMainBlockContainer"] {{padding-bottom:110px;}}
}}
</style>"""


def bascule_chat():
    st.session_state["chat_ouvert"] = not st.session_state.get("chat_ouvert", False)


def chatbot_flottant():
    """Chatbot RAG en bas a droite de la page : la mascotte ouvre une fenetre de discussion."""
    st.markdown(CSS_CHAT, unsafe_allow_html=True)
    ouvert = st.session_state.get("chat_ouvert", False)
    if ouvert:
        with st.container(key="chat_panneau"):
            st.markdown(f"""<div class="chat-tete"><img src="{MASCOTTE_PETITE}" alt="">
<div><div class="nom">INSPECTEUR ETICS</div><div class="etat">en service · fouille les 70 PDF du corpus</div></div></div>""",
                        unsafe_allow_html=True)
            st.button("Fermer", icon=":material/close:", key="chat_fermer", on_click=bascule_chat)
            dec, _, _ = corpus()
            histo = st.session_state.setdefault("rag_histo", [])
            cf, cn = st.columns([3, 2], vertical_alignment="center")
            filtre = cf.selectbox("Dossier", ["Tout le corpus"] + sorted(dec.doc_id.tolist()) +
                                  [f"DEC{i:03d}" for i in range(1, 30)], key="chat_filtre", label_visibility="collapsed")
            if cn.button("Nouvelle enquête", icon=":material/restart_alt:", key="chat_effacer", type="tertiary",
                         disabled=not histo):
                st.session_state["rag_histo"] = []
                st.session_state.pop("chat_pills", None)
                st.rerun()
            fil = st.container(height=340, key="chat_fil")
            question = st.chat_input("Votre question…", key="chat_question")
            with fil:
                with st.chat_message("assistant", avatar=MASCOTTE_PETITE):
                    st.markdown("<div class='chat-accueil'>Bonjour, je suis l'<b>inspecteur ETICS</b>. Je fouille les "
                                "41 interrogatoires et les 29 décisions de justice, puis je réponds en français en citant "
                                "mes pièces [P1], [P2]…</div>", unsafe_allow_html=True)
                    if not histo:
                        choix = st.pills("Pistes", NOMS_DEMO, selection_mode="single", key="chat_pills",
                                         label_visibility="collapsed")
                        if choix:
                            question = QUESTIONS_DEMO[NOMS_DEMO.index(choix)]
                for h in histo:
                    with st.chat_message("user", avatar=":material/person:"):
                        st.markdown(esc(h["q"]))
                    with st.chat_message("assistant", avatar=MASCOTTE_PETITE):
                        st.markdown(bulle_reponse(h["r"]), unsafe_allow_html=True)
                        with st.expander(f"Pièces ({len(h['s'])} citées sur {len(h['p'])})"):
                            afficher_sources(h["p"], h["s"], court=True)
                if question:
                    with st.chat_message("user", avatar=":material/person:"):
                        st.markdown(esc(question))
                    with st.chat_message("assistant", avatar=MASCOTTE_PETITE):
                        with st.spinner("L'inspecteur fouille les dossiers…"):
                            try:
                                rag = moteur_rag()
                                rep, passages, sources = rag.repondre(
                                    question, doc_id=None if filtre == "Tout le corpus" else filtre)
                            except Exception as e:  # quota ou surcharge du LLM
                                st.error(f"Enquête interrompue : {e}")
                                return
                        st.markdown(bulle_reponse(rep), unsafe_allow_html=True)
                        with st.expander(f"Pièces ({len(sources)} citées sur {len(passages)})"):
                            afficher_sources(passages, sources, court=True)
                    histo.append({"q": question, "r": rep, "p": passages, "s": sources})
    else:
        st.markdown("<div class='chat-bulle'>Une question sur les dossiers ?<br><b>Je mène l'enquête.</b></div>",
                    unsafe_allow_html=True)
    with st.container(key="chat_lanceur"):
        st.button("Inspecteur ETICS", key="chat_bouton", on_click=bascule_chat,
                  help="Fermer l'inspecteur" if ouvert else "Interroger le corpus avec l'inspecteur ETICS")


# ======================================================================= page
dec_, _, _ = corpus()
st.markdown(S.hero("Des transcriptions brutes au verdict expliqué : le système repère, dans les paroles des enquêteurs, "
                   "les méthodes contraires à l'éthique.",
                   ["Groupe P02 · M2 EID2 · USPN", f"{len(dec_)} interrogatoires jugés", "Oracle · Talend · LLM · Detoxify",
                    "Validé par annotation humaine (kappa 0,85)"]), unsafe_allow_html=True)
st.markdown(S.ruban("ZONE D'ENQUÊTE — ANALYSE ÉTHIQUE"), unsafe_allow_html=True)

with st.sidebar:
    st.markdown(S.INSIGNE, unsafe_allow_html=True)
    st.markdown("### Légende")
    for g, lib in [(3, "Gravité 3 : coercition"), (2, "Gravité 2 : pratique discutable"), (1, "Gravité 1 : léger")]:
        st.markdown(f"<span class='pastille' style='background:{S.GRAVITE_COULEUR[g]}'>{lib}</span>",
                    unsafe_allow_html=True)
    st.markdown("### Les 8 tactiques")
    st.markdown("\n".join(f"- {v}" for v in CATEGORIES.values()))
    st.caption("Un verdict « toxique » est un signal éthique, pas une décision juridique.")

t1, t2, t3 = st.tabs(["Analyser un dossier", "Registre des affaires", "Fiabilité"])
with t1:
    onglet_analyse()
with t2:
    onglet_corpus()
with t3:
    onglet_fiabilite()
st.markdown("<div class='pied'>PROJET ETICS · GROUPE P02 · M2 EID2 · DES DONNÉES NON STRUCTURÉES VERS LES DONNÉES "
            "STRUCTURÉES</div>", unsafe_allow_html=True)
chatbot_flottant()
