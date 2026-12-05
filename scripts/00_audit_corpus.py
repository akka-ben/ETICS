"""Audit local du catalogue et des fichiers sources, sans acces reseau.

Usage : python3 scripts/00_audit_corpus.py
Sorties : documents/audit_corpus.csv et documents/audit_corpus.md.
Le statut historique de collecte est distingue de la disponibilite locale.
"""
import csv
import hashlib
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "documents"


def main():
    with (DOCS / "catalogue_documents.csv").open(encoding="utf-8-sig", newline="") as stream:
        catalogue = list(csv.DictReader(stream))
    ids = Counter(row["doc_id"] for row in catalogue)
    source_ids = Counter(row["documentcloud_id"] for row in catalogue)
    hashes = defaultdict(list)
    rows = []
    for item in catalogue:
        doc_id = item["doc_id"]
        relative = item["fichier_local"].replace("\\", "/")
        pdf = ROOT / relative if relative else None
        ocr = DOCS / "ocr_documentcloud" / f"{doc_id}.txt"
        pdf_status = "absent"
        if pdf and pdf.is_file():
            with pdf.open("rb") as stream:
                signature = stream.read(5)
            pdf_status = "present" if signature == b"%PDF-" else "vide ou signature invalide"
        text = ocr.read_text(encoding="utf-8", errors="replace") if ocr.is_file() else ""
        ocr_status = "absent" if not ocr.is_file() else "present" if text.strip() else "vide"
        digest = hashlib.sha256(text.encode("utf-8")).hexdigest() if text.strip() else ""
        if digest:
            hashes[digest].append(doc_id)
        rows.append({
            "doc_id": doc_id, "type_document": item["type_document"],
            "statut_collecte_historique": item["statut"],
            "fichier_pdf_normalise": relative, "pdf_local": pdf_status,
            "ocr_local": ocr_status, "ocr_nb_caracteres": len(text),
            "ocr_sha256": digest,
            "doc_id_unique": ids[doc_id] == 1,
            "source_id_unique": source_ids[item["documentcloud_id"]] == 1,
        })
    with (DOCS / "audit_corpus.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    duplicates = [group for group in hashes.values() if len(group) > 1]
    report = ["# Audit local du corpus", "",
              "Le statut du catalogue decrit une collecte historique, pas la presence des fichiers sur cette machine.", "",
              "Les PDF sont volontairement exclus du depot Git par documents/pdf/ dans .gitignore. Leur absence apres clonage est attendue, pas une erreur de collecte. Pour les recuperer, lancer python3 scripts/01_collecte_documents.py depuis le dossier Projet_Etics_BD (voir README).", "",
              f"- Documents : {len(rows)}",
              f"- Types : {dict(Counter(row['type_document'] for row in rows))}",
              f"- PDF locaux : {dict(Counter(row['pdf_local'] for row in rows))}",
              f"- OCR locaux : {dict(Counter(row['ocr_local'] for row in rows))}",
              f"- OCR absents ou vides : {[row['doc_id'] for row in rows if row['ocr_local'] != 'present']}",
              f"- Identifiants document dupliques : {[key for key, count in ids.items() if count > 1]}",
              f"- Identifiants source dupliques : {[key for key, count in source_ids.items() if count > 1]}",
              f"- OCR strictement identiques (SHA-256) : {duplicates}", "",
              "Les doublons de texte sont des candidats a examiner dans les sources avant toute suppression.",
              "Les chemins Windows sont normalises pour cet audit ; le catalogue original est conserve.", ""]
    (DOCS / "audit_corpus.md").write_text("\n".join(report), encoding="utf-8")
    print("\n".join(report))


if __name__ == "__main__":
    main()
