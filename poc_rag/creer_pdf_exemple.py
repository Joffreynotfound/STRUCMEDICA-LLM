"""Crée un PDF d'exemple FICTIF de 3 pages (avec un tableau) pour tester l'installation
sans avoir le vrai rapport : python creer_pdf_exemple.py -> data/exemple.pdf
Les valeurs sont inventées, elles ne servent qu'à vérifier que le code marche."""
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib import colors

from config import DATA

DATA.mkdir(exist_ok=True)
s = getSampleStyleSheet()
doc = SimpleDocTemplate(str(DATA / "exemple.pdf"), pagesize=A4)
el = [
    Paragraph("Rapport d'inspection (EXEMPLE FICTIF) - Mur de soutènement en béton armé", s["Title"]),
    Paragraph("1. Description de l'ouvrage", s["Heading2"]),
    Paragraph("Le mur de soutènement mesure 42 m de long et 4,5 m de haut. Il a été construit en 1998. "
              "La classe d'exposition retenue à la conception est XC4. L'inspection visuelle a eu lieu "
              "le 12 mars 2026.", s["Normal"]),
    PageBreak(),
    Paragraph("2. Observations", s["Heading2"]),
    Paragraph("Trois fissures ont été relevées sur le parement côté route. Leurs caractéristiques "
              "sont données dans le tableau ci-dessous.", s["Normal"]),
    Spacer(1, 12),
]
t = Table([["Fissure", "Localisation", "Ouverture (mm)", "Longueur (m)"],
           ["F1", "Travée 2, mi-hauteur", "0,2", "1,5"],
           ["F2", "Travée 5, base", "0,6", "3,2"],
           ["F3", "Travée 7, haut", "0,3", "0,9"]])
t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.5, colors.black)]))
el += [t, PageBreak(),
       Paragraph("3. Conclusions", s["Heading2"]),
       Paragraph("La fissure F2 dépasse l'ouverture admissible de 0,3 mm retenue pour la classe XC4 "
                 "et doit faire l'objet d'un suivi mensuel. Les fissures F1 et F3 sont jugées stables. "
                 "Une injection de résine est recommandée pour F2.", s["Normal"])]
doc.build(el)
print("Écrit :", DATA / "exemple.pdf")
