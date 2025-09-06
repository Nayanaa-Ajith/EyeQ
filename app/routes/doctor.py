from flask import Blueprint, render_template, url_for, redirect, flash, send_file, current_app, request
from flask_login import login_required, current_user
from app import db   # ✅ Needed for saving edits
from ..models import Patient
from ..utils.report_generator import generate_report
import os

doctor_bp = Blueprint('doctor', __name__, url_prefix='/doctor')


@doctor_bp.route('/dashboard')
@login_required
def dashboard():
    if current_user.role != "doctor":   # ✅ role check
        flash("🚫 Unauthorized access.", "danger")
        return redirect(url_for("main.home"))

    print("👨‍⚕️ Logged in doctor ID:", current_user.id)
    patients = Patient.query.all()
    print("📊 Number of patients found:", len(patients))
    for p in patients:
        print("🧾 Patient:", p.patient_id, p.name, p.age, p.diagnosis)

    return render_template('doctor/reports.html', patients=patients)


# ✅ Generate and serve PDF + save report path in DB
@doctor_bp.route('/report_pdf/<int:patient_id>')
@login_required
def report_pdf(patient_id):
    if current_user.role != "doctor":
        flash("🚫 Unauthorized access.", "danger")
        return redirect(url_for("main.home"))

    patient = Patient.query.get_or_404(patient_id)

    image_path = patient.image_path
    if image_path:
        image_path = image_path.replace("\\", "/")  # normalize for Windows/Linux

    print("👁️ Generating report for:", patient.name)

    report_path = generate_report(
        name=patient.name,
        age=patient.age,
        address=patient.address,
        top_diseases=[patient.diagnosis],
        confidence=float(patient.confidence),
        fundus_image_path=image_path,
        app_root=current_app.root_path,
        notes=patient.notes,
        prescription=patient.prescription
    )

    # ✅ Save report path in DB for patient access
    relative_path = report_path.replace(current_app.root_path + os.sep, "")
    patient.report_path = relative_path
    db.session.commit()

    print("📄 PDF Path:", report_path)
    print("✅ Exists?", os.path.exists(report_path))

    if not os.path.exists(report_path):
        flash("⚠️ Report could not be generated.", "danger")
        return redirect(url_for("doctor.dashboard"))

    return send_file(report_path, mimetype='application/pdf', as_attachment=False)


# 🔹 Doctor edits report (diagnosis, notes, prescription)
@doctor_bp.route("/edit_report/<int:patient_id>", methods=["GET", "POST"])
@login_required
def edit_report(patient_id):
    if current_user.role != "doctor":
        return "Access denied", 403

    patient = Patient.query.get_or_404(patient_id)

    if request.method == "POST":
        # Update database fields
        patient.diagnosis = request.form.get("diagnosis")
        patient.notes = request.form.get("notes")
        patient.prescription = request.form.get("prescription")
        db.session.commit()

        # Normalize image path
        image_path = patient.image_path.replace("\\", "/") if patient.image_path else None

        # 🔹 Save PDF with consistent filename (overwrite existing)
        report_filename = f"{patient.name.lower()}_report.pdf"  # same name for user dashboard
        report_dir = os.path.join(current_app.root_path, "static", "reports")
        os.makedirs(report_dir, exist_ok=True)
        report_path = os.path.join(report_dir, report_filename)

        # Generate the report PDF
        generate_report(
            name=patient.name,
            age=patient.age,
            address=patient.address,
            top_diseases=[patient.diagnosis],
            confidence=float(patient.confidence),
            fundus_image_path=image_path,
            app_root=current_app.root_path,
            notes=patient.notes,
            prescription=patient.prescription,
            save_path=report_path
        )

        # Save **relative path** in DB for user access
        patient.report_path = f"reports/{report_filename}"  # relative to /static
        db.session.commit()

        flash("✅ Report updated successfully and PDF regenerated!", "success")
        return redirect(url_for("doctor.dashboard"))

    return render_template("doctor/edit_report.html", patient=patient)
