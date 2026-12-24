"""Réglages communs à tout le projet.

Un seul endroit à modifier. Les mêmes valeurs sont utilisées pour tous les modèles
(condition du dossier de conception : "mêmes paramètres, même machine").
"""
from pathlib import Path

RACINE = Path(__file__).resolve().parent
DATA = RACINE / "data"
CHUNKS_JSON = DATA / "chunks.json"      # produit par ingest.py
INDEX_NPZ = DATA / "index.npz"          # produit par retrieve.py build
QUESTIONS_CSV = RACINE / "questions.csv"
JOURNAL_CSV = RACINE / "journal.csv"

# Les 4 modèles du dossier de conception (2 "avancés", 2 "légers")
MODELES = ["qwen3:4b", "ministral-3:3b", "qwen3:8b", "ministral-3:8b"]

EMBED_MODEL = "bge-m3"   # modèle d'embeddings (multilingue, bon en français)
TOP_K = 4                # nombre de passages donnés au LLM
TEMPERATURE = 0.3        # > 0 pour que les 3 essais puissent différer, mais faible
NUM_CTX = 8192           # taille de contexte demandée à Ollama
THINK = False            # mode "réflexion" de Qwen3 : MÊME réglage pour tous, à noter dans le dossier

# Seuil d'abstention sur la similarité du meilleur passage (None = désactivé).
# À faire varier pour la sous-question 4 (quel seuil réduit le plus les erreurs critiques).
SEUIL_SCORE = None

# Excel en français lit mieux le point-virgule
DELIMITEUR = ";"
