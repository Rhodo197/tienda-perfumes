import os, secrets
from decimal import Decimal
from flask import Flask, session, request, abort


def create_app(uow_factory=None, puerto=None):
    app = Flask(__name__, template_folder="presentacion/templates", static_folder="presentacion/static")
    app.config.update(SECRET_KEY=os.environ.get("SECRET_KEY", "dev-no-usar-en-produccion"),
                      SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax",
                      SESSION_COOKIE_SECURE=os.environ.get("VERCEL") == "1",
                      LOGISTICA_TOKEN=os.environ.get("LOGISTICA_TOKEN", "token-simulador"))
    from .infraestructura.uow_sql import UnidadDeTrabajoSQL
    from .infraestructura.adaptador_logistico import AdaptadorLogisticoSimulado
    app.config["UOW"] = uow_factory or UnidadDeTrabajoSQL
    app.config["PUERTO"] = puerto or AdaptadorLogisticoSimulado()

    @app.template_filter("pesos")
    def pesos(v):
        return "$ " + f"{Decimal(v):,.0f}".replace(",", ".")

    @app.before_request
    def csrf():
        if "csrf" not in session: session["csrf"] = secrets.token_hex(16)
        if request.method == "POST" and not request.path.startswith("/api/"):
            if request.form.get("csrf") != session["csrf"]: abort(400)

    from .presentacion.rutas import bp
    app.register_blueprint(bp)
    return app
