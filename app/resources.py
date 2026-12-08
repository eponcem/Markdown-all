from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon, QPixmap


def resource_path(relative_path: str) -> Path:
    """Devuelve la ruta absoluta a un recurso tanto en desarrollo como en el .exe."""
    base_dir = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    return base_dir / relative_path


def load_app_icon() -> QIcon:
    """Carga el ícono MD de la aplicación."""
    for candidate in ("assets/md_logo.ico", "assets/md_logo.png", "assets/md_logo.svg"):
        path = resource_path(candidate)
        if path.exists():
            icon = QIcon(str(path))
            if not icon.isNull():
                return icon
    return QIcon()


def load_logo_pixmap(size: int = 44) -> QPixmap:
    """Carga el logo MD escalado con suavizado para mostrarlo en la interfaz."""
    for candidate in ("assets/md_logo.png", "assets/md_logo.ico"):
        path = resource_path(candidate)
        if path.exists():
            pixmap = QPixmap(str(path))
            if not pixmap.isNull():
                return pixmap.scaled(
                    size,
                    size,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
    return QPixmap()
