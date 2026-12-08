# Markdown-All

Aplicación de escritorio hecha en **PySide6** para convertir múltiples archivos a **Markdown (`.md`)** combinando **PyMuPDF4LLM + PyMuPDF Layout** (para PDFs con máxima fidelidad de títulos, tablas, listas e imágenes) y **[Microsoft MarkItDown](https://github.com/microsoft/markitdown)** (para el resto de formatos).

## Características

- **Conversión PDF de alta fidelidad**: preserva encabezados (`#`, `##`, `###`), negritas, cursivas, listas, tablas Markdown reales y columnas, con opción de extraer las imágenes en una carpeta junto al `.md`, incrustarlas dentro del `.md` o exportar solo texto y tablas.
- **Selección múltiple**: elige varios archivos a la vez, agrega carpetas completas o arrastra y suelta directamente en la ventana.
- **Carpeta de destino configurable**: selecciona dónde guardar los archivos `.md` generados y decide si sobrescribir o numerar duplicados automáticamente.
- **Barra de progreso individual por archivo**: cada archivo muestra su estado y su propia barra de progreso en tiempo real, además de un progreso general.
- **Vista previa integrada**: inspecciona el Markdown renderizado (con tablas e imágenes) y su código fuente directamente desde la app, o ábrelo en tu visor favorito.
- **Logo MD propio**: aplicado en el ejecutable `.exe`, la barra de tareas, la ventana y el encabezado de la aplicación.

## Formatos soportados

PDF (con motor de layout de alta fidelidad), Word (`.docx`), PowerPoint (`.pptx`), Excel (`.xlsx`, `.xls`), HTML, CSV, JSON, XML, ZIP, EPUB, imágenes, audio y más.

## Instalación y ejecución

```powershell
# Crear entorno virtual (Python 3.10–3.14 recomendado)
py -3.14 -m venv .venv

# Instalar dependencias
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# Ejecutar la aplicación
.\.venv\Scripts\python.exe main.py
```

## Generar ejecutable portable (`.exe`)

Para compilar un único archivo `dist\Markdown-All.exe` con logo MD listo para compartir (sin requerir Python instalado en el equipo destino):

```powershell
powershell -ExecutionPolicy Bypass -File .\build_exe.ps1
```
