# fichier : PDFSplitterRenamer.py
#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import re
import tempfile
import subprocess
import fitz  # PyMuPDF
from pypdf import PdfReader, PdfWriter
from Placeholders import PlaceholderManager
from ocr_path import resolve_tesseract_path


class PDFSplitterRenamer:
    """
    Découpe un PDF et renomme les segments selon un template.

    Déclencheurs pris en charge :
      - Motif de découpe simple (split_regex)
      - Découpe sur changement de champ :
          * via regex (change_regex)
          * via ZONE nommée (change_field_name qui correspond à une zone)
      - Règles externes (split_before / split_after / rename_only) si rule_manager est branché
      - Fallback : changement de valeurs dans extraction_rules

    Notes :
      - Les zones servent au nommage (placeholders <NomZone>) ET au split si on les choisit.
      - L’incrément [i000-0] avance après chaque segment écrit.
      - L’extension .pdf est ajoutée si manquante.
      - Optionnel : `on_segment(info_dict)` est appelé à chaque segment finalisé.
      - Optionnel : OCR par zone (zone["ocr"]=True) via tesseract.exe
    """

    def __init__(self,
                 split_pattern: str = None,
                 change_regex: re.Pattern = None,
                 extraction_rules: list = None,  # [(name, compiled_regex), ...]
                 template: str = None,
                 char_replacements: dict = None,
                 rule_manager=None,
                 debug: bool = False,
                 zone_fields: list = None,       # [{"name","x1","y1","x2","y2","pattern"?,"ocr"?}, ...]
                 change_field_name: str = None,  # nom du champ choisi pour "découpe sur changement"
                 zone_scale: float = 2.0,        # facteur d’échelle px->pt si zones issues d’un aperçu
                 on_segment=None,                # callback appelé à chaque segment
                 tesseract_path: str = None      # chemin vers tesseract.exe (Windows)
                 ):
        self.split_regex = re.compile(split_pattern) if split_pattern else None
        self.change_regex = change_regex
        self.extraction_rules = extraction_rules or []
        self.char_replacements = char_replacements or {}
        self.rule_manager = rule_manager
        self.debug = debug
        self.template = template or ""
        self.ph_mgr = PlaceholderManager(self.template)
        self.zone_fields = zone_fields or []
        self.change_field_name = change_field_name
        self.zone_scale = zone_scale
        self.on_segment = on_segment
        # Détection tesseract robuste (dev, CLI, PyInstaller)
        self.tesseract_path = resolve_tesseract_path(tesseract_path, debug=self.debug)

        # Détection tesseract par défaut : .\tesseract\tesseract.exe
        if tesseract_path is None:
            base_dir = os.path.dirname(os.path.abspath(__file__))
            root = os.path.abspath(os.path.join(base_dir, os.pardir))
            tesseract_path = os.path.join(root, "tesseract", "tesseract.exe")
        self.tesseract_path = tesseract_path

    # ---------------------- utilitaires zones & nommage ----------------------

    def _ocr_zone(self, doc: fitz.Document, page_idx: int, rect: fitz.Rect, lang: str = None) -> str:
        """Rastérise rect et lance tesseract.exe, retourne le texte OCR (lang facultative)."""
        if not self.tesseract_path or not os.path.exists(self.tesseract_path):
            if self.debug and not hasattr(self, "_tess_warned"):
                print("[OCR] tesseract.exe introuvable → OCR désactivé (fallback texte/zone vide).")
                self._tess_warned = True
            return ""

        page = doc.load_page(page_idx)
        mat = fitz.Matrix(3, 3)
        pix = page.get_pixmap(matrix=mat, clip=rect, alpha=False)
        with tempfile.TemporaryDirectory() as tmp:
            img_path = os.path.join(tmp, "zone.png")
            pix.save(img_path)
            cmd = [self.tesseract_path, img_path, "stdout", "--psm", "6", "--oem", "1"]
            if lang:
                cmd += ["--lang", str(lang)]
            try:
                out = subprocess.check_output(cmd, stderr=subprocess.STDOUT)
                return out.decode("utf-8", errors="ignore").strip()
            except Exception as e:
                if self.debug:
                    print(f"[OCR] échec tesseract: {e}")
                return ""
                
    def _get_zone_value(self, zone: dict, text_accum: str, doc: fitz.Document, page_idx: int) -> str:
        """
        Retourne la valeur d'une zone (rectangle sur page_idx) avec option pattern interne,
        OCR si zone['ocr'] == True et langue zone['lang'] éventuelle.
        """
        if page_idx < 0 or page_idx >= doc.page_count:
            raw = ""
        else:
            try:
                sx = sy = float(self.zone_scale) if self.zone_scale else 1.0
                rect = fitz.Rect(zone["x1"] / sx, zone["y1"] / sy, zone["x2"] / sx, zone["y2"] / sy)
                use_ocr = bool(zone.get("ocr", False))
                lang = (zone.get("lang") or "").strip() or None

                if use_ocr:
                    raw = self._ocr_zone(doc, page_idx, rect, lang=lang) or ""
                    # secours : si ocr vide, on tente get_textbox
                    if not raw:
                        page = doc.load_page(page_idx)
                        raw = page.get_textbox(rect).strip() or ""
                else:
                    page = doc.load_page(page_idx)
                    raw = page.get_textbox(rect).strip() or ""

                # Secours si le scale est mal réglé (on essaie coords bruts)
                if not raw:
                    rect2 = fitz.Rect(zone["x1"], zone["y1"], zone["x2"], zone["y2"])
                    if use_ocr:
                        raw = self._ocr_zone(doc, page_idx, rect2, lang=lang) or ""
                        if not raw:
                            page = doc.load_page(page_idx)
                            raw = page.get_textbox(rect2).strip() or ""
                    else:
                        page = doc.load_page(page_idx)
                        raw = page.get_textbox(rect2).strip() or ""

            except Exception as e:
                if self.debug:
                    print(f"[ZONE] erreur extraction zone {zone.get('name')} p{page_idx+1}: {e}")
                raw = ""

        if not raw:
            return ""

        value = raw
        pattern = zone.get("pattern")
        if pattern:
            try:
                rx = re.compile(pattern)
                m = rx.search(raw)
                if not m:
                    return ""
                value = (m.group(1) if m.lastindex else m.group(0)).strip()
            except re.error:
                return ""

        return self._apply_zone_newline_replacement(value, zone)

    @staticmethod
    def _apply_zone_newline_replacement(text: str, zone: dict) -> str:
        if not text:
            return ""
        repl = zone.get("newline_replacement")
        if repl is None:
            repl = zone.get("newline_replace")
        if repl is None:
            repl = " "
        repl = str(repl)
        if repl == "":
            return text.replace("\r\n", "").replace("\r", "").replace("\n", "")
        return text.replace("\r\n", repl).replace("\r", repl).replace("\n", repl)

    def _sanitize_filename(self, raw: str) -> str:
        """Nettoie et garantit l'extension .pdf."""
        for old, new in self.char_replacements.items():
            raw = raw.replace(old, new)
        fname = re.sub(r'[\/\\:*?"<>|\r\n\t]+', "-", raw)
        fname = re.sub(r'-{2,}', "-", fname).strip('- ').strip()
        if not fname.lower().endswith(".pdf"):
            fname = f"{fname}.pdf"
        return fname

    def _finalize_segment_common(self, writer: PdfWriter, text_accum: str,
                                 first_page_idx: int, pdf_path: str, out_dir: str,
                                 debug_label: str):
        """
        Écrit le segment, calcule les placeholders (regex + zones), incrémente l’indexeur.
        Appelle éventuellement le callback `on_segment`.
        """
        # 1) valeurs depuis regex d'extraction
        vals = {}
        for name, rx in self.extraction_rules:
            m = rx.search(text_accum)
            vals[name] = (m.group(1).strip() if m and m.lastindex else (m.group(0).strip() if m else ""))

        # 2) valeurs issues de zones
        doc = fitz.open(pdf_path)
        try:
            for z in self.zone_fields:
                vals[z["name"]] = self._get_zone_value(z, text_accum, doc, first_page_idx)
        finally:
            doc.close()

        # 3) rendu du nom (ajout du [SourcePDF])
        count_pages = len(writer.pages)
        raw_name = self.ph_mgr.substitute(vals, count_pages, source_name=pdf_path)
        fname = self._sanitize_filename(raw_name)

        os.makedirs(out_dir, exist_ok=True)
        target = os.path.join(out_dir, fname)
        with open(target, "wb") as f:
            writer.write(f)

        # 🔎 callback CSV/monitoring
        if callable(self.on_segment):
            incr_str = ""
            if hasattr(self.ph_mgr, "_incr_token") and getattr(self.ph_mgr, "_incr_token"):
                pad = getattr(self.ph_mgr, "_incr_pad", 0)
                counter = getattr(self.ph_mgr, "_incr_counter", 0)
                try:
                    incr_str = str(counter).zfill(int(pad))
                except Exception:
                    incr_str = str(counter)
            self.on_segment({
                "pages_count": count_pages,
                "values": vals,
                "filename": fname,
                "filepath": target,
                "incr": incr_str
            })

        # 4) avance l’incrément
        self.ph_mgr.next_increment()

        if self.debug:
            print(f"[DEBUG] {debug_label} -> {fname}")

    # ------------------------------ API publique -----------------------------

    def process(self, pdf_path: str, out_dir: str) -> int:
        """Choisit la stratégie. Si rule_manager est défini, on l'utilise."""
        if self.rule_manager and getattr(self.rule_manager, "rules", None):
            return self._process_with_rules(pdf_path, out_dir)
        return self._process_traditional(pdf_path, out_dir)

    # ----------------------- moteurs de découpe internes ---------------------

    def _process_traditional(self, pdf_path: str, out_dir: str) -> int:
        reader = PdfReader(pdf_path)
        doc_fitz = fitz.open(pdf_path)  # pour zones (incl. OCR)
        try:
            segments = 0
            current_writer = None
            current_text = ""
            first_page_idx_of_segment = -1

            prev_change_val = None     # pour regex
            prev_zone_val = None       # pour zone

            # si change_field_name correspond à une zone, on l'utilise pour le split
            change_zone = None
            if self.change_field_name:
                for z in self.zone_fields:
                    if z.get("name") == self.change_field_name:
                        change_zone = z
                        break

            def finalize():
                nonlocal segments, current_writer, current_text, first_page_idx_of_segment
                self._finalize_segment_common(
                    current_writer, current_text, first_page_idx_of_segment,
                    pdf_path, out_dir, debug_label=f"(traditional) segment #{segments+1}"
                )
                segments += 1
                current_writer = None
                current_text = ""
                first_page_idx_of_segment = -1

            for i, page in enumerate(reader.pages):
                text = page.extract_text() or ""
                split_before = False

                # 1) split_regex simple
                if self.split_regex and self.split_regex.search(text):
                    split_before = True

                # 2) découpe sur changement de champ via REGEX
                elif self.change_regex:
                    m = self.change_regex.search(text)
                    if m:
                        curr = (m.group(1) if m.lastindex else m.group(0)).strip()
                        if current_writer is None or (prev_change_val is not None and curr != prev_change_val):
                            split_before = True
                        prev_change_val = curr

                # 3) découpe sur changement de champ via ZONE
                elif change_zone is not None:
                    curr_zone_val = self._get_zone_value(change_zone, text, doc_fitz, i)
                    if current_writer is None:
                        split_before = True
                    elif curr_zone_val != prev_zone_val:
                        split_before = True
                    prev_zone_val = curr_zone_val

                # 4) fallback : autres extractions
                else:
                    for _, rx in self.extraction_rules:
                        m = rx.search(text)
                        if not m:
                            continue
                        curr = (m.group(1) if m.lastindex else m.group(0)).strip()
                        if current_writer is None or prev_change_val is None or curr != prev_change_val:
                            split_before = True
                            prev_change_val = curr
                            break

                # ✅ permet aussi le “rename-only” (ouvre au début sans déclencheur)
                if split_before or current_writer is None:
                    if current_writer is not None and split_before:
                        finalize()
                    if current_writer is None or split_before:
                        current_writer = PdfWriter()
                        first_page_idx_of_segment = i

                # Ajout de page et texte
                current_writer.add_page(page)
                current_text += ("\n" + text) if current_text else text

            if current_writer is not None:
                finalize()

            return segments
        finally:
            doc_fitz.close()

    def _process_with_rules(self, pdf_path: str, out_dir: str) -> int:
        # inchangé vs logique précédente (utilise _get_zone_value pour les zones)
        reader = PdfReader(pdf_path)
        doc_fitz = fitz.open(pdf_path)
        try:
            segments = 0
            current_writer = None
            current_text = ""
            first_page_idx_of_segment = -1

            prev_change_val = None
            prev_zone_val = None

            change_zone = None
            if self.change_field_name:
                for z in self.zone_fields:
                    if z.get("name") == self.change_field_name:
                        change_zone = z
                        break

            def finalize():
                nonlocal segments, current_writer, current_text, first_page_idx_of_segment
                self._finalize_segment_common(
                    current_writer, current_text, first_page_idx_of_segment,
                    pdf_path, out_dir, debug_label=f"(rules) segment #{segments+1}"
                )
                segments += 1
                current_writer = None
                current_text = ""
                first_page_idx_of_segment = -1

            for i, page in enumerate(reader.pages):
                text = page.extract_text() or ""
                actions = []
                if self.rule_manager:
                    try:
                        actions = self.rule_manager.get_actions_for_text(text) or []
                    except Exception:
                        actions = []

                split_before = any(act == "split_before" for _, act in actions)
                split_after  = any(act == "split_after"  for _, act in actions)
                rename_only  = any(act == "rename_only"  for _, act in actions)

                if not actions:
                    if self.split_regex and self.split_regex.search(text):
                        split_before = True
                    elif self.change_regex:
                        m = self.change_regex.search(text)
                        if m:
                            curr = (m.group(1) if m.lastindex else m.group(0)).strip()
                            if current_writer is None or (prev_change_val is not None and curr != prev_change_val):
                                split_before = True
                            prev_change_val = curr
                    elif change_zone is not None:
                        curr_zone_val = self._get_zone_value(change_zone, text, doc_fitz, i)
                        if current_writer is None:
                            split_before = True
                        elif curr_zone_val != prev_zone_val:
                            split_before = True
                        prev_zone_val = curr_zone_val
                    else:
                        for _, rx in self.extraction_rules:
                            m = rx.search(text)
                            if not m:
                                continue
                            curr = (m.group(1) if m.lastindex else m.group(0)).strip()
                            if current_writer is None or prev_change_val is None or curr != prev_change_val:
                                split_before = True
                                prev_change_val = curr
                                break

                if split_before or current_writer is None:
                    if current_writer is not None and split_before:
                        finalize()
                    if current_writer is None or split_before:
                        current_writer = PdfWriter()
                        first_page_idx_of_segment = i

                current_writer.add_page(page)
                current_text += ("\n" + text) if current_text else text

                if split_after:
                    finalize()
                elif rename_only:
                    finalize()
                    current_writer = PdfWriter()
                    first_page_idx_of_segment = i

            if current_writer is not None:
                finalize()

            return segments
        finally:
            doc_fitz.close()
