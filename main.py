#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import sys
import argparse
import ctypes
import msvcrt

# Import headless sans PyQt (utile sur une machine sans GUI)
from headless import run_headless


def _ensure_console_for_headless():
    """
    Si l'exécutable a été construit en --windowed (pas de console),
    on alloue dynamiquement une console Windows pour afficher stdout/stderr.
    """
    try:
        # Si déjà attaché à une console, ne rien faire
        if ctypes.windll.kernel32.GetConsoleWindow():
            return

        # Alloue une console
        if not ctypes.windll.kernel32.AllocConsole():
            return  # pas grave, on ne casse pas l'exécution

        # Rattache stdout/stderr à la nouvelle console
        ctypes.windll.kernel32.SetConsoleTitleW("Superdec - headless")
        for std_name, fh, mode in [("CONOUT$", sys.stdout, "w"), ("CONOUT$", sys.stderr, "w")]:
            try:
                fd = os.open(std_name, os.O_RDWR | os.O_TEXT)
                if std_name == "CONOUT$":
                    # Redirige stdout/stderr
                    if fh is sys.stdout:
                        os.dup2(fd, 1)
                        sys.stdout = os.fdopen(1, mode, buffering=1, encoding="utf-8", errors="replace")
                    else:
                        os.dup2(fd, 2)
                        sys.stderr = os.fdopen(2, mode, buffering=1, encoding="utf-8", errors="replace")
                os.close(fd)
            except OSError:
                pass

        sys.stdout.reconfigure(line_buffering=True)
        sys.stderr.reconfigure(line_buffering=True)

    except Exception:
        pass


def parse_args(argv=None):
    p = argparse.ArgumentParser(
        description="Superdec - Découpe & Renommage PDF (GUI par défaut, headless avec -command)."
    )

    # --- Sélecteur de mode ---
    p.add_argument(
        "-command", "--command", action="store_true",
        help="Lance en mode headless (sans interface graphique)."
    )

    # --- Paramètres headless ---
    p.add_argument("--profile", help="Chemin du profil JSON (recommandé en headless)")
    p.add_argument("--profil", help="Alias de --profile", dest="profil_alias")

    p.add_argument("--source", help="Override du chemin source (fichier ou dossier)")
    p.add_argument("--out", help="Override du dossier de sortie")
    p.add_argument("--destination", help="Alias de --out", dest="out_alias")

    p.add_argument("--archive", help="Override du dossier d'archive (active archive_enabled)")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--folder", action="store_true", help="Force le mode dossier")
    g.add_argument("--single", action="store_true", help="Force le mode fichier unique")

    p.add_argument("--no-csv", action="store_true", help="Désactive l'export CSV, même si actif dans le profil")
    p.add_argument("--debug", action="store_true", help="Logs supplémentaires en console (headless)")

    return p.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)

    # Normalise les alias hérités
    profile_path = args.profile or args.profil_alias
    out_dir = args.out or args.out_alias

    if args.command:
        _ensure_console_for_headless()

        # --- MODE HEADLESS ---
        if not profile_path:
            print("❌ En mode headless, précise au minimum --profile <chemin.json>", file=sys.stderr)
            return 2

        try:
            total = run_headless(
                profile_path=profile_path,
                source_override=args.source,
                out_override=out_dir,
                archive_override=args.archive,
                force_folder=args.folder,
                force_single=args.single,
                disable_csv=args.no_csv,
                debug=args.debug,
            )
            print(f"\n✅ Terminé : {total} segment(s) généré(s).")
            return 0
        except Exception as e:
            print(f"\n❌ Erreur headless : {e}", file=sys.stderr)
            return 1

    # --- MODE GUI ---
    from PyQt5 import QtWidgets
    from gui import PDFSplitterRenamerApp

    app = QtWidgets.QApplication(sys.argv)
    window = PDFSplitterRenamerApp()
    window.show()
    return app.exec_()


if __name__ == "__main__":
    sys.exit(main())
