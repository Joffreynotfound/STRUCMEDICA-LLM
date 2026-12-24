"""Étape 1 : extraction du PDF et découpage (partie de Jedcy).

Usage :
    python ingest.py data/rapport.pdf                      # un morceau par page (+ un par tableau)
    python ingest.py data/rapport.pdf --strategie paragraphe   # morceaux plus petits

Sortie : data/chunks.json (le "contrat" avec Joffrey, voir README).
Chaque morceau garde la page d'où il vient, ce qui permet de citer ensuite [p.N].
Les tableaux sont gardés ENTIERS dans un seul morceau (un découpage à longueur fixe
sépare une valeur de son en-tête de colonne, ce qui fausse les réponses).
"""
import argparse
import difflib
import json
import re
from pathlib import Path

import pymupdf

from config import CHUNKS_JSON, DATA


def _nettoyer(texte):
    return "\n".join(l.strip() for l in texte.splitlines() if l.strip())


def _tableau_en_texte(table):
    lignes = []
    for ligne in table.extract():
        cellules = [(c or "").replace("\n", " ").strip() for c in ligne]
        if any(cellules):
            lignes.append(" | ".join(cellules))
    return "\n".join(lignes)


def _empreinte(texte):
    """Texte sans années, numéros de page romains ni espaces."""
    t = re.sub(r"\b(19|20)\d{2}\b", "", texte)
    t = re.sub(r"\b[IVXL]{1,6}\b", "", t)
    return re.sub(r"\s+", " ", t).strip().lower()


def dedoublonner(chunks, seuil=0.98):
    """Garde un seul exemplaire des morceaux de texte quasi identiques (ex. fiches de visite annuelle
    vierges répétées sur plusieurs pages, qui ne diffèrent que par l'année et le numéro de page).
    Sinon elles remplissent les top-k et chassent les vrais passages.
    Le morceau gardé note les autres pages dans 'pages_identiques'."""
    gardes, retires = [], []
    for c in chunks:
        emp = _empreinte(c["text"])
        doublon = None
        if len(c["text"]) > 200:
            for g in gardes:
                if g["page"] != c["page"] and g.get("_emp") and abs(len(g["_emp"]) - len(emp)) < 20 \
                        and difflib.SequenceMatcher(None, g["_emp"], emp).ratio() >= seuil:
                    doublon = g
                    break
        if doublon:
            doublon.setdefault("pages_identiques", []).append(c["page"])
            retires.append(c["page"])
        else:
            c["_emp"] = emp
            gardes.append(c)
    for g in gardes:
        g.pop("_emp", None)
    return gardes, retires


def extraire(pdf, strategie="page", max_car=1200):
    doc = pymupdf.open(pdf)
    nom = Path(pdf).name
    chunks, pages_sans_texte = [], []

    for num, page in enumerate(doc, start=1):
        try:
            tables = page.find_tables().tables
        except Exception:
            tables = []
        zones = [pymupdf.Rect(t.bbox) for t in tables]

        # paragraphes hors tableaux
        blocs = []
        for b in page.get_text("blocks", sort=True):
            if b[6] != 0:  # 0 = bloc de texte (les images sont ignorées)
                continue
            centre = pymupdf.Point((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)
            if any(centre in z for z in zones):
                continue
            txt = _nettoyer(b[4])
            if txt:
                blocs.append(txt)

        if strategie == "page":
            groupes = ["\n\n".join(blocs)] if blocs else []
        else:  # "paragraphe" : on regroupe les paragraphes jusqu'à max_car caractères
            groupes, courant = [], ""
            for b in blocs:
                if courant and len(courant) + len(b) > max_car:
                    groupes.append(courant)
                    courant = b
                else:
                    courant = f"{courant}\n\n{b}" if courant else b
            if courant:
                groupes.append(courant)

        n_page = 0
        for i, g in enumerate(groupes, start=1):
            chunks.append({"id": f"p{num}-x{i}", "source": nom, "page": num, "type": "texte", "text": g})
            n_page += len(g)
        for j, t in enumerate(tables, start=1):
            txt = _tableau_en_texte(t)
            if txt:
                chunks.append({"id": f"p{num}-t{j}", "source": nom, "page": num, "type": "tableau", "text": txt})
                n_page += len(txt)

        if n_page < 20:
            pages_sans_texte.append(num)

    return {
        "source": nom,
        "strategie": strategie,
        "nb_pages": len(doc),
        "pages_sans_texte": pages_sans_texte,
        "chunks": chunks,
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pdf")
    ap.add_argument("--strategie", choices=["page", "paragraphe"], default="page")
    ap.add_argument("--sortie", default=str(CHUNKS_JSON))
    ap.add_argument("--garder-doublons", action="store_true",
                    help="ne pas retirer les pages identiques (pour comparer avec/sans)")
    a = ap.parse_args()

    res = extraire(a.pdf, a.strategie)
    res["doublons_retires"] = []
    if not a.garder_doublons:
        res["chunks"], res["doublons_retires"] = dedoublonner(res["chunks"])
    DATA.mkdir(exist_ok=True)
    Path(a.sortie).write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")

    nb_tab = sum(1 for c in res["chunks"] if c["type"] == "tableau")
    print(f"{res['source']} : {res['nb_pages']} pages -> {len(res['chunks'])} morceaux "
          f"({nb_tab} tableaux), stratégie '{a.strategie}'. Écrit dans {a.sortie}")
    if res["doublons_retires"]:
        print(f"Pages identiques retirées de l'index : {sorted(set(res['doublons_retires']))} "
              f"(un exemplaire gardé ; à mentionner dans le dossier, option --garder-doublons pour comparer).")
    if res["pages_sans_texte"]:
        print(f"ATTENTION : pages sans texte lisible {res['pages_sans_texte']} "
              f"(scan ? il faudra une OCR pour ces pages).")


if __name__ == "__main__":
    main()
