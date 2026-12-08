"""Fábrica de la aplicación Flask (patrón fábrica de aplicación, sección 8.3 del documento)."""
from flask import Flask, render_template

from app.extensions import csrf, db, login_manager, migrate, oauth


def create_app(config_class=None):
    from config import Config

    app = Flask(__name__)
    app.config.from_object(config_class or Config)

    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)
    oauth.init_app(app)

    login_manager.login_view = "auth.login"
    login_manager.login_message = "Inicie sesión para continuar."
    login_manager.login_message_category = "aviso"

    from app.models import Usuario
    from app.services import catalogo_service
    from app.routes import registrar_blueprints

    @login_manager.user_loader
    def cargar_usuario(user_id):
        return db.session.get(Usuario, int(user_id))

    registrar_blueprints(app)

    if app.config.get("GOOGLE_CLIENT_ID"):
        oauth.register(
            name="google",
            client_id=app.config["GOOGLE_CLIENT_ID"],
            client_secret=app.config["GOOGLE_CLIENT_SECRET"],
            server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
            client_kwargs={"scope": "openid email profile"},
        )

    from config import TIENDA
    app.jinja_env.globals["whatsapp_url"] = catalogo_service.whatsapp_url
    app.jinja_env.globals["google_disponible"] = lambda: bool(app.config.get("GOOGLE_CLIENT_ID"))

    @app.context_processor
    def inyectar_tienda():
        return {"tienda": TIENDA}

    @app.errorhandler(403)
    def prohibido(_error):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def no_encontrado(_error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def error_interno(_error):
        db.session.rollback()
        return render_template("errors/500.html"), 500

    return app
