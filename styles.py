# styles.py
"""Feuille de style QSS améliorée pour l'application."""

STYLESHEET = """
/* Style général de la fenêtre et de la boîte de dialogue */
QDialog, QMainWindow {
    background-color: #f2f2f2; /* Un gris très clair */
    font-family: Arial, sans-serif;
}

/* Style des boutons */
QPushButton {
    background-color: #e1e1e1;
    border: 1px solid #c1c1c1;
    border-radius: 5px; /* Coins arrondis */
    min-height: 30px;
    font-size: 13px;
    padding: 5px 10px;
}

/* Effet au survol du bouton */
QPushButton:hover {
    background-color: #d1d1d1;
    border-color: #a1a1a1;
}

/* Effet au clic du bouton */
QPushButton:pressed {
    background-color: #c1c1c1;
}

/* Style des champs de texte, listes déroulantes, etc. */
QLineEdit, QComboBox, QListWidget {
    min-height: 25px;
    font-size: 13px;
    padding: 3px;
    border: 1px solid #c1c1c1;
    border-radius: 4px;
    background-color: white;
}

/* Style pour un élément sélectionné dans la liste */
QListWidget::item:selected {
    background-color: #0078d7; /* Un bleu vif pour la sélection */
    color: white;
}

/* Style pour les labels et cases à cocher */
QCheckBox, QLabel {
    font-size: 13px;
}

/* Style pour les boîtes de groupe */
QGroupBox {
    font-weight: bold;
    border: 1px solid #c1c1c1;
    border-radius: 5px;
    margin-top: 10px;
}

QGroupBox::title {
    subcontrol-origin: margin;
    left: 10px;
    padding: 0 5px 0 5px;
}
"""