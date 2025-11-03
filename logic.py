#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import re
import shutil
from typing import Optional, List, Tuple, Dict, Callable

from PDFSplitterRenamer import PDFSplitterRenamer
from rules_manager import RuleManager
from ocr_path import resolve_tesseract_path  # <<< ajout : résolution robuste de tesseract.exe


def process_documents(
    source_path: str,
    out_dir: str,
    folder_mode: bool,
    split_regex: Optional[str],
    change_field: Optional[str],
    extraction_fields: List[Tuple[str, str]],
    template: str,
    rule_manager: Optional[RuleManager],
    debug: bool,
    export_csv: bool = False,
    archive_enabled: bool = False,
    archive_dir: Optional[str] = None,
    char_replacements: Optional[Dict[str, str]] = None,
    zone_fields: Optional[List[Dict]] = None,
    zone_scale: float = 2.0,
    progress: Optional[Callable[[str, dict], None]] = None,   # callback(evt, data) ou None
) -> int:
    """
    :param progress: callback(evt: str, data: dict) ou None. Événements:
                     - "start": {"total_files": int}
                     - "file": {"index": int, "total": int, "name": str}
                     - "file_done": {"index": int, "total": int, "name": str, "segments": int}
                     - "done": {"total_segments": int}
    """
    # ——— Préparation des règles d’extraction ———
    extraction_rules: List[Tuple[str, re.Pattern]] = []
    for name, pattern in (extraction_fields or []):
        if pattern:
            extraction_rules.append((name, re.compile(pattern)))

    # ——— Motif de découpe simple ———
    split_pattern: Optional[str] = split_regex or None

    # ——— change_regex si le champ choisi correspond à une regex d’extraction ———
    change_regex: Optional[re.Pattern] = None
    if change_field:
        for name, rx in extraction_rules:
            if name == change_field:
                change_regex = rx
                break
    # Si le champ n’a pas de regex, ce sera une ZONE : le moteur gérera le split via change_field_name.

    # --- Résoudre Tesseract une fois et propager au moteur (GUI/CLI/packagé) ---
    tesseract_bin = resolve_tesseract_path(None, debug=debug)

    splitter = PDFSplitterRenamer(
        split_pattern=split_pattern,
        change_regex=change_regex,
        extraction_rules=extraction_rules,
        template=template,
        char_replacements=char_replacements or {},
        rule_manager=rule_manager,
        debug=debug,
        zone_fields=zone_fields or [],
        change_field_name=change_field,
        zone_scale=zone_scale,
        tesseract_path=tesseract_bin,  # <<< passe le chemin détecté
    )

    os.makedirs(out_dir, exist_ok=True)

    def _process_one(pdf_file: str) -> int:
        return splitter.process(pdf_file, out_dir)

    total_segments = 0

    if folder_mode:
        files = [f for f in os.listdir(source_path) if f.lower().endswith(".pdf")]
        files.sort()
        total_files = len(files)
        if progress:
            progress("start", {"total_files": total_files})
        for idx, fname in enumerate(files, start=1):
            src_file = os.path.join(source_path, fname)
            if progress:
                progress("file", {"index": idx, "total": total_files, "name": fname})
            segs = _process_one(src_file)
            total_segments += segs
            if progress:
                progress("file_done", {"index": idx, "total": total_files, "name": fname, "segments": segs})
            if archive_enabled and archive_dir:
                os.makedirs(archive_dir, exist_ok=True)
                shutil.move(src_file, os.path.join(archive_dir, fname))
    else:
        if progress:
            progress("start", {"total_files": 1})
            progress("file", {"index": 1, "total": 1, "name": os.path.basename(source_path)})
        segs = _process_one(source_path)
        total_segments += segs
        if progress:
            progress("file_done", {"index": 1, "total": 1, "name": os.path.basename(source_path), "segments": segs})
        if archive_enabled and archive_dir:
            os.makedirs(archive_dir, exist_ok=True)
            base = os.path.basename(source_path)
            shutil.move(source_path, os.path.join(archive_dir, base))

    if progress:
        progress("done", {"total_segments": total_segments})

    return total_segments
