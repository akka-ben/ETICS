# Projet ETICS — Groupe P02 (M2 EID2, USPN, 2026-2027)

Contexte pour Claude Code. Ce fichier résume tout ce qui a été décidé avant de commencer la réalisation.

## Façon de travailler (à respecter)

- Répondre en français, simplement, sans gras ni jargon inutile. Expliquer avec un exemple concret.
- On fixe d'abord ce qu'il faut faire, puis on réalise. Ne rien modifier sans accord.
- Donner seulement les étapes à faire quand c'est demandé ("seulement ce qu'il faut faire").
- Avancer étape par étape, dans l'ordre du plan ci-dessous. Ne pas sauter d'étape.
- Ne jamais relancer `01_schema.sql` une fois des résultats d'analyse chargés : il supprime toutes les tables.

## Le sujet (prof : Dr Faouzi Boufarès)

"ETICS : des données non structurées vers les données structurées. Les LLM au service de la toxicité dans les documents."
Deux objectifs : (1) construire une base structurée à partir des documents ; (2) dire si chaque document est toxique.
Le prof attend aussi les notions LLM, Agent, Chatbot, RAG, et une partie exploitation (analyses, visualisations, BI).
Thème qui lui tient à cœur : qualité des données ("Data Errors"), filtres, dictionnaire de données.

Notre cas : interrogatoires de police américains. Question : les paroles des enquêteurs contiennent-elles des menaces,
de l'intimidation ou une pression contraire à l'éthique ? On juge l'enquêteur, pas la personne interrogée.

## Environnement

- Mac M4. Oracle Database Free dans Docker, conteneur `oracle-tp`, port 1521, service `FREEPDB1`.
  Démarrer Docker Desktop puis `docker start oracle-tp`. Un autre conteneur `oracle-talend` (port 1522, arrêté)
  existe aussi : ne pas le confondre avec `oracle-tp`.
  Exécuter un fichier SQL : `docker exec -i oracle-tp sqlplus -S / as sysdba` avec
  `ALTER SESSION SET CONTAINER = FREEPDB1;` en première ligne.
- Schéma `ETICS` (utilisateur `etics`). Connexion SQL Developer `ETICS_sys` (sys, rôle SYSDBA).
- Si ORA-01017 : `docker exec -it oracle-tp sqlplus / as sysdba` puis `ALTER USER ... IDENTIFIED BY ...`.
- Python : environnement `~/venvs/etics` (pandas, PyMuPDF). Lancer les scripts avec `~/venvs/etics/bin/python`
  depuis le dossier `Projet_Etics_BD/Projet_Etics_BD`. Le python3 système n'a pas PyMuPDF.
- OCR local : `ocrmypdf` et `tesseract` installés avec Homebrew (1er déc. 2026).
- Choix du 2 déc. 2026 : solution 100 % gratuite et performante.
  LLM (scripts 05 et 06) : Gemini via `llm_commun.py` (format OpenAI, adresse Gemini). Clé dans GEMINI_API_KEY,
  modèle dans ETICS_LLM_MODEL (lister les modèles : `~/venvs/etics/bin/python scripts/llm_commun.py`),
  pause ETICS_LLM_PAUSE (4 s par défaut), reprise automatique si quota dépassé.
  Clé dans ~/.zshrc (les commandes de Claude doivent faire `source ~/.zshrc`). Modèles testés le 2 déc. 2026 :
  gemini-2.5-flash retiré (404), modèles Pro sans quota gratuit (429), flash 3.5 à 3.8 surchargés (503) ce soir-là,
  flash-lite OK (< 2 s). Essai 05 FAIT avec gemini-3.5-flash-lite sur INT008, INT010, INT017 :
  bd/fiches_llm.csv et bd/roles_llm.csv (3 fiches, 9 locuteurs). Fiches plausibles (Richins, Glossip, Paxton ;
  agence absente pour INT008, conformément à "n'invente rien"). Rôles : accord 78 % (7/9) ; le LLM corrige les
  2 erreurs des règles d'INT010 ("RICHARD EUGENE CLOSSIP" = faute d'OCR de Glossip -> interrogé ;
  "POLICE OFFICER" -> enquêteur). Constat : INT010 a des répliques fusionnées par l'OCR (questions de l'enquêteur
  rangées sous GLOSSIP, part_questions 0,83) : problème d'extraction que le LLM ne corrige pas au niveau des rôles.
  À faire : refaire l'essai avec un modèle flash quand les serveurs répondent, et comparer.
  Prompt 05 corrigé (2 déc. 2026) : champs libres en français avec accents, termes juridiques traduits, noms
  propres gardés, date AAAA-MM-JJ seulement si complète. Essai relancé (v1 gardée dans le scratchpad) :
  infraction d'INT017 traduite ; rôles identiques. Points faibles vus : INT008 "homicide par surdose" (le texte
  parle d'une mort suspecte : interprétation trop forte), INT010 agence "State of Oklahoma" (nom de l'affaire,
  pas l'agence), accents encore irréguliers, "Miranda" répondu "oui" pour INT017 (Canada : droits de la Charte).
  05 sur les 41 interrogatoires FAIT (2 déc. 2026, gemini-3.5-flash-lite) : bd/fiches_llm.csv (41) et
  bd/roles_llm.csv (125). PAS ENCORE CHARGÉS dans Oracle. Statuts : 34 suspects, 5 témoins, 2 victimes.
  Champs vides : agence 12, date 17, infraction 11 ; Miranda oui 18 / non 6 / inconnu 17.
  Erreurs visibles : INT028 personne = "Sunset Bay" (titre du document, pas une personne).
  Rôles : accord règles / LLM 69 % hors INCONNU (80/116) ; INCONNU -> "autre" 7 fois sur 9 (normal : la liste
  du LLM n'a pas "inconnu"). Vérification des 6 plus gros désaccords : LLM juste pour INT015 CK (= Carrie Kain,
  interrogée), INT022 FRASIER et INT021 TROUTNER (enquêteurs) ; règles justes pour INT006 LD (= Lemaricus
  Davidson, interrogé) ; INT028 "A" et INT041 Q/A inexploitables (étiquettes mélangées, OCR illisible ;
  INT041 est une audience, "autre" est défendable). Il reste à vérifier les autres désaccords puis fixer role_final.
  role_final FAIT (3 déc. 2026) : 45 désaccords dans bd/roles_a_verifier.csv (extraits, proposition, justification),
  propositions de Claude validées par l'utilisateur (colonne decision). scripts/05b_role_final.py écrit role_final
  et source_role_final (accord 80 / verification 45) dans bd/roles_llm.csv. Rôles finaux : enquêteur 66,
  interrogé 38, inconnu 11, autre 8 (dont 6 faux locuteurs : en-têtes, bruit d'OCR), avocat 2.
  Propositions = LLM 26 fois, règles 7, aucun des deux 3 (étiquettes mélangées -> inconnu).
  Oracle : colonnes role_final et source_role_final ajoutées à ROLES_LLM (oracle/06_role_final.sql, 01_schema.sql).
  Scripts 03 (verdicts) et 06 (tactiques) utilisent maintenant role_final. Verdicts Detoxify recalculés :
  30 toxiques, 6 mauvais, 5 bons ; 11 interrogatoires sans enquêteur (fiabilité faible).
  Note : la colonne role de bd/moderation_repliques.csv reste le rôle des règles (au moment de l'analyse).
  Talend : jobs ETICS_07_Fiches (règles R_FIC_*) et ETICS_08_Roles (règles R_ROL_*) ajoutés au principal ;
  ETICS_00_Vider vide aussi ROLES_LLM et FICHES_LLM. Test Java : roles 125/125 OK, fiches 40 OK + 1 rejet
  attendu (INT028, date "08-06" hors format, R_FIC_DATE_01 ; même fiche que "Sunset Bay").
  Importé et ETICS_10_Principal EXÉCUTÉ (3 déc. 2026) : Oracle = 70 documents, 125 locuteurs, 22 086 répliques,
  70 métadonnées, 40 fiches, 125 rôles (role_final rempli partout), 1 rejet (INT028 FICHES_LLM R_FIC_DATE_01),
  0 violation des 46 contrôles. Accents bien stockés (AL32UTF8) ; sqlplus dans Docker les affiche sans accent.
  Étape 2 FAITE avec gemini-3.5-flash-lite (à refaire avec un modèle flash si on veut comparer).
  Reste ouvert : fiche INT028 (personne "Sunset Bay", date incomplète) à corriger à la main ou à laisser rejetée.
  Étape 3, essai 06 FAIT (3 déc. 2026, gemini-3.5-flash-lite, INT008/INT010/INT017, 123 fenêtres, 1 erreur 429
  absorbée par la reprise) : bd/tactiques_llm.csv (42), bd/fenetres_llm.csv, bd/decision_finale.csv.
  INT008 : 0 tactique (bon, comme Detoxify). INT010 : 1 fausse promesse g2 ("you're going home tonight").
  INT017 : 41 tactiques (pression 17, minimisation 15, "mensonge_preuves" 7, humiliation 1, non_respect_droits 1 g3).
  Le cas g3 est juste : demande d'avocat, l'enquêteur répond "Guilty people don't need lawyers... innocent people".
  Le LLM voit la vraie technique (Reid : minimisation, présomption de culpabilité) là où Detoxify ne voyait
  que des jurons. Défauts : faux positifs g1 ("Look at me" x4, "Why did you hit him?") ; "mensonge_preuves"
  suppose un mensonge invérifiable ("Dustin, it was recorded") ; accents absents des justifications.
  À faire : corriger le prompt 06 avant l'annotation et le passage complet.
  Prompt 06 corrigé (3 déc. 2026) : liste de ce qui n'est PAS une tactique, "dans le doute ne signale pas",
  accents ; catégorie mensonge_preuves -> affirmation_preuves (CHECK Oracle : oracle/07_categorie_affirmation_preuves.sql).
  Essai v2 (v1 dans le scratchpad essai06_v1) : faux positifs visés supprimés ("Look at me", "Why did you hit him?")
  et le cas g3 "Guilty/innocent people don't need lawyers" est toujours trouvé. MAIS INT017 passe de 41 à 70
  tactiques (26 répliques communes) : affirmation_preuves 7 -> 28, car le LLM signale maintenant toute confrontation
  avec des témoignages ou des preuves (légitime en soi). Gravité instable : la fausse promesse d'INT010 passe de 2 à 3.
  Accents meilleurs mais caractères parfois abîmés ("dìlarations"). Décisions finales inchangées
  (INT008 bon, INT010 et INT017 toxiques).
  Prompt 06 retouché (essai 3, 3 déc. 2026) : affirmation_preuves = bluff/exagération seulement (gravité 2 max,
  aussi forcé dans le code), confronter à un témoignage précis n'est pas une tactique, accusation isolée non plus ;
  gravité 3 définie (menace, promesse de libération/clémence, avocat/silence refusé, discrimination) ; gravité
  bornée 1-3 dans le code. Résultat INT017 : 55 tactiques (essais 1/2/3 : 41/70/55) ; affirmation_preuves 20,
  désormais surtout du vrai bluff ("slam dunk", "I've got binders, I've got doctors", "evidence is overwhelming").
  Gravité 3 stable : les 2 mêmes cas (fausse promesse INT010, "don't need lawyers" INT017). 26 répliques signalées
  par les 3 essais. Reste 1 faux positif absurde ("bells and whistles" classé non_respect_droits g1, justification
  incohérente) : bruit de flash-lite. Prompt jugé assez bon pour passer à l'annotation (essais 1 et 2 dans le scratchpad).
  Modération (script 03) : Detoxify "unbiased" EN LOCAL (PyTorch sur la puce MPS du Mac), remplace omni-moderation
  d'OpenAI. 7 scores 0-1 : toxicity, severe_toxicity, obscene, identity_attack, insult, threat, sexual_explicit.
  Textes longs coupés en morceaux de 1 500 caractères (max des morceaux). Verdict = règle de CLAUDE.md sur les
  répliques d'enquêteurs (max de toxicity, severe_toxicity, identity_attack, insult, threat ; ≥ 0,5 toxique,
  ≥ 0,2 mauvais). Tables MODERATION_REPLIQUES et TOXICITE_DOCUMENTS recréées avec ces colonnes
  (`oracle/05_moderation_detoxify.sql`, refuse si les tables ne sont pas vides ; `01_schema.sql` mis à jour).
  Essai (INT008, INT010, INT017, 3 041 répliques, ~25 répliques/s) : INT008 bon, INT010 et INT017 toxiques.
  Constat : les scores forts viennent surtout de jurons ou de mots repris du suspect ("they're idiots",
  "you're right, pretty stupid") → probables faux positifs. À calibrer à l'étape 3 (catégories, seuils, annotation).
  Corpus complet FAIT (2 déc. 2026, ~14 min) : bd/moderation_repliques.csv (22 086 lignes) et
  bd/toxicite_documents.csv (41 interrogatoires) ; PAS ENCORE CHARGÉS dans Oracle.
  Verdicts avec la règle actuelle : 29 toxiques, 7 mauvais, 5 bons → beaucoup trop de toxiques.
  172 répliques d'enquêteurs ≥ 0,5 sur 9 755, toutes dominées par "toxicity" (jurons, mots repris du suspect).
  Les "menaces" détectées sont des récits ("Shooting at them", "You start punching her in the face").
  Avec seulement insult/threat/identity_attack ≥ 0,5 : 12 documents. Conclusion provisoire : Detoxify = signal
  pour repérer les répliques à examiner, la décision doit venir du LLM (06) et de l'annotation (étape 3).
  Environnement ~/venvs/etics : pandas, PyMuPDF, torch, transformers, detoxify, openai (1,2 Go).
- Aucune clé API trouvée dans le dossier ni dans l'environnement (vérifié le 1er déc. 2026).
- Outils retenus : Python, Oracle, Talend (chargement + contrôles), Power BI (tableau de bord, Windows uniquement),
  SAS (kappa, précision/rappel, chi²). MongoDB optionnel (JSON du LLM). SAP écarté (rien à apporter au corpus).

## Chaîne de traitement (scripts)

| Script | Rôle |
|---|---|
| 00_audit_corpus.py | vérifie les fichiers, repère les doublons |
| 01_collecte_documents.py | API DocumentCloud : PDF + OCR + catalogue |
| 02_extraction_bd.py | lecture, nettoyage, découpage en répliques, rôles → CSV dans `bd/` |
| 03 (modération) | 13 scores 0-1 par réplique d'enquêteur |
| 04_chargement_oracle.py | CSV → INSERT SQL (sera remplacé par Talend) |
| 05_llm_fiches.py | LLM : fiche par interrogatoire + rôles proposés |
| 06_llm_tactiques_decision.py | LLM : tactiques par fenêtres de 25 répliques, gravité 1-3 |
| 05b / 05c | rôle final ; 05c = propositions de l'agent pour les nouveaux désaccords |
| 07_echantillon_annotation.py | tirage des 150 répliques à annoter ; --evaluer = kappa, précision, rappel |
| ocr_local.py | OCR tesseract des PDF scannés → documents/ocr_local/ |
| analyser_pdf.py | LE SYSTÈME : 1 PDF → verdict bon / mauvais / toxique (étape 4) |
| reprise_llm.sh | relance 05 → 05c → 05b → 03 verdicts → 06 |
| 08_rag_index.py / rag.py | RAG : index local des passages, questions en français avec sources |
| app_etics.py | application web Streamlit (démo) |

## Données

70 PDF : 41 interrogatoires (INT001-INT041) + 29 décisions/requêtes judiciaires (DEC001-DEC029).

État actuel de `bd/` (3 déc. 2026, OCR local) : 25 interrogatoires scannés relus avec tesseract (scripts/ocr_local.py →
documents/ocr_local/, utilisé en priorité par 02) + format de dernier recours « NOM texte (sans deux-points) ».
145 locuteurs, 30 893 répliques, 54 problèmes ; blocs sans locuteur : 4 (INT026, INT027, INT031, INT035) au lieu de 10.
Ex. INT010 142 → 968 répliques, INT032 366 blocs → 2 044 répliques à 5 locuteurs. Les 16 autres interrogatoires sont
identiques. Sauvegarde de l'état précédent : `bd_avant_ocr_local/`. Résultats LLM et Detoxify des 25 documents
purgés puis refaits : Detoxify fait ; 05 / 05c / 05b / 06 à reprendre avec `zsh scripts/reprise_llm.sh`
(quota gemini-3.5-flash-lite épuisé le 3 déc. au soir). Oracle à recharger ensuite (Talend ETICS_10_Principal).

État précédent (02 corrigé relancé le 1er déc. 2026) :
69 exploitables (DEC016 exclu comme doublon de DEC010). 41 interrogatoires avec répliques (INT012 inclus).
125 locuteurs, 22 086 répliques, 28 décisions, 53 problèmes.
Issues : 14 rejetées, 5 partielles, 3 reportées, 1 accordée (DEC014), 5 requêtes sans objet, 0 indéterminée.
Formats : NOM: texte 25, Q/A 6, nom seul 1, blocs sans locuteur 9.

État avant corrections, sauvegardé dans `bd_avant/` (CSV du 3 oct.) :
69 exploitables (INT012 : 0 mot). 123 locuteurs, 17 549 répliques (40 interrogatoires), 29 décisions, 55 problèmes.
`oracle/02_donnees.sql` contient encore cet état « avant » : il n'a pas été régénéré.

13 tables depuis l'étape 1.4 (+ METADONNEES et REJETS_CHARGEMENT, vides). Au départ, 11 tables : 5 documentaires (DOCUMENTS, LOCUTEURS, REPLIQUES, DECISIONS, PROBLEMES_QUALITE)
+ 6 de résultats, vides (MODERATION_REPLIQUES, TOXICITE_DOCUMENTS, FICHES_LLM, ROLES_LLM, TACTIQUES_LLM, DECISION_FINALE).
Dictionnaire : 84 règles, 38 (S) garanties par le schéma, 46 (C) à contrôler.

Les décisions (DEC) : un juge dit si des aveux ont été obtenus correctement ("motion to suppress" accordée ou refusée).
Elles servent de référence juridique. Limite : elles ne portent pas sur les mêmes affaires que nos interrogatoires.

## Problèmes connus

- Répliques Q/A fusionnées (INT001…) : un seul format d'étiquette par document, numéros de ligne abîmés par l'OCR,
  "Q:" lu "QI"/"QL". CORRIGÉ dans 02 : 368 répliques fusionnées avant, 1 seule après (INT005).
  Restent douteux (alternance Q/A) : INT001 (39 % de tours consécutifs du même locuteur, OCR très bruité),
  INT041 (61 %), INT028 (un seul locuteur "A", aucun "Q" reconnu).
- Chemins Windows dans DOCUMENTS.fichier_local : CORRIGÉ (le catalogue actuel a des `/`, 02 relancé).
- Doublons : DEC010 = DEC016 (100 %). CORRIGÉ : DEC016 marqué doublon, exploitable = 0.
  DEC004/DEC011/DEC015 : 30 à 42 % de texte commun seulement, ce ne sont pas des doublons (ordonnances distinctes).
- Issues des décisions : CORRIGÉ (voir Décisions prises). DEC021 reste "rejetée" alors que c'est un arrêt d'appel
  qui juge les aveux involontaires : à discuter.
- INT012 : CORRIGÉ par OCR local (tesseract, voir 1.2). Erreur d'origine conservée : réplique 6 "My name is Jason"
  attribuée à Nick dans la transcription elle-même.
- catalogue_MetaDonne.csv (séparateur ;, dates JJ/MM/AAAA, chemins Windows) pas encore intégré. Il a les mêmes
  14 colonnes et 70 lignes que catalogue_documents.csv : aucune information nouvelle, seulement un autre format.
- 10 interrogatoires sur 41 sans enquêteur identifié (INT023, 026, 027, 028, 031, 032, 035, 036, 039, 040) ;
  locuteurs abrégés (RW, SAT). "UNIDENTIFIED MALE VOICE" (INT012) classé enquêteur : à vérifier.
- MENTIONNE_MIRANDA vaut 1 presque partout : indicateur peu discriminant.
- Nouvelle valeur de METHODE_EXTRACTION à ajouter au dictionnaire (R_DOC_METHODEEXTRACTION_02) :
  "OCR local tesseract (PDF scanne)".
- Règle de toxicité : CLAUDE.md dit "modération ≥ 0,5" ; le script 03 exige "signalée ET ≥ 0,5, ou plus de 2 %".
  À harmoniser avant l'étape 3.

## Décisions prises

- Doublons : garder le premier, marquer l'autre exploitable = 0 + ligne "doublon" dans PROBLEMES_QUALITE. Ne pas supprimer.
- Issue des décisions : lire d'abord le titre ("ORDER DENYING MOTION TO SUPPRESS…"), le texte seulement si le titre ne dit rien.
  Codé dans 02 : le "titre" est l'en-tête écrit dans le PDF (celui du catalogue est générique). Seules les demandes
  qui parlent de SUPPRESS comptent ; verbes différents = partielle. phrase_conclusion commence par "en-tete :",
  "texte :" ou "correction manuelle :".
- Corrections manuelles (liste CORRECTIONS_ISSUE dans 02) : DEC007 et DEC023 = partielle.
- INT012 : OCR refait en local avec tesseract `--psm 6` (ligne par ligne, car ocrmypdf séparait les colonnes
  nom / texte). Nettoyage léger : parasites après le numéro de ligne, "|" isolé = "I", orthographes du nom
  du détective unifiées en "Morawcznski" (vérifié sur le scan). Liste OCR_LOCAL dans 02.
- Talend remplace le script 04 : CSV → contrôles → Oracle ; rejets → nouvelle table REJETS_CHARGEMENT
  (doc_id, table_cible, regle, valeur_rejetee, date_rejet).
- Nouvelles valeurs de PROBLEMES_QUALITE à ajouter au dictionnaire (R_PBQ_PROBLEME_01) :
  "repliques fusionnees", "alternance Q/A douteuse", "doublon".
- Rôles : comparer règles vs LLM, vérifier les désaccords à la main (triés par nb de répliques), puis role_final.

## Plan (dans l'ordre) et état

Étape 1 — Qualité des données
- 1.1 Corriger 02 : découpage Q/A [FAIT], doublons [FAIT], issue des décisions [FAIT, 1er déc. 2026]
  Le script corrigé est `scripts/02_extraction_bd.py` ; l'ancienne version est `scripts/02_extraction_bd_ancien.py`.
- 1.2 OCR d'INT012 [FAIT, 1er déc. 2026] : tesseract `--psm 6` (ocrmypdf seul mélangeait les colonnes).
  Résultat : 2 454 répliques, 4 locuteurs, 7 % de tours consécutifs. Fichier : `documents/ocr_documentcloud/INT012.txt`.
- 1.3 Sauvegarder `bd/` en `bd_avant/`, relancer 02, comparer avant/après [FAIT, 1er déc. 2026]
  Ont bougé : Q/A (INT001, 014, 016, 028, 038, 041), INT012, DEC016, issues des décisions, chemins et date de collecte
  (venant du catalogue actuel). Les 33 autres interrogatoires sont identiques (à 3 espaces doubles près).
- 1.4 Préparer Oracle : table REJETS_CHARGEMENT, métadonnées (colonnes ou table METADONNEES selon le fichier)
  [FAIT, 2 déc. 2026] `oracle/03_preparation_talend.sql` (relançable, ne supprime rien), exécuté dans oracle-tp.
  Les deux tables sont aussi ajoutées à `01_schema.sql` (création et liste de suppression).
  METADONNEES (doc_id PK/FK, langue, date_publication, taille_ko, statut_collecte, source_fichier, date_chargement) :
  les 4 colonnes du catalogue absentes de DOCUMENTS. Elle se remplit depuis catalogue_documents.csv
  (catalogue_MetaDonne.csv n'apporte rien de plus).
  REJETS_CHARGEMENT (rejet_id identité, doc_id sans clé étrangère, table_cible avec CHECK, regle, valeur_rejetee,
  date_rejet = SYSDATE par défaut).
  La base contient toujours les données « avant » (17 549 répliques, chemins Windows) : rechargement à l'étape 1.5.
- 1.5 Jobs Talend : vider (enfants puis parents), DOCUMENTS, LOCUTEURS, REPLIQUES, DECISIONS, catalogue, job principal (tRunJob)
  [À FAIRE] Choix : jobs construits par Claude en pilotant Talend à l'écran (Computer use), chargement dans oracle-tp.
  Talend Open Studio 8.0.1 : `~/Downloads/EI2D/2026-Talend-PB-M2/TOS_DI-20211109_1610-V8.0.1`, lancé par
  `~/Desktop/Lancer-Talend.command`. Espace de travail DANS l'application :
  `TOS_DI-macosx-cocoa-aarch64.app/Contents/MacOS/workspace`, projet `LOCAL_PROJECT` (jobs du cours, Etape1 à 4).
  Le job du cours `Etape2_ManipulationBDD/LectureEcritureBDD` sert de modèle Oracle (tOracleInput/Output), mais il
  pointe sur oracle-talend (port 1522, schéma TALEND_TP). Pour ETICS : localhost, port 1521, service FREEPDB1,
  schéma ETICS. L'utilisateur etics n'a pas de mot de passe (NO AUTHENTICATION) : l'utilisateur doit en définir un
  ou fournir la connexion SYSTEM lui-même ; Claude ne tape pas de mot de passe.
  Ne jamais écrire dans l'espace de travail pendant que Talend est ouvert.
  Méthode retenue (2 déc. 2026) : Computer use indisponible, donc jobs générés en fichiers par
  `scripts/talend_generer_jobs.py` (structure copiée des jobs du cours Process_jointure et LectureEcritureBDD),
  puis importés dans Talend (clic droit Job Designs > Importer des éléments > dossier `talend/import`
  ou archive `talend/ETICS_jobs_talend.zip`). Contexte commun : dossier_bd, ora_host, ora_port, ora_service,
  ora_schema, ora_user (etics), ora_password (vide, à saisir dans Talend).
  Premier job : ETICS_01_Documents (documents.csv -> tMap avec 16 règles C de l'annexe A.1 -> DOCUMENTS en
  insert-or-update, rejets -> REJETS_CHARGEMENT). Expressions Java testées : 70/70 OK sur bd/,
  70/70 rejetées (R_DOC_FICHIERLOCAL_02) sur bd_avant/. Import dans Talend : OK (2 déc. 2026).
  Une seule connexion par job : tOracleConnection `tDBConnection_1` (auto commit, comme le job du cours
  LectureMetadonneesFichiers), reliée en OnSubjobOk ; les tOracleOutput utilisent "Use an existing connection".
  Mot de passe donné à l'utilisateur etics par l'utilisateur (2 déc. 2026) : compte OPEN, authentification PASSWORD.
  Dans l'onglet Contexts, ora_password se tape sans guillemets, case Prompt décochée.
  Types Oracle du schéma Talend : id_Integer = INT (pas NUMBER), id_Long = NUMBER, id_Date = DATE, id_String = VARCHAR2.
  ETICS_01_Documents EXÉCUTÉ (2 déc. 2026, exit 0) : DOCUMENTS = nouvel état (70 lignes, chemins "/",
  DEC016 exploitable 0, INT012 2 454 répliques, 69 exploitables), 0 rejet.
  ATTENTION : LOCUTEURS, REPLIQUES, DECISIONS, PROBLEMES_QUALITE contiennent encore l'état « avant »
  jusqu'au passage des autres jobs.
  Tous les jobs générés (2 déc. 2026, dossier ETICS) : 00_Vider (tOracleRow, bloc PL/SQL DELETE enfants puis
  parents : REJETS_CHARGEMENT, METADONNEES, PROBLEMES_QUALITE, DECISIONS, REPLIQUES, LOCUTEURS, DOCUMENTS),
  01_Documents, 02_Locuteurs, 03_Repliques (texte en CLOB), 04_Decisions, 05_Problemes, 06_Metadonnees
  (depuis documents/catalogue_documents.csv, règles R_MET_* à ajouter au dictionnaire), 10_Principal
  (tRunJob en chaîne, contexte entier transmis : saisir ora_password dans le job principal seulement).
  Identifiants des jobs stables (hash du nom) : le tRunJob retrouve ses enfants. Expressions Java testées
  sur tous les CSV : 0 rejet. Ordre de suppression testé dans Oracle (puis ROLLBACK).
  ETICS_10_Principal EXÉCUTÉ (2 déc. 2026, exit 0) : base Oracle = état corrigé de bd/. Vérifié : 70 documents
  (69 exploitables), 125 locuteurs, 22 086 répliques (41 interrogatoires, texte CLOB jusqu'à 41 700 caractères,
  7 276 questions), 28 décisions (DEC023 partielle), 53 problèmes, 70 métadonnées, 0 rejet ;
  DOCUMENTS.nb_repliques cohérent avec REPLIQUES pour tous les interrogatoires. Étape 1.5 FAITE.
  Ajouts « techniques des TP » (2 déc. 2026, importés ; démo EXÉCUTÉE : 70 rejets R_DOC_FICHIERLOCAL_02,
  fichier talend/demo_rejets_documents.csv de 70 lignes + en-tête, Oracle inchangé) :
  - Métadonnées du référentiel (cours 05) : Metadata > File delimited > ETICS, un schéma par CSV
    (csv_documents, csv_locuteurs, csv_repliques, csv_decisions, csv_problemes_qualite, csv_catalogue_documents).
    Les jobs reprennent le schéma du référentiel ; le chemin du fichier reste dans le contexte (dossier_bd).
  - ETICS_20_Demo_Rejets : contrôles de DOCUMENTS appliqués à bd_avant/ (chemins Windows) ; valides et rejets
    affichés dans la console (tLogRow), rejets écrits dans talend/demo_rejets_documents.csv ; rien dans Oracle.
    Attendu : 70 rejets R_DOC_FICHIERLOCAL_02.
  Non fait (pas de modèle dans le projet, à créer à la main si besoin) : connexion Oracle en métadonnée,
  groupe de contextes du référentiel, tStatCatcher/tLogCatcher.
  Choix : R_DEC_PHRASECONCLUSION_02 ne s'applique pas aux requêtes "sans objet" (pas de phrase).
  Liste R_PBQ_PROBLEME_01 élargie aux 3 nouvelles valeurs (doublon, repliques fusionnees, alternance Q/A douteuse).
- 1.6 Fichier SQL des 46 contrôles (C) : chaque requête doit renvoyer 0 ligne
  [FAIT, 2 déc. 2026] `oracle/04_controles_qualite.sql` : crée la vue ETICS.V_CONTROLES_QUALITE (une ligne par
  violation : regle, table_cible, doc_id, cle, valeur ; lecture seule sur les tables), puis bilan des 46 règles
  et détail. Résultat sur la base rechargée : 0 violation pour les 46 règles.
  Test de détection (erreurs volontaires puis ROLLBACK) : 9 règles différentes déclenchées comme prévu.
  Interprétations à reporter dans le dictionnaire : 4 méthodes d'extraction, 9 valeurs de problème,
  PHRASECONCLUSION_02 hors requêtes « sans objet », NBMOTS_02 = mots séparés par des espaces (Unicode compris).
- 1.7 Chaque erreur : corriger et recharger, ou enregistrer dans PROBLEMES_QUALITE

Étape 2 — Extraction par le LLM (Gemini) : préparer (clé, prompt JSON, ne pas inventer) → essai INT008/INT010/INT017
→ 40 interrogatoires (fiches_llm.csv, roles_llm.csv) → Talend → comparer les rôles en SQL → vérifier les désaccords
→ choisir la source des rôles (role_final).

Étape 3 — Verdict de toxicité : essai 03 + 06 sur 3 docs → 150 répliques d'enquêteurs au hasard → annotation par 2 membres
→ kappa, précision, rappel → ajuster prompt/grille/seuils → 40 interrogatoires → règle bon/mauvais/toxique + fiabilité → Talend.
État au 3 déc. 2026 (soir) : 06 relancé sur tout le corpus (gemini-3.5-flash-lite, reprise auto ; ~700 fenêtres,
quota gratuit ≈ 200-250 appels/jour → peut demander 3 jours). Script 07_echantillon_annotation.py prêt et testé :
tirage 50 LLM / 50 Detoxify ≥ 0,2 / 50 aucun (fenêtres analysées seulement, 4 max par doc, graine 2026) →
annotation/echantillon_annotation.csv (aveugle, « ; ») + cle_echantillon.csv ; --evaluer = kappa, précision, rappel.
Règle : TOXIQUE = tactique gravité 3 ou modération ≥ 0,5 ; MAUVAIS = gravité 2 ou modération ≥ 0,2 ; sinon BON.
Grille de 8 tactiques : menace, fausse promesse, mensonge sur les preuves, minimisation, pression psychologique,
humiliation/insulte, non-respect des droits, discrimination.

Étape 4 — Agent : script principal qui enchaîne tout + relances quand un champ manque.
  FAIT le 3 déc. 2026 : scripts/analyser_pdf.py = LE système du projet (1 PDF → verdict). Enchaîne : lecture
  (OCR tesseract si scan) → règles du 02 → fiche + rôles LLM (prompt 05) → Detoxify (03) → tactiques LLM (prompt 06)
  → verdict (même règle que decision_finale). Rôle retenu par l'agent : accord → ce rôle ; règles enquêteur + LLM
  autre/avocat → enquêteur ; sinon LLM (94 % d'accord avec les 125 rôles vérifiés ; règles 77 %, LLM 85 %).
  Agent : 2e question au LLM si aucun enquêteur ; sinon juge tout, fiabilité faible. Modèle par défaut
  gemini-3.1-flash-lite (quota séparé du corpus) ; --sans-llm = règles + Detoxify. Sorties : resultats/<pdf>/
  (rapport.txt, verdict.json, fiche.json, repliques.csv, tactiques.csv, fenetres.jsonl pour la reprise).
  Tests : INT008 → mauvais (2 bluffs gravité 2 ; le corpus avec 3.5-flash-lite disait bon : variabilité du LLM,
  à trancher par l'annotation) ; INT039 (scan, « blocs » dans le corpus) → l'OCR local retrouve MAHONEY/RAY, bon.
Changement de méthode (3 déc. 2026 au soir, demandé pour finir le projet le jour même) : plusieurs modèles gratuits
au lieu d'un seul. llm_commun.py lit ETICS_LLM_MODELS="m1,m2,..." et passe au suivant après 2 erreurs 429 de suite ;
la colonne modele de chaque tactique / fiche garde le modèle réel. Modèles qui répondaient : gemini-3.1-flash-lite,
gemini-3.1-flash-lite-preview, gemini-3-flash-preview, gemma-4-26b-a4b-it (écrit <thought> avant le JSON : lire_json
l'enlève). 06 lancé en 3 processus parallèles (--docs par groupes). Corpus final = mélange de modèles (à dire dans le rapport).

RÉSULTATS DU CORPUS COMPLETS (4 déc. 2026, 11 h) : 06 fini sur les 41 interrogatoires (1 254 fenêtres, 512 tactiques :
pression_psychologique 170, affirmation_preuves 129, minimisation 89, fausse_promesse 75, menace 21, humiliation 12,
non_respect_droits 12, discrimination 4 ; gravité 2 : 341, 3 : 100, 1 : 71). Modèles : 3.1-flash-lite-preview 208,
3.5-flash-lite 187, 3.1-flash-lite 107, gemma-4 7, 3-flash-preview 3.
Décision finale : toxique 34, mauvais 3, bon 4. LLM seul (gravité) : toxique 26, mauvais 5, bon 10.
8 « toxique » viennent de Detoxify seul (INT013, 015, 024, 027, 031, 033, 035, 037) : faux positifs probables, à
trancher avec l'annotation (piste : verdict = LLM, Detoxify en signal d'alerte seulement).
Annotation : annotation/echantillon_annotation.csv tiré (150 répliques, 28 interrogatoires, 50/50/50) + cle_echantillon.csv.
Talend : 4 jobs ajoutés (ETICS_09_Moderation, 11_Toxicite, 12_Tactiques, 13_Decision_finale, règles R_MOD/R_TOX/R_TAC/R_DFI),
VIDER commence par les tables de résultats, FORMATS + « NOM texte (sans deux-points) ». oracle/08_resultats_talend.sql
exécuté (decision_finale.modele_llm 300, tactiques_llm.modele 60). Tous les CSV passent les contrôles (vérifié en Python).
À faire par l'utilisateur : réimporter talend/ETICS_jobs_talend.zip, lancer ETICS_10_Principal, puis 04_controles_qualite.sql.

Étape 6 FAITE en version démo (3 déc. 2026) : scripts/app_etics.py (Streamlit 1.68), onglet « Analyser un PDF »
(dépôt ou PDF du corpus → analyser_pdf.analyser(), verdict coloré, phrases en cause, rôles, Detoxify, téléchargements)
et onglet « Résultats du corpus » (decision_finale.csv + tactiques). Lancement : source ~/.zshrc;
~/venvs/etics/bin/streamlit run scripts/app_etics.py → http://localhost:8501. Testé : INT039 bon, INT010 toxique (53 s).
Le RAG (étape 5) reste à faire ; il pourra devenir un 3e onglet.

Étape 5 — RAG : embeddings des répliques (Oracle VECTOR ou local), recherche, test sur 10 questions. (version légère possible)
Étape 6 — Chatbot Streamlit : RAG + SQL, 5 questions de démo. (version légère possible)
Étape 7 — Exploitation : Power BI, SAS, conclusions chiffrées.
Étape 8 — Rapport final, présentation corrigée, démo de bout en bout.

## Annotation et règle finale (FAIT, 5 déc. 2026)

150 répliques annotées par 2 personnes (annotation/echantillon_annotation_A1.csv et _A2.csv, fusionnés dans
echantillon_annotation_rempli.csv par `07 --fusion A1 A2 --evaluer`). Accord 93 %, kappa 0,85 (catégorie 0,68).
Référence = les deux disent oui (43). LLM : précision 0,70, rappel 0,81 (gravité 3 : précision 0,90 ; 2 : 0,69 ; 1 : 0,50).
Detoxify : précision 0,23, rappel 0,33. Rappel du LLM pondéré sur le corpus ≈ 0,42 (2/50 tactiques dans « aucun », très
incertain). Détail : annotation/resultats_evaluation.txt, désaccords : annotation/desaccords.csv.
RÈGLE FINALE : verdict = LLM seul (gravité 3 toxique, 2 mauvais, sinon bon) ; Detoxify = alerte (verdict_moderation).
Appliquée dans 06 (decision), analyser_pdf.verdict, app_etics, Talend R_DFI_VERDICT_02 (zip régénéré, à réimporter).
Corpus : toxique 26, mauvais 5, bon 10. Ancienne décision (LLM ou Detoxify) : annotation/decision_finale_regle_v1.csv.

## Application refaite (5 déc. 2026)

scripts/app_etics.py + scripts/app_style.py (CSS, illustrations SVG originales : insigne, gyrophare animé, salle
d'interrogatoire, ruban de scène, dossiers) + .streamlit/config.toml (thème bleu police). Aucun emoji. 3 onglets :
Analyser un dossier (dépôt / corpus / « Analyses déjà faites » = ouverture instantanée depuis resultats/, tampon de
verdict, scellés filtrables, transcription annotée en bulles avec recherche, courbe de tension Detoxify vs LLM, fiche et
rôles), Registre des affaires (graphiques Altair cliquables, nuage LLM vs Detoxify, dossier détaillé depuis bd/),
Fiabilité (annotation). Démo : demo/scenario_demo.md, demo/requetes_demo.sql, PDF_TEST/TEST_toxique.pdf et TEST_bon.pdf.

## RAG et chatbot (FAIT, 8 déc. 2026)

Étapes 5 et 6. Embeddings EN LOCAL : modèle intfloat/multilingual-e5-small (sentence-transformers, ~470 Mo dans
~/.cache/huggingface, téléchargé le 8 déc. avec accord ; lancer avec HF_HUB_OFFLINE=1). Gemini embeddings écartés :
quota gratuit 100/min et ~1 000/jour. scripts/08_rag_index.py -> rag/passages.csv + rag/embeddings.npy (float16) :
10 853 passages = 10 272 extraits (6 répliques, pas de 3, avec titre du document), 512 tactiques, 41 fiches, 28 décisions
(~3 min). scripts/rag.py : recherche cosinus (2 passages max par document ; si la question nomme une personne interrogée,
recherche limitée à ses documents) puis réponse du LLM en JSON, en français, citant [P1].. ; --test = 10 questions ->
rag/test_10_questions.md (passage attendu retrouvé 10/10). Limite : 8 passages, donc pas fait pour compter ou lister
tout le corpus (utiliser SQL / Registre). App : chatbot flottant « Inspecteur ETICS » (14 déc. 2026, mascotte pixel art scripts/mascotte.py en bas à droite,
remplace l'ancien 4e onglet « Interroger le corpus » ; chat, pistes de démo, filtre par
document, sources en scellés). llm_commun : un 503 (modèle surchargé) fait aussi changer de modèle ; l'app met
gemini-3-flash-preview en premier (ETICS_LLM_MODELS par défaut).

## Power BI (préparé, 8 déc. 2026)

Étape 7, Power BI seulement (pas de SAS, demandé par l'utilisateur). Power BI Desktop = Windows : à faire par un membre du
groupe (ou Power BI Service web). Dossier powerbi/ : ETICS_PowerBI.xlsx (8 tableaux Excel nommés T_* : Interrogatoires 41,
Tactiques 512, Categories 8, Repliques_role, Qualite 54, Decisions 28, Annotation 150, Evaluation), ETICS_theme.json,
guide_powerbi.md (import, relations en étoile sur doc_id, mesures DAX, 4 pages, conclusions chiffrées), maquette_powerbi.png
(page 1). Régénérer : powerbi/preparer_powerbi.py puis maquette_powerbi.py. Conclusions : 75 % des suspects toxiques contre
1 témoin sur 6 ; tactiques 96 → 179 du 1er au 4e quart (menaces à 82 % de l'interrogatoire) ; densité 2,14 / 0,81 / 0
pour 100 répliques d'enquêteur (toxique / mauvais / bon) ; 5 documents = 55 % des tactiques ; part de gravité 3 de 13 % à 27 %
selon le modèle (biais).

## Rapport et présentation finaux (FAIT, 5 déc. 2026)

livrables/Rapport_final_ETICS.docx (+ .pdf, 14 pages) et livrables/ETICS_presentation_finale.pptx (+ .pdf, 20 diapositives,
mise en page de ETICS_presentation_complete_v2.pptx). Générés par livrables/rapport_final.py et presentation_finale.py
(chiffres relus dans bd/, figures par livrables/figures.py) : relancer ces scripts après l'annotation pour mettre à jour.
Les anciens fichiers (BD_ETICS.pdf, Rapport_projet_ETICS.docx, présentations d'octobre) ne sont pas modifiés.

## Corrections relevées dans les anciens documents (toutes reprises dans les versions finales)

- "17 549 répliques réparties sur 69 documents" → chiffres à jour : 22 086 répliques dans 41 interrogatoires,
  125 locuteurs, 53 problèmes, 28 décisions (DEC016 doublon), 10 interrogatoires sans enquêteur.
- Contradiction 3.4 / section 6 sur les interrogatoires sans enquêteur.
- Slide 19 "à développer" alors que les scripts sont écrits ; gravité 0-3 (slide) vs 1-3 (rapport) ; 5 vs 8 tactiques.
- Slides 14-15 "70 PDF exploités" → 70 collectés, 69 exploitables. Slide 18 "100 à 200" vs 150.
- Coquilles : "Goupe P02", "I10 documents", ELKHABAZ/Elkhabbaz ; numérotation des sections ; tableaux 2 et 4 du rapport.
