"""Producto (D16): entidad inmutable; cada operación devuelve una instancia nueva con la misma identidad."""
from dataclasses import dataclass, replace
from decimal import Decimal
from uuid import UUID
from .errores import ReglaProducto


def _entero_positivo(v, nombre):
    if isinstance(v, bool) or not isinstance(v, int) or v <= 0:
        raise ReglaProducto(f"{nombre} debe ser un entero positivo")


@dataclass(frozen=True, slots=True)
class Producto:
    idProducto: UUID
    marca: str
    nombre: str
    concentracion: str
    volumenMl: int
    descripcion: str
    imagenUrl: str
    precio: Decimal
    stock: int = 0
    activo: bool = True

    def __post_init__(self):
        if not self.marca.strip() or not self.nombre.strip():
            raise ReglaProducto("Marca y nombre son obligatorios")
        _entero_positivo(self.volumenMl, "El volumen")
        if not isinstance(self.precio, Decimal) or not self.precio.is_finite() or self.precio <= 0:
            raise ReglaProducto("El precio debe ser un importe positivo")
        if isinstance(self.stock, bool) or not isinstance(self.stock, int) or self.stock < 0:
            raise ReglaProducto("El stock no puede ser negativo")

    @property
    def descripcionCorta(self) -> str:
        return f"{self.marca} {self.nombre} {self.concentracion} {self.volumenMl} ml"

    def verificarDisponibilidad(self, cantidad: int) -> bool:
        _entero_positivo(cantidad, "La cantidad")
        return self.activo and self.stock >= cantidad

    def descontar(self, cantidad: int) -> "Producto":
        if not self.activo:
            raise ReglaProducto(f"{self.descripcionCorta} no está disponible")
        if not self.verificarDisponibilidad(cantidad):
            raise ReglaProducto(f"Stock insuficiente de {self.descripcionCorta} (quedan {self.stock})")
        return replace(self, stock=self.stock - cantidad)

    def reponer(self, cantidad: int) -> "Producto":
        _entero_positivo(cantidad, "La cantidad")
        return replace(self, stock=self.stock + cantidad)

    def ajustarStock(self, variacion: int) -> "Producto":
        if isinstance(variacion, bool) or not isinstance(variacion, int) or variacion == 0:
            raise ReglaProducto("La variación debe ser un entero distinto de cero")
        if self.stock + variacion < 0:
            raise ReglaProducto("El ajuste dejaría stock negativo")
        return replace(self, stock=self.stock + variacion)

    def desactivar(self) -> "Producto":
        return replace(self, activo=False)

    def actualizarDatos(self, marca: str, nombre: str, concentracion: str, volumenMl: int,
                        descripcion: str, imagenUrl: str, precio: Decimal) -> "Producto":
        return replace(self, marca=marca, nombre=nombre, concentracion=concentracion, volumenMl=volumenMl,
                       descripcion=descripcion, imagenUrl=imagenUrl, precio=precio)
