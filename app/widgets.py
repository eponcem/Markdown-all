from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

from PySide6.QtCore import Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices, QDragEnterEvent, QDragLeaveEvent, QDropEvent, QFont
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QSizePolicy,
    QTabWidget,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)


def format_file_size(num_bytes: int) -> str:
    """Formatea un tamaño en bytes de forma legible."""
    size = float(max(0, num_bytes))
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024.0 or unit == "GB":
            if unit == "B":
                return f"{int(size)} {unit}"
            return f"{size:.1f} {unit}"
        size /= 1024.0
    return f"{size:.1f} GB"


def _badge_colors_for_ext(ext: str) -> tuple[str, str]:
    """Devuelve (fondo, texto) para la insignia de extensión."""
    ext = ext.lower()
    if ext == ".pdf":
        return "#FEE2E2", "#B91C1C"
    if ext in {".doc", ".docx", ".rtf", ".odt"}:
        return "#DBEAFE", "#1D4ED8"
    if ext in {".xls", ".xlsx", ".csv", ".ods"}:
        return "#DCFCE7", "#15803D"
    if ext in {".ppt", ".pptx", ".odp"}:
        return "#FFEDD5", "#C2410C"
    if ext in {".html", ".htm", ".xml", ".json", ".epub"}:
        return "#F3E8FF", "#7E22CE"
    if ext in {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".tiff"}:
        return "#FCE7F3", "#BE185D"
    if ext in {".mp3", ".wav", ".m4a", ".ogg", ".flac"}:
        return "#E0F2FE", "#0369A1"
    if ext in {".zip", ".tar", ".gz"}:
        return "#FEF3C7", "#B45309"
    return "#E2E8F0", "#334155"


PREVIEW_CSS = """
body {
    font-family: "Segoe UI", sans-serif;
    font-size: 13px;
    color: #0F172A;
    line-height: 1.5;
}
h1 { font-size: 22px; color: #0F172A; margin-top: 14px; margin-bottom: 8px; }
h2 { font-size: 18px; color: #1E293B; margin-top: 12px; margin-bottom: 6px; }
h3 { font-size: 15px; color: #334155; margin-top: 10px; margin-bottom: 4px; }
table {
    border-collapse: collapse;
    margin-top: 10px;
    margin-bottom: 10px;
}
th, td {
    border: 1px solid #CBD5E1;
    padding: 6px 10px;
}
th {
    background-color: #F1F5F9;
    font-weight: 600;
}
code {
    font-family: "Consolas", monospace;
    background-color: #F1F5F9;
}
blockquote {
    color: #475569;
    margin-left: 12px;
}
"""


class MarkdownPreviewDialog(QDialog):
    """Ventana integrada para previsualizar el archivo Markdown renderizado y su código."""

    def __init__(self, md_path: Path, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.md_path = md_path
        self.setWindowTitle(f"Vista previa — {md_path.name}")
        self.resize(840, 620)
        self.setMinimumSize(560, 420)

        content = md_path.read_text(encoding="utf-8", errors="replace")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)

        tabs = QTabWidget()

        # Pestaña 1: Vista renderizada
        browser = QTextBrowser()
        browser.setOpenExternalLinks(True)
        browser.document().setDefaultStyleSheet(PREVIEW_CSS)
        base_url = QUrl.fromLocalFile(str(md_path.parent.resolve()) + "/")
        browser.document().setBaseUrl(base_url)
        browser.setSearchPaths([str(md_path.parent.resolve())])
        browser.setMarkdown(content)
        tabs.addTab(browser, "Vista renderizada")

        # Pestaña 2: Código Markdown
        raw_view = QPlainTextEdit()
        raw_view.setReadOnly(True)
        raw_view.setPlainText(content)
        raw_view.setFont(QFont("Consolas", 10))
        tabs.addTab(raw_view, "Código Markdown")

        layout.addWidget(tabs, 1)

        footer = QHBoxLayout()
        path_label = QLabel(str(md_path))
        path_label.setStyleSheet("color: #64748B; font-size: 12px;")
        path_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)

        copy_btn = QPushButton("Copiar Markdown")
        copy_btn.setObjectName("secondaryBtn")
        copy_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        copy_btn.clicked.connect(lambda: QApplication.clipboard().setText(content))

        open_btn = QPushButton("Abrir externo")
        open_btn.setObjectName("secondaryBtn")
        open_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        open_btn.clicked.connect(
            lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(md_path)))
        )

        close_btn = QPushButton("Cerrar")
        close_btn.setObjectName("primaryBtn")
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.clicked.connect(self.accept)

        footer.addWidget(path_label, 1)
        footer.addWidget(copy_btn)
        footer.addWidget(open_btn)
        footer.addWidget(close_btn)
        layout.addLayout(footer)


class DropZoneWidget(QFrame):
    """Zona interactiva para arrastrar y soltar archivos o hacer clic para seleccionarlos."""

    files_dropped = Signal(list)  # list[Path]
    clicked = Signal()

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setObjectName("dropZone")
        self.setAcceptDrops(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumHeight(104)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 16, 20, 16)
        layout.setSpacing(6)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.title_label = QLabel("Arrastra y suelta tus archivos aquí o haz clic para seleccionarlos")
        self.title_label.setObjectName("dropZoneTitle")
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.subtitle_label = QLabel(
            "Soporta PDF (con tablas, títulos e imágenes), Word, Excel, PowerPoint, HTML, CSV, JSON, ZIP y más"
        )
        self.subtitle_label.setObjectName("dropZoneSubtitle")
        self.subtitle_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.subtitle_label.setWordWrap(True)

        layout.addWidget(self.title_label)
        layout.addWidget(self.subtitle_label)

    def _set_dragging(self, dragging: bool) -> None:
        self.setProperty("dragging", dragging)
        self.style().unpolish(self)
        self.style().polish(self)

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:  # noqa: N802
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            self._set_dragging(True)
        else:
            event.ignore()

    def dragLeaveEvent(self, event: QDragLeaveEvent) -> None:  # noqa: N802
        self._set_dragging(False)
        super().dragLeaveEvent(event)

    def dropEvent(self, event: QDropEvent) -> None:  # noqa: N802
        self._set_dragging(False)
        paths: list[Path] = []
        for url in event.mimeData().urls():
            if url.isLocalFile():
                local_path = Path(url.toLocalFile())
                if local_path.is_file():
                    paths.append(local_path)
                elif local_path.is_dir():
                    for root, _, filenames in os.walk(local_path):
                        for fname in filenames:
                            paths.append(Path(root) / fname)
        if paths:
            self.files_dropped.emit(paths)
            event.acceptProposedAction()
        else:
            event.ignore()


class FileItemWidget(QFrame):
    """Tarjeta individual para un archivo con su propia barra de progreso y estado."""

    remove_requested = Signal(str)  # item_id

    def __init__(self, item_id: str, file_path: Path, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.item_id = item_id
        self.file_path = file_path
        self.output_path: Optional[Path] = None
        self.status = "pending"

        self.setObjectName("fileCard")
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(14, 12, 14, 12)
        main_layout.setSpacing(12)

        # Insignia con extensión
        ext = file_path.suffix.upper().lstrip(".") or "FILE"
        bg_color, fg_color = _badge_colors_for_ext(file_path.suffix)
        self.badge_label = QLabel(ext[:5])
        self.badge_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.badge_label.setFixedSize(48, 48)
        self.badge_label.setStyleSheet(
            f"background-color: {bg_color}; color: {fg_color}; "
            "border-radius: 10px; font-weight: 700; font-size: 11px;"
        )
        main_layout.addWidget(self.badge_label)

        # Centro: nombre, metadatos y barra de progreso individual
        center_layout = QVBoxLayout()
        center_layout.setSpacing(6)
        center_layout.setContentsMargins(0, 0, 0, 0)

        top_row = QHBoxLayout()
        top_row.setSpacing(8)

        self.name_label = QLabel(file_path.name)
        self.name_label.setObjectName("fileName")
        self.name_label.setToolTip(str(file_path))

        try:
            size_text = format_file_size(file_path.stat().st_size)
        except OSError:
            size_text = ""

        self.meta_label = QLabel(size_text)
        self.meta_label.setObjectName("fileMeta")

        self.status_label = QLabel("Pendiente")
        self.status_label.setObjectName("statusBadge")
        self.status_label.setProperty("state", "pending")

        top_row.addWidget(self.name_label, 1)
        if size_text:
            top_row.addWidget(self.meta_label)
        top_row.addWidget(self.status_label)
        center_layout.addLayout(top_row)

        self.progress_bar = QProgressBar()
        self.progress_bar.setObjectName("fileProgress")
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setFixedHeight(8)
        self.progress_bar.setProperty("state", "pending")
        center_layout.addWidget(self.progress_bar)

        main_layout.addLayout(center_layout, 1)

        # Acciones a la derecha
        self.preview_btn = QPushButton("Vista previa")
        self.preview_btn.setObjectName("previewMdBtn")
        self.preview_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.preview_btn.setVisible(False)
        self.preview_btn.clicked.connect(self._preview_output)
        main_layout.addWidget(self.preview_btn)

        self.open_btn = QPushButton("Abrir .md")
        self.open_btn.setObjectName("openMdBtn")
        self.open_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.open_btn.setVisible(False)
        self.open_btn.clicked.connect(self._open_output)
        main_layout.addWidget(self.open_btn)

        self.remove_btn = QPushButton("✕")
        self.remove_btn.setObjectName("removeBtn")
        self.remove_btn.setToolTip("Quitar archivo de la lista")
        self.remove_btn.setFixedSize(30, 30)
        self.remove_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.remove_btn.clicked.connect(lambda: self.remove_requested.emit(self.item_id))
        main_layout.addWidget(self.remove_btn)

    def _apply_state_style(self, state: str) -> None:
        self.status = state
        self.status_label.setProperty("state", state)
        self.progress_bar.setProperty("state", state)
        for widget in (self.status_label, self.progress_bar):
            widget.style().unpolish(widget)
            widget.style().polish(widget)

    def set_locked(self, locked: bool) -> None:
        """Deshabilita el botón de eliminar mientras hay una conversión activa."""
        self.remove_btn.setEnabled(not locked)

    def set_pending(self) -> None:
        self.output_path = None
        self.preview_btn.setVisible(False)
        self.open_btn.setVisible(False)
        self.status_label.setText("Pendiente")
        self.status_label.setToolTip("")
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self._apply_state_style("pending")

    def set_running(self, message: str, progress: int) -> None:
        self.preview_btn.setVisible(False)
        self.open_btn.setVisible(False)
        self.status_label.setText(message)
        self.status_label.setToolTip("")
        if progress < 0:
            self.progress_bar.setRange(0, 0)  # Barra animada indeterminada
        else:
            self.progress_bar.setRange(0, 100)
            self.progress_bar.setValue(max(0, min(100, progress)))
        self._apply_state_style("running")

    def set_completed(self, output_path: Path) -> None:
        self.output_path = output_path
        self.status_label.setText("Completado")
        self.status_label.setToolTip(f"Guardado en: {output_path}")
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(100)
        self.preview_btn.setVisible(True)
        self.open_btn.setVisible(True)
        self._apply_state_style("done")

    def set_failed(self, error_message: str) -> None:
        self.output_path = None
        self.preview_btn.setVisible(False)
        self.open_btn.setVisible(False)
        short_error = error_message.splitlines()[0][:55]
        if len(error_message) > 55:
            short_error += "…"
        self.status_label.setText(f"Error: {short_error}")
        self.status_label.setToolTip(error_message)
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(100)
        self._apply_state_style("error")

    def set_cancelled(self) -> None:
        self.output_path = None
        self.preview_btn.setVisible(False)
        self.open_btn.setVisible(False)
        self.status_label.setText("Cancelado")
        self.status_label.setToolTip("")
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self._apply_state_style("cancelled")

    def _preview_output(self) -> None:
        if self.output_path and self.output_path.exists():
            dialog = MarkdownPreviewDialog(self.output_path, self.window())
            dialog.exec()

    def _open_output(self) -> None:
        if self.output_path and self.output_path.exists():
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.output_path)))
