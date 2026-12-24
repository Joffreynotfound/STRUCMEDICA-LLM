"""Accès à Ollama (embeddings et génération).

Si la variable d'environnement RAG_FAKE=1 est définie, on utilise de faux modèles :
cela permet de tester tout le pipeline sans Ollama (la qualité des réponses n'a alors
aucun sens, seul le fonctionnement du code est vérifié).
"""
import hashlib
import os
import re
import time
import unicodedata

import numpy as np

from config import EMBED_MODEL, NUM_CTX, TEMPERATURE, THINK

FAKE = os.environ.get("RAG_FAKE") == "1"


# ---------- embeddings ----------
def embed(textes, taille_lot=8):
    """Renvoie un tableau (n, dim) de vecteurs normalisés."""
    if FAKE:
        vecs = np.array([_fake_vecteur(t) for t in textes], dtype=np.float32)
    else:
        import ollama
        sortie = []
        for i in range(0, len(textes), taille_lot):
            lot = textes[i:i + taille_lot]
            rep = ollama.embed(model=EMBED_MODEL, input=lot)
            sortie.extend(rep["embeddings"])
        vecs = np.array(sortie, dtype=np.float32)
    normes = np.linalg.norm(vecs, axis=1, keepdims=True)
    normes[normes == 0] = 1.0
    return vecs / normes


def _sans_accents(t):
    return "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn")


def _fake_vecteur(texte, dim=512):
    v = np.zeros(dim, dtype=np.float32)
    for mot in re.findall(r"\w{3,}", _sans_accents(texte.lower())):
        h = int(hashlib.md5(mot.encode()).hexdigest(), 16)
        v[h % dim] += 1.0
    return v


# ---------- génération ----------
def chat(modele, messages):
    """Renvoie {"texte", "tokens_prompt", "tokens_reponse"}. Lève une exception en cas d'échec."""
    if FAKE:
        return _fake_chat(messages)
    import ollama
    options = {"temperature": TEMPERATURE, "num_ctx": NUM_CTX}
    try:
        rep = ollama.chat(model=modele, messages=messages, options=options, think=THINK)
    except Exception:
        # modèle ou version d'Ollama qui n'accepte pas le paramètre "think" : on réessaie sans
        rep = ollama.chat(model=modele, messages=messages, options=options)
    texte = rep["message"]["content"] or ""
    texte = re.sub(r"<think>.*?</think>", "", texte, flags=re.S).strip()
    return {
        "texte": texte,
        "tokens_prompt": rep.get("prompt_eval_count") or 0,
        "tokens_reponse": rep.get("eval_count") or 0,
    }


def echauffer(modele):
    """Un appel court non enregistré : charge le modèle en mémoire pour que le premier
    chrono ne contienne pas le temps de chargement."""
    if FAKE:
        return
    try:
        chat(modele, [{"role": "user", "content": "Dis seulement : prêt."}])
    except Exception as e:  # on ne bloque pas la campagne pour ça
        print(f"  (échauffement de {modele} échoué : {e})")


def _fake_chat(messages):
    time.sleep(0.01)
    user = messages[-1]["content"]
    passages = re.findall(r"\[p\.(\d+)\]", user)
    if not passages:
        texte = "INFORMATION ABSENTE DU RAPPORT"
    else:
        texte = f"(réponse simulée) d'après le passage le plus proche [p.{passages[0]}]"
    return {"texte": texte, "tokens_prompt": len(user) // 4, "tokens_reponse": len(texte) // 4}
