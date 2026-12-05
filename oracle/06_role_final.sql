-- Projet ETICS (P02, Sujet 3) - Etape 2 : role final de chaque locuteur dans ROLES_LLM (3 dec. 2026).
-- Ajoute deux colonnes, sans rien supprimer ; relancable (une colonne deja presente est laissee telle quelle).
--   role_final         role retenu : enqueteur, interroge, avocat, autre, inconnu
--   source_role_final  accord (regles = LLM) ou verification (desaccord tranche a la main, bd/roles_a_verifier.csv)
-- A executer par un compte DBA sur FREEPDB1.

DECLARE
    n NUMBER;
BEGIN
    SELECT COUNT(*) INTO n FROM all_tab_columns WHERE owner = 'ETICS' AND table_name = 'ROLES_LLM' AND column_name = 'ROLE_FINAL';
    IF n = 0 THEN
        EXECUTE IMMEDIATE q'[ALTER TABLE etics.roles_llm ADD (
            role_final         VARCHAR2(20) CONSTRAINT ck_role_final
                               CHECK (role_final IN ('enqueteur', 'interroge', 'avocat', 'autre', 'inconnu')),
            source_role_final  VARCHAR2(20) CONSTRAINT ck_source_role_final
                               CHECK (source_role_final IN ('accord', 'verification')))]';
    END IF;
END;
/

SELECT column_name, data_type, data_length FROM all_tab_columns
 WHERE owner = 'ETICS' AND table_name = 'ROLES_LLM' ORDER BY column_id;
