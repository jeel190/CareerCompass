from flask import Blueprint, jsonify, render_template
from database.queries import get_dashboard_metrics
from services.gemini_service import is_gemini_configured

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/")
def index():
    """Main CareerCompass dashboard — opens directly without any login."""
    metrics = get_dashboard_metrics()
    return render_template(
        "dashboard.html",
        active_page="dashboard",
        metrics=metrics,
        gemini_active=is_gemini_configured(),
    )


@dashboard_bp.route("/api/dashboard", methods=["GET"])
def api_dashboard():
    """Return live dashboard statistics and chart datasets."""
    return jsonify({"success": True, "data": get_dashboard_metrics()})
