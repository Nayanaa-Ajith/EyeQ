from . import db
from flask_login import UserMixin
from datetime import datetime

# ==========================
# User Model
# ==========================
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(50), nullable=False)  # 'user', 'doctor', or 'clinician'
    reports = db.relationship('Report', backref='user', lazy=True)

    def __repr__(self):
        return f"<User {self.username}, role={self.role}>"

# ==========================
# Patient Model
# ==========================
# app/models.py
from app import db
from datetime import datetime

class Patient(db.Model):
    id = db.Column(db.Integer, primary_key=True)  # Internal DB ID
    patient_id = db.Column(db.Integer, unique=True, nullable=False)  # External Patient ID
    name = db.Column(db.String(120), nullable=False)
    age = db.Column(db.Integer, nullable=False)
    address = db.Column(db.String(255), nullable=False)
    image_path = db.Column(db.String(255), nullable=False)
    diagnosis = db.Column(db.String(255))
    confidence = db.Column(db.Float)
    uploaded_by = db.Column(db.Integer, db.ForeignKey('user.id'))  # Clinician who uploaded
    report_path = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<Patient {self.patient_id} - {self.name}>"


# ==========================
# Report Model
# ==========================
class Report(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)           # Name of the Report
    description = db.Column(db.Text, nullable=False)            # Short description
    file_path = db.Column(db.String(300), nullable=False)       # Path to the uploaded report file
    uploaded_by = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)  # Doctor's User ID
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<Report {self.title} uploaded_by={self.uploaded_by}>"
