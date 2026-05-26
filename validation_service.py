from datetime import datetime
from typing import Any, Dict, List

from fastapi import FastAPI, HTTPException
from faq_common import DATA_DIR, load_json, save_json
from faq_models import ValidationRequest, ValidationResponse
from fastapi.middleware.cors import CORSMiddleware

import io
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from fastapi.responses import StreamingResponse

# Aplicacion FastAPI del servicio de validacion humana.
app = FastAPI(title="Everwod FAQ Validation Service")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Archivos que contienen las sugerencias generadas y sus revisiones.
SUGGESTIONS_PATH = DATA_DIR / "faq_suggestions.json"
VALIDATIONS_PATH = DATA_DIR / "faq_validations.json"


def load_suggestions() -> List[Dict[str, Any]]:
    """Carga las sugerencias disponibles para revision humana."""
    if not SUGGESTIONS_PATH.exists():
        raise FileNotFoundError("No FAQ suggestions available. Ejecute el servicio de sugerencias primero.")
    return load_json(SUGGESTIONS_PATH).get("suggestions", [])


def load_validations() -> List[Dict[str, Any]]:
    """Carga validaciones guardadas; devuelve lista vacia si aun no hay archivo."""
    if VALIDATIONS_PATH.exists():
        return load_json(VALIDATIONS_PATH)
    return []


def save_validations(validations: List[Dict[str, Any]]) -> None:
    """Persiste todas las validaciones en un archivo JSON."""
    save_json(validations, VALIDATIONS_PATH)


@app.get("/health")
def health() -> dict:
    """Endpoint simple para confirmar que el servicio esta activo."""
    return {"status": "ok", "service": "validation"}


@app.get("/suggestions")
def get_suggestions() -> List[Dict[str, Any]]:
    """Devuelve las sugerencias pendientes o disponibles para validar."""
    return load_suggestions()


@app.get("/validations")
def get_validations() -> List[Dict[str, Any]]:
    """Devuelve el historial de validaciones realizadas."""
    return load_validations()


@app.post("/validate", response_model=ValidationResponse)
def validate(request: ValidationRequest) -> ValidationResponse:
    """Registra la revision de una sugerencia especifica."""
    suggestions = load_suggestions()

    # Verifica que el ID exista para no guardar revisiones huerfanas.
    suggestion_ids = {item["id"] for item in suggestions}
    if request.suggestion_id not in suggestion_ids:
        raise HTTPException(status_code=404, detail="Suggestion ID not found.")

    # Si Postman no envia fecha, se usa la hora actual UTC.
    validations = load_validations()
    reviewed_at = request.reviewed_at or datetime.utcnow()
    entry = {
        "suggestion_id": request.suggestion_id,
        "reviewer": request.reviewer,
        "status": request.status,
        "notes": request.notes,
        "reviewed_at": reviewed_at.isoformat(),
    }
    validations.append(entry)
    save_validations(validations)
    return ValidationResponse(**entry)

import io
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from fastapi.responses import StreamingResponse

@app.get("/export/xlsx")
def export_xlsx() -> StreamingResponse:
    """Exporta las FAQs aprobadas como archivo Excel descargable."""
    validations = load_validations()
    suggestions = load_suggestions()

    suggestions_by_id = {s["id"]: s for s in suggestions}
    approved = [v for v in validations if v["status"] == "approved"]

    if not approved:
        raise HTTPException(status_code=404, detail="No hay FAQs aprobadas para exportar.")

    wb = Workbook()
    ws = wb.active
    ws.title = "FAQs Aprobadas"

    # Estilos encabezado
    header_font    = Font(bold=True, color="FFFFFF", name="Calibri", size=11)
    header_fill    = PatternFill(start_color="1a3a2a", end_color="1a3a2a", fill_type="solid")
    header_align   = Alignment(horizontal="center", vertical="center", wrap_text=True)
    cell_align     = Alignment(vertical="top", wrap_text=True)

    headers = ["Empresa", "ID Empresa", "Pregunta", "Respuesta sugerida", "Tamaño cluster", "Score (%)", "Revisor", "Fecha revisión"]
    ws.append(headers)

    # Aplicar estilo a encabezados
    for col, _ in enumerate(headers, start=1):
        cell = ws.cell(row=1, column=col)
        cell.font      = header_font
        cell.fill      = header_fill
        cell.alignment = header_align

    # Filas de datos
    row_fill_alt = PatternFill(start_color="f0f7f3", end_color="f0f7f3", fill_type="solid")

    for i, v in enumerate(approved, start=2):
        s = suggestions_by_id.get(v["suggestion_id"], {})
        ws.append([
            s.get("company_name", ""),
            s.get("company_id", ""),
            s.get("question", ""),
            s.get("answer", ""),
            s.get("cluster_size", ""),
            s.get("cluster_score", ""),
            v.get("reviewer", ""),
            v.get("reviewed_at", "")[:10] if v.get("reviewed_at") else "",
        ])
        # Filas alternadas
        if i % 2 == 0:
            for col in range(1, len(headers) + 1):
                ws.cell(row=i, column=col).fill = row_fill_alt
        for col in range(1, len(headers) + 1):
            ws.cell(row=i, column=col).alignment = cell_align

    # Anchos de columna
    col_widths = [22, 12, 40, 55, 16, 12, 16, 18]
    for col, width in enumerate(col_widths, start=1):
        ws.column_dimensions[ws.cell(row=1, column=col).column_letter].width = width

    # Freeze header
    ws.freeze_panes = "A2"

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)

    filename = f"faqs_aprobadas_{datetime.utcnow().strftime('%Y-%m-%d')}.xlsx"

    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )
    
if __name__ == "__main__":
    import uvicorn

    # Levanta el servicio localmente en el puerto 8004.
    uvicorn.run("validation_service:app", host="127.0.0.1", port=8004, log_level="info")
