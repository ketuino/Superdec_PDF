#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Traitement headless (sans UI) pour Superdec.

Usage minimal :
    python headless.py --profile "C:\\chemin\\mon_profil.json"

Overrides possibles :
    --source "C:\\PDFs"          (dossier ou fichier PDF)
    --out "C:\\Sortie"
    --archive "C:\\Archive"      (si archive_enabled est True)
    --folder                     (forçage mode dossier)
    --single                     (forçage mode fichier unique)
    --no-csv                     (désactive l'export CSV)
    --debug

Tout le reste est lu depuis le JSON de profil :
 - extraction (champs regex)
 - zones (coordonnées + ocr)
 - change_field (champ ou zone)
 - split_regex
 - template (placeholders)
 - csv_selected_columns (ordre + filtrage)
 - archive_enabled / archive_dir
 - folder_mode
 - char_replacements
 - rules
 - zone_scale (si présent, sinon 2.0)
"""

import os
import sys
import argparse
from typing import Optional, List, Tuple, Dict

from importExport import import_profile
from rules_manager import Rule, RuleManager
from logic import process_documents

# L'export CSV lit l'ordre/filtrage des colonnes via selected_columns
from exportCSV import process_and_export_csv
from language import tr


def _build_rule_manager(profil: dict) -> RuleManager:
    rm = RuleManager()
    rules = profil.get("rules") or []
    rm.rules = [Rule.from_dict(r) for r in rules]
    return rm


def _ensure_path(desc: str, path: Optional[str], must_exist: bool = True, is_dir: Optional[bool] = None):
    if not path:
        raise ValueError(tr("{desc} non spécifié", desc=desc))
    if must_exist and not os.path.exists(path):
        raise FileNotFoundError(tr("{desc} introuvable : {path}", desc=desc, path=path))
    if is_dir is True and not os.path.isdir(path):
        raise NotADirectoryError(tr("{desc} n'est pas un dossier : {path}", desc=desc, path=path))
    if is_dir is False and not os.path.isfile(path):
        raise FileNotFoundError(tr("{desc} n'est pas un fichier : {path}", desc=desc, path=path))


def _print_progress(evt: str, data: dict, quiet: bool = False):
    if quiet:
        return
    if evt == "start":
        total = int(data.get("total_files", 0))
        print(tr("[START] {total} fichier(s) à traiter", total=total))
    elif evt == "file":
        idx = data.get("index")
        total = data.get("total")
        name = data.get("name")
        print(tr("[RUN]   [{idx}/{total}] {name}", idx=idx, total=total, name=name))
    elif evt == "file_done":
        idx = data.get("index")
        total = data.get("total")
        name = data.get("name")
        segs = data.get("segments", 0)
        print(tr("[DONE]  [{idx}/{total}] {name} → {segments} segment(s)", idx=idx, total=total, name=name, segments=segs))
    elif evt == "done":
        total_segments = data.get("total_segments", 0)
        print(tr("[END]   Total segments : {total_segments}", total_segments=total_segments))


def run_headless(profile_path: str,
                 source_override: Optional[str] = None,
                 out_override: Optional[str] = None,
                 archive_override: Optional[str] = None,
                 force_folder: Optional[bool] = None,
                 force_single: Optional[bool] = None,
                 disable_csv: bool = False,
                 debug: bool = False) -> int:
    """Retourne le nombre total de segments générés. Lève en cas d'erreur sérieuse."""
    # 1) Lire le profil
    profil = import_profile(profile_path)

    # 2) Construire RuleManager
    rule_manager = _build_rule_manager(profil)

    # 3) Paramètres issus du profil (avec overrides CLI)
    source_path = source_override or profil.get("source_path") or ""
    out_dir     = out_override   or profil.get("out_dir") or ""
    archive_dir = archive_override if archive_override is not None else (profil.get("archive_dir") or "")

    folder_mode_profile = bool(profil.get("folder_mode", False))
    if force_folder is True:
        folder_mode = True
    elif force_single is True:
        folder_mode = False
    else:
        folder_mode = folder_mode_profile

    archive_enabled = bool(profil.get("archive_enabled", False))
    if archive_override is not None and archive_override != "":
        # Si on fournit un chemin d'archive en CLI, on active implicitement
        archive_enabled = True

    # Extraction regex
    extraction_fields: List[Tuple[str, str]] = []
    for fld in profil.get("extraction") or []:
        if not fld:
            continue
        name = (fld.get("name") or "").strip()
        patt = (fld.get("pattern") or "").strip()
        if name and patt:
            extraction_fields.append((name, patt))

    # Zones (incluant OCR)
    zones: List[Dict] = []
    for z in profil.get("zones") or []:
        if not z:
            continue
        name = (z.get("name") or "").strip()
        if not name:
            continue
        if not all(k in z for k in ("x1", "y1", "x2", "y2")):
            continue
        zone = {
            "name": name,
            "x1": int(z["x1"]),
            "y1": int(z["y1"]),
            "x2": int(z["x2"]),
            "y2": int(z["y2"]),
        }
        patt = (z.get("pattern") or "").strip()
        if patt:
            zone["pattern"] = patt
        zone["ocr"] = bool(z.get("ocr", False))
        newline_val = z.get("newline_replacement")
        if newline_val is None:
            newline_val = " "
        zone["newline_replacement"] = str(newline_val)
        zones.append(zone)

    split_regex   = (profil.get("split_regex") or "").strip() or None
    change_field  = (profil.get("change_field") or "").strip() or ""
    template      = profil.get("template") or ""
    char_repl     = profil.get("char_replacements") or {}
    csv_enabled   = bool(profil.get("csv_enabled", False)) and not disable_csv
    csv_selected_columns = profil.get("csv_selected_columns") or None
    zone_scale    = float(profil.get("zone_scale", 2.0))

    # 4) Vérifs chemins
    if folder_mode:
        _ensure_path(tr("Dossier source"), source_path, True, is_dir=True)
    else:
        _ensure_path(tr("Fichier source"), source_path, True, is_dir=False)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    else:
        raise ValueError(tr("Dossier de sortie non spécifié"))

    if archive_enabled:
        if not archive_dir:
            raise ValueError(tr("Archive activée mais 'archive_dir' vide"))
        os.makedirs(archive_dir, exist_ok=True)

    # 5) Lancer le traitement principal
    def _progress(evt, data):
        _print_progress(evt, data, quiet=False)

    total_segments = process_documents(
        source_path=source_path,
        out_dir=out_dir,
        folder_mode=folder_mode,
        split_regex=split_regex,
        change_field=change_field,
        extraction_fields=extraction_fields,
        template=template,
        rule_manager=rule_manager,
        debug=debug,
        export_csv=False,  # export CSV fait juste après
        archive_enabled=archive_enabled,
        archive_dir=archive_dir,
        char_replacements=char_repl,
        zone_fields=zones,
        zone_scale=zone_scale,
        progress=_progress,
    )

    # 6) Export CSV (facultatif)
    if csv_enabled:
        process_and_export_csv(
            source_path=source_path,
            out_dir=out_dir,
            folder_mode=folder_mode,
            split_regex=split_regex,
            change_field=change_field,
            extraction_fields=extraction_fields,
            template=template,
            rule_manager=rule_manager,
            char_replacements=char_repl,
            zone_fields=zones,
            archive_dir=archive_dir,
            archive_enabled=False,  # pas d'archive pendant l'export CSV
            debug=debug,
            zone_scale=zone_scale,
            selected_columns=csv_selected_columns,  # ← ordre + filtrage depuis le profil
        )

    return total_segments


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description=tr("Superdec - mode headless (sans UI)"))
    p.add_argument("--profile", required=True, help=tr("Chemin du profil JSON"))
    p.add_argument("--source", help=tr("Override du chemin source (fichier ou dossier)"))
    p.add_argument("--out", help=tr("Override du dossier de sortie"))
    p.add_argument(
        "--archive",
        help=tr("Override du dossier d'archive (active aussi archive_enabled)"),
    )
    g = p.add_mutually_exclusive_group()
    g.add_argument("--folder", action="store_true", help=tr("Force le mode dossier"))
    g.add_argument("--single", action="store_true", help=tr("Force le mode fichier unique"))
    p.add_argument(
        "--no-csv",
        action="store_true",
        help=tr("Désactive l'export CSV, même si actif dans le profil"),
    )
    p.add_argument("--debug", action="store_true", help=tr("Logs supplémentaires"))
    return p.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    try:
        total = run_headless(
            profile_path=args.profile,
            source_override=args.source,
            out_override=args.out,
            archive_override=args.archive,
            force_folder=args.folder,
            force_single=args.single,
            disable_csv=args.no_csv,
            debug=args.debug,
        )
        print(tr("\n✅ Terminé : {total} segment(s) généré(s).", total=total))
        return 0
    except Exception as e:
        print(tr("\n❌ Erreur : {error}", error=e), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
