from flask import Flask, jsonify
from flask_cors import CORS

from config import Config
from extensions import db


def create_app(config_object=Config):
    app = Flask(__name__)
    app.config.from_object(config_object)

    db.init_app(app)
    CORS(app, origins=config_object.CORS_ORIGINS)

    from routes.appliances import bp as appliances_bp
    from routes.auth import bp as auth_bp
    from routes.loadshedding import bp as loadshedding_bp
    from routes.predictions import bp as predictions_bp
    from routes.readings import bp as readings_bp

    app.register_blueprint(readings_bp)
    app.register_blueprint(appliances_bp)
    app.register_blueprint(predictions_bp)
    app.register_blueprint(loadshedding_bp)
    app.register_blueprint(auth_bp)

    @app.get("/api/health")
    def health():
        return jsonify({"status": "ok"})

    with app.app_context():
        db.create_all()

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
