from flask import Blueprint, render_template
from flask_login import login_required, current_user
from app.models import Patient
from flask import send_from_directory, current_app, abort
import os

user_bp = Blueprint('user', __name__, url_prefix="/user")

# ----------------- Patient Dashboard -----------------
@user_bp.route('/dashboard')
@login_required
def dashboard():
    if current_user.role != 'user':
        return "Access denied", 403
    
    # Fetch all reports for this logged-in patient
    reports = Patient.query.filter_by(user_id=current_user.id).all()
    
    return render_template('user/patient_dashboard.html', reports=reports)


# ----------------- View Individual Report -----------------
@user_bp.route('/view_report/<int:report_id>')
@login_required
def view_report(report_id):
    report = Patient.query.get_or_404(report_id)
    
    # Security: ensure only this patient can view their own report
    if report.user_id != current_user.id:
        return "Access denied", 403

    return render_template('user/view_report.html', report=report)

@user_bp.route('/report/<int:patient_id>')
@login_required
def serve_report(patient_id):
    # Fetch the patient record
    patient = Patient.query.get_or_404(patient_id)

    # Security: only the owner can access their report
    if patient.user_id != current_user.id:
        return "Access denied", 403

    # Check if report exists
    if not patient.report_path:
        abort(404)

    # Serve the PDF from static folder
    return send_from_directory(
        directory=os.path.join(current_app.root_path, 'static'),
        path=patient.report_path.replace("\\", "/"),  # normalize slashes
        as_attachment=False
    )