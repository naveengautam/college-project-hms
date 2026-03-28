from __future__ import annotations

import os
from flask import Flask

from .config import Settings
from .extensions import csrf, db, login_manager, mail, migrate
from .models import HostelManager, OutingRequest, OutingStatus, Role


def create_app() -> Flask:
    app = Flask(__name__, instance_relative_config=True)

    settings = Settings.from_env()
    app.config.from_mapping(settings.to_flask_config())

    os.makedirs(app.instance_path, exist_ok=True)
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    # Make SQLite path independent of the shell's CWD (important for Flask CLI / migrations).
    uri = app.config.get("SQLALCHEMY_DATABASE_URI", "")
    if isinstance(uri, str) and uri.startswith("sqlite:///instance/"):
        db_path = os.path.join(app.instance_path, "hms.sqlite3").replace("\\", "/")
        app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{db_path}"

    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)
    mail.init_app(app)

    from .blueprints.auth.routes import bp as auth_bp
    from .blueprints.admin.routes import bp as admin_bp
    from .blueprints.manager.routes import bp as manager_bp
    from .blueprints.student.routes import bp as student_bp
    from .blueprints.common.routes import bp as common_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(common_bp)
    app.register_blueprint(admin_bp, url_prefix="/admin")
    app.register_blueprint(manager_bp, url_prefix="/manager")
    app.register_blueprint(student_bp, url_prefix="/student")

    from .cli import register_cli

    register_cli(app)

    @app.context_processor
    def inject_sidebar_counts():
        if not getattr(login_manager, "_login_disabled", False):
            try:
                # Avoid importing current_user globally at import-time.
                from flask_login import current_user  # noqa: WPS433

                if not current_user.is_authenticated:
                    return {}

                q = OutingRequest.query.filter_by(status=OutingStatus.pending.value)
                if current_user.role == Role.manager.value:
                    hm = HostelManager.query.filter_by(user_id=current_user.id).first()
                    if hm:
                        q = q.filter(OutingRequest.hostel_id == hm.hostel_id)
                    else:
                        q = q.filter(OutingRequest.id == -1)  # none
                pending_outings_count = q.count()
                return {"pending_outings_count": pending_outings_count}
            except Exception:
                return {}
        return {}

    return app
