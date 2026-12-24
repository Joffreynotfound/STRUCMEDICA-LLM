# POC RAG – rapport de structure béton

Pipeline minimal : PDF → morceaux par page → embeddings → recherche → réponse citée ou abstention → `journal.csv`.

## 1. Installation (une seule fois, sur le PC qui fera tourner les modèles)

1. Installer Python 3.10 ou plus récent et Ollama (https://ollama.com).
2. Dans ce dossier : `pip install -r requirements.txt`
3. Télécharger les modèles (long, à faire avec une bonne connexion) :
   ```
   ollama pull bge-m3
   ollama pull qwen3:4b
   ollama pull ministral-3:3b
   ollama pull qwen3:8b
   ollama pull ministral-3:8b
   ```
4. Vérifier qu'Ollama tourne (l'application ouverte, ou `ollama serve`).

## 2. Tester sans rien (mode simulé, sans Ollama)

```
python creer_pdf_exemple.py          # crée data/exemple.pdf (rapport FICTIF)
set RAG_FAKE=1                       # Windows (sous Mac/Linux : export RAG_FAKE=1)
python ingest.py data/exemple.pdf
python retrieve.py build
python rag.py "Quelle est l'ouverture de la fissure F2 ?"
python campaign.py --questions questions_exemple.csv --essais 1
```
En mode simulé les réponses n'ont aucun sens : ça vérifie seulement que le code tourne. Supprimer ensuite `journal.csv`, puis retirer la variable (`set RAG_FAKE=`).

## 3. Utilisation réelle

```
python ingest.py data/rapport.pdf        # 1. découpage (Jedcy)
python retrieve.py build                 # 2. embeddings (Jedcy)
python rag.py "ma question" --modele qwen3:8b     # 3. un essai à la main (Joffrey)
python campaign.py                       # 4. campagne complète -> journal.csv (Joffrey)
```
Remplir d'abord `questions.csv` (séparateur `;`) : `id;question;reponse_attendue;pages_sources;type`
avec `type` = `avec_reponse`, `sans_reponse` ou `piegee`. Pour plusieurs pages : `12,14`.

Variantes pour H2 et H3 (sur un échantillon) : `python campaign.py --mode sans_citations` et `--mode sans_abstention`.

## 4. Le "contrat" entre Joffrey et Jedcy : `data/chunks.json`

```json
{"source": "rapport.pdf", "strategie": "page", "nb_pages": 40, "pages_sans_texte": [],
 "chunks": [{"id": "p12-t1", "source": "rapport.pdf", "page": 12, "type": "tableau", "text": "..."}]}
```
`type` vaut `texte` ou `tableau`. Les tableaux restent entiers. Si une page est un scan (aucun texte), elle apparaît dans `pages_sans_texte` : il faudra une OCR pour elle.

## 5. Le journal (`journal.csv`, ouvrable dans Excel)

Colonnes remplies par le script : horodatage, modèle, mode, question, essai, latence, tokens, succès/échec, pages récupérées, réponse, pages citées, `abstention_auto`, `citation_ok_auto`.
Colonnes à remplir à la main (Jedcy) : `correcte`, `citation_ok`, `erreur_critique`, `abstention`, `observations`.
`citation_ok_auto` n'est qu'une aide (pages citées ⊂ pages attendues) : le jugement fait foi dans `citation_ok`.
La campagne peut être interrompue et relancée : les lignes déjà faites sont conservées.

## 6. Réglages (`config.py`)

Modèles, top-k, température, taille de contexte, mode "réflexion" de Qwen3 (`THINK`), seuil d'abstention (`SEUIL_SCORE`). Ne pas les changer entre deux modèles comparés.

## 7. Ce qui n'est pas fait

Étiquetage observé/dérivé/hypothèse, interface Streamlit, tests d'injection de prompt, OCR des scans, mesure d'énergie (le temps et les tokens servent de proxy).

## Rapport réel (Ginger-CEBTP, A41N)

- Copier le rapport (confidentiel, non versionné) dans `data/rapport.pdf` avant de lancer `ingest.py`.

- `questions.csv` contient les 10 questions (7 avec réponse, 1 piégée, 2 sans réponse). **Les réponses attendues sont à faire valider** par Joffrey et l'experte avant la campagne (surtout Q5 : une seule fissure a une ouverture indiquée, 0,3 mm).
- Les pages 9 à 13 du rapport sont 5 fiches de visite identiques. `ingest.py` n'en garde qu'une (sinon elles remplissent les 4 passages retrouvés). Pour comparer, relancer avec `--garder-doublons`.
- Seule la page 2 est sans texte. Environ 40 pages sont des plans et des photos : sans importance pour ces questions.
- Pas testé avec les vrais modèles Ollama : faire d'abord `python retrieve.py build`, puis regarder `pages_recuperees` pour Q1 à Q7.
