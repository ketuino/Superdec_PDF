#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import csv
import shutil
import re
from typing import List, Tuple, Dict, Optional

from PDFSplitterRenamer import PDFSplitterRenamer
from rules_manager import RuleManager
from ocr_path import resolve_tesseract_path  # <<< ajout : résolution robuste de tesseract.exe


def _detect_default_columns(template: str,
                            extraction_fields: List[Tuple[str, str]],
                            zone_fields: Optional[List[Dict]]) -> List[str]:
    """Reconstruit l'ordre par défaut des colonnes comme avant."""
    cols: List[str] = []
    # Pages / Incrementeur selon présence dans le template
    if re.search(r"\[Pages(\-|])", template or ""):
        cols.append("Pages")
    if re.search(r"\[i0+-\d+\]", template or ""):
        cols.append("Incrementeur")
    # Champs regex
    cols += [name for name, pat in (extraction_fields or []) if pat]
    # Zones
    if zone_fields:
        cols += [z["name"] for z in zone_fields]
    # Chemin en dernier
    cols.append("Chemin")
    return cols


def process_and_export_csv(
    source_path: str,
    out_dir: str,
    folder_mode: bool,
    split_regex: Optional[str],
    change_field: Optional[str],
    extraction_fields: List[Tuple[str, str]],
    template: str,
    rule_manager: Optional[RuleManager] = None,
    char_replacements: Optional[Dict[str, str]] = None,
    zone_fields: Optional[List[Dict]] = None,
    archive_dir: Optional[str] = None,
    archive_enabled: bool = False,
    debug: bool = False,
    zone_scale: float = 2.0,
    selected_columns: Optional[List[str]] = None,   # ordre + sélection depuis l'UI/profil
) -> int:
    """
    Découpe/renomme via PDFSplitterRenamer et génère un CSV listant les extractions.
    Gère l'ordre et la sélection des colonnes (post-traitement UI).
    La colonne 'Chemin' est normalisée en antislash '\\' (Windows).
    """

    # Compile des regex d'extraction
    compiled_extractions: List[Tuple[str, re.Pattern]] = []
    for name, pat in (extraction_fields or []):
        if pat:
            try:
                compiled_extractions.append((name, re.compile(pat)))
            except re.error:
                pass

    # Si le champ de changement correspond à une regex d'extraction, on l'utilise
    change_regex: Optional[re.Pattern] = None
    if change_field:
        for nm, rx in compiled_extractions:
            if nm == change_field:
                change_regex = rx
                break

    # Colonnes à exporter (ordre final)
    default_cols = _detect_default_columns(template, extraction_fields, zone_fields)
    columns = selected_columns[:] if selected_columns else default_cols

    # On collectera des dictionnaires "col -> valeur" pour chaque segment
    rows_dicts: List[Dict[str, str]] = []

    # Callback injecté dans le moteur pour collecter les valeurs
    def on_segment(info: dict):
        vals = info.get("values", {}) or {}
        filepath = info.get("filepath") or info.get("filename") or ""
        # 🔧 normalise en backslashes pour Windows (même si l'OS renvoie des '/')
        filepath_norm = os.path.normpath(str(filepath)).replace("/", "\\")
        pages_count = int(info.get("pages_count", 0) or 0)
        incr_str = info.get("incr", "")

        # Pages avec padding s'il est spécifié dans le template
        m = re.search(r"\[Pages-(0+)\]", template or "")
        if m:
            pages_val = str(pages_count).zfill(len(m.group(1)))
        else:
            pages_val = str(pages_count)

        # On construit un dict "col->valeur" comprenant toutes les colonnes potentielles
        row_map: Dict[str, str] = {}
        if "Pages" in default_cols:
            row_map["Pages"] = pages_val
        if "Incrementeur" in default_cols:
            row_map["Incrementeur"] = incr_str

        # Champs regex
        for nm, _ in compiled_extractions:
            row_map[nm] = ("" if vals.get(nm) is None else str(vals.get(nm)).strip())

        # Zones
        for z in (zone_fields or []):
            key = z["name"]
            row_map[key] = ("" if vals.get(key) is None else str(vals.get(key)).strip())

        # Chemin normalisé
        row_map["Chemin"] = filepath_norm

        rows_dicts.append(row_map)

        if debug:
            print(f"[CSV] +1 ligne ({os.path.basename(filepath_norm)})")

    # --- Résoudre Tesseract une fois et propager au moteur (GUI/CLI/packagé) ---
    tesseract_bin = resolve_tesseract_path(None, debug=debug)

    # Préparation du splitter
    splitter = PDFSplitterRenamer(
        split_pattern=split_regex or None,
        change_regex=change_regex,
        extraction_rules=compiled_extractions,
        template=template,
        char_replacements=char_replacements or {},
        rule_manager=rule_manager,
        debug=debug,
        zone_fields=zone_fields or [],
        change_field_name=change_field,
        zone_scale=zone_scale,
        on_segment=on_segment,          # clé de voûte pour le CSV
        tesseract_path=tesseract_bin,   # <<< passe le chemin détecté
    )

    os.makedirs(out_dir, exist_ok=True)

    # Lancement
    total = 0
    if folder_mode:
        for fname in os.listdir(source_path):
            if not fname.lower().endswith(".pdf"):
                continue
            src_file = os.path.join(source_path, fname)
            total += splitter.process(src_file, out_dir)
            if archive_enabled and archive_dir:
                os.makedirs(archive_dir, exist_ok=True)
                shutil.move(src_file, os.path.join(archive_dir, fname))
    else:
        total = splitter.process(source_path, out_dir)
        if archive_enabled and archive_dir:
            os.makedirs(archive_dir, exist_ok=True)
            base_src = os.path.basename(source_path)
            shutil.move(source_path, os.path.join(archive_dir, base_src))

    # Écriture du CSV (ordre/visibilité respectés)
    base = os.path.basename(source_path.rstrip("/\\")) if source_path else "export"
    csv_name = f"{base}.csv"
    csv_path = os.path.join(out_dir, csv_name)

    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, delimiter=";")
        writer.writerow(columns)
        for row_map in rows_dicts:
            row = [
                (row_map.get(col, "") or "").replace("\r", " ").replace("\n", " ").strip()
                for col in columns
            ]
            writer.writerow(row)

    if debug:
        print(f"[CSV] écrit : {csv_path} ({len(rows_dicts)} lignes) | colonnes: {columns}")

    return total
