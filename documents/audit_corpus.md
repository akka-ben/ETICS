# Audit local du corpus

Le statut du catalogue decrit une collecte historique, pas la presence des fichiers sur cette machine.

Les PDF sont volontairement exclus du depot Git par documents/pdf/ dans .gitignore. Leur absence apres clonage est attendue, pas une erreur de collecte. Pour les recuperer, lancer python3 scripts/01_collecte_documents.py depuis le dossier Projet_Etics_BD (voir README).

- Documents : 70
- Types : {'interrogatoire': 41, 'decision': 29}
- PDF locaux : {'present': 70}
- OCR locaux : {'present': 69, 'vide': 1}
- OCR absents ou vides : ['INT012']
- Identifiants document dupliques : []
- Identifiants source dupliques : []
- OCR strictement identiques (SHA-256) : [['DEC010', 'DEC016']]

Les doublons de texte sont des candidats a examiner dans les sources avant toute suppression.
Les chemins Windows sont normalises pour cet audit ; le catalogue original est conserve.
