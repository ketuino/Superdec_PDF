# ocr_path.py
# -*- coding: utf-8 -*-
import os
import sys
import shutil

def resolve_tesseract_path(hint: str = None, debug: bool = False) -> str:
    """
    Retourne un chemin valide vers tesseract.exe (ou None si introuvable).
    Ordre de recherche :
      0) hint explicite (argument ou variable d'env TESSERACT_PATH)
      1) dossier courant  .\tesseract\tesseract.exe
      2) dossier du lanceur (main/exe) <exe_dir>\tesseract\tesseract.exe
      3) dossier du module courant  <module_dir>\tesseract\tesseract.exe
      4) racine projet (parent du module) <root>\tesseract\tesseract.exe
      5) PyInstaller _MEIPASS
      6) PATH (shutil.which)
    """
    candidates = []

    # 0) indice explicite
    env_hint = os.environ.get("TESSERACT_PATH")
    for c in (hint, env_hint):
        if c:
            candidates.append(c)

    # 1) cwd
    candidates.append(os.path.join(os.getcwd(), "tesseract", "tesseract.exe"))

    # 2) dossier du lanceur (main/exe)
    try:
        exe_dir = os.path.dirname(sys.executable if getattr(sys, "frozen", False) else os.path.abspath(sys.argv[0]))
        candidates.append(os.path.join(exe_dir, "tesseract", "tesseract.exe"))
    except Exception:
        pass

    # 3) dossier du module courant
    try:
        module_dir = os.path.dirname(os.path.abspath(__file__))
        candidates.append(os.path.join(module_dir, "tesseract", "tesseract.exe"))
    except Exception:
        pass

    # 4) racine projet (= parent du dossier du module)
    try:
        root = os.path.abspath(os.path.join(module_dir, os.pardir))
        candidates.append(os.path.join(root, "tesseract", "tesseract.exe"))
    except Exception:
        pass

    # 5) PyInstaller _MEIPASS
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        candidates.append(os.path.join(meipass, "tesseract", "tesseract.exe"))

    # 6) PATH
    which = shutil.which("tesseract.exe") or shutil.which("tesseract")
    if which:
        candidates.append(which)

    for c in candidates:
        if c and os.path.exists(c):
            if debug:
                print(f"[OCR] tesseract détecté: {c}")
            return c

    if debug:
        print("[OCR] tesseract.exe introuvable. Cherché parmi :", *candidates, sep="\n  - ")
    return None
