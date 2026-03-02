import os
import csv
from io import StringIO
from datetime import datetime
from flask import Flask, render_template, request, jsonify, session, redirect, url_for, Response
from flask_sqlalchemy import SQLAlchemy

# Use explicit paths so Vercel serverless can find templates & static files
basedir = os.path.abspath(os.path.dirname(__file__))

app = Flask(
    __name__,
    template_folder=os.path.join(basedir, 'templates'),
    static_folder=os.path.join(basedir, 'static')
)

# Security key for session management
app.secret_key = os.environ.get('SECRET_KEY', 'data_collection_secret_session_key')

# Configure Database — reads DATABASE_URL env var on Vercel, falls back to SQLite locally
database_url = os.environ.get('DATABASE_URL')
if database_url:
    # Explicitly register the libsql dialect for Vercel serverless
    if 'libsql' in database_url:
        try:
            import sqlalchemy_libsql  # noqa: F401 — registers sqlite+libsql:// dialect
        except ImportError:
            pass
    app.config['SQLALCHEMY_DATABASE_URI'] = database_url
else:
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(basedir, 'data.sqlite')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# ============================================
# DATABASE MODELS
# ============================================

class Record(db.Model):
    __tablename__ = 'records'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    sex = db.Column(db.String(20), nullable=False)
    dob = db.Column(db.String(20), nullable=False)
    whatsapp = db.Column(db.String(20), nullable=False)
    address = db.Column(db.Text, nullable=False)
    occupation = db.Column(db.String(100), nullable=False)
    submitted_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationship to family members
    family_members = db.relationship('FamilyMember', backref='record', lazy=True, cascade="all, delete-orphan")

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'sex': self.sex,
            'dob': self.dob,
            'whatsapp': self.whatsapp,
            'address': self.address,
            'occupation': self.occupation,
            'submitted_at': self.submitted_at.isoformat(),
            'familyMembers': [fm.to_dict() for fm in self.family_members]
        }


class FamilyMember(db.Model):
    __tablename__ = 'family_members'
    id = db.Column(db.Integer, primary_key=True)
    record_id = db.Column(db.Integer, db.ForeignKey('records.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    sex = db.Column(db.String(20), nullable=False)
    relationship = db.Column(db.String(50), nullable=False)
    dob = db.Column(db.String(20), nullable=False)
    occupation = db.Column(db.String(100), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'sex': self.sex,
            'relationship': self.relationship,
            'dob': self.dob,
            'occupation': self.occupation
        }


# ============================================
# AUTHENTICATION Decorator
# ============================================

def login_required(f):
    """Wrapper to secure admin routes"""
    def decorated_function(*args, **kwargs):
        if not session.get('logged_in'):
            return redirect(url_for('login', next=request.url))
        return f(*args, **kwargs)
    # Give wrapper the original function name for Flask routing
    decorated_function.__name__ = f.__name__
    return decorated_function


# ============================================
# WEB ROUTES (HTML)
# ============================================

@app.route('/health')
def health():
    """Health check and diagnostic endpoint"""
    try:
        db.session.execute(db.text('SELECT 1'))
        db_status = 'connected'
    except Exception as e:
        db_status = f'error: {str(e)}'
    return jsonify({
        'status': 'ok',
        'database': db_status,
        'db_uri_scheme': app.config['SQLALCHEMY_DATABASE_URI'].split('://')[0] if app.config.get('SQLALCHEMY_DATABASE_URI') else 'none'
    })

@app.route('/')
def index():
    """Public facing form"""
    return render_template('form.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Admin Login Portal"""
    error = None
    if request.method == 'POST':
        if request.form['username'] == 'admin' and request.form['password'] == 'admin':
            session['logged_in'] = True
            return redirect(url_for('admin'))
        else:
            error = 'Invalid Credentials. Please try again.'
    return render_template('login.html', error=error)

@app.route('/logout')
def logout():
    session.pop('logged_in', None)
    return redirect(url_for('login'))

@app.route('/admin')
@login_required
def admin():
    """Secured Admin Dashboard"""
    return render_template('admin.html')


# ============================================
# API ROUTES (JSON Data)
# ============================================

@app.route('/api/submit', methods=['POST'])
def submit_record():
    """Endpoint for public form submission"""
    try:
        data = request.json
        
        # Create Main Record
        new_record = Record(
            name=data.get('name'),
            sex=data.get('sex'),
            dob=data.get('dob'),
            whatsapp=data.get('whatsapp'),
            address=data.get('address'),
            occupation=data.get('occupation')
        )
        db.session.add(new_record)
        db.session.flush() # Get the new record ID before commit
        
        # Create Family Members Linked to Record
        family_members = data.get('familyMembers', [])
        for fm in family_members:
            new_member = FamilyMember(
                record_id=new_record.id,
                name=fm.get('name'),
                sex=fm.get('sex'),
                relationship=fm.get('relationship'),
                dob=fm.get('dob'),
                occupation=fm.get('occupation')
            )
            db.session.add(new_member)
            
        db.session.commit()
        return jsonify({'status': 'success', 'message': 'Record saved successfully'}), 201

    except Exception as e:
        db.session.rollback()
        return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/api/records', methods=['GET'])
@login_required
def get_records():
    """Get all records for the admin dashboard"""
    records = Record.query.order_by(Record.submitted_at.desc()).all()
    return jsonify([r.to_dict() for r in records])


@app.route('/api/records/<int:record_id>', methods=['DELETE'])
@login_required
def delete_record(record_id):
    """Delete a single record by ID"""
    try:
        record = Record.query.get(record_id)
        if not record:
            return jsonify({'status': 'error', 'message': 'Record not found'}), 404
        db.session.delete(record)
        db.session.commit()
        return jsonify({'status': 'success', 'message': 'Record deleted'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/api/records/clear', methods=['DELETE'])
@login_required
def clear_records():
    """Danger: Delete all records"""
    try:
        # Deleting all records will cascade delete family_members
        db.session.query(Record).delete()
        db.session.commit()
        return jsonify({'status': 'success', 'message': 'All records cleared'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'status': 'error', 'message': str(e)}), 500


# ============================================
# INITIALIZATION
# ============================================

# Lazy table creation for serverless (Vercel) — runs once on cold start
_tables_created = False

@app.before_request
def ensure_tables():
    global _tables_created
    if not _tables_created:
        db.create_all()
        _tables_created = True


if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True, port=8000)
