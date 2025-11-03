#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from typing import List, Sequence, Optional
from PyQt5 import QtWidgets, QtCore, QtGui

# Importez la feuille de style
from styles import STYLESHEET


class DraggableListWidget(QtWidgets.QListWidget):
    """
    QListWidget avec :
    - curseur 'main ouverte' au survol
    - curseur 'main fermée' pendant le drag
    - indicateur de drop activé
    - alternance de lignes pour la lisibilité
    - raccourcis clavier Ctrl+↑ / Ctrl+↓ pour réordonner
    """

    moved = QtCore.pyqtSignal()  # émis après un réordonnancement (drag ou clavier)

    def __init__(self, parent=None):
        super().__init__(parent)
        # Rendre le comportement de drag explicite
        self.setSelectionMode(QtWidgets.QAbstractItemView.SingleSelection)
        self.setDragEnabled(True)
        self.setAcceptDrops(True)
        self.setDropIndicatorShown(True)
        self.setDragDropMode(QtWidgets.QAbstractItemView.InternalMove)
        self.setDefaultDropAction(QtCore.Qt.MoveAction)
        self.setAlternatingRowColors(True)
        # Curseur "main ouverte" sur la zone de liste
        self.viewport().setCursor(QtCore.Qt.OpenHandCursor)
        # Un peu de marge pour que l'icône-poignée ait de la place
        self.setIconSize(QtCore.QSize(16, 16))
        self.setSpacing(2)
        # Astuce: un style minimal local (n'affecte que cette liste)
        self.setStyleSheet("""
            QListWidget {
                border: 1px dashed #bdbdbd;
                background: #ffffff;
            }
            QListWidget::item {
                padding: 6px 8px;
            }
            QListWidget::item:selected {
                /* laisser la sélection gérée par la feuille de style globale,
                   tout en rehaussant légèrement le contraste côté liste */
                border: 1px solid rgba(0,0,0,0.08);
            }
        """)

        # Raccourcis clavier pour déplacer la ligne sélectionnée
        QtWidgets.QShortcut(QtGui.QKeySequence("Ctrl+Up"), self, self._move_up)
        QtWidgets.QShortcut(QtGui.QKeySequence("Ctrl+Down"), self, self._move_down)

        # Pour détecter les drops internes et émettre 'moved'
        self.model().rowsMoved.connect(lambda *_: self.moved.emit())

    # ————— Déplacement clavier —————
    def _move_up(self):
        row = self.currentRow()
        if row > 0:
            item = self.takeItem(row)
            self.insertItem(row - 1, item)
            self.setCurrentRow(row - 1)
            self.moved.emit()

    def _move_down(self):
        row = self.currentRow()
        if 0 <= row < self.count() - 1:
            item = self.takeItem(row)
            self.insertItem(row + 1, item)
            self.setCurrentRow(row + 1)
            self.moved.emit()

    # ————— Gestion des curseurs pendant le drag —————
    def mousePressEvent(self, event: QtGui.QMouseEvent):
        if event.button() == QtCore.Qt.LeftButton:
            # Si on clique sur un item, curseur "main fermée"
            idx = self.indexAt(event.pos())
            if idx.isValid():
                self.viewport().setCursor(QtCore.Qt.ClosedHandCursor)
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event: QtGui.QMouseEvent):
        super().mouseReleaseEvent(event)
        # Retour au curseur "main ouverte" une fois relâché
        self.viewport().setCursor(QtCore.Qt.OpenHandCursor)

    # Pour que le curseur reste correct quand la souris entre/sort rapidement
    def leaveEvent(self, event: QtCore.QEvent):
        super().leaveEvent(event)
        self.viewport().unsetCursor()

    # Émet un signal après un drop interne (au cas où rowsMoved ne capture pas)
    def dropEvent(self, event: QtGui.QDropEvent):
        super().dropEvent(event)
        self.moved.emit()


def make_grip_icon(size: int = 16) -> QtGui.QIcon:
    """
    Crée une petite icône 'poignée' ≡ dessinée à la volée,
    pour indiquer que l'élément est déplaçable.
    """
    pm = QtGui.QPixmap(size, size)
    pm.fill(QtCore.Qt.transparent)
    painter = QtGui.QPainter(pm)
    painter.setRenderHint(QtGui.QPainter.Antialiasing, True)

    pen = QtGui.QPen(QtGui.QColor(90, 90, 90))
    pen.setWidth(2)
    painter.setPen(pen)

    # Dessine trois barres horizontales (grip)
    margin = 3
    spacing = (size - 2 * margin) / 4.0
    y1 = margin + spacing * 0
    y2 = margin + spacing * 1.6
    y3 = margin + spacing * 3.2

    def line(y):
        painter.drawLine(4, int(y), size - 4, int(y))

    line(y1)
    line(y2)
    line(y3)

    painter.end()
    return QtGui.QIcon(pm)


class CsvOptionsDialog(QtWidgets.QDialog):
    """
    Dialogue pour choisir l'ordre et la visibilité des colonnes du CSV.
    - Drag & drop pour réordonner (poignée ≡ visible)
    - Cases à cocher pour inclure/exclure
    - Raccourcis: Ctrl+↑ / Ctrl+↓
    """

    def __init__(self, parent=None, all_columns: Sequence[str] = (), selected_columns: Optional[Sequence[str]] = None):
        super().__init__(parent)

        # Appliquez la feuille de style globale
        self.setStyleSheet(STYLESHEET)

        self.setWindowTitle("Options d'export CSV")
        self.resize(560, 500)

        layout = QtWidgets.QVBoxLayout(self)

        # Bandeau d'info avec icône
        info_line = QtWidgets.QHBoxLayout()
        info_icon = self.style().standardIcon(QtWidgets.QStyle.SP_MessageBoxInformation)
        info_lbl_icon = QtWidgets.QLabel()
        info_lbl_icon.setPixmap(info_icon.pixmap(24, 24))
        info_line.addWidget(info_lbl_icon)

        info = QtWidgets.QLabel(
            "<b>Astuce :</b> utilisez la <b>poignée ≡</b> pour <i>glisser-déposer</i> "
            "et réordonner les colonnes. "
            "Cochez/décochez pour inclure ou exclure de l’export.<br>"
            "<span style='color:#555;'>Raccourcis&nbsp;: <code>Ctrl+↑</code> / <code>Ctrl+↓</code> pour déplacer.</span>"
        )
        info.setWordWrap(True)
        info_line.addWidget(info, 1)
        layout.addLayout(info_line)

        # Liste personnalisée
        self.list = DraggableListWidget()
        self.list.setToolTip(
            "Maintenez le clic sur la poignée ≡ et déplacez l’élément.\n"
            "Astuce : vous pouvez aussi utiliser Ctrl+↑ / Ctrl+↓."
        )
        layout.addWidget(self.list, 1)

        # Ligne de boutons
        btns_line = QtWidgets.QHBoxLayout()
        # Ajout d'un espace avant le texte pour ne pas coller l'icône
        self.btn_select_all = QtWidgets.QPushButton(" Tout cocher")
        self.btn_unselect_all = QtWidgets.QPushButton(" Tout décocher")
        self.btn_reset = QtWidgets.QPushButton(" Réinitialiser")

        # --- Icônes standards ---
        style = self.style()
        icon_check = style.standardIcon(QtWidgets.QStyle.SP_DialogApplyButton)
        icon_uncheck = style.standardIcon(QtWidgets.QStyle.SP_DialogCloseButton)
        icon_reset = style.standardIcon(QtWidgets.QStyle.SP_BrowserReload)

        self.btn_select_all.setIcon(icon_check)
        self.btn_unselect_all.setIcon(icon_uncheck)
        self.btn_reset.setIcon(icon_reset)
        # --- Fin icônes ---

        btns_line.addWidget(self.btn_select_all)
        btns_line.addWidget(self.btn_unselect_all)
        btns_line.addStretch()
        btns_line.addWidget(self.btn_reset)
        layout.addLayout(btns_line)

        box = QtWidgets.QDialogButtonBox(
            QtWidgets.QDialogButtonBox.Ok | QtWidgets.QDialogButtonBox.Cancel
        )
        layout.addWidget(box)

        self._original_columns = list(all_columns)
        self._original_selected = list(selected_columns) if selected_columns is not None else None
        self._grip_icon = make_grip_icon()
        self.set_columns(all_columns, selected_columns)

        # Connexions
        self.btn_select_all.clicked.connect(self._check_all)
        self.btn_unselect_all.clicked.connect(self._uncheck_all)
        self.btn_reset.clicked.connect(self._reset)
        box.accepted.connect(self.accept)
        box.rejected.connect(self.reject)

        # Quand l'ordre bouge, on peut à terme persister, etc. (signal dispo)
        self.list.moved.connect(self._on_list_moved)

    # ---------- API ----------
    def set_columns(self, columns: Sequence[str], selected_columns: Optional[Sequence[str]] = None):
        self.list.clear()
        selected_set = set(selected_columns) if selected_columns is not None else None
        for col in columns:
            it = QtWidgets.QListWidgetItem()
            it.setText(col)
            it.setIcon(self._grip_icon)  # poignée ≡ visible
            it.setFlags(
                it.flags()
                | QtCore.Qt.ItemIsUserCheckable
                | QtCore.Qt.ItemIsEnabled
                | QtCore.Qt.ItemIsDragEnabled
                | QtCore.Qt.ItemIsSelectable
            )
            if selected_set is None or col in selected_set:
                it.setCheckState(QtCore.Qt.Checked)  # par défaut: inclus
            else:
                it.setCheckState(QtCore.Qt.Unchecked)
            it.setToolTip("Glissez depuis la poignée ≡ pour déplacer cet élément.")
            self.list.addItem(it)

        # Largeur de colonne suffisante pour l'icône + texte
        self.list.setMinimumWidth(300)

    def get_selected_columns(self) -> List[str]:
        out = []
        for i in range(self.list.count()):
            it = self.list.item(i)
            if it.checkState() == QtCore.Qt.Checked:
                out.append(it.text())
        return out

    def get_all_columns_in_current_order(self) -> List[str]:
        return [self.list.item(i).text() for i in range(self.list.count())]

    # ---------- slots ----------
    def _check_all(self):
        for i in range(self.list.count()):
            self.list.item(i).setCheckState(QtCore.Qt.Checked)

    def _uncheck_all(self):
        for i in range(self.list.count()):
            self.list.item(i).setCheckState(QtCore.Qt.Unchecked)

    def _reset(self):
        self.set_columns(self._original_columns, self._original_selected)

    def _on_list_moved(self):
        # Hook si tu veux réagir au réordonnancement (debug/log/persist)
        pass


if __name__ == "__main__":
    import sys
    app = QtWidgets.QApplication(sys.argv)
    dlg = CsvOptionsDialog(all_columns=["ID", "Nom", "Email", "Téléphone", "Société", "Date"])
    if dlg.exec_() == QtWidgets.QDialog.Accepted:
        print("Ordre actuel :", dlg.get_all_columns_in_current_order())
        print("Colonnes choisies :", dlg.get_selected_columns())
