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

app = Flask(__name__, static_folder='.', static_url_path='')

# Security configuration
app.config['SECRET_KEY'] = 'your-super-secret-key-change-this-in-production-2024'
app.config['JWT_SECRET_KEY'] = 'jwt-secret-key-change-this-2024'
app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(days=7)
app.config['CORS_HEADERS'] = 'Content-Type'

CORS(app, origins=['http://localhost:5000', 'http://127.0.0.1:5000', '*'])
jwt = JWTManager(app)
limiter = Limiter(get_remote_address, app=app, default_limits=["200 per day", "50 per hour"])

# Admin credentials (CHANGE THESE!)
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD_HASH = generate_password_hash("Admin@2024Secure!")

# ============ DATABASE SETUP (SQLite - No MongoDB needed!) ============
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
            status TEXT DEFAULT 'active',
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
    
    conn.commit()
    conn.close()
    print("✅ Database initialized successfully!")

@contextmanager
def get_db():
    conn = sqlite3.connect('boss_platform.db')
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()

# ============ HELPER FUNCTIONS ============
def validate_phone(phone):
    pattern = r'^(\+254|0)[0-9]{9}$'
    return re.match(pattern, phone) is not None

def sanitize_input(text):
    if not text:
        return text
    # Remove dangerous characters
    import html
    return html.escape(text.strip())

def generate_id():
    return str(uuid.uuid4())[:8]

# ============ API ROUTES ============

@app.route('/')
def serve_frontend():
    return send_from_directory('.', 'index.html')

@app.route('/api/health', methods=['GET'])
def health_check():
    return jsonify({'status': 'healthy', 'timestamp': datetime.now().isoformat()}), 200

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
                INSERT INTO users (id, phone, name, password_hash, user_type, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (user_id, phone, name, password_hash, user_type, datetime.now().isoformat()))
            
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
        return jsonify({'error': str(e)}), 500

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
                    'is_premium': bool(user['is_premium'])
                }
            }), 200
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/auth/admin/login', methods=['POST'])
@limiter.limit("5 per hour")
def admin_login():
    try:
        data = request.get_json()
        username = data.get('username')
        password = data.get('password')
        
        if username == ADMIN_USERNAME and check_password_hash(ADMIN_PASSWORD_HASH, password):
            return jsonify({
                'success': True,
                'admin_token': 'admin-secret-token-2024'
            }), 200
        
        return jsonify({'error': 'Invalid admin credentials'}), 401
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ============ JOB ROUTES ============
@app.route('/api/jobs', methods=['GET'])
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
        return jsonify({'error': str(e)}), 500

@app.route('/api/jobs', methods=['POST'])
@jwt_required()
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
            
            # Check daily post limit
            today = datetime.now().date().isoformat()
            if not user['is_premium']:
                if user['last_post_date'] == today and user['posts_today'] >= 3:
                    return jsonify({'error': 'Daily post limit reached. Upgrade to premium!'}), 429
                
                posts_today = user['posts_today'] + 1 if user['last_post_date'] == today else 1
                cursor.execute('UPDATE users SET posts_today = ?, last_post_date = ? WHERE id = ?',
                              (posts_today, today, user_id))
            
            # Calculate validity
            validity_days = 30 if user['is_premium'] else 7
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
        return jsonify({'error': str(e)}), 500

@app.route('/api/jobs/<job_id>/contact', methods=['POST'])
@jwt_required()
def contact_job(job_id):
    try:
        user_id = get_jwt_identity()
        
        with get_db() as conn:
            cursor = conn.cursor()
            
            # Get user
            cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))
            user = cursor.fetchone()
            
            # Check contact limit for free users
            if not user['is_premium']:
                if user['worker_contacts'] >= 10:
                    return jsonify({'error': 'Contact limit reached. Upgrade to premium!'}), 429
                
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
        return jsonify({'error': str(e)}), 500

# ============ WORKER ROUTES ============
@app.route('/api/workers', methods=['GET'])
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
        return jsonify({'error': str(e)}), 500

@app.route('/api/workers', methods=['POST'])
@jwt_required()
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
            
            # Check daily post limit
            today = datetime.now().date().isoformat()
            if not user['is_premium']:
                if user['last_post_date'] == today and user['posts_today'] >= 3:
                    return jsonify({'error': 'Daily post limit reached. Upgrade to premium!'}), 429
                
                posts_today = user['posts_today'] + 1 if user['last_post_date'] == today else 1
                cursor.execute('UPDATE users SET posts_today = ?, last_post_date = ? WHERE id = ?',
                              (posts_today, today, user_id))
            
            # Calculate validity
            validity_days = 30 if user['is_premium'] else 7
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
        return jsonify({'error': str(e)}), 500

@app.route('/api/workers/<worker_id>/contact', methods=['POST'])
@jwt_required()
def contact_worker(worker_id):
    try:
        user_id = get_jwt_identity()
        
        with get_db() as conn:
            cursor = conn.cursor()
            
            # Get user
            cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))
            user = cursor.fetchone()
            
            # Check contact limit for free users
            if not user['is_premium']:
                if user['worker_contacts'] >= 10:
                    return jsonify({'error': 'Contact limit reached. Upgrade to premium!'}), 429
                
                cursor.execute('UPDATE users SET worker_contacts = ? WHERE id = ?',
                              (user['worker_contacts'] + 1, user_id))
            
            # Get worker
            cursor.execute('SELECT * FROM workers WHERE id = ?', (worker_id,))
            worker = cursor.fetchone()
            
            if not worker:
                return jsonify({'error': 'Worker not found'}), 404
            
            return jsonify({
                'success': True,
                'contact_phone': worker['phone'],
                'worker_name': worker['name'],
                'availability': f"{worker['available_from']} - {worker['available_to']}"
            }), 200
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ============ PREMIUM ROUTES ============
@app.route('/api/premium/activate', methods=['POST'])
def activate_premium():
    try:
        data = request.get_json()
        phone = data.get('phone')
        
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM users WHERE phone = ?', (phone,))
            user = cursor.fetchone()
            
            if not user:
                return jsonify({'error': 'User not found'}), 404
            
            # Activate premium for 1 year
            expiry = (datetime.now() + timedelta(days=365)).isoformat()
            cursor.execute('UPDATE users SET is_premium = 1, premium_expiry = ? WHERE id = ?',
                          (expiry, user['id']))
            
            # Record subscription
            cursor.execute('''
                INSERT INTO premium_subscriptions (id, user_id, phone, start_date, expiry_date, payment_method)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (generate_id(), user['id'], phone, datetime.now().isoformat(), expiry, 'mpesa'))
            
            return jsonify({
                'success': True,
                'message': 'Premium activated! You now have unlimited access for 1 year.'
            }), 200
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ============ ADMIN ROUTES ============
@app.route('/api/admin/stats', methods=['GET'])
def admin_stats():
    admin_token = request.headers.get('X-Admin-Token')
    if admin_token != 'admin-secret-token-2024':
        return jsonify({'error': 'Admin access required'}), 403
    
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
            
            return jsonify({
                'stats': {
                    'total_users': total_users,
                    'premium_users': premium_users,
                    'free_users': total_users - premium_users,
                    'total_jobs': total_jobs,
                    'total_workers': total_workers
                }
            }), 200
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Initialize database on startup
init_database()

if __name__ == '__main__':
    print("\n" + "="*50)
    print("🚀 BOSS & WATU WA MKONO PLATFORM")
    print("="*50)
    print("✅ Server starting...")
    print("📍 URL: http://localhost:5000")
    print("🔐 Admin: admin / Admin@2024Secure!")
    print("="*50 + "\n")
    
    app.run(host='0.0.0.0', port=5000, debug=True)