-- Projet ETICS (P02, Sujet 3) - Etape 1.6 : les 46 controles (C) du dictionnaire de donnees (annexe A du rapport).
-- Les 38 regles (S) sont garanties par le schema (cles, NOT NULL, CHECK, types) : pas de requete ici.
--
-- Principe : chaque controle est une requete qui renvoie les lignes FAUTIVES. Base correcte = 0 ligne partout.
-- Les 46 requetes sont reunies dans la vue ETICS.V_CONTROLES_QUALITE (une ligne par violation) :
--   regle | table_cible | doc_id | cle (ligne concernee) | valeur (ce qui est faux)
-- Lecture seule sur les donnees : le fichier cree ou remplace seulement la vue, il ne modifie aucune table.
-- A executer par un compte DBA sur FREEPDB1 (SYSTEM dans SQL Developer, ou "/ as sysdba"), ou par ETICS.
--
-- Choix d'interpretation (a reporter dans le dictionnaire) :
--   R_DOC_METHODEEXTRACTION_02 : 4 methodes depuis l'OCR local d'INT012 ("OCR local tesseract (PDF scanne)").
--   R_PBQ_PROBLEME_01          : liste elargie a "doublon", "repliques fusionnees", "alternance Q/A douteuse".
--   R_DEC_PHRASECONCLUSION_02  : ne s'applique pas aux requetes "sans objet (requete)" (pas de phrase).
--   R_REP_NBMOTS_02            : "coherent avec le texte" = egal au nombre de mots separes par des espaces.

CREATE OR REPLACE VIEW etics.v_controles_qualite AS
-- ============================ DOCUMENTS (20 regles) ============================
SELECT 'R_DOC_DOCID_03' regle, 'DOCUMENTS' table_cible, doc_id, doc_id cle, doc_id valeur
  FROM etics.documents WHERE NOT REGEXP_LIKE(doc_id, '^(INT|DEC)[0-9]{3}$')
UNION ALL
SELECT 'R_DOC_DOCID_04', 'DOCUMENTS', doc_id, doc_id, type_document
  FROM etics.documents
 WHERE (SUBSTR(doc_id, 1, 3) = 'INT' AND type_document <> 'interrogatoire')
    OR (SUBSTR(doc_id, 1, 3) = 'DEC' AND type_document <> 'decision')
UNION ALL
SELECT 'R_DOC_DOCUMENTCLOUDID_02', 'DOCUMENTS', doc_id, doc_id, TO_CHAR(documentcloud_id)
  FROM etics.documents WHERE documentcloud_id IS NULL OR documentcloud_id <= 0 OR documentcloud_id <> TRUNC(documentcloud_id)
UNION ALL
SELECT 'R_DOC_DOCUMENTCLOUDID_03', 'DOCUMENTS', doc_id, doc_id, TO_CHAR(documentcloud_id)
  FROM etics.documents
 WHERE documentcloud_id IN (SELECT documentcloud_id FROM etics.documents GROUP BY documentcloud_id HAVING COUNT(*) > 1)
UNION ALL
SELECT 'R_DOC_TITRE_02', 'DOCUMENTS', doc_id, doc_id, titre
  FROM etics.documents WHERE titre IS NULL OR titre <> TRIM(titre)
UNION ALL
SELECT 'R_DOC_NBPAGES_02', 'DOCUMENTS', doc_id, doc_id, TO_CHAR(nb_pages)
  FROM etics.documents WHERE nb_pages IS NULL OR nb_pages <= 0
UNION ALL
SELECT 'R_DOC_SOURCEDECLAREE_02', 'DOCUMENTS', doc_id, doc_id, source_declaree
  FROM etics.documents WHERE source_declaree <> TRIM(source_declaree)
UNION ALL
SELECT 'R_DOC_URLPAGE_02', 'DOCUMENTS', doc_id, doc_id, url_page
  FROM etics.documents WHERE url_page IS NULL OR NOT REGEXP_LIKE(url_page, '^https://')
UNION ALL
SELECT 'R_DOC_URLPDF_02', 'DOCUMENTS', doc_id, doc_id, url_pdf
  FROM etics.documents WHERE url_pdf IS NULL OR NOT REGEXP_LIKE(url_pdf, '^https://.*\.pdf$')
UNION ALL
SELECT 'R_DOC_FICHIERLOCAL_02', 'DOCUMENTS', doc_id, doc_id, fichier_local
  FROM etics.documents WHERE INSTR(fichier_local, '\') > 0
UNION ALL
SELECT 'R_DOC_FICHIERLOCAL_03', 'DOCUMENTS', doc_id, doc_id, fichier_local
  FROM etics.documents WHERE fichier_local IS NULL OR fichier_local NOT LIKE '%/' || doc_id || '.pdf'
UNION ALL
SELECT 'R_DOC_DATECOLLECTE_02', 'DOCUMENTS', doc_id, doc_id, TO_CHAR(date_collecte, 'YYYY-MM-DD')
  FROM etics.documents WHERE date_collecte IS NULL OR date_collecte > SYSDATE
UNION ALL
SELECT 'R_DOC_METHODEEXTRACTION_02', 'DOCUMENTS', doc_id, doc_id, methode_extraction
  FROM etics.documents
 WHERE methode_extraction IS NULL OR methode_extraction NOT IN ('couche texte du PDF', 'OCR DocumentCloud (PDF scanne)',
       'couche texte du PDF (faible)', 'OCR local tesseract (PDF scanne)')
UNION ALL
SELECT 'R_DOC_NBMOTS_02', 'DOCUMENTS', doc_id, doc_id, TO_CHAR(nb_mots)
  FROM etics.documents WHERE nb_mots IS NULL OR nb_mots < 0
UNION ALL
SELECT 'R_DOC_FORMATTRANSCRIPTION_02', 'DOCUMENTS', doc_id, doc_id, NVL(format_transcription, '(vide)')
  FROM etics.documents
 WHERE type_document = 'interrogatoire' AND exploitable = 1
   AND (format_transcription IS NULL OR format_transcription NOT IN
        ('NOM: texte', 'NOM seul sur sa ligne', 'Q/A', 'aucun locuteur detecte (blocs)',
         'NOM texte (sans deux-points)'))   -- format ajoute le 3 dec. 2026 (OCR local)
UNION ALL
SELECT 'R_DOC_FORMATTRANSCRIPTION_03', 'DOCUMENTS', doc_id, doc_id, format_transcription
  FROM etics.documents WHERE type_document = 'decision' AND format_transcription IS NOT NULL
UNION ALL
SELECT 'R_DOC_NBLOCUTEURS_02', 'DOCUMENTS', d.doc_id, d.doc_id,
       'nb_locuteurs=' || d.nb_locuteurs || ' / LOCUTEURS=' || (SELECT COUNT(*) FROM etics.locuteurs l WHERE l.doc_id = d.doc_id)
  FROM etics.documents d
 WHERE NVL(d.nb_locuteurs, -1) <> (SELECT COUNT(*) FROM etics.locuteurs l WHERE l.doc_id = d.doc_id)
UNION ALL
SELECT 'R_DOC_NBREPLIQUES_02', 'DOCUMENTS', d.doc_id, d.doc_id,
       'nb_repliques=' || d.nb_repliques || ' / REPLIQUES=' || (SELECT COUNT(*) FROM etics.repliques r WHERE r.doc_id = d.doc_id)
  FROM etics.documents d
 WHERE NVL(d.nb_repliques, -1) <> (SELECT COUNT(*) FROM etics.repliques r WHERE r.doc_id = d.doc_id)
UNION ALL
SELECT 'R_DOC_EXPLOITABLE_02', 'DOCUMENTS', doc_id, doc_id, 'nb_mots=' || nb_mots
  FROM etics.documents WHERE exploitable = 1 AND NVL(nb_mots, 0) < 200
UNION ALL
SELECT 'R_DOC_EXPLOITABLE_03', 'DOCUMENTS', d.doc_id, d.doc_id, 'exploitable=0 sans probleme enregistre'
  FROM etics.documents d
 WHERE d.exploitable = 0 AND NOT EXISTS (SELECT 1 FROM etics.problemes_qualite p WHERE p.doc_id = d.doc_id)
-- ============================ LOCUTEURS (7 regles) ============================
UNION ALL
SELECT 'R_LOC_DOCID_02', 'LOCUTEURS', l.doc_id, l.locuteur, d.type_document
  FROM etics.locuteurs l JOIN etics.documents d ON d.doc_id = l.doc_id
 WHERE d.type_document <> 'interrogatoire'
UNION ALL
SELECT 'R_LOC_LOCUTEUR_03', 'LOCUTEURS', doc_id, locuteur, locuteur
  FROM etics.locuteurs WHERE locuteur <> TRIM(locuteur) OR locuteur LIKE '%:'
UNION ALL
-- INCONNU est reserve aux documents decoupes en blocs, et ces documents n'ont que INCONNU
SELECT 'R_LOC_LOCUTEUR_04', 'LOCUTEURS', l.doc_id, l.locuteur, d.format_transcription
  FROM etics.locuteurs l JOIN etics.documents d ON d.doc_id = l.doc_id
 WHERE CASE WHEN l.locuteur = 'INCONNU' THEN 1 ELSE 0 END
    <> CASE WHEN d.format_transcription = 'aucun locuteur detecte (blocs)' THEN 1 ELSE 0 END
UNION ALL
SELECT 'R_LOC_ROLE_02', 'LOCUTEURS', doc_id, locuteur, role
  FROM etics.locuteurs
 WHERE CASE WHEN locuteur = 'INCONNU' THEN 1 ELSE 0 END <> CASE WHEN role = 'inconnu' THEN 1 ELSE 0 END
UNION ALL
SELECT 'R_LOC_NBREPLIQUES_02', 'LOCUTEURS', l.doc_id, l.locuteur,
       'nb_repliques=' || l.nb_repliques || ' / REPLIQUES=' || NVL(r.n, 0)
  FROM etics.locuteurs l
  LEFT JOIN (SELECT doc_id, locuteur, COUNT(*) n, SUM(nb_mots) mots FROM etics.repliques GROUP BY doc_id, locuteur) r
    ON r.doc_id = l.doc_id AND r.locuteur = l.locuteur
 WHERE NVL(l.nb_repliques, -1) <> NVL(r.n, 0)
UNION ALL
SELECT 'R_LOC_NBMOTS_02', 'LOCUTEURS', l.doc_id, l.locuteur,
       'nb_mots=' || l.nb_mots || ' / somme REPLIQUES=' || NVL(r.mots, 0)
  FROM etics.locuteurs l
  LEFT JOIN (SELECT doc_id, locuteur, SUM(nb_mots) mots FROM etics.repliques GROUP BY doc_id, locuteur) r
    ON r.doc_id = l.doc_id AND r.locuteur = l.locuteur
 WHERE NVL(l.nb_mots, -1) <> NVL(r.mots, 0)
UNION ALL
SELECT 'R_LOC_PARTQUESTIONS_02', 'LOCUTEURS', doc_id, locuteur, TO_CHAR(part_questions)
  FROM etics.locuteurs WHERE part_questions IS NULL OR part_questions < 0 OR part_questions > 1
-- ============================ REPLIQUES (10 regles) ============================
UNION ALL
SELECT 'R_REP_REPLIQUEID_02', 'REPLIQUES', doc_id, replique_id, replique_id
  FROM etics.repliques WHERE NOT REGEXP_LIKE(replique_id, '^INT[0-9]{3}_R[0-9]{5}$')
UNION ALL
SELECT 'R_REP_REPLIQUEID_03', 'REPLIQUES', doc_id, replique_id, replique_id
  FROM etics.repliques WHERE SUBSTR(replique_id, 1, INSTR(replique_id, '_R') - 1) <> doc_id
UNION ALL
SELECT 'R_REP_RANG_02', 'REPLIQUES', doc_id, replique_id, TO_CHAR(rang)
  FROM etics.repliques
 WHERE (doc_id, rang) IN (SELECT doc_id, rang FROM etics.repliques GROUP BY doc_id, rang HAVING COUNT(*) > 1)
UNION ALL
-- Suite continue 1..n : le plus petit rang vaut 1 et le plus grand vaut le nombre de repliques (rangs uniques)
SELECT 'R_REP_RANG_03', 'REPLIQUES', doc_id, doc_id, 'min=' || MIN(rang) || ' max=' || MAX(rang) || ' n=' || COUNT(*)
  FROM etics.repliques GROUP BY doc_id HAVING MIN(rang) <> 1 OR MAX(rang) <> COUNT(*) OR COUNT(DISTINCT rang) <> COUNT(*)
UNION ALL
SELECT 'R_REP_ROLE_01', 'REPLIQUES', doc_id, replique_id, NVL(role, '(vide)')
  FROM etics.repliques WHERE role IS NULL OR role NOT IN ('enqueteur', 'interroge', 'inconnu')
UNION ALL
SELECT 'R_REP_ROLE_02', 'REPLIQUES', r.doc_id, r.replique_id, r.role || ' / LOCUTEURS=' || l.role
  FROM etics.repliques r JOIN etics.locuteurs l ON l.doc_id = r.doc_id AND l.locuteur = r.locuteur
 WHERE DECODE(r.role, l.role, 1, 0) = 0
UNION ALL
SELECT 'R_REP_TEXTE_02', 'REPLIQUES', doc_id, replique_id, '(texte vide)'
  FROM etics.repliques WHERE texte IS NULL OR NVL(DBMS_LOB.GETLENGTH(TRIM(texte)), 0) = 0
UNION ALL
-- Mot = suite de caracteres sans espace (espaces Unicode compris, comme le decoupage du script 02)
SELECT 'R_REP_NBMOTS_02', 'REPLIQUES', doc_id, replique_id,
       'nb_mots=' || nb_mots || ' / texte=' ||
       REGEXP_COUNT(texte, '[^[:space:]' || UNISTR('\00A0\1680\2000-\200A\2028\2029\202F\205F\3000\001C-\001F\0085') || ']+')
  FROM etics.repliques
 WHERE nb_mots IS NULL OR nb_mots < 1
    OR nb_mots <> REGEXP_COUNT(texte, '[^[:space:]' || UNISTR('\00A0\1680\2000-\200A\2028\2029\202F\205F\3000\001C-\001F\0085') || ']+')
UNION ALL
SELECT 'R_REP_ESTQUESTION_01', 'REPLIQUES', doc_id, replique_id, TO_CHAR(est_question)
  FROM etics.repliques WHERE est_question IS NULL OR est_question NOT IN (0, 1)
UNION ALL
SELECT 'R_REP_ESTQUESTION_02', 'REPLIQUES', doc_id, replique_id, 'est_question=' || est_question
  FROM etics.repliques
 WHERE (est_question = 1 AND DBMS_LOB.INSTR(texte, '?') = 0)
    OR (est_question = 0 AND DBMS_LOB.INSTR(texte, '?') > 0)
-- ============================ DECISIONS (6 regles) ============================
UNION ALL
SELECT 'R_DEC_DOCID_02', 'DECISIONS', x.doc_id, x.doc_id, d.type_document
  FROM etics.decisions x JOIN etics.documents d ON d.doc_id = x.doc_id
 WHERE d.type_document <> 'decision'
UNION ALL
SELECT 'R_DEC_NATURE_02', 'DECISIONS', doc_id, doc_id, NVL(nature, '(vide)')
  FROM etics.decisions WHERE nature IS NULL OR nature NOT IN ('decision du juge', 'requete d''une partie')
UNION ALL
SELECT 'R_DEC_ISSUEREQUETE_01', 'DECISIONS', doc_id, doc_id, NVL(issue_requete, '(vide)')
  FROM etics.decisions
 WHERE issue_requete IS NULL OR issue_requete NOT IN
       ('accordee', 'rejetee', 'partielle', 'reportee', 'indeterminee', 'sans objet (requete)')
UNION ALL
SELECT 'R_DEC_ISSUEREQUETE_02', 'DECISIONS', doc_id, doc_id, nature || ' / ' || issue_requete
  FROM etics.decisions
 WHERE CASE WHEN nature = 'requete d''une partie' THEN 1 ELSE 0 END
    <> CASE WHEN issue_requete = 'sans objet (requete)' THEN 1 ELSE 0 END
UNION ALL
SELECT 'R_DEC_PHRASECONCLUSION_02', 'DECISIONS', doc_id, doc_id, issue_requete
  FROM etics.decisions
 WHERE issue_requete NOT IN ('indeterminee', 'sans objet (requete)') AND TRIM(phrase_conclusion) IS NULL
UNION ALL
SELECT 'R_DEC_MENTIONNES_02', 'DECISIONS', doc_id, doc_id,
       mentionne_miranda || mentionne_involontaire || mentionne_menaces || mentionne_promesses || mentionne_tromperie
  FROM etics.decisions
 WHERE NVL(mentionne_miranda, -1) NOT IN (0, 1) OR NVL(mentionne_involontaire, -1) NOT IN (0, 1)
    OR NVL(mentionne_menaces, -1) NOT IN (0, 1) OR NVL(mentionne_promesses, -1) NOT IN (0, 1)
    OR NVL(mentionne_tromperie, -1) NOT IN (0, 1)
-- ============================ PROBLEMES_QUALITE (3 regles) ============================
UNION ALL
SELECT 'R_PBQ_PROBLEMEID_02', 'PROBLEMES_QUALITE', doc_id, TO_CHAR(probleme_id), TO_CHAR(probleme_id)
  FROM etics.problemes_qualite WHERE probleme_id <= 0
UNION ALL
SELECT 'R_PBQ_PROBLEME_01', 'PROBLEMES_QUALITE', doc_id, TO_CHAR(probleme_id), NVL(probleme, '(vide)')
  FROM etics.problemes_qualite
 WHERE probleme IS NULL OR probleme NOT IN ('PDF scanne sans texte', 'locuteurs abreges', 'locuteurs non identifies',
       'issue non trouvee', 'passages caviardes', 'texte inexploitable', 'doublon', 'repliques fusionnees',
       'alternance Q/A douteuse')
UNION ALL
SELECT 'R_PBQ_PROBLEME_02', 'PROBLEMES_QUALITE', doc_id, TO_CHAR(probleme_id), probleme
  FROM etics.problemes_qualite
 WHERE (doc_id, probleme) IN (SELECT doc_id, probleme FROM etics.problemes_qualite GROUP BY doc_id, probleme HAVING COUNT(*) > 1);

SET LINESIZE 200 PAGESIZE 100 FEEDBACK OFF
COLUMN regle FORMAT A30
COLUMN table_cible FORMAT A18
COLUMN cle FORMAT A16
COLUMN valeur FORMAT A60

PROMPT
PROMPT === Bilan : les 46 regles (C) et leur nombre de violations (attendu : 0 partout) ===
SELECT r.column_value AS regle, COUNT(v.regle) AS nb_violations
  FROM TABLE(sys.odcivarchar2list(
       'R_DOC_DOCID_03', 'R_DOC_DOCID_04', 'R_DOC_DOCUMENTCLOUDID_02', 'R_DOC_DOCUMENTCLOUDID_03', 'R_DOC_TITRE_02',
       'R_DOC_NBPAGES_02', 'R_DOC_SOURCEDECLAREE_02', 'R_DOC_URLPAGE_02', 'R_DOC_URLPDF_02', 'R_DOC_FICHIERLOCAL_02',
       'R_DOC_FICHIERLOCAL_03', 'R_DOC_DATECOLLECTE_02', 'R_DOC_METHODEEXTRACTION_02', 'R_DOC_NBMOTS_02',
       'R_DOC_FORMATTRANSCRIPTION_02', 'R_DOC_FORMATTRANSCRIPTION_03', 'R_DOC_NBLOCUTEURS_02', 'R_DOC_NBREPLIQUES_02',
       'R_DOC_EXPLOITABLE_02', 'R_DOC_EXPLOITABLE_03',
       'R_LOC_DOCID_02', 'R_LOC_LOCUTEUR_03', 'R_LOC_LOCUTEUR_04', 'R_LOC_ROLE_02', 'R_LOC_NBREPLIQUES_02',
       'R_LOC_NBMOTS_02', 'R_LOC_PARTQUESTIONS_02',
       'R_REP_REPLIQUEID_02', 'R_REP_REPLIQUEID_03', 'R_REP_RANG_02', 'R_REP_RANG_03', 'R_REP_ROLE_01',
       'R_REP_ROLE_02', 'R_REP_TEXTE_02', 'R_REP_NBMOTS_02', 'R_REP_ESTQUESTION_01', 'R_REP_ESTQUESTION_02',
       'R_DEC_DOCID_02', 'R_DEC_NATURE_02', 'R_DEC_ISSUEREQUETE_01', 'R_DEC_ISSUEREQUETE_02',
       'R_DEC_PHRASECONCLUSION_02', 'R_DEC_MENTIONNES_02',
       'R_PBQ_PROBLEMEID_02', 'R_PBQ_PROBLEME_01', 'R_PBQ_PROBLEME_02')) r
  LEFT JOIN etics.v_controles_qualite v ON v.regle = r.column_value
 GROUP BY r.column_value
 ORDER BY COUNT(v.regle) DESC, r.column_value;

PROMPT
PROMPT === Detail des violations (attendu : aucune ligne) ===
SELECT regle, table_cible, doc_id, cle, SUBSTR(valeur, 1, 60) AS valeur
  FROM etics.v_controles_qualite ORDER BY regle, doc_id, cle;
