from dotenv import load_dotenv
load_dotenv()
import os
import sqlite3
import random
import smtplib
from email.mime.text import MIMEText
from datetime import datetime, timedelta
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify, g
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = 'campusvote_secret_key_2026'
app.config['DATABASE'] = os.path.join(os.path.dirname(__file__), 'database.db')
app.config['UPLOAD_FOLDER'] = os.path.join(os.path.dirname(__file__), 'static', 'uploads')

# ─── Email config (set via environment variables) ────────────────────
# Export these before running:
#   MAIL_USER=you@gmail.com
#   MAIL_PASS=your_app_password
app.config['MAIL_USER'] = os.environ.get('MAIL_USER', '')
app.config['MAIL_PASS'] = os.environ.get('MAIL_PASS', '')

# ─── Database Helpers ───────────────────────────────────────────────

def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(app.config['DATABASE'])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db

@app.teardown_appcontext
def close_db(exception):
    db = g.pop('db', None)
    if db is not None:
        db.close()

def init_db():
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    db = sqlite3.connect(app.config['DATABASE'])
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    db.executescript('''
        CREATE TABLE IF NOT EXISTS roles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            role_name TEXT UNIQUE NOT NULL
        );

        INSERT OR IGNORE INTO roles (role_name) VALUES ('admin'), ('class_teacher'), ('student');

        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            roll_number TEXT UNIQUE,
            username TEXT NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'student',
            department TEXT DEFAULT '',
            assigned_class TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS elections (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            election_category TEXT NOT NULL DEFAULT 'central',
            target_class TEXT DEFAULT '',
            nomination_start_date TEXT,
            nomination_end_date TEXT,
            election_start_date TEXT,
            election_end_date TEXT,
            result_declaration_date TEXT,
            status TEXT NOT NULL DEFAULT 'active',
            created_by INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (created_by) REFERENCES users(id)
        );

        CREATE TABLE IF NOT EXISTS nominations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            election_id INTEGER NOT NULL,
            position TEXT NOT NULL,
            nomination_type TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending',
            manifesto TEXT DEFAULT '',
            photo TEXT DEFAULT 'default.png',
            achievements TEXT DEFAULT '',
            rejection_reason TEXT DEFAULT '',
            applied_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (student_id) REFERENCES users(id),
            FOREIGN KEY (election_id) REFERENCES elections(id) ON DELETE CASCADE,
            UNIQUE(student_id, election_id, position)
        );

        CREATE TABLE IF NOT EXISTS certificates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nomination_id INTEGER NOT NULL,
            file_path TEXT NOT NULL,
            upload_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (nomination_id) REFERENCES nominations(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS candidates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            department TEXT NOT NULL,
            position TEXT NOT NULL,
            manifesto TEXT DEFAULT '',
            photo TEXT DEFAULT 'default.png',
            achievements TEXT DEFAULT '',
            election_id INTEGER NOT NULL,
            student_id INTEGER,
            FOREIGN KEY (election_id) REFERENCES elections(id) ON DELETE CASCADE,
            FOREIGN KEY (student_id) REFERENCES users(id)
        );

        CREATE TABLE IF NOT EXISTS votes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            candidate_id INTEGER NOT NULL,
            election_id INTEGER NOT NULL,
            position TEXT NOT NULL,
            voted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (candidate_id) REFERENCES candidates(id) ON DELETE CASCADE,
            FOREIGN KEY (election_id) REFERENCES elections(id) ON DELETE CASCADE,
            UNIQUE(user_id, election_id, position)
        );

        CREATE TABLE IF NOT EXISTS withdrawal_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nomination_id INTEGER NOT NULL,
            student_id INTEGER NOT NULL,
            reason TEXT DEFAULT '',
            status TEXT NOT NULL DEFAULT 'pending',
            admin_reason TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (nomination_id) REFERENCES nominations(id) ON DELETE CASCADE,
            FOREIGN KEY (student_id) REFERENCES users(id)
        );

        CREATE TABLE IF NOT EXISTS teachers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            teacher_id TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            email TEXT DEFAULT '',
            password TEXT NOT NULL,
            department TEXT DEFAULT '',
            assigned_class TEXT UNIQUE NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS otp_resets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT NOT NULL,
            otp TEXT NOT NULL,
            expires_at TEXT NOT NULL,
            used INTEGER NOT NULL DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    ''')

    # ── Safe migration: add rejection_reason if not present ──────────
    cols = [r[1] for r in db.execute("PRAGMA table_info(nominations)").fetchall()]
    if 'rejection_reason' not in cols:
        db.execute("ALTER TABLE nominations ADD COLUMN rejection_reason TEXT DEFAULT ''")

    # ── Safe migration: add campaign_video column to nominations ──────
    if 'campaign_video' not in cols:
        db.execute("ALTER TABLE nominations ADD COLUMN campaign_video TEXT DEFAULT ''")

    # ── Safe migration: add campaign_video column to candidates ───────
    cand_cols = [r[1] for r in db.execute("PRAGMA table_info(candidates)").fetchall()]
    if 'campaign_video' not in cand_cols:
        db.execute("ALTER TABLE candidates ADD COLUMN campaign_video TEXT DEFAULT ''")

    # ── Safe migration: add teacher_id column to teachers if not present ──
    t_cols = [r[1] for r in db.execute("PRAGMA table_info(teachers)").fetchall()]
    if 'teacher_id' not in t_cols:
        db.execute("ALTER TABLE teachers ADD COLUMN teacher_id TEXT DEFAULT ''")

    # ── Safe migration: add email column to users if not present ──────────
    u_cols = [r[1] for r in db.execute("PRAGMA table_info(users)").fetchall()]
    if 'email' not in u_cols:
        db.execute("ALTER TABLE users ADD COLUMN email TEXT DEFAULT ''")

    # ── Safe migration: update UNIQUE constraint to (student_id, election_id, position) ──
    # SQLite doesn't support DROP CONSTRAINT, so we check the index name and recreate if needed.
    indexes = db.execute("SELECT name, sql FROM sqlite_master WHERE type='index' AND tbl_name='nominations'").fetchall()
    old_constraint = any(
        idx['name'].startswith('sqlite_autoindex_nominations') or
        (idx['sql'] and 'UNIQUE' in idx['sql'].upper() and 'position' not in idx['sql'].lower())
        for idx in indexes
    )
    if old_constraint:
        # Recreate table preserving data with new constraint
        db.executescript('''
            PRAGMA foreign_keys = OFF;
            CREATE TABLE IF NOT EXISTS nominations_new (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL,
                election_id INTEGER NOT NULL,
                position TEXT NOT NULL,
                nomination_type TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                manifesto TEXT DEFAULT '',
                photo TEXT DEFAULT 'default.png',
                achievements TEXT DEFAULT '',
                rejection_reason TEXT DEFAULT '',
                applied_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (student_id) REFERENCES users(id),
                FOREIGN KEY (election_id) REFERENCES elections(id) ON DELETE CASCADE,
                UNIQUE(student_id, election_id, position)
            );
            INSERT OR IGNORE INTO nominations_new
                SELECT id, student_id, election_id, position, nomination_type, status,
                       manifesto, photo, achievements,
                       COALESCE(rejection_reason, ''), applied_date
                FROM nominations;
            DROP TABLE nominations;
            ALTER TABLE nominations_new RENAME TO nominations;
            PRAGMA foreign_keys = ON;
        ''')

    cursor = db.execute("SELECT COUNT(*) FROM users WHERE role = 'admin'")
    if cursor.fetchone()[0] == 0:
        db.execute(
            "INSERT INTO users (roll_number, username, password, role) VALUES (?, ?, ?, ?)",
            ('admin', 'Admin', generate_password_hash('admin123'), 'admin')
        )

    db.commit()
    db.close()

# ─── Auth Decorators ────────────────────────────────────────────────

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login first.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login first.', 'warning')
            return redirect(url_for('login'))
        if session.get('role') != 'admin':
            flash('Admin access required.', 'danger')
            return redirect(url_for('student_dashboard'))
        return f(*args, **kwargs)
    return decorated

def teacher_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'teacher_id' not in session:
            flash('Please login as a class teacher first.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

# ─── Time Helpers ───────────────────────────────────────────────────

def is_within_time(start_str, end_str):
    if not start_str or not end_str:
        return False
    try:
        now = datetime.now()
        start = datetime.fromisoformat(start_str)
        end = datetime.fromisoformat(end_str)
        return start <= now <= end
    except:
        return False

def is_nomination_open(start_str, end_str):
    """Like is_within_time but treats missing dates as open (admin didn't restrict)."""
    if not start_str or not end_str:
        return True   # no window set → nominations always open
    try:
        now = datetime.now()
        start = datetime.fromisoformat(start_str)
        end = datetime.fromisoformat(end_str)
        return start <= now <= end
    except:
        return True   # parse error → don't block student

def is_past(time_str):
    if not time_str:
        return False
    try:
        now = datetime.now()
        t = datetime.fromisoformat(time_str)
        return now >= t
    except:
        return False

def handle_photo_upload(req):
    if 'photo' not in req.files: return 'default.png'
    file = req.files['photo']
    if file.filename == '': return 'default.png'
    if file:
        filename = secure_filename(f"{datetime.now().strftime('%Y%m%d%H%M%S')}_{file.filename}")
        file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
        return filename
    return 'default.png'

def handle_certificates_upload(req, nom_id, db):
    cert_dir = os.path.join(app.config['UPLOAD_FOLDER'], 'certificates')
    os.makedirs(cert_dir, exist_ok=True)
    if 'certificates' not in req.files: return
    files = req.files.getlist('certificates')
    for file in files:
        if file and file.filename != '':
            filename = secure_filename(f"{datetime.now().strftime('%Y%m%d%H%M%S')}_{file.filename}")
            file.save(os.path.join(cert_dir, filename))
            db.execute("INSERT INTO certificates (nomination_id, file_path) VALUES (?, ?)", (nom_id, filename))

# ─── Campaign Video Upload Helper ───────────────────────────────────

ALLOWED_VIDEO_EXTENSIONS = {'mp4', 'mov', 'webm'}
MAX_VIDEO_SIZE_MB = 50  # 50 MB limit

def handle_video_upload(req):
    """
    Saves an optional campaign video from the request.
    Returns (filename, None) on success or (None, error_message) on failure.
    Returns (None, None) when no file was provided (field absent or empty).
    """
    if 'campaign_video' not in req.files:
        return None, None
    file = req.files['campaign_video']
    if not file or file.filename == '':
        return None, None

    ext = file.filename.rsplit('.', 1)[-1].lower() if '.' in file.filename else ''
    if ext not in ALLOWED_VIDEO_EXTENSIONS:
        return None, f"Invalid video format '.{ext}'. Allowed: mp4, mov, webm."

    # Check size by reading into memory (stream seek)
    file.seek(0, 2)          # seek to end
    size_bytes = file.tell()
    file.seek(0)             # rewind
    if size_bytes > MAX_VIDEO_SIZE_MB * 1024 * 1024:
        return None, f"Video exceeds the {MAX_VIDEO_SIZE_MB} MB size limit."

    video_dir = os.path.join(app.config['UPLOAD_FOLDER'], 'videos')
    os.makedirs(video_dir, exist_ok=True)
    filename = secure_filename(f"{datetime.now().strftime('%Y%m%d%H%M%S')}_{file.filename}")
    file.save(os.path.join(video_dir, filename))
    return filename, None

# ─── Deadline Timer Helper ──────────────────────────────────────────

def _build_deadlines(elections):
    """
    Given a list of election rows, return a JSON-serialisable list of
    upcoming deadline dicts: {label, iso} sorted by nearest first.
    Only future deadlines are included.
    """
    import json as _json
    now = datetime.now()
    items = []
    for e in elections:
        title = e['title']
        pairs = [
            ('Nom. start',  e['nomination_start_date']),
            ('Nom. end',    e['nomination_end_date']),
            ('Voting start', e['election_start_date']),
            ('Voting end',  e['election_end_date']),
            ('Results',     e['result_declaration_date']),
        ]
        for phase, ts in pairs:
            if not ts:
                continue
            try:
                dt = datetime.fromisoformat(ts)
            except Exception:
                continue
            if dt > now:
                items.append({
                    'label': f'{title} – {phase}',
                    'iso':   dt.isoformat(),
                })
    items.sort(key=lambda x: x['iso'])
    return _json.dumps(items)


# ─── OTP Helper ─────────────────────────────────────────────────────

def _send_otp_email(to_addr, otp):
    """Send OTP via Gmail SMTP. Returns (True, '') or (False, error_msg)."""
    mail_user = app.config.get('MAIL_USER', '')
    mail_pass = app.config.get('MAIL_PASS', '')
    if not mail_user or not mail_pass:
        return False, 'Email service not configured.'
    body = (
        f"Your CampusVote password reset OTP is:\n\n"
        f"  {otp}\n\n"
        f"This code expires in 5 minutes. Do not share it with anyone."
    )
    msg = MIMEText(body)
    msg['Subject'] = 'CampusVote – Password Reset OTP'
    msg['From']    = mail_user
    msg['To']      = to_addr
    try:
        with smtplib.SMTP_SSL('smtp.gmail.com', 465) as smtp:
            smtp.login(mail_user, mail_pass)
            smtp.sendmail(mail_user, to_addr, msg.as_string())
        return True, ''
    except Exception as e:
        return False, str(e)


# ─── Routes: Registration OTP ────────────────────────────────────────

@app.route('/send-registration-otp', methods=['POST'])
def send_registration_otp():
    """Send an OTP to verify an email address during registration."""
    email       = request.form.get('email', '').strip().lower()
    reg_type    = request.form.get('reg_type', 'student')   # 'student' or 'teacher'

    if not email or '@' not in email:
        return jsonify({'success': False, 'message': 'Please enter a valid email address.'}), 400

    db = get_db()

    # Check if email is already registered
    if reg_type == 'teacher':
        if db.execute("SELECT id FROM teachers WHERE email = ?", (email,)).fetchone():
            return jsonify({'success': False, 'message': 'An account with this email already exists.'}), 409
    else:
        if db.execute("SELECT id FROM users WHERE email = ? AND email != ''", (email,)).fetchone():
            return jsonify({'success': False, 'message': 'An account with this email already exists.'}), 409

    # Invalidate any previous unused OTPs for this email
    db.execute("UPDATE otp_resets SET used = 1 WHERE email = ? AND used = 0", (email,))

    otp        = str(random.randint(100000, 999999))
    expires_at = (datetime.now() + timedelta(minutes=10)).isoformat()
    db.execute(
        "INSERT INTO otp_resets (email, otp, expires_at) VALUES (?, ?, ?)",
        (email, otp, expires_at)
    )
    db.commit()

    # Reuse the existing email helper with a registration-specific message
    mail_user = app.config.get('MAIL_USER', '')
    mail_pass = app.config.get('MAIL_PASS', '')
    if not mail_user or not mail_pass:
        return jsonify({'success': False, 'message': 'Email service not configured. Contact admin.'}), 500

    body = (
        f"Your CampusVote registration OTP is:\n\n"
        f"  {otp}\n\n"
        f"This code expires in 10 minutes. Do not share it with anyone."
    )
    from email.mime.text import MIMEText as _MIMEText
    import smtplib as _smtplib
    msg = _MIMEText(body)
    msg['Subject'] = 'CampusVote – Email Verification OTP'
    msg['From']    = mail_user
    msg['To']      = email
    try:
        with _smtplib.SMTP_SSL('smtp.gmail.com', 465) as smtp:
            smtp.login(mail_user, mail_pass)
            smtp.sendmail(mail_user, email, msg.as_string())
    except Exception as e:
        return jsonify({'success': False, 'message': f'Could not send email: {e}'}), 500

    return jsonify({'success': True, 'message': 'OTP sent to your email. Check your inbox.'})


@app.route('/verify-registration-otp', methods=['POST'])
def verify_registration_otp():
    """Verify the registration OTP and store a short-lived session token."""
    email    = request.form.get('email', '').strip().lower()
    otp      = request.form.get('otp', '').strip()
    reg_type = request.form.get('reg_type', 'student')

    if not email or not otp:
        return jsonify({'success': False, 'message': 'Email and OTP are required.'}), 400

    db  = get_db()
    row = db.execute(
        "SELECT * FROM otp_resets WHERE email = ? AND otp = ? AND used = 0 ORDER BY id DESC LIMIT 1",
        (email, otp)
    ).fetchone()

    if not row:
        return jsonify({'success': False, 'message': 'Invalid OTP. Please try again.'}), 400

    if datetime.now() > datetime.fromisoformat(row['expires_at']):
        return jsonify({'success': False, 'message': 'OTP has expired. Please request a new one.'}), 400

    # Mark OTP as used
    db.execute("UPDATE otp_resets SET used = 1 WHERE id = ?", (row['id'],))
    db.commit()

    # Store a short-lived verification token in session
    session[f'reg_verified_{reg_type}'] = email

    return jsonify({'success': True, 'message': 'Email verified successfully!'})


# ─── Routes: Forgot Password ─────────────────────────────────────────

@app.route('/forgot-password', methods=['POST'])
def forgot_password():
    email = request.form.get('email', '').strip().lower()
    if not email or '@' not in email:
        return jsonify({'success': False, 'message': 'Please enter a valid email address.'}), 400

    db = get_db()
    # Check students table then teachers — don't reveal which one matched
    student = db.execute("SELECT id FROM users  WHERE email = ? AND role = 'student'", (email,)).fetchone()
    teacher = db.execute("SELECT id FROM teachers WHERE email = ?", (email,)).fetchone()

    if not student and not teacher:
        # Generic message — don't reveal whether email exists
        return jsonify({'success': False, 'message': 'No account found with that email address.'}), 404

    # Invalidate any previous unused OTPs for this email
    db.execute("UPDATE otp_resets SET used = 1 WHERE email = ? AND used = 0", (email,))

    otp        = str(random.randint(100000, 999999))
    expires_at = (datetime.now() + timedelta(minutes=5)).isoformat()
    db.execute(
        "INSERT INTO otp_resets (email, otp, expires_at) VALUES (?, ?, ?)",
        (email, otp, expires_at)
    )
    db.commit()

    ok, err = _send_otp_email(email, otp)
    if not ok:
        return jsonify({'success': False, 'message': f'Could not send email: {err}'}), 500

    return jsonify({'success': True, 'message': 'OTP sent to your email. Check your inbox.'})


@app.route('/verify-otp', methods=['POST'])
def verify_otp():
    email = request.form.get('email', '').strip().lower()
    otp   = request.form.get('otp', '').strip()

    if not email or not otp:
        return jsonify({'success': False, 'message': 'Email and OTP are required.'}), 400

    db  = get_db()
    row = db.execute(
        "SELECT * FROM otp_resets WHERE email = ? AND otp = ? AND used = 0 ORDER BY id DESC LIMIT 1",
        (email, otp)
    ).fetchone()

    if not row:
        return jsonify({'success': False, 'message': 'Invalid OTP. Please try again.'}), 400

    if datetime.now() > datetime.fromisoformat(row['expires_at']):
        return jsonify({'success': False, 'message': 'OTP has expired. Please request a new one.'}), 400

    # Mark OTP as used so it can't be replayed
    db.execute("UPDATE otp_resets SET used = 1 WHERE id = ?", (row['id'],))
    db.commit()

    # Store a short-lived reset token in session
    session['pwd_reset_email']   = email
    session['pwd_reset_verified'] = True

    return jsonify({'success': True, 'message': 'OTP verified.'})


@app.route('/reset-password', methods=['POST'])
def reset_password():
    if not session.get('pwd_reset_verified'):
        return jsonify({'success': False, 'message': 'Unauthorized. Please verify OTP first.'}), 403

    email    = session.get('pwd_reset_email', '')
    new_pass = request.form.get('new_password', '')
    confirm  = request.form.get('confirm_password', '')

    if not new_pass or len(new_pass) < 6:
        return jsonify({'success': False, 'message': 'Password must be at least 6 characters.'}), 400

    if new_pass != confirm:
        return jsonify({'success': False, 'message': 'Passwords do not match.'}), 400

    db   = get_db()
    hashed = generate_password_hash(new_pass)

    # Update whichever table holds this email
    db.execute("UPDATE users    SET password = ? WHERE email = ? AND role = 'student'", (hashed, email))
    db.execute("UPDATE teachers SET password = ? WHERE email = ?", (hashed, email))
    db.commit()

    # Clear reset session keys
    session.pop('pwd_reset_email',    None)
    session.pop('pwd_reset_verified', None)

    return jsonify({'success': True, 'message': 'Password updated successfully!'})


# ─── Routes: Public ─────────────────────────────────────────────────

@app.route('/')
def landing():
    db = get_db()
    # Fetch all elections ordered by most recent, limit to 8 for the slider
    elections = db.execute(
        """SELECT id, title, election_category, status,
                  election_start_date, election_end_date,
                  nomination_start_date, nomination_end_date,
                  result_declaration_date
           FROM elections
           ORDER BY created_at DESC
           LIMIT 8"""
    ).fetchall()
    return render_template('landing.html', elections=elections)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        login_type = request.form.get('login_type', 'student')
        password   = request.form.get('password', '')

        # ── Teacher login ────────────────────────────────────────────
        if login_type == 'teacher':
            teacher_id = request.form.get('teacher_id', '').strip()
            db = get_db()
            teacher = db.execute(
                "SELECT * FROM teachers WHERE teacher_id = ?", (teacher_id,)
            ).fetchone()

            if teacher and check_password_hash(teacher['password'], password):
                session['teacher_id']     = teacher['id']
                session['teacher_tid']    = teacher['teacher_id']
                session['teacher_name']   = teacher['name']
                session['teacher_email']  = teacher['email']
                session['assigned_class'] = teacher['assigned_class']
                session['role']           = 'class_teacher'
                return redirect(url_for('class_teacher_dashboard'))

            flash('Invalid Teacher ID or password.', 'danger')
            return redirect(url_for('login', tab='teacher'))

        # ── Student / Admin login ────────────────────────────────────
        roll_number = request.form.get('roll_number', '').strip()
        db   = get_db()
        user = db.execute(
            "SELECT * FROM users WHERE roll_number = ?", (roll_number,)
        ).fetchone()

        if user and check_password_hash(user['password'], password):
            if login_type == 'admin' and user['role'] != 'admin':
                flash('You do not have admin privileges.', 'danger')
                return redirect(url_for('login'))
            if login_type == 'student' and user['role'] != 'student':
                flash('Please login using the correct role tab.', 'danger')
                return redirect(url_for('login'))

            session['user_id']       = user['id']
            session['username']      = user['username']
            session['role']          = user['role']
            session['roll_number']   = user['roll_number']
            session['assigned_class'] = user['assigned_class']

            if user['role'] == 'admin':
                return redirect(url_for('admin_dashboard'))
            elif user['role'] == 'class_teacher':
                return redirect(url_for('class_teacher_dashboard'))
            return redirect(url_for('student_dashboard'))

        flash('Invalid credentials.', 'danger')
        return redirect(url_for('login'))

    # Pass active tab hint so JS can pre-select the right tab on redirect
    active_tab = request.args.get('tab', 'student')
    return render_template('login.html', active_tab=active_tab)


# ── Legacy redirect: /teacher/login → /login?tab=teacher ────────────
@app.route('/teacher/login')
def teacher_login():
    return redirect(url_for('login', tab='teacher'))

@app.route('/register', methods=['POST'])
def register():
    roll_number    = request.form.get('roll_number', '').strip()
    username       = request.form.get('username', '').strip()
    email          = request.form.get('email', '').strip().lower()
    password       = request.form.get('password', '')
    department     = request.form.get('department', '').strip()
    assigned_class = request.form.get('assigned_class', '').strip()

    if not roll_number or not username or not email or not password or not assigned_class:
        flash('All fields are required.', 'danger')
        return redirect(url_for('login'))

    if '@' not in email:
        flash('Please enter a valid email address.', 'danger')
        return redirect(url_for('login'))

    # Ensure the email was OTP-verified in this session
    if session.get('reg_verified_student') != email:
        flash('Email not verified. Please complete OTP verification first.', 'danger')
        return redirect(url_for('login'))

    db = get_db()
    if db.execute("SELECT id FROM users WHERE roll_number = ?", (roll_number,)).fetchone():
        flash('Roll number already registered.', 'warning')
        return redirect(url_for('login'))

    if db.execute("SELECT id FROM users WHERE email = ? AND email != ''", (email,)).fetchone():
        flash('An account with this email already exists.', 'warning')
        return redirect(url_for('login'))

    db.execute(
        "INSERT INTO users (roll_number, username, email, password, role, department, assigned_class) VALUES (?, ?, ?, ?, 'student', ?, ?)",
        (roll_number, username, email, generate_password_hash(password), department, assigned_class)
    )
    db.commit()

    # Clear the registration verification token
    session.pop('reg_verified_student', None)

    flash('Registration successful! Please login.', 'success')
    return redirect(url_for('login'))

@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out.', 'info')
    return redirect(url_for('landing'))

# ─── Routes: Admin ──────────────────────────────────────────────────

@app.route('/admin/dashboard')
@admin_required
def admin_dashboard():
    db = get_db()
    elections = db.execute("SELECT * FROM elections WHERE election_category='central' ORDER BY created_at DESC").fetchall()
    nominations = db.execute("SELECT * FROM nominations").fetchall()
    pending_noms = sum(1 for n in nominations if n['status'] == 'pending')

    return render_template('admin_dashboard.html',
                           elections=elections,
                           total_elections=len(elections),
                           pending_nominations=pending_noms,
                           total_students=db.execute("SELECT COUNT(*) FROM users WHERE role='student'").fetchone()[0],
                           total_votes=db.execute("SELECT COUNT(*) FROM votes").fetchone()[0],
                           deadlines_json=_build_deadlines(elections))

@app.route('/admin/manage-elections')
@admin_required
def admin_manage_elections():
    db = get_db()
    elections = db.execute("SELECT * FROM elections WHERE election_category='central' ORDER BY created_at DESC").fetchall()
    return render_template('admin_manage_elections.html', elections=elections)

@app.route('/admin/create-election', methods=['POST'])
@admin_required
def admin_create_election():
    title = request.form.get('title')
    nom_start = request.form.get('nomination_start_date')
    nom_end = request.form.get('nomination_end_date')
    elec_start = request.form.get('election_start_date')
    elec_end = request.form.get('election_end_date')
    res_date = request.form.get('result_declaration_date')
    
    db = get_db()
    db.execute('''
        INSERT INTO elections (title, election_category, nomination_start_date, nomination_end_date, 
                               election_start_date, election_end_date, result_declaration_date, created_by)
        VALUES (?, 'central', ?, ?, ?, ?, ?, ?)
    ''', (title, nom_start, nom_end, elec_start, elec_end, res_date, session['user_id']))
    db.commit()
    flash('Election created.', 'success')
    return redirect(url_for('admin_manage_elections'))

@app.route('/admin/delete-elections', methods=['POST'])
@admin_required
def admin_delete_elections():
    election_ids = request.form.getlist('election_ids')
    if not election_ids:
        flash('No elections selected for deletion.', 'warning')
        return redirect(url_for('admin_manage_elections'))
    
    db = get_db()
    try:
        # SQLite foreign keys must be explicitly enabled for ON DELETE CASCADE to work
        db.execute("PRAGMA foreign_keys = ON")
        for eid in election_ids:
            db.execute("DELETE FROM elections WHERE id = ?", (eid,))
        db.commit()
        flash(f'Successfully deleted {len(election_ids)} election(s) and all related data.', 'success')
    except sqlite3.Error as e:
        db.rollback()
        flash(f'Error deleting elections: {str(e)}', 'danger')
        
    return redirect(url_for('admin_manage_elections'))

@app.route('/admin/nomination-control')
@app.route('/admin/nomination-control/<role>')
@admin_required
def admin_nomination_control(role=None):
    db = get_db()
    
    # Extract unique roles and counts for selection view
    roles_data = db.execute('''
        SELECT position, COUNT(*) as count 
        FROM nominations n
        JOIN elections e ON n.election_id = e.id
        WHERE e.election_category = 'central'
        GROUP BY position
    ''').fetchall()

    if not role:
        # Fetch withdrawal requests (needed globally or in selection view)
        withdrawal_reqs = db.execute('''
            SELECT wr.*, u.username, u.roll_number, e.title as election_title, n.position, n.status as nomination_status
            FROM withdrawal_requests wr
            JOIN nominations n ON wr.nomination_id = n.id
            JOIN users u ON n.student_id = u.id
            JOIN elections e ON n.election_id = e.id
            ORDER BY wr.created_at DESC
        ''').fetchall()

        # Always needed for the "Nominate Student Directly" modal
        elections = db.execute("SELECT * FROM elections WHERE election_category='central'").fetchall()
        students  = db.execute("SELECT * FROM users WHERE role='student'").fetchall()
        
        return render_template('admin_nomination_control.html', 
                               roles=roles_data, 
                               selection_view=True,
                               withdrawal_requests=withdrawal_reqs,
                               elections=elections,
                               students=students)

    # Filtered view logic
    noms = db.execute('''
        SELECT n.*, u.username, u.roll_number, u.department, e.title as election_title 
        FROM nominations n
        JOIN users u ON n.student_id = u.id
        JOIN elections e ON n.election_id = e.id
        WHERE e.election_category = 'central' AND n.position = ?
        ORDER BY n.applied_date DESC
    ''', (role,)).fetchall()

    elections = db.execute("SELECT * FROM elections WHERE election_category='central'").fetchall()
    students = db.execute("SELECT * FROM users WHERE role='student'").fetchall()
    pending_self = sum(1 for n in noms if n['status'] == 'pending' and n['nomination_type'] == 'self')
    
    return render_template('admin_nomination_control.html', 
                           nominations=noms, 
                           elections=elections,
                           students=students, 
                           pending_self=pending_self,
                           selected_role=role, 
                           selection_view=False)

@app.route('/admin/nomination/<int:nom_id>/<action>', methods=['POST'])
@admin_required
def admin_handle_nomination(nom_id, action):
    if action not in ['approve', 'reject']: return redirect(url_for('admin_nomination_control'))
    db = get_db()
    status = 'approved' if action == 'approve' else 'rejected'

    if status == 'rejected':
        rejection_reason = request.form.get('rejection_reason', '').strip()
        db.execute("UPDATE nominations SET status = ?, rejection_reason = ? WHERE id = ?",
                   (status, rejection_reason, nom_id))
    else:
        db.execute("UPDATE nominations SET status = ? WHERE id = ?", (status, nom_id))
        nom = db.execute("SELECT * FROM nominations WHERE id = ?", (nom_id,)).fetchone()
        user = db.execute("SELECT * FROM users WHERE id = ?", (nom['student_id'],)).fetchone()
        # Avoid duplicate candidate entries
        existing_candidate = db.execute(
            "SELECT id FROM candidates WHERE student_id = ? AND election_id = ? AND position = ?",
            (user['id'], nom['election_id'], nom['position'])
        ).fetchone()
        if not existing_candidate:
            db.execute(
                "INSERT INTO candidates (name, department, position, manifesto, photo, achievements, election_id, student_id, campaign_video) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (user['username'], user['department'], nom['position'], nom['manifesto'], nom['photo'], nom['achievements'], nom['election_id'], user['id'], nom['campaign_video'] if 'campaign_video' in nom.keys() else '')
            )
    db.commit()
    flash(f'Nomination {status}.', 'success')
    return redirect(url_for('admin_nomination_control'))

@app.route('/admin/nominate-student', methods=['POST'])
@admin_required
def admin_nominate_student():
    student_id = request.form.get('student_id')
    election_id = request.form.get('election_id')
    position = request.form.get('position', 'President')
    achievements = request.form.get('achievements', '')
    photo_filename = handle_photo_upload(request)

    db = get_db()
    try:
        cursor = db.execute('''
            INSERT INTO nominations (student_id, election_id, position, nomination_type, status, photo, achievements)
            VALUES (?, ?, ?, 'admin', 'approved', ?, ?)
        ''', (student_id, election_id, position, photo_filename, achievements))
        nom_id = cursor.lastrowid
        handle_certificates_upload(request, nom_id, db)

        user = db.execute("SELECT * FROM users WHERE id = ?", (student_id,)).fetchone()
        db.execute(
            "INSERT INTO candidates (name, department, position, photo, achievements, election_id, student_id, campaign_video) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (user['username'], user['department'], position, photo_filename, achievements, election_id, student_id, '')
        )
        db.commit()
        flash('Student nominated and approved.', 'success')
    except sqlite3.IntegrityError:
        flash('Student already nominated for this position in this election.', 'warning')
    return redirect(url_for('admin_nomination_control'))

@app.route('/admin/election/<int:elec_id>/edit-dates', methods=['POST'])
@admin_required
def admin_edit_election_dates(elec_id):
    nom_start  = request.form.get('nomination_start_date', '').strip() or None
    nom_end    = request.form.get('nomination_end_date',   '').strip() or None
    elec_start = request.form.get('election_start_date',  '').strip() or None
    elec_end   = request.form.get('election_end_date',    '').strip() or None
    result_dt  = request.form.get('result_declaration_date', '').strip() or None

    db = get_db()
    db.execute('''
        UPDATE elections
        SET nomination_start_date   = ?,
            nomination_end_date     = ?,
            election_start_date     = ?,
            election_end_date       = ?,
            result_declaration_date = ?
        WHERE id = ?
    ''', (nom_start, nom_end, elec_start, elec_end, result_dt, elec_id))
    db.commit()
    flash('Election dates updated successfully.', 'success')
    return redirect(url_for('admin_manage_elections'))


@app.route('/admin/election/<int:elec_id>/publish', methods=['POST'])
@admin_required
def admin_publish_results(elec_id):
    db = get_db()
    now_str = datetime.now().isoformat()
    db.execute("UPDATE elections SET result_declaration_date = ? WHERE id = ?", (now_str, elec_id))
    db.commit()
    flash('Results published.', 'success')
    return redirect(url_for('admin_manage_elections'))

@app.route('/admin/withdrawal-request/<int:req_id>/approve', methods=['POST'])
@admin_required
def approve_withdrawal(req_id):
    db = get_db()
    req = db.execute("SELECT * FROM withdrawal_requests WHERE id = ?", (req_id,)).fetchone()
    
    if not req:
        flash('Withdrawal request not found.', 'danger')
        return redirect(url_for('admin_nomination_control'))
    
    if req['status'].lower() != 'pending':
        flash('This request has already been processed.', 'warning')
        return redirect(url_for('admin_nomination_control'))

    # Update withdrawal request: status = "Approved"
    db.execute("UPDATE withdrawal_requests SET status = 'Approved' WHERE id = ?", (req_id,))
    
    # Update nomination status: status = "Withdrawn"
    db.execute("UPDATE nominations SET status = 'Withdrawn' WHERE id = ?", (req['nomination_id'],))
    
    # Remove from candidates
    nom = db.execute("SELECT * FROM nominations WHERE id = ?", (req['nomination_id'],)).fetchone()
    if nom:
        db.execute("DELETE FROM candidates WHERE student_id = ? AND election_id = ? AND position = ?",
                   (nom['student_id'], nom['election_id'], nom['position']))
    
    db.commit()
    flash('Withdrawal request Approved and candidate removed.', 'success')
    return redirect(url_for('admin_nomination_control'))

@app.route('/admin/withdrawal-request/<int:req_id>/reject', methods=['POST'])
@admin_required
def reject_withdrawal(req_id):
    db = get_db()
    admin_reason = request.form.get('admin_reason', '').strip()
    
    req = db.execute("SELECT * FROM withdrawal_requests WHERE id = ?", (req_id,)).fetchone()
    if not req:
        flash('Withdrawal request not found.', 'danger')
        return redirect(url_for('admin_nomination_control'))
        
    if req['status'].lower() != 'pending':
        flash('This request has already been processed.', 'warning')
        return redirect(url_for('admin_nomination_control'))

    db.execute("UPDATE withdrawal_requests SET status = 'Rejected', admin_reason = ? WHERE id = ?",
               (admin_reason, req_id))
    db.commit()
    flash('Withdrawal request Rejected.', 'info')
    return redirect(url_for('admin_nomination_control'))

# ─── Routes: Class Teacher Auth ─────────────────────────────────────

@app.route('/teacher/register', methods=['GET', 'POST'])
def teacher_register():
    if request.method == 'POST':
        teacher_id     = request.form.get('teacher_id', '').strip()
        name           = request.form.get('name', '').strip()
        email          = request.form.get('email', '').strip().lower()
        password       = request.form.get('password', '')
        department     = request.form.get('department', '').strip()
        assigned_class = request.form.get('assigned_class', '').strip()

        if not teacher_id or not name or not email or not password or not assigned_class:
            flash('All required fields must be filled.', 'danger')
            return redirect(url_for('teacher_register'))

        if '@' not in email or '.' not in email.split('@')[-1]:
            flash('Please enter a valid email address.', 'danger')
            return redirect(url_for('teacher_register'))

        # Ensure the email was OTP-verified in this session
        if session.get('reg_verified_teacher') != email:
            flash('Email not verified. Please complete OTP verification first.', 'danger')
            return redirect(url_for('teacher_register'))

        db = get_db()
        if db.execute("SELECT id FROM teachers WHERE teacher_id = ?", (teacher_id,)).fetchone():
            flash(f'Teacher ID "{teacher_id}" is already taken. Choose a different one.', 'warning')
            return redirect(url_for('teacher_register'))

        if db.execute("SELECT id FROM teachers WHERE assigned_class = ?", (assigned_class,)).fetchone():
            flash(f'Class "{assigned_class}" already has an assigned teacher.', 'warning')
            return redirect(url_for('teacher_register'))

        if db.execute("SELECT id FROM teachers WHERE email = ?", (email,)).fetchone():
            flash('An account with this email already exists.', 'warning')
            return redirect(url_for('teacher_register'))

        db.execute(
            "INSERT INTO teachers (teacher_id, name, email, password, department, assigned_class) VALUES (?, ?, ?, ?, ?, ?)",
            (teacher_id, name, email, generate_password_hash(password), department, assigned_class)
        )
        db.commit()

        # Clear the registration verification token
        session.pop('reg_verified_teacher', None)

        flash(f'Registration successful! Your Teacher ID is {teacher_id}. Please login.', 'success')
        return redirect(url_for('login', tab='teacher'))

    return render_template('teacher_register.html')


@app.route('/teacher/logout')
def teacher_logout():
    session.pop('teacher_id', None)
    session.pop('teacher_name', None)
    session.pop('teacher_email', None)
    session.pop('assigned_class', None)
    session.pop('role', None)
    flash('Logged out successfully.', 'info')
    return redirect(url_for('login', tab='teacher'))


# ─── Routes: Class Teacher ──────────────────────────────────────────

@app.route('/teacher/dashboard')
@teacher_required
def class_teacher_dashboard():
    db = get_db()
    my_class = session.get('assigned_class')
    elections = db.execute("SELECT * FROM elections WHERE election_category='class' AND target_class=?", (my_class,)).fetchall()
    return render_template('class_teacher_dashboard.html', elections=elections, my_class=my_class,
                           deadlines_json=_build_deadlines(elections))

@app.route('/teacher/create-cr-election', methods=['POST'])
@teacher_required
def teacher_create_cr_election():
    title = request.form.get('title')
    nom_start = request.form.get('nomination_start_date')
    nom_end = request.form.get('nomination_end_date')
    elec_start = request.form.get('election_start_date')
    elec_end = request.form.get('election_end_date')
    res_date = request.form.get('result_declaration_date')
    my_class = session.get('assigned_class')
    
    db = get_db()
    db.execute('''
        INSERT INTO elections (title, election_category, target_class, nomination_start_date, nomination_end_date, 
                               election_start_date, election_end_date, result_declaration_date, created_by)
        VALUES (?, 'class', ?, ?, ?, ?, ?, ?, ?)
    ''', (title, my_class, nom_start, nom_end, elec_start, elec_end, res_date, session['teacher_id']))
    db.commit()
    flash('CR Election created.', 'success')
    return redirect(url_for('class_teacher_dashboard'))

@app.route('/teacher/cr-election/<int:elec_id>')
@teacher_required
def cr_election_manage(elec_id):
    db = get_db()
    # Teachers own elections via target_class matching their assigned_class
    election = db.execute(
        "SELECT * FROM elections WHERE id = ? AND target_class = ?",
        (elec_id, session.get('assigned_class'))
    ).fetchone()
    if not election:
        return redirect(url_for('class_teacher_dashboard'))
    noms = db.execute('''
        SELECT n.*, u.username, u.roll_number 
        FROM nominations n JOIN users u ON n.student_id = u.id 
        WHERE n.election_id = ?
    ''', (elec_id,)).fetchall()
    # Students belonging to this class for the nomination modal
    class_students = db.execute(
        "SELECT id, username, roll_number FROM users WHERE role='student' AND assigned_class=? ORDER BY username",
        (election['target_class'],)
    ).fetchall()
    return render_template('cr_election_manage.html', election=election, nominations=noms, class_students=class_students)

@app.route('/teacher/nomination/<int:nom_id>/<action>', methods=['POST'])
@teacher_required
def teacher_handle_nomination(nom_id, action):
    if action not in ['approve', 'reject']: return redirect(url_for('class_teacher_dashboard'))
    db = get_db()
    # Verify the nomination belongs to an election in this teacher's class
    nom = db.execute('''
        SELECT n.* FROM nominations n 
        JOIN elections e ON n.election_id = e.id 
        WHERE n.id = ? AND e.target_class = ?
    ''', (nom_id, session.get('assigned_class'))).fetchone()
    if not nom: return redirect(url_for('class_teacher_dashboard'))

    status = 'approved' if action == 'approve' else 'rejected'
    db.execute("UPDATE nominations SET status = ? WHERE id = ?", (status, nom_id))
    
    if status == 'approved':
        user = db.execute("SELECT * FROM users WHERE id = ?", (nom['student_id'],)).fetchone()
        db.execute(
            "INSERT INTO candidates (name, department, position, manifesto, photo, achievements, election_id, student_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (user['username'], user['department'], nom['position'], nom['manifesto'], nom['photo'], nom['achievements'], nom['election_id'], user['id'])
        )
    db.commit()
    flash(f'Nomination {status}.', 'success')
    return redirect(url_for('cr_election_manage', elec_id=nom['election_id']))

@app.route('/teacher/nominate-student', methods=['POST'])
@teacher_required
def teacher_nominate_student():
    roll_number = request.form.get('student_id') # Form field is named student_id but teacher enters roll_number
    election_id = request.form.get('election_id')
    position = request.form.get('position', 'CR1')
    achievements = request.form.get('achievements', '')
    photo_filename = handle_photo_upload(request)

    db = get_db()
    # Find student by roll_number
    student = db.execute("SELECT id FROM users WHERE roll_number = ? AND role = 'student'", (roll_number,)).fetchone()
    if not student:
        flash('Student not found.', 'danger')
        return redirect(url_for('cr_election_manage', elec_id=election_id))
    
    student_id = student['id']
    # Verify election belongs to this teacher's class
    e = db.execute(
        "SELECT id FROM elections WHERE id = ? AND target_class = ?",
        (election_id, session.get('assigned_class'))
    ).fetchone()
    if not e: return redirect(url_for('class_teacher_dashboard'))

    try:
        cursor = db.execute('''
            INSERT INTO nominations (student_id, election_id, position, nomination_type, status, photo, achievements)
            VALUES (?, ?, ?, 'teacher', 'approved', ?, ?)
        ''', (student_id, election_id, position, photo_filename, achievements))
        nom_id = cursor.lastrowid
        handle_certificates_upload(request, nom_id, db)

        user = db.execute("SELECT * FROM users WHERE id = ?", (student_id,)).fetchone()
        db.execute(
            "INSERT INTO candidates (name, department, position, photo, achievements, election_id, student_id) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (user['username'], user['department'], position, photo_filename, achievements, election_id, student_id)
        )
        db.commit()
        flash('Student directly nominated as candidate.', 'success')
    except sqlite3.IntegrityError:
        flash('Student already nominated.', 'warning')
    return redirect(url_for('cr_election_manage', elec_id=election_id))

@app.route('/teacher/election/<int:elec_id>/publish', methods=['POST'])
@teacher_required
def teacher_publish_results(elec_id):
    db = get_db()
    now_str = datetime.now().isoformat()
    db.execute(
        "UPDATE elections SET result_declaration_date = ? WHERE id = ? AND target_class = ?",
        (now_str, elec_id, session.get('assigned_class'))
    )
    db.commit()
    flash('Results published.', 'success')
    return redirect(url_for('cr_election_manage', elec_id=elec_id))

# ─── Routes: Student ────────────────────────────────────────────────

@app.route('/student/dashboard')
@login_required
def student_dashboard():
    db = get_db()
    my_class = session.get('assigned_class')
    elections = db.execute('''
        SELECT * FROM elections 
        WHERE election_category = 'central' OR target_class = ?
        ORDER BY created_at DESC
    ''', (my_class,)).fetchall()

    e_data = []
    for e in elections:
        vote = db.execute("SELECT id FROM votes WHERE user_id = ? AND election_id = ?", (session['user_id'], e['id'])).fetchone()
        nom = db.execute("SELECT status FROM nominations WHERE student_id = ? AND election_id = ?", (session['user_id'], e['id'])).fetchone()
        
        can_vote = is_within_time(e['election_start_date'], e['election_end_date'])
        can_nominate = is_nomination_open(e['nomination_start_date'], e['nomination_end_date'])
        results_out = is_past(e['result_declaration_date'])

        e_data.append({
            'id': e['id'], 'title': e['title'],
            'status': e['status'], 'voted': bool(vote),
            'nomination_status': nom['status'] if nom else None,
            'can_vote': can_vote, 'can_nominate': can_nominate, 'results_out': results_out,
            'elec_start': e['election_start_date'], 'elec_end': e['election_end_date'],
            'election_category': e['election_category'],
            'start_date': e['election_start_date'][:10] if e['election_start_date'] else '',
            'end_date': e['election_end_date'][:10] if e['election_end_date'] else '',
        })

    total_elections = len(elections)
    votes_cast = db.execute("SELECT COUNT(*) FROM votes WHERE user_id = ?", (session['user_id'],)).fetchone()[0]
    active_elections = sum(1 for e in elections if e['status'] == 'active')

    return render_template('student_dashboard.html',
                           elections=e_data,
                           total_elections=total_elections,
                           votes_cast=votes_cast,
                           active_elections=active_elections,
                           deadlines_json=_build_deadlines(elections))

@app.route('/student/nominate/<int:elec_id>', methods=['GET', 'POST'])
@login_required
def student_nominate(elec_id):
    db = get_db()
    e = db.execute("SELECT * FROM elections WHERE id=?", (elec_id,)).fetchone()
    if not is_nomination_open(e['nomination_start_date'], e['nomination_end_date']):
        flash('Nomination window is closed.', 'danger')
        return redirect(url_for('student_dashboard'))
    
    if request.method == 'POST':
        position = request.form.get('position', 'President')
        manifesto = request.form.get('manifesto', '')
        achievements = request.form.get('achievements', '')
        photo_filename = handle_photo_upload(request)
        video_filename, video_error = handle_video_upload(request)
        if video_error:
            flash(video_error, 'danger')
            return redirect(url_for('student_nominate', elec_id=elec_id))
        try:
            cursor = db.execute('''
                INSERT INTO nominations (student_id, election_id, position, nomination_type, status, manifesto, photo, achievements, campaign_video)
                VALUES (?, ?, ?, 'self', 'pending', ?, ?, ?, ?)
            ''', (session['user_id'], elec_id, position, manifesto, photo_filename, achievements, video_filename or ''))
            nom_id = cursor.lastrowid
            handle_certificates_upload(request, nom_id, db)
            db.commit()
            flash('Nomination submitted successfully!', 'success')
            return redirect(url_for('student_dashboard'))
        except sqlite3.IntegrityError:
            flash('You have already applied for this position in this election.', 'warning')
            return redirect(url_for('student_dashboard'))
        except Exception as ex:
            # Fallback: try without campaign_video column (handles missing column gracefully)
            try:
                db.rollback()
                cursor = db.execute('''
                    INSERT INTO nominations (student_id, election_id, position, nomination_type, status, manifesto, photo, achievements)
                    VALUES (?, ?, ?, 'self', 'pending', ?, ?, ?)
                ''', (session['user_id'], elec_id, position, manifesto, photo_filename, achievements))
                nom_id = cursor.lastrowid
                handle_certificates_upload(request, nom_id, db)
                db.commit()
                flash('Nomination submitted successfully!', 'success')
                return redirect(url_for('student_dashboard'))
            except sqlite3.IntegrityError:
                flash('You have already applied for this position in this election.', 'warning')
                return redirect(url_for('student_dashboard'))
            except Exception as ex2:
                db.rollback()
                flash(f'Could not submit nomination: {ex2}', 'danger')
                return redirect(url_for('student_nominate', elec_id=elec_id))
            
    return render_template('self_nomination_form.html', election=e)


# ─── Self-Nomination Apply Route (new standalone form) ───────────────

@app.route('/student/apply-nomination', methods=['GET', 'POST'])
@login_required
def student_apply_nomination():
    db = get_db()

    if request.method == 'POST':
        election_id = request.form.get('election_id')
        position    = request.form.get('position', '').strip()
        manifesto   = request.form.get('manifesto', '').strip()
        achievements = request.form.get('achievements', '').strip()

        if not election_id or not position or not manifesto:
            flash('Please fill in all required fields.', 'danger')
            return redirect(url_for('student_apply_nomination'))

        # Verify election is open for nominations and student is eligible
        e = db.execute("SELECT * FROM elections WHERE id = ?", (election_id,)).fetchone()
        if not e:
            flash('Invalid election selected.', 'danger')
            return redirect(url_for('student_apply_nomination'))

        my_class = session.get('assigned_class', '')
        if e['election_category'] == 'class' and e['target_class'] != my_class:
            flash('You are not eligible for this class election.', 'danger')
            return redirect(url_for('student_apply_nomination'))

        if not is_nomination_open(e['nomination_start_date'], e['nomination_end_date']):
            nom_end = e['nomination_end_date'] or 'N/A'
            flash(f'Nomination window is closed for "{e["title"]}". It ended at {nom_end}.', 'danger')
            return redirect(url_for('student_apply_nomination'))

        photo_filename = handle_photo_upload(request)
        video_filename, video_error = handle_video_upload(request)
        if video_error:
            flash(video_error, 'danger')
            return redirect(url_for('student_apply_nomination'))
        try:
            cursor = db.execute('''
                INSERT INTO nominations
                    (student_id, election_id, position, nomination_type, status, manifesto, photo, achievements, campaign_video)
                VALUES (?, ?, ?, 'self', 'pending', ?, ?, ?, ?)
            ''', (session['user_id'], election_id, position, manifesto, photo_filename, achievements, video_filename or ''))
            nom_id = cursor.lastrowid
            handle_certificates_upload(request, nom_id, db)
            db.commit()
            flash('Your nomination request has been submitted! Awaiting admin approval.', 'success')
            return redirect(url_for('student_nominations'))
        except sqlite3.IntegrityError:
            flash('You have already applied for this position in the selected election.', 'warning')
            return redirect(url_for('student_apply_nomination'))
        except Exception as ex:
            # Fallback without campaign_video column
            try:
                db.rollback()
                cursor = db.execute('''
                    INSERT INTO nominations
                        (student_id, election_id, position, nomination_type, status, manifesto, photo, achievements)
                    VALUES (?, ?, ?, 'self', 'pending', ?, ?, ?)
                ''', (session['user_id'], election_id, position, manifesto, photo_filename, achievements))
                nom_id = cursor.lastrowid
                handle_certificates_upload(request, nom_id, db)
                db.commit()
                flash('Your nomination request has been submitted! Awaiting admin approval.', 'success')
                return redirect(url_for('student_nominations'))
            except sqlite3.IntegrityError:
                flash('You have already applied for this position in the selected election.', 'warning')
                return redirect(url_for('student_apply_nomination'))
            except Exception as ex2:
                db.rollback()
                flash(f'Could not submit nomination: {ex2}', 'danger')
                return redirect(url_for('student_apply_nomination'))

    # GET – fetch all active elections the student is eligible for
    # Show ALL active elections (not just open-window ones) so student can see what's available.
    # The nomination_open flag tells the template whether the window is currently open.
    my_class = session.get('assigned_class', '')
    all_elections = db.execute(
        "SELECT * FROM elections WHERE status = 'active' ORDER BY created_at DESC"
    ).fetchall()

    open_elections = []
    for e in all_elections:
        # Filter out class elections the student doesn't belong to
        if e['election_category'] == 'class' and e['target_class'] != my_class:
            continue
        # Attach a flag so the template can show window status
        row = dict(e)
        row['nomination_open'] = is_nomination_open(e['nomination_start_date'], e['nomination_end_date'])
        open_elections.append(row)

    # Fetch positions the student has already applied for (to warn on the frontend)
    my_nominations = db.execute(
        "SELECT election_id, position FROM nominations WHERE student_id = ?",
        (session['user_id'],)
    ).fetchall()
    applied = [(n['election_id'], n['position']) for n in my_nominations]

    return render_template('apply_nomination.html',
                           open_elections=open_elections,
                           applied=applied)

@app.route('/student/nominations')
@login_required
def student_nominations():
    db = get_db()
    noms = db.execute('''
        SELECT n.*, e.title, e.election_end_date 
        FROM nominations n JOIN elections e ON n.election_id = e.id
        WHERE n.student_id = ?
    ''', (session['user_id'],)).fetchall()
    
    n_data = []
    for n in noms:
        d = dict(n)
        # Check for active withdrawal requests
        wr = db.execute("SELECT status, admin_reason FROM withdrawal_requests WHERE nomination_id = ? ORDER BY created_at DESC LIMIT 1", (n['id'],)).fetchone()
        d['withdrawal_status'] = wr['status'] if wr else None
        d['withdrawal_admin_reason'] = wr['admin_reason'] if wr else None
        
        # Can request withdrawal if nomination is pending/approved, election not ended, and no pending withdrawal request
        d['can_request_withdrawal'] = (n['status'].lower() in ['pending', 'approved']) and \
                                      is_within_time('1970-01-01T00:00', n['election_end_date']) and \
                                      (not d['withdrawal_status'] or d['withdrawal_status'].lower() != 'pending')
        d['campaign_video'] = n['campaign_video'] if 'campaign_video' in n.keys() else ''
        n_data.append(d)
        
    return render_template('nomination_status.html', nominations=n_data)

@app.route('/student/nomination/<int:nom_id>/request-withdrawal', methods=['POST'])
@login_required
def student_request_withdrawal(nom_id):
    db = get_db()
    reason = request.form.get('reason', '').strip()
    
    # Verify ownership and eligibility
    nom = db.execute('''
        SELECT n.*, e.election_end_date 
        FROM nominations n JOIN elections e ON n.election_id = e.id
        WHERE n.id = ? AND n.student_id = ?
    ''', (nom_id, session['user_id'])).fetchone()
    
    if not nom:
        flash('Nomination not found.', 'danger')
        return redirect(url_for('student_nominations'))
    
    if not is_within_time('1970-01-01T00:00', nom['election_end_date']):
        flash('Withdrawal requests are only allowed before the election ends.', 'danger')
        return redirect(url_for('student_nominations'))
    
    if nom['status'].lower() == 'withdrawn':
        flash('Nomination already withdrawn.', 'warning')
        return redirect(url_for('student_nominations'))

    # Check for existing pending request (case-insensitive for safety)
    existing = db.execute("SELECT id FROM withdrawal_requests WHERE nomination_id = ? AND (status = 'pending' OR status = 'Pending')", (nom_id,)).fetchone()
    if existing:
        flash('You already have a pending withdrawal request for this nomination.', 'warning')
        return redirect(url_for('student_nominations'))

    db.execute('''
        INSERT INTO withdrawal_requests (nomination_id, student_id, reason)
        VALUES (?, ?, ?)
    ''', (nom_id, session['user_id'], reason))
    db.commit()
    
    flash('Withdrawal request submitted for approval.', 'success')
    return redirect(url_for('student_nominations'))

@app.route('/student/nomination/<int:nom_id>/withdraw', methods=['POST'])
@login_required
def withdraw_nomination(nom_id):
    db = get_db()
    nom = db.execute("SELECT * FROM nominations WHERE id=? AND student_id=?", (nom_id, session['user_id'])).fetchone()
    if nom:
        db.execute("UPDATE nominations SET status='withdrawn' WHERE id=?", (nom_id,))
        db.execute("DELETE FROM candidates WHERE election_id=? AND student_id=?", (nom['election_id'], session['user_id']))
        db.commit()
        flash('Nomination withdrawn.', 'info')
    return redirect(url_for('student_nominations'))

@app.route('/vote/<int:election_id>')
@login_required
def vote_page(election_id):
    db = get_db()
    election = db.execute("SELECT * FROM elections WHERE id = ?", (election_id,)).fetchone()
    if not election or not is_within_time(election['election_start_date'], election['election_end_date']):
        flash('Election is not active for voting.', 'danger')
        return redirect(url_for('student_dashboard'))

    # Class guard: CR elections are only accessible to students of that class
    if election['election_category'] == 'class':
        my_class = session.get('assigned_class', '')
        if my_class != election['target_class']:
            flash('You are not eligible to vote in this election.', 'danger')
            return redirect(url_for('student_dashboard'))
        
    existing_votes = db.execute("SELECT position FROM votes WHERE user_id = ? AND election_id = ?", (session['user_id'], election_id)).fetchall()
    voted_positions = [v['position'] for v in existing_votes]
    
    candidates = db.execute("SELECT * FROM candidates WHERE election_id = ?", (election_id,)).fetchall()
    
    # Group by position and fetch certificates
    candidates_by_pos = {}
    for c in candidates:
        pos = c['position']
        if pos not in candidates_by_pos:
            candidates_by_pos[pos] = []
        
        # Get certificates for this candidate by matching their user_id to nominations
        certs = db.execute('''
            SELECT c.file_path FROM certificates c
            JOIN nominations n ON c.nomination_id = n.id
            WHERE n.student_id = ? AND n.election_id = ?
        ''', (c['student_id'], election_id)).fetchall()
        
        c_dict = dict(c)
        c_dict['certificates'] = certs
        c_dict['campaign_video'] = c['campaign_video'] if 'campaign_video' in c.keys() else ''
        candidates_by_pos[pos].append(c_dict)
        
    return render_template('vote.html', election=election, candidates_by_pos=candidates_by_pos, voted_positions=voted_positions)

@app.route('/cast-vote', methods=['POST'])
@login_required
def cast_vote():
    candidate_id = request.form.get('candidate_id')
    election_id = request.form.get('election_id')
    position = request.form.get('position')
    db = get_db()
    
    e = db.execute("SELECT * FROM elections WHERE id = ?", (election_id,)).fetchone()
    if not is_within_time(e['election_start_date'], e['election_end_date']):
        return jsonify({'success': False, 'message': 'Voting closed.'}), 400

    try:
        db.execute("INSERT INTO votes (user_id, candidate_id, election_id, position) VALUES (?, ?, ?, ?)", 
                   (session['user_id'], int(candidate_id), int(election_id), position))
        db.commit()
        return jsonify({'success': True, 'message': 'Vote cast successfully!'})
    except sqlite3.IntegrityError:
        return jsonify({'success': False, 'message': 'Already voted.'}), 400

@app.route('/results/<int:election_id>')
@login_required
def results(election_id):
    db = get_db()
    election = db.execute("SELECT * FROM elections WHERE id = ?", (election_id,)).fetchone()
    if not election: return redirect(url_for('student_dashboard'))
    
    if session.get('role') == 'student' and not is_past(election['result_declaration_date']):
        flash('Results not yet declared.', 'warning')
        return redirect(url_for('student_dashboard'))

    all_candidates = db.execute('''
        SELECT c.*, COUNT(v.id) as vote_count
        FROM candidates c LEFT JOIN votes v ON c.id = v.candidate_id
        WHERE c.election_id = ? GROUP BY c.id ORDER BY vote_count DESC
    ''', (election_id,)).fetchall()

    # Group by position — each position is independent
    positions = {}
    for c in all_candidates:
        pos = c['position']
        if pos not in positions:
            positions[pos] = {'candidates': [], 'total_votes': 0}
        positions[pos]['candidates'].append(c)
        positions[pos]['total_votes'] += c['vote_count']

    total_votes = db.execute("SELECT COUNT(*) FROM votes WHERE election_id = ?", (election_id,)).fetchone()[0]

    # Extra stats for admin dashboard view
    total_voters = db.execute(
        "SELECT COUNT(*) FROM users WHERE role = 'student'"
    ).fetchone()[0]
    unique_voters = db.execute(
        "SELECT COUNT(DISTINCT user_id) FROM votes WHERE election_id = ?", (election_id,)
    ).fetchone()[0]

    # Votes over time for the chart — use 30-min buckets for finer resolution
    time_rows = db.execute(
        """SELECT
               strftime('%H:', voted_at) ||
               CASE WHEN CAST(strftime('%M', voted_at) AS INTEGER) < 30
                    THEN '00' ELSE '30' END AS bucket,
               COUNT(*) as cnt
           FROM votes
           WHERE election_id = ?
           GROUP BY bucket
           ORDER BY bucket""",
        (election_id,)
    ).fetchall()

    # If only one bucket (or none), fall back to per-vote timestamps so the
    # chart always has at least a start-to-end line to draw.
    if len(time_rows) <= 1:
        vote_rows = db.execute(
            """SELECT strftime('%H:%M', voted_at) as ts, COUNT(*) as cnt
               FROM votes WHERE election_id = ?
               GROUP BY ts ORDER BY ts""",
            (election_id,)
        ).fetchall()
        time_rows = vote_rows  # same shape: bucket/ts + cnt

    # Build cumulative series; always prepend a zero anchor point
    raw_labels = [r[0] for r in time_rows]
    raw_counts = [r[1] for r in time_rows]

    hourly_labels = []
    hourly_values = []

    if raw_labels:
        # Zero anchor: one step before the first real label
        hourly_labels.append(raw_labels[0])   # will be overwritten below
        hourly_values.append(0)

        running = 0
        for label, cnt in zip(raw_labels, raw_counts):
            running += cnt
            hourly_labels.append(label)
            hourly_values.append(running)

        # Shift the zero anchor to sit just before the first real point
        # by duplicating the first label as the anchor label
        hourly_labels[0] = raw_labels[0]

    return render_template(
        'results.html',
        election=election,
        positions=positions,
        total_votes=total_votes,
        total_voters=total_voters,
        unique_voters=unique_voters,
        hourly_labels=hourly_labels,
        hourly_values=hourly_values,
    )

# ─── Routes: Analytics ──────────────────────────────────────────────

@app.route('/admin/election/<int:election_id>/analytics')
@admin_required
def admin_election_analytics(election_id):
    db = get_db()
    election = db.execute("SELECT * FROM elections WHERE id = ?", (election_id,)).fetchone()
    if not election:
        flash('Election not found.', 'danger')
        return redirect(url_for('admin_manage_elections'))

    # Department-wise vote counts
    dept_rows = db.execute('''
        SELECT u.department, COUNT(*) as count
        FROM votes v
        JOIN users u ON v.user_id = u.id
        WHERE v.election_id = ?
        GROUP BY u.department
    ''', (election_id,)).fetchall()

    total_votes = db.execute(
        "SELECT COUNT(*) FROM votes WHERE election_id = ?", (election_id,)
    ).fetchone()[0]

    labels = []
    values = []
    for row in dept_rows:
        dept = row['department'] if row['department'] else 'Unknown'
        labels.append(dept)
        pct = round((row['count'] / total_votes) * 100, 2) if total_votes > 0 else 0
        values.append(pct)

    return render_template('admin_analytics.html',
                           election=election,
                           labels=labels,
                           values=values,
                           total_votes=total_votes,
                           num_departments=len(labels))

# ─── Campaign Video Serve Route ──────────────────────────────────────

from flask import send_from_directory

@app.route('/uploads/videos/<path:filename>')
@login_required
def serve_campaign_video(filename):
    """Serve campaign videos securely (login required)."""
    video_dir = os.path.join(app.config['UPLOAD_FOLDER'], 'videos')
    return send_from_directory(video_dir, filename)

# Always run migrations when the module loads (covers flask run, gunicorn, etc.)
with app.app_context():
    init_db()

if __name__ == '__main__':
    app.run(debug=True, port=5000)
