from flask import Flask
from config.settings import Config
from app.extensions import db, jwt, bcrypt, cors, swagger
from app.middleware.auth import register_middleware


def create_app(config_object=Config):
    app = Flask(__name__)
    app.config.from_object(config_object)

    # ── Init extensions ────────────────────────────────────────────────────────
    db.init_app(app)
    jwt.init_app(app)
    bcrypt.init_app(app)
    origins = app.config["CORS_ORIGINS"]
    cors.init_app(app,
                  resources={r"/api/*": {"origins": "*" if origins == "*" else [o.strip() for o in origins.split(",")]}},
                  allow_headers=["Content-Type", "Authorization"],
                  methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"]
                  )
    swagger.init_app(app)

    # ── Register middleware hooks ───────────────────────────────────────────────
    register_middleware(app)

    # ── Register blueprints ────────────────────────────────────────────────────
    from app.routes.auth import auth_bp
    from app.routes.setup import setup_bp
    from app.routes.settings import settings_bp
    from app.routes.categories import categories_bp
    from app.routes.pots import pots_bp
    from app.routes.transactions import transactions_bp
    from app.routes.goals import goals_bp
    from app.routes.plan import plan_bp
    from app.routes.rules import rules_bp
    from app.routes.ai import ai_bp
    from app.routes.data import data_bp
    from app.routes.challenges import challenges_bp

    for bp in (auth_bp, setup_bp, settings_bp, categories_bp, pots_bp, transactions_bp,
               goals_bp, plan_bp, rules_bp, ai_bp, data_bp, challenges_bp):
        app.register_blueprint(bp)

    @app.get("/api/health")
    def health():
        # Which kind of database is in use (no address or password), to spot a missing DATABASE_URL
        return {"success": True, "message": "OK", "database": db.engine.dialect.name}

    # ── Create DB tables ───────────────────────────────────────────────────────
    with app.app_context():
        db.create_all()

    return app
