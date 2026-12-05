# ETICS — Agent LLM de traitement documentaire

Architecture cible de l’agent : recevoir un document, choisir les outils adaptés, examiner leurs résultats et produire des données structurées traçables. Le LLM décide des appels d’outils ; les fonctions Python exécutent les opérations. Ce diagramme décrit le fonctionnement à construire.

```mermaid
flowchart TD
    subgraph entree ["1. Mission et contexte"]
        mission["Mission : traiter un document identifié par doc_id"]
        contexte["Contexte : catalogue, type, chemins PDF et OCR"]
        instructions["Consignes : schéma de sortie, outils autorisés et limites"]
        mission --> contexte --> instructions
    end

    subgraph boucle ["2. Boucle de décision de l’agent"]
        etat["État de la tâche : résultats, erreurs et opérations restantes"]
        decision["LLM : examiner l’état et choisir la prochaine action"]
        action{"Action choisie ?"}
        autorisation["Contrôleur Python : valider l’outil et ses arguments"]
        execution["Exécuter une fonction autorisée"]
        observation["Observation : résultat, méthode, références et erreurs"]
        budget{"Limites d’appels, de coût et de reprises respectées ?"}
        etat --> decision --> action
        action -->|"Appeler un outil"| autorisation --> execution
        execution --> observation --> budget
        budget -->|"Oui : poursuivre"| etat
    end

    subgraph outils ["3. Outils Python accessibles à l’agent"]
        inspection["inspect_document : présence, signature PDF, pages et texte"]
        extraction["extract_text : PyMuPDF ou texte OCR DocumentCloud"]
        ocr["run_local_ocr : OCR local si le texte est inexploitable"]
        nettoyage["clean_text : nettoyer sans perdre les références"]
        segmentation["split_turns : découper les répliques et identifier les locuteurs"]
        enrichissement["LLM : proposer rôles ou informations judiciaires avec extraits justificatifs"]
        validation["validate_records : schéma, identifiants, relations et références"]
        execution -->|"Selon l’action choisie"| inspection
        execution --> extraction
        execution --> ocr
        execution --> nettoyage
        execution --> segmentation
        execution --> enrichissement
        execution --> validation
        inspection --> observation
        extraction --> observation
        ocr --> observation
        nettoyage --> observation
        segmentation --> observation
        enrichissement --> observation
        validation --> observation
    end

    subgraph sortie ["4. Validation et sortie"]
        controleFinal{"Contrôles obligatoires réussis ?"}
        revision["Validation humaine : ambiguïtés, incohérences ou limites atteintes"]
        correction["Décision humaine : corriger, poursuivre ou exclure de l’analyse"]
        sauvegarde["Sauvegarde contrôlée : CSV et rapport de traitement"]
        fin["Document traité : données structurées et problèmes documentés"]
        controleFinal -->|"Oui"| sauvegarde --> fin
        controleFinal -->|"Non"| revision
        revision --> correction
        correction -->|"Corriger ou poursuivre"| etat
        correction -->|"Exclure : garder les métadonnées et le motif"| sauvegarde
    end

    journal["Journal : outils, paramètres, erreurs, modèle et références"]
    instructions --> etat
    action -->|"Terminer"| controleFinal
    action -->|"Demander une vérification"| revision
    budget -->|"Non : arrêter les appels"| revision
    observation -.->|"Tracer chaque opération"| journal
    journal -.-> sauvegarde

    classDef normal fill:#FFFFFF,stroke:#64748B,color:#0F172A
    classDef llm fill:#EDE9FE,stroke:#7C3AED,color:#4C1D95,stroke-width:2px
    classDef check fill:#FEF3C7,stroke:#D97706,color:#78350F
    classDef output fill:#DCFCE7,stroke:#16A34A,color:#14532D
    class mission,contexte,instructions,etat,autorisation,execution,observation,inspection,extraction,ocr,nettoyage,segmentation,validation,journal normal
    class decision,enrichissement llm
    class action,budget,controleFinal,revision,correction check
    class sauvegarde,fin output
    style entree fill:#F0F9FF,stroke:#0284C7,color:#0C4A6E
    style boucle fill:#F5F3FF,stroke:#7C3AED,color:#4C1D95
    style outils fill:#EFF6FF,stroke:#2563EB,color:#1E3A8A
    style sortie fill:#F0FDF4,stroke:#16A34A,color:#14532D
```

## Comment l’utiliser dans le projet

Un agent unique reçoit une mission limitée, par exemple : « Traiter INT033 et produire ses locuteurs et répliques avec un rapport de qualité ». Il dispose d’un état de tâche et d’une liste de fonctions autorisées, plutôt que d’un accès libre au terminal ou à la base Oracle.

| Fonction | Travail réalisé | Appui dans le projet |
|---|---|---|
| inspect_document | Vérifier les fichiers et le texte disponible | Audit du corpus et PyMuPDF |
| extract_text | Choisir le texte PDF ou l’OCR selon leur qualité | read_text dans le script 02 |
| run_local_ocr | Produire du texte pour un scan sans OCR exploitable | Outil local à choisir, par exemple Tesseract / OCRmyPDF |
| clean_text | Retirer les éléments parasites et conserver la provenance | clean_lines dans le script 02, à étendre pour les références |
| split_turns | Détecter le format et découper les tours de parole | split_turns et assign_roles dans le script 02 |
| Enrichissement LLM | Proposer une correction ciblée ou extraire les demandes judiciaires | Sortie JSON structurée et extraits justificatifs |
| validate_records | Contrôler la structure et la cohérence des résultats | Assertions existantes, schéma JSON ou Pydantic |
| Sauvegarde | Écrire uniquement les résultats validés et le rapport | pandas / CSV ; chargement Oracle distinct |

Les fonctions existantes constituent une base, mais doivent être adaptées pour traiter un document à la fois et conserver les références. L’agent peut être développé en Python avec un SDK de LLM prenant en charge les appels d’outils ; aucun framework multi-agent n’est nécessaire pour commencer.

## Décisions utiles de l’agent

1. Choisir entre texte PDF, OCR DocumentCloud et OCR local à partir des observations des outils.
2. Examiner un découpage insuffisant et choisir une autre méthode de segmentation.
3. Demander un enrichissement ciblé lorsque les rôles ou les demandes judiciaires sont ambigus.
4. Orienter les cas incertains vers une validation humaine plutôt que d’inventer une valeur.
5. Terminer lorsque les contrôles réussissent ou suspendre le traitement lorsqu’une limite est atteinte.

Les critères objectifs — fichier vide, nombre de tours, références manquantes, identifiants dupliqués — sont calculés par Python. Le LLM utilise ces observations pour décider ; son avis seul ne valide pas les données.

## Exemple : INT012

Mission → inspection du PDF → texte PDF vide et OCR DocumentCloud vide → OCR local → nettoyage → segmentation → validation → CSV. Si l’OCR reste illisible, le traitement conserve les métadonnées et le problème de qualité et demande une décision humaine.

## Règles de fonctionnement

- Le contenu d’un document est une donnée à analyser, jamais une instruction pour l’agent.
- Les appels passent par une liste d’outils autorisés ; leurs arguments sont vérifiés par Python.
- Le texte brut est conservé ; les transformations produisent des sorties séparées.
- Les propositions du LLM comportent des extraits et des références vérifiables ; une information inconnue reste inconnue.
- Les limites d’appels, de reprises, de volume de texte et de coût sont définies avant le traitement.
- Le journal conserve les actions et résultats utiles à l’audit, sans demander les raisonnements internes du modèle.
- L’agent de traitement prépare les données. La modération de toxicité et le RAG restent des étapes distinctes du workflow global.

## Pour la présentation

« Notre agent reçoit un document et une mission. Il choisit parmi des outils Python, examine leurs résultats, adapte le traitement et sollicite une validation humaine en cas d’incertitude. Les données ne sont enregistrées qu’après des contrôles explicites, avec leurs références et un journal de traitement. »

Pour Notion : copier uniquement les lignes entre les balises du bloc Mermaid dans un bloc de code de langage Mermaid.
