"""SolicitudEnvio, Envio y EventoEnvio (D03, D11)."""
from dataclasses import dataclass
from .errores import ReglaPedido

ORDEN = ["SOLICITADO", "DESPACHADO", "EN_CAMINO", "ENTREGADO"]


@dataclass
class SolicitudEnvio:
    idPedido: object
    referenciaSolicitud: str
    estado: str = "PENDIENTE"
    ultimoError: str | None = None

    def registrarAceptacion(self, idExterno: str, seguimiento: str) -> "Envio":
        if self.estado != "PENDIENTE":
            raise ReglaPedido("La solicitud no está pendiente")
        self.estado = "ACEPTADA"; self.ultimoError = None
        return Envio(idExterno, self.idPedido, seguimiento, "SOLICITADO")

    def registrarRechazo(self, motivo: str):
        if self.estado != "PENDIENTE":
            raise ReglaPedido("La solicitud no está pendiente")
        self.estado = "RECHAZADA"; self.ultimoError = motivo


@dataclass
class Envio:
    idEnvioExterno: str
    idPedido: object
    numeroSeguimiento: str
    estado: str

    def aplicarEvento(self, estadoInformado: str) -> str:
        """Devuelve el resultado del evento: APLICADO o REQUIERE_REVISION (transición interna)."""
        if estadoInformado not in ORDEN or ORDEN.index(estadoInformado) != ORDEN.index(self.estado) + 1:
            return "REQUIERE_REVISION"
        self.estado = estadoInformado
        return "APLICADO"
