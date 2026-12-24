"""Étape 2 : base vectorielle et recherche des passages (partie de Jedcy).

    python retrieve.py build                  # calcule les embeddings de data/chunks.json
    python retrieve.py "ma question ?"        # affiche les passages les plus proches

Pour un seul rapport (quelques dizaines de pages), une simple matrice de vecteurs dans un
fichier suffit : pas de serveur, rien à installer, très sobre. Si le projet grossit,
on pourra remplacer ce fichier par Chroma ou pgvector sans changer chercher().
"""
import json
import sys

import numpy as np

from backends import embed
from config import CHUNKS_JSON, INDEX_NPZ, SEUIL_SCORE, TOP_K

_cache = {}


def construire_index():
    chunks = json.loads(CHUNKS_JSON.read_text(encoding="utf-8"))["chunks"]
    textes = [c["text"] for c in chunks]
    print(f"Calcul des embeddings de {len(textes)} morceaux...")
    vecs = embed(textes)
    np.savez(INDEX_NPZ, vecs=vecs)
    _cache.clear()
    print(f"Index écrit dans {INDEX_NPZ} ({vecs.shape[0]} vecteurs de dimension {vecs.shape[1]})")


def _charger():
    if "vecs" not in _cache:
        chunks = json.loads(CHUNKS_JSON.read_text(encoding="utf-8"))["chunks"]
        vecs = np.load(INDEX_NPZ)["vecs"]
        if len(chunks) != len(vecs):
            raise RuntimeError("chunks.json et index.npz ne correspondent plus : relancer 'python retrieve.py build'.")
        _cache["chunks"], _cache["vecs"] = chunks, vecs
    return _cache["chunks"], _cache["vecs"]


def chercher(question, k=TOP_K):
    """Renvoie les k passages les plus proches : [{"chunk": {...}, "score": 0.73}, ...]"""
    chunks, vecs = _charger()
    q = embed([question])[0]
    scores = vecs @ q
    ordre = np.argsort(-scores)[:k]
    return [{"chunk": chunks[i], "score": float(scores[i])} for i in ordre]


def sous_le_seuil(passages, seuil=SEUIL_SCORE):
    """True si le meilleur passage est trop peu proche de la question (abstention par seuil)."""
    return seuil is not None and (not passages or passages[0]["score"] < seuil)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
    elif sys.argv[1] == "build":
        construire_index()
    else:
        for r in chercher(" ".join(sys.argv[1:])):
            c = r["chunk"]
            print(f"\n--- page {c['page']} ({c['type']}) score {r['score']:.3f} ---")
            print(c["text"][:500])
