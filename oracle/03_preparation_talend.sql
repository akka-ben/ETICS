-- Projet ETICS (P02, Sujet 3) - Etape 1.4 : preparation d'Oracle pour le chargement par Talend.
-- Ajoute deux tables SANS toucher aux tables existantes (ne supprime rien, ne vide rien).
-- On peut le relancer : une table deja presente est laissee telle quelle.
-- A executer par un compte DBA sur FREEPDB1 (SYSTEM dans SQL Developer, ou "/ as sysdba").
--
--   METADONNEES         informations du catalogue absentes de DOCUMENTS
--                       (langue, date de publication, taille du PDF, statut de la collecte)
--   REJETS_CHARGEMENT   lignes refusees par les controles Talend, avec la regle du dictionnaire violee

DECLARE
    n NUMBER;
BEGIN
    SELECT COUNT(*) INTO n FROM all_tables WHERE owner = 'ETICS' AND table_name = 'METADONNEES';
    IF n = 0 THEN
        EXECUTE IMMEDIATE q'[
            CREATE TABLE etics.metadonnees (
                doc_id            VARCHAR2(10)  CONSTRAINT pk_metadonnees PRIMARY KEY
                                                CONSTRAINT fk_meta_doc REFERENCES etics.documents (doc_id),
                langue            VARCHAR2(10),
                date_publication  DATE,
                taille_ko         NUMBER(9)     CONSTRAINT ck_meta_taille CHECK (taille_ko >= 0),
                statut_collecte   VARCHAR2(200) NOT NULL,
                source_fichier    VARCHAR2(100) DEFAULT 'catalogue_documents.csv' NOT NULL,
                date_chargement   DATE          DEFAULT SYSDATE NOT NULL
            )]';
    END IF;

    SELECT COUNT(*) INTO n FROM all_tables WHERE owner = 'ETICS' AND table_name = 'REJETS_CHARGEMENT';
    IF n = 0 THEN
        -- Pas de cle etrangere sur doc_id : une ligne peut etre rejetee justement parce que son doc_id est faux
        EXECUTE IMMEDIATE q'[
            CREATE TABLE etics.rejets_chargement (
                rejet_id        NUMBER GENERATED ALWAYS AS IDENTITY CONSTRAINT pk_rejets PRIMARY KEY,
                doc_id          VARCHAR2(50),
                table_cible     VARCHAR2(30)   NOT NULL CONSTRAINT ck_rej_table CHECK (table_cible IN (
                                    'DOCUMENTS', 'LOCUTEURS', 'REPLIQUES', 'DECISIONS', 'PROBLEMES_QUALITE',
                                    'METADONNEES', 'MODERATION_REPLIQUES', 'TOXICITE_DOCUMENTS', 'FICHES_LLM',
                                    'ROLES_LLM', 'TACTIQUES_LLM', 'DECISION_FINALE')),
                regle           VARCHAR2(60)   NOT NULL,
                valeur_rejetee  VARCHAR2(1000),
                date_rejet      DATE           DEFAULT SYSDATE NOT NULL
            )]';
        EXECUTE IMMEDIATE 'CREATE INDEX etics.ix_rej_doc ON etics.rejets_chargement (doc_id)';
    END IF;
END;
/

-- Verification : les deux tables doivent apparaitre
SELECT table_name FROM all_tables WHERE owner = 'ETICS' AND table_name IN ('METADONNEES', 'REJETS_CHARGEMENT');
