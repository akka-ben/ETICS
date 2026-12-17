# ETICS : toxicité éthique dans les interrogatoires de police

Projet annuel DATA, Master 2 Informatique EID2, Université Sorbonne Paris Nord, 2026-2027.
Groupe P02. Enseignant : Dr Faouzi Boufarès.

ETICS lit un PDF d'interrogatoire de police américain, le transforme en données structurées, puis donne un verdict : **bon**, **mauvais** ou **toxique**.

La question posée : l'enquêteur menace-t-il, intimide-t-il ou met-il une pression contraire à l'éthique ? On juge seulement l'enquêteur, pas la personne interrogée.

Exemple (INT010) : « you're going home tonight » (tu rentres chez toi ce soir). Aucun mot n'est violent, mais c'est une fausse promesse, donc une tactique grave.

- Application en ligne : https://akka-ben-etics-scriptsapp-etics-moycuq.streamlit.app
- Rapport : [Rapport_final_ETICS.pdf](livrables/Rapport_final_ETICS.pdf)

## Résultats

| Mesure | Valeur |
|---|---|
| PDF collectés | 70, dont 69 exploitables (DEC016 est un doublon de DEC010) |
| Scans lus par OCR | 26 |
| Répliques | 30 893 |
| Locuteurs (comptés par document) | 145 |
| Problèmes de qualité enregistrés | 54 |
| Tactiques repérées | 512 dans 33 interrogatoires, dont 100 de gravité 3 |
| Verdicts sur 41 interrogatoires | 26 toxiques, 5 mauvais, 10 bons |

## Les étapes

| Étape | Outil | Script |
|---|---|---|
| 1. Télécharger les PDF | API DocumentCloud | `01_collecte_documents.py` |
| 2. Lire le texte et le découper en répliques | PyMuPDF, Tesseract, regex | `ocr_local.py`, `02_extraction_bd.py` |
| 3. Remplir une fiche et trouver les rôles | LLM (Gemini) | `05_llm_fiches.py`, `05b_role_final.py`, `05c_propositions_roles.py` |
| 4. Noter la toxicité des mots | Detoxify, en local | `03_moderation_toxicite.py` |
| 5. Chercher les tactiques et décider | LLM (Gemini) | `06_llm_tactiques_decision.py` |
| 6. Contrôler et charger dans Oracle | Talend, Oracle | jobs `ETICS_*` dans `talend/` |
| 7. Évaluer avec des humains | annotation à l'aveugle | `07_echantillon_annotation.py` |
| 8. Interroger le corpus | RAG, en local + Gemini | `08_rag_index.py`, `rag.py` |

Les étapes 1 à 5 écrivent des fichiers CSV dans `bd/`. Talend lit ces fichiers et remplit Oracle.

**L'agent** : `analyser_pdf.py` fait l'analyse complète d'un nouveau PDF, de la lecture au verdict expliqué. Il repose une question au LLM s'il ne trouve pas d'enquêteur, change de modèle si le quota est épuisé, et reprend une analyse interrompue. Il écrit dans `resultats/`, pas dans Oracle.

**L'application** : `app_etics.py` (Streamlit) permet d'analyser un PDF, de parcourir les 41 interrogatoires, de voir la fiabilité et de poser des questions au chatbot « Inspecteur ETICS ». Le chatbot cite ses sources.

## Les documents

Les PDF viennent de [DocumentCloud](https://www.documentcloud.org), où des journalistes et des tribunaux publient des pièces réelles.

| Type | Nombre | Contenu |
|---|---|---|
| Interrogatoires | 41 PDF, 2 597 pages | INT001 à INT041, en anglais |
| Décisions et requêtes | 29 PDF, 397 pages | DEC001 à DEC029, sur la recevabilité d'aveux (« motion to suppress ») |

Les décisions servent de référence juridique. Elles ne portent pas sur les mêmes affaires que les interrogatoires.

Les PDF ne sont pas sur GitHub, car ils sont trop lourds. Le script 01 les télécharge à nouveau.

## Comment le verdict est donné

Le LLM lit l'interrogatoire par fenêtres de 25 répliques et cherche 8 tactiques : menace, fausse promesse, bluff sur les preuves, minimisation, pression psychologique, humiliation, non-respect des droits, discrimination. Chaque tactique a une gravité de 1 à 3, une citation et une justification.

| Pire gravité trouvée | Verdict |
|---|---|
| 3 | toxique |
| 2 | mauvais |
| 1 ou aucune | bon |

Detoxify donne aussi 7 scores à chaque réplique, mais il ne décide pas. Il sert d'alerte. Au début, il pouvait aussi décider : on avait 34 interrogatoires toxiques, dont 8 à cause de Detoxify seul. La règle a été changée après l'annotation.

## Évaluation

Deux membres du groupe ont annoté 150 répliques d'enquêteurs sans voir les réponses des modèles. Ils sont d'accord à 93 % (kappa de Cohen : 0,85).

| Modèle | Précision | Rappel |
|---|---|---|
| LLM | 70 % | 81 % |
| Detoxify | 23 % | 33 % |

Le rappel de 81 % vaut pour ces 150 répliques. Sur tout le corpus, il est estimé à environ 42 %, avec une forte incertitude. Détail : [resultats_evaluation.txt](annotation/resultats_evaluation.txt).

## La base Oracle

Schéma `ETICS`, base Oracle Database Free, service `FREEPDB1`. Elle a 13 tables.

| Table | Une ligne | Clé primaire | Clés étrangères |
|---|---|---|---|
| `documents` | 1 PDF | `doc_id` | |
| `locuteurs` | 1 personne dans un interrogatoire | `doc_id`, `locuteur` | documents |
| `repliques` | 1 prise de parole | `replique_id` | documents, locuteurs |
| `decisions` | 1 décision ou requête judiciaire | `doc_id` | documents |
| `problemes_qualite` | 1 problème rencontré | `probleme_id` | documents |
| `moderation_repliques` | les scores Detoxify d'une réplique | `replique_id` | repliques, documents |
| `toxicite_documents` | l'avis de Detoxify sur un interrogatoire | `doc_id` | documents, repliques |
| `fiches_llm` | la fiche d'un interrogatoire | `doc_id` | documents |
| `roles_llm` | le rôle d'un locuteur | `doc_id`, `locuteur` | locuteurs |
| `tactiques_llm` | 1 tactique repérée | `tactique_id` | repliques, documents |
| `decision_finale` | le verdict d'un interrogatoire | `doc_id` | documents |
| `metadonnees` | langue, date et taille d'un PDF | `doc_id` | documents |
| `rejets_chargement` | 1 ligne refusée par Talend | `rejet_id` | aucune : le `doc_id` refusé peut être faux |

## La qualité des données

- **Avant le chargement**, les jobs Talend testent chaque ligne avec 70 règles. Une ligne correcte va dans sa table. Une ligne fausse va dans `rejets_chargement`, avec le nom de la première règle violée.
- **Après le chargement**, 46 contrôles SQL vérifient la base, dans la vue `V_CONTROLES_QUALITE`. Au dernier chargement (5 décembre 2026) : 0 rejet et 0 violation.
- **Le test des rejets** : `ETICS_20_Demo_Rejets` applique les règles à l'ancienne extraction (`bd_avant/`). Les 70 documents sont refusés à cause de leurs chemins Windows. Ce job n'écrit rien dans Oracle.

Les difficultés des documents (scans, noms abrégés, passages masqués, doublon) sont enregistrées dans `problemes_qualite`.

## Installer et lancer

Il faut Python 3 et Tesseract. Les commandes se lancent depuis la racine du projet.

```bash
pip install -r requirements.txt
```

Le LLM demande une clé Gemini gratuite dans la variable `GEMINI_API_KEY`. Ne jamais écrire cette clé dans un fichier du projet.

Lancer l'application :

```bash
streamlit run scripts/app_etics.py
```

Analyser un PDF dans le terminal :

```bash
python scripts/analyser_pdf.py PDF_TEST/TEST_toxique.pdf
```

Sans clé Gemini, l'option `--sans-llm` utilise seulement les règles et Detoxify. Le verdict est alors moins fiable.

### Créer la base

> **Attention** : `01_schema.sql` supprime toutes les tables avant de les recréer. Ne pas le lancer sur une base déjà remplie. `04_chargement_oracle.py` le lance aussi : ce script est remplacé par Talend.

1. Exécuter `oracle/00_utilisateur.sql`, puis `oracle/01_schema.sql`. Les scripts 03 et 05 à 08 ont servi à faire évoluer une base existante : le schéma actuel contient déjà leurs changements.
2. Importer `talend/ETICS_jobs_talend.zip` dans Talend Open Studio 8.
3. Dans le contexte de `ETICS_10_Principal`, indiquer le dossier `bd`, la connexion Oracle et le mot de passe.
4. Lancer `ETICS_10_Principal` : il vide les tables, puis les recharge dans l'ordre.
5. Exécuter `oracle/04_controles_qualite.sql` : aucune violation ne doit sortir.

`oracle/02_donnees.sql` contient une ancienne version des données. Il n'est plus utilisé.

## Les dossiers

| Dossier | Contenu |
|---|---|
| `scripts/` | tous les scripts Python |
| `bd/` | les tables en CSV, état actuel |
| `bd_avant/`, `bd_avant_ocr_local/` | anciens états, gardés pour comparer |
| `documents/` | catalogue et textes OCR |
| `oracle/` | schéma, contrôles et évolutions SQL |
| `talend/` | les 15 jobs Talend à importer |
| `annotation/` | les 150 répliques annotées et l'évaluation |
| `rag/` | l'index du chatbot et son test sur 10 questions |
| `powerbi/` | données, thème et guide du rapport Power BI |
| `PDF_TEST/` | deux PDF fabriqués pour tester le système |
| `resultats/` | analyses produites par l'agent |
| `demo/` | requêtes SQL de la démo |
| `livrables/` | rapport final et diagramme de classes |
| `consignes/` | sujet du projet |

## Limites

- Le LLM rate des tactiques, et environ 3 alertes sur 10 sont fausses.
- Plusieurs modèles Gemini et Gemma ont été utilisés, à cause des quotas gratuits. Le résultat peut changer d'un modèle à l'autre : INT008 est bon dans le corpus et mauvais avec l'agent.
- L'OCR laisse des erreurs de lecture.
- Pour 4 interrogatoires, aucun locuteur n'est reconnu. Tout le texte est alors jugé, avec une fiabilité faible.
- Les rôles ne sont pas tous vérifiés : règles et LLM sont d'accord pour 106 locuteurs. Sur les 39 désaccords, 18 ont été relus et 21 ont été tranchés par une règle automatique.
- « Toxique » n'est pas une décision juridique. C'est une aide pour savoir quoi relire.

La suite possible : repérer plus de tactiques, utiliser un seul modèle partout, annoter plus de répliques et ajouter une analyse avec SAS.
