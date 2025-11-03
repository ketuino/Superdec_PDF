#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Module importExport.py

Gère l'import/export de profils “tout-en-un” au format JSON, incluant :
  - extraction : [ { name: str, pattern: str }, … ]
  - template   : str
  - rules      : [ { name: str,
                     patterns_and: [str],
                     patterns_or:  [str],
                     patterns_not: [str],
                     action:       str }, … ]
"""

import os
import json
import argparse

def export_profile(profile: dict, path: str) -> None:
    """
    Sauvegarde le dict `profile` sous forme de JSON indenté dans `path`.
    Crée le dossier parent si nécessaire.
    """
    if not isinstance(profile, dict):
        raise TypeError("Le profil doit être un dict.")
    parent = os.path.dirname(path)
    if parent and not os.path.exists(parent):
        os.makedirs(parent)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(profile, f, ensure_ascii=False, indent=2)

def import_profile(path: str) -> dict:
    """
    Lit et retourne le dict depuis le fichier JSON `path`.
    Doit contenir au moins les clés extraction, template et rules.
    """
    if not os.path.isfile(path):
        raise FileNotFoundError(f"Le fichier '{path}' est introuvable.")
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError("Le contenu du profil doit être un objet JSON (dict).")
    return data

def main():
    parser = argparse.ArgumentParser(
        description="Importer ou exporter un profil JSON pour PDFSplitterRenamer"
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    # --------------------------------------------------------
    # exporter un profil depuis un module Python
    # --------------------------------------------------------
    p_export = sub.add_parser("export", help="Exporter un profil depuis un module Python")
    p_export.add_argument(
        "input",
        help="Fichier .py à exécuter, définissant une variable `profil` (type dict)"
    )
    p_export.add_argument(
        "output",
        help="Chemin du fichier JSON de sortie"
    )

    # --------------------------------------------------------
    # importer un profil JSON
    # --------------------------------------------------------
    p_import = sub.add_parser("import", help="Afficher le contenu d’un profil JSON")
    p_import.add_argument(
        "path",
        help="Chemin du fichier JSON à importer"
    )

    args = parser.parse_args()

    if args.cmd == "export":
        # exécute le module Python pour récupérer `profil`
        namespace = {}
        with open(args.input, "rb") as f:
            code = compile(f.read(), args.input, 'exec')
            exec(code, namespace)
        if "profil" not in namespace or not isinstance(namespace["profil"], dict):
            print("Erreur : le fichier d’entrée doit définir un dict 'profil'.", file=sys.stderr)
            exit(1)
        export_profile(namespace["profil"], args.output)
        print(f"Profil exporté vers {args.output}")
    elif args.cmd == "import":
        prof = import_profile(args.path)
        print(json.dumps(prof, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
