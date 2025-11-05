#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import re
import sys
from PyQt5 import QtWidgets, QtCore

from importExport        import import_profile, export_profile
from rules_manager       import Rule, RuleManager, RulesDialog
from styles              import STYLESHEET
from char_replacements   import CharReplacementsDialog
from logic               import process_documents
from zone_extract_widget import ZoneExtractWidget
from logoentreprise import make_logo_label  # + helpers pour le logo
from i18n import available_languages, get_language, set_language, tr


# Dialogue d’options CSV (ordre/visibilité des colonnes)
try:
    from csv_options_dialog import CsvOptionsDialog
except Exception:
    CsvOptionsDialog = None

class RunProgress(QtWidgets.QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("progress_title"))
        self.setModal(True)
        self.setMinimumWidth(480)

        v = QtWidgets.QVBoxLayout(self)
        self.lbl = QtWidgets.QLabel(tr("progress_preparing"))
        self.bar = QtWidgets.QProgressBar()
        self.bar.setMinimum(0)
        self.bar.setMaximum(0)  # indéterminé au début
        v.addWidget(self.lbl)
        v.addWidget(self.bar)

        # évite la fermeture accidentelle via ESC
        self.setWindowFlag(QtCore.Qt.WindowCloseButtonHint, False)

    def start(self, total_files: int):
        self.bar.setMaximum(max(1, total_files))
        self.bar.setValue(0)
        self.lbl.setText(tr("progress_total_files", total=total_files))

    def on_file(self, idx: int, total: int, name: str):
        self.bar.setMaximum(max(1, total))
        self.bar.setValue(min(idx-1, total))
        self.lbl.setText(tr("progress_file", index=idx, total=total, name=name))

    def on_file_done(self, idx: int, total: int, name: str, segments: int):
        self.bar.setMaximum(max(1, total))
        self.bar.setValue(min(idx, total))
        self.lbl.setText(
            tr("progress_file_done", index=idx, total=total, name=name, segments=segments)
        )

    def finish(self, total_segments: int):
        self.bar.setValue(self.bar.maximum())
        self.lbl.setText(tr("progress_finish", total_segments=total_segments))

    def retranslate_ui(self):
        self.setWindowTitle(tr("progress_title"))
        self.lbl.setText(tr("progress_preparing"))


class PDFSplitterRenamerApp(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(tr("window_title"))
        self.setMinimumSize(1600, 900)
        self.setStyleSheet(STYLESHEET)

        # État applicatif
        self.rule_manager = RuleManager()
        self.char_replacements = {}
        self.csv_selected_columns = None  # ordre/filtrage choisi par l’utilisateur
        self._csv_known_columns = set()
        
        # ----- UI racine -----
        central = QtWidgets.QWidget()
        self.setCentralWidget(central)
        main_layout = QtWidgets.QVBoxLayout(central)

        # Profils & Règles embarqués
        profile_layout = QtWidgets.QHBoxLayout()
        self.btn_import = QtWidgets.QPushButton()
        self.btn_import.clicked.connect(self.import_profile)
        self.btn_export = QtWidgets.QPushButton()
        self.btn_export.clicked.connect(self.export_profile)
        self.btn_rules = QtWidgets.QPushButton()
        self.btn_rules.clicked.connect(self.open_rules_dialog)
        profile_layout.addWidget(self.btn_import)
        profile_layout.addWidget(self.btn_export)
        profile_layout.addWidget(self.btn_rules)
        profile_layout.addStretch()
        self.language_label = QtWidgets.QLabel()
        self.language_combo = QtWidgets.QComboBox()
        current_lang = get_language()
        for code, label in available_languages():
            self.language_combo.addItem(label, code)
            if code == current_lang:
                self.language_combo.setCurrentIndex(self.language_combo.count() - 1)
        self.language_combo.currentIndexChanged.connect(self.on_language_changed)
        profile_layout.addWidget(self.language_label)
        profile_layout.addWidget(self.language_combo)
        main_layout.addLayout(profile_layout)

        # ----- Options générales -----
        options_line = QtWidgets.QHBoxLayout()
        self.folder_mode_checkbox = QtWidgets.QCheckBox()
        self.folder_mode_checkbox.toggled.connect(self.toggle_source_mode)
        self.archive_checkbox = QtWidgets.QCheckBox()
        self.archive_checkbox.toggled.connect(self.toggle_archive_mode)
        options_line.addWidget(self.folder_mode_checkbox)
        options_line.addWidget(self.archive_checkbox)
        options_line.addStretch()
        main_layout.addLayout(options_line)

        # ----- Export CSV + BOUTON OPTIONS CSV -----
        csv_line = QtWidgets.QHBoxLayout()
        self.csv_checkbox = QtWidgets.QCheckBox()
        self.csv_options_btn = QtWidgets.QPushButton()
        self.csv_options_btn.clicked.connect(self.open_csv_options)
        csv_line.addWidget(self.csv_checkbox)
        csv_line.addWidget(self.csv_options_btn)
        csv_line.addStretch()
        main_layout.addLayout(csv_line)

        # ----- Sélection des chemins -----
        paths_line = QtWidgets.QHBoxLayout()
        self.select_btn = QtWidgets.QPushButton()
        self.select_btn.clicked.connect(self.select_source)
        self.file_label = QtWidgets.QLabel()
        paths_line.addWidget(self.select_btn)
        paths_line.addWidget(self.file_label)

        self.archive_btn = QtWidgets.QPushButton()
        self.archive_btn.clicked.connect(self.select_archive_dir)
        self.archive_label = QtWidgets.QLabel()
        self.archive_btn.setEnabled(self.archive_checkbox.isChecked())
        paths_line.addWidget(self.archive_btn)
        paths_line.addWidget(self.archive_label)

        self.dest_btn = QtWidgets.QPushButton()
        self.dest_btn.clicked.connect(self.select_outdir)
        self.out_label = QtWidgets.QLabel()
        paths_line.addWidget(self.dest_btn)
        paths_line.addWidget(self.out_label)
        main_layout.addLayout(paths_line)

        # ----- Découpe simple -----
        self.group_simple = QtWidgets.QGroupBox()
        simple_layout = QtWidgets.QFormLayout(self.group_simple)
        self.split_regex_edit = QtWidgets.QLineEdit()
        self.split_regex_label = QtWidgets.QLabel()
        simple_layout.addRow(self.split_regex_label, self.split_regex_edit)

        change_line = QtWidgets.QHBoxLayout()
        self.change_checkbox = QtWidgets.QCheckBox()
        self.change_field_combo = QtWidgets.QComboBox()
        change_line.addWidget(self.change_checkbox)
        change_line.addWidget(self.change_field_combo)
        self.change_field_label = QtWidgets.QLabel()
        simple_layout.addRow(self.change_field_label, change_line)
        main_layout.addWidget(self.group_simple)

        # ----- Extraction de contenu (champs + zones) -----
        self.group_extract = QtWidgets.QGroupBox()
        extract_layout = QtWidgets.QHBoxLayout(self.group_extract)

        # Zones d'extraction — IMPORTANT : créer AVANT add_field()
        self.zones_group = QtWidgets.QGroupBox()
        zones_vlayout = QtWidgets.QVBoxLayout(self.zones_group)
        scroll_zones = QtWidgets.QScrollArea()
        scroll_zones.setWidgetResizable(True)
        scroll_zones.setFrameShape(QtWidgets.QFrame.NoFrame)
        self.zone_widget = ZoneExtractWidget()
        self.zone_widget.zones_changed.connect(self.refresh_change_fields)
        scroll_zones.setWidget(self.zone_widget)
        zones_vlayout.addWidget(scroll_zones)

        # Champs d'extraction (regex)
        self.fields_group = QtWidgets.QGroupBox()
        fields_vlayout = QtWidgets.QVBoxLayout(self.fields_group)
        self.fields_container = QtWidgets.QWidget()
        self.fields_layout = QtWidgets.QVBoxLayout(self.fields_container)
        self.fields_layout.setContentsMargins(6, 6, 6, 6)
        scroll_fields = QtWidgets.QScrollArea()
        scroll_fields.setWidgetResizable(True)
        scroll_fields.setFrameShape(QtWidgets.QFrame.NoFrame)
        scroll_fields.setWidget(self.fields_container)
        fields_vlayout.addWidget(scroll_fields)
        self.extraction_widgets = []

        # Ajoute les deux colonnes au layout
        extract_layout.addWidget(self.fields_group, 1)
        extract_layout.addWidget(self.zones_group, 1)
        main_layout.addWidget(self.group_extract, 1)

        # Maintenant que zone_widget existe, on peut ajouter un champ par défaut
        self.add_field()

        # ----- Modèle de nom de fichier -----
        self.template_group = QtWidgets.QGroupBox()

        # ====== Modèle position / marges ======
        # X : inchangé (il était correct chez toi)
        AX, BX = 0.484, -104.13  # marge droite = AX * width_window + BX

        # Y : recalibré avec 2 points d’ancrage
        ANCHOR_H1, ANCHOR_Y1 = 900, 70     # 1600x900 -> marge bas parfaite = 70
        ANCHOR_H2, ANCHOR_Y2 = 1080, 155   # 1920x1080 -> 125 + ~30 px = 155

        AY = (ANCHOR_Y2 - ANCHOR_Y1) / (ANCHOR_H2 - ANCHOR_H1)  # ≈ 0.472222...
        BY = ANCHOR_Y1 - AY * ANCHOR_H1                          # ≈ -355.0

        def _predict_margins_from_window(win_w: int, win_h: int) -> tuple[int, int]:
            """Calcule les marges (right, bottom) d'après la taille de la FENÊTRE."""
            m_right  = int(round(AX * win_w + BX))     # marge DROITE (X)
            m_bottom = int(round(AY * win_h + BY))     # marge BAS (Y recalibré)
            # évite les marges négatives
            if m_right < 0: m_right = 0
            if m_bottom < 0: m_bottom = 0
            return m_right, m_bottom

        # Layout du groupbox : il ne contiendra que le "contenu normal".
        tpl_layout = QtWidgets.QVBoxLayout(self.template_group)
        tpl_layout.setContentsMargins(8, 8, 8, 8)

        # === Contenu normal dans un widget dédié, géré par le layout ===
        content_widget = QtWidgets.QWidget(self.template_group)
        content_vlayout = QtWidgets.QVBoxLayout(content_widget)
        content_vlayout.setContentsMargins(0, 0, 0, 0)

        self.example_lbl = QtWidgets.QLabel()
        self.example_lbl.setWordWrap(False)

        self.replace_table_btn = QtWidgets.QToolButton()
        self.replace_table_btn.setAutoRaise(True)
        self.replace_table_btn.clicked.connect(self.open_replace_table_dialog)

        head = QtWidgets.QHBoxLayout()
        head.addWidget(self.example_lbl)
        head.addStretch()
        head.addWidget(self.replace_table_btn)
        content_vlayout.addLayout(head)

        self.info_lbl = QtWidgets.QLabel()
        self.info_lbl.setWordWrap(True)
        content_vlayout.addWidget(self.info_lbl)

        self.template_entry = QtWidgets.QLineEdit()
        content_vlayout.addWidget(self.template_entry)

        # Laisse le contenu normal prendre la place qu'il veut
        content_vlayout.addStretch(1)

        # Ajoute le contenu normal au groupbox
        tpl_layout.addWidget(content_widget, 1)

        # === OVERLAY : un widget "par-dessus" qui ne capte pas la souris ===
        overlay = QtWidgets.QWidget(self.template_group)
        overlay.setAttribute(QtCore.Qt.WA_TransparentForMouseEvents, True)
        overlay.setStyleSheet("background: transparent;")
        overlay.setGeometry(self.template_group.rect())   # recouvre tout le groupbox

        # Layout de l'overlay
        overlay_v = QtWidgets.QVBoxLayout(overlay)
        overlay_v.setContentsMargins(0, 0, 0, 0)  # initial, mis à jour juste après
        overlay_v.addStretch(1)

        overlay_h = QtWidgets.QHBoxLayout()
        overlay_h.setContentsMargins(0, 0, 0, 0)  # initial
        overlay_h.addStretch(1)

        self.logo_label = make_logo_label(overlay)  # 232x185, taille fixe
        overlay_h.addWidget(self.logo_label, 0, QtCore.Qt.AlignRight | QtCore.Qt.AlignBottom)
        overlay_v.addLayout(overlay_h)

        # S'assure que l'overlay passe DEVANT le contenu normal
        overlay.raise_()

        def _apply_margins_from_window(group, ov_h, ov_v):
            # Taille de la fenêtre (les mesures source sont "WxH" de la FENÊTRE)
            win = group.window()
            if win is not None:
                win_w, win_h = win.width(), win.height()
            else:
                win_w, win_h = 1600, 900  # fallback raisonnable

            mr, mb = _predict_margins_from_window(win_w, win_h)
            ov_h.setContentsMargins(0, 0, mr, 0)  # marge DROITE
            ov_v.setContentsMargins(0, 0, 0, mb)  # marge BAS

        # Maintient l'overlay à la taille du groupbox et met à jour les marges quand on redimensionne
        def _resize_overlay(ev, group=self.template_group, ov=overlay, ov_h=overlay_h, ov_v=overlay_v):
            ov.setGeometry(group.rect())
            _apply_margins_from_window(group, ov_h, ov_v)
            QtWidgets.QGroupBox.resizeEvent(group, ev)

        self.template_group.resizeEvent = _resize_overlay

        # Premier positionnement (au cas où aucun resize n’ait encore eu lieu)
        _apply_margins_from_window(self.template_group, overlay_h, overlay_v)

        # Ajoute le groupbox à la fenêtre principale
        main_layout.addWidget(self.template_group, 1)
        # ----- fin Modèle de nom de fichier -----

        # ----- Bouton principal -----
        self.main_action_btn = QtWidgets.QPushButton()
        self.main_action_btn.clicked.connect(self.process)
        main_layout.addWidget(self.main_action_btn, alignment=QtCore.Qt.AlignCenter)

        # Chemins init
        self.source_path = None
        self.out_dir = None
        self.archive_dir = None

        self.retranslate_ui()




    # ====================== Utilitaires UI ======================

    def refresh_change_fields(self):
        """
        Reconstruit la liste des champs disponibles pour la 'Découpe sur changement de champ'
        sans perdre la sélection en cours (évite les resets quand on toggle OCR dans une zone).
        """
        # 1) Mémoriser la sélection actuelle
        prev_selected = ""
        try:
            prev_selected = self.change_field_combo.currentText().strip()
        except Exception:
            prev_selected = ""

        # 2) Reconstruire la liste en lisant DIRECTEMENT l'UI (labels + noms de zones),
        #    pour ne pas perdre les zones momentanément invalides (get_zones filtre).
        names = []

        # Champs d'extraction (regex)
        for lbl, _, _, _ in getattr(self, "extraction_widgets", []):
            try:
                name = lbl.text().strip()
                if name:
                    names.append(name)
            except Exception:
                pass

        # Zones d'extraction (y compris si coords/regex incomplètes)
        for tup in getattr(self.zone_widget, "zones", []):
            try:
                name_edit = tup[0]  # (name, coords, pattern, newline, container, result, ocr, lang)
                name = name_edit.text().strip()
                if name:
                    names.append(name)
            except Exception:
                pass

        # Déduplication en conservant l'ordre
        seen = set()
        unique_names = []
        for n in names:
            if n not in seen:
                unique_names.append(n)
                seen.add(n)

        # 3) Mettre à jour la combo SANS émettre de signaux pendant l'opération
        self.change_field_combo.blockSignals(True)
        try:
            self.change_field_combo.clear()
            if unique_names:
                self.change_field_combo.addItems(unique_names)
            else:
                # conserver un item vide pour éviter un index -1
                self.change_field_combo.addItem("")
            # 4) Restaurer la sélection précédente si possible
            if prev_selected:
                idx = self.change_field_combo.findText(prev_selected)
                if idx >= 0:
                    self.change_field_combo.setCurrentIndex(idx)
                else:
                    # si l'élément n'existe plus, on ne force rien (laisse index 0)
                    pass
        finally:
            self.change_field_combo.blockSignals(False)


    def add_field(self):
        cont = QtWidgets.QWidget()
        vbox = QtWidgets.QVBoxLayout(cont)
        vbox.setContentsMargins(4, 4, 4, 4)

        row = QtWidgets.QHBoxLayout()
        name_edit = QtWidgets.QLineEdit(tr("default_field_name"))
        row.addWidget(name_edit)

        regex_edit = QtWidgets.QLineEdit()
        regex_edit.setPlaceholderText(tr("regex_placeholder"))
        row.addWidget(regex_edit)

        plus_btn = QtWidgets.QToolButton()
        plus_btn.setText("➕")
        plus_btn.setToolTip(tr("add_field_tooltip"))
        plus_btn.setAutoRaise(True)
        plus_btn.clicked.connect(self.add_field)
        row.addWidget(plus_btn)

        minus_btn = QtWidgets.QToolButton()
        minus_btn.setText("➖")
        minus_btn.setToolTip(tr("remove_field_tooltip"))
        minus_btn.setAutoRaise(True)
        minus_btn.setEnabled(bool(self.extraction_widgets))
        minus_btn.clicked.connect(lambda _, w=cont: self.remove_field(w))
        row.addWidget(minus_btn)

        test_btn = QtWidgets.QToolButton()
        test_btn.setText("🧪")
        test_btn.setToolTip(tr("test_field_tooltip"))
        test_btn.setAutoRaise(True)
        result_label = QtWidgets.QLabel("")
        result_label.setStyleSheet(tr("regex_test_result_style_error"))
        result_label.setWordWrap(True)
        test_btn.clicked.connect(
            lambda _, ln=name_edit, rx=regex_edit, rl=result_label: self.test_regex_on_pdf(ln.text(), rx.text(), rl)
        )
        row.addWidget(test_btn)

        vbox.addLayout(row)
        vbox.addWidget(result_label)

        self.fields_layout.addWidget(cont)
        self.extraction_widgets.append((name_edit, regex_edit, cont, result_label))
        self.refresh_change_fields()

    def on_language_changed(self, index: int):
        code = self.language_combo.itemData(index)
        if not code or code == get_language():
            return
        set_language(code)
        self.retranslate_ui()

    def retranslate_ui(self):
        self.setWindowTitle(tr("window_title"))
        self.btn_import.setText(tr("import_profile_button"))
        self.btn_export.setText(tr("export_profile_button"))
        self.btn_rules.setText(tr("manage_rules_button"))
        self.language_label.setText(tr("language_label"))

        langs = list(available_languages())
        self.language_combo.blockSignals(True)
        for idx in range(self.language_combo.count()):
            code = self.language_combo.itemData(idx)
            for lang_code, label in langs:
                if lang_code == code:
                    self.language_combo.setItemText(idx, label)
                    break
            if code == get_language():
                self.language_combo.setCurrentIndex(idx)
        self.language_combo.blockSignals(False)

        self.folder_mode_checkbox.setText(tr("folder_mode_checkbox"))
        self.archive_checkbox.setText(tr("archive_checkbox"))
        self.csv_checkbox.setText(tr("csv_checkbox"))
        self.csv_options_btn.setText(tr("csv_options_button"))
        self.csv_options_btn.setToolTip(tr("csv_options_tooltip"))

        self.select_btn.setText(
            tr("source_button_folder") if self.folder_mode_checkbox.isChecked() else tr("source_button_single")
        )
        self.file_label.setText(self.source_path or tr("file_label_empty"))
        self.archive_btn.setText(tr("archive_button"))
        self.archive_label.setText(self.archive_dir or tr("archive_label_empty"))
        self.dest_btn.setText(tr("destination_button"))
        self.out_label.setText(self.out_dir or tr("destination_label_empty"))

        self.group_simple.setTitle(tr("group_simple_title"))
        self.split_regex_label.setText(tr("split_regex_label"))
        self.change_checkbox.setText(tr("change_checkbox"))
        self.change_field_label.setText(tr("change_field_label"))

        self.group_extract.setTitle(tr("group_extract_title"))
        self.fields_group.setTitle(tr("fields_group_title"))
        self.zones_group.setTitle(tr("zones_group_title"))

        self.template_group.setTitle(tr("template_group_title"))
        self.example_lbl.setText(tr("template_example"))
        self.replace_table_btn.setText(tr("replace_table_button"))
        self.replace_table_btn.setToolTip(tr("replace_table_tooltip"))
        self.info_lbl.setText(tr("template_info_html"))

        self.main_action_btn.setText(tr("main_action_button"))

        for name_edit, regex_edit, container, _ in self.extraction_widgets:
            if not name_edit.text().strip():
                name_edit.setText(tr("default_field_name"))
            regex_edit.setPlaceholderText(tr("regex_placeholder"))
            for btn in container.findChildren(QtWidgets.QToolButton):
                text = btn.text()
                if text == "➕":
                    btn.setToolTip(tr("add_field_tooltip"))
                elif text == "➖":
                    btn.setToolTip(tr("remove_field_tooltip"))
                elif text == "🧪":
                    btn.setToolTip(tr("test_field_tooltip"))

        self.zone_widget.retranslate_ui()

    def remove_field(self, cont):
        for i, (_, _, widget, _) in enumerate(self.extraction_widgets):
            if widget is cont:
                widget.setParent(None)
                del self.extraction_widgets[i]
                break

        # ✅ Toujours garder au moins une ligne
        if len(self.extraction_widgets) == 0:
            self.add_field()

        self.refresh_change_fields()


    def open_rules_dialog(self):
        dlg = RulesDialog(self.rule_manager, self)
        dlg.exec_()

    def open_replace_table_dialog(self):
        dlg = CharReplacementsDialog(self.char_replacements, parent=self)
        if dlg.exec_() == QtWidgets.QDialog.Accepted:
            self.char_replacements = dlg.get_replacements()

    # ====================== Profils ======================

    def import_profile(self):
        path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self, tr("import_profile_dialog_title"), filter="Profil JSON (*.json)"
        )
        if not path:
            return
        try:
            profil = import_profile(path)
        except Exception as e:
            QtWidgets.QMessageBox.critical(self, tr("profile_import_error_title"), str(e))
            return

        # --- 1) CHAMPS D'EXTRACTION (regex) ---
        # purge UI
        for i in reversed(range(self.fields_layout.count())):
            w = self.fields_layout.itemAt(i).widget()
            if w:
                w.setParent(None)
        self.extraction_widgets.clear()

        loaded_fields = 0
        for fld in (profil.get("extraction") or []):
            name = (fld or {}).get("name", "")
            patt = (fld or {}).get("pattern", "")
            self.add_field()
            lbl, rex, _, _ = self.extraction_widgets[-1]
            lbl.setText(name)
            rex.setText(patt)
            loaded_fields += 1
        if loaded_fields == 0:
            self.add_field()

        # --- 2) TEMPLATE / REGLES / DECOUPE SIMPLE ---
        self.template_entry.setText(profil.get("template", ""))
        self.rule_manager.rules = [Rule.from_dict(r) for r in (profil.get("rules") or [])]
        self.split_regex_edit.setText(profil.get("split_regex", ""))

        desired_change_field = (profil.get("change_field") or "").strip()

        # --- 3) REMPLACEMENTS & ZONES (OCR + LANG) ---
        self.char_replacements = profil.get("char_replacements", {})

        # reset zones proprement
        if hasattr(self.zone_widget, "clear_zones"):
            try:
                self.zone_widget.clear_zones()
            except Exception:
                for tup in getattr(self.zone_widget, "zones", []):
                    cont = tup[4]  # container
                    cont.setParent(None)
                self.zone_widget.zones = []
        else:
            for tup in getattr(self.zone_widget, "zones", []):
                cont = tup[4]
                cont.setParent(None)
            self.zone_widget.zones = []

        loaded_zones = 0
        for z in (profil.get("zones") or []):
            self.zone_widget.add_zone()
            tup = self.zone_widget.zones[-1]
            name_edit  = tup[0]
            coord_edit = tup[1]
            patt_edit  = tup[2]
            newline_edit = tup[3] if len(tup) > 3 else None# caractere de remplacement de retour a la ligne
            ocr_btn    = tup[6] if len(tup) > 6 else None  # bouton OCR
            lang_edit  = tup[7] if len(tup) > 7 else None  # champ langue

            name_edit.setText((z or {}).get("name", ""))
            if all(k in (z or {}) for k in ("x1", "y1", "x2", "y2")):
                coord_edit.setText(f"X1={z['x1']},Y1={z['y1']},X2={z['x2']},Y2={z['y2']}")
            patt_edit.setText((z or {}).get("pattern", ""))

            if newline_edit is not None:
                newline_val = (z or {}).get("newline_replacement")
                if newline_val is None:
                    newline_val = " "
                newline_edit.setText(str(newline_val))

            if ocr_btn is not None:
                ocr_btn.setChecked(bool((z or {}).get("ocr", False)))
                if hasattr(self.zone_widget, "_style_ocr_button"):
                    self.zone_widget._style_ocr_button(ocr_btn)

            if lang_edit is not None:
                lang_edit.setText(str((z or {}).get("lang", "fra")).strip() or "fra")

            loaded_zones += 1

        if loaded_zones == 0:
            self.zone_widget.add_zone()

        # IMPORTANT : rafraîchir la combo APRÈS les zones
        self.refresh_change_fields()

        # Applique la sélection du champ de changement si connu (regex ou zone)
        if desired_change_field:
            self.change_checkbox.setChecked(True)
            idx = self.change_field_combo.findText(desired_change_field)
            if idx >= 0:
                self.change_field_combo.setCurrentIndex(idx)
        else:
            self.change_checkbox.setChecked(False)

        # --- 4) OPTIONS / CHEMINS / CSV ---
        self.csv_checkbox.setChecked(bool(profil.get("csv_enabled", False)))
        self.folder_mode_checkbox.setChecked(bool(profil.get("folder_mode", False)))
        self.archive_checkbox.setChecked(bool(profil.get("archive_enabled", False)))

        self.source_path = profil.get("source_path") or None
        self.out_dir     = profil.get("out_dir") or None
        self.archive_dir = profil.get("archive_dir") or None
        self.file_label.setText(self.source_path or tr("file_label_empty"))
        self.out_label.setText(self.out_dir or tr("destination_label_empty"))
        self.archive_label.setText(self.archive_dir or tr("archive_label_empty"))

        # Colonnes CSV sauvegardées (ordre + sélection)
        self.csv_selected_columns = profil.get("csv_selected_columns") or None
        self.retranslate_ui()

    def export_profile(self):
        path, _ = QtWidgets.QFileDialog.getSaveFileName(
            self, tr("export_profile_dialog_title"), filter="Profil JSON (*.json)"
        )
        if not path:
            return

        profile = {
            "extraction": [
                {"name": lbl.text(), "pattern": rex.text()}
                for lbl, rex, _, _ in self.extraction_widgets
                if lbl.text().strip() and rex.text().strip()
            ],
            "template": self.template_entry.text(),
            "rules": [r.to_dict() for r in self.rule_manager.rules],
            "split_regex": self.split_regex_edit.text(),
            "change_field": self.change_field_combo.currentText()
            if self.change_checkbox.isChecked() else "",
            "char_replacements": self.char_replacements,
            "zones": self.zone_widget.get_zones(),
            "csv_enabled": self.csv_checkbox.isChecked(),
            "folder_mode": self.folder_mode_checkbox.isChecked(),
            "archive_enabled": self.archive_checkbox.isChecked(),
            "source_path": self.source_path or "",
            "out_dir": self.out_dir or "",
            "archive_dir": self.archive_dir or "",
            "csv_selected_columns": self.csv_selected_columns or []
        }

        try:
            export_profile(profile, path)
            QtWidgets.QMessageBox.information(
                self,
                tr("profile_export_title"),
                tr("profile_export_success", path=path),
            )
        except Exception as e:
            QtWidgets.QMessageBox.critical(
                self,
                tr("profile_export_error_title"),
                str(e),
            )

    # ====================== Sélecteurs de chemins ======================

    def select_source(self):
        if self.folder_mode_checkbox.isChecked():
            path = QtWidgets.QFileDialog.getExistingDirectory(
                self, tr("select_folder_title")
            )
        else:
            path, _ = QtWidgets.QFileDialog.getOpenFileName(
                self, tr("select_source_title"), filter="PDF (*.pdf)"
            )
        if path:
            self.source_path = path
            self.file_label.setText(path)

    def select_archive_dir(self):
        path = QtWidgets.QFileDialog.getExistingDirectory(
            self, tr("archive_dialog_title")
        )
        if path:
            self.archive_dir = path
            self.archive_label.setText(path)

    def select_outdir(self):
        path = QtWidgets.QFileDialog.getExistingDirectory(
            self, tr("destination_dialog_title")
        )
        if path:
            self.out_dir = path
            self.out_label.setText(path)

    def toggle_source_mode(self, checked):
        self.select_btn.setText(
            tr("source_button_folder") if checked else tr("source_button_single")
        )

    def toggle_archive_mode(self, checked):
        self.archive_btn.setEnabled(checked)

    # ====================== Traitement ======================

    def process(self):
        if not self.source_path:
            QtWidgets.QMessageBox.warning(
                self,
                tr("error_title"),
                tr("no_source_selected"),
            )
            return
        if not self.out_dir:
            QtWidgets.QMessageBox.warning(
                self,
                tr("error_title"),
                tr("no_destination_selected"),
            )
            return

        # Collecte des paramètres
        extraction_fields = [
            (lbl.text().strip(), rex.text().strip())
            for lbl, rex, _, _ in self.extraction_widgets
            if lbl.text().strip() and rex.text().strip()
        ]
        template = self.template_entry.text()
        split_regex = self.split_regex_edit.text().strip()
        change_field = self.change_field_combo.currentText().strip() if self.change_checkbox.isChecked() else ""
        folder_mode = self.folder_mode_checkbox.isChecked()
        archive_enabled = self.archive_checkbox.isChecked()
        zone_fields = self.zone_widget.get_zones()

        # Popup de progression
        prog = RunProgress(self)
        prog.show()
        QtWidgets.QApplication.processEvents()

        def on_progress(evt: str, data: dict):
            if evt == "start":
                prog.start(int(data.get("total_files", 0)))
            elif evt == "file":
                prog.on_file(int(data.get("index", 0)), int(data.get("total", 0)), str(data.get("name", "")))
            elif evt == "file_done":
                prog.on_file_done(int(data.get("index", 0)), int(data.get("total", 0)),
                                  str(data.get("name", "")), int(data.get("segments", 0)))
            elif evt == "done":
                prog.finish(int(data.get("total_segments", 0)))
            QtWidgets.QApplication.processEvents()

        try:
            # 1) Découper/Renommer (avec callback de progression)
            total = process_documents(
                source_path=self.source_path,
                out_dir=self.out_dir,
                folder_mode=folder_mode,
                split_regex=split_regex,
                change_field=change_field,
                extraction_fields=extraction_fields,
                template=template,
                rule_manager=self.rule_manager,
                char_replacements=self.char_replacements,
                zone_fields=zone_fields,
                archive_dir=self.archive_dir,
                archive_enabled=archive_enabled,
                debug=True,
                progress=on_progress,  # <<< NOUVEAU
            )

            # 2) Export CSV (optionnel)
            if self.csv_checkbox.isChecked():
                try:
                    from exportCSV import process_and_export_csv
                    selected_cols = self.csv_selected_columns
                    if not selected_cols:
                        selected_cols = self.build_default_csv_columns(template, extraction_fields, zone_fields)

                    process_and_export_csv(
                        source_path=self.source_path,
                        out_dir=self.out_dir,
                        folder_mode=folder_mode,
                        split_regex=split_regex,
                        change_field=change_field,
                        extraction_fields=extraction_fields,
                        template=template,
                        rule_manager=self.rule_manager,
                        char_replacements=self.char_replacements,
                        zone_fields=zone_fields,
                        archive_dir=self.archive_dir,
                        archive_enabled=False,
                        debug=True,
                        zone_scale=2.0,
                        selected_columns=selected_cols,
                    )
                except Exception as e_csv:
                    QtWidgets.QMessageBox.warning(
                        self,
                        tr("csv_warning_title"),
                        tr("csv_warning_message", error=e_csv),
                    )

            # Fin propre (dans tous les cas on affichera aussi un message)
            on_progress("done", {"total_segments": total})
            QtWidgets.QMessageBox.information(
                self,
                tr("processing_done_title"),
                tr("processing_done_message", total=total),
            )
        except Exception as e:
            QtWidgets.QMessageBox.critical(
                self,
                tr("processing_error_title"),
                tr("processing_error_message", error=e),
            )
        finally:
            prog.close()

    # ====================== Outils ======================

    def test_regex_on_pdf(self, field_name, pattern, result_label):
        """Test rapide: lit tout le texte d’un PDF et cherche le pattern."""
        if not pattern.strip():
            result_label.setText(tr("regex_empty_warning"))
            result_label.setStyleSheet(tr("regex_test_result_style_error"))
            return

        path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self, tr("test_regex_dialog_title"), filter="PDF (*.pdf)"
        )
        if not path:
            return

        try:
            from PyPDF2 import PdfReader
            reader = PdfReader(path)
            text = ""
            for page in reader.pages:
                txt = page.extract_text()
                if txt:
                    text += txt + "\n"
            rx = re.compile(pattern)
            m = rx.search(text)
            if m:
                result = m.group(1) if m.lastindex and m.lastindex >= 1 else m.group(0)
                result_label.setText(tr("regex_success", name=field_name, value=result.strip()))
                result_label.setStyleSheet(tr("regex_test_result_style_ok"))
            else:
                result_label.setText(tr("regex_no_match"))
                result_label.setStyleSheet(tr("regex_test_result_style_error"))
        except Exception as e:
            result_label.setText(tr("regex_error", error=e))
            result_label.setStyleSheet(tr("regex_test_result_style_error"))

    # ====================== Options CSV ======================

    def build_default_csv_columns(self, template: str, extraction_fields, zone_fields):
        cols = []
        if re.search(r"\[Pages(\-|])", template or ""):
            cols.append("Pages")
        if re.search(r"\[i0+-\d+\]", template or ""):
            cols.append("Incrementeur")
        cols += [name for name, pat in (extraction_fields or []) if pat]
        if zone_fields:
            cols += [z["name"] for z in zone_fields]
        cols.append("Chemin")
        return cols

    def open_csv_options(self):
        if CsvOptionsDialog is None:
            QtWidgets.QMessageBox.warning(
                self,
                tr("csv_options_title"),
                tr("missing_csv_module_message"),
            )
            return

        # Reconstruit la proposition courante
        extraction_fields = []
        for lbl, rex, _, _ in self.extraction_widgets:
            name = lbl.text().strip()
            pat = rex.text().strip()
            if name and pat:
                extraction_fields.append((name, pat))
        template = self.template_entry.text()
        zone_fields = self.zone_widget.get_zones()

        all_cols = self.build_default_csv_columns(template, extraction_fields, zone_fields)

        saved = self.csv_selected_columns or []
        ordered_cols = []
        seen = set()
        for col in saved:
            if col in all_cols and col not in seen:
                ordered_cols.append(col)
                seen.add(col)
        for col in all_cols:
            if col not in seen:
                ordered_cols.append(col)
                seen.add(col)

        known = getattr(self, "_csv_known_columns", set())
        new_cols = [c for c in all_cols if c not in known]
        selected_set = set(saved)
        if new_cols:
            selected_set.update(new_cols)
        selected_for_dialog = None if not selected_set else [c for c in ordered_cols if c in selected_set]

        self._csv_known_columns = set(all_cols)

        dlg = CsvOptionsDialog(self, all_columns=ordered_cols, selected_columns=selected_for_dialog)
        if dlg.exec_() == QtWidgets.QDialog.Accepted:
            order = dlg.get_all_columns_in_current_order()
            selected = dlg.get_selected_columns()
            chosen = [c for c in order if c in selected]
            if "Chemin" in all_cols and "Chemin" not in chosen:
                chosen.append("Chemin")
            self.csv_selected_columns = chosen


# Entrée appli
def main():
    app = QtWidgets.QApplication(sys.argv)
    w = PDFSplitterRenamerApp()
    w.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
