# Analyse Power BI du projet ETICS

Objectif : un rapport Power BI de 4 pages qui répond à la question « où, quand et sur qui les enquêteurs utilisent-ils des
méthodes contraires à l'éthique, et peut-on se fier au système qui les détecte ? ».

Fichiers du dossier `powerbi/` :

| Fichier | Rôle |
|---|---|
| `ETICS_PowerBI.xlsx` | les données : 8 tables prêtes à importer |
| `ETICS_theme.json` | le thème aux couleurs du projet (bleu marine, rouge, or) |
| `maquette_powerbi.png` | l'aperçu de ce que doit donner la page 1 |
| `preparer_powerbi.py` | le script qui régénère le classeur à partir de `bd/` |

---

## 1. Ouvrir les données (5 minutes)

Il y a deux possibilités.

- Power BI Desktop (Windows) : Accueil > Obtenir les données > Classeur Excel > `ETICS_PowerBI.xlsx`. Cochez les 8 tableaux (T_Interrogatoires, T_Tactiques…), puis Charger.
- Power BI Service (navigateur, y compris sur Mac, avec un compte de l'université) : app.powerbi.com > Mon espace de travail. Importez `ETICS_PowerBI.xlsx` avec le bouton Nouveau ou Importer (le libellé change selon la version), puis faites « Créer un rapport ». Le service web ne permet pas toujours de créer des mesures DAX ni de modifier les relations : si possible, utilisez Power BI Desktop sur un PC du groupe ou de l'université.

Ensuite, appliquez le thème : Affichage > Thèmes > Parcourir les thèmes > `ETICS_theme.json`. Sur le service web, c'est Affichage > Thème.

---

## 2. Relations (modèle en étoile)

Dans la vue Modèle, vérifiez ou créez les relations suivantes. Elles sont toutes de type 1 à plusieurs, avec un filtre dans un seul sens.

| Table « 1 » | Colonne | Table « plusieurs » |
|---|---|---|
| T_Interrogatoires | doc_id | T_Tactiques |
| T_Interrogatoires | doc_id | T_Repliques_role |
| T_Interrogatoires | doc_id | T_Annotation |
| T_Categories | categorie | T_Tactiques |

`T_Qualite`, `T_Decisions` et `T_Evaluation` restent isolées. Les problèmes de qualité et les décisions concernent aussi les 29 documents DEC, qui ne sont pas dans T_Interrogatoires.

Réglages utiles :
- `T_Interrogatoires[verdict_final]` : Trier par colonne > `ordre_verdict`, pour avoir l'ordre Bon, Mauvais, Toxique.
- `T_Categories[categorie_libelle]` : Trier par colonne > `ordre`.
- `T_Tactiques[quart]` : il se trie déjà dans l'ordre alphabétique (1er, 2e, 3e, 4e quart).

---

## 3. Mesures DAX

Créez une table vide « Mesures » (Accueil > Entrer des données > OK), puis ajoutez ces mesures :

```DAX
Nb interrogatoires = COUNTROWS ( T_Interrogatoires )

Nb toxiques = CALCULATE ( [Nb interrogatoires], T_Interrogatoires[verdict_final] = "Toxique" )

Part toxiques = DIVIDE ( [Nb toxiques], [Nb interrogatoires] )

Nb tactiques = COUNTROWS ( T_Tactiques )

Nb tactiques graves = CALCULATE ( [Nb tactiques], T_Tactiques[gravite] = 3 )

Part graves = DIVIDE ( [Nb tactiques graves], [Nb tactiques] )

Repliques enqueteur = SUM ( T_Interrogatoires[nb_repliques_enqueteur] )

Tactiques pour 100 repliques =
    DIVIDE ( [Nb tactiques], [Repliques enqueteur] ) * 100

Accord LLM Detoxify =
    DIVIDE (
        CALCULATE ( [Nb interrogatoires], T_Interrogatoires[accord_llm_detoxify] = "Accord" ),
        [Nb interrogatoires] )

Precision LLM =
    DIVIDE (
        CALCULATE ( COUNTROWS ( T_Annotation ), T_Annotation[resultat_llm] = "Vrai positif" ),
        CALCULATE ( COUNTROWS ( T_Annotation ), T_Annotation[llm] = "Alerte" ) )

Precision Detoxify =
    DIVIDE (
        CALCULATE ( COUNTROWS ( T_Annotation ), T_Annotation[resultat_detoxify] = "Vrai positif" ),
        CALCULATE ( COUNTROWS ( T_Annotation ), T_Annotation[detoxify] = "Alerte" ) )

Rappel LLM =
    DIVIDE (
        CALCULATE ( COUNTROWS ( T_Annotation ), T_Annotation[resultat_llm] = "Vrai positif" ),
        CALCULATE ( COUNTROWS ( T_Annotation ), T_Annotation[reference_humaine] = "Tactique" ) )
```

Formatez `Part toxiques`, `Part graves`, `Accord LLM Detoxify` et les précisions en pourcentage (0 décimale). Formatez `Tactiques pour 100 repliques` avec 2 décimales.

Contrôle : sans aucun filtre, vous devez trouver 41 interrogatoires, 26 toxiques, 512 tactiques, 100 graves, une précision LLM de 70 % et une précision Detoxify de 23 %.

---

## 4. Les 4 pages du rapport

Couleurs des verdicts, à fixer dans Mise en forme > Couleurs des données : Bon `#15803D`, Mauvais `#B45309`, Toxique `#DC2626`.
Couleurs des gravités : 1 `#64748B`, 2 `#B45309`, 3 `#DC2626`.

### Page 1 : Vue d'ensemble

| Visuel | Contenu |
|---|---|
| 4 cartes (en haut) | `Nb interrogatoires`, `Nb toxiques`, `Nb tactiques`, `Precision LLM` |
| Anneau | Légende `verdict_final`, valeurs `Nb interrogatoires` |
| Histogramme empilé | Axe `statut` (suspect, témoin…), valeurs `Nb interrogatoires`, légende `verdict_final` |
| Barres horizontales | Axe `type_infraction`, valeurs `Nb interrogatoires`, légende `verdict_final` |
| Tableau | `doc_id`, `titre`, `verdict_final`, `nb_tactiques`, `nb_tactiques_graves`, avec une mise en forme conditionnelle des couleurs sur `verdict_final` |
| Segments (à gauche) | `verdict_final`, `lecture` (texte ou scan), `statut` |

Message de la page : 26 interrogatoires sur 41 sont toxiques, et la pression vise surtout les suspects.

### Page 2 : Les tactiques

| Visuel | Contenu |
|---|---|
| Barres horizontales empilées | Axe `T_Categories[categorie_libelle]`, valeurs `Nb tactiques`, légende `T_Tactiques[gravite_libelle]` |
| Histogramme empilé | Axe `T_Tactiques[quart]`, valeurs `Nb tactiques`, légende `gravite_libelle`. C'est la pression au fil de l'interrogatoire. |
| Nuage de points | X `T_Tactiques[position_pct]` (moyenne), Y `Nb tactiques`, détails `categorie_libelle`. C'est le moment typique de chaque tactique. |
| Barres | Axe `doc_id`, valeurs `Nb tactiques`, filtre Top N = 10 |
| Tableau | `doc_id`, `categorie_libelle`, `gravite`, `citation`, `justification`, avec un filtre `gravite = 3`. Ce sont les phrases les plus graves. |

Message : la pression monte au fil de l'interrogatoire, et les menaces arrivent à la fin.

### Page 3 : Les mots ou les méthodes ? (LLM contre Detoxify)

| Visuel | Contenu |
|---|---|
| Nuage de points | X `score_detoxify_max`, Y `nb_tactiques`, légende `verdict_final`, détails `doc_id` |
| Matrice | Lignes `verdict_final`, colonnes `verdict_detoxify`, valeurs `Nb interrogatoires` |
| Carte | `Accord LLM Detoxify` |
| Histogramme groupé | À partir de `T_Evaluation` : axe `mesure`, légende `outil` (LLM, Detoxify), valeur `valeur` |
| Barres | `T_Annotation[resultat_detoxify]` et `resultat_llm`, en nombre de lignes (vrais positifs, fausses alertes, oublis) |

Message : Detoxify voit les jurons, pas les méthodes. Le LLM, validé par des humains, est l'outil qui décide.

### Page 4 : Qualité des données

| Visuel | Contenu |
|---|---|
| Barres | `T_Qualite[probleme]`, nombre de lignes |
| Anneau | `T_Interrogatoires[lecture]` (texte du PDF ou scan OCR) |
| Histogramme groupé | Axe `lecture`, valeur `Tactiques pour 100 repliques` (le scan fausse-t-il l'analyse ?) |
| Barres | `T_Interrogatoires[fiabilite]` (normale ou faible) |
| Barres | Axe `modele_principal`, valeur `Part graves` (biais selon le modèle LLM) |

Message : les données sont tracées et contrôlées. Deux biais sont connus : la qualité des scans et le modèle utilisé.

---

## 5. Résultats de l'analyse (à reporter dans le rapport)

Chiffres calculés sur les données du classeur ; Power BI doit retrouver les mêmes.

1. La toxicité est fréquente : 26 interrogatoires sur 41 sont toxiques (63 %), 5 sont mauvais et 10 sont bons. Sur les 512 tactiques, 100 sont de gravité 3.
2. Elle vise les suspects : 24 suspects sur 32 subissent un interrogatoire toxique (75 %), contre 1 témoin sur 6 et aucune des 2 victimes. Les méthodes coercitives servent à obtenir des aveux, pas à recueillir des témoignages.
3. La pression monte au fil de l'interrogatoire :
   - le nombre de tactiques passe de 96 dans le premier quart de l'interrogatoire à 179 dans le dernier (35 % des tactiques) ;
   - les menaces arrivent tard (position médiane à 82 % de l'interrogatoire) ;
   - le non-respect des droits arrive tôt (45 %), au moment où l'avocat et le silence sont évoqués.
4. Les interrogatoires toxiques sont plus longs (médiane de 873 répliques, contre 105 pour les bons). Le nombre de tactiques suit la longueur (corrélation 0,66). Mais à longueur égale, la densité reste bien plus forte : 2,14 tactiques pour 100 répliques d'enquêteur dans les toxiques, contre 0,81 dans les mauvais et 0 dans les bons. La longueur n'explique donc pas tout.
5. Les tactiques sont concentrées : 5 interrogatoires (INT001, INT006, INT017, INT005, INT004) regroupent 55 % des tactiques, et 8 interrogatoires n'en ont aucune.
6. Le profil est celui de la méthode Reid :
   - pression psychologique (170 tactiques), bluff sur les preuves (129) et minimisation (89) dominent ;
   - les cas graves sont surtout des fausses promesses (64) et des menaces (21).
7. Les mots ne sont pas les méthodes :
   - le LLM et Detoxify ne sont d'accord que sur 27 interrogatoires sur 41 ;
   - sur les 150 répliques annotées, Detoxify fait 46 fausses alertes et 29 oublis, contre 15 fausses alertes et 8 oublis pour le LLM ;
   - précision : 70 % pour le LLM, contre 23 % pour Detoxify.
8. Deux biais sont à signaler :
   - le modèle : la part de tactiques graves varie selon le modèle LLM, de 13 % (gemini-3.5-flash-lite) à 27 % (gemini-3.1-flash-lite-preview). Le corpus a été analysé par plusieurs modèles gratuits ;
   - les scans : les documents scannés ont une densité un peu plus forte (1,69 contre 1,39 pour 100 répliques), peut-être à cause du bruit de l'OCR.
9. Petits effectifs : les croisements sur l'avocat demandé (3 cas) ou les droits Miranda reposent sur peu de documents. Ils sont à montrer, mais sans conclusion forte.

---

## 6. Pour régénérer les données

Si les fichiers de `bd/` changent, par exemple après une nouvelle analyse :

```bash
~/venvs/etics/bin/python powerbi/preparer_powerbi.py
```

Puis, dans Power BI : Accueil > Actualiser.
