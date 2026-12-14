# Démo ETICS devant le prof (environ 10 minutes)

## Avant la démo (5 minutes avant)

1. Docker Desktop ouvert, puis dans un terminal : `docker start oracle-tp`
2. Lancer l'application :
   `cd "~/Downloads/EI2D/DBA/ETICS V2/Projet_Etics_BD/Projet_Etics_BD"`
   `source ~/.zshrc; HF_HUB_OFFLINE=1 ~/venvs/etics/bin/streamlit run scripts/app_etics.py` → ouvrir http://localhost:8501
3. Ouvrir à l'avance : la présentation (livrables/ETICS_presentation_finale.pdf), SQL Developer avec
   demo/requetes_demo.sql, Talend avec le job ETICS_10_Principal, et le PDF documents/pdf/interrogatoire/INT010.pdf.
4. Avoir sous la main les 2 PDF de test : PDF_TEST/TEST_toxique.pdf et PDF_TEST/TEST_bon.pdf.

## Déroulé

| # | Étape | Ce qu'on montre | Ce qu'on dit (en une phrase) |
|---|---|---|---|
| 1 | Le problème (1 min) | Diapositive 2 | « On veut savoir si l'enquêteur utilise des méthodes contraires à l'éthique. Exemple : « tu rentres chez toi ce soir si tu avoues » : aucun mot violent, mais c'est une fausse promesse. » |
| 2 | Les données brutes (1 min) | Le PDF INT010 : un scan de 87 pages | « Au départ, ce sont des PDF, souvent scannés : du texte non structuré. On en a 70. » |
| 3 | Les données structurées (2 min) | SQL Developer : requêtes 1, 2 et 3 | « Chaque PDF devient des lignes : un document, des locuteurs avec leur rôle, 30 893 répliques. Ici, les phrases graves de l'enquêteur d'INT010. » |
| 4 | La qualité (1 min) | Talend ETICS_10_Principal (déjà exécuté), puis requête 7 | « Talend contrôle chaque ligne avec 70 règles avant de la charger ; les 46 contrôles SQL donnent 0 erreur. » |
| 5 | Le système en direct (3 min) | Application, onglet « Analyser un dossier » : déposer TEST_toxique.pdf, puis TEST_bon.pdf | « Un PDF que le système n'a jamais vu. En 15 secondes : TOXIQUE, avec les phrases en cause et l'explication. Et Detoxify donne 0,04 : il ne voit rien, car la menace est polie. » |
| 6 | Les résultats du corpus (1 min) | Application, onglet « Registre des affaires », puis requête 5 | « Sur 41 interrogatoires : 26 toxiques, 5 mauvais, 10 bons. Le LLM et Detoxify ne sont pas d'accord sur 14 documents. » |
| 6 bis | Le chatbot (1 min) | Application : cliquer la mascotte de l'inspecteur en bas à droite, puis la piste « Menace de peine de mort » | « C'est le RAG : la question en français retrouve les passages anglais par le sens, et le LLM répond en citant ses sources [P1]. » |
| 7 | Est-ce fiable ? (1 min) | Diapositive 18 (évaluation) | « 2 personnes ont annoté 150 répliques à l'aveugle : accord 93 % (kappa 0,85). Le LLM a raison 70 % du temps, Detoxify 23 % : c'est pour ça que le LLM décide. » |
| 8 | Limites (30 s) | Diapositive 19 | « Le LLM rate des tactiques diffuses, l'OCR n'est pas parfait, et « toxique » n'est pas une décision juridique. » |

## Questions possibles du prof

- Pourquoi un LLM et pas seulement Detoxify ? → Mesuré : 70 % contre 23 % de précision ; Detoxify réagit aux jurons.
- Comment savez-vous que c'est juste ? → Annotation de 150 répliques par 2 personnes, kappa 0,85.
- Où est le RAG ? → le chatbot « Inspecteur ETICS » (mascotte en bas à droite, sur toutes les pages) : 10 853 passages indexés en local, réponses sourcées.
- Où est l'agent ? → analyser_pdf.py : il enchaîne seul les étapes, repose une question au LLM s'il ne trouve pas
  d'enquêteur, change de modèle si le quota est épuisé.
- Où est la qualité des données ? → Dictionnaire (84 + 32 règles), Talend (rejets), 46 contrôles SQL, table PROBLEMES_QUALITE.
- Et si le PDF est un scan ? → OCR local Tesseract (exemple : INT012, 0 mot au départ → 2 454 répliques).

## En cas de panne

- Quota Gemini épuisé pendant la démo : cocher « Analyse rapide sans LLM », ou montrer les résultats déjà calculés
  (resultats/TEST_toxique/rapport.txt).
- Oracle ne répond pas : `docker start oracle-tp`, attendre 1 minute.
