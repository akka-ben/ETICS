# ETICS : démarrer et tester avant la démo

À faire dans l'ordre, 15 minutes avant de passer devant le prof. Chaque étape dit ce qu'on doit voir. Si on le voit, on passe à la suivante.

## Lancement en une commande

Le script `lancer_demo.sh` fait les étapes 1, 2 et 4 tout seul : il vérifie la clé Gemini, ouvre Docker, démarre Oracle et attend qu'il soit prêt, vérifie les fichiers, puis lance l'application et l'ouvre dans le navigateur. Il marche depuis n'importe quel dossier :

```bash
~/Downloads/EI2D/DBA/ETICS\ V2/Projet_Etics_BD/Projet_Etics_BD/lancer_demo.sh --documents
```

`--documents` ouvre aussi la présentation, le PDF INT010 et SQL Developer. `--sans-oracle` lance l'application sans Oracle. Ctrl+C arrête l'application.

Il reste à faire à la main : l'étape 3 (SQL Developer), les tests des étapes 5 et 6, et l'étape 7 (Talend, Power BI).

Le détail de chaque étape, si on préfère tout faire à la main :

Toutes les commandes se tapent dans le Terminal, depuis le dossier du projet :

```bash
cd ~/Downloads/EI2D/DBA/ETICS\ V2/Projet_Etics_BD/Projet_Etics_BD
```

## 1. Vérifier la clé Gemini (10 s)

```bash
source ~/.zshrc; [ -n "$GEMINI_API_KEY" ] && echo "cle OK" || echo "cle ABSENTE"
```

On doit voir : `cle OK`. La clé n'est jamais affichée ni écrite dans le projet.
Sans clé, l'application marche quand même avec « Analyse rapide sans LLM » (voir étape 8).

## 2. Démarrer Oracle (1 min)

1. Ouvrir Docker Desktop et attendre qu'il soit prêt (baleine fixe dans la barre du haut).
2. Lancer la base :

```bash
docker start oracle-tp
```

3. Attendre 1 minute, puis vérifier :

```bash
docker ps --format '{{.Names}} {{.Status}}'
```

On doit voir : `oracle-tp Up ...`.

Ne jamais relancer `oracle/01_schema.sql` : il recrée les tables vides.

## 3. Vérifier la base dans SQL Developer (2 min)

1. Ouvrir SQL Developer, se connecter au schéma ETICS sur FREEPDB1 (taper le mot de passe soi-même).
2. Ouvrir `demo/requetes_demo.sql`.
3. Exécuter la requête 1 (curseur dedans, Cmd+Entrée).

On doit voir : 70 documents, environ 30 893 répliques, 512 tactiques, 41 décisions finales.

4. Exécuter la requête 7 (les 46 contrôles qualité). On doit voir : aucune ligne.

## 4. Lancer l'application (30 s)

```bash
source ~/.zshrc; HF_HUB_OFFLINE=1 ~/venvs/etics/bin/streamlit run scripts/app_etics.py
```

Ouvrir http://localhost:8501 dans le navigateur. Laisser ce Terminal ouvert pendant toute la démo.

L'application lit les fichiers du dossier `bd/` : elle marche même si Oracle est arrêté.

## 5. Tester l'onglet « Analyser un dossier » (1 min)

1. Déposer `PDF_TEST/TEST_toxique.pdf`, puis cliquer « Lancer l'analyse ».
2. On doit voir, en 15 à 30 secondes : verdict TOXIQUE, les phrases en cause, et un score Detoxify très bas (environ 0,04).
3. Recommencer avec `PDF_TEST/TEST_bon.pdf`. On doit voir : verdict BON.

C'est le test le plus important : il vérifie la clé Gemini, l'agent et Detoxify en une fois.

## 6. Tester les 2 autres onglets et le chatbot (1 min)

| Onglet | Ce qu'on fait | Ce qu'on doit voir |
|---|---|---|
| Registre des affaires | Ouvrir l'onglet | 41 interrogatoires : 26 toxiques, 5 mauvais, 10 bons |
| Chatbot (mascotte de l'inspecteur, en bas à droite) | Cliquer la mascotte, puis la piste « Menace de peine de mort » | Une réponse en français avec des sources [P1], [P2] |
| Fiabilité | Ouvrir l'onglet | Accord humain 93 % (kappa 0,85), précision LLM 70 %, Detoxify 23 % |

## 7. Ouvrir le reste à l'avance (2 min)

- La présentation : `livrables/ETICS_presentation_finale.pdf`.
- Talend : le job `ETICS_10_Principal` (déjà exécuté, juste à montrer).
- Power BI : app.powerbi.com > Mon espace de travail > rapport « ETICS Analyse » (4 pages).
- Un PDF brut pour montrer le point de départ : `documents/pdf/interrogatoire/INT010.pdf` (scan de 87 pages).

Ensuite, suivre le déroulé de la démo : [demo/scenario_demo.md](demo/scenario_demo.md).

## 8. En cas de problème

| Problème | Solution |
|---|---|
| `cle ABSENTE` ou quota Gemini épuisé | Cocher « Analyse rapide sans LLM », ou montrer le résultat déjà calculé : `resultats/TEST_toxique/rapport.txt` |
| `Cannot connect to the Docker daemon` | Docker Desktop n'est pas ouvert : l'ouvrir, attendre, refaire l'étape 2 |
| SQL Developer ne se connecte pas | Oracle démarre encore : attendre 1 minute de plus |
| `Address already in use` au lancement de l'application | L'application tourne déjà : ouvrir directement http://localhost:8501 |
| La page de l'application reste blanche | Dans le Terminal, Ctrl+C, puis relancer la commande de l'étape 4 |

Test de secours sans navigateur (analyse d'un PDF dans le Terminal, résultat dans un dossier à part) :

```bash
~/venvs/etics/bin/python scripts/analyser_pdf.py PDF_TEST/TEST_toxique.pdf --sortie /tmp/etics_test
```

## 9. Après la démo

- Dans le Terminal de l'application : Ctrl+C.
- Arrêter Oracle :

```bash
docker stop oracle-tp
```
