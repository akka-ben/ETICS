-- Projet ETICS - liste des locuteurs avec les noms abimes par l'OCR regroupes.
-- Lecture seule : cette requete ne modifie aucune table. SQL Developer : curseur dedans, puis Cmd+Entree.
-- Regroupe 10 noms abimes (ex. RUMP et UMP -> CRUMP) et retire 5 faux locuteurs (en-tetes, bruit)
-- ainsi que les 4 documents sans locuteur reconnu (INCONNU).
SELECT doc_id, nom, role_final, SUM(nb_repliques) nb_repliques, SUM(nb_mots) nb_mots
  FROM (SELECT l.doc_id, r.role_final, l.nb_repliques, l.nb_mots,
               CASE l.doc_id || ' ' || l.locuteur
                 WHEN 'INT001 Q1'           THEN 'Q'
                 WHEN 'INT002 R W'          THEN 'RW'
                 WHEN 'INT019 FRATPONT'     THEN 'FRAIPONT'
                 WHEN 'INT023 RUMP'         THEN 'CRUMP'
                 WHEN 'INT023 UMP'          THEN 'CRUMP'
                 WHEN 'INT023 AWLER'        THEN 'LAWLER'
                 WHEN 'INT023 WLER'         THEN 'LAWLER'
                 WHEN 'INT029 LOME KLOKEID' THEN 'LORNE KLOKEID'
                 WHEN 'INT029 LOME KROKEID' THEN 'LORNE KLOKEID'
                 WHEN 'INT029 DAMIAN BANON' THEN 'DAMIAN BARRON'
                 ELSE l.locuteur
               END nom
          FROM etics.locuteurs l
          JOIN etics.roles_llm r ON r.doc_id = l.doc_id AND r.locuteur = l.locuteur
         WHERE l.locuteur <> 'INCONNU'
           AND l.doc_id || ' ' || l.locuteur NOT IN
               ('INT015 SWORN STATEMENT OF', 'INT016 FILE NAME', 'INT028 PAUSE', 'INT029 DR', 'INT032 A'))
 GROUP BY doc_id, nom, role_final
 ORDER BY doc_id, nb_repliques DESC;
