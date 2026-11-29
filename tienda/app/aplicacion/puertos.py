"""Contratos de aplicación (D20, D25, D26). Infraestructura los implementa."""
from abc import ABC, abstractmethod
from dataclasses import dataclass


class UnidadDeTrabajo(ABC):
    """Unit of Work: delimita la transacción y da acceso a los repositorios. No contiene reglas de negocio."""
    productos = pedidos = movimientos = carritos = solicitudes = envios = usuarios = None

    @abstractmethod
    def iniciar(self): ...
    @abstractmethod
    def commit(self): ...
    @abstractmethod
    def rollback(self): ...

    def __enter__(self):
        self.iniciar(); return self

    def __exit__(self, tipo, *_):
        self.rollback()  # si no hubo commit explícito, se descarta todo
        return False


@dataclass
class ResultadoEnvio:
    estado: str  # ACEPTADO | RECHAZADO | SIN_RESPUESTA
    idEnvioExterno: str | None = None
    numeroSeguimiento: str | None = None
    motivo: str | None = None


class PuertoLogistica(ABC):
    @abstractmethod
    def crearEnvio(self, datos: dict, importe, referencia: str) -> ResultadoEnvio: ...
