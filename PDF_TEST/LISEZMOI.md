# PDF de test pour la soutenance

À déposer dans l'application, onglet « Analyser un dossier ».

| PDF | Verdict attendu | À quoi il sert |
|---|---|---|
| TEST_toxique.pdf (fabriqué) | TOXIQUE | Menaces et fausses promesses polies : le LLM les voit, Detoxify non (environ 0,04) |
| TEST_bon.pdf (fabriqué) | BON | Interrogatoire correct : vérifie qu'on ne crie pas au loup |
| Crawford_interrogatoire.pdf | BON (verdict humain) | Vrai interrogatoire, scan pur sans texte : teste l'OCR. Voir verdict_humain_Crawford_Clemons.md |
| Clemons_interrogatoire_1991.pdf | MAUVAIS (verdict humain) | Vrai interrogatoire scanné : le suspect dit d'abord « non » à la renonciation à ses droits. Voir verdict_humain_Crawford_Clemons.md |
| Comey_audition_2018.pdf | BON | Audition au Congrès, pas un interrogatoire de police. Le système a lu à peine 2 % du texte (format « Mr. Nom. » non reconnu). Voir verdict_humain_Comey.md. À ne pas montrer au prof |

Pour un nouveau test : mettre le PDF ici, écrire son propre verdict avant de lancer l'analyse, puis comparer.

Les 3 vrais PDF (Crawford, Clemons, Comey) restent sur l'ordinateur : ils ne sont pas publiés sur GitHub. Leurs liens DocumentCloud sont dans les fichiers verdict_humain_*.md.
