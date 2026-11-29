"""AdaptadorLogisticoSimulado (D25): traduce PuertoLogistica al formato de la API simulada."""
import hashlib
from ..aplicacion.puertos import PuertoLogistica, ResultadoEnvio


class APILogisticaSimulada:
    """Simula el sistema de la empresa logística. Es idempotente por referencia."""
    def registrarEntrega(self, payload: dict) -> dict:
        d = payload["destino"]
        if not all(str(d.get(k, "")).strip() for k in ("calle", "numero", "localidad", "codigo_postal")):
            return {"ok": False, "error": "Domicilio incompleto"}
        if d["provincia"].strip().lower() not in PROVINCIAS_CUBIERTAS:
            return {"ok": False, "error": f"Sin cobertura en {d['provincia']}"}
        h = hashlib.sha1(payload["referencia"].encode()).hexdigest()[:8].upper()
        return {"ok": True, "shipment_id": f"ENV-{h}", "tracking": f"LOG-{h[:6]}"}


PROVINCIAS_CUBIERTAS = {"caba", "ciudad autónoma de buenos aires", "ciudad de buenos aires", "buenos aires", "córdoba", "cordoba", "santa fe", "mendoza"}


class AdaptadorLogisticoSimulado(PuertoLogistica):
    def __init__(self, api=None):
        self.api = api or APILogisticaSimulada()

    def crearEnvio(self, datos, importe, referencia):
        try:
            r = self.api.registrarEntrega({"referencia": referencia, "importe_a_cobrar": str(importe), "destino": datos})
        except Exception:
            return ResultadoEnvio("SIN_RESPUESTA")
        if r.get("ok"):
            return ResultadoEnvio("ACEPTADO", r["shipment_id"], r["tracking"])
        return ResultadoEnvio("RECHAZADO", motivo=r.get("error", "Rechazado"))
