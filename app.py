from flask import Flask, request, jsonify, session, redirect, url_for, send_from_directory
from flask_cors import CORS
from functools import wraps
import pymysql
import pymysql.cursors
import face_recognition
import numpy as np
import base64
import io
from datetime import datetime

# --- CONFIGURATION ---
app = Flask(__name__)
app.secret_key = 'your_super_secret_key_that_no_one_should_know'
CORS(app)

ADMIN_USERNAME = 'admin'
ADMIN_PASSWORD = 'admin123'
db_config = { 'host': '127.0.0.1', 'user': 'studentapp', 'password': 'goolag', 'database': 'attendance_db'}

# --- SECURITY DECORATOR ---
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'admin_logged_in' not in session:
            if request.path.startswith('/api/'):
                return jsonify({"error": "Authentication required"}), 401
            return redirect(url_for('admin_login_page'))
        return f(*args, **kwargs)
    return decorated_function

# --- ADMIN AUTHENTICATION & PAGE SERVING ---
@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login_page():
    if request.method == 'POST':
        data = request.get_json()
        if data.get('username') == ADMIN_USERNAME and data.get('password') == ADMIN_PASSWORD:
            session['admin_logged_in'] = True
            return jsonify({"success": True})
        return jsonify({"error": "Invalid credentials"}), 401
    return send_from_directory('.', 'admin_login.html')

@app.route('/admin/logout', methods=['POST'])
def admin_logout():
    session.clear()
    return jsonify({"success": True})

@app.route('/admin')
@admin_required
def admin_panel():
    return send_from_directory('.', 'admin.html')


# --- PROTECTED ADMIN API ENDPOINTS ---
@app.route('/api/students', methods=['GET'])
@admin_required
def get_students():
    conn = None; search_name = request.args.get('search', '')
    try:
        conn = pymysql.connect(**db_config); cursor = conn.cursor(pymysql.cursors.DictCursor)
        if search_name:
            query = "SELECT student_id, student_name, pin FROM students WHERE student_name LIKE %s ORDER BY student_name ASC"
            cursor.execute(query, (f"{search_name}%",))
        else:
            query = "SELECT student_id, student_name, pin FROM students ORDER BY student_name ASC"
            cursor.execute(query)
        return jsonify(cursor.fetchall())
    except Exception as e: return jsonify({'error': str(e)}), 500
    finally:
        if conn: conn.close()

@app.route('/api/student/<string:pin>', methods=['GET'])
@admin_required
def get_student_by_pin(pin):
    conn = None
    try:
        conn = pymysql.connect(**db_config); cursor = conn.cursor(pymysql.cursors.DictCursor)
        cursor.execute("SELECT student_id, student_name, pin, password FROM students WHERE pin = %s", (pin,))
        student = cursor.fetchone()
        if student: return jsonify(student)
        else: return jsonify({'error': 'Student not found'}), 404
    except Exception as e: return jsonify({'error': str(e)}), 500
    finally:
        if conn: conn.close()

@app.route('/api/students', methods=['POST'])
@admin_required
def add_student():
    data = request.get_json(); name = data.get('name'); pin = data.get('pin'); password = data.get('password'); image_b64 = data.get('image')
    try:
        image_data = base64.b64decode(image_b64); image = face_recognition.load_image_file(io.BytesIO(image_data)); face_encodings = face_recognition.face_encodings(image)
        if len(face_encodings) != 1: return jsonify({'error': 'Image must contain exactly one face.'}), 400
        embedding_str = ",".join(map(str, face_encodings[0]))
    except Exception as e: return jsonify({'error': f'Face processing error: {e}'}), 400
    conn = None
    try:
        conn = pymysql.connect(**db_config); cursor = conn.cursor()
        query = "INSERT INTO students (student_name, pin, password, face_embedding) VALUES (%s, %s, %s, %s)"; cursor.execute(query, (name, pin, password, embedding_str)); conn.commit()
        return jsonify({'success': True, 'student_id': cursor.lastrowid}), 201
    except pymysql.Error as err: return jsonify({'error': f'Database error: {err}'}), 500
    finally:
        if conn: conn.close()

@app.route('/api/student/<int:student_id>', methods=['PUT'])
@admin_required
def update_student(student_id):
    data = request.get_json(); update_fields = []; update_values = []
    if 'student_name' in data and data['student_name']: update_fields.append("student_name = %s"); update_values.append(data['student_name'])
    if 'pin' in data and data['pin']: update_fields.append("pin = %s"); update_values.append(data['pin'])
    if 'password' in data and data['password']: update_fields.append("password = %s"); update_values.append(data['password'])
    if 'image' in data and data['image']:
        try:
            image_data = base64.b64decode(data['image']); image = face_recognition.load_image_file(io.BytesIO(image_data)); face_encodings = face_recognition.face_encodings(image)
            if len(face_encodings) == 1:
                embedding_str = ",".join(map(str, face_encodings[0])); update_fields.append("face_embedding = %s"); update_values.append(embedding_str)
            else: return jsonify({'error': 'New image must contain exactly one face.'}), 400
        except Exception as e: return jsonify({'error': f'Face processing error: {e}'}), 400
    if not update_fields: return jsonify({'error': 'No fields to update provided.'}), 400
    query = f"UPDATE students SET {', '.join(update_fields)} WHERE student_id = %s"; update_values.append(student_id); conn = None
    try:
        conn = pymysql.connect(**db_config); cursor = conn.cursor(); cursor.execute(query, tuple(update_values)); conn.commit()
        return jsonify({'success': True, 'message': f'Student ID {student_id} updated.'})
    except pymysql.Error as err: return jsonify({'error': f'Database error: {err}'}), 500
    finally:
        if conn: conn.close()

# --- NEW: ATTENDANCE REPORT API ---
@app.route('/api/report/<string:date_str>', methods=['GET'])
@admin_required
def get_daily_report(date_str):
    conn = None
    try:
        conn = pymysql.connect(**db_config)
        cursor = conn.cursor(pymysql.cursors.DictCursor)
        query = """
            SELECT 
                s.student_id, s.student_name, s.pin, 
                COALESCE(da.status, 'Not Recorded') as status
            FROM students s
            LEFT JOIN daily_attendance da ON s.student_id = da.student_id AND da.attendance_date = %s
            ORDER BY s.student_name ASC
        """
        cursor.execute(query, (date_str,))
        report_data = cursor.fetchall()
        return jsonify(report_data)
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        if conn:
            conn.close()

# --- PUBLIC KIOSK AND DASHBOARD ROUTES ---
@app.route('/')
def index():
    return "The attendance server is running!"

@app.route('/login', methods=['POST'])
def student_login():
    data = request.get_json(); pin = data.get('pin'); password = data.get('password'); conn = None
    try:
        conn = pymysql.connect(**db_config); cursor = conn.cursor(pymysql.cursors.DictCursor)
        query = "SELECT student_id, student_name FROM students WHERE pin = %s AND password = %s"; cursor.execute(query, (pin, password)); result = cursor.fetchone()
        if result:
            return jsonify({'success': True, 'student_id': result['student_id'], 'name': result['student_name']}), 200
        else:
            return jsonify({'success': False, 'error': 'Invalid PIN or password'}), 401
    except pymysql.Error as err: return jsonify({'error': f'Database error: {err}'}), 500
    finally:
        if conn: conn.close()

@app.route('/attendance_data', methods=['POST'])
def get_attendance_data():
    data = request.get_json(); student_id = data.get('student_id'); year = data.get('year'); month = data.get('month'); conn = None
    try:
        conn = pymysql.connect(**db_config); cursor = conn.cursor(pymysql.cursors.DictCursor)
        query = "SELECT DAY(da.attendance_date) as day, da.status, p.punch_in, p.punch_out FROM daily_attendance da LEFT JOIN (SELECT student_id, DATE(punch_time) as punch_date, TIME_FORMAT(MIN(punch_time), '%%h:%%i %%p') as punch_in, TIME_FORMAT(MAX(punch_time), '%%h:%%i %%p') as punch_out FROM punches GROUP BY student_id, DATE(punch_time)) as p ON da.student_id = p.student_id AND da.attendance_date = p.punch_date WHERE da.student_id = %s AND YEAR(da.attendance_date) = %s AND MONTH(da.attendance_date) = %s"
        cursor.execute(query, (student_id, year, month));
        return jsonify(cursor.fetchall()), 200
    except pymysql.Error as err: return jsonify({'error': f'Database error: {err}'}), 500
    finally:
        if conn: conn.close()

@app.route('/check_pin', methods=['POST'])
def check_pin():
    data = request.get_json(); student_pin = data.get('pin'); conn = None
    try:
        conn = pymysql.connect(**db_config); cursor = conn.cursor(pymysql.cursors.DictCursor)
        cursor.execute("SELECT student_id, student_name FROM students WHERE pin = %s", (student_pin,)); student = cursor.fetchone()
        if student:
            student_id = student['student_id']; student_name = student['student_name']
            cursor.execute("SELECT COUNT(*) as punch_count FROM punches WHERE student_id = %s AND DATE(punch_time) = CURDATE()", (student_id,))
            punch_count = cursor.fetchone()['punch_count']
            status = "Punched In" if punch_count % 2 != 0 else "Punched Out"
            return jsonify({'success': True, 'name': student_name, 'status': status}), 200
        else: return jsonify({'success': False, 'error': 'Invalid PIN'}), 404
    except pymysql.Error as err: return jsonify({'error': f'Database error: {err}'}), 500
    finally:
        if conn: conn.close()

@app.route('/punch', methods=['POST'])
def handle_punch():
    data = request.get_json(); student_pin = data.get('pin'); image_data_b64 = data.get('image'); conn = None
    try:
        conn = pymysql.connect(**db_config); cursor = conn.cursor(pymysql.cursors.DictCursor)
        query = "SELECT student_id, student_name, face_embedding FROM students WHERE pin = %s"; cursor.execute(query, (student_pin,)); result = cursor.fetchone()
        if result:
            student_id = result['student_id']; student_name = result['student_name']; stored_embedding_str = result['face_embedding']
            if not stored_embedding_str: return jsonify({'error': f'No face enrolled for {student_name}. Cannot verify.'}), 400
            stored_embedding = np.fromstring(stored_embedding_str, sep=','); image_data = base64.b64decode(image_data_b64)
            live_image = face_recognition.load_image_file(io.BytesIO(image_data)); live_encodings = face_recognition.face_encodings(live_image)
            if not live_encodings: return jsonify({'error': 'No face detected in the provided image.'}), 400
            match_results = face_recognition.compare_faces([stored_embedding], live_encodings[0])
            if match_results[0]:
                cursor.execute("SELECT COUNT(*) as punch_count FROM punches WHERE student_id = %s AND DATE(punch_time) = CURDATE()", (student_id,))
                punch_count = cursor.fetchone()['punch_count']; action_type = "Punch Out" if punch_count % 2 != 0 else "Punch In"
                current_time = datetime.now(); insert_query = "INSERT INTO punches (student_id, punch_time) VALUES (%s, %s)"; cursor.execute(insert_query, (student_id, current_time)); conn.commit()
                message = f'✅ Face verified. {action_type} recorded for {student_name}.'; return jsonify({'message': message}), 200
            else: return jsonify({'error': '❌ Face verification failed. Punch rejected.'}), 403
        else: return jsonify({'error': 'Invalid PIN. Not found.'}), 404
    except pymysql.Error as err: return jsonify({'error': f'Database error: {err}'}), 500
    finally:
        if conn: conn.close()

if __name__ == '__main__':
    app.run(debug=True)
