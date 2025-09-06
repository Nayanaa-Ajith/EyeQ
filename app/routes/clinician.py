from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
import os, uuid
from werkzeug.utils import secure_filename
from .. import db
from ..models import Patient, User, Report
from ..utils.classifier import classify_with_gradcam, get_model
from ..utils.report_generator import generate_report
import matplotlib.pyplot as plt

clinician_bp = Blueprint('clinician', __name__, url_prefix='/clinician')

# --- Load model once ---
model = get_model()

# --- Confidence Chart Generator ---
def generate_confidence_chart(predictions, confidences, filename="confidence_chart.png"):
    plt.figure(figsize=(6, 5))
    bars = plt.bar(predictions, confidences, color="skyblue")

    # Highlight top prediction
    top_idx = confidences.index(max(confidences))
    bars[top_idx].set_color('orange')

    plt.xlabel("Predictions")
    plt.ylabel("Confidence Score (%)")
    plt.title("Top 4 Predictions with Grad-CAM")
    plt.ylim(0, max(confidences) + 10)

    # ❌ Removed text labels here

    chart_dir = os.path.join("app", "static", "charts")
    os.makedirs(chart_dir, exist_ok=True)
    chart_path = os.path.join(chart_dir, filename)

    plt.savefig(chart_path, bbox_inches="tight")
    plt.close()
    return os.path.join("charts", filename).replace("\\", "/")



# --- Dashboard ---
@clinician_bp.route('/dashboard')
@login_required
def dashboard():
    if current_user.role != 'clinician':
        flash('You do not have permission to access this page.', 'danger')
        return redirect(url_for('main.home'))
    users = User.query.filter_by(role="user").all()
    return render_template('clinician/upload.html', users=users)

# --- Upload ---
@clinician_bp.route('/upload', methods=['POST'])
@login_required
def upload():
    if current_user.role != 'clinician':
        flash('Unauthorized access.', 'danger')
        return redirect(url_for('main.home'))

    # --- Get form data ---
    name = request.form.get('name')
    age = request.form.get('age')
    address = request.form.get('address')
    file = request.files.get('image')
    user_id = request.form.get('user_id')

    print("DEBUG: Form data received:", request.form)
    print("DEBUG: File received:", file)

    # --- Check file ---
    if not file or file.filename == "":
        flash("No file uploaded.", "danger")
        return redirect(url_for('clinician.dashboard'))

    # --- Save uploaded file ---
    try:
        filename = secure_filename(file.filename)
        ext = os.path.splitext(filename)[1]
        unique_name = f"{uuid.uuid4().hex}{ext}"
        upload_folder = os.path.join('app', 'static', 'uploads')
        os.makedirs(upload_folder, exist_ok=True)
        save_path = os.path.join(upload_folder, unique_name)
        file.save(save_path)
        print(f"DEBUG: File saved to {save_path}")
    except Exception as e:
        flash(f"Failed to save file: {e}", "danger")
        return redirect(url_for('clinician.dashboard'))

    # --- Predict ---
    try:
        result = classify_with_gradcam(save_path)
        print("DEBUG: Classification result:", result)
        if "error" in result:
            flash(result["error"], "danger")
            return redirect(url_for('clinician.dashboard'))
    except Exception as e:
        flash(f"Prediction failed: {e}", "danger")
        return redirect(url_for('clinician.dashboard'))

    top_4 = result["top_4"]
    confidence = result["confidence"]

    # ✅ Convert GradCAM dict into relative overlay paths
    gradcams = {
        k: {
            "overlay": os.path.relpath(v["overlay"], "app"),
            "confidence": v["confidence"]
        }
        for k, v in result["gradcams"].items()
    }

    # --- Generate confidence chart ---
    confidences = [gradcams[p]["confidence"] for p in top_4 if p in gradcams]
    chart_filename = f"confidence_{uuid.uuid4().hex}.png"
    chart_path = generate_confidence_chart(top_4, confidences, chart_filename)

    # --- Next patient ID ---
    last_patient = Patient.query.order_by(Patient.patient_id.desc()).first()
    next_pid = (last_patient.patient_id + 1) if last_patient else 100

    # --- Save report ---
    try:
        report_file = generate_report(
            name=name, age=age, address=address,
            top_diseases=top_4, confidence=confidence,
            fundus_image_path=save_path,
            app_root=os.path.dirname(os.path.abspath(__file__))
        )
    except Exception as e:
        flash(f"Report generation failed: {e}", "danger")
        return redirect(url_for('clinician.dashboard'))

    db_image_path = os.path.relpath(save_path, 'app')
    db_report_path = os.path.relpath(report_file, 'app')

    try:
        patient_user = User.query.get(int(user_id)) if user_id else User.query.filter_by(username=name).first()

        patient = Patient(
            patient_id=next_pid,
            name=name,
            age=age,
            address=address,
            image_path=db_image_path,
            diagnosis=top_4[0],
            confidence=confidence,
            uploaded_by=current_user.id,
            user_id=patient_user.id if patient_user else None,
            report_path=db_report_path,
            gradcam1=gradcams.get(top_4[0], {}).get("overlay"),
            gradcam2=gradcams.get(top_4[1], {}).get("overlay"),
            gradcam3=gradcams.get(top_4[2], {}).get("overlay"),
            gradcam4=gradcams.get(top_4[3], {}).get("overlay"),
        )
        db.session.add(patient)
        db.session.commit()

        report = Report(
            title=f"Report for {name}",
            description=f"Diagnosis: {top_4[0]} (Confidence: {confidence:.2f})",
            file_path=db_report_path,
            uploaded_by=current_user.id
        )
        db.session.add(report)
        db.session.commit()
    except Exception as e:
        flash(f"Database save failed: {e}", "danger")
        db.session.rollback()
        return redirect(url_for('clinician.dashboard'))

    flash("Patient uploaded and diagnosed successfully!", "success")
    return render_template("clinician/success.html", result={
        "pid": patient.id,
        "name": patient.name,
        "age": patient.age,
        "address": patient.address,
        "image": db_image_path,
        "top_4": top_4,
        "confidence": round(confidence, 2),
        "report": db_report_path,
        "gradcams": gradcams,
        "chart_path": chart_path  # 👈 Pass chart path to template
    })

# --- Optional success route for GET access ---
@clinician_bp.route('/success')
@login_required
def success():
    if current_user.role != 'clinician':
        flash("Unauthorized access.", "danger")
        return redirect(url_for('main.home'))

    data = {
        "pid": request.args.get("pid"),
        "name": request.args.get("name"),
        "age": request.args.get("age"),
        "address": request.args.get("address"),
        "image": request.args.get("image"),
        "top_4": [
            request.args.get("top1"),
            request.args.get("top2"),
            request.args.get("top3"),
            request.args.get("top4"),
        ],
        "confidence": request.args.get("confidence"),
        "report": request.args.get("report"),
        "gradcams": {
            request.args.get("top1"): request.args.get("gradcam1")
        },
        "chart": request.args.get("chart")
    }

    return render_template("clinician/success.html", result=data)

# --- Show Grad-CAM overlay ---
@clinician_bp.route('/gradcam', methods=['GET', 'POST'])
@login_required
def gradcam():
    if current_user.role != 'clinician':
        flash("Unauthorized access.", "danger")
        return redirect(url_for('main.home'))

    if request.method == 'POST':
        if 'image' not in request.files:
            flash('No file part')
            return redirect(request.url)
        file = request.files['image']
        if file.filename == '':
            flash('No selected file')
            return redirect(request.url)

        filename = secure_filename(file.filename)
        upload_dir = os.path.join('app', 'static', 'uploads')
        os.makedirs(upload_dir, exist_ok=True)
        file_path = os.path.join(upload_dir, filename)
        file.save(file_path)

        # Call classifier + Grad-CAM
        result = classify_with_gradcam(file_path)

        if "error" in result:
            flash(result["error"], "danger")
            return redirect(request.url)

        gradcams = {
            k: {
                "overlay": os.path.relpath(v["overlay"], "app"),
                "confidence": v["confidence"]
            }
            for k, v in result["gradcams"].items()
        }

        return render_template(
            "clinician/gradcam.html",
            original_image=url_for("static", filename=f"uploads/{filename}"),
            gradcam_images=gradcams,
            predictions=result["top_4"],
            confidence=result["confidence"]
        )

    return render_template('clinician/gradcam.html')
