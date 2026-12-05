# Personne 3 — Texte oral simple

Présentation associée : ETICS_personne3_design_v3.pptx. Durée indicative : 5 à 6 minutes, en prenant le temps de montrer les exemples. Les indications entre crochets servent à guider la présentation ; elles ne se lisent pas à voix haute.

## Slide 1 — Extraire le texte : PDF ou OCR ?

« Je vais vous expliquer comment nous passons des documents PDF aux données organisées dans la base.

Nous rencontrons deux types de PDF. Certains contiennent déjà du texte que nous pouvons récupérer avec PyMuPDF. D’autres sont des scans : leurs pages sont des images. Dans ce cas, nous utilisons le texte OCR fourni par DocumentCloud.

L’OCR sert à reconnaître les caractères dans les images. Notre script compare le texte disponible à un seuil pour choisir la méthode adaptée. Ce seuil sert à orienter le traitement ; il ne garantit pas que le texte soit correct.

À droite, vous voyez une vraie page de DEC001. Nous conservons les sources pour pouvoir vérifier ce que nous avons extrait. »

[Montrer la capture, puis passer à la slide suivante.]

## Slide 2 — Nettoyer : un exemple avant / après

« Le texte extrait contient aussi des éléments qui ne font pas partie du dialogue : des en-têtes, des numéros de page ou des numéros de ligne.

À gauche, on voit un extrait de DEC001 avec l’identifiant du dossier et des nombres isolés. À droite, on voit ce que les règles de nettoyage conservent.

Nous utilisons Python et des expressions régulières pour reconnaître les lignes parasites. Par exemple, la ligne qui commence par “Case” et les numéros isolés sont retirés. En revanche, le titre du tribunal reste présent : le nettoyage ne supprime pas tout ce qui est écrit en majuscules.

Il faut donc vérifier les règles sur plusieurs documents. L’objectif est de réduire le bruit sans retirer une information utile. »

## Slide 3 — Structurer : du dialogue à la réplique

« Après le nettoyage, nous devons séparer les prises de parole.

Le programme reconnaît trois formats : un nom suivi de deux-points, les indications Q et A, ou un nom seul sur une ligne.

Voici un exemple réel d’INT008 : le détective Woody dit “Kouri?”, puis Kouri Richins répond “Yes.” Chaque intervention devient une ligne dans le fichier des répliques.

Cette ligne contient un identifiant unique, le document d’origine, le rang dans la conversation, le locuteur, le rôle et le texte. Le rang permet de retrouver l’ordre des échanges.

Quand le format n’est pas reconnu, nous conservons le texte en blocs de 60 mots, avec un locuteur inconnu. Ces blocs ne sont pas forcément de vrais tours de parole : c’est une limite à signaler. »

[Montrer les identifiants des deux répliques et la transcription source.]

## Slide 4 — Attribuer les rôles sans masquer les limites

« Identifier un locuteur ne suffit pas : il faut aussi savoir quel est son rôle.

Le script utilise plusieurs indices : des mots comme “detective” ou “agent”, le nom présent dans le titre du document, puis la proportion de questions comme solution de dernier recours.

Dans INT008, Woody a 66 répliques et environ 41 % contiennent une question. Kouri Richins a 64 répliques, avec environ 9 % de questions. Ces chiffres illustrent la méthode, mais ils ne prouvent pas à eux seuls le rôle d’une personne.

Le nouveau script LLM propose une réévaluation des rôles dans un fichier séparé. Il faut comparer ces propositions aux sources. Une erreur de rôle pourrait faire attribuer à l’enquêteur un récit de crime raconté par la personne interrogée. »

## Slide 5 — Qualité : preuves et contrôles

« Nous vérifions ensuite deux choses : la cohérence technique et la qualité du contenu.

Pour la technique, les identifiants doivent être uniques et chaque réplique doit être reliée à un document et à un locuteur existants.

Pour le contenu, nous vérifions la lisibilité de l’OCR, le découpage des dialogues et les rôles. Ces vérifications demandent aussi une lecture humaine.

L’audit confirme la présence des 70 PDF. Cependant, INT012 n’a pas de texte exploitable : il faut effectuer un OCR local. DEC010 et DEC016 ont aussi un texte identique, donc nous devons examiner ce doublon.

Les données structurées recensent 55 problèmes. Ce nombre représente des occurrences de problèmes, pas 55 documents différents. Nous les conservons pour rendre les limites visibles. »

## Slide 6 — Oracle : relier les données et les analyses

« Enfin, nous organisons les données dans le schéma Oracle ETICS, qui définit onze tables.

Les cinq premières concernent les documents, les locuteurs, les répliques, les décisions judiciaires et les problèmes de qualité. Les six autres accueillent les résultats de modération et du LLM.

Les clés primaires identifient les lignes. Les clés étrangères relient les tables. Par exemple, une réplique doit être associée à un document existant.

Les données sont produites en CSV, puis un script génère les instructions SQL pour les charger dans Oracle. Les CSV documentaires sont disponibles ; les CSV des résultats d’analyse restent à produire dans la copie examinée.

Nous avons donc une structure permettant de retrouver les échanges et de les relier aux analyses. Je laisse maintenant la parole à la personne suivante, qui va présenter les résultats chiffrés et l’analyse de toxicité. »

## Trois réponses courtes à préparer

- **Pourquoi nettoyer ?** Pour retirer les éléments parasites et faciliter le découpage, tout en vérifiant que nous conservons le contenu utile.
- **Les rôles sont-ils certains ?** Non, ils sont déduits par des règles ou proposés par le LLM ; ils nécessitent une vérification.
- **Les onze tables sont-elles remplies ?** Les onze tables sont définies dans le schéma. Les cinq CSV documentaires sont disponibles ; le remplissage effectif d’Oracle doit être vérifié dans l’instance.
