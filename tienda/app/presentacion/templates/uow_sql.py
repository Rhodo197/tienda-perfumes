"""UnidadDeTrabajoSQL (D26): una conexión/transacción compartida por los repositorios SQL."""
import os
import psycopg
from psycopg.rows import dict_row
from ..aplicacion.puertos import UnidadDeTrabajo
from . import repositorios_sql as r


def conectar():
    return psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row, prepare_threshold=None, connect_timeout=10,
                           options="-c timezone=America/Argentina/Buenos_Aires")


class UnidadDeTrabajoSQL(UnidadDeTrabajo):
    def __init__(self, fabrica=conectar):
        self._fabrica = fabrica; self.conn = None

    def iniciar(self):
        self.conn = self._fabrica()
        c = self.conn
        self.productos = r.RepositorioProductosSQL(c); self.pedidos = r.RepositorioPedidosSQL(c)
        self.movimientos = r.RepositorioMovimientosSQL(c); self.carritos = r.RepositorioCarritosSQL(c)
        self.solicitudes = r.RepositorioSolicitudesSQL(c); self.envios = r.RepositorioEnviosSQL(c)
        self.usuarios = r.RepositorioUsuariosSQL(c)

    def commit(self):
        if self.conn and not self.conn.closed:
            self.conn.commit(); self.conn.close()

    def rollback(self):
        if self.conn and not self.conn.closed:
            self.conn.rollback(); self.conn.close()
