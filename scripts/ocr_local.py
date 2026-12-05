"""
Projet ETICS - OCR local (tesseract) des interrogatoires scannes.

Pourquoi : l'OCR fourni par DocumentCloud melange souvent les colonnes (nom du locuteur / texte) ; le decoupage en
repliques echoue alors (ex. INT010 : 142 repliques avec DocumentCloud, 968 avec tesseract ; INT039 : blocs sans
locuteurs avec DocumentCloud, enqueteur et interroge retrouves avec tesseract).
Methode : chaque page est rendue en image a 300 dpi (PyMuPDF), puis lue par tesseract en mode "bloc de texte
uniforme" (--psm 6), qui garde l'ordre des lignes "NOM: texte". Plusieurs pages en parallele.

Sortie : documents/ocr_local/<doc_id>.txt (utilise en priorite par 02_extraction_bd.py)
Usage  : ~/venvs/etics/bin/python scripts/ocr_local.py               (tous les interrogatoires scannes, reprise)
         ~/venvs/etics/bin/python scripts/ocr_local.py INT010 INT039 (documents choisis)
"""
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import fitz
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
SORTIE = ROOT / "documents" / "ocr_local"
DPI = 300
PARALLELE = 6


def ocr_page(pdf, i, tmp):
    with fitz.open(pdf) as d:
        img = Path(tmp) / f"p{i:04d}.png"
        d[i].get_pixmap(dpi=DPI).save(img)
    out = subprocess.run(["tesseract", str(img), "stdout", "--psm", "6", "-l", "eng"], capture_output=True, text=True)
    img.unlink()
    return out.stdout


def ocr_document(doc_id, pdf):
    with fitz.open(pdf) as d:
        n = len(d)
    with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(PARALLELE) as ex:
        pages = list(ex.map(lambda i: ocr_page(pdf, i, tmp), range(n)))
    (SORTIE / f"{doc_id}.txt").write_text("\n".join(pages), encoding="utf-8")
    return n, sum(len(p.split()) for p in pages)


def main():
    SORTIE.mkdir(exist_ok=True)
    cat = pd.read_csv(ROOT / "documents" / "catalogue_documents.csv")
    if len(sys.argv) > 1:
        docs = cat[cat.doc_id.isin(sys.argv[1:])]
    else:
        d = pd.read_csv(ROOT / "bd" / "documents.csv")
        scannes = d[(d.type_document == "interrogatoire") & d.methode_extraction.str.contains("DocumentCloud")]
        docs = cat[cat.doc_id.isin(scannes.doc_id)]
    for c in docs.itertuples():
        if (SORTIE / f"{c.doc_id}.txt").exists() and len(sys.argv) == 1:
            print(f"{c.doc_id} deja fait")
            continue
        n, mots = ocr_document(c.doc_id, ROOT / c.fichier_local)
        print(f"{c.doc_id} : {n} pages, {mots} mots", flush=True)


if __name__ == "__main__":
    main()
