-- Projet ETICS - 3 dec. 2026 : chargement des resultats d'analyse par Talend (jobs ETICS_09, 11, 12, 13).
-- La decision finale cite maintenant tous les modeles LLM utilises (plusieurs modeles gratuits en secours) :
-- la colonne modele_llm passe de 40 a 300 caracteres. Relancable (ALTER MODIFY sans perte de donnees).
ALTER SESSION SET CONTAINER = FREEPDB1;
ALTER TABLE etics.decision_finale MODIFY (modele_llm VARCHAR2(300));
ALTER TABLE etics.tactiques_llm MODIFY (modele VARCHAR2(60));
SELECT table_name, column_name, data_length FROM dba_tab_columns
 WHERE owner = 'ETICS' AND column_name IN ('MODELE_LLM', 'MODELE') ORDER BY 1;
EXIT
