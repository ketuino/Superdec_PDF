# -*- coding: utf-8 -*-
import re
import datetime
import os

class PlaceholderManager:
    """
    Gère la substitution des placeholders dans un template.

    Placeholders supportés :
      • <Champ>                   → valeur brute dans values['Champ']
      • (Zone)                    → texte extrait d'une zone d'extraction
      • [MAJ:<Champ>]             → valeur en MAJUSCULES
      • [min:<Champ>]             → valeur en minuscules
      • [Nompropre:<Champ>]       → première lettre en majuscule
      • [Pages]                   → nombre de pages du segment
      • [Pages-0000]              → nombre de pages avec padding (ici 4 zéros)
      • [i000-0], [i000-1], …     → incrémenteur zéroté (padding automatique)
      • [dJJ], [dMM], [dAAAA],    → jour, mois, année actuel
      • [dAA], [dHH], [dMN], [dSS] → année 2 chiffres, heure, minute, seconde
      • [dJour]                   → jour de la semaine (lundi, …)
      • [dMois]                   → mois en toutes lettres (janvier, …)
      • [SourcePDF]               → nom du fichier source sans extension (.pdf)
    """

    def __init__(self, template: str):
        self.template = template or ""
        # Détection de l’incrémenteur [i000-<offset>]
        m = re.search(r'\[i(0+)-(\d+)\]', self.template)
        if m:
            zeros, offs = m.groups()
            self._incr_pad     = len(zeros)
            self._incr_counter = int(offs) if int(offs) > 0 else 1
            self._incr_token   = m.group(0)
        else:
            self._incr_pad     = None
            self._incr_counter = None
            self._incr_token   = None

    def substitute(self, values: dict, pages_count: int, source_name: str = None) -> str:
        """
        Effectue toutes les substitutions de placeholders sur le template fourni à l'instanciation.

        :param values: dict de toutes les clés → texte (champs + zones)
        :param pages_count: nombre de pages, pour [Pages]
        :param source_name: nom du fichier source sans extension
        :return: chaîne finale, prête à être sanitizée/écrite
        """
        name = self.template

        # 1) Champs d’extraction utilisateur : <Champ>
        for key, val in values.items():
            name = name.replace(f'<{key}>', val)

        # 2) Zones d’extraction : (Zone)
        for key, val in values.items():
            name = name.replace(f'({key})', val)

        # 3) Transformations de casse
        name = re.sub(r'\[MAJ:<([^>]+)>\]', lambda m: values.get(m.group(1), '').upper(), name)
        name = re.sub(r'\[min:<([^>]+)>\]', lambda m: values.get(m.group(1), '').lower(), name)
        name = re.sub(r'\[Nompropre:<([^>]+)>\]', lambda m: values.get(m.group(1), '').capitalize(), name)

        # 4) Nombre de pages
        name = name.replace('[Pages]', str(pages_count))
        def repl_pages(m):
            zeros = m.group(1)
            return str(pages_count).zfill(len(zeros))
        name = re.sub(r'\[Pages-(0+)\]', repl_pages, name)

        # 5) Incrémenteur zéroté
        if self._incr_token:
            seq = str(self._incr_counter).zfill(self._incr_pad)
            name = name.replace(self._incr_token, seq)

        # 6) Date et heure
        now = datetime.datetime.now()
        name = name.replace('[dJJ]', f'{now.day:02d}')
        name = name.replace('[dMM]', f'{now.month:02d}')
        name = name.replace('[dAAAA]', f'{now.year:04d}')
        name = name.replace('[dAA]', f'{now.year % 100:02d}')
        name = name.replace('[dHH]', f'{now.hour:02d}')
        name = name.replace('[dMN]', f'{now.minute:02d}')
        name = name.replace('[dSS]', f'{now.second:02d}')

        jours = ['lundi', 'mardi', 'mercredi', 'jeudi', 'vendredi', 'samedi', 'dimanche']
        mois  = ['janvier', 'février', 'mars', 'avril', 'mai', 'juin',
                 'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre']
        name = name.replace('[dJour]', jours[now.weekday()])
        name = name.replace('[dMois]', mois[now.month - 1])

        # 7) Nom du fichier source sans extension
        if source_name:
            base = os.path.basename(source_name)
            if base.lower().endswith('.pdf'):
                base = base[:-4]  # retire uniquement l'extension .pdf (insensible à la casse)
            name = name.replace('[SourcePDF]', base)

        return name

    def next_increment(self):
        """Avance l’incrémenteur d’une unité."""
        if self._incr_token:
            self._incr_counter += 1
