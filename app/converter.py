from __future__ import annotations

import os
import re
import shutil
import threading
from pathlib import Path
from typing import Optional
from urllib.parse import quote

from PySide6.QtCore import QObject, QRunnable, Signal

_thread_local = threading.local()
_path_lock = threading.Lock()
_pdf_lock = threading.Lock()

# Modos soportados para imágenes extraídas de PDFs
PDF_IMAGE_MODES = ("folder", "embed", "none")

_BOLD_SPACE_RE = re.compile(r"\*\*([ \t]*)([^\n*]+?)([ \t]*)\*\*")
_ITALIC_SPACE_RE = re.compile(r"(?<!\*)\*([ \t]*)([^\n*]+?)([ \t]*)\*(?!\*)")
_MULTI_BLANK_RE = re.compile(r"\n{3,}")
_IMG_LINK_RE = re.compile(r"!\[([^\]]*)\]\(([^)]+)\)")


def _get_markitdown():
    """Devuelve una instancia de MarkItDown aislada por hilo."""
    converter = getattr(_thread_local, "markitdown", None)
    if converter is None:
        from markitdown import MarkItDown

        converter = MarkItDown()
        _thread_local.markitdown = converter
    return converter


def _resolve_output_path(source_path: Path, output_dir: Path, overwrite: bool) -> Path:
    """Calcula la ruta del archivo .md evitando colisiones si overwrite es False."""
    with _path_lock:
        output_dir.mkdir(parents=True, exist_ok=True)
        base_name = source_path.stem
        candidate = output_dir / f"{base_name}.md"
        if overwrite:
            return candidate

        counter = 1
        while candidate.exists():
            candidate = output_dir / f"{base_name} ({counter}).md"
            counter += 1
        # Reservar el archivo vacío brevemente para evitar carreras entre hilos
        candidate.touch(exist_ok=False)
        return candidate


def _fix_inline_emphasis(match: re.Match[str], marker: str) -> str:
    leading, inner, trailing = match.group(1), match.group(2), match.group(3)
    trimmed = inner.strip()
    if not trimmed:
        return match.group(0)
    return f"{leading}{marker}{trimmed}{marker}{trailing}"


def _clean_markdown(text: str) -> str:
    """Normaliza detalles menores de formato para que cualquier visor Markdown lo renderice bien."""
    if not text:
        return ""

    text = text.replace("\r\n", "\n").replace("\r", "\n")

    # Arreglar negritas/cursivas con espacio interior (ej. "**Producto **" -> "**Producto**")
    text = _BOLD_SPACE_RE.sub(lambda m: _fix_inline_emphasis(m, "**"), text)
    text = _ITALIC_SPACE_RE.sub(lambda m: _fix_inline_emphasis(m, "*"), text)

    # Limpiar espacios pegados a delimitadores de celdas en tablas Markdown
    cleaned_lines: list[str] = []
    for line in text.split("\n"):
        stripped = line.rstrip()
        if stripped.startswith("|") and stripped.endswith("|"):
            stripped = re.sub(r"\|\s+\*\*", "|**", stripped)
            stripped = re.sub(r"\*\*\s+\|", "**|", stripped)
        cleaned_lines.append(stripped)

    result = "\n".join(cleaned_lines)
    result = _MULTI_BLANK_RE.sub("\n\n", result).strip()
    return result + "\n" if result else ""


def _rewrite_image_links(markdown_text: str, image_dir: Path, output_dir: Path) -> str:
    """Convierte rutas absolutas de imágenes extraídas en rutas relativas portables."""
    resolved_img_dir = image_dir.resolve()
    resolved_out_dir = output_dir.resolve()

    def _replace(match: re.Match[str]) -> str:
        alt_text = match.group(1)
        raw_target = match.group(2).strip()
        if raw_target.startswith(("http://", "https://", "data:")):
            return match.group(0)

        cleaned_target = raw_target.strip("<>")
        target_path = Path(cleaned_target)
        try:
            if not target_path.is_absolute():
                candidate = (resolved_out_dir / target_path).resolve()
            else:
                candidate = target_path.resolve()

            if candidate.exists():
                rel = candidate.relative_to(resolved_out_dir).as_posix()
                encoded = quote(rel, safe="/")
                return f"![{alt_text}]({encoded})"
        except Exception:
            pass

        # Fallback por nombre de archivo si está dentro de image_dir
        fallback = resolved_img_dir / target_path.name
        if fallback.exists():
            rel = fallback.relative_to(resolved_out_dir).as_posix()
            encoded = quote(rel, safe="/")
            return f"![{alt_text}]({encoded})"

        return match.group(0)

    return _IMG_LINK_RE.sub(_replace, markdown_text)


def _safe_folder_stem(name: str) -> str:
    """Genera un nombre de subcarpeta seguro para pymupdf4llm (sin espacios ni paréntesis)."""
    safe = re.sub(r"[^A-Za-z0-9._-]+", "_", name).strip("._-")
    return safe or "documento"


def _convert_pdf_high_fidelity(
    source_path: Path,
    output_path: Path,
    pdf_image_mode: str,
) -> str:
    """Convierte un PDF preservando títulos, tablas, columnas, listas e imágenes con pymupdf4llm."""
    import pymupdf
    import pymupdf4llm

    image_dir: Optional[Path] = None
    safe_stem = _safe_folder_stem(output_path.stem)
    write_images = pdf_image_mode == "folder"
    embed_images = pdf_image_mode == "embed"

    if write_images:
        image_dir = output_path.parent / f"{safe_stem}_imagenes"
        image_dir.mkdir(parents=True, exist_ok=True)

    # PyMuPDF no es thread-safe para llamadas concurrentes en C; además usamos chdir temporal
    # hacia output_path.parent para que pymupdf4llm genere rutas relativas limpias aunque
    # la ruta completa del usuario contenga espacios o paréntesis.
    with _pdf_lock:
        prev_cwd = os.getcwd()
        try:
            os.chdir(output_path.parent)
            kwargs: dict[str, object] = {
                "filename": safe_stem,
                "write_images": write_images,
                "embed_images": embed_images,
                "dpi": 150,
                "page_separators": False,
                "header": True,
                "footer": True,
                "use_ocr": False,
                "show_progress": False,
            }
            if image_dir is not None:
                kwargs["image_path"] = image_dir.name

            with pymupdf.open(str(source_path)) as doc:
                markdown_text = pymupdf4llm.to_markdown(doc, **kwargs)
        finally:
            os.chdir(prev_cwd)

    if isinstance(markdown_text, list):
        markdown_text = "\n\n".join(str(chunk) for chunk in markdown_text)

    if image_dir is not None and image_dir.exists():
        extracted = list(image_dir.iterdir())
        if not extracted:
            shutil.rmtree(image_dir, ignore_errors=True)
        else:
            markdown_text = _rewrite_image_links(markdown_text, image_dir, output_path.parent)

    return _clean_markdown(markdown_text)


class ConversionSignals(QObject):
    """Señales emitidas por cada tarea individual de conversión."""

    started = Signal(str)
    stage_changed = Signal(str, str, int)  # item_id, mensaje, porcentaje (-1 = indeterminado)
    finished = Signal(str, str)  # item_id, ruta_salida
    failed = Signal(str, str)  # item_id, mensaje_error
    cancelled = Signal(str)  # item_id


class ConversionTask(QRunnable):
    """Tarea en segundo plano que convierte un único archivo a Markdown."""

    def __init__(
        self,
        item_id: str,
        source_path: Path,
        output_dir: Path,
        overwrite: bool,
        cancel_event: threading.Event,
        pdf_image_mode: str = "folder",
    ) -> None:
        super().__init__()
        self.item_id = item_id
        self.source_path = source_path
        self.output_dir = output_dir
        self.overwrite = overwrite
        self.cancel_event = cancel_event
        self.pdf_image_mode = pdf_image_mode if pdf_image_mode in PDF_IMAGE_MODES else "folder"
        self.signals = ConversionSignals()

    def run(self) -> None:
        if self.cancel_event.is_set():
            self.signals.cancelled.emit(self.item_id)
            return

        reserved_path: Optional[Path] = None
        output_path: Optional[Path] = None
        try:
            self.signals.started.emit(self.item_id)
            self.signals.stage_changed.emit(self.item_id, "Analizando archivo...", 15)

            if not self.source_path.exists():
                raise FileNotFoundError(f"No se encontró el archivo: {self.source_path}")

            output_path = _resolve_output_path(self.source_path, self.output_dir, self.overwrite)
            if not self.overwrite:
                reserved_path = output_path

            is_pdf = self.source_path.suffix.lower() == ".pdf"
            content: Optional[str] = None

            if is_pdf:
                self.signals.stage_changed.emit(
                    self.item_id, "Analizando diseño y tablas del PDF...", -1
                )
                try:
                    content = _convert_pdf_high_fidelity(
                        self.source_path, output_path, self.pdf_image_mode
                    )
                except Exception:
                    # Respaldo automático con MarkItDown si el motor de layout fallara
                    content = None

            if content is None:
                self.signals.stage_changed.emit(self.item_id, "Convirtiendo a Markdown...", -1)
                converter = _get_markitdown()
                result = converter.convert(str(self.source_path))
                raw_content = getattr(result, "text_content", None)
                if raw_content is None:
                    raw_content = str(result)
                content = _clean_markdown(raw_content)

            if self.cancel_event.is_set():
                self._cleanup_reserved(reserved_path)
                self.signals.cancelled.emit(self.item_id)
                return

            self.signals.stage_changed.emit(self.item_id, "Guardando archivo .md...", 90)
            output_path.write_text(content, encoding="utf-8")
            reserved_path = None

            self.signals.stage_changed.emit(self.item_id, "Completado", 100)
            self.signals.finished.emit(self.item_id, str(output_path))
        except Exception as exc:
            self._cleanup_reserved(reserved_path)
            error_text = str(exc).strip() or exc.__class__.__name__
            self.signals.failed.emit(self.item_id, error_text)

    @staticmethod
    def _cleanup_reserved(reserved_path: Optional[Path]) -> None:
        if reserved_path is not None and reserved_path.exists():
            try:
                reserved_path.unlink()
            except OSError:
                pass
            img_dir = reserved_path.parent / f"{_safe_folder_stem(reserved_path.stem)}_imagenes"
            if img_dir.exists():
                shutil.rmtree(img_dir, ignore_errors=True)
