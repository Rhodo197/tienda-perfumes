"""Usuario {abstract} con Cliente y Administrador {complete, disjoint} (D31).
En la base se persiste con herencia en una sola tabla: la columna `rol` es el discriminador."""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from werkzeug.security import check_password_hash


@dataclass
class Usuario(ABC):
    idUsuario: object
    nombre: str
    correo: str
    hashContrasena: str
    fechaAlta: datetime | None = None

    @property
    @abstractmethod
    def rol(self) -> str: ...

    def verificarContrasena(self, clave: str) -> bool:
        return check_password_hash(self.hashContrasena, clave)

    def esAdministrador(self) -> bool:
        return False

    @staticmethod
    def desdeRol(rol: str, **datos) -> "Usuario":
        """Fábrica: crea la subclase concreta que corresponde al discriminador."""
        clases = {"CLIENTE": Cliente, "ADMINISTRADOR": Administrador}
        if rol not in clases:
            raise ValueError(f"Rol desconocido: {rol}")
        return clases[rol](**datos)


@dataclass
class Cliente(Usuario):
    @property
    def rol(self) -> str:
        return "CLIENTE"


@dataclass
class Administrador(Usuario):
    @property
    def rol(self) -> str:
        return "ADMINISTRADOR"

    def esAdministrador(self) -> bool:
        return True
