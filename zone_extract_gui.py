# fichier : zone_extract_gui.py
from PyQt5 import QtWidgets, QtGui, QtCore
import fitz  # PyMuPDF
import os
import sys
import shutil
import subprocess
import tempfile
from ocr_path import resolve_tesseract_path

from i18n import tr



class ZoneSelectorDialog(QtWidgets.QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("zone_selector_title"))
        self.setMinimumSize(800, 1000)
        self.rect = None
        self.page = None
        self.zoom_factor = 1.0

        # Scène + Vue
        self.scene = QtWidgets.QGraphicsScene()
        self.view = QtWidgets.QGraphicsView(self.scene)
        self.view.setRenderHint(QtGui.QPainter.Antialiasing)
        self.view.viewport().installEventFilter(self)
        self.view.setMouseTracking(True)
        self.view.setTransformationAnchor(QtWidgets.QGraphicsView.AnchorUnderMouse)

        # Bouton charger
        self.btn_load = QtWidgets.QPushButton(tr("open_pdf_button"))
        self.btn_load.clicked.connect(self.load_pdf)

        # Label texte extrait
        self.extracted_label = QtWidgets.QLabel(tr("extracted_text_label"))
        self.extracted_label.setWordWrap(True)

        # Boutons Valider / Annuler
        self.btn_validate = QtWidgets.QPushButton(tr("validate_button"))
        self.btn_cancel = QtWidgets.QPushButton(tr("cancel_button"))
        self.btn_validate.setEnabled(False)
        self.btn_validate.clicked.connect(self.accept)
        self.btn_cancel.clicked.connect(self.reject)

        btn_box = QtWidgets.QHBoxLayout()
        btn_box.addStretch()
        btn_box.addWidget(self.btn_validate)
        btn_box.addWidget(self.btn_cancel)

        layout = QtWidgets.QVBoxLayout(self)
        layout.addWidget(self.btn_load)
        layout.addWidget(self.view, stretch=1)
        layout.addWidget(self.extracted_label)
        layout.addLayout(btn_box)

        self.start = None
        self.rubber_band = QtWidgets.QRubberBand(QtWidgets.QRubberBand.Rectangle, self.view.viewport())
        self.page_pixmap_item = None
        self.pdf_path = None
        self.retranslate_ui()

    def load_pdf(self):
        path, _ = QtWidgets.QFileDialog.getOpenFileName(self, tr("select_pdf_dialog"), filter="PDF (*.pdf)")
        if not path:
            return

        doc = fitz.open(path)
        self.page = doc.load_page(0)
        self.pdf_path = path
        self.zoom_factor = 1.0
        self.show_page()

    def show_page(self):
        if not self.page:
            return
        mat = fitz.Matrix(2, 2)  # dpi ~ 150
        pix = self.page.get_pixmap(matrix=mat)
        img = QtGui.QImage(pix.samples, pix.width, pix.height, pix.stride, QtGui.QImage.Format_RGB888)
        pixmap = QtGui.QPixmap.fromImage(img.copy())  # Avoid temp buffer use

        self.scene.clear()
        self.page_pixmap_item = self.scene.addPixmap(pixmap)
        self.view.setSceneRect(QtCore.QRectF(pixmap.rect()))
        self.view.fitInView(self.scene.sceneRect(), QtCore.Qt.KeepAspectRatio)

    def eventFilter(self, obj, event):
        if event.type() == QtCore.QEvent.MouseButtonPress:
            self.start = event.pos()
            self.rubber_band.setGeometry(QtCore.QRect(self.start, QtCore.QSize()))
            self.rubber_band.show()
        elif event.type() == QtCore.QEvent.MouseMove and self.rubber_band.isVisible():
            self.rubber_band.setGeometry(QtCore.QRect(self.start, event.pos()).normalized())
        elif event.type() == QtCore.QEvent.MouseButtonRelease and self.rubber_band.isVisible():
            self.rubber_band.hide()
            end = event.pos()
            view_rect = QtCore.QRect(self.start, end).normalized()
            scene_rect = self.view.mapToScene(view_rect).boundingRect()

            x1 = int(scene_rect.left())
            y1 = int(scene_rect.top())
            x2 = int(scene_rect.right())
            y2 = int(scene_rect.bottom())

            self.rect = (x1, y1, x2, y2)
            self.display_extracted_text()
            self.btn_validate.setEnabled(True)
        elif event.type() == QtCore.QEvent.Wheel:
            zoom_step = 1.25 if event.angleDelta().y() > 0 else 0.8
            self.zoom_factor *= zoom_step
            self.view.scale(zoom_step, zoom_step)
        return super().eventFilter(obj, event)

    def display_extracted_text(self):
        if not self.page or not self.rect:
            return
        x1, y1, x2, y2 = self.rect
        scale = 2.0  # car Matrix(2,2) = zoom ×2
        bbox = fitz.Rect(
            x1 / scale,
            y1 / scale,
            x2 / scale,
            y2 / scale
        )
        text = self.page.get_textbox(bbox).strip()
        if not text:
            text = tr("no_text_detected")
        self.extracted_label.setText(tr("extracted_text_html", text=text))

    def get_coords(self):
        return self.rect

    def retranslate_ui(self):
        self.setWindowTitle(tr("zone_selector_title"))
        self.btn_load.setText(tr("open_pdf_button"))
        self.btn_validate.setText(tr("validate_button"))
        self.btn_cancel.setText(tr("cancel_button"))
        self.extracted_label.setText(tr("extracted_text_label"))


# -------------------------------------------------------
# Fonction utilitaire : extraction texte d’une zone
# -------------------------------------------------------
def extract_text_from_zone(pdf_path, coords, use_ocr=False, tesseract_path=None, lang=None):
    """
    Extrait le texte d'une zone (coords) dans le PDF.
    - Sans OCR: texte vectoriel
    - Avec OCR : raster + tesseract.exe (résolution robuste dev/CLI/PyInstaller)
    Paramètre 'lang' (ex: 'fra', 'eng', 'fra+eng') passé à tesseract via --lang si fourni.
    Si tesseract est introuvable et use_ocr=True, on tente un fallback "texte vectoriel".
    """
    doc = fitz.open(pdf_path)
    page = doc.load_page(0)
    x1, y1, x2, y2 = coords
    scale = 2.0

    try:
        if not use_ocr:
            bbox = fitz.Rect(x1 / scale, y1 / scale, x2 / scale, y2 / scale)
            return page.get_textbox(bbox).strip()

        # OCR demandé → résout tesseract
        tesseract_bin = resolve_tesseract_path(tesseract_path, debug=False)
        if not tesseract_bin:
            # Fallback propre : on essaie le texte natif plutôt que planter
            bbox = fitz.Rect(x1 / scale, y1 / scale, x2 / scale, y2 / scale)
            return page.get_textbox(bbox).strip()

        bbox = fitz.Rect(x1 / scale, y1 / scale, x2 / scale, y2 / scale)
        mat = fitz.Matrix(3, 3)
        pix = page.get_pixmap(matrix=mat, clip=bbox, alpha=False)
        with tempfile.TemporaryDirectory() as tmp:
            img_path = os.path.join(tmp, "zone.png")
            pix.save(img_path)

            cmd = [tesseract_bin, img_path, "stdout", "--psm", "6", "--oem", "1"]
            if lang:
                cmd += ["--lang", str(lang)]
            out = subprocess.check_output(cmd, stderr=subprocess.STDOUT)
            return out.decode("utf-8", errors="ignore").strip()
    finally:
        doc.close()

