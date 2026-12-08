from __future__ import annotations

import ctypes
import sys

from PySide6.QtWidgets import QApplication

from app.main_window import MainWindow
from app.resources import load_app_icon, load_logo_pixmap


def _configure_windows_app_id() -> None:
    if sys.platform == "win32":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("MarkdownAll.App.1")
        except Exception:
            pass


def _close_splash() -> None:
    try:
        import pyi_splash  # type: ignore[import-not-found]

        pyi_splash.close()
    except Exception:
        pass


def _run_selftest(report_path: str) -> int:
    """Prueba interna para validar el ejecutable empaquetado (PySide6 + PyMuPDF4LLM + MarkItDown)."""
    import tempfile
    from pathlib import Path
    import pymupdf
    from openpyxl import Workbook
    from PIL import Image
    from PySide6.QtCore import QTimer

    _close_splash()
    app = QApplication([])
    app.setWindowIcon(load_app_icon())
    win = MainWindow()
    logo_ok = not load_logo_pixmap(46).isNull()

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        out_dir = tmp_dir / "carpeta salida (1)"

        # 1. Archivo HTML (ruta MarkItDown)
        src_html = tmp_dir / "prueba.html"
        src_html.write_text("<h1>Test EXE</h1><p>Contenido convertido.</p>", encoding="utf-8")

        # 2. Archivo Excel .xlsx (ruta MarkItDown + pandas/openpyxl)
        src_xlsx = tmp_dir / "ventas.xlsx"
        wb = Workbook()
        ws = wb.active
        ws.title = "Resumen"
        ws.append(["Producto", "Total"])
        ws.append(["Licencia", 15])
        wb.save(src_xlsx)

        # 3. Archivo PDF con título, negritas, tabla e imagen (ruta PyMuPDF4LLM + Layout)
        img_path = tmp_dir / "muestra.png"
        Image.new("RGB", (140, 70), color=(79, 70, 229)).save(img_path)

        src_pdf = tmp_dir / "reporte prueba (v1).pdf"
        doc = pymupdf.open()
        page = doc.new_page()
        page.insert_htmlbox(
            pymupdf.Rect(50, 50, 540, 420),
            """
            <style>
              table { width: 100%; border-collapse: collapse; margin-top: 12px; }
              th, td { border: 1px solid #333; padding: 6px; text-align: left; }
            </style>
            <h1>Informe Trimestral</h1>
            <h2>Detalle</h2>
            <p>Texto con <b>negrita</b> y lista:</p>
            <ul><li>Elemento uno</li><li>Elemento dos</li></ul>
            <table>
              <tr><th>Producto</th><th>Unidades</th><th>Ingresos</th></tr>
              <tr><td>Plan Básico</td><td>120</td><td>1200</td></tr>
              <tr><td>Plan Pro</td><td>85</td><td>4250</td></tr>
            </table>
            """,
        )
        page.insert_image(pymupdf.Rect(50, 440, 220, 520), filename=str(img_path))
        doc.save(src_pdf)
        doc.close()

        win.add_files([src_html, src_xlsx, src_pdf])
        win.output_dir_input.setText(str(out_dir))
        win._start_conversion()

        timer = QTimer()
        timer.timeout.connect(lambda: app.quit() if not win.is_converting else None)
        timer.start(100)
        QTimer.singleShot(45000, app.quit)
        app.exec()

        html_md = out_dir / "prueba.md"
        xlsx_md = out_dir / "ventas.md"
        pdf_md = out_dir / "reporte prueba (v1).md"
        pdf_text = pdf_md.read_text(encoding="utf-8") if pdf_md.exists() else ""
        has_heading = "#" in pdf_text
        has_table = "|---" in pdf_text or "| ---" in pdf_text
        has_rel_img = "reporte_prueba_v1_imagenes/" in pdf_text
        img_dir = out_dir / "reporte_prueba_v1_imagenes"
        has_img_file = img_dir.exists() and any(img_dir.iterdir())

        ok = (
            not win.is_converting
            and win.succeeded_tasks == 3
            and html_md.exists()
            and xlsx_md.exists()
            and pdf_md.exists()
            and has_heading
            and has_table
            and has_rel_img
            and has_img_file
            and logo_ok
        )
        Path(report_path).write_text(
            f"OK={ok}\n"
            f"LOGO_OK={logo_ok}\n"
            f"SUMMARY={win.summary_label.text()}\n"
            f"XLSX_OK={xlsx_md.exists()}\n"
            f"HAS_HEADING={has_heading}\n"
            f"HAS_TABLE={has_table}\n"
            f"HAS_REL_IMG={has_rel_img}\n"
            f"HAS_IMG_FILE={has_img_file}\n",
            encoding="utf-8",
        )
        return 0 if ok else 1


def _run_bench_start(report_path: str) -> int:
    """Mide el tiempo de arranque hasta que la ventana principal está lista."""
    from pathlib import Path
    from PySide6.QtCore import QTimer

    app = QApplication([])
    app.setStyle("Fusion")
    icon = load_app_icon()
    if not icon.isNull():
        app.setWindowIcon(icon)

    window = MainWindow()
    window.show()
    _close_splash()
    QTimer.singleShot(0, app.quit)
    app.exec()
    Path(report_path).write_text("STARTED=True\n", encoding="utf-8")
    return 0


def main() -> int:
    _configure_windows_app_id()
    if len(sys.argv) == 3 and sys.argv[1] == "--selftest":
        return _run_selftest(sys.argv[2])
    if len(sys.argv) == 3 and sys.argv[1] == "--bench-start":
        return _run_bench_start(sys.argv[2])

    app = QApplication(sys.argv)
    app.setApplicationName("Markdown-All")
    app.setStyle("Fusion")
    icon = load_app_icon()
    if not icon.isNull():
        app.setWindowIcon(icon)

    window = MainWindow()
    window.show()
    _close_splash()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
