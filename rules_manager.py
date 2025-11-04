#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import json
from typing import List
from PyQt5 import QtWidgets
from language import tr as _


class Rule:
    """
    Représente une règle de découpe/renommage.
    Chaque règle possède :
      - un nom
      - des motifs AND (tous doivent être présents)
      - des motifs OR (au moins un doit être présent)
      - des motifs NOT (aucun ne doit être présent)
      - une action (découper avant, découper après, renommer seulement)
    """

    def __init__(self, name: str, patterns_and: List[str], patterns_or: List[str],
                 patterns_not: List[str], action: str):
        self.name = name
        self.patterns_and = patterns_and
        self.patterns_or = patterns_or
        self.patterns_not = patterns_not
        self.action = action

    def to_dict(self):
        """Convertit la règle en dictionnaire (pour export JSON)."""
        return {
            "name": self.name,
            "patterns_and": self.patterns_and,
            "patterns_or": self.patterns_or,
            "patterns_not": self.patterns_not,
            "action": self.action,
        }

    @classmethod
    def from_dict(cls, d):
        """Recrée une règle depuis un dictionnaire."""
        return cls(
            d.get("name", ""),
            d.get("patterns_and", []),
            d.get("patterns_or", []),
            d.get("patterns_not", []),
            d.get("action", "Découper AVANT"),
        )


class RuleManager:
    """
    Gestionnaire de règles : charge, sauvegarde et manipule une liste de règles.
    """

    def __init__(self):
        self.rules: List[Rule] = []

    def add_rule(self, rule: Rule):
        self.rules.append(rule)

    def remove_rule(self, index: int):
        if 0 <= index < len(self.rules):
            del self.rules[index]

    def to_dict(self):
        return [rule.to_dict() for rule in self.rules]

    def from_dict(self, rules_list: List[dict]):
        self.rules = [Rule.from_dict(d) for d in rules_list]

    def save_to_file(self, path: str):
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, indent=2, ensure_ascii=False)

    def load_from_file(self, path: str):
        with open(path, "r", encoding="utf-8") as f:
            rules_list = json.load(f)
        self.from_dict(rules_list)

    # --- 🔥 Ajout pour corriger l’erreur ---
    def get_actions_for_text(self, text: str):
        """
        Analyse le texte et retourne les actions correspondant aux règles.
        :return: liste de tuples (rule_name, action)
        """
        matches = []
        for rule in self.rules:
            # Vérifie AND
            if any(p and p not in text for p in rule.patterns_and):
                continue
            # Vérifie OR (s’il y en a)
            if rule.patterns_or and not any(p and p in text for p in rule.patterns_or):
                continue
            # Vérifie NOT
            if any(p and p in text for p in rule.patterns_not):
                continue

            # Action normalisée pour PDFSplitterRenamer
            act = None
            if rule.action == "Découper AVANT":
                act = "split_before"
            elif rule.action == "Découper APRÈS":
                act = "split_after"
            elif rule.action == "Renommer SEULEMENT":
                act = "rename_only"

            if act:
                matches.append((rule.name, act))
        return matches


# -------------------------------------------------------
# Interface graphique Qt pour gérer les règles
# -------------------------------------------------------

class RulesDialog(QtWidgets.QDialog):
    """
    Fenêtre de gestion des règles de découpe/renommage.
    Permet d’ajouter, modifier, supprimer des règles avec conditions AND/OR/NOT.
    """

    def __init__(self, rule_manager: RuleManager, parent=None):
        super().__init__(parent)
        self.setWindowTitle(_("🛠 Gestion des règles de découpe / renommage"))
        self.rm = rule_manager
        self.init_ui()
        self.load_rules_into_list()

    def init_ui(self):
        self.resize(830, 540)
        layout = QtWidgets.QHBoxLayout(self)

        # Liste des règles existantes
        self.list_widget = QtWidgets.QListWidget()
        self.list_widget.currentRowChanged.connect(self.on_rule_selected)
        self.list_widget.setToolTip(
            _(
                "📋 Liste des règles disponibles.\n"
                "Cliquez sur une règle pour voir ou modifier ses détails."
            )
        )
        layout.addWidget(self.list_widget, 1)

        # Formulaire de la règle sélectionnée
        form_layout = QtWidgets.QFormLayout()

        self.name_edit = QtWidgets.QLineEdit()
        self.name_edit.setPlaceholderText(_("Exemple : Séparer les factures"))
        self.name_edit.setToolTip(
            _(
                "Donnez un nom clair et explicite à votre règle.\n"
                "Exemple : 'Découpe Factures EDF'."
            )
        )

        self.action_combo = QtWidgets.QComboBox()
        self.action_combo.addItem(_("Découper AVANT"), "Découper AVANT")
        self.action_combo.addItem(_("Découper APRÈS"), "Découper APRÈS")
        self.action_combo.addItem(_("Renommer SEULEMENT"), "Renommer SEULEMENT")
        self.action_combo.setToolTip(
            _(
                "Choisissez l’action à appliquer lorsque la règle correspond :\n"
                "- Découper AVANT : coupe avant la page trouvée\n"
                "- Découper APRÈS : coupe après la page trouvée\n"
                "- Renommer SEULEMENT : ne coupe pas, mais force un renommage du segment"
            )
        )

        self.and_edit = QtWidgets.QPlainTextEdit()
        self.and_edit.setPlaceholderText(
            _(
                "Motifs obligatoires (un par ligne).\n"
                "Tous doivent être présents pour que la règle s’applique.\n"
                "Exemple texte simple : FACTURE\n"
                "Exemple regex : ^FACTURE\\s+\\d{4}$"
            )
        )

        self.or_edit = QtWidgets.QPlainTextEdit()
        self.or_edit.setPlaceholderText(
            _(
                "Motifs alternatifs (un par ligne).\n"
                "Il suffit qu’un seul soit présent pour que la règle s’applique.\n"
                "Exemple texte simple : BON DE LIVRAISON\n"
                "Exemple regex : BL-\\d{5}"
            )
        )

        self.not_edit = QtWidgets.QPlainTextEdit()
        self.not_edit.setPlaceholderText(
            _(
                "Motifs exclus (un par ligne).\n"
                "Si un est trouvé, la règle NE s’applique PAS.\n"
                "Exemple texte simple : DUPLICATA\n"
                "Exemple regex : \\bCOPIE\\b"
            )
        )

        form_layout.addRow(_("📝 Nom de la règle :"), self.name_edit)
        form_layout.addRow(_("⚙️ Action :"), self.action_combo)
        form_layout.addRow(QtWidgets.QLabel(_("✅ Motifs AND (tous requis) :")))
        form_layout.addRow(self.and_edit)
        form_layout.addRow(QtWidgets.QLabel(_("🔀 Motifs OR (au moins un requis) :")))
        form_layout.addRow(self.or_edit)
        form_layout.addRow(QtWidgets.QLabel(_("🚫 Motifs NOT (à exclure) :")))
        form_layout.addRow(self.not_edit)

        # Boutons
        btn_layout = QtWidgets.QHBoxLayout()
        self.add_btn = QtWidgets.QPushButton(_("➕ Ajouter"))
        self.add_btn.setToolTip(_("Ajoute une nouvelle règle avec les paramètres définis ci-dessus."))
        self.add_btn.clicked.connect(self.on_add)

        self.delete_btn = QtWidgets.QPushButton(_("🗑️ Supprimer"))
        self.delete_btn.setToolTip(_("Supprime la règle sélectionnée."))
        self.delete_btn.clicked.connect(self.on_delete)

        self.save_btn = QtWidgets.QPushButton(_("💾 Enregistrer"))
        self.save_btn.setToolTip(_("Enregistre les modifications apportées à la règle sélectionnée."))
        self.save_btn.clicked.connect(self.on_save)

        self.close_btn = QtWidgets.QPushButton(_("❌ Fermer"))
        self.close_btn.clicked.connect(self.accept)

        for btn in (self.add_btn, self.delete_btn, self.save_btn, self.close_btn):
            btn_layout.addWidget(btn)

        right_layout = QtWidgets.QVBoxLayout()
        right_layout.addLayout(form_layout)
        right_layout.addLayout(btn_layout)
        layout.addLayout(right_layout, 2)

    def load_rules_into_list(self):
        self.list_widget.clear()
        for rule in self.rm.rules:
            self.list_widget.addItem(rule.name)

    def on_rule_selected(self, index):
        if index < 0 or index >= len(self.rm.rules):
            self.clear_form()
            return
        rule = self.rm.rules[index]
        self.name_edit.setText(rule.name)
        idx = self.action_combo.findData(rule.action)
        if idx >= 0:
            self.action_combo.setCurrentIndex(idx)
        self.and_edit.setPlainText("\n".join(rule.patterns_and))
        self.or_edit.setPlainText("\n".join(rule.patterns_or))
        self.not_edit.setPlainText("\n".join(rule.patterns_not))

    def clear_form(self):
        self.name_edit.clear()
        self.action_combo.setCurrentIndex(0)
        self.and_edit.clear()
        self.or_edit.clear()
        self.not_edit.clear()

    def on_add(self):
        name = self.name_edit.text().strip()
        if not name:
            QtWidgets.QMessageBox.warning(
                self,
                _("Validation"),
                _("⚠️ Le nom de la règle est obligatoire."),
            )
            return
        patterns_and = [l.strip() for l in self.and_edit.toPlainText().splitlines() if l.strip()]
        patterns_or = [l.strip() for l in self.or_edit.toPlainText().splitlines() if l.strip()]
        patterns_not = [l.strip() for l in self.not_edit.toPlainText().splitlines() if l.strip()]
        action = self.action_combo.currentData() or self.action_combo.currentText()
        new_rule = Rule(name, patterns_and, patterns_or, patterns_not, action)
        self.rm.rules.append(new_rule)
        self.load_rules_into_list()
        self.list_widget.setCurrentRow(len(self.rm.rules) - 1)

    def on_delete(self):
        idx = self.list_widget.currentRow()
        if 0 <= idx < len(self.rm.rules):
            del self.rm.rules[idx]
            self.load_rules_into_list()
            self.clear_form()

    def on_save(self):
        idx = self.list_widget.currentRow()
        if idx < 0 or idx >= len(self.rm.rules):
            QtWidgets.QMessageBox.warning(
                self,
                _("Erreur"),
                _("Aucune règle sélectionnée."),
            )
            return
        name = self.name_edit.text().strip()
        if not name:
            QtWidgets.QMessageBox.warning(
                self,
                _("Validation"),
                _("⚠️ Le nom de la règle est obligatoire."),
            )
            return
        patterns_and = [l.strip() for l in self.and_edit.toPlainText().splitlines() if l.strip()]
        patterns_or = [l.strip() for l in self.or_edit.toPlainText().splitlines() if l.strip()]
        patterns_not = [l.strip() for l in self.not_edit.toPlainText().splitlines() if l.strip()]
        action = self.action_combo.currentData() or self.action_combo.currentText()
        self.rm.rules[idx] = Rule(name, patterns_and, patterns_or, patterns_not, action)
        self.load_rules_into_list()
        self.list_widget.setCurrentRow(idx)
