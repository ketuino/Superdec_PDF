#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import json
from typing import List
from PyQt5 import QtWidgets

from i18n import (
    action_code_from_label,
    get_action_label,
    tr,
)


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

    def __init__(
        self,
        name: str,
        patterns_and: List[str],
        patterns_or: List[str],
        patterns_not: List[str],
        action: str,
    ):
        self.name = name
        self.patterns_and = patterns_and
        self.patterns_or = patterns_or
        self.patterns_not = patterns_not
        self.action = self._normalize_action(action)

    @staticmethod
    def _normalize_action(action: str) -> str:
        code = action_code_from_label(action)
        if code not in ("split_before", "split_after", "rename_only"):
            return "split_before"
        return code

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
            d.get("action", "split_before"),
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
            if rule.action == "split_before":
                act = "split_before"
            elif rule.action == "split_after":
                act = "split_after"
            elif rule.action == "rename_only":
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
        self.setWindowTitle(tr("rules_dialog_title"))
        self.rm = rule_manager
        self.init_ui()
        self.load_rules_into_list()
        self.retranslate_ui()

    def init_ui(self):
        self.resize(830, 540)
        layout = QtWidgets.QHBoxLayout(self)

        # Liste des règles existantes
        self.list_widget = QtWidgets.QListWidget()
        self.list_widget.currentRowChanged.connect(self.on_rule_selected)
        layout.addWidget(self.list_widget, 1)

        # Formulaire de la règle sélectionnée
        form_layout = QtWidgets.QFormLayout()

        self.name_edit = QtWidgets.QLineEdit()

        self.action_combo = QtWidgets.QComboBox()
        for code in ("split_before", "split_after", "rename_only"):
            self.action_combo.addItem(get_action_label(code), code)

        self.and_edit = QtWidgets.QPlainTextEdit()

        self.or_edit = QtWidgets.QPlainTextEdit()

        self.not_edit = QtWidgets.QPlainTextEdit()
        self.and_label = QtWidgets.QLabel()
        self.or_label = QtWidgets.QLabel()
        self.not_label = QtWidgets.QLabel()
        self.name_label = QtWidgets.QLabel()
        self.action_label = QtWidgets.QLabel()

        form_layout.addRow(self.name_label, self.name_edit)
        form_layout.addRow(self.action_label, self.action_combo)
        form_layout.addRow(self.and_label)
        form_layout.addRow(self.and_edit)
        form_layout.addRow(self.or_label)
        form_layout.addRow(self.or_edit)
        form_layout.addRow(self.not_label)
        form_layout.addRow(self.not_edit)

        # Boutons
        btn_layout = QtWidgets.QHBoxLayout()
        self.add_btn = QtWidgets.QPushButton()
        self.add_btn.clicked.connect(self.on_add)

        self.delete_btn = QtWidgets.QPushButton()
        self.delete_btn.clicked.connect(self.on_delete)

        self.save_btn = QtWidgets.QPushButton()
        self.save_btn.clicked.connect(self.on_save)

        self.close_btn = QtWidgets.QPushButton()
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
                tr("rules_validation_title"),
                tr("rules_name_required"),
            )
            return
        patterns_and = [l.strip() for l in self.and_edit.toPlainText().splitlines() if l.strip()]
        patterns_or = [l.strip() for l in self.or_edit.toPlainText().splitlines() if l.strip()]
        patterns_not = [l.strip() for l in self.not_edit.toPlainText().splitlines() if l.strip()]
        action = self.action_combo.currentData()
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
                tr("error_title"),
                tr("rules_none_selected"),
            )
            return
        name = self.name_edit.text().strip()
        if not name:
            QtWidgets.QMessageBox.warning(
                self,
                tr("rules_validation_title"),
                tr("rules_name_required"),
            )
            return
        patterns_and = [l.strip() for l in self.and_edit.toPlainText().splitlines() if l.strip()]
        patterns_or = [l.strip() for l in self.or_edit.toPlainText().splitlines() if l.strip()]
        patterns_not = [l.strip() for l in self.not_edit.toPlainText().splitlines() if l.strip()]
        action = self.action_combo.currentData()
        self.rm.rules[idx] = Rule(name, patterns_and, patterns_or, patterns_not, action)
        self.load_rules_into_list()
        self.list_widget.setCurrentRow(idx)

    def retranslate_ui(self):
        self.setWindowTitle(tr("rules_dialog_title"))
        self.list_widget.setToolTip(tr("rules_list_tooltip"))
        self.name_edit.setPlaceholderText(tr("rule_name_placeholder"))
        self.name_edit.setToolTip(tr("rule_name_tooltip"))
        self.action_combo.setToolTip(tr("rule_action_tooltip"))
        self.and_edit.setPlaceholderText(tr("rule_and_placeholder"))
        self.or_edit.setPlaceholderText(tr("rule_or_placeholder"))
        self.not_edit.setPlaceholderText(tr("rule_not_placeholder"))
        self.name_label.setText(tr("rule_name_label"))
        self.action_label.setText(tr("rule_action_label"))
        self.and_label.setText(tr("rule_and_label"))
        self.or_label.setText(tr("rule_or_label"))
        self.not_label.setText(tr("rule_not_label"))
        self.add_btn.setText(tr("rules_add_button"))
        self.add_btn.setToolTip(tr("rules_add_tooltip"))
        self.delete_btn.setText(tr("rules_delete_button"))
        self.delete_btn.setToolTip(tr("rules_delete_tooltip"))
        self.save_btn.setText(tr("rules_save_button"))
        self.save_btn.setToolTip(tr("rules_save_tooltip"))
        self.close_btn.setText(tr("rules_close_button"))
        for index, code in enumerate(("split_before", "split_after", "rename_only")):
            self.action_combo.setItemText(index, get_action_label(code))
