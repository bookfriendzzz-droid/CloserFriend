import os
from flask import (
    Blueprint, render_template, request,
    redirect, url_for, flash, session, jsonify, current_app
)
from werkzeug.utils import secure_filename
from models import db, Companion

companion_bp = Blueprint('companion', __name__)

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp'}
MAX_PHOTO_MB = 5


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


# ── Public: browse approved companions ──────────────────────────────────────
@companion_bp.route('/companions')
def list_companions():
    city   = request.args.get('city', '').strip()
    gender = request.args.get('gender', '').strip()

    query = Companion.query.filter_by(status='approved', is_active=True)

    if city:
        query = query.filter(Companion.city.ilike(f'%{city}%'))
    if gender:
        query = query.filter_by(gender=gender)

    companions = query.order_by(Companion.created_at.desc()).all()
    return render_template('companions.html', companions=companions)


# ── Public: individual companion profile ────────────────────────────────────
@companion_bp.route('/companions/<int:companion_id>')
def companion_profile(companion_id):
    companion = Companion.query.filter_by(
        id=companion_id, status='approved', is_active=True
    ).first_or_404()

    # Contact details only for logged-in users
    include_contact = bool(session.get('user_id'))
    return render_template(
        'companion_profile.html',
        companion=companion,
        include_contact=include_contact
    )


# ── Public: become-a-companion form ─────────────────────────────────────────
@companion_bp.route('/become-companion', methods=['GET', 'POST'])
def become_companion():
    if request.method == 'POST':
        errors = []

        # ── Validate required text fields ──
        full_name      = request.form.get('full_name', '').strip()
        age_str        = request.form.get('age', '').strip()
        gender         = request.form.get('gender', '').strip()
        bio            = request.form.get('bio', '').strip()
        description    = request.form.get('description', '').strip()
        price_str      = request.form.get('price_per_hour', '').strip()
        city           = request.form.get('city', '').strip()
        state          = request.form.get('state', '').strip()
        email          = request.form.get('email', '').strip().lower()
        phone          = request.form.get('phone', '').strip()

        if not full_name:
            errors.append('Full name is required.')
        if not age_str.isdigit() or not (18 <= int(age_str) <= 70):
            errors.append('Age must be a number between 18 and 70.')
        if gender not in ('Male', 'Female', 'Non-binary', 'Prefer not to say'):
            errors.append('Please select a valid gender.')
        if not bio or len(bio) > 300:
            errors.append('Bio is required and must be under 300 characters.')
        if not description or len(description) < 50:
            errors.append('Description must be at least 50 characters.')
        if not price_str:
            errors.append('Price per hour is required.')
        else:
            try:
                price = float(price_str)
                if price < 100:
                    errors.append('Minimum price is ₹100 per hour.')
            except ValueError:
                errors.append('Price must be a valid number.')
        if not city:
            errors.append('City is required.')
        if not email or '@' not in email:
            errors.append('A valid email address is required.')
        if not phone or len(phone) < 10:
            errors.append('A valid phone number is required.')

        # ── Duplicate check ──
        if not errors:
            if Companion.query.filter_by(email=email).first():
                errors.append('An application with this email already exists.')

        # ── Handle photo upload ──
        photo_filename = None
        photo_file = request.files.get('photo')

        if photo_file and photo_file.filename:
            if not allowed_file(photo_file.filename):
                errors.append('Photo must be a JPG, PNG, or WEBP file.')
            else:
                photo_file.seek(0, 2)          # seek to end
                size_mb = photo_file.tell() / (1024 * 1024)
                photo_file.seek(0)             # reset
                if size_mb > MAX_PHOTO_MB:
                    errors.append(f'Photo must be smaller than {MAX_PHOTO_MB} MB.')
        else:
            errors.append('A profile photo is required.')

        # ── Save if clean ──
        if errors:
            return render_template('become_companion.html', errors=errors, form=request.form)

        # Save photo
        safe_name      = secure_filename(photo_file.filename)
        upload_folder  = os.path.join(current_app.root_path, 'static', 'uploads', 'companions')
        os.makedirs(upload_folder, exist_ok=True)

        import uuid
        ext            = safe_name.rsplit('.', 1)[1].lower()
        photo_filename = f'{uuid.uuid4().hex}.{ext}'
        photo_file.save(os.path.join(upload_folder, photo_filename))

        # Save to DB
        companion = Companion(
            full_name     = full_name,
            age           = int(age_str),
            gender        = gender,
            bio           = bio,
            description   = description,
            photo_filename= photo_filename,
            price_per_hour= float(price_str),
            city          = city,
            state         = state,
            email         = email,
            phone         = phone,
            status        = 'pending',
        )
        db.session.add(companion)
        db.session.commit()

        flash('Application submitted! We will review it within 48 hours.', 'success')
        return redirect(url_for('companion.become_companion_thanks'))

    return render_template('become_companion.html', errors=[], form={})


@companion_bp.route('/become-companion/thanks')
def become_companion_thanks():
    return render_template('become_companion_thanks.html')


# ── Admin: list all pending applications ────────────────────────────────────
@companion_bp.route('/admin/companions')
def admin_companions():
    if not session.get('is_admin'):
        return redirect(url_for('auth.login'))

    status = request.args.get('status', 'pending')
    companions = Companion.query.filter_by(status=status)\
                                .order_by(Companion.created_at.desc()).all()
    return render_template('admin/companions.html', companions=companions, status=status)


# ── Admin: approve or reject ─────────────────────────────────────────────────
@companion_bp.route('/admin/companions/<int:companion_id>/action', methods=['POST'])
def admin_companion_action(companion_id):
    if not session.get('is_admin'):
        return jsonify({'error': 'Unauthorized'}), 403

    companion = Companion.query.get_or_404(companion_id)
    action    = request.form.get('action')   # 'approve' or 'reject'

    if action == 'approve':
        companion.status = 'approved'
        flash(f'{companion.full_name} approved.', 'success')
    elif action == 'reject':
        companion.status = 'rejected'
        flash(f'{companion.full_name} rejected.', 'warning')

    db.session.commit()
    return redirect(url_for('companion.admin_companions'))