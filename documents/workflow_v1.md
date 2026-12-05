# ETICS — Workflow global et organisation du travail

Architecture cible pour organiser le travail du groupe : des documents sources aux données structurées, puis à l’analyse et aux réponses sourcées. Les flèches pleines représentent le flux de données ; les flèches pointillées représentent le pilotage par l’agent.

```mermaid
flowchart TD
    subgraph collecte ["1. Corpus et traçabilité"]
        sources["DocumentCloud : interrogatoires et documents judiciaires"]
        acquisition["Collecte des PDF et textes OCR — Python urllib"]
        catalogue["Catalogue : identifiants, sources, URLs et dates — CSV"]
        sources --> acquisition --> catalogue
    end

    subgraph moteur ["2. Boîte noire : extraction et structuration"]
        agent["Agent LLM : piloter les outils et examiner les résultats"]
        extraction["Extraction du texte — PyMuPDF / OCR DocumentCloud"]
        nettoyage["Nettoyage : en-têtes, pagination et bruit — Python re"]
        structuration["Structuration : locuteurs, répliques, rôles et décisions — Python / pandas"]
        extraction --> nettoyage --> structuration
        agent -.->|"Choisir et appeler les outils"| extraction
        agent -.->|"Superviser le traitement"| structuration
    end

    subgraph qualite ["3. Qualité et validation"]
        controles["Contrôles : unicité, relations, champs manquants et doublons"]
        humain["Validation humaine : OCR, rôles et conclusions judiciaires"]
        donnees["Données validées : documents, locuteurs, répliques, décisions et problèmes"]
        controles --> humain --> donnees
    end

    subgraph stockage ["4. Base de données structurée"]
        chargement["Chargement CSV vers SQL — pandas"]
        oracle[("Oracle ETICS : tables, clés et contraintes")]
        requetes["Consultation et requêtes — SQL Developer / SQL*Plus"]
        chargement --> oracle --> requetes
    end

    subgraph toxicite ["5. Analyse de toxicité"]
        moderation["Scores par réplique — SDK OpenAI / omni-moderation-latest"]
        agregation["Agrégation : rôle, catégories et seuils — pandas"]
        evaluation["Vérification humaine : contexte et justification du verdict"]
        resultats["Résultats : scores, verdicts, fiabilité et extraits"]
        moderation --> agregation --> evaluation --> resultats
    end

    subgraph rag ["6. RAG : recherche et réponses sourcées"]
        passages["Découpage en passages avec contexte et références"]
        embeddings["Représentation sémantique — modèle d’embeddings"]
        index[("Index vectoriel — FAISS et métadonnées")]
        recherche["Recherche des passages pertinents"]
        reponse["LLM : réponse fondée sur les extraits et leurs références"]
        passages --> embeddings --> index --> recherche --> reponse
    end

    subgraph exploitation ["7. Application et présentation"]
        interface["Interface de consultation et chatbot — Streamlit"]
        question["Question utilisateur sur les documents"]
        graphiques["Indicateurs et graphiques — pandas / Matplotlib"]
        demonstration["Présentation : source, transformations, résultats et limites"]
        interface --> question
        graphiques --> demonstration
        interface --> demonstration
    end

    catalogue --> extraction
    catalogue -.->|"Déclencher le traitement"| agent
    structuration --> controles
    agent -.->|"Orienter les cas incertains"| humain
    donnees --> chargement
    donnees -->|"Répliques CSV"| moderation
    resultats -->|"Charger les résultats"| chargement
    donnees -->|"Corpus contextualisé"| passages
    question --> recherche
    reponse --> interface
    requetes --> interface
    requetes --> graphiques
    resultats --> graphiques

    classDef standard fill:#FFFFFF,stroke:#64748B,color:#0F172A,stroke-width:1px
    classDef pilotage fill:#EDE9FE,stroke:#7C3AED,color:#3B0764,stroke-width:2px
    classDef controle fill:#FEF3C7,stroke:#D97706,color:#78350F,stroke-width:1px
    classDef base fill:#DBEAFE,stroke:#2563EB,color:#1E3A8A,stroke-width:2px
    classDef sortie fill:#DCFCE7,stroke:#16A34A,color:#14532D,stroke-width:1px
    class sources,acquisition,catalogue,extraction,nettoyage,structuration,chargement,requetes,moderation,agregation,passages,embeddings,recherche,question standard
    class agent pilotage
    class controles,humain,evaluation controle
    class oracle,index base
    class donnees,resultats,reponse,interface,graphiques,demonstration sortie
    style collecte fill:#F0F9FF,stroke:#0284C7,color:#0C4A6E
    style moteur fill:#F5F3FF,stroke:#7C3AED,color:#4C1D95
    style qualite fill:#FFFBEB,stroke:#D97706,color:#78350F
    style stockage fill:#EFF6FF,stroke:#2563EB,color:#1E3A8A
    style toxicite fill:#FFF1F2,stroke:#E11D48,color:#881337
    style rag fill:#F0FDFA,stroke:#0D9488,color:#134E4A
    style exploitation fill:#F0FDF4,stroke:#16A34A,color:#14532D
```

## Répartition du travail par lots

Chaque lot peut être confié à un responsable, avec une personne chargée de relire les résultats. Les lots 5 et 6 peuvent avancer en parallèle après accord sur la structure des données.

| Lot | Travail du groupe | Outils | Livrable |
|---|---|---|---|
| 1. Corpus | Définir les critères de sélection, collecter et documenter les sources | DocumentCloud, Python urllib, CSV | Corpus et catalogue traçable |
| 2. Traitement et agent | Extraire, nettoyer, structurer ; définir les décisions de l’agent et ses appels d’outils | PyMuPDF, OCR DocumentCloud, Python re, pandas, LLM | Pipeline, tables CSV et journal des actions |
| 3. Qualité | Contrôler les données et vérifier un échantillon couvrant plusieurs formats | Assertions Python, lecture des sources | Bilan qualité et corrections documentées |
| 4. Base | Définir les relations, charger les tables et préparer les requêtes | Oracle, SQL Developer / SQL*Plus | Schéma relationnel et base interrogeable |
| 5. Toxicité | Définir les critères, calculer les scores et vérifier les verdicts | SDK OpenAI, omni-moderation-latest, pandas | Scores, verdicts et justification de la méthode |
| 6. RAG | Découper, indexer, rechercher et produire des réponses avec références | Modèle d’embeddings, FAISS, LLM | Recherche documentaire et réponses sourcées |
| 7. Application et présentation | Relier la consultation, le chatbot et les graphiques ; préparer la démonstration | Streamlit, pandas, Matplotlib, diapositives | Interface et présentation du workflow |

## Points à expliquer à l’oral

- La boîte noire transforme les documents en données structurées. L’agent pilote les outils et oriente les cas incertains vers une validation humaine.
- L’OCR DocumentCloud fournit le texte des scans ; PyMuPDF lit les PDF disposant d’une couche texte.
- La base relationnelle organise les documents et les répliques ; l’index vectoriel permet de rechercher des passages selon leur sens.
- La toxicité et le RAG constituent deux branches distinctes : la première évalue les répliques, la seconde retrouve des extraits pour répondre à une question.
- Le chatbot est l’interface de conversation. Le RAG fournit les passages sur lesquels le LLM fonde sa réponse.
- Les références aux documents et aux répliques assurent la traçabilité. Les pages sont conservées lorsqu’elles sont disponibles.
- Les rôles déduits automatiquement, les conclusions judiciaires et les verdicts nécessitent une vérification humaine.
- Les seuils sont des hypothèses à valider. Le langage toxique ne couvre pas toutes les tactiques contraires à l’éthique.
- La démonstration suit un document de bout en bout : source, texte brut, nettoyage, structuration, stockage et exploitation.
