"""Repositorios SQL (D26). Comparten la conexión de la UnidadDeTrabajo y nunca hacen commit."""
from ..dominio.producto import Producto
from ..dominio.pedido import Pedido, DetallePedido, DatosEntrega
from ..dominio.envio import SolicitudEnvio, Envio
from ..dominio.carrito import Carrito, ItemCarrito
from ..dominio.usuario import Usuario


def _producto(f):
    return Producto(f["id_producto"], f["marca"], f["nombre"], f["concentracion"], f["volumen_ml"], f["descripcion"],
                    f["imagen_url"], f["precio"], f["stock"], f["activo"])


class _Repo:
    def __init__(self, conn): self.c = conn
    def q(self, sql, args=()): return self.c.execute(sql, args)


class RepositorioProductosSQL(_Repo):
    def listar(self, texto="", solo_activos=True):
        sql = "select * from producto where (%s or activo)"
        args = [not solo_activos]
        if texto:
            sql += " and (marca ilike %s or nombre ilike %s)"; args += [f"%{texto}%"] * 2
        return [_producto(f) for f in self.q(sql + " order by marca, nombre", args)]

    def obtener(self, id_):
        f = self.q("select * from producto where id_producto=%s", (id_,)).fetchone()
        return _producto(f) if f else None

    def cargarBloqueado(self, id_):
        f = self.q("select * from producto where id_producto=%s for update", (id_,)).fetchone()
        return _producto(f) if f else None

    def guardar(self, p: Producto):
        self.q("""insert into producto (id_producto, marca, nombre, concentracion, volumen_ml, descripcion, imagen_url, precio, stock, activo)
                  values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                  on conflict (id_producto) do update set marca=excluded.marca, nombre=excluded.nombre,
                  concentracion=excluded.concentracion, volumen_ml=excluded.volumen_ml, descripcion=excluded.descripcion,
                  imagen_url=excluded.imagen_url, precio=excluded.precio, stock=excluded.stock, activo=excluded.activo""",
               (p.idProducto, p.marca, p.nombre, p.concentracion, p.volumenMl, p.descripcion, p.imagenUrl, p.precio, p.stock, p.activo))


class RepositorioMovimientosSQL(_Repo):
    def agregar(self, id_producto, tipo, variacion, motivo="", id_pedido=None, id_admin=None):
        self.q("insert into movimiento_stock (id_producto, id_pedido, id_administrador, tipo, variacion, motivo) values (%s,%s,%s,%s,%s,%s)",
               (id_producto, id_pedido, id_admin, tipo, variacion, motivo))

    def listar(self, id_producto):
        return self.q("select * from movimiento_stock where id_producto=%s order by fecha desc limit 20", (id_producto,)).fetchall()


class RepositorioCarritosSQL(_Repo):
    """Reconstruye el agregado Carrito con sus ItemCarrito y lo persiste completo."""
    def _id(self, cliente):
        f = self.q("insert into carrito (id_cliente) values (%s) on conflict (id_cliente) do update set fecha_actualizacion=now() returning id_carrito", (cliente,)).fetchone()
        return f["id_carrito"]

    def cargar(self, cliente) -> Carrito:
        filas = self.q("""select i.cantidad, p.* from carrito c join item_carrito i using (id_carrito)
                          join producto p using (id_producto) where c.id_cliente=%s order by p.marca, p.nombre""", (cliente,)).fetchall()
        return Carrito(cliente, [ItemCarrito(_producto(f), f["cantidad"]) for f in filas])

    def guardar(self, carrito: Carrito):
        cid = self._id(carrito.idCliente)
        self.q("delete from item_carrito where id_carrito=%s", (cid,))
        for i in carrito.items:
            self.q("insert into item_carrito values (%s,%s,%s)", (cid, i.producto.idProducto, i.cantidad))

    def contar(self, cliente):
        f = self.q("select coalesce(sum(i.cantidad),0) n from carrito c join item_carrito i using (id_carrito) where c.id_cliente=%s", (cliente,)).fetchone()
        return f["n"]


class RepositorioPedidosSQL(_Repo):
    def _armar(self, f):
        det = [DetallePedido(d["id_producto"], d["cantidad"], d["precio_unitario"], d["descripcion_producto"])
               for d in self.q("select * from detalle_pedido where id_pedido=%s order by descripcion_producto", (f["id_pedido"],))]
        de = DatosEntrega(f["destinatario"], f["telefono"], f["calle"], f["numero_calle"], f["localidad"], f["provincia"], f["codigo_postal"])
        return Pedido(f["id_cliente"], det, de, f["costo_envio"], f["referencia_compra"], f["id_pedido"], f["estado"],
                      f["fecha"], f["numero"], f["total"], f["modalidad_pago"])

    def buscarPorReferencia(self, cliente, referencia):
        f = self.q("select * from pedido where id_cliente=%s and referencia_compra=%s", (cliente, referencia)).fetchone()
        return self._armar(f) if f else None

    def obtener(self, id_):
        f = self.q("select * from pedido where id_pedido=%s", (id_,)).fetchone()
        return self._armar(f) if f else None

    def cargarBloqueado(self, id_):
        f = self.q("select * from pedido where id_pedido=%s for update", (id_,)).fetchone()
        return self._armar(f) if f else None

    def listar(self, cliente=None, estado=None):
        sql = "select p.*, u.nombre cliente from pedido p join usuario u on u.id_usuario=p.id_cliente where true"; a = []
        if cliente: sql += " and p.id_cliente=%s"; a.append(cliente)
        if estado: sql += " and p.estado=%s"; a.append(estado)
        return self.q(sql + " order by p.fecha desc", a).fetchall()

    def guardar(self, p: Pedido, origen="SISTEMA", id_usuario=None, nuevo=False):
        f = self.q("""insert into pedido (id_pedido, id_cliente, referencia_compra, estado, costo_envio, total, modalidad_pago,
                      destinatario, telefono, calle, numero_calle, localidad, provincia, codigo_postal)
                      values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                      on conflict (id_pedido) do update set estado=excluded.estado returning numero, fecha""",
                   (p.idPedido, p.idCliente, p.referenciaCompra, p.estado, p.costoEnvio, p.total, p.modalidadPago,
                    *[getattr(p.datosEntrega, k) for k in ("destinatario", "telefono", "calle", "numero", "localidad", "provincia", "codigoPostal")])).fetchone()
        p.numero, p.fecha = f["numero"], f["fecha"]
        if nuevo:
            for d in p.detalles:
                self.q("insert into detalle_pedido values (%s,%s,%s,%s,%s) on conflict do nothing",
                       (p.idPedido, d.idProducto, d.cantidad, d.precioUnitario, d.descripcionProducto))
            self.q("insert into historial_estado_pedido (id_pedido, estado_nuevo, origen, id_usuario) values (%s,'CONFIRMADO','CLIENTE',%s)",
                   (p.idPedido, p.idCliente))
        for previo, nuevo, motivo in p.cambios:
            self.q("insert into historial_estado_pedido (id_pedido, estado_previo, estado_nuevo, origen, id_usuario, motivo) values (%s,%s,%s,%s,%s,%s)",
                   (p.idPedido, previo, nuevo, origen, id_usuario, motivo))
        p.cambios.clear()

    def historial(self, id_):
        return self.q("select * from historial_estado_pedido where id_pedido=%s order by fecha", (id_,)).fetchall()


class RepositorioSolicitudesSQL(_Repo):
    def cargarBloqueadaPorPedido(self, id_pedido):
        f = self.q("select * from solicitud_envio where id_pedido=%s for update", (id_pedido,)).fetchone()
        return SolicitudEnvio(f["id_pedido"], f["referencia_solicitud"], f["estado"], f["ultimo_error"]) if f else None

    def obtener(self, id_pedido):
        return self.q("select * from solicitud_envio where id_pedido=%s", (id_pedido,)).fetchone()

    def guardar(self, s: SolicitudEnvio):
        self.q("""insert into solicitud_envio (id_pedido, referencia_solicitud, estado, ultimo_error) values (%s,%s,%s,%s)
                  on conflict (id_pedido) do update set estado=excluded.estado, ultimo_error=excluded.ultimo_error""",
               (s.idPedido, s.referenciaSolicitud, s.estado, s.ultimoError))

    def guardarAceptacion(self, s: SolicitudEnvio, e: Envio):
        self.guardar(s)
        self.q("insert into envio values (%s,%s,%s,%s) on conflict do nothing", (e.idEnvioExterno, e.idPedido, e.numeroSeguimiento, e.estado))


class RepositorioEnviosSQL(_Repo):
    def cargarBloqueado(self, id_envio):
        f = self.q("select * from envio where id_envio_externo=%s for update", (id_envio,)).fetchone()
        return Envio(f["id_envio_externo"], f["id_pedido"], f["numero_seguimiento"], f["estado"]) if f else None

    def obtenerPorPedido(self, id_pedido):
        return self.q("select * from envio where id_pedido=%s", (id_pedido,)).fetchone()

    def eventoExiste(self, id_envio, id_evento):
        return self.q("select 1 from evento_envio where id_envio_externo=%s and id_evento_externo=%s", (id_envio, id_evento)).fetchone() is not None

    def guardar(self, e: Envio):
        self.q("update envio set estado=%s where id_envio_externo=%s", (e.estado, e.idEnvioExterno))

    def registrarEvento(self, id_envio, ev, tipo, resultado):
        self.q("""insert into evento_envio (id_envio_externo, id_evento_externo, fecha_origen, estado_informado, tipo, descripcion, resultado)
                  values (%s,%s,%s,%s,%s,%s,%s)""", (id_envio, ev["idEvento"], ev["fecha"], ev.get("estado"), tipo, ev.get("descripcion", ""), resultado))

    def eventos(self, id_envio):
        return self.q("select * from evento_envio where id_envio_externo=%s order by fecha_recepcion", (id_envio,)).fetchall()


def _usuario(f):
    if not f: return None
    return Usuario.desdeRol(f["rol"], idUsuario=f["id_usuario"], nombre=f["nombre"], correo=f["correo"],
                            hashContrasena=f["hash_contrasena"], fechaAlta=f["fecha_alta"])


class RepositorioUsuariosSQL(_Repo):
    def porCorreo(self, correo) -> Usuario | None:
        return _usuario(self.q("select * from usuario where lower(correo)=lower(%s)", (correo,)).fetchone())

    def obtener(self, id_) -> Usuario | None:
        return _usuario(self.q("select * from usuario where id_usuario=%s", (id_,)).fetchone())

    def crear(self, u: Usuario) -> Usuario:
        return _usuario(self.q("insert into usuario (nombre, correo, hash_contrasena, rol) values (%s,%s,%s,%s) returning *",
                               (u.nombre, u.correo, u.hashContrasena, u.rol)).fetchone())
