"""Pedido, DetallePedido y DatosEntrega (D02, D10, D21)."""
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from uuid import UUID, uuid4
from .errores import ReglaPedido

CONFIRMADO, EN_PREPARACION, PREPARADO, ENVIADO, ENTREGADO, CANCELADO = (
    "CONFIRMADO", "EN_PREPARACION", "PREPARADO", "ENVIADO", "ENTREGADO", "CANCELADO")
CANCELABLES = (CONFIRMADO, EN_PREPARACION, PREPARADO)  # estado compuesto EnTienda


@dataclass(frozen=True)
class DatosEntrega:
    destinatario: str
    telefono: str
    calle: str
    numero: str
    localidad: str
    provincia: str
    codigoPostal: str

    def faltantes(self):
        return [k for k, v in self.__dict__.items() if not str(v).strip()]


@dataclass(frozen=True)
class DetallePedido:
    idProducto: UUID
    cantidad: int
    precioUnitario: Decimal
    descripcionProducto: str

    def calcularSubtotal(self) -> Decimal:
        return self.cantidad * self.precioUnitario


@dataclass
class Pedido:
    idCliente: UUID
    detalles: list
    datosEntrega: DatosEntrega
    costoEnvio: Decimal
    referenciaCompra: str
    idPedido: UUID = field(default_factory=uuid4)
    estado: str = CONFIRMADO
    fecha: datetime = None
    numero: int = None
    total: Decimal = None
    modalidadPago: str = "PAGO_AL_RECIBIR"
    cambios: list = field(default_factory=list)  # transiciones pendientes de auditar

    def __post_init__(self):
        if not self.detalles:
            raise ReglaPedido("El pedido debe tener al menos un detalle")
        if self.total is None:
            self.total = self.calcularTotal()

    def calcularTotal(self) -> Decimal:
        return sum((d.calcularSubtotal() for d in self.detalles), Decimal("0")) + self.costoEnvio

    def _pasar(self, desde, hacia, motivo=None):
        if self.estado not in desde:
            raise ReglaPedido(f"No se puede pasar de {self.estado} a {hacia}")
        self.cambios.append((self.estado, hacia, motivo))
        self.estado = hacia

    def iniciarPreparacion(self): self._pasar((CONFIRMADO,), EN_PREPARACION)
    def terminarPreparacion(self): self._pasar((EN_PREPARACION,), PREPARADO)
    def registrarDespacho(self): self._pasar((PREPARADO,), ENVIADO)
    def registrarEntrega(self): self._pasar((ENVIADO,), ENTREGADO)

    def cancelar(self, motivo: str, solicitud_estado: str | None):
        if self.estado == CANCELADO:
            raise ReglaPedido("El pedido ya estaba cancelado")
        if solicitud_estado in ("PENDIENTE", "ACEPTADA"):
            raise ReglaPedido("No se puede cancelar: hay una solicitud de envío pendiente o aceptada")
        if not motivo.strip():
            raise ReglaPedido("Indicá el motivo de la cancelación")
        self._pasar(CANCELABLES, CANCELADO, motivo)
