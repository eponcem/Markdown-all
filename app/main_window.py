from __future__ import annotations

import os
import threading
import uuid
from pathlib import Path

from PySide6.QtCore import QStandardPaths, Qt, QThreadPool, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from app.converter import ConversionTask
from app.resources import load_app_icon, load_logo_pixmap
from app.widgets import DropZoneWidget, FileItemWidget

STYLESHEET = """
QMainWindow, QWidget#centralWidget, QDialog {
    background-color: #F8FAFC;
    color: #0F172A;
    font-family: "Segoe UI", "Inter", sans-serif;
    font-size: 13px;
}

QLabel#appTitle {
    font-size: 22px;
    font-weight: 700;
    color: #0F172A;
}

QLabel#appSubtitle {
    font-size: 13px;
    color: #64748B;
}

QLabel#sectionTitle {
    font-size: 13px;
    font-weight: 600;
    color: #334155;
}

QLabel#optionLabel {
    font-size: 12px;
    font-weight: 600;
    color: #475569;
}

QLabel#counterBadge {
    background-color: #E0E7FF;
    color: #3730A3;
    border-radius: 10px;
    padding: 4px 12px;
    font-weight: 600;
    font-size: 12px;
}

QFrame#dropZone {
    background-color: #FFFFFF;
    border: 2px dashed #CBD5E1;
    border-radius: 14px;
}

QFrame#dropZone:hover {
    border-color: #6366F1;
    background-color: #F5F7FF;
}

QFrame#dropZone[dragging="true"] {
    border-color: #4F46E5;
    background-color: #EEF2FF;
}

QLabel#dropZoneTitle {
    font-size: 15px;
    font-weight: 600;
    color: #1E293B;
}

QLabel#dropZoneSubtitle {
    font-size: 12px;
    color: #64748B;
}

QFrame#panelCard {
    background-color: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 12px;
}

QLineEdit#outputPathInput {
    background-color: #F8FAFC;
    border: 1px solid #CBD5E1;
    border-radius: 8px;
    padding: 8px 12px;
    color: #1E293B;
    font-size: 13px;
}

QLineEdit#outputPathInput:focus {
    border-color: #6366F1;
    background-color: #FFFFFF;
}

QComboBox#pdfImageCombo {
    background-color: #F8FAFC;
    border: 1px solid #CBD5E1;
    border-radius: 8px;
    padding: 5px 10px;
    color: #1E293B;
    font-size: 12px;
    min-width: 220px;
}

QComboBox#pdfImageCombo:hover {
    border-color: #94A3B8;
}

QComboBox#pdfImageCombo::drop-down {
    border: none;
    width: 22px;
}

QPushButton {
    border-radius: 8px;
    padding: 8px 14px;
    font-weight: 600;
    font-size: 13px;
}

QPushButton#primaryBtn {
    background-color: #4F46E5;
    color: #FFFFFF;
    border: none;
    padding: 10px 22px;
}

QPushButton#primaryBtn:hover {
    background-color: #4338CA;
}

QPushButton#primaryBtn:pressed {
    background-color: #3730A3;
}

QPushButton#primaryBtn:disabled {
    background-color: #A5B4FC;
    color: #EEF2FF;
}

QPushButton#secondaryBtn {
    background-color: #FFFFFF;
    color: #334155;
    border: 1px solid #CBD5E1;
}

QPushButton#secondaryBtn:hover {
    background-color: #F1F5F9;
    border-color: #94A3B8;
}

QPushButton#secondaryBtn:disabled {
    color: #94A3B8;
    background-color: #F8FAFC;
    border-color: #E2E8F0;
}

QPushButton#dangerBtn {
    background-color: #FEE2E2;
    color: #B91C1C;
    border: 1px solid #FECACA;
    padding: 10px 18px;
}

QPushButton#dangerBtn:hover {
    background-color: #FECACA;
}

QScrollArea#fileScrollArea {
    background-color: transparent;
    border: 1px solid #E2E8F0;
    border-radius: 12px;
}

QWidget#fileListContainer {
    background-color: #FFFFFF;
}

QFrame#fileCard {
    background-color: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 10px;
}

QFrame#fileCard:hover {
    border-color: #CBD5E1;
    background-color: #FCFDFF;
}

QLabel#fileName {
    font-weight: 600;
    font-size: 13px;
    color: #0F172A;
}

QLabel#fileMeta {
    font-size: 12px;
    color: #64748B;
}

QLabel#statusBadge {
    font-size: 12px;
    font-weight: 600;
    padding: 2px 8px;
    border-radius: 6px;
}

QLabel#statusBadge[state="pending"] {
    background-color: #F1F5F9;
    color: #475569;
}

QLabel#statusBadge[state="running"] {
    background-color: #E0E7FF;
    color: #3730A3;
}

QLabel#statusBadge[state="done"] {
    background-color: #DCFCE7;
    color: #15803D;
}

QLabel#statusBadge[state="error"] {
    background-color: #FEE2E2;
    color: #B91C1C;
}

QLabel#statusBadge[state="cancelled"] {
    background-color: #FEF3C7;
    color: #B45309;
}

QProgressBar#fileProgress {
    background-color: #E2E8F0;
    border: none;
    border-radius: 4px;
}

QProgressBar#fileProgress::chunk {
    border-radius: 4px;
    background-color: #94A3B8;
}

QProgressBar#fileProgress[state="running"]::chunk {
    background-color: #4F46E5;
}

QProgressBar#fileProgress[state="done"]::chunk {
    background-color: #10B981;
}

QProgressBar#fileProgress[state="error"]::chunk {
    background-color: #EF4444;
}

QProgressBar#fileProgress[state="cancelled"]::chunk {
    background-color: #F59E0B;
}

QProgressBar#overallProgress {
    background-color: #E2E8F0;
    border: none;
    border-radius: 4px;
}

QProgressBar#overallProgress::chunk {
    background-color: #4F46E5;
    border-radius: 4px;
}

QPushButton#previewMdBtn {
    background-color: #F8FAFC;
    color: #334155;
    border: 1px solid #CBD5E1;
    padding: 5px 10px;
    font-size: 12px;
}

QPushButton#previewMdBtn:hover {
    background-color: #F1F5F9;
    border-color: #94A3B8;
}

QPushButton#openMdBtn {
    background-color: #EEF2FF;
    color: #3730A3;
    border: 1px solid #C7D2FE;
    padding: 5px 10px;
    font-size: 12px;
}

QPushButton#openMdBtn:hover {
    background-color: #E0E7FF;
}

QPushButton#removeBtn {
    background-color: transparent;
    color: #94A3B8;
    border: none;
    border-radius: 6px;
    font-size: 14px;
    padding: 0px;
}

QPushButton#removeBtn:hover {
    background-color: #FEE2E2;
    color: #DC2626;
}

QPushButton#removeBtn:disabled {
    color: #CBD5E1;
}

QCheckBox {
    color: #334155;
    spacing: 8px;
}

QLabel#emptyStateLabel {
    color: #94A3B8;
    font-size: 14px;
    padding: 36px 20px;
}

QLabel#footerSummary {
    color: #475569;
    font-weight: 500;
    font-size: 13px;
}
"""


class MainWindow(QMainWindow):
    """Ventana principal de la aplicación Markdown-All."""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Markdown-All — Conversor Universal a Markdown")
        self.resize(920, 700)
        self.setMinimumSize(740, 560)

        icon = load_app_icon()
        if not icon.isNull():
            self.setWindowIcon(icon)

        self.thread_pool = QThreadPool.globalInstance()
        max_workers = max(2, min(4, os.cpu_count() or 2))
        self.thread_pool.setMaxThreadCount(max_workers)

        self.items: dict[str, FileItemWidget] = {}
        self.paths_index: set[Path] = set()
        self.is_converting = False
        self.cancel_event = threading.Event()
        self.total_tasks = 0
        self.finished_tasks = 0
        self.succeeded_tasks = 0
        self.failed_tasks = 0

        self._setup_ui()
        self.setStyleSheet(STYLESHEET)
        self._update_controls()

    def _default_output_dir(self) -> Path:
        docs = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DocumentsLocation)
        base = Path(docs) if docs else Path.home()
        return base / "Markdown_Convertidos"

    def _setup_ui(self) -> None:
        central = QWidget()
        central.setObjectName("centralWidget")
        self.setCentralWidget(central)

        root = QVBoxLayout(central)
        root.setContentsMargins(24, 18, 24, 18)
        root.setSpacing(14)

        # Encabezado con logo MD
        header_row = QHBoxLayout()
        header_row.setSpacing(12)

        logo_pixmap = load_logo_pixmap(46)
        if not logo_pixmap.isNull():
            self.logo_label = QLabel()
            self.logo_label.setPixmap(logo_pixmap)
            self.logo_label.setFixedSize(46, 46)
            header_row.addWidget(self.logo_label, 0, Qt.AlignmentFlag.AlignVCenter)

        title_col = QVBoxLayout()
        title_col.setSpacing(2)

        title = QLabel("Markdown-All")
        title.setObjectName("appTitle")
        subtitle = QLabel(
            "Convierte PDFs (alta fidelidad con tablas e imágenes) y otros archivos a Markdown (.md)"
        )
        subtitle.setObjectName("appSubtitle")

        title_col.addWidget(title)
        title_col.addWidget(subtitle)
        header_row.addLayout(title_col, 1)

        self.counter_badge = QLabel("0 archivos")
        self.counter_badge.setObjectName("counterBadge")
        header_row.addWidget(self.counter_badge, 0, Qt.AlignmentFlag.AlignVCenter)
        root.addLayout(header_row)

        # Zona de arrastrar y soltar
        self.drop_zone = DropZoneWidget()
        self.drop_zone.clicked.connect(self._select_files)
        self.drop_zone.files_dropped.connect(self.add_files)
        root.addWidget(self.drop_zone)

        # Botones de selección rápida
        actions_row = QHBoxLayout()
        actions_row.setSpacing(10)

        self.add_files_btn = QPushButton("Seleccionar archivos…")
        self.add_files_btn.setObjectName("secondaryBtn")
        self.add_files_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.add_files_btn.clicked.connect(self._select_files)

        self.add_folder_btn = QPushButton("Agregar carpeta…")
        self.add_folder_btn.setObjectName("secondaryBtn")
        self.add_folder_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.add_folder_btn.clicked.connect(self._select_folder)

        self.clear_btn = QPushButton("Limpiar lista")
        self.clear_btn.setObjectName("secondaryBtn")
        self.clear_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.clear_btn.clicked.connect(self._clear_files)

        actions_row.addWidget(self.add_files_btn)
        actions_row.addWidget(self.add_folder_btn)
        actions_row.addStretch(1)
        actions_row.addWidget(self.clear_btn)
        root.addLayout(actions_row)

        # Panel de carpeta de destino y opciones de PDF
        dest_panel = QFrame()
        dest_panel.setObjectName("panelCard")
        dest_layout = QVBoxLayout(dest_panel)
        dest_layout.setContentsMargins(14, 12, 14, 12)
        dest_layout.setSpacing(10)

        dest_header = QHBoxLayout()
        dest_title = QLabel("Carpeta de destino y opciones")
        dest_title.setObjectName("sectionTitle")

        self.overwrite_checkbox = QCheckBox("Sobrescribir si el .md ya existe")
        self.overwrite_checkbox.setChecked(False)

        dest_header.addWidget(dest_title)
        dest_header.addStretch(1)
        dest_header.addWidget(self.overwrite_checkbox)
        dest_layout.addLayout(dest_header)

        dest_row = QHBoxLayout()
        dest_row.setSpacing(8)

        self.output_dir_input = QLineEdit(str(self._default_output_dir()))
        self.output_dir_input.setObjectName("outputPathInput")
        self.output_dir_input.setPlaceholderText("Elige la carpeta donde se guardarán los archivos .md")

        self.browse_dir_btn = QPushButton("Elegir carpeta…")
        self.browse_dir_btn.setObjectName("secondaryBtn")
        self.browse_dir_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.browse_dir_btn.clicked.connect(self._select_output_dir)

        self.open_dir_btn = QPushButton("Abrir")
        self.open_dir_btn.setObjectName("secondaryBtn")
        self.open_dir_btn.setToolTip("Abrir la carpeta de destino en el Explorador")
        self.open_dir_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.open_dir_btn.clicked.connect(self._open_output_dir)

        dest_row.addWidget(self.output_dir_input, 1)
        dest_row.addWidget(self.browse_dir_btn)
        dest_row.addWidget(self.open_dir_btn)
        dest_layout.addLayout(dest_row)

        pdf_opts_row = QHBoxLayout()
        pdf_opts_row.setSpacing(8)

        pdf_img_label = QLabel("Imágenes en PDF:")
        pdf_img_label.setObjectName("optionLabel")

        self.pdf_image_combo = QComboBox()
        self.pdf_image_combo.setObjectName("pdfImageCombo")
        self.pdf_image_combo.addItem("Guardar en carpeta junto al .md (Recomendado)", "folder")
        self.pdf_image_combo.addItem("Incrustar dentro del .md (archivo único)", "embed")
        self.pdf_image_combo.addItem("Solo texto y tablas (sin imágenes)", "none")

        pdf_opts_row.addWidget(pdf_img_label)
        pdf_opts_row.addWidget(self.pdf_image_combo)
        pdf_opts_row.addStretch(1)
        dest_layout.addLayout(pdf_opts_row)

        root.addWidget(dest_panel)

        # Lista de archivos con barras de progreso individuales
        list_title = QLabel("Cola de archivos")
        list_title.setObjectName("sectionTitle")
        root.addWidget(list_title)

        self.scroll_area = QScrollArea()
        self.scroll_area.setObjectName("fileScrollArea")
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        self.list_container = QWidget()
        self.list_container.setObjectName("fileListContainer")
        self.list_layout = QVBoxLayout(self.list_container)
        self.list_layout.setContentsMargins(12, 12, 12, 12)
        self.list_layout.setSpacing(10)

        self.empty_label = QLabel("Todavía no hay archivos en la lista.\nAgrega uno o varios archivos para comenzar.")
        self.empty_label.setObjectName("emptyStateLabel")
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.list_layout.addWidget(self.empty_label)
        self.list_layout.addStretch(1)

        self.scroll_area.setWidget(self.list_container)
        root.addWidget(self.scroll_area, 1)

        # Pie con progreso general y botones de acción
        footer_col = QVBoxLayout()
        footer_col.setSpacing(8)

        self.overall_progress = QProgressBar()
        self.overall_progress.setObjectName("overallProgress")
        self.overall_progress.setRange(0, 100)
        self.overall_progress.setValue(0)
        self.overall_progress.setTextVisible(False)
        self.overall_progress.setFixedHeight(8)
        footer_col.addWidget(self.overall_progress)

        footer_row = QHBoxLayout()
        footer_row.setSpacing(10)

        self.summary_label = QLabel("Listo para convertir.")
        self.summary_label.setObjectName("footerSummary")

        self.cancel_btn = QPushButton("Cancelar")
        self.cancel_btn.setObjectName("dangerBtn")
        self.cancel_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.cancel_btn.setVisible(False)
        self.cancel_btn.clicked.connect(self._cancel_conversion)

        self.convert_btn = QPushButton("Convertir a Markdown")
        self.convert_btn.setObjectName("primaryBtn")
        self.convert_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.convert_btn.clicked.connect(self._start_conversion)

        footer_row.addWidget(self.summary_label, 1)
        footer_row.addWidget(self.cancel_btn)
        footer_row.addWidget(self.convert_btn)
        footer_col.addLayout(footer_row)

        root.addLayout(footer_col)

    def _select_files(self) -> None:
        if self.is_converting:
            return
        files, _ = QFileDialog.getOpenFileNames(
            self,
            "Seleccionar archivos para convertir a Markdown",
            "",
            "Todos los archivos (*.*)",
        )
        if files:
            self.add_files([Path(f) for f in files])

    def _select_folder(self) -> None:
        if self.is_converting:
            return
        folder = QFileDialog.getExistingDirectory(self, "Seleccionar carpeta con archivos")
        if not folder:
            return
        found: list[Path] = []
        for root_dir, _, filenames in os.walk(folder):
            for fname in filenames:
                found.append(Path(root_dir) / fname)
        if found:
            self.add_files(found)
        else:
            QMessageBox.information(
                self,
                "Carpeta vacía",
                "No se encontraron archivos dentro de la carpeta seleccionada.",
            )

    def _select_output_dir(self) -> None:
        current = self.output_dir_input.text().strip() or str(self._default_output_dir())
        folder = QFileDialog.getExistingDirectory(
            self,
            "Seleccionar carpeta donde guardar los archivos Markdown",
            current,
        )
        if folder:
            self.output_dir_input.setText(folder)

    def _open_output_dir(self) -> None:
        target_text = self.output_dir_input.text().strip()
        if not target_text:
            return
        target = Path(target_text)
        target.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(target)))

    def add_files(self, paths: list[Path]) -> None:
        if self.is_converting:
            return
        added = 0
        for path in paths:
            try:
                resolved = path.resolve()
            except OSError:
                resolved = path
            if not resolved.is_file() or resolved in self.paths_index:
                continue

            item_id = uuid.uuid4().hex
            widget = FileItemWidget(item_id, resolved)
            widget.remove_requested.connect(self._remove_item)

            insert_idx = max(0, self.list_layout.count() - 1)
            self.list_layout.insertWidget(insert_idx, widget)

            self.items[item_id] = widget
            self.paths_index.add(resolved)
            added += 1

        if added:
            self.summary_label.setText(f"{len(self.items)} archivo(s) listos para convertir.")
        self._update_controls()

    def _remove_item(self, item_id: str) -> None:
        if self.is_converting:
            return
        widget = self.items.pop(item_id, None)
        if widget is None:
            return
        self.paths_index.discard(widget.file_path)
        self.list_layout.removeWidget(widget)
        widget.deleteLater()
        self._update_controls()

    def _clear_files(self) -> None:
        if self.is_converting:
            return
        for widget in list(self.items.values()):
            self.list_layout.removeWidget(widget)
            widget.deleteLater()
        self.items.clear()
        self.paths_index.clear()
        self.overall_progress.setValue(0)
        self.summary_label.setText("Lista vacía.")
        self._update_controls()

    def _update_controls(self) -> None:
        count = len(self.items)
        self.counter_badge.setText(f"{count} {'archivo' if count == 1 else 'archivos'}")
        self.empty_label.setVisible(count == 0)

        self.add_files_btn.setEnabled(not self.is_converting)
        self.add_folder_btn.setEnabled(not self.is_converting)
        self.clear_btn.setEnabled(not self.is_converting and count > 0)
        self.output_dir_input.setEnabled(not self.is_converting)
        self.browse_dir_btn.setEnabled(not self.is_converting)
        self.overwrite_checkbox.setEnabled(not self.is_converting)
        self.pdf_image_combo.setEnabled(not self.is_converting)
        self.drop_zone.setEnabled(not self.is_converting)

        self.convert_btn.setEnabled(not self.is_converting and count > 0)
        self.cancel_btn.setVisible(self.is_converting)
        self.cancel_btn.setEnabled(self.is_converting and not self.cancel_event.is_set())

        for widget in self.items.values():
            widget.set_locked(self.is_converting)

    def _start_conversion(self) -> None:
        if self.is_converting or not self.items:
            return

        output_text = self.output_dir_input.text().strip()
        if not output_text:
            QMessageBox.warning(
                self,
                "Carpeta de destino requerida",
                "Por favor selecciona una carpeta donde guardar los archivos Markdown.",
            )
            return

        output_dir = Path(output_text)
        try:
            output_dir.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            QMessageBox.critical(
                self,
                "No se pudo crear la carpeta",
                f"No fue posible acceder o crear la carpeta de destino:\n{exc}",
            )
            return

        self.is_converting = True
        self.cancel_event = threading.Event()
        self.total_tasks = len(self.items)
        self.finished_tasks = 0
        self.succeeded_tasks = 0
        self.failed_tasks = 0

        self.overall_progress.setRange(0, self.total_tasks)
        self.overall_progress.setValue(0)
        self.summary_label.setText(f"Convirtiendo 0 de {self.total_tasks} archivos…")
        self._update_controls()

        overwrite = self.overwrite_checkbox.isChecked()
        pdf_image_mode = str(self.pdf_image_combo.currentData() or "folder")
        for item_id, widget in self.items.items():
            widget.set_pending()
            task = ConversionTask(
                item_id=item_id,
                source_path=widget.file_path,
                output_dir=output_dir,
                overwrite=overwrite,
                cancel_event=self.cancel_event,
                pdf_image_mode=pdf_image_mode,
            )
            task.signals.stage_changed.connect(self._on_task_stage)
            task.signals.finished.connect(self._on_task_finished)
            task.signals.failed.connect(self._on_task_failed)
            task.signals.cancelled.connect(self._on_task_cancelled)
            self.thread_pool.start(task)

    def _cancel_conversion(self) -> None:
        if not self.is_converting:
            return
        self.cancel_event.set()
        self.cancel_btn.setEnabled(False)
        self.summary_label.setText("Cancelando tareas pendientes…")

    def _on_task_stage(self, item_id: str, message: str, progress: int) -> None:
        widget = self.items.get(item_id)
        if widget is not None:
            widget.set_running(message, progress)

    def _on_task_finished(self, item_id: str, output_path: str) -> None:
        widget = self.items.get(item_id)
        if widget is not None:
            widget.set_completed(Path(output_path))
        self.succeeded_tasks += 1
        self._advance_overall_progress()

    def _on_task_failed(self, item_id: str, error_message: str) -> None:
        widget = self.items.get(item_id)
        if widget is not None:
            widget.set_failed(error_message)
        self.failed_tasks += 1
        self._advance_overall_progress()

    def _on_task_cancelled(self, item_id: str) -> None:
        widget = self.items.get(item_id)
        if widget is not None:
            widget.set_cancelled()
        self._advance_overall_progress()

    def _advance_overall_progress(self) -> None:
        self.finished_tasks += 1
        self.overall_progress.setValue(self.finished_tasks)

        if self.finished_tasks < self.total_tasks:
            self.summary_label.setText(
                f"Procesados {self.finished_tasks} de {self.total_tasks} archivos…"
            )
            return

        self.is_converting = False
        cancelled_count = self.total_tasks - self.succeeded_tasks - self.failed_tasks
        parts = [f"{self.succeeded_tasks} convertido(s)"]
        if self.failed_tasks:
            parts.append(f"{self.failed_tasks} con error")
        if cancelled_count:
            parts.append(f"{cancelled_count} cancelado(s)")
        self.summary_label.setText("Finalizado: " + ", ".join(parts) + ".")
        self._update_controls()

    def closeEvent(self, event) -> None:  # noqa: N802
        if self.is_converting:
            self.cancel_event.set()
        super().closeEvent(event)
