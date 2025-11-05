"""Simple runtime translation helper for the Superdec PDF project."""
from __future__ import annotations

from typing import Dict, Iterable, Tuple

LANG_INFO: Dict[str, Dict[str, str]] = {
    "fr": {"label": "Français"},
    "en": {"label": "English"},
}

TRANSLATIONS: Dict[str, Dict[str, str]] = {
    "fr": {
        "window_title": "📄 Superdec v1.0.3 - Découpe & Renommage PDF - Par Julien KETTER",
        "progress_title": "Traitement en cours…",
        "progress_preparing": "Préparation…",
        "progress_total_files": "Fichiers à traiter : {total}",
        "progress_file": "[{index}/{total}] {name}",
        "progress_file_done": "Terminé [{index}/{total}] {name} → {segments} segment(s)",
        "progress_finish": "Terminé : {total_segments} segment(s) générés",
        "import_profile_button": "📂 Importer profil",
        "export_profile_button": "💾 Exporter profil",
        "manage_rules_button": "🛠 Gérer les règles",
        "import_profile_dialog_title": "Importer profil",
        "export_profile_dialog_title": "Exporter profil",
        "language_label": "Langue :",
        "folder_mode_checkbox": "Traiter tout le dossier",
        "archive_checkbox": "Déplacer et archiver les fichiers sources",
        "csv_checkbox": "Exporter les extractions en CSV",
        "csv_options_button": "🛠 Options CSV",
        "csv_options_tooltip": "Choisir l'ordre et les colonnes à exporter dans le CSV",
        "source_button_single": "📄 Source PDF",
        "source_button_folder": "📂 Dossier PDF",
        "select_source_title": "Sélectionner un fichier PDF",
        "select_folder_title": "Sélectionner un dossier de PDF",
        "file_label_empty": "Aucun fichier sélectionné",
        "archive_button": "📂 Dossier archive",
        "archive_label_empty": "Aucun dossier sélectionné",
        "archive_dialog_title": "Sélectionner un dossier archive",
        "destination_button": "📂 Destination",
        "destination_label_empty": "Aucun dossier sélectionné",
        "destination_dialog_title": "Sélectionner un dossier de sortie",
        "group_simple_title": "Découpe simple",
        "split_regex_label": "Regex pour découper",
        "change_checkbox": "Activer",
        "change_field_label": "Découpe sur changement de champ",
        "group_extract_title": "Extraction de contenu",
        "fields_group_title": "Champs d'extraction",
        "zones_group_title": "Zones d'extraction",
        "default_field_name": "NomDuChamp",
        "regex_placeholder": "Regex",
        "add_field_tooltip": "Ajouter un champ",
        "remove_field_tooltip": "Supprimer ce champ",
        "test_field_tooltip": "Tester la regex sur un PDF",
        "default_zone_name": "NomZone",
        "coords_placeholder": "X1=..,Y1=..,X2=..,Y2=..",
        "pattern_placeholder": "Regex (optionnel)",
        "newline_placeholder": "Rempl. retour chariot",
        "newline_tooltip": "Caractère(s) à utiliser à la place des retours ligne pour cette zone",
        "ocr_on": "🟧 OCR ON",
        "ocr_on_tooltip": "OCR Tesseract activé pour cette zone",
        "ocr_off": "🟩 OCR OFF",
        "ocr_off_tooltip": "Extraction texte PDF (sans OCR) pour cette zone",
        "lang_placeholder": "lang OCR (ex: fra)",
        "add_zone_tooltip": "Ajouter une zone",
        "remove_zone_tooltip": "Supprimer cette zone",
        "pick_zone_tooltip": "Sélectionner la zone dans un PDF",
        "test_zone_tooltip": "Tester cette zone sur un PDF",
        "template_group_title": "Modèle de nom de fichier",
        "template_example": "Exemple : REF-[Pages]-<NomChamp1>-<NomChamp2>-(NomZone1)-[i000-0].pdf",
        "replace_table_button": "🔄 Options de remplacement",
        "replace_table_tooltip": "Table de remplacement",
        "template_info_html": (
            "<b>&lt;NomChamp&gt;</b> : champ d’extraction défini par l’utilisateur<br>"
            "<b>(NomZone)</b> : zone d’extraction défini par l’utilisateur<br>"
            "<b>[Pages-00]</b> : nombre de pages du segment (00 = padding)<br>"
            "<b>[i00-0]</b> : incrémenteur (00 = padding, 0 = valeur de départ)<br>"
            "<b>[MAJ:&lt;NomChamp&gt;]</b> <b>[min:&lt;NomChamp&gt;]</b> : convertit en MAJUSCULES ou minuscule<br>"
            "<b>[Nompropre:&lt;NomChamp&gt;]</b> : première lettre en majuscule<br>"
            "<b>[dJJ], [dMM], [dAAAA], [dAA]</b> : jour, mois, année actuel<br>"
            "<b>[dHH], [dMN], [dSS]</b> : heure, minute, seconde actuel<br>"
            "<b>[dJour]</b> : jour de la semaine    <b>[dMois]</b> : mois en toutes lettres<br>"
            "<b>[SourcePDF]</b> : nom du fichier source sans extension"
        ),
        "main_action_button": "✂️ Découper et/ou 🚀 Renommer",
        "error_title": "Erreur",
        "no_source_selected": "Aucune source sélectionnée",
        "no_destination_selected": "Aucune destination sélectionnée",
        "csv_warning_title": "Export CSV",
        "csv_warning_message": "L'export CSV a échoué, mais la découpe est terminée :\n{error}",
        "processing_done_title": "Terminé",
        "processing_done_message": "Traitement terminé : {total} segments générés.",
        "processing_error_title": "Erreur traitement",
        "processing_error_message": "Erreur lors du traitement :\n{error}",
        "regex_empty_warning": "⚠️ Regex vide",
        "test_regex_dialog_title": "Choisir un PDF pour tester",
        "regex_success": "✅ {name} = {value}",
        "regex_no_match": "⚠️ Aucun match",
        "regex_error": "❌ Erreur : {error}",
        "zone_test_dialog_title": "Choisir un PDF pour tester la zone",
        "profile_export_title": "Export profil",
        "profile_export_success": "Profil exporté vers {path}",
        "profile_export_error_title": "Erreur export",
        "profile_import_error_title": "Erreur import",
        "missing_csv_module_message": (
            "Le module 'csv_options_dialog.py' est introuvable.\n"
            "Ajoute-le au projet pour configurer les colonnes."
        ),
        "csv_options_title": "Options CSV",
        "csv_path_column": "Chemin",
        "regex_test_result_style_ok": "color: green; font-size: 10pt;",
        "regex_test_result_style_error": "color: red; font-size: 10pt;",
        "zone_selector_title": "📐 Sélectionner une zone dans le PDF",
        "open_pdf_button": "📂 Ouvrir un PDF…",
        "extracted_text_label": "Texte extrait : ",
        "validate_button": "✅ Valider",
        "cancel_button": "❌ Annuler",
        "select_pdf_dialog": "Sélectionner un PDF",
        "no_text_detected": "(aucun texte détecté)",
        "extracted_text_html": "<b>Texte extrait :</b> {text}",
        "rules_dialog_title": "🛠 Gestion des règles de découpe / renommage",
        "rules_list_tooltip": "📋 Liste des règles disponibles.\nCliquez sur une règle pour voir ou modifier ses détails.",
        "rule_name_placeholder": "Exemple : Séparer les factures",
        "rule_name_tooltip": "Donnez un nom clair et explicite à votre règle.\nExemple : 'Découpe Factures EDF'.",
        "rule_action_tooltip": (
            "Choisissez l’action à appliquer lorsque la règle correspond :\n"
            "- Découper AVANT : coupe avant la page trouvée\n"
            "- Découper APRÈS : coupe après la page trouvée\n"
            "- Renommer SEULEMENT : ne coupe pas, mais force un renommage du segment"
        ),
        "rule_and_placeholder": (
            "Motifs obligatoires (un par ligne).\n"
            "Tous doivent être présents pour que la règle s’applique.\n"
            "Exemple texte simple : FACTURE\n"
            "Exemple regex : ^FACTURE\\s+\\d{4}$"
        ),
        "rule_or_placeholder": (
            "Motifs alternatifs (un par ligne).\n"
            "Il suffit qu’un seul soit présent pour que la règle s’applique.\n"
            "Exemple texte simple : BON DE LIVRAISON\n"
            "Exemple regex : BL-\\d{5}"
        ),
        "rule_not_placeholder": (
            "Motifs exclus (un par ligne).\n"
            "Si un est trouvé, la règle NE s’applique PAS.\n"
            "Exemple texte simple : DUPLICATA\n"
            "Exemple regex : \\bCOPIE\\b"
        ),
        "rule_name_label": "📝 Nom de la règle :",
        "rule_action_label": "⚙️ Action :",
        "rule_and_label": "✅ Motifs AND (tous requis) :",
        "rule_or_label": "🔀 Motifs OR (au moins un requis) :",
        "rule_not_label": "🚫 Motifs NOT (à exclure) :",
        "rules_add_button": "➕ Ajouter",
        "rules_add_tooltip": "Ajoute une nouvelle règle avec les paramètres définis ci-dessus.",
        "rules_delete_button": "🗑️ Supprimer",
        "rules_delete_tooltip": "Supprime la règle sélectionnée.",
        "rules_save_button": "💾 Enregistrer",
        "rules_save_tooltip": "Enregistre les modifications apportées à la règle sélectionnée.",
        "rules_close_button": "❌ Fermer",
        "rules_validation_title": "Validation",
        "rules_name_required": "⚠️ Le nom de la règle est obligatoire.",
        "rules_none_selected": "Aucune règle sélectionnée.",
    },
    "en": {
        "window_title": "📄 Superdec v1.0.3 - PDF Split & Rename - By Julien KETTER",
        "progress_title": "Processing…",
        "progress_preparing": "Preparing…",
        "progress_total_files": "Files to process: {total}",
        "progress_file": "[{index}/{total}] {name}",
        "progress_file_done": "Done [{index}/{total}] {name} → {segments} segment(s)",
        "progress_finish": "Finished: {total_segments} segment(s) generated",
        "import_profile_button": "📂 Import profile",
        "export_profile_button": "💾 Export profile",
        "manage_rules_button": "🛠 Manage rules",
        "import_profile_dialog_title": "Import profile",
        "export_profile_dialog_title": "Export profile",
        "language_label": "Language:",
        "folder_mode_checkbox": "Process the whole folder",
        "archive_checkbox": "Move and archive source files",
        "csv_checkbox": "Export extractions to CSV",
        "csv_options_button": "🛠 CSV options",
        "csv_options_tooltip": "Choose the column order and visibility for the CSV export",
        "source_button_single": "📄 PDF source",
        "source_button_folder": "📂 PDF folder",
        "select_source_title": "Select a PDF file",
        "select_folder_title": "Select a PDF folder",
        "file_label_empty": "No file selected",
        "archive_button": "📂 Archive folder",
        "archive_label_empty": "No folder selected",
        "archive_dialog_title": "Select an archive folder",
        "destination_button": "📂 Destination",
        "destination_label_empty": "No folder selected",
        "destination_dialog_title": "Select an output folder",
        "group_simple_title": "Simple split",
        "split_regex_label": "Split regex",
        "change_checkbox": "Enable",
        "change_field_label": "Split when field changes",
        "group_extract_title": "Content extraction",
        "fields_group_title": "Extraction fields",
        "zones_group_title": "Extraction zones",
        "default_field_name": "FieldName",
        "regex_placeholder": "Regex",
        "add_field_tooltip": "Add a field",
        "remove_field_tooltip": "Remove this field",
        "test_field_tooltip": "Test the regex on a PDF",
        "default_zone_name": "ZoneName",
        "coords_placeholder": "X1=..,Y1=..,X2=..,Y2=..",
        "pattern_placeholder": "Regex (optional)",
        "newline_placeholder": "Line break replacement",
        "newline_tooltip": "Character(s) used instead of line breaks for this zone",
        "ocr_on": "🟧 OCR ON",
        "ocr_on_tooltip": "Tesseract OCR enabled for this zone",
        "ocr_off": "🟩 OCR OFF",
        "ocr_off_tooltip": "PDF text extraction (no OCR) for this zone",
        "lang_placeholder": "OCR lang (e.g. eng)",
        "add_zone_tooltip": "Add a zone",
        "remove_zone_tooltip": "Remove this zone",
        "pick_zone_tooltip": "Pick the zone in a PDF",
        "test_zone_tooltip": "Test this zone on a PDF",
        "template_group_title": "Output filename template",
        "template_example": "Example: REF-[Pages]-<Field1>-<Field2>-(Zone1)-[i000-0].pdf",
        "replace_table_button": "🔄 Replacement options",
        "replace_table_tooltip": "Replacement table",
        "template_info_html": (
            "<b>&lt;FieldName&gt;</b>: user-defined extraction field<br>"
            "<b>(ZoneName)</b>: user-defined extraction zone<br>"
            "<b>[Pages-00]</b>: number of pages in the segment (00 = padding)<br>"
            "<b>[i00-0]</b>: incrementer (00 = padding, 0 = start value)<br>"
            "<b>[MAJ:&lt;FieldName&gt;]</b> <b>[min:&lt;FieldName&gt;]</b>: convert to UPPERCASE/lowercase<br>"
            "<b>[Nompropre:&lt;FieldName&gt;]</b>: capitalize first letter<br>"
            "<b>[dDD], [dMM], [dYYYY], [dYY]</b>: current day, month, year<br>"
            "<b>[dHH], [dMN], [dSS]</b>: current hour, minute, second<br>"
            "<b>[dJour]</b>: day name    <b>[dMois]</b>: month name in full<br>"
            "<b>[SourcePDF]</b>: source filename without extension"
        ),
        "main_action_button": "✂️ Split and/or 🚀 Rename",
        "error_title": "Error",
        "no_source_selected": "No source selected",
        "no_destination_selected": "No destination selected",
        "csv_warning_title": "CSV export",
        "csv_warning_message": "CSV export failed but the split finished:\n{error}",
        "processing_done_title": "Done",
        "processing_done_message": "Processing finished: {total} segments generated.",
        "processing_error_title": "Processing error",
        "processing_error_message": "Error while processing:\n{error}",
        "regex_empty_warning": "⚠️ Empty regex",
        "test_regex_dialog_title": "Pick a PDF to test",
        "regex_success": "✅ {name} = {value}",
        "regex_no_match": "⚠️ No match",
        "regex_error": "❌ Error: {error}",
        "zone_test_dialog_title": "Pick a PDF to test the zone",
        "profile_export_title": "Profile export",
        "profile_export_success": "Profile exported to {path}",
        "profile_export_error_title": "Export error",
        "profile_import_error_title": "Import error",
        "missing_csv_module_message": (
            "Module 'csv_options_dialog.py' is missing.\n"
            "Add it to the project to configure the columns."
        ),
        "csv_options_title": "CSV options",
        "csv_path_column": "Path",
        "regex_test_result_style_ok": "color: green; font-size: 10pt;",
        "regex_test_result_style_error": "color: red; font-size: 10pt;",
        "zone_selector_title": "📐 Select a zone in the PDF",
        "open_pdf_button": "📂 Open a PDF…",
        "extracted_text_label": "Extracted text:",
        "validate_button": "✅ Confirm",
        "cancel_button": "❌ Cancel",
        "select_pdf_dialog": "Select a PDF",
        "no_text_detected": "(no text detected)",
        "extracted_text_html": "<b>Extracted text:</b> {text}",
        "rules_dialog_title": "🛠 Split / rename rules manager",
        "rules_list_tooltip": "📋 List of available rules.\nClick a rule to view or edit its details.",
        "rule_name_placeholder": "Example: Separate invoices",
        "rule_name_tooltip": "Give your rule a clear, explicit name.\nExample: 'Split EDF invoices'.",
        "rule_action_tooltip": (
            "Choose the action when the rule matches:\n"
            "- Split BEFORE: cut before the matching page\n"
            "- Split AFTER: cut after the matching page\n"
            "- Rename ONLY: do not cut but force a rename"
        ),
        "rule_and_placeholder": (
            "Required patterns (one per line).\n"
            "All must be present for the rule to apply.\n"
            "Simple text example: INVOICE\n"
            "Regex example: ^INVOICE\\s+\\d{4}$"
        ),
        "rule_or_placeholder": (
            "Alternative patterns (one per line).\n"
            "One is enough for the rule to apply.\n"
            "Simple text example: DELIVERY NOTE\n"
            "Regex example: BL-\\d{5}"
        ),
        "rule_not_placeholder": (
            "Excluded patterns (one per line).\n"
            "If one is found, the rule does NOT apply.\n"
            "Simple text example: DUPLICATE\n"
            "Regex example: \\bCOPY\\b"
        ),
        "rule_name_label": "📝 Rule name:",
        "rule_action_label": "⚙️ Action:",
        "rule_and_label": "✅ AND patterns (all required):",
        "rule_or_label": "🔀 OR patterns (at least one):",
        "rule_not_label": "🚫 NOT patterns (exclude):",
        "rules_add_button": "➕ Add",
        "rules_add_tooltip": "Add a new rule with the parameters above.",
        "rules_delete_button": "🗑️ Delete",
        "rules_delete_tooltip": "Delete the selected rule.",
        "rules_save_button": "💾 Save",
        "rules_save_tooltip": "Save the changes made to the selected rule.",
        "rules_close_button": "❌ Close",
        "rules_validation_title": "Validation",
        "rules_name_required": "⚠️ Rule name is required.",
        "rules_none_selected": "No rule selected.",
    },
}

ACTION_LABELS: Dict[str, Dict[str, str]] = {
    "split_before": {"fr": "Découper AVANT", "en": "Split BEFORE"},
    "split_after": {"fr": "Découper APRÈS", "en": "Split AFTER"},
    "rename_only": {"fr": "Renommer SEULEMENT", "en": "Rename ONLY"},
}

LEGACY_ACTIONS = {
    label: code
    for code, labels in ACTION_LABELS.items()
    for label in labels.values()
}

_current_language = "fr"


def available_languages() -> Iterable[Tuple[str, str]]:
    for code, info in LANG_INFO.items():
        yield code, info.get("label", code)


def set_language(lang_code: str) -> None:
    global _current_language
    if lang_code in TRANSLATIONS:
        _current_language = lang_code
    else:
        raise ValueError(f"Unsupported language: {lang_code}")


def get_language() -> str:
    return _current_language


def tr(key: str, **kwargs) -> str:
    lang = TRANSLATIONS.get(_current_language, {})
    text = lang.get(key)
    if text is None:
        text = TRANSLATIONS["fr"].get(key, key)
    if kwargs:
        try:
            return text.format(**kwargs)
        except Exception:
            return text
    return text


def get_action_label(code: str) -> str:
    labels = ACTION_LABELS.get(code)
    if not labels:
        return code
    return labels.get(_current_language, labels.get("fr", code))


def action_code_from_label(label: str) -> str:
    return LEGACY_ACTIONS.get(label, label)
