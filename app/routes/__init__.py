def registrar_blueprints(app):
    from app.routes.admin import bp as admin_bp
    from app.routes.auth import bp as auth_bp
    from app.routes.catalogo import bp as catalogo_bp
    from app.routes.inventario import bp as inventario_bp
    from app.routes.reportes import bp as reportes_bp
    from app.routes.ventas import bp as ventas_bp

    app.register_blueprint(catalogo_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(ventas_bp)
    app.register_blueprint(inventario_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(reportes_bp)
