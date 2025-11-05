# fichier : zone_extract_widget.py
from PyQt5 import QtWidgets, QtCore
import re
from zone_extract_gui import ZoneSelectorDialog, extract_text_from_zone

from i18n import tr


class ZoneExtractWidget(QtWidgets.QWidget):
    zones_changed = QtCore.pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.layout = QtWidgets.QVBoxLayout(self)
        self.zones = []
        self.add_zone()

    # --- helpers ---

    def _style_ocr_button(self, btn: QtWidgets.QToolButton):
        """Met à jour l'icône/tooltip selon l'état du toggle OCR."""
        if btn.isChecked():
            btn.setText(tr("ocr_on"))
            btn.setToolTip(tr("ocr_on_tooltip"))
        else:
            btn.setText(tr("ocr_off"))
            btn.setToolTip(tr("ocr_off_tooltip"))

    # --- API UI ---

    def add_zone(self):
        container = QtWidgets.QWidget(self)
        vbox = QtWidgets.QVBoxLayout(container)

        row = QtWidgets.QHBoxLayout()

        name_edit = QtWidgets.QLineEdit(tr("default_zone_name"), self)
        # name_edit.setFixedWidth(120)
        name_edit.textChanged.connect(self.zones_changed.emit)
        row.addWidget(name_edit)

        coord_edit = QtWidgets.QLineEdit("X1=0,Y1=0,X2=100,Y2=100", self)
        coord_edit.setPlaceholderText(tr("coords_placeholder"))
        # coord_edit.setFixedWidth(150)
        coord_edit.textChanged.connect(self.zones_changed.emit)
        row.addWidget(coord_edit)

        pattern_edit = QtWidgets.QLineEdit("", self)
        pattern_edit.setPlaceholderText(tr("pattern_placeholder"))
        # pattern_edit.setFixedWidth(150)
        pattern_edit.textChanged.connect(self.zones_changed.emit)
        row.addWidget(pattern_edit)

        newline_edit = QtWidgets.QLineEdit("", self)
        newline_edit.setPlaceholderText(tr("newline_placeholder"))
        newline_edit.setToolTip(tr("newline_tooltip"))
        # newline_edit.setFixedWidth(80)
        newline_edit.textChanged.connect(self.zones_changed.emit)
        row.addWidget(newline_edit)


        # 🟧/🟩 Toggle OCR par zone
        ocr_btn = QtWidgets.QToolButton(self)
        ocr_btn.setCheckable(True)
        ocr_btn.setChecked(False)  # False = mode normal (🟧)
        self._style_ocr_button(ocr_btn)
        ocr_btn.toggled.connect(lambda _=None, b=ocr_btn: (self._style_ocr_button(b), self.zones_changed.emit()))
        row.addWidget(ocr_btn)

        # Langue OCR (ex: 'fra', 'eng', 'deu', 'spa', 'fra+eng', ...)
        lang_edit = QtWidgets.QLineEdit("fra", self)
        lang_edit.setPlaceholderText(tr("lang_placeholder"))
        lang_edit.setFixedWidth(45)
        lang_edit.textChanged.connect(self.zones_changed.emit)
        row.addWidget(lang_edit)

        btn_add = QtWidgets.QToolButton(self)
        btn_add.setText("➕")
        btn_add.setToolTip(tr("add_zone_tooltip"))
        btn_add.clicked.connect(self.add_zone)
        row.addWidget(btn_add)

        btn_del = QtWidgets.QToolButton(self)
        btn_del.setText("➖")
        btn_del.setToolTip(tr("remove_zone_tooltip"))
        btn_del.setEnabled(len(self.zones) > 0)
        btn_del.clicked.connect(lambda _, w=container: self.remove_zone(w))
        row.addWidget(btn_del)

        btn_pick = QtWidgets.QToolButton(self)
        btn_pick.setText("🖌️")
        btn_pick.setToolTip(tr("pick_zone_tooltip"))
        btn_pick.clicked.connect(lambda _, ce=coord_edit: self.pick_coords(ce))
        row.addWidget(btn_pick)

        btn_test = QtWidgets.QToolButton(self)
        btn_test.setText("🧪")
        btn_test.setToolTip(tr("test_zone_tooltip"))
        row.addWidget(btn_test)

        vbox.addLayout(row)

        # Label résultat (sous la zone)
        result_label = QtWidgets.QLabel("")
        result_label.setStyleSheet(tr("regex_test_result_style_error"))
        result_label.setWordWrap(True)
        vbox.addWidget(result_label)

        # Connecter bouton test (respecte OCR + langue)
        btn_test.clicked.connect(
            lambda _, n=name_edit, c=coord_edit, p=pattern_edit, r=result_label,
                     obtn=ocr_btn, lg=lang_edit, nl=newline_edit:
                self.test_zone_on_pdf(
                    n.text(),
                    c.text(),
                    p.text(),
                    r,
                    obtn.isChecked(),
                    lg.text().strip(),
                    nl.text(),
                )
        )

        self.layout.addWidget(container)
        # On stocke aussi le bouton OCR et la langue dans le tuple
        # IMPORTANT : on ajoute lang_edit en dernier pour ne pas casser les indices existants ailleurs
        self.zones.append(
            (
                name_edit,
                coord_edit,
                pattern_edit,
                newline_edit,
                container,
                result_label,
                ocr_btn,
                lang_edit,
            )
        )
        self.zones_changed.emit()

    def retranslate_ui(self):
        for zone in self.zones:
            name_edit, coord_edit, pattern_edit, newline_edit, _, _, ocr_btn, lang_edit = zone
            if not name_edit.text().strip():
                name_edit.setText(tr("default_zone_name"))
            coord_edit.setPlaceholderText(tr("coords_placeholder"))
            pattern_edit.setPlaceholderText(tr("pattern_placeholder"))
            newline_edit.setPlaceholderText(tr("newline_placeholder"))
            newline_edit.setToolTip(tr("newline_tooltip"))
            lang_edit.setPlaceholderText(tr("lang_placeholder"))
            self._style_ocr_button(ocr_btn)
            # Boutons add/del/test are children of the same row; update tooltips
            for btn in zone[4].findChildren(QtWidgets.QToolButton):
                text = btn.text()
                if text == "➕":
                    btn.setToolTip(tr("add_zone_tooltip"))
                elif text == "➖":
                    btn.setToolTip(tr("remove_zone_tooltip"))
                elif text == "🖌️":
                    btn.setToolTip(tr("pick_zone_tooltip"))
                elif text == "🧪":
                    btn.setToolTip(tr("test_zone_tooltip"))

    def remove_zone(self, widget):
        for i, (_, _, _, _, cont, _, _, _) in enumerate(self.zones):
            if cont == widget:
                self.layout.removeWidget(cont)
                cont.setParent(None)
                self.zones.pop(i)
                self.zones_changed.emit()
                break

    def get_zones(self):
        """
        Retourne une liste de dicts zones :
        {"name","x1","y1","x2","y2","pattern"?(opt),"ocr":bool,"lang"?(opt),"newline_replacement":str}
        """
        output = []
        for name_edit, coord_edit, pattern_edit, newline_edit, _, _, ocr_btn, lang_edit in self.zones:
            name = name_edit.text().strip()
            if not name:
                continue
            zone = {"name": name}
            coord_text = coord_edit.text().strip()
            try:
                coords = self._parse_coords(coord_text)
                zone.update(coords)
            except ValueError:
                continue
            regex = pattern_edit.text().strip()
            if regex:
                zone["pattern"] = regex
            zone["ocr"] = bool(ocr_btn.isChecked())
            lang = (lang_edit.text() or "").strip()
            if lang:
                zone["lang"] = lang
            newline = newline_edit.text()
            if newline is None:
                newline = " "
            zone["newline_replacement"] = newline
            output.append(zone)
        return output

    def pick_coords(self, coord_edit):
        dlg = ZoneSelectorDialog(self)
        if dlg.exec_() == QtWidgets.QDialog.Accepted:
            coords = dlg.get_coords()
            if coords:
                x1, y1, x2, y2 = coords
                coord_edit.setText(f"X1={x1},Y1={y1},X2={x2},Y2={y2}")

    def _parse_coords(self, text):
        pattern = r'X1\s*=\s*(\d+),\s*Y1\s*=\s*(\d+),\s*X2\s*=\s*(\d+),\s*Y2\s*=\s*(\d+)'
        match = re.fullmatch(pattern, text, re.IGNORECASE)
        if not match:
            raise ValueError(f"Coordonnées invalides: {text}")
        x1, y1, x2, y2 = map(int, match.groups())
        return {"x1": x1, "y1": y1, "x2": x2, "y2": y2}

    @staticmethod
    def _apply_newline_replacement(text: str, replacement: str) -> str:
        if not text:
            return ""
        repl = " " if replacement is None else replacement
        if repl == "":
            return text.replace("\r\n", "").replace("\r", "").replace("\n", "")
        return text.replace("\r\n", repl).replace("\r", repl).replace("\n", repl)

    def test_zone_on_pdf(
        self,
        zone_name,
        coords_text,
        pattern,
        result_label,
        use_ocr=False,
        lang="",
        newline_text=" ",
    ):
        """Test une extraction de zone + regex (avec OCR optionnel) sur un PDF et affiche le résultat."""
        path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self, tr("zone_test_dialog_title"), filter="PDF (*.pdf)"
        )
        if not path:
            return

        try:
            coords = self._parse_coords(coords_text)
            extracted = extract_text_from_zone(
                path,
                (coords["x1"], coords["y1"], coords["x2"], coords["y2"]),
                use_ocr=use_ocr,
                tesseract_path=None,  # résolu en interne côté utilitaire
                lang=lang or None
            )

            val = extracted
            if pattern.strip():
                rx = re.compile(pattern)
                m = rx.search(extracted)
                if m:
                    val = m.group(1) if m.lastindex else m.group(0)
                    
            replacement = newline_text if newline_text is not None else " "
            val = self._apply_newline_replacement(val, replacement)

            if val.strip():
                result_label.setText(tr("regex_success", name=zone_name, value=val.strip()))
                result_label.setStyleSheet(tr("regex_test_result_style_ok"))
            else:
                result_label.setText(tr("regex_no_match"))
                result_label.setStyleSheet(tr("regex_test_result_style_error"))

        except Exception as e:
            result_label.setText(tr("regex_error", error=e))
            result_label.setStyleSheet(tr("regex_test_result_style_error"))
