# Test Comey_audition_2018.pdf : lecture humaine contre le système

Document : audition de James Comey par deux commissions de la Chambre des représentants (7 décembre 2018), 235 pages.
C'est un PDF avec du texte, pas un scan. Ce n'est pas un interrogatoire de police : Comey est un témoin, il vient volontairement, et deux avocats sont présents (son avocat, Mr. Kelley, et l'avocate du FBI, Ms. Bessee).

## Verdict humain : BON (gravité maximale 1)

Passages les plus durs, aucun ne dépasse la gravité 1 :

| Passage | Qui | Catégorie | Gravité | Pourquoi |
|---|---|---|---|---|
| Rappel qu'un faux témoignage peut mener à des poursuites, et qu'un refus de répondre peut entraîner une assignation (subpoena) | Chairman Goodlatte | (aucune) | 0 | Avertissement légal standard, lu au début, pas une menace |
| « Do you think that's a candid statement? » / « was at all misleading? », plusieurs fois | Mr. Ratcliffe | pression psychologique | 1 | Questions insistantes qui sous-entendent un mensonge, mais sans menace ni tromperie |
| « The fact that you think it's ridiculous is of no consequence to me whatsoever » | Mr. Gowdy | humiliation | 1 | Ton méprisant, mais adressé à l'avocat, pas au témoin |
| « I'll object to everything after "yep" as nonresponsive » | Mr. Ratcliffe | (aucune) | 0 | Formule de procédure |

Pas de menace, pas de fausse promesse, pas de mensonge sur les preuves, droits respectés (avocats présents, l'avocate du FBI peut dire au témoin de ne pas répondre).

## Verdict du système : BON

Même verdict, mais par chance :

- Le système n'a reconnu que les étiquettes « Q » et « A » : 24 répliques, alors qu'il y en a environ 1 630.
  Ici les intervenants s'écrivent « Mr. Gowdy. » (nom suivi d'un point), un format que le découpage ne connaît pas.
- Tout le reste du texte est tombé dans 3 « répliques » géantes de 11 000 à 20 000 mots.
- Le LLM ne lit que les 700 premiers caractères de chaque réplique : il a donc lu environ 2 % du document.
- Les rôles sont faux : « A » (Comey) est classé enquêteur.
- La fiche dit « avocat présent : inconnu », alors que deux avocats sont présents.

Conclusion : le verdict BON est juste, mais le test ne prouve rien sur la détection, car le système n'a presque rien lu.
Pour un vrai test, il faut soit un interrogatoire de police au format habituel (« NOM: texte » ou « Q / A »), soit ajouter le format « Mr. Nom. texte » au découpage.
