# Présentation Canva ETICS : contenu et thème

Présentation de soutenance, 20 diapositives, format 16:9 (1920 × 1080).
Tous les chiffres viennent de `bd/` et de `annotation/resultats_evaluation.txt` (état du 5 décembre 2026).

---

## 1. Thème

### Couleurs

| Rôle | Couleur | Code |
|---|---|---|
| Fond principal | bleu marine nuit | `#0A1A33` |
| Fond des cartes (variante) | bleu nuit plus clair | `#13284D` |
| Couleur d'action, gravité 3, verdict toxique | rouge sirène | `#DC2626` |
| Bleu police (enquêteur, LLM) | bleu vif | `#1D4ED8` |
| Accent prestige (insigne, chiffres clés) | or | `#C9A227` |
| Ruban de scène de crime | jaune | `#F5C400` + noir `#111111` |
| Verdict mauvais, gravité 2 | orange | `#B45309` |
| Verdict bon | vert | `#15803D` |
| Texte principal | blanc cassé | `#F7F8FA` |
| Texte secondaire | gris bleuté | `#AAB6C8` |

### Polices

- Titres : Oswald (gras, en majuscules), ou Bebas Neue.
- Texte : Inter, ou Open Sans.
- Citations d'interrogatoire : Courier Prime (effet rapport de police tapé à la machine).

### Éléments graphiques

- Un ruban jaune et noir en diagonale (« ZONE D'ENQUÊTE ») en bas de la page de titre et comme séparateur.
- Un petit trait rouge sous chaque titre.
- Les chiffres clés en très grand (100 à 170 px), en or ou en blanc.
- Les citations dans un encadré type « scellé » : fond blanc cassé `#F7F3EA`, bande de couleur à gauche selon la gravité.
- Le verdict sous forme de tampon : texte encadré, légèrement incliné (-7°), rouge, orange ou vert.
- Des photos d'ambiance : salle d'interrogatoire sombre, lampe suspendue, vitre sans tain (banque d'images Canva, sans visage reconnaissable).
- Pas d'emoji.

### Images du projet à importer dans Canva

Dans le dossier `Projet_Etics_BD/Projet_Etics_BD/livrables/figures/` :

| Fichier | Diapositive |
|---|---|
| `chaine.png` | 4 (chaîne de traitement) |
| `verdicts.png` | 14 (résultats) |
| `tactiques.png` | 15 (tactiques) |
| `evaluation.png` | 18 (évaluation) |

Captures d'écran de l'application à faire (http://localhost:8501) pour la diapositive 17 : le dossier INT030 avec le tampon TOXIQUE, la transcription annotée et l'onglet Fiabilité.

---

## 2. Contenu des 20 diapositives

### 1. Titre
- Titre : ETICS
- Sous-titre : Toxicité éthique des interrogatoires de police
- Accroche : Un PDF en entrée, un verdict expliqué en sortie.
- Groupe P02 · Master 2 EID2 · USPN · 2026-2027
- A. Elkhabbaz, H. Bitari, M. Benakka Ouayad, M. Zaid, S. Zeghoud, A. Sindel
- Enseignant : Dr Faouzi Boufarès
- Visuel : photo de salle d'interrogatoire à droite, ruban jaune en bas.

### 2. La question
- Les paroles de l'enquêteur contiennent-elles des menaces, de l'intimidation ou une pression contraire à l'éthique ?
- Objectif 1 : construire une base structurée à partir de PDF bruts.
- Objectif 2 : dire pour chaque interrogatoire s'il est bon, mauvais ou toxique.
- On juge uniquement l'enquêteur, pas la personne interrogée.
- Exemple, dans un encadré : « you're going home tonight » : aucun mot violent, mais une fausse promesse grave.

### 3. Le corpus : 70 documents publics
- Source : API DocumentCloud.
- Grand chiffre : 41 interrogatoires (INT001 à INT041), environ 2 600 pages, en anglais.
- Grand chiffre : 29 décisions de justice sur la recevabilité des aveux.
- 70 PDF collectés, 69 exploitables (DEC016 est un doublon de DEC010).
- Catalogue traçable de 14 champs par document.

### 4. La chaîne de traitement
- Image : `chaine.png`.
- Étapes : Collecte → Extraction → LLM fiches → Detoxify → LLM tactiques → Décision → Talend + Oracle.
- L'agent `analyser_pdf.py` enchaîne tout pour un nouveau PDF.

### 5. Lire les scans avec un OCR local
- Grand chiffre : 26 / 70 documents sont des scans, relus avec Tesseract.
- INT010 : 142 → 968 répliques.
- INT032 : 366 blocs → 2 044 répliques.
- INT012 : 0 mot → 2 454 répliques.
- Les interrogatoires non scannés restent identiques : la correction n'a rien abîmé.

### 6. Répliques et rôles
- 4 formats reconnus : NOM: texte (29), Q/A (5), NOM texte (3), blocs sans locuteur (4).
- Répliques Q/A fusionnées corrigées : 368 → 1.
- Rôles : règles (titre, nom dans le titre, part de questions), puis LLM, puis vérification à la main.
- Règle de l'agent : 94 % d'accord avec les rôles vérifiés (règles seules 77 %, LLM seul 85 %).
- Visuel possible : petit tableau « locuteur / rôle / réplique », avec l'enquêteur en bleu et l'interrogé en gris.

### 7. Les données produites
- Quatre grands chiffres :
  - 30 893 répliques ;
  - 145 locuteurs ;
  - 69 / 70 documents exploitables ;
  - 54 problèmes de qualité tracés.
- Petite ligne : rapport d'avancement, 17 549 répliques → aujourd'hui 30 893.

### 8. Oracle : 13 tables
- 5 tables documentaires : DOCUMENTS, LOCUTEURS, REPLIQUES, DECISIONS, PROBLEMES_QUALITE.
- 6 tables de résultats : MODERATION_REPLIQUES, TOXICITE_DOCUMENTS, FICHES_LLM, ROLES_LLM, TACTIQUES_LLM, DECISION_FINALE.
- 2 tables techniques : METADONNEES, REJETS_CHARGEMENT.
- Clés étrangères et contraintes CHECK ; le schéma évolue par scripts qui ne suppriment rien.

### 9. Talend : contrôler avant de charger
- Quatre cartes :
  - 15 JOBS TALEND ;
  - 70 RÈGLES DE CONTRÔLE ;
  - 46 CONTRÔLES SQL ;
  - 0 VIOLATION.
- Principe : ligne fausse → table REJETS_CHARGEMENT, avec la règle violée.
- Démo des rejets : 70 documents de l'ancien état (chemins Windows) rejetés, rien n'entre dans Oracle.

### 10. LLM : fiches et rôles
- Gemini, gratuit, réponses en JSON, consigne « n'invente rien ».
- 41 fiches ; rôles : 75 % d'accord avec les règles, désaccords vérifiés à la main.
- Vraie fiche d'INT010, en Courier :
  ```
  { "personne": "Richard Glossip", "statut": "suspect",
    "infraction": "meurtre", "avocat_demandé": "non", "agence": "" }
  ```
  (agence vide : le LLM n'invente pas ce qui n'est pas dans le texte)
- Bascule automatique vers un autre modèle si le quota est épuisé.

### 11. Detoxify : la toxicité verbale
- Modèle libre exécuté en local, gratuit, 7 scores par réplique.
- 30 893 répliques notées.
- Sa limite : il voit les mots, pas l'intention (jurons, récits de violence).

### 12. LLM : 8 tactiques contraires à l'éthique
- Huit cartes :
  - Menace ;
  - Fausse promesse ;
  - Bluff sur les preuves ;
  - Minimisation ;
  - Pression psychologique ;
  - Humiliation / insulte ;
  - Non-respect des droits ;
  - Discrimination.
- Fenêtres de 25 répliques, gravité de 1 à 3, citation et justification en français.
- 1 254 fenêtres analysées.

### 13. La règle de décision
- Trois tampons :
  - TOXIQUE (rouge) : au moins une tactique de gravité 3 ;
  - MAUVAIS (orange) : au moins une tactique de gravité 2 ;
  - BON (vert) : aucune tactique de gravité 2 ou 3.
- Le LLM décide, Detoxify reste une alerte.

### 14. Résultats : 26 toxiques, 5 mauvais, 10 bons
- Image : `verdicts.png`.
- Ancienne règle (LLM ou Detoxify) : 34 toxiques, dont 8 dus aux seuls jurons. Ce sont des faux positifs, confirmés par l'annotation.

### 15. 512 tactiques dans 33 interrogatoires
- Image : `tactiques.png`.
- Pression psychologique 170, bluff 129, minimisation 89, fausse promesse 75, menace 21.
- Profil de la méthode Reid : minimiser, présumer la culpabilité, exagérer les preuves.
- Gravité 3 : surtout des fausses promesses (64) et des menaces (21).

### 16. L'agent : un PDF → un verdict
- `analyser_pdf.py` enchaîne : lecture, répliques, rôles, Detoxify, tactiques, verdict, rapport.
- Il s'adapte : s'il ne trouve aucun enquêteur, il repose la question au LLM ; si le quota est épuisé, il passe au modèle suivant ; en cas d'interruption, il reprend.
- Testé :
  - INT039 (scan) : bon, en 14 s ;
  - INT008 : mauvais ;
  - INT010 : toxique, 19 tactiques dont 5 graves.

### 17. Démonstration : l'application
- Captures d'écran de l'application :
  - le tampon TOXIQUE sur le dossier INT030 ;
  - les pièces à conviction ;
  - la transcription annotée.
- Test en direct sur un PDF jamais vu (`PDF_TEST/TEST_toxique.pdf`) : TOXIQUE, alors que Detoxify ne donne que 0,04.
- Phrase à dire : « Un filtre de mots ne voit rien, notre LLM comprend la menace. »

### 18. Le LLM validé par 2 annotateurs
- Image : `evaluation.png`.
- 150 répliques annotées à l'aveugle.
- 93 % d'accord entre les 2 humains (kappa de Cohen 0,85).
- LLM : précision 70 %, rappel 81 % ; 90 % de précision en gravité 3.
- Detoxify : précision 23 %.
- Conclusion, en or : le LLM décide, Detoxify reste une simple alerte.

### 19. Limites
- Le LLM rate des tactiques diffuses : rappel estimé à 42 % sur tout le corpus (estimation incertaine).
- Erreurs et variations du LLM selon le modèle (exemple : INT008).
- OCR imparfait ; 4 interrogatoires sans locuteur identifié.
- Une transcription ne rend ni le ton ni les silences ; « toxique » n'est pas une décision juridique.

### 20. Conclusion
- Grande phrase : la toxicité d'un interrogatoire est rarement verbale.
- Les tactiques graves sont dites poliment : le LLM, qui lit le contexte, est l'outil adapté.
- Réalisé : base Oracle contrôlée, agent PDF → verdict, application, résultats validés par des humains.
- Suite : RAG (recherche sourcée), Power BI et SAS.
- Code : github.com/akka-ben/ETICS

---

## 3. Ce qu'il faut corriger dans la version générée par Canva

| Page | Problème | Correction |
|---|---|---|
| 1 | Pas de noms ni d'enseignant | Ajouter les 3 lignes de la diapositive 1 |
| 2 | Pas d'objectifs ni d'exemple | Ajouter l'exemple « you're going home tonight » |
| 9 | « TYPES, VALEURS NULLES, DOUBLONS, CLÉS » sont génériques | 15 JOBS TALEND · 70 RÈGLES · 46 CONTRÔLES SQL · 0 VIOLATION |
| 10 | Exemple JSON inventé (« confiance 0.91 ») | Mettre la vraie fiche d'INT010 |
| 12 | Tactiques fausses (maximisation, intimidation, tromperie, isolement) | Les 8 vraies tactiques de la diapositive 12 |
| 14, 15, 18 | Graphiques Canva avec des données inconnues | Les remplacer par `verdicts.png`, `tactiques.png` et `evaluation.png` |
| 14, 18 | Pas de chiffres | 26 / 5 / 10 ; kappa 0,85 ; LLM 70 % ; Detoxify 23 % |
| 8 | Noms d'entités inventés | Les vrais noms des 13 tables |
| 19 | Limites générales | Ajouter le rappel de 42 % |
