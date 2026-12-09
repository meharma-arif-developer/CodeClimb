"""Application factory."""
from flask import Flask, render_template
from config import Config
from app.extensions import db, migrate, login_manager, csrf, limiter


TICKER = ["npm create vite@latest my-app", "npm install react react-dom", "npm install express", "npm init -y",
          "node app.js", "npx tsc --init", "npm install -D typescript", "git init",
          'git add . && git commit -m "first commit"', "git push origin main", "python -m venv .venv",
          "pip install requests", "python main.py", "pip install -r requirements.txt", "console.log('Hello, World!')",
          "<h1>Hello, HTML</h1>", "display: flex;", "const [count, setCount] = useState(0)"]


def create_app(config_class=Config):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_class)

    if not app.config.get("TESTING") and app.config["SECRET_KEY"] in ("dev-only-insecure-key", "change-me-to-a-long-random-string"):
        app.logger.warning("SECRET_KEY is an insecure default. Set a long random value in .env before deploying.")

    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)
    limiter.init_app(app)

    from app import models  # noqa: F401  (registers models for migrations)
    from app.routes import main, auth, student, admin, courses, api, challenges, assessments
    for bp in (main.bp, auth.bp, student.bp, admin.bp, courses.bp, api.bp, challenges.bp, assessments.bp):
        app.register_blueprint(bp)

    @app.context_processor
    def admin_nav():
        from flask import url_for
        from app.services.admin_config import ENTITIES
        from app.models import Course
        return {"ents": [(url_for("admin.entity_list", entity=k), v["title"]) for k, v in ENTITIES.items()],
                "footer_courses": Course.query.filter_by(is_published=True).order_by(Course.id).limit(10).all(),
                "ticker": TICKER}

    from app.cli import register_cli
    register_cli(app)

    for code, tpl in ((403, "403"), (404, "404")):
        app.register_error_handler(code, lambda e, t=tpl: (render_template(f"errors_{t}.html"), int(t)))

    @app.after_request
    def security_headers(resp):
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("X-Frame-Options", "DENY")
        return resp

    return app
