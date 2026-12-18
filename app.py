import os
from flask import Flask, jsonify
from config import Config
from database.db import init_db
from routes.career import career_bp
from routes.dashboard import dashboard_bp
from routes.interview import interview_bp
from routes.reports import reports_bp
from routes.resume import resume_bp
from routes.roadmap import roadmap_bp
from routes.students import students_bp
from services.gemini_service import is_gemini_configured


def create_app():
    """Application factory for CareerCompass."""
    app = Flask(__name__)
    app.config.from_object(Config)

    os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)
    os.makedirs(Config.GENERATED_RESUMES_FOLDER, exist_ok=True)
    os.makedirs(Config.GENERATED_REPORTS_FOLDER, exist_ok=True)

    # Automatically initialize SQLite schema and demo seed data on startup
    init_db()

    # Register modular Blueprints
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(students_bp)
    app.register_blueprint(career_bp)
    app.register_blueprint(roadmap_bp)
    app.register_blueprint(resume_bp)
    app.register_blueprint(interview_bp)
    app.register_blueprint(reports_bp)

    @app.context_processor
    def inject_global_status():
        return {"gemini_active": is_gemini_configured()}

    @app.errorhandler(404)
    def not_found(e):
        return jsonify({"success": False, "error": "Requested resource was not found."}), 404

    @app.errorhandler(500)
    def server_error(e):
        return jsonify({"success": False, "error": "An internal server error occurred."}), 500

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=Config.PORT, debug=True)
