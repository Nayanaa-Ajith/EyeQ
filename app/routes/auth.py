from flask import Blueprint, render_template, redirect, request, flash, url_for
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import login_user, logout_user, login_required
from app.models import User
from app import db

auth_bp = Blueprint('auth', __name__)

# ==========================
# Login Route
# ==========================
@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')

        user = User.query.filter_by(email=email).first()

        if user and check_password_hash(user.password, password):
            login_user(user)
            flash('Login successful!', 'success')

            # ✅ Role-based redirect
            if user.role == 'doctor':
                return redirect(url_for('doctor.dashboard'))
            elif user.role == 'clinician':
                return redirect(url_for('clinician.dashboard'))
            elif user.role == 'user':
                return redirect(url_for('user.dashboard'))
            else:
                flash('Unknown role. Contact admin.', 'danger')
                return redirect(url_for('auth.login'))
        else:
            flash('Invalid email or password. Please try again.', 'danger')

    return render_template('login.html')


# ==========================
# Register Route
# ==========================
@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        role = request.form.get('role')

        valid_roles = ['user', 'doctor', 'clinician']
        if role not in valid_roles:
            flash('Invalid role selected. Please choose a valid option.', 'danger')
            return redirect(url_for('auth.register'))

        # ✅ Prevent duplicate emails
        if User.query.filter_by(email=email).first():
            flash('Email already registered. Please login.', 'danger')
            return redirect(url_for('auth.login'))

        # ✅ Store hashed password
        hashed_pw = generate_password_hash(password, method='pbkdf2:sha256')
        new_user = User(username=username, email=email, password=hashed_pw, role=role)

        db.session.add(new_user)
        db.session.commit()

        flash('Registered successfully. Please login.', 'success')
        return redirect(url_for('auth.login'))

    return render_template('register.html')


# ==========================
# Logout Route
# ==========================
@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Logged out successfully.', 'success')
    return redirect(url_for('main.home'))
