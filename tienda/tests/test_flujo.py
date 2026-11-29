"""Prueba de punta a punta contra una base PostgreSQL (DATABASE_URL). Ejecutar: python -m pytest tests -q"""
import os, re, uuid, threading
import psycopg, pytest
from werkzeug.security import generate_password_hash
from app import create_app
from app.dominio.producto import Producto
from app.dominio.errores import ReglaProducto
from decimal import Decimal

URL = os.environ["DATABASE_URL"]

def csrf(c):
    with c.session_transaction() as s: return s.get("csrf")

def post(c, url, **data):
    c.get("/")  # asegura token
    return c.post(url, data={"csrf": csrf(c), **data}, follow_redirects=True)

@pytest.fixture(scope="module")
def app():
    with psycopg.connect(URL, autocommit=True) as k:
        k.execute("delete from usuario where correo in ('admin.test@t.com','cli.test@t.com')")
        k.execute("insert into usuario (nombre, correo, hash_contrasena, rol) values ('Admin Test','admin.test@t.com',%s,'ADMINISTRADOR')",
                  (generate_password_hash("clave-admin"),))
        k.execute("update producto set stock=2 where nombre='Born In Roma Donna Intense'")
    a = create_app(); a.testing = True; return a

def test_producto_inmutable():
    p = Producto(uuid.uuid4(), "M", "N", "EDP", 100, "", "", Decimal("10"), 1)
    assert p.descontar(1).stock == 0 and p.stock == 1
    with pytest.raises(ReglaProducto): p.descontar(2)
    with pytest.raises(ReglaProducto): Producto(uuid.uuid4(), "M", "N", "EDP", 100, "", "", Decimal("NaN"))

def test_flujo_completo(app):
    c = app.test_client()
    assert "Born In Roma" in c.get("/").get_data(as_text=True)
    r = post(c, "/registro", nombre="Cliente Test", correo="cli.test@t.com", clave="clave-cliente")
    assert "Cuenta creada" in r.get_data(as_text=True)
    with psycopg.connect(URL) as k:
        pid = k.execute("select id_producto from producto where nombre='Born In Roma Donna Intense'").fetchone()[0]
    assert "No hay stock suficiente" in post(c, f"/carrito/agregar/{pid}", cantidad=3).get_data(as_text=True)
    post(c, f"/carrito/agregar/{pid}", cantidad=2)
    html = c.get("/compra").get_data(as_text=True)
    ref = re.search(r'name="referencia" value="(\w+)"', html).group(1)
    precio = re.search(rf'name="precio_{pid}" value="([\d.]+)"', html).group(1)
    datos = dict(referencia=ref, **{f"precio_{pid}": precio}, destinatario="Cliente Test", telefono="1155550100", calle="Av. Cabildo",
                 numero="1200", localidad="CABA", provincia="CABA", codigo_postal="1426")
    r = post(c, "/compra", **datos); t = r.get_data(as_text=True)
    assert "confirmado" in t and "$ 904.000" in t          # 2 × 449.000 + 6.000
    with psycopg.connect(URL) as k:
        assert k.execute("select stock from producto where id_producto=%s", (pid,)).fetchone()[0] == 0
        n1 = k.execute("select count(*) from pedido").fetchone()[0]
        id_ped = k.execute("select id_pedido from pedido where referencia_compra=%s", (ref,)).fetchone()[0]
    post(c, "/carrito/agregar/" + str(pid))                 # sin stock
    with psycopg.connect(URL) as k:                         # reenvío con la misma referencia: no duplica
        k.execute("insert into item_carrito select c.id_carrito, %s, 1 from carrito c join usuario u on u.id_usuario=c.id_cliente where u.correo='cli.test@t.com'", (pid,)); k.commit()
    post(c, "/compra", **datos)
    with psycopg.connect(URL) as k:
        assert k.execute("select count(*) from pedido").fetchone()[0] == n1

    a = app.test_client()
    post(a, "/ingresar", correo="admin.test@t.com", clave="clave-admin")
    post(a, f"/admin/pedidos/{id_ped}/iniciar"); post(a, f"/admin/pedidos/{id_ped}/terminar")
    t = post(a, f"/admin/pedidos/{id_ped}/envio").get_data(as_text=True)
    assert "Envío aceptado" in t
    with psycopg.connect(URL) as k:
        env = k.execute("select id_envio_externo from envio where id_pedido=%s", (id_ped,)).fetchone()[0]
    assert "No se puede cancelar" in post(a, f"/admin/pedidos/{id_ped}/cancelar", motivo="x").get_data(as_text=True)
    h = {"X-Logistica-Token": app.config["LOGISTICA_TOKEN"]}
    ev = lambda i, **e: a.post("/api/logistica/eventos", json={"idEvento": i, "idEnvio": env, "fecha": "2026-11-29T20:00:00Z", **e}, headers=h)
    assert a.post("/api/logistica/eventos", json={}).status_code == 401
    assert ev("E1", estado="DESPACHADO").json["resultado"] == "APLICADO"
    assert ev("E1", estado="DESPACHADO").json["resultado"] == "Ya aplicado"
    assert ev("E2", estado="ENTREGADO").json["resultado"] == "REQUIERE_REVISION"
    assert ev("E3", tipo="INCIDENCIA", descripcion="Cerrado").json["resultado"] == "Registrado"
    ev("E4", estado="EN_CAMINO"); ev("E5", estado="ENTREGADO")
    with psycopg.connect(URL) as k:
        assert k.execute("select estado from pedido where id_pedido=%s", (id_ped,)).fetchone()[0] == "ENTREGADO"
    assert "ENTREGADO" in c.get(f"/mis-pedidos/{id_ped}").get_data(as_text=True)

def test_cancelacion_reintegra(app):
    c = app.test_client(); post(c, "/ingresar", correo="cli.test@t.com", clave="clave-cliente")
    with psycopg.connect(URL) as k:
        k.execute("delete from item_carrito where id_carrito in (select c.id_carrito from carrito c join usuario u on u.id_usuario=c.id_cliente where u.correo='cli.test@t.com')")
    with psycopg.connect(URL) as k:
        pid, st = k.execute("select id_producto, stock from producto where nombre='Sauvage'").fetchone()
    post(c, f"/carrito/agregar/{pid}")
    html = c.get("/compra").get_data(as_text=True)
    ref = re.search(r'name="referencia" value="(\w+)"', html).group(1); precio = re.search(rf'name="precio_{pid}" value="([\d.]+)"', html).group(1)
    post(c, "/compra", referencia=ref, **{f"precio_{pid}": precio}, destinatario="A", telefono="1", calle="B", numero="1", localidad="C", provincia="Salta", codigo_postal="4400")
    a = app.test_client(); post(a, "/ingresar", correo="admin.test@t.com", clave="clave-admin")
    with psycopg.connect(URL) as k:
        idp = k.execute("select id_pedido from pedido where referencia_compra=%s", (ref,)).fetchone()[0]
    post(a, f"/admin/pedidos/{idp}/iniciar"); post(a, f"/admin/pedidos/{idp}/terminar")
    assert "rechazó" in post(a, f"/admin/pedidos/{idp}/envio").get_data(as_text=True)   # Salta sin cobertura
    post(a, f"/admin/pedidos/{idp}/cancelar", motivo="Sin cobertura")
    with psycopg.connect(URL) as k:
        assert k.execute("select stock from producto where id_producto=%s", (pid,)).fetchone()[0] == st
        assert k.execute("select estado from pedido where id_pedido=%s", (idp,)).fetchone()[0] == "CANCELADO"

def test_precio_modificado(app):
    c = app.test_client(); post(c, "/ingresar", correo="cli.test@t.com", clave="clave-cliente")
    with psycopg.connect(URL) as k:
        pid = k.execute("select id_producto from producto where nombre='Miss Dior'").fetchone()[0]
    post(c, f"/carrito/agregar/{pid}")
    html = c.get("/compra").get_data(as_text=True); ref = re.search(r'name="referencia" value="(\w+)"', html).group(1)
    r = post(c, "/compra", referencia=ref, **{f"precio_{pid}": "1.00"}, destinatario="A", telefono="1", calle="B", numero="1", localidad="C", provincia="CABA", codigo_postal="1")
    assert "Cambió el precio" in r.get_data(as_text=True)
    post(c, f"/carrito/fijar/{pid}", cantidad=0)
