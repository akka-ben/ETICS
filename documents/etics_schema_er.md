# ETICS — Présentation du schéma relationnel

Le SVG est au format 16:9 (1600 × 900), avec du texte vectoriel. Dans PowerPoint : Insertion → Images → sélectionner etics_schema_er.svg. Les flèches montrent le socle documentaire ; les références FK inscrites dans les six tables d’analyse décrivent leurs liens sans multiplier les croisements.

Toutes les clés sont vérifiées dans oracle/01_schema.sql. Aucune clé de résultat n’a été inventée. DECISIONS possède doc_id comme clé primaire et étrangère. ROLES_LLM possède une clé composée, à la fois primaire et étrangère vers LOCUTEURS.

Une table enfant peut ne contenir aucune ligne pour un parent : les cardinalités côté enfant sont donc 0..1 ou 0..N. Le doc_id de MODERATION_REPLIQUES est nullable ; sa FK interdit une référence non nulle inexistante. La référence à la réplique la plus toxique est également nullable. Les deux FK distinctes de TACTIQUES_LLM ne garantissent pas à elles seules que doc_id soit celui de la réplique référencée.

## Texte oral — cinq phrases

« La table DOCUMENTS est le point central : elle identifie les sources et conserve leurs métadonnées.
Chaque document peut avoir plusieurs locuteurs et répliques ; les locuteurs sont identifiés par le couple document et nom du locuteur.
Les répliques conservent leur ordre, leur rôle et leur texte, tandis que les décisions et les problèmes de qualité apportent des informations complémentaires.
Les six tables d’analyse enregistrent les scores de modération, les fiches et rôles du LLM, les tactiques détectées et la synthèse finale.
Les clés primaires identifient les lignes et les clés étrangères garantissent que chaque référence renseignée correspond à une ligne existante dans la table parente. »
