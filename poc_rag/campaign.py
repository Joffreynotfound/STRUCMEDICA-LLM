"""Étape 4 : la campagne de mesures -> journal.csv (partie de Joffrey).

    python campaign.py                          # 4 modèles x toutes les questions x 3 essais
    python campaign.py --limite 2 --essais 1    # petit test rapide
    python campaign.py --modeles qwen3:8b --mode sans_citations

- Les colonnes automatiques sont remplies par le script.
- Les colonnes de JUGEMENT (correcte, citation_ok, erreur_critique, abstention, observations)
  sont laissées vides : c'est le travail de Jedcy, à la main, dans Excel.
- Le script peut être interrompu et relancé : les lignes déjà faites ne sont pas refaites.
- Les modèles sont passés l'un après l'autre (chaque modèle est chargé une seule fois) et un
  appel d'échauffement non enregistré précède chaque modèle, pour que le chrono soit comparable.
"""
import argparse
import csv
import re
from datetime import datetime

from backends import echauffer
from config import DELIMITEUR, JOURNAL_CSV, MODELES, QUESTIONS_CSV
from rag import repondre

AUTO = ["horodatage", "modele", "mode", "question_id", "essai", "latence_s", "tokens_prompt",
        "tokens_reponse", "succes", "pages_recuperees", "reponse", "pages_citees",
        "abstention_auto", "citation_ok_auto"]
JUGEMENT = ["correcte", "citation_ok", "erreur_critique", "abstention", "observations"]
COLONNES = AUTO + JUGEMENT


def _nombres(texte):
    return sorted({int(n) for n in re.findall(r"\d+", texte or "")})


def lire_questions(chemin):
    with open(chemin, encoding="utf-8-sig", newline="") as f:
        debut = f.readline()
        f.seek(0)
        delim = ";" if debut.count(";") >= debut.count(",") else ","
        lignes = [l for l in csv.DictReader(f, delimiter=delim) if (l.get("question") or "").strip()]
    if not lignes:
        raise SystemExit(f"Aucune question dans {chemin}. Remplir le fichier (voir README).")
    return lignes


def deja_faits():
    if not JOURNAL_CSV.exists():
        return set()
    with open(JOURNAL_CSV, encoding="utf-8-sig", newline="") as f:
        return {(l["modele"], l["mode"], l["question_id"], l["essai"])
                for l in csv.DictReader(f, delimiter=DELIMITEUR)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--modeles", nargs="+", default=MODELES)
    ap.add_argument("--mode", choices=["complet", "sans_citations", "sans_abstention"], default="complet")
    ap.add_argument("--essais", type=int, default=3)
    ap.add_argument("--questions", default=str(QUESTIONS_CSV))
    ap.add_argument("--limite", type=int, default=None, help="ne garder que les N premières questions")
    a = ap.parse_args()

    questions = lire_questions(a.questions)[: a.limite]
    faits = deja_faits()
    nouveau = not JOURNAL_CSV.exists()
    total = len(a.modeles) * len(questions) * a.essais
    n = 0

    with open(JOURNAL_CSV, "a", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLONNES, delimiter=DELIMITEUR)
        if nouveau:
            w.writeheader()
        for modele in a.modeles:
            print(f"\n== {modele} ==")
            echauffer(modele)
            for q in questions:
                attendues = _nombres(q.get("pages_sources"))
                for essai in range(1, a.essais + 1):
                    n += 1
                    cle = (modele, a.mode, q["id"], str(essai))
                    if cle in faits:
                        continue
                    r = repondre(q["question"], modele, a.mode)
                    citees = r["pages_citees"]
                    # aide au jugement : toutes les pages citées sont dans les pages attendues
                    if attendues and citees:
                        citation_auto = "oui" if set(citees) <= set(attendues) else "non"
                    else:
                        citation_auto = ""
                    ligne = {
                        "horodatage": datetime.now().isoformat(timespec="seconds"),
                        "modele": modele, "mode": a.mode, "question_id": q["id"], "essai": essai,
                        "latence_s": str(r["latence_s"]).replace(".", ","),
                        "tokens_prompt": r["tokens_prompt"], "tokens_reponse": r["tokens_reponse"],
                        "succes": "succes" if r["succes"] else "echec",
                        "pages_recuperees": ",".join(map(str, r["pages_recuperees"])),
                        "reponse": r["reponse"] or r["erreur"],
                        "pages_citees": ",".join(map(str, citees)),
                        "abstention_auto": "oui" if r["abstention_auto"] else "non",
                        "citation_ok_auto": citation_auto,
                    }
                    w.writerow(ligne)
                    f.flush()
                    print(f"[{n}/{total}] {q['id']} essai {essai} : {ligne['succes']}, {r['latence_s']} s")
    print(f"\nTerminé. Résultats dans {JOURNAL_CSV}")


if __name__ == "__main__":
    main()
