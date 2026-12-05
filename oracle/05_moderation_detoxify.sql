-- Projet ETICS (P02, Sujet 3) - Passage de la moderation OpenAI a Detoxify (2 dec. 2026).
-- Recree MODERATION_REPLIQUES et TOXICITE_DOCUMENTS avec les colonnes de Detoxify, comme dans 01_schema.sql.
-- Securite : si l'une des deux tables contient deja des lignes, le script s'arrete sans rien supprimer.
-- Ne touche a aucune autre table. A executer par un compte DBA sur FREEPDB1.

WHENEVER SQLERROR EXIT SQL.SQLCODE
DECLARE
    n NUMBER;
BEGIN
    SELECT (SELECT COUNT(*) FROM etics.moderation_repliques) + (SELECT COUNT(*) FROM etics.toxicite_documents)
      INTO n FROM dual;
    IF n > 0 THEN
        RAISE_APPLICATION_ERROR(-20001, 'Tables de moderation non vides : rien n''est supprime.');
    END IF;
    EXECUTE IMMEDIATE 'DROP TABLE etics.toxicite_documents CASCADE CONSTRAINTS PURGE';
    EXECUTE IMMEDIATE 'DROP TABLE etics.moderation_repliques CASCADE CONSTRAINTS PURGE';
END;
/

-- Scores Detoxify "unbiased" d'une replique, entre 0 et 1 (rempli par 03_moderation_toxicite.py)
-- (avant le 2 dec. 2026 : 13 scores omni-moderation d'OpenAI ; remplace pour rester gratuit)
CREATE TABLE etics.moderation_repliques (
    replique_id            VARCHAR2(20) CONSTRAINT pk_moderation PRIMARY KEY
                                        CONSTRAINT fk_mod_rep REFERENCES etics.repliques (replique_id),
    doc_id                 VARCHAR2(10) CONSTRAINT fk_mod_doc REFERENCES etics.documents (doc_id),
    role                   VARCHAR2(20),
    score_toxicity         NUMBER CONSTRAINT ck_mod_tox CHECK (score_toxicity BETWEEN 0 AND 1),
    score_severe_toxicity  NUMBER CONSTRAINT ck_mod_sev CHECK (score_severe_toxicity BETWEEN 0 AND 1),
    score_obscene          NUMBER CONSTRAINT ck_mod_obs CHECK (score_obscene BETWEEN 0 AND 1),
    score_identity_attack  NUMBER CONSTRAINT ck_mod_ida CHECK (score_identity_attack BETWEEN 0 AND 1),
    score_insult           NUMBER CONSTRAINT ck_mod_ins CHECK (score_insult BETWEEN 0 AND 1),
    score_threat           NUMBER CONSTRAINT ck_mod_thr CHECK (score_threat BETWEEN 0 AND 1),
    score_sexual_explicit  NUMBER CONSTRAINT ck_mod_sex CHECK (score_sexual_explicit BETWEEN 0 AND 1),
    categorie_max          VARCHAR2(40),
    score_max              NUMBER,
    nb_morceaux            NUMBER(5),
    modele                 VARCHAR2(40),
    date_analyse           VARCHAR2(20)
);

-- Verdict de toxicite verbale par interrogatoire : bon / mauvais / toxique
CREATE TABLE etics.toxicite_documents (
    doc_id                          VARCHAR2(10) CONSTRAINT pk_toxicite PRIMARY KEY
                                                 CONSTRAINT fk_tox_doc REFERENCES etics.documents (doc_id),
    titre                           VARCHAR2(300),
    format_transcription            VARCHAR2(60),
    verdict                         VARCHAR2(10) CONSTRAINT ck_tox_verdict CHECK (verdict IN ('bon', 'mauvais', 'toxique')),
    fiabilite                       VARCHAR2(60),
    nb_repliques_jugees             NUMBER(7),
    nb_score_fort                   NUMBER(7),
    nb_score_moyen                  NUMBER(7),
    taux_score_fort                 NUMBER,
    score_max_enqueteur             NUMBER,
    max_toxicity_enqueteur          NUMBER,
    max_severe_toxicity_enqueteur   NUMBER,
    max_identity_attack_enqueteur   NUMBER,
    max_insult_enqueteur            NUMBER,
    max_threat_enqueteur            NUMBER,
    max_toxicity_interroge          NUMBER,
    replique_la_plus_toxique        VARCHAR2(20) CONSTRAINT fk_tox_rep REFERENCES etics.repliques (replique_id),
    modele                          VARCHAR2(40),
    seuils                          VARCHAR2(100)
);
