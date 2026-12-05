-- Projet ETICS (P02, Sujet 3) - Etape 3 : la categorie "mensonge_preuves" devient "affirmation_preuves" (3 dec. 2026).
-- Le LLM ne peut pas savoir si une preuve annoncee par l'enqueteur est fausse : on note l'affirmation de preuves.
-- Remplace seulement la contrainte CHECK de TACTIQUES_LLM ; s'arrete si une ligne utilise encore l'ancienne valeur.
-- A executer par un compte DBA sur FREEPDB1.

WHENEVER SQLERROR EXIT SQL.SQLCODE
DECLARE
    n NUMBER;
BEGIN
    SELECT COUNT(*) INTO n FROM etics.tactiques_llm WHERE categorie = 'mensonge_preuves';
    IF n > 0 THEN
        RAISE_APPLICATION_ERROR(-20002, n || ' tactique(s) encore en mensonge_preuves : a convertir d''abord.');
    END IF;
    EXECUTE IMMEDIATE 'ALTER TABLE etics.tactiques_llm DROP CONSTRAINT ck_tac_cat';
    EXECUTE IMMEDIATE q'[ALTER TABLE etics.tactiques_llm ADD CONSTRAINT ck_tac_cat CHECK (categorie IN (
        'menace', 'fausse_promesse', 'affirmation_preuves', 'minimisation', 'pression_psychologique',
        'humiliation_insulte', 'non_respect_droits', 'discrimination'))]';
END;
/

SELECT search_condition_vc FROM all_constraints WHERE owner = 'ETICS' AND constraint_name = 'CK_TAC_CAT';
