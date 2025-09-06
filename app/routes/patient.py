from flask import Blueprint, render_template, request, redirect, url_for, flash
from ..models import Patient

patient_bp = Blueprint('patient', __name__, url_prefix='/patient')


@patient_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        patient_id = request.form.get("patient_id")
        patient = Patient.query.filter_by(patient_id=patient_id).first()

        if not patient:
            flash("❌ Invalid Patient ID", "danger")
            return redirect(url_for("patient.login"))

        return redirect(url_for("patient.dashboard", patient_id=patient.patient_id))

    return render_template("patient_login.html")


@patient_bp.route('/dashboard/<int:patient_id>')
def dashboard(patient_id):
    patient = Patient.query.filter_by(patient_id=patient_id).first_or_404()
    return render_template("patient_dashboard.html", patient=patient)
