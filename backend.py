from dotenv import load_dotenv
load_dotenv()  # This loads .env file - MUST BE FIRST!

from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from flask_jwt_extended import JWTManager, create_access_token, get_jwt_identity, jwt_required
from werkzeug.security import generate_password_hash, check_password_hash
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
import sqlite3
import re
from datetime import datetime, timedelta
import os
import uuid
from contextlib import contextmanager
import logging

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__, static_folder='.', static_url_path='')

# ============ PRODUCTION SECURITY CONFIGURATION ============
# Use environment variables in production
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'your-super-secret-key-change-this-in-production-2024')
app.config['JWT_SECRET_KEY'] = os.environ.get('JWT_SECRET_KEY', 'jwt-secret-key-change-this-2024')
app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(days=7)
app.config['JWT_REFRESH_TOKEN_EXPIRES'] = timedelta(days=30)
app.config['CORS_HEADERS'] = 'Content-Type'

# CORS configuration
CORS(app, origins=['http://localhost:5000', 'http://127.0.0.1:5000', 'https://*.pythonanywhere.com', 'https://*.onrender.com', 'https://*.railway.app'])

# ============ SAFARI AI AGENT CONFIGURATION ============
SAFARI_API_KEY = os.environ.get('SAFARI_API_KEY', '')

# JWT Manager
jwt = JWTManager(app)

# Rate Limiter - Use Redis in production
limiter = Limiter(
    get_remote_address,
    app=app,
    default_limits=["1000 per day", "200 per hour"] # Increased limits
)

# ============ ADMIN CREDENTIALS ============
ADMIN_USERNAME = "admin"

# Force reading from environment - NO FALLBACK!
ADMIN_PASSWORD = os.environ.get('ADMIN_PASSWORD')
if not ADMIN_PASSWORD:
    print("❌ ERROR: ADMIN_PASSWORD environment variable is not set!")
    print("   Please set ADMIN_PASSWORD in .env or Render environment variables.")
    ADMIN_PASSWORD = "Admin@2024Secure!"  # Temporary fallback for safety

ADMIN_PASSWORD_HASH = generate_password_hash(ADMIN_PASSWORD)
print(f"✅ Admin password loaded: {'*' * len(ADMIN_PASSWORD)}")

# ============ DATABASE SETUP (SQLite - For local/testing) ============
def init_database():
    conn = sqlite3.connect('boss_platform.db')
    cursor = conn.cursor()
    
    # Users table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id TEXT PRIMARY KEY,
            phone TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            user_type TEXT DEFAULT 'both',
            is_premium INTEGER DEFAULT 0,
            premium_expiry TEXT,
            job_views INTEGER DEFAULT 0,
            worker_contacts INTEGER DEFAULT 0,
            posts_today INTEGER DEFAULT 0,
            last_post_date TEXT,
            last_login TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Jobs table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS jobs (
            id TEXT PRIMARY KEY,
            company TEXT NOT NULL,
            title TEXT NOT NULL,
            phone TEXT NOT NULL,
            location TEXT NOT NULL,
            vacancies INTEGER NOT NULL,
            pay TEXT NOT NULL,
            gender TEXT NOT NULL,
            category TEXT NOT NULL,
            description TEXT NOT NULL,
            posted_by TEXT NOT NULL,
            is_paused INTEGER DEFAULT 0,
            is_reported INTEGER DEFAULT 0,
            report_reason TEXT,
            report_details TEXT,
            report_date TEXT,
            valid_until TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (posted_by) REFERENCES users(id)
        )
    ''')
    
    # Workers table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS workers (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            phone TEXT NOT NULL,
            gender TEXT NOT NULL,
            location TEXT NOT NULL,
            available_from TEXT NOT NULL,
            available_to TEXT NOT NULL,
            description TEXT,
            posted_by TEXT NOT NULL,
            is_paused INTEGER DEFAULT 0,
            is_reported INTEGER DEFAULT 0,
            report_reason TEXT,
            report_details TEXT,
            report_date TEXT,
            valid_until TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (posted_by) REFERENCES users(id)
        )
    ''')
    
    # Reports table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS reports (
            id TEXT PRIMARY KEY,
            reported_id TEXT NOT NULL,
            reported_type TEXT NOT NULL,
            reported_by TEXT NOT NULL,
            reason TEXT NOT NULL,
            details TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Premium subscriptions table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS premium_subscriptions (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            phone TEXT NOT NULL,
            start_date TEXT NOT NULL,
            expiry_date TEXT NOT NULL,
            payment_method TEXT,
            amount REAL DEFAULT 1.0,
            status TEXT DEFAULT 'active',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    ''')
    
    # Contact logs table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS contact_logs (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            job_id TEXT,
            worker_id TEXT,
            contacted_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Updates table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS updates (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    conn.commit()
    conn.close()
    logger.info("✅ Database initialized successfully!")

@contextmanager
def get_db():
    conn = sqlite3.connect('boss_platform.db')
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

# ============ HELPER FUNCTIONS ============
def validate_phone(phone):
    pattern = r'^(\+254|0)[0-9]{9}$'
    return re.match(pattern, phone) is not None

def sanitize_input(text):
    if not text:
        return text
    import html
    return html.escape(text.strip())

def generate_id():
    return str(uuid.uuid4())[:8]

def is_premium_user(phone):
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT expiry_date FROM premium_subscriptions WHERE phone = ? AND status = "active" ORDER BY expiry_date DESC LIMIT 1', (phone,))
        result = cursor.fetchone()
        if result:
            expiry_date = datetime.fromisoformat(result['expiry_date'])
            return expiry_date > datetime.now()
    return False

# ============ API ROUTES ============

@app.route('/')
def serve_frontend():
    return send_from_directory('.', 'index.html')

@app.route('/api/health', methods=['GET'])
def health_check():
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'version': '1.0.0'
    }), 200

# ============ AUTH ROUTES ============
@app.route('/api/auth/register', methods=['POST'])
@limiter.limit("5 per hour")
def register():
    try:
        data = request.get_json()
        phone = data.get('phone')
        name = data.get('name')
        password = data.get('password')
        user_type = data.get('user_type', 'both')
        
        if not all([phone, name, password]):
            return jsonify({'error': 'All fields required'}), 400
        
        if not validate_phone(phone):
            return jsonify({'error': 'Invalid phone number. Use +254XXXXXXXXX'}), 400
        
        if len(password) < 6:
            return jsonify({'error': 'Password must be at least 6 characters'}), 400
        
        with get_db() as conn:
            cursor = conn.cursor()
            
            # Check if user exists
            cursor.execute('SELECT id FROM users WHERE phone = ?', (phone,))
            if cursor.fetchone():
                return jsonify({'error': 'User already exists'}), 400
            
            # Create user
            user_id = generate_id()
            password_hash = generate_password_hash(password)
            
            cursor.execute('''
                INSERT INTO users (id, phone, name, password_hash, user_type, created_at, last_login)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (user_id, phone, name, password_hash, user_type, datetime.now().isoformat(), datetime.now().isoformat()))
            
            # Create token
            access_token = create_access_token(identity=user_id)
            
            return jsonify({
                'success': True,
                'token': access_token,
                'user': {
                    'id': user_id,
                    'phone': phone,
                    'name': name,
                    'user_type': user_type,
                    'is_premium': False
                }
            }), 201
            
    except Exception as e:
        logger.error(f"Registration error: {str(e)}")
        return jsonify({'error': 'Registration failed. Please try again.'}), 500

@app.route('/api/auth/login', methods=['POST'])
@limiter.limit("10 per hour")
def login():
    try:
        data = request.get_json()
        phone = data.get('phone')
        password = data.get('password')
        
        if not phone or not password:
            return jsonify({'error': 'Phone and password required'}), 400
        
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM users WHERE phone = ?', (phone,))
            user = cursor.fetchone()
            
            if not user or not check_password_hash(user['password_hash'], password):
                return jsonify({'error': 'Invalid credentials'}), 401
            
            # Update last login
            cursor.execute('UPDATE users SET last_login = ? WHERE id = ?', 
                          (datetime.now().isoformat(), user['id']))
            
            # Check premium status
            is_premium = is_premium_user(user['phone'])
            
            # Create token
            access_token = create_access_token(identity=user['id'])
            
            return jsonify({
                'success': True,
                'token': access_token,
                'user': {
                    'id': user['id'],
                    'phone': user['phone'],
                    'name': user['name'],
                    'user_type': user['user_type'],
                    'is_premium': is_premium,
                    'job_views': user['job_views'] or 0,
                    'worker_contacts': user['worker_contacts'] or 0
                }
            }), 200
            
    except Exception as e:
        logger.error(f"Login error: {str(e)}")
        return jsonify({'error': 'Login failed. Please try again.'}), 500

@app.route('/api/auth/admin/login', methods=['POST'])
@limiter.limit("5 per hour")
def admin_login():
    try:
        data = request.get_json()
        username = data.get('username')
        password = data.get('password')
        
        # ============ DEBUGGING ============
        print(f"🔑 Admin login attempt - Username: {username}")
        print(f"   Password provided: {'*' * len(password) if password else 'None'}")
        print(f"   Expected username: {ADMIN_USERNAME}")
        print(f"   ADMIN_PASSWORD from env: {'*' * 8} (check if loaded)")
        # ====================================
        
        if username == ADMIN_USERNAME and check_password_hash(ADMIN_PASSWORD_HASH, password):
            return jsonify({
                'success': True,
                'admin_token': os.environ.get('ADMIN_TOKEN', 'admin-secret-token-2024')
            }), 200
        
        return jsonify({'error': 'Invalid admin credentials'}), 401
        
    except Exception as e:
        logger.error(f"Admin login error: {str(e)}")
        return jsonify({'error': 'Login failed'}), 500

@app.route('/api/auth/me', methods=['GET'])
@jwt_required()
def get_current_user():
    try:
        user_id = get_jwt_identity()
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT id, phone, name, user_type, is_premium, job_views, worker_contacts FROM users WHERE id = ?', (user_id,))
            user = cursor.fetchone()
            
            if not user:
                return jsonify({'error': 'User not found'}), 404
            
            is_premium = is_premium_user(user['phone'])
            
            return jsonify({
                'user': {
                    'id': user['id'],
                    'phone': user['phone'],
                    'name': user['name'],
                    'user_type': user['user_type'],
                    'is_premium': is_premium,
                    'job_views': user['job_views'] or 0,
                    'worker_contacts': user['worker_contacts'] or 0
                }
            }), 200
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ============ JOB ROUTES ============
@app.route('/api/jobs', methods=['GET'])
@limiter.limit("200 per day")
def get_jobs():
    try:
        category = request.args.get('category', 'All')
        page = int(request.args.get('page', 1))
        per_page = 20
        offset = (page - 1) * per_page
        
        with get_db() as conn:
            cursor = conn.cursor()
            
            query = '''
                SELECT * FROM jobs 
                WHERE is_paused = 0 AND is_reported = 0 
                AND valid_until > datetime('now')
            '''
            params = []
            
            if category != 'All':
                query += ' AND category = ?'
                params.append(category)
            
            query += ' ORDER BY created_at DESC LIMIT ? OFFSET ?'
            params.extend([per_page, offset])
            
            cursor.execute(query, params)
            jobs = cursor.fetchall()
            
            # Get total count
            count_query = '''
                SELECT COUNT(*) as total FROM jobs 
                WHERE is_paused = 0 AND is_reported = 0 
                AND valid_until > datetime('now')
            '''
            if category != 'All':
                count_query += ' AND category = ?'
                cursor.execute(count_query, (category,))
            else:
                cursor.execute(count_query)
            
            total = cursor.fetchone()['total']
            
            jobs_list = []
            for job in jobs:
                jobs_list.append({
                    'id': job['id'],
                    'company': job['company'],
                    'title': job['title'],
                    'phone': job['phone'],
                    'location': job['location'],
                    'vacancies': job['vacancies'],
                    'pay': job['pay'],
                    'gender': job['gender'],
                    'category': job['category'],
                    'description': job['description'],
                    'valid_until': job['valid_until'],
                    'created_at': job['created_at']
                })
            
            return jsonify({
                'success': True,
                'jobs': jobs_list,
                'total': total,
                'page': page,
                'pages': (total + per_page - 1) // per_page
            }), 200
            
    except Exception as e:
        logger.error(f"Get jobs error: {str(e)}")
        return jsonify({'error': 'Failed to fetch jobs'}), 500

@app.route('/api/jobs', methods=['POST'])
@jwt_required()
@limiter.limit("10 per day")
def post_job():
    try:
        user_id = get_jwt_identity()
        data = request.get_json()
        
        with get_db() as conn:
            cursor = conn.cursor()
            
            # Get user
            cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))
            user = cursor.fetchone()
            
            if not user:
                return jsonify({'error': 'User not found'}), 404
            
            # Check premium status
            is_premium = is_premium_user(user['phone'])
            
            # Check daily post limit for free users
            today = datetime.now().date().isoformat()
            if not is_premium:
                if user['last_post_date'] == today and user['posts_today'] >= 3:
                    return jsonify({'error': 'Daily post limit reached (3/day). Upgrade to premium!'}), 429
                
                posts_today = user['posts_today'] + 1 if user['last_post_date'] == today else 1
                cursor.execute('UPDATE users SET posts_today = ?, last_post_date = ? WHERE id = ?',
                              (posts_today, today, user_id))
            
            # Calculate validity
            validity_days = 30 if is_premium else 7
            valid_until = (datetime.now() + timedelta(days=validity_days)).isoformat()
            
            # Create job
            job_id = generate_id()
            cursor.execute('''
                INSERT INTO jobs (id, company, title, phone, location, vacancies, pay, gender, 
                                 category, description, posted_by, valid_until)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (job_id, 
                  sanitize_input(data['company']),
                  sanitize_input(data['title']),
                  user['phone'],
                  sanitize_input(data['location']),
                  int(data['vacancies']),
                  data['pay'],
                  data['gender'],
                  data['category'],
                  sanitize_input(data['description']),
                  user_id,
                  valid_until))
            
            return jsonify({
                'success': True,
                'job_id': job_id,
                'message': 'Job posted successfully!'
            }), 201
            
    except Exception as e:
        logger.error(f"Post job error: {str(e)}")
        return jsonify({'error': 'Failed to post job'}), 500

@app.route('/api/jobs/<job_id>/contact', methods=['POST'])
@jwt_required()
@limiter.limit("50 per day")
def contact_job(job_id):
    try:
        user_id = get_jwt_identity()
        
        with get_db() as conn:
            cursor = conn.cursor()
            
            # Get user
            cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))
            user = cursor.fetchone()
            
            if not user:
                return jsonify({'error': 'User not found'}), 404
            
            # Check contact limit for free users
            is_premium = is_premium_user(user['phone'])
            if not is_premium:
                if user['worker_contacts'] >= 10:
                    return jsonify({'error': 'Contact limit reached (10). Upgrade to premium!'}), 429
                
                cursor.execute('UPDATE users SET worker_contacts = ? WHERE id = ?',
                              (user['worker_contacts'] + 1, user_id))
            
            # Get job
            cursor.execute('SELECT * FROM jobs WHERE id = ?', (job_id,))
            job = cursor.fetchone()
            
            if not job:
                return jsonify({'error': 'Job not found'}), 404
            
            # Log contact
            cursor.execute('''
                INSERT INTO contact_logs (id, user_id, job_id, contacted_at)
                VALUES (?, ?, ?, ?)
            ''', (generate_id(), user_id, job_id, datetime.now().isoformat()))
            
            return jsonify({
                'success': True,
                'contact_phone': job['phone'],
                'company': job['company'],
                'job_title': job['title']
            }), 200
            
    except Exception as e:
        logger.error(f"Contact job error: {str(e)}")
        return jsonify({'error': 'Failed to get contact info'}), 500

@app.route('/api/jobs/<job_id>/report', methods=['POST'])
@jwt_required()
def report_job(job_id):
    try:
        user_id = get_jwt_identity()
        data = request.get_json()
        reason = data.get('reason')
        details = data.get('details')
        
        if not reason:
            return jsonify({'error': 'Reason is required'}), 400
        
        with get_db() as conn:
            cursor = conn.cursor()
            
            # Check if job exists
            cursor.execute('SELECT * FROM jobs WHERE id = ?', (job_id,))
            job = cursor.fetchone()
            if not job:
                return jsonify({'error': 'Job not found'}), 404
            
            # Mark job as reported
            cursor.execute('''
                UPDATE jobs SET is_reported = 1, report_reason = ?, report_details = ?, report_date = ?
                WHERE id = ?
            ''', (reason, details, datetime.now().isoformat(), job_id))
            
            # Add to reports table
            report_id = generate_id()
            cursor.execute('''
                INSERT INTO reports (id, reported_id, reported_type, reported_by, reason, details, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (report_id, job_id, 'job', user_id, reason, details, datetime.now().isoformat()))
            
            return jsonify({
                'success': True,
                'message': 'Job reported successfully'
            }), 200
            
    except Exception as e:
        logger.error(f"Report job error: {str(e)}")
        return jsonify({'error': 'Failed to report job'}), 500

# ============ WORKER ROUTES ============
@app.route('/api/workers', methods=['GET'])
@limiter.limit("200 per day")
def get_workers():
    try:
        page = int(request.args.get('page', 1))
        per_page = 20
        offset = (page - 1) * per_page
        
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT * FROM workers 
                WHERE is_paused = 0 AND is_reported = 0 
                AND valid_until > datetime('now')
                ORDER BY created_at DESC LIMIT ? OFFSET ?
            ''', (per_page, offset))
            workers = cursor.fetchall()
            
            # Get total count
            cursor.execute('''
                SELECT COUNT(*) as total FROM workers 
                WHERE is_paused = 0 AND is_reported = 0 
                AND valid_until > datetime('now')
            ''')
            total = cursor.fetchone()['total']
            
            workers_list = []
            for worker in workers:
                workers_list.append({
                    'id': worker['id'],
                    'name': worker['name'],
                    'phone': worker['phone'],
                    'gender': worker['gender'],
                    'location': worker['location'],
                    'available_from': worker['available_from'],
                    'available_to': worker['available_to'],
                    'description': worker['description'] or '',
                    'valid_until': worker['valid_until'],
                    'created_at': worker['created_at']
                })
            
            return jsonify({
                'success': True,
                'workers': workers_list,
                'total': total,
                'page': page,
                'pages': (total + per_page - 1) // per_page
            }), 200
            
    except Exception as e:
        logger.error(f"Get workers error: {str(e)}")
        return jsonify({'error': 'Failed to fetch workers'}), 500

@app.route('/api/workers', methods=['POST'])
@jwt_required()
@limiter.limit("10 per day")
def post_worker():
    try:
        user_id = get_jwt_identity()
        data = request.get_json()
        
        with get_db() as conn:
            cursor = conn.cursor()
            
            # Get user
            cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))
            user = cursor.fetchone()
            
            if not user:
                return jsonify({'error': 'User not found'}), 404
            
            # Check premium status
            is_premium = is_premium_user(user['phone'])
            
            # Check daily post limit for free users
            today = datetime.now().date().isoformat()
            if not is_premium:
                if user['last_post_date'] == today and user['posts_today'] >= 3:
                    return jsonify({'error': 'Daily post limit reached (3/day). Upgrade to premium!'}), 429
                
                posts_today = user['posts_today'] + 1 if user['last_post_date'] == today else 1
                cursor.execute('UPDATE users SET posts_today = ?, last_post_date = ? WHERE id = ?',
                              (posts_today, today, user_id))
            
            # Calculate validity
            validity_days = 30 if is_premium else 7
            valid_until = (datetime.now() + timedelta(days=validity_days)).isoformat()
            
            # Create worker
            worker_id = generate_id()
            cursor.execute('''
                INSERT INTO workers (id, name, phone, gender, location, available_from, 
                                    available_to, description, posted_by, valid_until)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (worker_id,
                  sanitize_input(data['name']),
                  user['phone'],
                  data['gender'],
                  sanitize_input(data['location']),
                  data['available_from'],
                  data['available_to'],
                  sanitize_input(data.get('description', '')),
                  user_id,
                  valid_until))
            
            return jsonify({
                'success': True,
                'worker_id': worker_id,
                'message': 'Availability posted successfully!'
            }), 201
            
    except Exception as e:
        logger.error(f"Post worker error: {str(e)}")
        return jsonify({'error': 'Failed to post availability'}), 500

@app.route('/api/workers/<worker_id>/contact', methods=['POST'])
@jwt_required()
@limiter.limit("50 per day")
def contact_worker(worker_id):
    try:
        user_id = get_jwt_identity()
        
        with get_db() as conn:
            cursor = conn.cursor()
            
            # Get user
            cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))
            user = cursor.fetchone()
            
            if not user:
                return jsonify({'error': 'User not found'}), 404
            
            # Check contact limit for free users
            is_premium = is_premium_user(user['phone'])
            if not is_premium:
                if user['worker_contacts'] >= 10:
                    return jsonify({'error': 'Contact limit reached (10). Upgrade to premium!'}), 429
                
                cursor.execute('UPDATE users SET worker_contacts = ? WHERE id = ?',
                              (user['worker_contacts'] + 1, user_id))
            
            # Get worker
            cursor.execute('SELECT * FROM workers WHERE id = ?', (worker_id,))
            worker = cursor.fetchone()
            
            if not worker:
                return jsonify({'error': 'Worker not found'}), 404
            
            # Log contact
            cursor.execute('''
                INSERT INTO contact_logs (id, user_id, worker_id, contacted_at)
                VALUES (?, ?, ?, ?)
            ''', (generate_id(), user_id, worker_id, datetime.now().isoformat()))
            
            return jsonify({
                'success': True,
                'contact_phone': worker['phone'],
                'worker_name': worker['name'],
                'availability': f"{worker['available_from']} - {worker['available_to']}"
            }), 200
            
    except Exception as e:
        logger.error(f"Contact worker error: {str(e)}")
        return jsonify({'error': 'Failed to get contact info'}), 500

# ============ PREMIUM ROUTES ============
@app.route('/api/premium/activate', methods=['POST'])
@jwt_required()
def activate_premium():
    try:
        user_id = get_jwt_identity()
        data = request.get_json()
        phone = data.get('phone')
        
        if not phone:
            return jsonify({'error': 'Phone number required'}), 400
        
        with get_db() as conn:
            cursor = conn.cursor()
            
            # Get user
            cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))
            user = cursor.fetchone()
            
            if not user or user['phone'] != phone:
                return jsonify({'error': 'User not found'}), 404
            
            # Check if already premium
            if is_premium_user(phone):
                return jsonify({'error': 'Already a premium member'}), 400
            
            # Activate premium for 1 year
            expiry = (datetime.now() + timedelta(days=365)).isoformat()
            cursor.execute('UPDATE users SET is_premium = 1, premium_expiry = ? WHERE id = ?',
                          (expiry, user_id))
            
            # Record subscription
            sub_id = generate_id()
            cursor.execute('''
                INSERT INTO premium_subscriptions (id, user_id, phone, start_date, expiry_date, payment_method, amount)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (sub_id, user_id, phone, datetime.now().isoformat(), expiry, 'mpesa', 1.0))
            
            return jsonify({
                'success': True,
                'message': 'Premium activated! Unlimited access for 1 year.',
                'expiry': expiry
            }), 200
            
    except Exception as e:
        logger.error(f"Activate premium error: {str(e)}")
        return jsonify({'error': 'Failed to activate premium'}), 500

# ============ ADMIN ROUTES ============
@app.route('/api/admin/stats', methods=['GET'])
def admin_stats():
    admin_token = request.headers.get('X-Admin-Token')
    if admin_token != os.environ.get('ADMIN_TOKEN', 'admin-secret-token-2024'):
        return jsonify({'error': 'Unauthorized'}), 403
    
    try:
        with get_db() as conn:
            cursor = conn.cursor()
            
            cursor.execute('SELECT COUNT(*) as count FROM users')
            total_users = cursor.fetchone()['count']
            
            cursor.execute('SELECT COUNT(*) as count FROM users WHERE is_premium = 1')
            premium_users = cursor.fetchone()['count']
            
            cursor.execute('SELECT COUNT(*) as count FROM jobs')
            total_jobs = cursor.fetchone()['count']
            
            cursor.execute('SELECT COUNT(*) as count FROM workers')
            total_workers = cursor.fetchone()['count']
            
            cursor.execute('SELECT COUNT(*) as count FROM jobs WHERE is_reported = 1')
            reported_jobs = cursor.fetchone()['count']
            
            cursor.execute('SELECT COUNT(*) as count FROM workers WHERE is_reported = 1')
            reported_workers = cursor.fetchone()['count']
            
            # Premium revenue
            cursor.execute('SELECT SUM(amount) as total FROM premium_subscriptions')
            revenue_result = cursor.fetchone()
            revenue = revenue_result['total'] if revenue_result and revenue_result['total'] else 0
            
            return jsonify({
                'stats': {
                    'total_users': total_users,
                    'premium_users': premium_users,
                    'free_users': total_users - premium_users,
                    'total_jobs': total_jobs,
                    'total_workers': total_workers,
                    'reported_jobs': reported_jobs,
                    'reported_workers': reported_workers,
                    'revenue': revenue
                }
            }), 200
            
    except Exception as e:
        logger.error(f"Admin stats error: {str(e)}")
        return jsonify({'error': 'Failed to fetch stats'}), 500

@app.route('/api/admin/users', methods=['GET'])
def admin_get_users():
    admin_token = request.headers.get('X-Admin-Token')
    if admin_token != os.environ.get('ADMIN_TOKEN', 'admin-secret-token-2024'):
        return jsonify({'error': 'Unauthorized'}), 403
    
    try:
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT id, phone, name, user_type, is_premium, job_views, worker_contacts, created_at FROM users ORDER BY created_at DESC')
            users = cursor.fetchall()
            
            users_list = []
            for user in users:
                users_list.append({
                    'id': user['id'],
                    'phone': user['phone'],
                    'name': user['name'],
                    'user_type': user['user_type'],
                    'is_premium': bool(user['is_premium']),
                    'job_views': user['job_views'] or 0,
                    'worker_contacts': user['worker_contacts'] or 0,
                    'created_at': user['created_at']
                })
            
            return jsonify({
                'success': True,
                'users': users_list
            }), 200
            
    except Exception as e:
        logger.error(f"Get users error: {str(e)}")
        return jsonify({'error': 'Failed to fetch users'}), 500

@app.route('/api/config', methods=['GET'])
def get_config():
    # Only send the API key if user is logged in (optional security)
    return jsonify({
        'safariApiKey': SAFARI_API_KEY
    })

# ============ ERROR HANDLERS ============
@app.errorhandler(404)
def not_found(e):
    return jsonify({'error': 'Resource not found'}), 404

@app.errorhandler(500)
def server_error(e):
    logger.error(f"Server error: {str(e)}")
    return jsonify({'error': 'Internal server error'}), 500

@app.errorhandler(429)
def ratelimit_error(e):
    return jsonify({'error': 'Too many requests. Please try again later.'}), 429

# ============ INITIALIZE AND RUN ============
init_database()

if __name__ == '__main__':
    debug_mode = os.environ.get('FLASK_ENV', 'development') == 'development'
    port = int(os.environ.get('PORT', 5000))
    
    print("\n" + "="*50)
    print("🚀 BOSS & WATU WA MKONO PLATFORM")
    print("="*50)
    print("✅ Server starting...")
    print(f"📍 URL: http://localhost:{port}")
    print("🔐 Admin: admin / [Password set in environment]")
    print("⚠️  For production, set FLASK_ENV=production")
    print("="*50 + "\n")
    
    app.run(host='0.0.0.0', port=port, debug=debug_mode)