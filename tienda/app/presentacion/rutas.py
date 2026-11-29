"""Controladores (presentación MVC, D19/D20)."""
import uuid
from decimal import Decimal, InvalidOperation
from functools import wraps
from flask import Blueprint, render_template, request, redirect, url_for, session, flash, current_app, jsonify, abort
from ..dominio.errores import ReglaNegocio, PrecioModificado
from ..dominio.pedido import DatosEntrega
from ..aplicacion import servicios as sv

bp = Blueprint("web", __name__)
U = lambda: current_app.config["UOW"]()
cat = lambda: sv.ServicioCatalogo(U())
ped = lambda: sv.ServicioPedidos(U())
log = lambda: sv.ServicioLogistica(current_app.config["UOW"], current_app.config["PUERTO"])


def rol(*roles):
    def deco(f):
        @wraps(f)
        def w(*a, **k):
            if session.get("rol") not in roles:
                flash("Iniciá sesión para continuar", "info"); return redirect(url_for("web.login", next=request.path))
            return f(*a, **k)
        return w
    return deco


@bp.app_context_processor
def ctx():
    n = 0
    if session.get("rol") == "CLIENTE":
        try: n = sv.ServicioCarrito(U()).contar(session["uid"])
        except Exception: n = 0
    return {"usuario": session.get("nombre"), "rol": session.get("rol"), "n_carrito": n, "csrf": session.get("csrf")}


# ---------- P01 catálogo y detalle (CU03)
@bp.get("/")
def catalogo():
    q = request.args.get("q", "").strip(); marca = request.args.get("marca", "")
    prods = cat().listar(q)
    marcas = sorted({p.marca for p in prods})
    if marca: prods = [p for p in prods if p.marca == marca]
    return render_template("catalogo.html", productos=prods, q=q, marcas=marcas, marca=marca)


@bp.get("/producto/<uuid:id_>")
def producto(id_):
    p = cat().obtener(id_)
    if not p or not p.activo: abort(404)
    return render_template("producto.html", p=p)


# ---------- P02/P03 sesión (CU01, CU02, CU12)
@bp.route("/registro", methods=["GET", "POST"])
def registro():
    if request.method == "POST":
        try:
            u = sv.ServicioAuth(U()).registrar(request.form["nombre"], request.form["correo"], request.form["clave"])
            _abrir_sesion(u); flash("¡Cuenta creada!", "ok"); return redirect(url_for("web.catalogo"))
        except ReglaNegocio as e: flash(str(e), "error")
    return render_template("registro.html")


@bp.route("/ingresar", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        try:
            u = sv.ServicioAuth(U()).autenticar(request.form["correo"], request.form["clave"])
            _abrir_sesion(u)
            dest = request.args.get("next") or (url_for("web.admin_productos") if u["rol"] == "ADMINISTRADOR" else url_for("web.catalogo"))
            return redirect(dest if dest.startswith("/") else "/")
        except ReglaNegocio as e: flash(str(e), "error")
    return render_template("login.html")


def _abrir_sesion(u):
    csrf = session.get("csrf"); session.clear(); session.update(uid=str(u["id_usuario"]), nombre=u["nombre"], rol=u["rol"], csrf=csrf)


@bp.post("/salir")
def salir():
    session.clear(); return redirect(url_for("web.catalogo"))


# ---------- P04 carrito (CU04)
@bp.get("/carrito")
@rol("CLIENTE")
def carrito():
    items, sub = sv.ServicioCarrito(U()).ver(session["uid"])
    return render_template("carrito.html", items=items, sub=sub)


@bp.post("/carrito/agregar/<uuid:id_>")
@rol("CLIENTE")
def carrito_agregar(id_):
    try: sv.ServicioCarrito(U()).agregar(session["uid"], id_, int(request.form.get("cantidad", 1))); flash("Agregado al carrito", "ok")
    except ReglaNegocio as e: flash(str(e), "error")
    return redirect(request.referrer or url_for("web.catalogo"))


@bp.post("/carrito/fijar/<uuid:id_>")
@rol("CLIENTE")
def carrito_fijar(id_):
    try: sv.ServicioCarrito(U()).fijar(session["uid"], id_, int(request.form.get("cantidad", 0)))
    except (ReglaNegocio, ValueError) as e: flash(str(e), "error")
    return redirect(url_for("web.carrito"))


# ---------- P05/P06 checkout (CU05)
@bp.route("/compra", methods=["GET", "POST"])
@rol("CLIENTE")
def compra():
    items, sub = sv.ServicioCarrito(U()).ver(session["uid"])
    if not items: return redirect(url_for("web.carrito"))
    form = request.form
    if request.method == "POST":
        datos = DatosEntrega(*(form.get(k, "").strip() for k in ("destinatario", "telefono", "calle", "numero", "localidad", "provincia", "codigo_postal")))
        precios = {k[7:]: v for k, v in form.items() if k.startswith("precio_")}
        try:
            p = sv.ServicioCompras(U()).confirmarCompra(uuid.UUID(session["uid"]), datos, form["referencia"], precios)
            return redirect(url_for("web.confirmado", id_=p.idPedido))
        except PrecioModificado as e:
            flash(str(e), "error"); items, sub = sv.ServicioCarrito(U()).ver(session["uid"])
        except ReglaNegocio as e: flash(str(e), "error")
    ref = form.get("referencia") or uuid.uuid4().hex
    return render_template("compra.html", items=items, sub=sub, envio=sv.COSTO_ENVIO, ref=ref, f=form)


@bp.get("/pedido/<uuid:id_>/confirmado")
@rol("CLIENTE")
def confirmado(id_):
    d = ped().detalle(id_, uuid.UUID(session["uid"]))
    return render_template("confirmado.html", **d)


# ---------- P07/P08 mis pedidos (CU06)
@bp.get("/mis-pedidos")
@rol("CLIENTE")
def mis_pedidos():
    return render_template("mis_pedidos.html", pedidos=ped().listar(cliente=session["uid"]))


@bp.get("/mis-pedidos/<uuid:id_>")
@rol("CLIENTE")
def mi_pedido(id_):
    try: d = ped().detalle(id_, uuid.UUID(session["uid"]))
    except ReglaNegocio: abort(404)
    return render_template("pedido.html", admin=False, **d)


# ---------- P09/P10 administración de productos y stock (CU07, CU08)
def _datos_producto(f):
    try:
        return dict(marca=f["marca"].strip(), nombre=f["nombre"].strip(), concentracion=f["concentracion"].strip(),
                    volumenMl=int(f["volumen_ml"]), descripcion=f["descripcion"].strip(),
                    imagenUrl=f["imagen_url"].strip(), precio=Decimal(f["precio"]))
    except (ValueError, InvalidOperation):
        raise ReglaNegocio("Revisá volumen y precio")


@bp.get("/admin/productos")
@rol("ADMINISTRADOR")
def admin_productos():
    return render_template("admin/productos.html", productos=cat().listar(request.args.get("q", ""), solo_activos=False))


@bp.route("/admin/productos/nuevo", methods=["GET", "POST"])
@bp.route("/admin/productos/<uuid:id_>", methods=["GET", "POST"])
@rol("ADMINISTRADOR")
def admin_producto(id_=None):
    p = cat().obtener(id_) if id_ else None
    if request.method == "POST":
        try:
            p = cat().guardarProducto(id_, _datos_producto(request.form), session["uid"])
            flash("Producto guardado", "ok"); return redirect(url_for("web.admin_productos"))
        except ReglaNegocio as e: flash(str(e), "error")
        except Exception as e:
            if "unique" in str(e).lower(): flash("Ya existe un producto con esa marca, nombre, concentración y volumen", "error")
            else: raise
    return render_template("admin/producto_form.html", p=p, movs=cat().movimientos(id_) if id_ else [])


@bp.post("/admin/productos/<uuid:id_>/desactivar")
@rol("ADMINISTRADOR")
def admin_desactivar(id_):
    cat().desactivar(id_); flash("Producto dado de baja (lógica)", "ok"); return redirect(url_for("web.admin_productos"))


@bp.post("/admin/productos/<uuid:id_>/stock")
@rol("ADMINISTRADOR")
def admin_stock(id_):
    try:
        cat().ajustarStock(id_, int(request.form["variacion"]), request.form.get("motivo", ""), session["uid"]); flash("Stock actualizado", "ok")
    except (ReglaNegocio, ValueError) as e: flash(str(e) or "Variación inválida", "error")
    return redirect(url_for("web.admin_producto", id_=id_))


# ---------- P11/P12 pedidos y logística (CU09, CU10)
@bp.get("/admin/pedidos")
@rol("ADMINISTRADOR")
def admin_pedidos():
    e = request.args.get("estado") or None
    return render_template("admin/pedidos.html", pedidos=ped().listar(estado=e), estado=e)


@bp.get("/admin/pedidos/<uuid:id_>")
@rol("ADMINISTRADOR")
def admin_pedido(id_):
    return render_template("pedido.html", admin=True, token=current_app.config["LOGISTICA_TOKEN"], **ped().detalle(id_))


@bp.post("/admin/pedidos/<uuid:id_>/<accion>")
@rol("ADMINISTRADOR")
def admin_accion(id_, accion):
    try:
        if accion in ("iniciar", "terminar"): ped().avanzar(id_, accion, session["uid"]); flash("Estado actualizado", "ok")
        elif accion == "cancelar": ped().cancelar(id_, request.form.get("motivo", ""), session["uid"]); flash("Pedido cancelado y stock reintegrado", "ok")
        elif accion == "envio": flash(log().solicitarEnvio(id_, session["uid"]), "info")
        else: abort(404)
    except ReglaNegocio as e: flash(str(e), "error")
    return redirect(url_for("web.admin_pedido", id_=id_))


# ---------- CU11 receptor de eventos logísticos («boundary» ReceptorEventos)
@bp.post("/api/logistica/eventos")
def receptor_eventos():
    if request.headers.get("X-Logistica-Token") != current_app.config["LOGISTICA_TOKEN"]:
        return jsonify(error="origen no autorizado"), 401
    ev = request.get_json(silent=True) or {}
    if not all(ev.get(k) for k in ("idEvento", "idEnvio", "fecha")): return jsonify(error="evento incompleto"), 400
    codigo, msg = log().procesarEvento(ev)
    return jsonify(resultado=msg), codigo
