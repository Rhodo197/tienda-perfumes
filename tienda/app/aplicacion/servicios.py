"""Servicios de aplicación («control»): coordinan los casos de uso y deciden commit o rollback."""
import os, uuid
from decimal import Decimal
from werkzeug.security import generate_password_hash, check_password_hash
from ..dominio.errores import ReglaNegocio, PrecioModificado, ReglaPedido
from ..dominio.producto import Producto
from ..dominio.pedido import Pedido, DetallePedido, DatosEntrega
from ..dominio.envio import SolicitudEnvio

COSTO_ENVIO = Decimal(os.environ.get("COSTO_ENVIO", "6000"))


class ServicioAuth:
    def __init__(self, uow): self.uow = uow

    def registrar(self, nombre, correo, clave):
        if len(clave) < 8: raise ReglaNegocio("La contraseña debe tener al menos 8 caracteres")
        if "@" not in correo or not nombre.strip(): raise ReglaNegocio("Completá nombre y un correo válido")
        with self.uow as u:
            if u.usuarios.porCorreo(correo): raise ReglaNegocio("Ese correo ya está registrado")
            usr = u.usuarios.crear(nombre.strip(), correo.strip().lower(), generate_password_hash(clave))
            u.commit(); return usr

    def autenticar(self, correo, clave):
        with self.uow as u:
            usr = u.usuarios.porCorreo(correo.strip())
        if not usr or not check_password_hash(usr["hash_contrasena"], clave):
            raise ReglaNegocio("Correo o contraseña incorrectos")
        return usr


class ServicioCatalogo:
    def __init__(self, uow): self.uow = uow

    def listar(self, texto="", solo_activos=True):
        with self.uow as u: return u.productos.listar(texto, solo_activos)

    def obtener(self, id_):
        with self.uow as u: return u.productos.obtener(id_)

    def guardarProducto(self, id_, datos, id_admin):
        with self.uow as u:
            if id_:
                p = u.productos.cargarBloqueado(id_)
                p = p.actualizarDatos(**datos)
            else:
                p = Producto(uuid.uuid4(), **datos)
            u.productos.guardar(p); u.commit(); return p

    def desactivar(self, id_):
        with self.uow as u:
            p = u.productos.cargarBloqueado(id_); u.productos.guardar(p.desactivar()); u.commit()

    def ajustarStock(self, id_, variacion, motivo, id_admin):
        if not motivo.strip(): raise ReglaNegocio("Indicá el motivo del ajuste")
        with self.uow as u:
            p = u.productos.cargarBloqueado(id_).ajustarStock(variacion)
            u.productos.guardar(p); u.movimientos.agregar(p.idProducto, "AJUSTE", variacion, motivo, id_admin=id_admin)
            u.commit(); return p

    def movimientos(self, id_):
        with self.uow as u: return u.movimientos.listar(id_)


class ServicioCarrito:
    def __init__(self, uow): self.uow = uow

    def ver(self, cliente):
        with self.uow as u:
            items = u.carritos.items(cliente)
        sub = sum((i["precio"] * i["cantidad"] for i in items), Decimal(0))
        return items, sub

    def agregar(self, cliente, id_producto, cantidad=1):
        with self.uow as u:
            p = u.productos.obtener(id_producto)
            nueva = u.carritos.cantidad(cliente, id_producto) + cantidad
            if not p or not p.verificarDisponibilidad(nueva):
                raise ReglaNegocio(f"No hay stock suficiente (disponible: {p.stock if p else 0})")
            u.carritos.fijar(cliente, id_producto, nueva); u.commit()

    def fijar(self, cliente, id_producto, cantidad):
        with self.uow as u:
            p = u.productos.obtener(id_producto)
            if cantidad > 0 and not p.verificarDisponibilidad(cantidad):
                raise ReglaNegocio(f"Solo hay {p.stock} unidades de {p.descripcionCorta}")
            u.carritos.fijar(cliente, id_producto, cantidad); u.commit()

    def contar(self, cliente):
        with self.uow as u: return u.carritos.contar(cliente)


class ServicioCompras:
    """CU05 (D05, D22, D23)."""
    def __init__(self, uow): self.uow = uow

    def confirmarCompra(self, cliente, datos: DatosEntrega, referencia: str, precios_resumen: dict):
        if datos.faltantes(): raise ReglaNegocio("Completá todos los datos de entrega")
        u = self.uow; u.iniciar()
        try:
            previo = u.pedidos.buscarPorReferencia(cliente, referencia)
            if previo:                       # alt [pedidoPrevio existe]
                u.rollback(); return previo
            items = u.carritos.items(cliente)
            if not items: raise ReglaNegocio("El carrito está vacío")
            detalles, modificados = [], []
            for it in items:                 # D22 loop
                p = u.productos.cargarBloqueado(it["id_producto"])
                if str(p.precio) != precios_resumen.get(str(p.idProducto)):
                    modificados.append(p.descripcionCorta); continue
                actualizado = p.descontar(it["cantidad"])
                u.productos.guardar(actualizado)
                detalles.append(DetallePedido(p.idProducto, it["cantidad"], p.precio, p.descripcionCorta))
            if modificados: raise PrecioModificado(modificados)
            pedido = Pedido(cliente, detalles, datos, COSTO_ENVIO, referencia)   # D23
            u.pedidos.guardar(pedido, nuevo=True)
            for d in detalles:
                u.movimientos.agregar(d.idProducto, "VENTA", -d.cantidad, "Venta", id_pedido=pedido.idPedido)
            u.carritos.vaciar(cliente)
            u.commit(); return pedido
        except Exception:
            u.rollback(); raise


class ServicioPedidos:
    def __init__(self, uow): self.uow = uow

    def listar(self, cliente=None, estado=None):
        with self.uow as u: return u.pedidos.listar(cliente, estado)

    def detalle(self, id_, cliente=None):
        with self.uow as u:
            p = u.pedidos.obtener(id_)
            if not p or (cliente and p.idCliente != cliente): raise ReglaNegocio("Pedido inexistente")
            env = u.envios.obtenerPorPedido(id_)
            return {"pedido": p, "solicitud": u.solicitudes.obtener(id_), "envio": env,
                    "eventos": u.envios.eventos(env["id_envio_externo"]) if env else [], "historial": u.pedidos.historial(id_)}

    def avanzar(self, id_, accion, admin):
        with self.uow as u:
            p = u.pedidos.cargarBloqueado(id_)
            {"iniciar": p.iniciarPreparacion, "terminar": p.terminarPreparacion}[accion]()
            u.pedidos.guardar(p, "ADMINISTRADOR", admin); u.commit()

    def cancelar(self, id_, motivo, admin):
        """CU09 cancelación (D06)."""
        with self.uow as u:
            p = u.pedidos.cargarBloqueado(id_)
            s = u.solicitudes.cargarBloqueadaPorPedido(id_)
            p.cancelar(motivo, s.estado if s else None)
            for d in p.detalles:   # reintegrar stock
                prod = u.productos.cargarBloqueado(d.idProducto)
                u.productos.guardar(prod.reponer(d.cantidad))
                u.movimientos.agregar(d.idProducto, "CANCELACION", d.cantidad, motivo, id_pedido=p.idPedido, id_admin=admin)
            u.pedidos.guardar(p, "ADMINISTRADOR", admin); u.commit()


class ServicioLogistica:
    """CU10 (D07, D24) y CU11 (D08)."""
    def __init__(self, uow_factory, puerto):
        self.nuevaUow = uow_factory; self.puerto = puerto

    def solicitarEnvio(self, id_pedido, admin):
        u = self.nuevaUow(); u.iniciar()
        try:
            p = u.pedidos.cargarBloqueado(id_pedido)
            s = u.solicitudes.cargarBloqueadaPorPedido(id_pedido)
            if s and s.estado == "ACEPTADA": raise ReglaNegocio("El envío ya fue aceptado")
            if p.estado != "PREPARADO": raise ReglaNegocio("El pedido debe estar PREPARADO")
            if p.datosEntrega.faltantes(): raise ReglaNegocio("Faltan datos de entrega")
            if not s or s.estado == "RECHAZADA":
                s = SolicitudEnvio(id_pedido, f"SOL-{p.numero}-{uuid.uuid4().hex[:6]}")
            u.solicitudes.guardar(s); u.commit()          # PENDIENTE con referencia estable
        except Exception:
            u.rollback(); raise
        de = p.datosEntrega
        r = self.puerto.crearEnvio({"destinatario": de.destinatario, "telefono": de.telefono, "calle": de.calle, "numero": de.numero,
                                    "localidad": de.localidad, "provincia": de.provincia, "codigo_postal": de.codigoPostal},
                                   p.total, s.referenciaSolicitud)
        if r.estado == "SIN_RESPUESTA": return "Sin respuesta de logística: la solicitud queda PENDIENTE"
        u = self.nuevaUow(); u.iniciar()
        try:
            s = u.solicitudes.cargarBloqueadaPorPedido(id_pedido)
            if r.estado == "ACEPTADO":
                e = s.registrarAceptacion(r.idEnvioExterno, r.numeroSeguimiento)
                u.solicitudes.guardarAceptacion(s, e); u.commit()
                return f"Envío aceptado. Seguimiento {r.numeroSeguimiento}"
            s.registrarRechazo(r.motivo); u.solicitudes.guardar(s); u.commit()
            return f"Logística rechazó la solicitud: {r.motivo}"
        except Exception:
            u.rollback(); raise

    def procesarEvento(self, ev: dict):
        u = self.nuevaUow(); u.iniciar()
        try:
            e = u.envios.cargarBloqueado(ev["idEnvio"])
            if not e: u.rollback(); return 404, "Envío desconocido"
            if u.envios.eventoExiste(e.idEnvioExterno, ev["idEvento"]): u.rollback(); return 200, "Ya aplicado"
            if ev.get("tipo") == "INCIDENCIA":
                u.envios.registrarEvento(e.idEnvioExterno, ev, "INCIDENCIA", "REGISTRADO"); u.commit(); return 200, "Registrado"
            resultado = e.aplicarEvento(ev.get("estado"))
            if resultado == "APLICADO":
                if e.estado in ("DESPACHADO", "ENTREGADO"):
                    p = u.pedidos.cargarBloqueado(e.idPedido)
                    p.registrarDespacho() if e.estado == "DESPACHADO" else p.registrarEntrega()
                    u.pedidos.guardar(p, "LOGISTICA")
                u.envios.guardar(e)
            u.envios.registrarEvento(e.idEnvioExterno, ev, "CAMBIO_ESTADO", resultado); u.commit()
            return 200, resultado
        except Exception:
            u.rollback(); raise
