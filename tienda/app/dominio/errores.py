class ReglaNegocio(Exception):
    """Violación de una regla del dominio (se informa al usuario)."""

class ReglaProducto(ReglaNegocio, ValueError):
    pass

class ReglaPedido(ReglaNegocio):
    pass

class PrecioModificado(ReglaNegocio):
    def __init__(self, productos):
        super().__init__("Cambió el precio de: " + ", ".join(productos) + ". Revisá el resumen actualizado.")
        self.productos = productos

class SinStock(ReglaNegocio):
    pass
