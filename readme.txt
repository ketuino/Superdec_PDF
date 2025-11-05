SUPERDEC – Découpe et Renommage intelligent de fichiers PDF
===========================================================

Superdec est un outil graphique complet en Python + PyQt5 pour analyser, découper, extraire et renommer automatiquement des fichiers PDF selon des règles et des modèles personnalisés.

Il est conçu pour les techniciens, comptables, secrétaires ou toute personne qui manipule régulièrement des lots de PDF et veut gagner du temps en automatisant le renommage et la découpe.

------------------------------------------------------------

FONCTIONNALITÉS PRINCIPALES
----------------------------

- Découpe automatique de PDF :
  * Par expression régulière (regex)
  * Par changement de champ ou de zone d’extraction
  * Par règles avancées personnalisées

- Renommage dynamique :
  * Modèle de nom hautement configurable avec placeholders :
      <NomChamp> : champ d’extraction par regex
      (NomZone) : texte extrait d’une zone (avec OCR possible)
      [Pages], [Pages-000] : nombre de pages du segment
      [SourcePDF] : nom du fichier source sans extension
      [i000-0] : compteur incrémental
      [dJJ], [dMM], [dAAAA], [dJour], [dMois], etc. : date et heure

- Extraction de contenu :
  * Zones de texte paramétrables (coordonnées, OCR, langue, pattern)
  * Champs d’extraction par regex
  * Filtrage et remplacement de caractères spécifiques
  * Option globale pour remplacer les retours à la ligne (\\n, \\r) par un symbole choisi

- Export CSV personnalisable :
  * Choix des colonnes, de leur ordre et visibilité
  * Respect des remplacements et formats personnalisés
  * Compatible avec les exports multi-fichiers

- Profils configurables :
  * Sauvegarde et import de profils JSON contenant toutes les options : zones, champs, règles, modèle de nommage, options CSV, chemins, etc.

- OCR intégré :
  * Utilisation automatique de tesseract.exe si présent
  * Gestion par zone, avec choix de la langue OCR

- Interface fluide et intuitive :
  * PyQt5 moderne, avec icônes et barre de progression
  * Gestion des chemins, règles et remplacements depuis l’interface
  * Traitement en lot ou par fichier unique
  * Mode “traitement de dossier complet”

------------------------------------------------------------

STRUCTURE DU PROJET
-------------------

Superdec/
- gui.py                : Interface graphique principale (PyQt5)
- logic.py              : Orchestrateur de traitement (pont GUI <-> moteur)
- PDFSplitterRenamer.py : Moteur de découpe et renommage
- Placeholders.py       : Gestion des modèles et placeholders dynamiques
- importExport.py       : Sauvegarde / import de profils JSON
- headless.py           : Version ligne de commande
- rules_manager.py      : Gestion des règles de découpe/renommage
- exportCSV.py          : Gestion de l’export CSV
- char_replacements.py  : Table des remplacements de caractères
- zone_extract_widget.py: Widget graphique pour les zones

------------------------------------------------------------

INSTALLATION
------------

1. Prérequis :
   - Python 3.9 ou plus
   - Modules nécessaires :
     pip install PyQt5 PyMuPDF pypdf

2. (Optionnel) Tesseract OCR :
   - Installer Tesseract depuis https://github.com/tesseract-ocr/tesseract
   - Vérifier que le chemin est bien détecté ou placé dans tesseract/

------------------------------------------------------------

LANCEMENT DE L’APPLICATION
--------------------------

Pour exécuter le programme :
    python main.py

Ou via un exécutable créé avec pyinstaller.

------------------------------------------------------------

EXEMPLE D’UTILISATION
----------------------

1. Lancez l’application
2. Sélectionnez un PDF ou un dossier
3. Définissez vos zones ou champs d’extraction
4. Créez votre modèle de nom :
     [SourcePDF]_(NomZone1)-<NomChamp1>-[Pages]
5. Cliquez sur “Découper et/ou Renommer”
6. Les fichiers sont générés automatiquement selon vos règles

------------------------------------------------------------

EXEMPLES DE PLACEHOLDERS
------------------------

[SourcePDF]     : Nom du fichier source sans .pdf  
<NomChamp>      : Valeur du champ d’extraction regex  
(NomZone)       : Valeur d’une zone d’extraction  
[MAJ:<Champ>]   : Champ en majuscules  
[min:<Champ>]   : Champ en minuscules  
[Nompropre:<Champ>] : Première lettre en majuscule  
[i000-0]        : Compteur incrémental  
[Pages]         : Nombre de pages du segment  
[dJJ], [dMM], [dAAAA] : Date du jour  
[dJour], [dMois]      : Jour et mois en toutes lettres  

------------------------------------------------------------

DÉVELOPPEMENT
-------------

Exécution en mode debug :
    python main.py --debug

Création d’un exécutable (optionnel) :
    pyinstaller --noconsole --onefile --icon=icon.ico main.py

VALIDATION DES MODIFICATIONS SUR GIT
------------------------------------

Pour vérifier et valider vos changements dans la branche de travail actuelle :

1. Inspecter les fichiers modifiés :
       git status -sb
       git diff
2. Lancer les vérifications avant commit (ex. compilation à blanc) :
       python -m compileall gui.py zone_extract_widget.py zone_extract_gui.py rules_manager.py i18n.py
3. Ajouter les fichiers à valider :
       git add <fichiers>
4. Enregistrer le commit avec un message explicite :
       git commit -m "Votre message de commit"
5. Envoyer la branche sur le dépôt distant :
       git push

Ces étapes garantissent que vos modifications locales sont contrôlées, testées puis publiées sur la branche GitHub active.

------------------------------------------------------------

AUTEUR
------

Julien Ketter  
Technicien informatique passionné d’automatisation, d’OCR et d’outils intelligents pour la productivité PDF.

------------------------------------------------------------

LICENCE
-------

Projet distribué sous licence MIT — utilisation libre et gratuite, avec attribution.

------------------------------------------------------------
