"""Contratos de las herramientas: qué recibe cada una y cómo se le describe al modelo."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal

from pydantic import BaseModel, Field

from contracts.structured_output import sanitize_schema
from tools.proveedores import consultar_proveedor
from tools.tickets import (
    actualizar_estado,
    buscar_ticket,
    crear_ticket,
    listar_tickets_por_proveedor,
)

ErrorTipo = Literal["validacion", "negocio", "transitorio", "permanente", "permiso", "limite"]
EstadoTicket = Literal["abierto", "en revisión", "esperando proveedor", "resuelto"]
Prioridad = Literal["baja", "media", "alta"]
TipoDoc = Literal["contrato", "faq", "politica", "runbook"]


def tool_error(
    tipo: ErrorTipo, mensaje: str, *, reintentable: bool = False, sugerencia: str | None = None
) -> dict:
    """Error de herramienta con forma fija, para que el modelo sepa qué hacer después.

    `reintentable` dice si repetir la misma llamada podría funcionar; `sugerencia`, qué
    probar en su lugar.
    """
    return {
        "error": {
            "tipo": tipo,
            "mensaje": mensaje,
            "reintentable": reintentable,
            "sugerencia": sugerencia,
        }
    }


@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    args_model: type[BaseModel]
    handler: Callable[..., dict]
    needs_request_id: bool = False

    def to_openai(self) -> dict:
        """Definición de la herramienta en el formato `tools` de la API compatible con OpenAI.

        `parameters` sale del modelo Pydantic, sin `pattern`, `maxLength`, etc. (ver
        `sanitize_schema`): esas reglas se validan localmente en `execute_tool`.
        """
        parameters = sanitize_schema(self.args_model.model_json_schema(), strict=False)
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": parameters,
            },
        }


class BuscarTicketArgs(BaseModel):
    ticket_id: str = Field(pattern=r"^T-\d{4}$")


class ActualizarEstadoArgs(BaseModel):
    ticket_id: str = Field(pattern=r"^T-\d{4}$")
    estado: EstadoTicket


class ConsultarProveedorArgs(BaseModel):
    nombre: str = Field(
        min_length=2, description="Nombre del proveedor, tal como aparece en el ticket"
    )


class ListarTicketsPorProveedorArgs(BaseModel):
    nombre: str = Field(min_length=2, description="Nombre del proveedor, por ejemplo PagosRed")


class CrearTicketArgs(BaseModel):
    asunto: str = Field(
        min_length=5, max_length=120, description="Asunto del ticket, por ejemplo 'Falla en Pagos'"
    )
    descripcion: str = Field(
        min_length=10, description="Descripción a más detalle del problema reportado"
    )
    prioridad: Prioridad


class BuscarDocumentosArgs(BaseModel):
    consulta: str = Field(
        min_length=3,
        description=(
            "Qué buscar, con las palabras del documento: IDs de ticket, proveedores, "
            "cláusulas, nombres de guardias"
        ),
    )
    tipo: TipoDoc | None = Field(
        default=None,
        description="Solo si la pregunta pide un tipo de documento, "
        "por ejemplo 'según su contrato'. ",
    )
    proveedor: str | None = Field(
        default=None,
        description="Solo para contratos de un proveedor. "
        "Son los proveedores con los que trabajamos: NubeHost, PagosRed "
        "y Transportes Sierra. ",
    )


class ConsultarMemoriaArgs(BaseModel):
    consulta: str = Field(
        min_length=3,
        description=(
            "Qué recordar, con las palabras del usuario: un ticket, un acuerdo, una preferencia"
        ),
    )


class GuardarRecuerdoArgs(BaseModel):
    texto: str = Field(
        min_length=5,
        max_length=200,
        description="Una oración en tercera persona: «Cubre la guardia N2 los jueves.»",
    )
    tipo: Literal["semantico", "episodico", "procedimental"] = Field(
        description=(
            "semantico: un hecho del usuario o su trabajo; episodico: algo que hizo o dejó "
            "pendiente; procedimental: cómo quiere que respondas"
        )
    )


class ConsultarGrafoArgs(BaseModel):
    entidad: str = Field(
        min_length=2,
        description=(
            "La entidad por la que preguntas: un ID de ticket (T-1043), un proveedor "
            "(NubeHost), un equipo (Finanzas), una guardia (N2) o un servicio"
        ),
    )
    hasta: str | None = Field(
        default=None,
        description=(
            "Otra entidad: úsalo cuando la pregunta sea qué conecta a dos cosas, ejemplo: "
            "qué tiene que ver la N3 con el T-1009."
        ),
    )


BUSCAR_TICKET = ToolSpec(
    name="buscar_ticket",
    description=(
        "Obtiene estado e historial de un ticket por su ID. "
        "Úsala solo si el usuario menciona un ID."
    ),
    args_model=BuscarTicketArgs,
    handler=buscar_ticket,
)

CONSULTAR_PROVEEDOR = ToolSpec(
    name="consultar_proveedor",
    description=(
        "Obtiene servicio, SLA en horas, estado y contacto de un proveedor por su nombre. "
        "El nombre puede venir del campo proveedor que regresa buscar_ticket. "
        "Úsalo cuando un usuario pregunta por un proveedor, su SLA o su estado. "
        "No lo utilices para preguntar por tickets, para eso está buscar_ticket. "
        "No lo utilices si no conoces el nombre del proveedor. "
    ),
    args_model=ConsultarProveedorArgs,
    handler=consultar_proveedor,
)

ACTUALIZAR_ESTADO = ToolSpec(
    name="actualizar_estado",
    description=(
        "Fija el estado de un ticket por su ID (abierto, en revisión, esperando proveedor o "
        "resuelto). Fija el valor indicado, no lo alterna: repetir la llamada no cambia nada. "
        "No la uses si el usuario no pidió un cambio de estado explícito."
    ),
    args_model=ActualizarEstadoArgs,
    handler=actualizar_estado,
)

LISTAR_TICKETS_POR_PROVEEDOR = ToolSpec(
    name="listar_tickets_por_proveedor",
    description=(
        "Obtiene una lista de tickets por proveedor. "
        "Úsala cuando pregunten qué tickets tiene asignados el proveedor que mencionen. "
        "Regresa el 'id', 'asunto', 'estado' y el 'total' encontrado. "
        "Regresa como máximo 10 tickets del proveedor. "
        "No la uses para consultar el detalle de un ticket, usa buscar_ticket. "
        "No la uses para consultar el detalle de un proveedor, usa consultar_proveedor. "
    ),
    args_model=ListarTicketsPorProveedorArgs,
    handler=listar_tickets_por_proveedor,
)

CREAR_TICKET = ToolSpec(
    name="crear_ticket",
    description=(
        "Crea un nuevo ticket con asunto, descripción y prioridad. "
        "Úsalo solo si el usuario pide crear o levantar un ticket. "
        "Si tiene el mismo asunto y descripción no se crea un ticket, "
        "regresa duplicado_evitado = true. "
        "Regresa ID al crear un ticket nuevo. "
    ),
    args_model=CrearTicketArgs,
    needs_request_id=True,
    handler=crear_ticket,
)
