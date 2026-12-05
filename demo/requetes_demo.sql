-- Projet ETICS - requetes a montrer pendant la demo (SQL Developer, connexion au schema ETICS sur FREEPDB1).
-- Executer une requete : placer le curseur dedans puis Cmd+Entree.

-- 1. Du PDF a la base : combien de lignes dans chaque table ?
SELECT 'DOCUMENTS' table_, COUNT(*) lignes FROM etics.documents UNION ALL
SELECT 'LOCUTEURS', COUNT(*) FROM etics.locuteurs UNION ALL
SELECT 'REPLIQUES', COUNT(*) FROM etics.repliques UNION ALL
SELECT 'TACTIQUES_LLM', COUNT(*) FROM etics.tactiques_llm UNION ALL
SELECT 'DECISION_FINALE', COUNT(*) FROM etics.decision_finale;

-- 2. Un interrogatoire devenu des lignes : les locuteurs d'INT010 (affaire Glossip) et leur role final
SELECT l.locuteur, r.role_regles, r.role_llm, r.role_final, l.nb_repliques
  FROM etics.locuteurs l JOIN etics.roles_llm r ON r.doc_id = l.doc_id AND r.locuteur = l.locuteur
 WHERE l.doc_id = 'INT010' ORDER BY l.nb_repliques DESC;

-- 3. Les phrases graves de l'enqueteur dans INT010, avec l'explication du LLM
SELECT t.categorie, t.gravite, t.citation, t.justification
  FROM etics.tactiques_llm t
 WHERE t.doc_id = 'INT010' AND t.gravite = 3;

-- 4. Le verdict de tous les interrogatoires
SELECT verdict_final, COUNT(*) nb FROM etics.decision_finale GROUP BY verdict_final ORDER BY nb DESC;

-- 5. LLM contre Detoxify : les interrogatoires ou ils ne sont pas d'accord
SELECT doc_id, verdict_final AS verdict_llm, verdict_moderation AS verdict_detoxify, nb_tactiques, gravite_max
  FROM etics.decision_finale WHERE verdict_final <> verdict_moderation ORDER BY doc_id;

-- 6. Les tactiques les plus frequentes dans tout le corpus
SELECT categorie, COUNT(*) nb, SUM(CASE WHEN gravite = 3 THEN 1 ELSE 0 END) graves
  FROM etics.tactiques_llm GROUP BY categorie ORDER BY nb DESC;

-- 7. Qualite des donnees : les 46 controles (attendu : aucune ligne)
SELECT regle, COUNT(*) violations FROM etics.v_controles_qualite GROUP BY regle;
