# char_replacements.py

from PyQt5 import QtWidgets, QtCore
import json
import os

class CharReplacementsDialog(QtWidgets.QDialog):
    """
    Dialogue pour éditer une table de remplacement de caractères,
    plus un champ spécial pour les retours chariot.
    """
    def __init__(self, replacements: dict, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Table de remplacement de caractères")
        self.resize(450, 380)

        # --- Isoler le mapping retour-ligne s'il existait ---
        self.nl_default = replacements.get('\n', '')
        # On retire '\n' pour ne pas l'afficher dans le tableau
        base_repl = {k:v for k,v in replacements.items() if k != '\n'}
        self.replacements = dict(base_repl)

        # --- UI : tableau à 2 colonnes (Ancien / Nouveau) ---
        self.table = QtWidgets.QTableWidget(self)
        self.table.setColumnCount(2)
        self.table.setHorizontalHeaderLabels(["Ancien", "Nouveau"])
        self.table.horizontalHeader().setStretchLastSection(True)
        self._load_table()

        # Boutons Ajouter / Supprimer
        btn_add    = QtWidgets.QPushButton("Ajouter une ligne")
        btn_remove = QtWidgets.QPushButton("Supprimer la sélection")
        btn_add.clicked.connect(self._add_row)
        btn_remove.clicked.connect(self._remove_selected)

        # Import / Export table seule
        btn_import = QtWidgets.QPushButton("Importer table…")
        btn_export = QtWidgets.QPushButton("Exporter table…")
        btn_import.clicked.connect(self.import_table)
        btn_export.clicked.connect(self.export_table)

        # --- NOUVEAU : champ pour retour à la ligne ---
        nl_label = QtWidgets.QLabel("Remplacer retours à la ligne par :")
        self.nl_edit = QtWidgets.QLineEdit(self.nl_default)
        self.nl_edit.setPlaceholderText("ex. _ ou espace, vide = no-op")

        # OK / Annuler
        btn_box = QtWidgets.QDialogButtonBox(
            QtWidgets.QDialogButtonBox.Ok | QtWidgets.QDialogButtonBox.Cancel,
            QtCore.Qt.Horizontal, self
        )
        btn_box.accepted.connect(self.accept)
        btn_box.rejected.connect(self.reject)

        # --- Layout global ---
        vbox = QtWidgets.QVBoxLayout(self)
        vbox.addWidget(self.table)

        # Ajouter / Supprimer
        hbox1 = QtWidgets.QHBoxLayout()
        hbox1.addWidget(btn_add)
        hbox1.addWidget(btn_remove)
        vbox.addLayout(hbox1)

        # Import / Export
        hbox2 = QtWidgets.QHBoxLayout()
        hbox2.addWidget(btn_import)
        hbox2.addWidget(btn_export)
        vbox.addLayout(hbox2)

        # Champ NL
        hbox3 = QtWidgets.QHBoxLayout()
        hbox3.addWidget(nl_label)
        hbox3.addWidget(self.nl_edit)
        vbox.addLayout(hbox3)

        vbox.addWidget(btn_box)

    def _load_table(self):
        """Charge self.replacements dans le QTableWidget."""
        self.table.setRowCount(len(self.replacements))
        for i, (old, new) in enumerate(self.replacements.items()):
            self.table.setItem(i, 0, QtWidgets.QTableWidgetItem(old))
            self.table.setItem(i, 1, QtWidgets.QTableWidgetItem(new))

    def _add_row(self):
        """Ajoute une ligne vide à la table."""
        row = self.table.rowCount()
        self.table.insertRow(row)
        self.table.setItem(row, 0, QtWidgets.QTableWidgetItem(""))
        self.table.setItem(row, 1, QtWidgets.QTableWidgetItem(""))

    def _remove_selected(self):
        """Supprime les lignes sélectionnées."""
        rows = {item.row() for item in self.table.selectedItems()}
        for row in sorted(rows, reverse=True):
            self.table.removeRow(row)

    def import_table(self):
        """Importer la table de remplacements depuis un JSON."""
        path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self, "Importer remplacements", filter="JSON (*.json)"
        )
        if not path:
            return
        try:
            with open(path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            # même logique que __init__
            self.nl_edit.setText(data.get('\n', ''))
            base = {k:v for k,v in data.items() if k != '\n'}
            self.replacements = base
            self._load_table()
        except Exception as e:
            QtWidgets.QMessageBox.critical(self, "Erreur import", str(e))

    def export_table(self):
        """Exporter la table courante (incluant NL) vers un JSON."""
        path, _ = QtWidgets.QFileDialog.getSaveFileName(
            self, "Exporter remplacements", filter="JSON (*.json)"
        )
        if not path:
            return
        if not path.lower().endswith(".json"):
            path += ".json"
        try:
            data = self.get_replacements()
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            QtWidgets.QMessageBox.information(self, "Exporté", f"Table enregistrée sous\n{path}")
        except Exception as e:
            QtWidgets.QMessageBox.critical(self, "Erreur export", str(e))

    def get_replacements(self) -> dict:
        """
        Retourne la table nettoyée après acceptation, sous forme de dict :
          {ancien: nouveau, ..., '\n': remplacement_NL?}
        """
        repl = {}
        # parcourir chaque ligne du tableau
        for row in range(self.table.rowCount()):
            old_item = self.table.item(row, 0)
            new_item = self.table.item(row, 1)
            if not old_item or not new_item:
                continue
            old = old_item.text()
            new = new_item.text()
            if old:
                repl[old] = new

        # 2) votre choix pour remplacer les sauts de ligne  
        nl_map = self.nl_edit.text()
        if nl_map:
            # on ajoute **toutes** les variantes avant la sanitisation
            repl['\r\n'] = nl_map
            repl['\r']   = nl_map
            repl['\n']   = nl_map

        return repl