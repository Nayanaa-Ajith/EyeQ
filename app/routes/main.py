from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
import os, random
from app import db
from app.models import User, Patient

main_bp = Blueprint('main', __name__)

@main_bp.route('/')
def landing():
    """Landing page (without Navbar)."""
    return render_template('landing.html')

@main_bp.route('/home')
def home():
    """Main site page (with Navbar)."""
    return render_template('home.html')

@main_bp.route('/about')
def about():
    """About page (with Navbar)."""
    return render_template('about.html')

# 🔹 Clinician uploads new patient
@main_bp.route("/upload", methods=["GET", "POST"])
@login_required
def upload_patient():
    if request.method == "POST":
        name = request.form["name"]
        age = request.form["age"]
        address = request.form["address"]
        user_id = request.form.get("user_id")  # selected patient user
        image_file = request.files["image"]

        # Save the image
        image_path = os.path.join("static/uploads", image_file.filename)
        image_file.save(image_path)

        patient = Patient(
            patient_id=random.randint(100, 999),  # or your own generator
            name=name,
            age=age,
            address=address,
            image_path=image_path,
            uploaded_by=current_user.id,   # clinician
            user_id=user_id                # 🔹 link to patient user
        )
        db.session.add(patient)
        db.session.commit()

        flash("Patient uploaded successfully!", "success")
        return redirect(url_for("main.dashboard"))  # assuming you have dashboard route

    # 🔹 Send list of users to template
    users = User.query.filter_by(role="user").all()
    return render_template("upload_patient.html", users=users)

print("✅ main_bp loaded")
