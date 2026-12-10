from fastapi import APIRouter, Request, Form
from app.core.templates import templates
from app.services.paciente_service import (
    ErrorConsultaIHCE,
    PacienteNoEncontrado,
    servicio)
from app.core.config import settings

router = APIRouter(prefix="/pacientes", tags=["pacientes"])

@router.get("")
def formulario(request: Request):
    return templates.TemplateResponse(request, "pages/pacientes.html")

@router.post("/buscar")
def buscar(
    request: Request,
    tipo_documento:str = Form(...),
    numero_documento:str = Form(...),
):
    try:
        paciente = servicio.buscar_exacto(
            tipo_documento=tipo_documento,
            numero_documento=numero_documento,
            usuario_humano=settings.USUARIO_HUMANO,
        )
    except PacienteNoEncontrado:
        return templates.TemplateResponse(request, "pages/pacientes.html", {
            "aviso": "No se encontraron pacientes con ese documento.",
            "tipo_aviso": "warning",
            "tipo_documento": tipo_documento,
            "numero_documento": numero_documento,
        })
    except ErrorConsultaIHCE as e:
        print("Error consultando el mecanismo IHCE", e)
        return templates.TemplateResponse(request, "pages/pacientes.html", {
            "aviso": "No pudimos consultar el mecanismo en este momento. Intenta de nuevo en unos minutos.",
            "tipo_aviso": "error",
            "tipo_documento": tipo_documento,
            "numero_documento": numero_documento,
        })

    return templates.TemplateResponse(request, "pages/pacientes.html", {
        "paciente": paciente,
        "tipo_documento": tipo_documento,
        "numero_documento": numero_documento,
    })