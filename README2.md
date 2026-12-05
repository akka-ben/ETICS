# ETICS — Dossier de reprise pour un agent IA

**État vérifié le 7 octobre 2026 (Europe/Paris).** Ce document décrit le code et les fichiers présents, les travaux menés dans cette session, les livrables et les tâches restantes. Il complète `README.md`, sans le remplacer. Relire le code et refaire les contrôles après chaque modification : ce dossier de reprise est un instantané, pas une preuve d’exécution future.

## 1. Objectif, contexte et demandes de l’utilisateur

Projet annuel DATA, Master 2 Informatique M2EID2, Université Sorbonne Paris Nord, année 2026–2027, enseignant M. F. Boufarès. Le dépôt se présente comme P02, sujet 3. Le PDF des consignes est dans `consignes/2026-09-17-D-Projet_LLM_ETICS (1).pdf`.

Objectif général : transformer des documents non structurés en données structurées et étudier leur toxicité en tenant compte du contexte. Application choisie : interrogatoires policiers, accompagnés de documents judiciaires sur la recevabilité de déclarations. L’étude cible principalement le comportement de l’enquêteur. Un récit violent prononcé par une personne interrogée ne constitue pas, à lui seul, une pratique d’interrogatoire contraire à l’éthique.

Le PDF évoque LLM, agent, chatbot et RAG. Le texte extrait ne les impose pas tous comme livrables ; ne pas attribuer au professeur des exigences absentes des consignes. La page 3 n’avait pas livré de texte à l’extraction et n’a pas été vérifiée visuellement dans cette session. Oracle, les seuils et la grille de tactiques sont des choix du projet. La durée de soutenance de 10–15 minutes apparaît dans le README, pas comme une exigence confirmée du PDF.

L’utilisateur demande une progression étape par étape : analyse de l’existant, explication, puis ajout de ce qui manque. Il souhaite un workflow global pour organiser son groupe et une première présentation centrée sur le traitement des données. Il est la **personne 3** : extraction, nettoyage, découpage, rôles, qualité et Oracle. Les autres personnes présentent corpus, résultats, analyse et perspectives.

Préférences : français simple, explications concrètes, exemples et captures réelles, présentations professionnelles mais suffisamment détaillées. Conserver les anciennes présentations et créer de nouvelles versions. Pour les schémas d’organisation, éviter les étiquettes d’avancement dans chaque bloc ; annoncer clairement qu’il s’agit de l’architecture cible dans le texte d’accompagnement. Pour les rapports d’état, distinguer code disponible, exécution observée, résultats présents et validation humaine.

## 2. Localisation et Git

Dossier de travail : `Projet_Etics_BD_2/`. Le **dépôt Git réel est le sous-dossier `Projet_Etics_BD/`**. Exécuter les commandes Git avec `git -C Projet_Etics_BD ...` depuis le dossier parent.

Dernier commit local examiné : `9f51d23` — « Etapes LLM : fiches structurees, tactiques non ethiques et decision finale », du 6 octobre 2026. Il ajoute les scripts 05, 06, le module commun, quatre tables Oracle, la mise à jour du chargement et un catalogue supplémentaire. Ne pas supposer que ce commit est toujours le dernier sur le serveur : aucune synchronisation distante n’a été faite pour rédiger ce document.

Modifications locales conservées : `scripts/01_collecte_documents.py`, `documents/catalogue_documents.csv`. Nouveaux fichiers non suivis au moment de l’examen : audit, workflows, rapport, speech, schéma ER, visuels, `scripts/00_audit_corpus.py`, ainsi que des `.DS_Store`. Les PPTX sont au niveau parent, **hors du dépôt Git interne**. Il n’y a pas eu de commit ou de push de ces livrables dans cette session.

`.gitignore` exclut `documents/pdf/`, `archive_crime/`, `__pycache__/`, `*.pyc` et `.env`. Les PDF sont volontairement exclus pour leur volume : l’utilisateur estime environ 700 Mo. Des commentaires historiques parlent de 434 Mo ; ne pas les présenter comme une mesure actualisée. L’absence de PDF après clonage est normale.

Ne pas supprimer ou écraser les modifications de l’utilisateur. Vérifier `git status` avant un changement ou une mise à jour. En cas de synchronisation, préserver le travail local et traiter les conflits ; ne pas utiliser de réinitialisation destructive.

## 3. État réel : ce qui est disponible

| Élément | État observé |
|---|---|
| PDF sources | 70 présents localement après téléchargement par l’utilisateur |
| Catalogue | 70 lignes ; 41 interrogatoires, 29 décisions/requêtes |
| OCR DocumentCloud | 70 fichiers ; 69 non vides et INT012 vide |
| Données structurées | Cinq CSV présents dans `bd/` |
| Schéma Oracle | Onze tables définies dans `oracle/01_schema.sql` |
| SQL de données | `oracle/02_donnees.sql` présent ; ne pas supposer qu’il contient de nouveaux résultats LLM |
| Instance Oracle | Connexion et remplissage effectif non vérifiés dans cette session |
| Modération | Script disponible ; CSV de résultats absents |
| Fiches / rôles LLM | Scripts disponibles ; CSV de résultats absents |
| Tactiques / décision finale | Script disponible ; CSV de résultats absents |
| Agent autonome | Architecture documentée ; boucle de décision et appels d’outils non implémentés |
| RAG / chatbot / interface | Architecture proposée ; pas d’implémentation observée |
| Évaluation humaine | Méthode proposée ; pas de jeu annoté ni de mesures observés |

Ne pas annoncer des résultats de toxicité, une validation humaine accomplie ou une base Oracle remplie sur la seule présence des scripts.

### Données présentes

- `documents.csv` : 70 lignes, 69 documents marqués exploitables.
- `locuteurs.csv` : 123 entrées **propres à chaque document**, pas nécessairement 123 individus uniques. Rôles : 62 enquêteur, 51 interrogé, 10 inconnu.
- `repliques.csv` : 17 549 lignes. Rôles : 7 638 enquêteur, 8 821 interrogé, 1 090 inconnu ; environ 43,5 %, 50,3 %, 6,2 %.
- `decisions.csv` : 29 lignes. Issues : accordée 3, rejetée 10, partielle 3, reportée 3, indéterminée 5, sans objet (requête) 5.
- `problemes_qualite.csv` : 55 occurrences : PDF scanné 25 ; locuteurs abrégés 11 ; locuteurs non identifiés 10 ; issue non trouvée 5 ; passages caviardés 3 ; texte inexploitable 1. Plusieurs problèmes peuvent concerner un même document.
- Méthodes enregistrées : couche texte PDF 44 ; OCR DocumentCloud 25 ; couche texte PDF faible 1.
- Formats : `NOM: texte` 27 interrogatoires, nom seul 1, Q/A 2, blocs sans locuteur 10. Les autres valeurs vides correspondent aux documents judiciaires ou au document inexploitable.

## 4. Corpus et problèmes identifiés

Source : DocumentCloud. Identifiants `INT001` à `INT041`, `DEC001` à `DEC029`. Les listes d’identifiants DocumentCloud sont dans le script 01 et le catalogue. Documents principalement anglophones. Le corpus inclut suspects, témoins et auditions de policiers ; toutes les transcriptions ne sont pas des interrogatoires de suspects. Certains documents contiennent aussi des audiences ou des pièces annexes.

Les décisions et requêtes apportent un éclairage juridique, **sans relation explicite entre chaque décision et chaque interrogatoire dans le modèle actuel**. Ne pas les présenter comme une vérité terrain directement appariée à tout le corpus.

### INT012

PDF `documents/pdf/interrogatoire/INT012.pdf`, titre « Alexander police interrogation », 130 pages, identifiant DocumentCloud 6603507. Le PDF est présent. `pdftotext` s’exécute mais ne retourne aucun texte exploitable. Le fichier OCR DocumentCloud est vide. Le nouveau collecteur signale `echec: document vide` pour l’OCR tout en conservant les métadonnées et le chemin du PDF. Il faut distinguer cet échec OCR d’un échec de téléchargement PDF. Prochaine solution : examiner le scan et effectuer un OCR local (outil à choisir), puis vérifier le résultat avant régénération des tables.

### DEC010 / DEC016

Les OCR sont strictement identiques. L’extraction `pdftotext` des deux PDF donne également le même texte, mais les SHA-256 des PDF diffèrent. Ils proviennent de deux identifiants DocumentCloud différents : 4433103 et 4433302. Il s’agit d’un doublon de contenu candidat, pas d’un doublon d’identifiant. Examiner les sources et décider d’une politique documentée de déduplication avant tout retrait. Éviter de biaiser les statistiques ou de répartir ce même contenu dans deux jeux d’évaluation.

### Extraction des issues judiciaires

`DEC001` est classé « accordée » à partir d’une motion d’admission de déclarations, alors que le texte rejette aussi les motions de suppression. `DEC023` mentionne une exclusion dans sa conclusion mais les données existantes le classent rejeté. Une dernière formule contenant « motion » ne suffit donc pas à résumer des demandes différentes. Conserver l’objet, l’auteur et l’issue de chaque demande, ou au minimum corriger/documenter l’ambiguïté.

### Deux catalogues

`catalogue_documents.csv` est celui lu par le pipeline. `catalogue_documents_MetaDonne.csv`, ajouté par le propriétaire, est séparé par des points-virgules et comporte des dates au format jour/mois/année ainsi que des chemins Windows. Les scripts actuels ne le lisent pas. Ne pas substituer ce fichier au catalogue principal sans adaptation du séparateur, des dates et des chemins.

## 5. Scripts : fonctionnement précis

### 00 — `scripts/00_audit_corpus.py` (ajout local)

Sans dépendance externe ni réseau. Lit le catalogue principal, normalise les antislashs pour l’audit, vérifie présence et signature `%PDF-` des PDF, présence et contenu des OCR, unicité des identifiants et doublons OCR par SHA-256. Génère `documents/audit_corpus.csv` et `.md`. Le statut historique du catalogue est distingué de la présence locale. La signature PDF n’est pas un contrôle complet de validité du document. L’audit est une photographie locale à relancer après modification.

### 01 — `scripts/01_collecte_documents.py`

Python standard : csv, json, urllib, time, pathlib. API de métadonnées configurée dans le script, puis URL S3 à partir de l’identifiant et du slug. Télécharge PDF et OCR et écrit le catalogue. Pause de 0,3 seconde entre documents. Les fichiers existants sont réutilisés ; les fichiers vides sont retentés.

Améliorations locales : refus d’un contenu vide ou d’un PDF sans signature attendue ; écriture via `.part` puis remplacement ; chemins POSIX avec `as_posix()` ; conservation des métadonnées et du chemin si une opération échoue. Ces contrôles ont été vérifiés avec réponses simulées, sans réseau.

Limites : PDF non vide existant réutilisé sans validation complète ; erreurs PDF et OCR regroupées dans un seul statut ; pas de checksum PDF enregistré dans le catalogue ; métadonnées distantes relues même si le PDF existe ; catalogue réécrit en fin de collecte ; téléchargement lu entièrement en mémoire ; pas de mécanisme général de reprise HTTP. La date du catalogue est celle de la collecte exécutée par le script, pas nécessairement le premier téléchargement d’un fichier réutilisé.

### 02 — `scripts/02_extraction_bd.py`

Dépendances : PyMuPDF (`fitz`), pandas. Entrée : catalogue, PDF, OCR. Sortie : cinq CSV de base, qui sont **réécrits**.

- Couche texte retenue si au moins 300 caractères × nombre de pages ; sinon OCR retenu s’il est plus long.
- Nettoyage : suppression de lignes reconnues comme bruit et de numéros de ligne ; exclusion de lignes uniquement numériques ou ponctuées.
- Document exploitable : au moins 200 mots après nettoyage.
- Locuteur candidat : étiquette répétée au moins 5 fois.
- Trois formats essayés ; choix privilégiant au moins deux locuteurs, puis le nombre de tours.
- Au moins 20 tours pour conserver le découpage ; sinon blocs de 60 mots sous `INCONNU`.
- Rôles : nom présent dans le titre → interrogé ; mots-clés → enquêteur ; A/A1… → interrogé ; sinon proportion de questions ≥ 35 % → enquêteur. Si aucun enquêteur et plusieurs locuteurs, le plus questionneur est désigné enquêteur.
- Les rôles ambigus ne restent donc pas tous inconnus : les heuristiques forcent parfois une attribution.
- Identifiants de répliques : `INT008_R00001` ; ordre conservé dans `rang`.
- Nature judiciaire déduite du titre contenant `order` ou `ruling` ; issues par expressions régulières, dernière occurrence retenue ; indicateurs par mots-clés Miranda, coercition, menaces, promesses, tromperie.
- Contrôles : unicité des documents/répliques/locuteurs, références parentales, textes non vides.

Limites : rôles fragiles, pertes possibles au nettoyage, formats hétérogènes, références de page non conservées par réplique, absence d’export systématique de texte nettoyé séparé, classification judiciaire simplifiée. Les chemins du catalogue étaient Windows ; le catalogue principal téléchargé récemment utilise maintenant `/`. Pour les anciens catalogues, adapter la lecture si nécessaire. Toute nouvelle segmentation peut changer les IDs des répliques et invalider les analyses dérivées.

### 03 — `scripts/03_moderation_toxicite.py`

SDK OpenAI, pandas. Modèle configuré : `omni-moderation-latest`. Lots de 32 répliques, texte limité à 4 000 caractères. Jusqu’à 6 essais API avec délais exponentiels. Reprise par les `replique_id` présents dans `moderation_repliques.csv`. CSV ajouté progressivement. 13 catégories sauvegardées : harassment, harassment/threatening, hate, hate/threatening, illicit, illicit/violent, self-harm, self-harm/intent, self-harm/instructions, sexual, sexual/minors, violence, violence/graphic.

Agrégation : maximum des cinq catégories harassment, harassment/threatening, hate, hate/threatening et violence. Cible : enquêteurs ; si aucun, toutes les répliques analysées avec fiabilité faible. Seuil fort 0,5, moyen 0,2, taux 0,02. Toxique si au moins une réplique à la fois `flagged` et score fort, ou proportion forte > 2 %. Mauvais si au moins une réplique ≥ 0,2 sans critère toxique. Bon sinon. Ce n’est pas une moyenne des scores. Le `flagged` est le signal global renvoyé par l’API, combiné au score des catégories ciblées.

Sorties : `moderation_repliques.csv`, `toxicite_documents.csv`. Options `--docs`, `--limite`, `--verdict-seul`. Risque : agrégation d’un document partiellement analysé ; couverture non vérifiée. Les rôles employés sont ceux du script 02, même après production des rôles LLM. Une réplique tronquée peut perdre une partie du contexte.

### 04 — `scripts/04_chargement_oracle.py`

Lit les CSV disponibles, ignore les tables dont le CSV est absent. Déduplique la modération par réplique (dernière ligne). Génère `oracle/02_donnees.sql`, ordre parents avant enfants. Échappe les apostrophes, traduit booléens en 0/1, valeurs manquantes en NULL, date_collecte en TO_DATE. Textes longs en fragments TO_CLOB de 500 caractères ; COMMIT tous les 1 000 enregistrements.

Sans `--sans-execution`, appelle SQL*Plus `/ as sysdba`, change de conteneur vers FREEPDB1 puis exécute utilisateur, schéma et données. `ORACLE_SID` par défaut FREE ; NLS_LANG UTF-8. L’authentification et l’installation locales ne sont pas vérifiées sur cette machine.

**Le schéma supprime et recrée les tables ETICS avec CASCADE CONSTRAINTS PURGE.** Une exécution sur une base contenant d’autres résultats peut les perdre. `--sans-execution` génère seulement le SQL mais écrase le fichier SQL existant. Les valeurs longues destinées à des VARCHAR2 et les limites de colonnes doivent être contrôlées avant chargement. La présence d’un script SQL ne prouve pas son exécution réussie.

### 05 — `scripts/05_llm_fiches.py`

Entrées : documents, locuteurs, répliques ; uniquement interrogatoires exploitables. Sorties : `fiches_llm.csv` et `roles_llm.csv`. Fiche : personne interrogée, suspect/témoin/victime/inconnu, agence, date, infraction, droits Miranda, avocat demandé/présent, résumé et modèle. Rôles autorisés : enquêteur, interrogé, avocat, autre.

Prompt : titre, trois premières répliques par locuteur limitées à 300 caractères, plus 40 premières répliques assemblées, tronquées à 6 000 caractères. **Il ne lit pas tout l’interrogatoire.** Une information tardive peut être manquée. Un rôle absent ou invalide devient `autre`, pas `inconnu`. Le LLM propose un rôle ; « corrigé » dans l’affichage signifie différent de la règle, pas validé par un humain.

Reprise : documents présents dans le CSV des fiches sautés. Fiche écrite avant rôles : interruption possible entre les deux, laissant une fiche sans tous ses rôles. Pas de transaction, de preuves par champ, ni de validation stricte des valeurs/date/complétude. Accord règles/LLM calculé en fin : ce n’est pas une mesure d’exactitude.

### 06 — `scripts/06_llm_tactiques_decision.py`

Entrée : répliques ; rôles LLM et toxicité de modération facultatifs. Sorties : `tactiques_llm.csv`, `fenetres_llm.csv` (marqueurs de reprise, pas table Oracle) et `decision_finale.csv`.

Fenêtres non chevauchantes de 25 répliques ; texte limité à 700 caractères par réplique. Seules les répliques d’enquêteur sont à juger ; s’il n’y en a aucune, toutes les répliques sont jugées. Contexte : les autres répliques de la fenêtre.

Huit catégories : menace, fausse_promesse, mensonge_preuves, minimisation, pression_psychologique, humiliation_insulte, non_respect_droits, discrimination. Gravité : 1 léger, 2 net, 3 grave/coercitif. Sortie : identifiant réplique, catégorie, gravité, justification française, citation anglaise, modèle. IDs et catégories filtrés, mais gravité et citation peu contrôlées.

Décision : toxique si gravité max ≥ 3 ou modération toxique ; mauvais si gravité max = 2 ou modération mauvaise ; bon sinon. Une tactique de gravité 1 ne change pas ce dernier verdict. Modération absente autorisée. Décision calculée sur les documents ayant au moins une fenêtre enregistrée, **sans vérification de couverture totale**. Un document partiel peut donc recevoir un verdict. Les doublons (réplique, catégorie) sont retirés pour la décision, pas nécessairement dans le CSV de tactiques chargé ensuite en Oracle.

Risques de reprise : tactiques écrites avant marqueur ; interruption entre les deux → nouvel appel et doublons. Si toutes les fenêtres ne produisent aucune tactique, le fichier tactiques peut rester absent. Les marqueurs ne dépendent ni du modèle, ni du prompt, ni de l’empreinte des entrées ; après modification, leur réutilisation peut masquer un besoin de réanalyse. Le contrôle du JSON ne suffit pas à vérifier une tactique ni une citation. Une affirmation de preuve policière ne permet pas, seule, de savoir si cette preuve est mensongère.

### Commun — `scripts/llm_commun.py`

Modèle par défaut du code : `gpt-4.1-mini`, surcharge par `ETICS_LLM_MODEL`. Clé `OPENAI_API_KEY`. Chat Completions, température 0, `response_format=json_object`, parsing JSON. Jusqu’à 5 essais exponentiels ; fonction d’append CSV et lecture d’IDs déjà traités. JSON valide syntaxiquement ne signifie pas conformité à un schéma métier. Pas de suivi de coût, budget, version de prompt, réponses brutes ou validation structurée stricte.

## 6. Oracle : clés, contraintes et relations

PDB `FREEPDB1`, schéma `ETICS`. L’utilisateur est créé avec `NO AUTHENTICATION`, tablespace users, quota illimité et droits CREATE SESSION/TABLE/VIEW. Consultation prévue via SYSTEM ; connexion directe nécessite de définir un mot de passe, sans le stocker dans le dépôt.

| Table | Clé primaire | Clés étrangères |
|---|---|---|
| DOCUMENTS | doc_id | — |
| LOCUTEURS | (doc_id, locuteur) | doc_id → DOCUMENTS |
| REPLIQUES | replique_id | doc_id → DOCUMENTS ; (doc_id, locuteur) → LOCUTEURS |
| DECISIONS | doc_id | doc_id → DOCUMENTS |
| PROBLEMES_QUALITE | probleme_id | doc_id → DOCUMENTS |
| MODERATION_REPLIQUES | replique_id | replique_id → REPLIQUES ; doc_id → DOCUMENTS |
| TOXICITE_DOCUMENTS | doc_id | doc_id → DOCUMENTS ; replique_la_plus_toxique → REPLIQUES |
| FICHES_LLM | doc_id | doc_id → DOCUMENTS |
| ROLES_LLM | (doc_id, locuteur) | (doc_id, locuteur) → LOCUTEURS |
| TACTIQUES_LLM | tactique_id, IDENTITY | replique_id → REPLIQUES ; doc_id → DOCUMENTS |
| DECISION_FINALE | doc_id | doc_id → DOCUMENTS |

Cardinalités côté enfant : document → locuteurs/répliques/problèmes 0..N ; document → décision/fiche/synthèses 0..1 ; locuteur → répliques 0..N et rôle LLM 0..1 ; réplique → modération 0..1 et tactiques 0..N. Aucun résultat enfant n’est obligatoire pour tout parent.

Les FK non nulles garantissent l’existence du parent. Plusieurs colonnes FK sont nullable, notamment doc_id dans MODERATION_REPLIQUES et la réplique maximale dans TOXICITE_DOCUMENTS. Deux FK indépendantes vers document et réplique ne garantissent pas que la réplique appartienne à ce même document : contrôle supplémentaire nécessaire.

Contraintes CHECK : type de document, exploitable 0/1, rôles documentaires, rôle LLM, verdicts, catégories tactiques et gravité 1–3. Index `ix_rep_doc` sur REPLIQUES.doc_id. Pas de contrainte SQL pour toutes les valeurs des fiches ou l’unicité (réplique, catégorie) des tactiques.

**DOCUMENTS ne stocke pas le texte complet** : métadonnées et indicateurs. Le texte de chaque réplique est un CLOB dans REPLIQUES. Le texte brut est dans les fichiers OCR / PDF.

## 7. Environnement, commandes et effets

Dépendances principales : Python 3, pandas, PyMuPDF, openai. OCR local éventuel : Tesseract/OCRmyPDF à choisir et installer si nécessaire. Pas de `requirements.txt` ni `pyproject.toml` observé lors de la reprise. Ne pas inventer de versions validées.

À une vérification antérieure, fitz et pandas étaient absents du Python interrogé ; cela n’établit pas l’état de tous les environnements. Vérifier le Python réellement utilisé. Python Homebrew 3.14 a rencontré un problème de bibliothèque expat avec ElementTree ; `/usr/bin/python3` a permis les lectures XML. Deux tentatives de venv Homebrew ont échoué à ensurepip. Aucun environnement Python opérationnel pour les appels API n’a été validé dans cette session.

Outils locaux utilisés avec succès : `pdftotext`, `pdftoppm`, `tectonic`, Python standard via `/usr/bin/python3`. Aucune clé API n’a été inspectée ni aucun appel LLM de production lancé dans cette session.

Depuis `Projet_Etics_BD/` :

```bash
# Lecture locale ; réécrit seulement le rapport et le CSV d’audit
python3 scripts/00_audit_corpus.py

# Réseau ; télécharge les sources et réécrit le catalogue
python3 scripts/01_collecte_documents.py

# Réécrit les cinq CSV de base : sauvegarder avant comparaison
python3 scripts/02_extraction_bd.py

# Appels API ; commencer par un document et examiner les sorties
python3 scripts/03_moderation_toxicite.py --docs INT008
python3 scripts/03_moderation_toxicite.py --limite 200
python3 scripts/03_moderation_toxicite.py --verdict-seul
python3 scripts/05_llm_fiches.py --docs INT008
python3 scripts/06_llm_tactiques_decision.py --docs INT008
python3 scripts/06_llm_tactiques_decision.py --decision-seule

# Génère le SQL sans exécuter Oracle (écrase 02_donnees.sql)
python3 scripts/04_chargement_oracle.py --sans-execution
```

Variables : `OPENAI_API_KEY` et facultativement `ETICS_LLM_MODEL`. Configurer les secrets hors du dépôt, ne pas les afficher dans les logs. La disponibilité et les tarifs des modèles doivent être vérifiés au moment des essais, sans considérer les noms du code comme une recommandation actualisée.

Exécution Oracle complète : `python3 scripts/04_chargement_oracle.py`, uniquement sur l’instance prévue après sauvegarde et vérification de l’effet de recréation. Alternative SQL Developer : 00_utilisateur, 01_schema, 02_donnees dans cet ordre avec F5 et le bon conteneur.

## 8. Architecture cible : agent, RAG, interface

Le README principal qualifie la chaîne d’agent au sens large de l’énoncé. Techniquement, le code actuel est un **pipeline de scripts avec appels LLM** : pas de boucle où le modèle choisit des outils, examine les résultats et adapte le plan.

Agent de traitement proposé : une mission limitée à un document ; contexte du catalogue ; outils autorisés `inspect_document`, `extract_text`, `run_local_ocr`, `clean_text`, `split_turns`, enrichissement LLM, `validate_records`. Contrôleur Python validant les appels et arguments, limites d’appels/coût/reprises, journal des observations, validation humaine des cas incertains. Réutiliser les fonctions du script 02 en les adaptant à un traitement par document et aux références. Un agent unique suffit pour commencer ; une architecture multi-agent n’est pas nécessaire.

Le contenu des documents est une donnée, jamais une instruction à suivre. Conserver les sources et des sorties séparées. Les extraits/citations doivent être vérifiables, les champs inconnus rester inconnus. Ne pas confier l’accès libre au terminal ou les opérations Oracle destructives au modèle. Le journal porte sur les actions et résultats observables, pas sur des raisonnements internes.

RAG proposé : passages comprenant plusieurs tours de parole, embeddings, index vectoriel (FAISS envisagé), recherche des extraits pertinents, génération LLM avec références document/réplique/pages si disponibles. Sert aux questions documentaires, pas à garantir l’analyse exhaustive de toutes les tactiques. Une recherche peut manquer un passage. Interface Streamlit envisagée pour consultation et chatbot. Modèle d’embeddings et framework non choisis.

## 9. Livrables et présentations

Dans `documents/` :

- `workflow_v1.md` : Mermaid global, sept lots de travail, outils et livrables ; architecture cible sans mentions d’avancement dans les blocs.
- `workflow_agent_llm.md` : boucle de l’agent, outils, validations, limites et exemple INT012 ; architecture à construire.
- `audit_corpus.md` et `.csv` : audit local reproductible, présence des fichiers et doublons OCR.
- `rapport_etics.tex` et `.pdf` : rapport issu de deux pièces jointes identiques. Page de garde, sommaire, onze sections et neuf tableaux. Compilation Tectonic réussie après normalisation typographique. **Le contenu a été conservé de la source et n’est pas entièrement à jour** : notamment développement LLM présenté comme futur, ancien nombre de tables, affirmations de remplissage Oracle, texte complet dans DOCUMENTS et prudence sur les rôles à corriger. Ne pas l’utiliser comme source de vérité technique.
- `speech_personne3.md` : six diapositives, texte oral simple, environ 5–6 minutes, indications de démonstration et réponses courtes.
- `etics_schema_er.svg` : schéma vectoriel 1600×900, onze tables, PK/FK vérifiées dans le SQL. Liens documentaires tracés ; liens des résultats écrits dans les boîtes pour éviter les croisements. Ce n’est pas un graphe avec toutes les FK tracées.
- `etics_schema_er.md` : légende, nuances sur les FK/cardinalités et cinq phrases pour l’oral.
- `visuels_personne3/DEC001_page1.png`, `INT008_page2.png` : captures réelles obtenues par rendu des PDF, pas des images synthétiques.

Au niveau parent `Projet_Etics_BD_2/` :

| Présentation | Contenu |
|---|---|
| ETICS_presentation_travail_realise.pptx | Original, 14 diapositives, conservé |
| ETICS_presentation_complete_v2.pptx | 19 diapositives : corpus, pipeline, qualité, onze tables, modération, fiches, tactiques, décision, validations, agent/RAG et organisation |
| ETICS_personne3_detaillee.pptx | Six slides détaillées avec captures PDF et exemples |
| ETICS_personne3_design_v3.pptx | Six slides redesignées : bandeau bleu nuit, vert, parcours en six étapes, captures et exemples ; associée au speech |
| ETICS_personne3_redesign_claude.pptx | Fichier supplémentaire présent, provenance/contenu non examinés dans cette session ; conserver et inspecter avant de le modifier |

Les PPTX créés ont été vérifiés au niveau archive ZIP/XML et nombre de slides ; leur rendu complet dans PowerPoint n’a pas été contrôlé visuellement. Vérifier débordements, taille des captures et lisibilité avant projection. Le schéma SVG peut s’insérer comme image vectorielle dans PowerPoint.

Parcours personne 3 : extraire PDF/OCR → nettoyer avant/après → structurer une réplique → attribuer les rôles → contrôler la qualité → expliquer Oracle. Exemple réel INT008 : R00001, DETECTIVE WOODY, « Kouri? », enquêteur ; R00002, KOURI RICHINS, « Yes. », interrogé. Woody : 66 répliques, 1 046 mots, part questions 0,41 ; Richins : 64 répliques, 1 671 mots, part questions 0,09. Les proportions illustrent la méthode mais ne prouvent pas les rôles.

Mermaid dans Notion : bloc code de langage Mermaid ; copier le contenu entre les balises, pas les balises elles-mêmes. Génération FigJam tentée antérieurement mais non aboutie faute de sélection d’équipe/organisation. Aucun lien FigJam de diagramme créé n’est disponible.

## 10. Priorités de continuation

1. Relire l’état Git, les CSV, les sources et ce document. Préserver modifications et livrables existants ; vérifier les dépendances et isoler l’environnement.
2. Examiner INT012 visuellement et choisir l’OCR local. Documenter le résultat, pas seulement le statut d’outil.
3. Examiner DEC010/DEC016 et les documents judiciaires ambigus ; décider d’une politique de doublons et d’extraction des demandes.
4. Contrôler manuellement un échantillon de segmentation et de rôles, couvrant les formats et niveaux de qualité. Préserver contexte et références ; éviter toute régénération aveugle des IDs.
5. Fiabiliser 05/06 avant passage global : validation des champs JSON, gravité, citations, complétude ; reprise atomique ou journal cohérent ; modèle/prompt/empreinte des entrées ; états non analysé/incomplet/inconnu explicites.
6. Tester INT008 avec budget défini. Vérifier les sorties avant chargement ou analyse globale. Harmoniser la politique des rôles entre modération et LLM.
7. Construire un jeu humain contextualisé ; définir tactiques et gravité ; vérifier désaccords ; mesurer précision/rappel/faux positifs/faux négatifs. Réserver un jeu distinct pour l’évaluation finale.
8. Vérifier Oracle et le chargement sur un environnement prévu, sans perdre les données existantes. Ajouter les contrôles croisés document/réplique et longueurs.
9. Actualiser le rapport, les présentations et les schémas selon les résultats réellement obtenus. Ne pas annoncer de taux de toxicité avant validation.
10. Développer l’agent de choix d’outils puis le RAG si retenus par le groupe ; ils ne sont pas requis pour lancer le pipeline existant.

## 11. Ce qui a été testé et ce qui ne l’a pas été

Effectué : inventaire du dépôt et des scripts ; lecture des consignes par extraction texte ; comptage et résumé des CSV ; audit local ; comparaison texte PDF/OCR du doublon ; constat de texte vide pour INT012 ; tests simulés du collecteur (vide, HTML à la place d’un PDF, remplacement atomique) ; validation de syntaxe des scripts touchés ; compilation du rapport ; rendu de deux pages PDF ; vérification structurelle des PPTX.

Non effectué : réexécution complète de l’extraction par l’assistant ; appels API LLM/modération ; OCR local INT012 ; annotation humaine ; connexion et exécution Oracle ; validation des tactiques ou citations ; implémentation d’agent/RAG ; vérification visuelle complète des PPTX. Le téléchargement réel des PDF a été effectué par l’utilisateur, puis leur présence contrôlée.

## 12. Inventaires techniques générés pour la reprise

Les sections ci-dessous recensent les colonnes CSV et SQL, puis les fichiers utiles présents. Elles permettent de retrouver les détails sans inventer un champ. Le SQL reste la référence des types et contraintes.

### Colonnes des CSV de base

- **decisions.csv** (29 lignes) : `doc_id`, `nature`, `issue_requete`, `phrase_conclusion`, `mentionne_miranda`, `mentionne_involontaire`, `mentionne_menaces`, `mentionne_promesses`, `mentionne_tromperie`.
- **documents.csv** (70 lignes) : `doc_id`, `type_document`, `documentcloud_id`, `titre`, `nb_pages`, `source_declaree`, `url_page`, `url_pdf`, `fichier_local`, `date_collecte`, `methode_extraction`, `nb_mots`, `format_transcription`, `nb_locuteurs`, `nb_repliques`, `exploitable`.
- **locuteurs.csv** (123 lignes) : `doc_id`, `locuteur`, `role`, `nb_repliques`, `nb_mots`, `part_questions`.
- **problemes_qualite.csv** (55 lignes) : `probleme_id`, `doc_id`, `probleme`, `detail`.
- **repliques.csv** (17549 lignes) : `replique_id`, `doc_id`, `rang`, `locuteur`, `role`, `texte`, `nb_mots`, `est_question`.

### Catalogue principal

`doc_id`, `type_document`, `documentcloud_id`, `titre`, `nb_pages`, `source_declaree`, `langue`, `date_publication`, `url_page`, `url_pdf`, `fichier_local`, `taille_ko`, `date_collecte`, `statut`.

### Colonnes SQL et déclarations de contraintes

#### DOCUMENTS

```sql
doc_id                VARCHAR2(10)   CONSTRAINT pk_documents PRIMARY KEY,
    type_document         VARCHAR2(20)   NOT NULL CONSTRAINT ck_doc_type CHECK (type_document IN ('interrogatoire', 'decision')),
    documentcloud_id      NUMBER(12),
    titre                 VARCHAR2(300),
    nb_pages              NUMBER(6),
    source_declaree       VARCHAR2(300),
    url_page              VARCHAR2(500),
    url_pdf               VARCHAR2(500),
    fichier_local         VARCHAR2(200),
    date_collecte         DATE,
    methode_extraction    VARCHAR2(60),
    nb_mots               NUMBER(9),
    format_transcription  VARCHAR2(60),
    nb_locuteurs          NUMBER(5),
    nb_repliques          NUMBER(7),
    exploitable           NUMBER(1)      CONSTRAINT ck_doc_exploitable CHECK (exploitable IN (0, 1))
```

#### LOCUTEURS

```sql
doc_id          VARCHAR2(10)  NOT NULL CONSTRAINT fk_loc_doc REFERENCES etics.documents (doc_id),
    locuteur        VARCHAR2(100) NOT NULL,
    role            VARCHAR2(20)  CONSTRAINT ck_loc_role CHECK (role IN ('enqueteur', 'interroge', 'inconnu')),
    nb_repliques    NUMBER(7),
    nb_mots         NUMBER(9),
    part_questions  NUMBER(4, 2),
    CONSTRAINT pk_locuteurs PRIMARY KEY (doc_id, locuteur)
```

#### REPLIQUES

```sql
replique_id   VARCHAR2(20)  CONSTRAINT pk_repliques PRIMARY KEY,
    doc_id        VARCHAR2(10)  NOT NULL CONSTRAINT fk_rep_doc REFERENCES etics.documents (doc_id),
    rang          NUMBER(7),
    locuteur      VARCHAR2(100) NOT NULL,
    role          VARCHAR2(20),
    texte         CLOB          NOT NULL,
    nb_mots       NUMBER(7),
    est_question  NUMBER(1),
    CONSTRAINT fk_rep_loc FOREIGN KEY (doc_id, locuteur) REFERENCES etics.locuteurs (doc_id, locuteur)
```

#### DECISIONS

```sql
doc_id                  VARCHAR2(10) CONSTRAINT pk_decisions PRIMARY KEY
                                         CONSTRAINT fk_dec_doc REFERENCES etics.documents (doc_id),
    nature                  VARCHAR2(40),
    issue_requete           VARCHAR2(40),
    phrase_conclusion       VARCHAR2(400),
    mentionne_miranda       NUMBER(1),
    mentionne_involontaire  NUMBER(1),
    mentionne_menaces       NUMBER(1),
    mentionne_promesses     NUMBER(1),
    mentionne_tromperie     NUMBER(1)
```

#### PROBLEMES_QUALITE

```sql
probleme_id  NUMBER(6)     CONSTRAINT pk_problemes PRIMARY KEY,
    doc_id       VARCHAR2(10)  NOT NULL CONSTRAINT fk_pb_doc REFERENCES etics.documents (doc_id),
    probleme     VARCHAR2(100),
    detail       VARCHAR2(400)
```

#### MODERATION_REPLIQUES

```sql
replique_id                   VARCHAR2(20) CONSTRAINT pk_moderation PRIMARY KEY
                                               CONSTRAINT fk_mod_rep REFERENCES etics.repliques (replique_id),
    doc_id                        VARCHAR2(10) CONSTRAINT fk_mod_doc REFERENCES etics.documents (doc_id),
    role                          VARCHAR2(20),
    flagged                       NUMBER(1),
    score_harassment              NUMBER,
    score_harassment_threatening  NUMBER,
    score_hate                    NUMBER,
    score_hate_threatening        NUMBER,
    score_illicit                 NUMBER,
    score_illicit_violent         NUMBER,
    score_self_harm               NUMBER,
    score_self_harm_intent        NUMBER,
    score_self_harm_instructions  NUMBER,
    score_sexual                  NUMBER,
    score_sexual_minors           NUMBER,
    score_violence                NUMBER,
    score_violence_graphic        NUMBER,
    categorie_max                 VARCHAR2(40),
    score_max                     NUMBER,
    modele                        VARCHAR2(40),
    date_analyse                  VARCHAR2(20)
```

#### TOXICITE_DOCUMENTS

```sql
doc_id                             VARCHAR2(10) CONSTRAINT pk_toxicite PRIMARY KEY
                                                    CONSTRAINT fk_tox_doc REFERENCES etics.documents (doc_id),
    titre                              VARCHAR2(300),
    format_transcription               VARCHAR2(60),
    verdict                            VARCHAR2(10) CONSTRAINT ck_tox_verdict CHECK (verdict IN ('bon', 'mauvais', 'toxique')),
    fiabilite                          VARCHAR2(60),
    nb_repliques_jugees                NUMBER(7),
    nb_signalees                       NUMBER(7),
    nb_score_fort                      NUMBER(7),
    nb_score_moyen                     NUMBER(7),
    taux_score_fort                    NUMBER,
    score_max_enqueteur                NUMBER,
    max_harassment_enqueteur           NUMBER,
    max_harassment_threatening_enqueteur NUMBER,
    max_hate_enqueteur                 NUMBER,
    max_hate_threatening_enqueteur     NUMBER,
    max_violence_enqueteur             NUMBER,
    max_violence_interroge             NUMBER,
    nb_signalees_tout_locuteur         NUMBER(7),
    replique_la_plus_toxique           VARCHAR2(20) CONSTRAINT fk_tox_rep REFERENCES etics.repliques (replique_id),
    modele                             VARCHAR2(40),
    seuils                             VARCHAR2(100)
```

#### FICHES_LLM

```sql
doc_id               VARCHAR2(10)  CONSTRAINT pk_fiches PRIMARY KEY
                                       CONSTRAINT fk_fiche_doc REFERENCES etics.documents (doc_id),
    personne_interrogee  VARCHAR2(200),
    statut_personne      VARCHAR2(20),
    agence               VARCHAR2(200),
    date_interrogatoire  VARCHAR2(20),
    infraction           VARCHAR2(300),
    droits_miranda_lus   VARCHAR2(10),
    avocat_demande       VARCHAR2(10),
    avocat_present       VARCHAR2(10),
    resume               VARCHAR2(2000),
    modele               VARCHAR2(40)
```

#### ROLES_LLM

```sql
doc_id       VARCHAR2(10)  NOT NULL,
    locuteur     VARCHAR2(100) NOT NULL,
    role_regles  VARCHAR2(20),
    role_llm     VARCHAR2(20)  CONSTRAINT ck_role_llm CHECK (role_llm IN ('enqueteur', 'interroge', 'avocat', 'autre')),
    CONSTRAINT pk_roles_llm PRIMARY KEY (doc_id, locuteur),
    CONSTRAINT fk_roles_loc FOREIGN KEY (doc_id, locuteur) REFERENCES etics.locuteurs (doc_id, locuteur)
```

#### TACTIQUES_LLM

```sql
tactique_id    NUMBER GENERATED ALWAYS AS IDENTITY CONSTRAINT pk_tactiques PRIMARY KEY,
    replique_id    VARCHAR2(20)  NOT NULL CONSTRAINT fk_tac_rep REFERENCES etics.repliques (replique_id),
    doc_id         VARCHAR2(10)  NOT NULL CONSTRAINT fk_tac_doc REFERENCES etics.documents (doc_id),
    categorie      VARCHAR2(30)  CONSTRAINT ck_tac_cat CHECK (categorie IN ('menace', 'fausse_promesse',
                   'mensonge_preuves', 'minimisation', 'pression_psychologique', 'humiliation_insulte',
                   'non_respect_droits', 'discrimination')),
    gravite        NUMBER(1)     CONSTRAINT ck_tac_grav CHECK (gravite BETWEEN 1 AND 3),
    justification  VARCHAR2(1000),
    citation       VARCHAR2(1000),
    modele         VARCHAR2(40)
```

#### DECISION_FINALE

```sql
doc_id               VARCHAR2(10)  CONSTRAINT pk_decision_finale PRIMARY KEY
                                       CONSTRAINT fk_dfin_doc REFERENCES etics.documents (doc_id),
    verdict_final        VARCHAR2(10)  CONSTRAINT ck_dfin_verdict CHECK (verdict_final IN ('bon', 'mauvais', 'toxique')),
    verdict_moderation   VARCHAR2(10),
    nb_tactiques         NUMBER(6),
    gravite_max          NUMBER(1),
    nb_tactiques_graves  NUMBER(6),
    tactiques_reperees   VARCHAR2(1000),
    modele_llm           VARCHAR2(40)
```

### Inventaire des fichiers légers

```text
.gitignore
README.md
README2.md
bd/decisions.csv
bd/documents.csv
bd/locuteurs.csv
bd/problemes_qualite.csv
bd/repliques.csv
consignes/2026-09-17-D-Projet_LLM_ETICS (1).pdf
documents/audit_corpus.csv
documents/audit_corpus.md
documents/catalogue_documents.csv
documents/catalogue_documents_MetaDonne.csv
documents/etics_schema_er.md
documents/etics_schema_er.svg
documents/rapport_etics.pdf
documents/rapport_etics.tex
documents/speech_personne3.md
documents/visuels_personne3/DEC001_page1.png
documents/visuels_personne3/INT008_page2.png
documents/workflow_agent_llm.md
documents/workflow_v1.md
oracle/00_utilisateur.sql
oracle/01_schema.sql
oracle/02_donnees.sql
scripts/00_audit_corpus.py
scripts/01_collecte_documents.py
scripts/02_extraction_bd.py
scripts/03_moderation_toxicite.py
scripts/04_chargement_oracle.py
scripts/05_llm_fiches.py
scripts/06_llm_tactiques_decision.py
scripts/llm_commun.py
```

Les 70 PDF et 70 OCR sont volontairement résumés par le catalogue et l’audit plutôt que recopiés ici. Les fichiers `.DS_Store` sont des métadonnées macOS, pas des livrables du projet.
