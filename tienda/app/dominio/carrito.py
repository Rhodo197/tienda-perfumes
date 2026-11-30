"""Carrito compuesto por ItemCarrito (D31): Carrito 1 ◆— 0..* ItemCarrito —▸ 1 Producto."""
from dataclasses import dataclass, field
from decimal import Decimal
from .producto import Producto
from .errores import ReglaNegocio


@dataclass
class ItemCarrito:
    producto: Producto
    cantidad: int

    @property
    def subtotal(self) -> Decimal:
        return self.producto.precio * self.cantidad

    def disponible(self) -> bool:
        return self.producto.activo and self.producto.verificarDisponibilidad(self.cantidad)


@dataclass
class Carrito:
    idCliente: object
    items: list[ItemCarrito] = field(default_factory=list)

    def _item(self, idProducto):
        return next((i for i in self.items if str(i.producto.idProducto) == str(idProducto)), None)

    def cantidadDe(self, idProducto) -> int:
        i = self._item(idProducto)
        return i.cantidad if i else 0

    def agregar(self, producto: Producto, cantidad: int = 1) -> ItemCarrito:
        return self.fijarCantidad(producto, self.cantidadDe(producto.idProducto) + cantidad)

    def fijarCantidad(self, producto: Producto, cantidad: int):
        """Fija la cantidad de un producto; con 0 o menos lo quita. Valida stock."""
        actual = self._item(producto.idProducto)
        if cantidad <= 0:
            if actual: self.items.remove(actual)
            return None
        if not producto.activo or not producto.verificarDisponibilidad(cantidad):
            raise ReglaNegocio(f"No hay stock suficiente de {producto.descripcionCorta} (disponible: {producto.stock})")
        if actual:
            actual.producto, actual.cantidad = producto, cantidad
            return actual
        nuevo = ItemCarrito(producto, cantidad); self.items.append(nuevo)
        return nuevo

    @property
    def subtotal(self) -> Decimal:
        return sum((i.subtotal for i in self.items), Decimal(0))

    @property
    def cantidadTotal(self) -> int:
        return sum(i.cantidad for i in self.items)

    def estaVacio(self) -> bool:
        return not self.items

    def vaciar(self):
        self.items.clear()
