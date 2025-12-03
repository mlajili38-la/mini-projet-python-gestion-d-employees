import sys
import os
import pickle
import subprocess
import datetime
import re

from PyQt5 import QtWidgets, uic, QtGui
from PyQt5.QtCore import QTimer
fichier = "employes.bin"
historique_fichier = "historique.log"
page = 0
taille_page = 10  
seuil_alerte_salaire = 5000 
def charger_employes(fichier):
    if os.path.exists(fichier):
        with open(fichier, "rb") as f:
            return pickle.load(f)
    return []

def sauvegarder_employes(fichier, employes):
    with open(fichier, "wb") as f:
        pickle.dump(employes, f)

def enregistrer_historique(action, emp):
    timestamp = datetime.datetime.now().isoformat(sep=' ', timespec='seconds')
    with open(historique_fichier, "a", encoding="utf-8") as hf:
        hf.write(f"{timestamp} - {action} - {emp}\n")
nom_prenom_pattern = re.compile(r"^[A-Za-zÀ-ÿ \-']+$")

def valider_nom_prenom(s):
    return bool(nom_prenom_pattern.match(s))
def couleur_selon_poste(poste):
    p = poste.lower()
    if "directeur" in p or "manager" in p:
        return QtGui.QColor("#ffdddd")
    if "développeur" in p or "developpeur" in p or "dev" in p:
        return QtGui.QColor("#ddeeff")
    if "technicien" in p:
        return QtGui.QColor("#ddffdd")
    if "designer" in p:
        return QtGui.QColor("#fff0cc")
    return QtGui.QColor("#f7f7f7")

def afficher_employes():
    global page, taille_page
    fen_acc.tab.clear()
    fen_acc.tab.setSortingEnabled(False)
    debut = page * taille_page
    fin = debut + taille_page
    for emp in employes[debut:fin]:
        item = QtWidgets.QTreeWidgetItem([
            str(emp["id"]), emp["nom"], emp["prenom"], emp["poste"], f"{emp['salaire']:.2f}"
        ])
        color = couleur_selon_poste(emp["poste"])
        for col in range(5):
            item.setBackground(col, color)
        fen_acc.tab.addTopLevelItem(item)
    fen_acc.tab.setSortingEnabled(True)
    try:
        fen_acc.labelPage.setText(f"Page {page+1} / {max(1, ((len(employes)-1)//taille_page)+1)}")
    except Exception:
        pass

def page_suivante():
    global page
    if (page + 1) * taille_page < len(employes):
        page += 1
        afficher_employes()

def page_precedente():
    global page
    if page > 0:
        page -= 1
        afficher_employes()
def selection_employe():
    items = fen_acc.tab.selectedItems()
    if not items:
        QtWidgets.QMessageBox.warning(fen_acc, "Erreur", "Veuillez sélectionner un employé !")
        return None
    it = items[0]
    try:
        return {
            "id": int(it.text(0)),
            "nom": it.text(1),
            "prenom": it.text(2),
            "poste": it.text(3),
            "salaire": float(it.text(4).replace(",", "."))
        }
    except Exception:
        QtWidgets.QMessageBox.warning(fen_acc, "Erreur", "Données de l'employé invalides.")
        return None


def ajouter_employe():
    try:
        id_val = int(fen_aj.lineEdit_id.text().strip())
    except Exception:
        QtWidgets.QMessageBox.warning(fen_aj, "Erreur", "L'ID doit être un entier.")
        return

    nom = fen_aj.lineEdit_nom.text().strip()
    prenom = fen_aj.lineEdit_prenom.text().strip()
    poste = fen_aj.lineEdit_poste.text().strip()
    try:
        salaire = float(fen_aj.lineEdit_salaire.text().strip())
    except Exception:
        QtWidgets.QMessageBox.warning(fen_aj, "Erreur", "Le salaire doit être un nombre.")
        return

    if not (nom and prenom and poste):
        QtWidgets.QMessageBox.warning(fen_aj, "Erreur", "Tous les champs sont obligatoires.")
        return
    if not valider_nom_prenom(nom) or not valider_nom_prenom(prenom):
        QtWidgets.QMessageBox.warning(fen_aj, "Erreur", "Nom / Prénom: caractères invalides.")
        return
    if salaire <= 0:
        QtWidgets.QMessageBox.warning(fen_aj, "Erreur", "Le salaire doit être positif.")
        return
    if any(e['id'] == id_val for e in employes):
        QtWidgets.QMessageBox.warning(fen_aj, "Erreur", "Cet ID existe déjà.")
        return

    emp = {"id": id_val, "nom": nom, "prenom": prenom, "poste": poste, "salaire": salaire}
    employes.append(emp)
    sauvegarder_employes(fichier, employes)
    enregistrer_historique("Ajout", emp)
    afficher_employes()

    if salaire > seuil_alerte_salaire:
        QtWidgets.QMessageBox.warning(fen_aj, "Alerte salaire", f"⚠️ Salaire élevé : {salaire:.2f}")

    QtWidgets.QMessageBox.information(fen_aj, "Succès", "Employé ajouté !")
    fen_aj.close()

def reinitialiser_champs_ajout():
    fen_aj.lineEdit_id.clear()
    fen_aj.lineEdit_nom.clear()
    fen_aj.lineEdit_prenom.clear()
    fen_aj.lineEdit_poste.clear()
    fen_aj.lineEdit_salaire.clear()

# --------------------------
# Ouvrir fenetre ajout (définie ici pour éviter NameError)
# --------------------------
def ouvrir_fenetre_ajout():
    global fen_aj
    try:
        fen_aj = uic.loadUi("aj.ui")
    except Exception as e:
        QtWidgets.QMessageBox.warning(fen_acc, "Erreur", f"Impossible d'ouvrir aj.ui : {e}")
        return

    # connecter boutons de aj.ui (BtnAj, BtnAn, BtnReset) si présents
    try:
        animer_bouton(fen_aj.BtnAj, couleur="vert")
        fen_aj.BtnAj.clicked.connect(ajouter_employe)
    except Exception:
        pass
    try:
        animer_bouton(fen_aj.BtnAn, couleur="rouge")
        fen_aj.BtnAn.clicked.connect(fen_aj.close)
    except Exception:
        pass
    try:
        animer_bouton(fen_aj.BtnReset, couleur="vert")
        fen_aj.BtnReset.clicked.connect(reinitialiser_champs_ajout)
    except Exception:
        pass

    fen_aj.show()

# --------------------------
# Modifier
# --------------------------
def ouvrir_fenetre_modification():
    emp = selection_employe()
    if not emp:
        return
    global fen_mod
    try:
        fen_mod = uic.loadUi("modifier.ui")
    except Exception as e:
        QtWidgets.QMessageBox.warning(fen_acc, "Erreur", f"Impossible d'ouvrir modifier.ui : {e}")
        return

    fen_mod.lineEdit_id.setText(str(emp["id"]))
    fen_mod.lineEdit_id.setReadOnly(True)
    fen_mod.lineEdit_nom.setText(emp["nom"])
    fen_mod.lineEdit_prenom.setText(emp["prenom"])
    fen_mod.lineEdit_poste.setText(emp["poste"])
    fen_mod.lineEdit_salaire.setText(str(emp["salaire"]))

    try:
        animer_bouton(fen_mod.BtnMd, couleur="rouge")
        animer_bouton(fen_mod.BtnAnnuler, couleur="vert")
        fen_mod.BtnMd.clicked.connect(lambda: mettre_a_jour_employe(emp["id"]))
        fen_mod.BtnAnnuler.clicked.connect(fen_mod.close)
    except Exception:
        pass

    fen_mod.show()

def mettre_a_jour_employe(emp_id):
    for e in employes:
        if e["id"] == emp_id:
            nom = fen_mod.lineEdit_nom.text().strip()
            prenom = fen_mod.lineEdit_prenom.text().strip()
            poste = fen_mod.lineEdit_poste.text().strip()
            try:
                salaire = float(fen_mod.lineEdit_salaire.text().strip())
            except Exception:
                QtWidgets.QMessageBox.warning(fen_mod, "Erreur", "Le salaire doit être un nombre.")
                return

            if not nom or not prenom or not poste:
                QtWidgets.QMessageBox.warning(fen_mod, "Erreur", "Tous les champs sont obligatoires.")
                return
            if not valider_nom_prenom(nom) or not valider_nom_prenom(prenom):
                QtWidgets.QMessageBox.warning(fen_mod, "Erreur", "Nom / Prénom: caractères invalides.")
                return
            if salaire <= 0:
                QtWidgets.QMessageBox.warning(fen_mod, "Erreur", "Le salaire doit être positif.")
                return

            ancien = e.copy()
            e["nom"] = nom
            e["prenom"] = prenom
            e["poste"] = poste
            e["salaire"] = salaire

            sauvegarder_employes(fichier, employes)
            enregistrer_historique("Modification", {"avant": ancien, "apres": e.copy()})
            afficher_employes()
            QtWidgets.QMessageBox.information(fen_mod, "Succès", "Employé mis à jour !")
            fen_mod.close()
            return

# --------------------------
# Supprimer
# --------------------------
def supprimer_employe():
    emp = selection_employe()
    if not emp:
        return

    text, ok = QtWidgets.QInputDialog.getText(fen_acc, "Confirmation",
                                              "Tapez 'OUI' pour confirmer la suppression :")
    if not ok or text.strip().upper() != "OUI":
        QtWidgets.QMessageBox.information(fen_acc, "Annulé", "Suppression annulée.")
        return

    reply = QtWidgets.QMessageBox.question(fen_acc, "Confirmer",
                f"Voulez-vous vraiment supprimer {emp['nom']} {emp['prenom']} ?",
                QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No)
    if reply != QtWidgets.QMessageBox.Yes:
        QtWidgets.QMessageBox.information(fen_acc, "Annulé", "Suppression annulée.")
        return

    global employes
    employes = [e for e in employes if e["id"] != emp["id"]]
    sauvegarder_employes(fichier, employes)
    enregistrer_historique("Suppression", emp)
    afficher_employes()
    QtWidgets.QMessageBox.information(fen_acc, "Supprimé", "Employé supprimé !")

# --------------------------
# FENÊTRE RECHERCHE MODERNE
def ouvrir_fenetre_recherche():
    global fen_rech, employes

    try:
        fen_rech = uic.loadUi("rechcercher.ui")
    except Exception as e:
        QtWidgets.QMessageBox.warning(
            fen_acc,
            "Erreur",
            f"Impossible d'ouvrir rechercher.ui : {e}"
        )
        return

    # Configuration du tableau
    fen_rech.tab_result.setColumnCount(5)
    fen_rech.tab_result.setHeaderLabels(
        ["ID", "Nom", "Prénom", "Poste", "Salaire"]
    )

    # Boutons
    fen_rech.BtnAnnuler.clicked.connect(fen_rech.close)
    fen_rech.lineEdit_motcle.textChanged.connect(rechercher_employe)
    fen_rech.show()
# --------------------------
# FONCTION DE RECHERCHE
def rechercher_employe():
    mot = fen_rech.lineEdit_motcle.text().strip().lower()

    # Effacer tableau
    fen_rech.tab_result.clear()
    fen_rech.tab_result.setHeaderLabels(
        ["ID", "Nom", "Prénom", "Poste", "Salaire"]
    )

    # Parcours de la liste des employés
    for emp in employes:
        if (
            mot in emp["nom"].lower()
            or mot in emp["prenom"].lower()
            or mot in emp["poste"].lower()
        ):
            item = QtWidgets.QTreeWidgetItem([
                str(emp["id"]),
                emp["nom"],
                emp["prenom"],
                emp["poste"],
                f"{emp['salaire']:.2f}",
            ])
            fen_rech.tab_result.addTopLevelItem(item)

# --------------------------
# Export PDF et ouverture automatique
# --------------------------
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet

def exporter_pdf():
    fichier_pdf = "employes_export.pdf"
    try:
        # Créer le document PDF
        doc = SimpleDocTemplate(fichier_pdf, pagesize=A4)
        elements = []

        styles = getSampleStyleSheet()
        titre = Paragraph("<b>Liste des Employés</b>", styles["Title"])
        elements.append(titre)
        elements.append(Spacer(1, 12))

        # Entêtes du tableau
        data = [["ID", "Nom", "Prénom", "Poste", "Salaire (DT)"]]

        # Contenu du tableau
        for emp in employes:
            data.append([
                str(emp["id"]),
                emp["nom"],
                emp["prenom"],
                emp["poste"],
                f"{emp['salaire']:.2f}"
            ])

        # Création du tableau
        table = Table(data, colWidths=[50, 100, 100, 120, 80])
        style = TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#4CAF50")),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ])
        table.setStyle(style)
        elements.append(table)

        doc.build(elements)

        # Message de confirmation
        QtWidgets.QMessageBox.information(fen_acc, "Exportation PDF",
                                          f"✅ Fichier PDF exporté avec succès : {fichier_pdf}")

        # Ouvrir automatiquement le fichier PDF
        try:
            if os.name == "nt":  # Windows
                os.startfile(fichier_pdf)
            elif sys.platform == "darwin":  # macOS
                subprocess.Popen(["open", fichier_pdf])
            else:  # Linux
                subprocess.Popen(["xdg-open", fichier_pdf])
        except Exception as oe:
            QtWidgets.QMessageBox.warning(fen_acc, "Ouverture échouée",
                                          f"Le fichier PDF a été créé mais n’a pas pu être ouvert automatiquement.\nErreur : {oe}")
    except Exception as e:
        QtWidgets.QMessageBox.warning(fen_acc, "Erreur PDF", f"❌ Erreur lors de l’exportation PDF : {e}")


# --------------------------
# Animations (CSS simple)
# --------------------------
def animer_bouton(bouton, couleur="vert"):
    try:
        if couleur == "vert":
            bouton.setStyleSheet("""
                QPushButton { background-color: #4CAF50; color: white; border-radius: 5px; padding:6px; }
                QPushButton:hover { background-color: #45a049; }
                QPushButton:pressed { background-color: #397d3a; }
            """)
        else:
            bouton.setStyleSheet("""
                QPushButton { background-color: #f44336; color: white; border-radius: 5px; padding:6px; }
                QPushButton:hover { background-color: #e53935; }
                QPushButton:pressed { background-color: #c62828; }
            """)
    except Exception:
        pass

# --------------------------
# Sauvegarde automatique
# --------------------------
def sauvegarde_auto():
    sauvegarder_employes(fichier, employes)

# --------------------------
# Double-clic pour ouvrir modification
# --------------------------
# --------------------------
# Statistiques
# --------------------------
def afficher_statistiques():
    if not employes:
        QtWidgets.QMessageBox.information(fen_acc, "Statistiques", "Aucun employé enregistré.")
        return

    total = len(employes)
    salaire_moyen = sum(e['salaire'] for e in employes) / total
    salaire_max = max(e['salaire'] for e in employes)
    salaire_min = min(e['salaire'] for e in employes)

    # comptage par poste
    postes = {}
    for e in employes:
        postes[e['poste']] = postes.get(e['poste'], 0) + 1

    texte_postes = "\n".join(f"{p}: {n}" for p, n in postes.items())

    msg = f"""
📊 **Statistiques des employés :**

👥 Nombre total : {total}
💰 Salaire moyen : {salaire_moyen:.2f}
🔼 Salaire maximum : {salaire_max:.2f}
🔽 Salaire minimum : {salaire_min:.2f}

🏢 Répartition par poste :
{texte_postes}
"""
    QtWidgets.QMessageBox.information(fen_acc, "Statistiques", msg)

def on_item_double_clicked(item, col):
    ouvrir_fenetre_modification()

# --------------------------
# Lancement application
# --------------------------
app = QtWidgets.QApplication(sys.argv)

try:
    fen_acc = uic.loadUi("acc.ui")
except Exception as e:
    QtWidgets.QMessageBox.critical(None, "Erreur", f"Impossible d'ouvrir acc.ui : {e}")
    sys.exit(1)



employes = charger_employes(fichier)
try:
    fen_acc.tab.setColumnCount(5)
    fen_acc.tab.setHeaderLabels(["ID","Nom","Prénom","Poste","Salaire"])
    fen_acc.tab.setSortingEnabled(True)
    fen_acc.tab.itemDoubleClicked.connect(on_item_double_clicked)
except Exception:
    QtWidgets.QMessageBox.warning(fen_acc, "Attention", "Le QTreeWidget 'tab' est introuvable ou mal nommé dans acc.ui.")

# Affichage initial (pagination 0)
afficher_employes()

# Boutons principaux - animation + connexions (silencieux si bouton absent)
def safe_connect(btn_name, func, couleur="vert"):
    try:
        btn = getattr(fen_acc, btn_name)
        animer_bouton(btn, couleur=couleur)
        btn.clicked.connect(func)
    except Exception:
        pass

safe_connect("BtnAj", lambda: ouvrir_fenetre_ajout(), "vert")
safe_connect("BtnMd", ouvrir_fenetre_modification, "rouge")
safe_connect("BtnS", supprimer_employe, "red")
safe_connect("BtnRech", ouvrir_fenetre_recherche, "vert")
safe_connect("BtnStats", lambda: afficher_statistiques(), "vert")
safe_connect("BtnExport", exporter_pdf, "vert")
safe_connect("BtnPrev", page_precedente, "vert")
safe_connect("BtnNext", page_suivante, "vert")

# Timer sauvegarde auto toutes les 2 minutes (120000 ms)
timer = QTimer()
timer.timeout.connect(sauvegarde_auto)
timer.start(120000)
# Appliquer une image de fond à l'interface d'accueil


# Lancer fenêtre principale
fen_acc.show()

sys.exit(app.exec_())
