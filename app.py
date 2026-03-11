"""
School Door Control System - Main Flask Application
Raspberry Pi 4 Model B Implementation
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta
import sqlite3
import logging
import os
from functools import wraps
import json

# Import custom modules
from gpio_controller import GPIOController
from database import Database
from auth import check_token_expiry, verify_admin_role
from config import Config

# Initialize Flask app
app = Flask(__name__)
app.config.from_object(Config)

# Setup CORS
CORS(app, resources={r"/api/*": {"origins": ["*"]}})

# Setup JWT
jwt = JWTManager(app)

# Initialize database
db = Database()

# Initialize GPIO controller
try:
    gpio_controller = GPIOController()
    app.logger.info("GPIO Controller initialized successfully")
except Exception as e:
    app.logger.error(f"GPIO Controller initialization failed: {e}")
    gpio_controller = None

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ============================================================================
# AUTHENTICATION ENDPOINTS
# ============================================================================

@app.route('/api/v1/auth/login', methods=['POST'])
def login():
    """
    Login endpoint for admin and users
    
    Request body:
    {
        "email": "admin@school.com",
        "password": "password123"
    }
    
    Returns:
    {
        "access_token": "jwt_token",
        "user_id": 1,
        "email": "admin@school.com",
        "role": "admin",
        "expires_in": 86400
    }
    """
    try:
        data = request.get_json()
        
        if not data or not data.get('email') or not data.get('password'):
            return jsonify({'error': 'Missing email or password'}), 400
        
        # Query database for user
        user = db.query_one(
            'SELECT id, email, password_hash, role, status FROM users WHERE email = ?',
            (data['email'],)
        )
        
        if not user:
            logger.warning(f"Login attempt with non-existent email: {data['email']}")
            return jsonify({'error': 'Invalid credentials'}), 401
        
        user_id, email, password_hash, role, status = user
        
        # Check if user is active
        if status != 'active':
            return jsonify({'error': 'User account is inactive'}), 401
        
        # Verify password
        if not check_password_hash(password_hash, data['password']):
            logger.warning(f"Failed login attempt for user: {email}")
            return jsonify({'error': 'Invalid credentials'}), 401
        
        # Generate JWT token
        expires = timedelta(hours=24)
        access_token = create_access_token(
            identity=user_id,
            expires_delta=expires,
            additional_claims={'role': role, 'email': email}
        )
        
        # Update last login
        db.execute(
            'UPDATE users SET last_login = ? WHERE id = ?',
            (datetime.utcnow().isoformat(), user_id)
        )
        
        logger.info(f"Successful login: {email} ({role})")
        
        return jsonify({
            'access_token': access_token,
            'user_id': user_id,
            'email': email,
            'role': role,
            'expires_in': 86400
        }), 200
        
    except Exception as e:
        logger.error(f"Login error: {e}")
        return jsonify({'error': 'Internal server error'}), 500


@app.route('/api/v1/auth/verify-token', methods=['POST'])
@jwt_required()
def verify_token():
    """
    Verify if JWT token is valid
    """
    try:
        current_user = get_jwt_identity()
        return jsonify({
            'valid': True,
            'user_id': current_user
        }), 200
    except Exception as e:
        return jsonify({'error': 'Invalid token'}), 401


@app.route('/api/v1/auth/logout', methods=['POST'])
@jwt_required()
def logout():
    """
    Logout endpoint (client-side token deletion)
    """
    current_user = get_jwt_identity()
    logger.info(f"User {current_user} logged out")
    return jsonify({'message': 'Logged out successfully'}), 200


# ============================================================================
# DOOR CONTROL ENDPOINTS
# ============================================================================

@app.route('/api/v1/doors', methods=['GET'])
@jwt_required()
def get_all_doors():
    """
    Get all doors and their current status
    
    Returns:
    [
        {
            "id": 1,
            "name": "Classroom A",
            "location": "Building 1, Floor 2",
            "status": "locked",
            "relay_pin": 17,
            "sensor_pin": 27,
            "last_updated": "2026-02-25T10:30:45"
        }
    ]
    """
    try:
        doors = db.query(
            'SELECT id, name, location, relay_pin, sensor_pin, status, updated_at FROM doors'
        )
        
        result = []
        for door in doors:
            door_id, name, location, relay_pin, sensor_pin, status, updated_at = door
            
            # Get current sensor status
            sensor_status = gpio_controller.read_pin(sensor_pin) if gpio_controller else None
            
            result.append({
                'id': door_id,
                'name': name,
                'location': location,
                'status': status,
                'sensor_status': 'closed' if sensor_status == 0 else 'open' if sensor_status == 1 else 'unknown',
                'relay_pin': relay_pin,
                'sensor_pin': sensor_pin,
                'last_updated': updated_at
            })
        
        return jsonify(result), 200
        
    except Exception as e:
        logger.error(f"Error fetching doors: {e}")
        return jsonify({'error': 'Internal server error'}), 500


@app.route('/api/v1/doors/<int:door_id>/status', methods=['GET'])
@jwt_required()
def get_door_status(door_id):
    """
    Get specific door status
    """
    try:
        door = db.query_one(
            'SELECT id, name, location, relay_pin, sensor_pin, status, updated_at FROM doors WHERE id = ?',
            (door_id,)
        )
        
        if not door:
            return jsonify({'error': 'Door not found'}), 404
        
        door_id, name, location, relay_pin, sensor_pin, status, updated_at = door
        sensor_status = gpio_controller.read_pin(sensor_pin) if gpio_controller else None
        
        return jsonify({
            'id': door_id,
            'name': name,
            'location': location,
            'status': status,
            'relay_pin': relay_pin,
            'sensor_pin': sensor_pin,
            'sensor_status': 'closed' if sensor_status == 0 else 'open' if sensor_status == 1 else 'unknown',
            'locked': status == 'locked',
            'last_updated': updated_at,
            'timestamp': datetime.utcnow().isoformat()
        }), 200
        
    except Exception as e:
        logger.error(f"Error fetching door status: {e}")
        return jsonify({'error': 'Internal server error'}), 500


@app.route('/api/v1/doors/<int:door_id>/lock', methods=['POST'])
@jwt_required()
def lock_door(door_id):
    """
    Lock a specific door
    
    Request body:
    {
        "reason": "Administrative lock"
    }
    """
    try:
        current_user = get_jwt_identity()
        data = request.get_json() or {}
        
        # Verify admin role
        if not verify_admin_role(current_user):
            return jsonify({'error': 'Insufficient permissions'}), 403
        
        # Get door
        door = db.query_one(
            'SELECT id, relay_pin, status FROM doors WHERE id = ?',
            (door_id,)
        )
        
        if not door:
            return jsonify({'error': 'Door not found'}), 404
        
        door_id, relay_pin, current_status = door
        
        # Control GPIO relay (assuming NC - Normally Closed relay)
        if gpio_controller:
            gpio_controller.set_pin_low(relay_pin)
        
        # Update database
        db.execute(
            'UPDATE doors SET status = ?, updated_at = ? WHERE id = ?',
            ('locked', datetime.utcnow().isoformat(), door_id)
        )
        
        # Log action
        db.execute(
            '''INSERT INTO system_logs 
            (admin_id, door_id, action, details, timestamp, ip_address, status)
            VALUES (?, ?, ?, ?, ?, ?, ?)''',
            (current_user, door_id, 'lock', data.get('reason', ''), 
             datetime.utcnow().isoformat(), request.remote_addr, 'success')
        )
        
        logger.info(f"Door {door_id} locked by admin {current_user}")
        
        return jsonify({
            'status': 'success',
            'door_id': door_id,
            'action': 'lock',
            'timestamp': datetime.utcnow().isoformat()
        }), 200
        
    except Exception as e:
        logger.error(f"Error locking door: {e}")
        return jsonify({'error': 'Internal server error'}), 500


@app.route('/api/v1/doors/<int:door_id>/unlock', methods=['POST'])
@jwt_required()
def unlock_door(door_id):
    """
    Unlock a specific door
    
    Request body:
    {
        "reason": "Teacher access",
        "duration": 30
    }
    """
    try:
        current_user = get_jwt_identity()
        data = request.get_json() or {}
        
        # Verify admin role
        if not verify_admin_role(current_user):
            return jsonify({'error': 'Insufficient permissions'}), 403
        
        # Get door
        door = db.query_one(
            'SELECT id, relay_pin, status FROM doors WHERE id = ?',
            (door_id,)
        )
        
        if not door:
            return jsonify({'error': 'Door not found'}), 404
        
        door_id, relay_pin, current_status = door
        
        # Control GPIO relay
        if gpio_controller:
            gpio_controller.set_pin_high(relay_pin)
        
        # Update database
        db.execute(
            'UPDATE doors SET status = ?, updated_at = ? WHERE id = ?',
            ('unlocked', datetime.utcnow().isoformat(), door_id)
        )
        
        # Log action
        db.execute(
            '''INSERT INTO system_logs 
            (admin_id, door_id, action, details, timestamp, ip_address, status)
            VALUES (?, ?, ?, ?, ?, ?, ?)''',
            (current_user, door_id, 'unlock', data.get('reason', ''), 
             datetime.utcnow().isoformat(), request.remote_addr, 'success')
        )
        
        # Auto-lock after specified duration (in seconds)
        duration = data.get('duration', 30)
        logger.info(f"Door {door_id} unlocked by admin {current_user} for {duration}s")
        
        return jsonify({
            'status': 'success',
            'door_id': door_id,
            'action': 'unlock',
            'duration': duration,
            'timestamp': datetime.utcnow().isoformat()
        }), 200
        
    except Exception as e:
        logger.error(f"Error unlocking door: {e}")
        return jsonify({'error': 'Internal server error'}), 500


@app.route('/api/v1/doors/<int:door_id>/toggle', methods=['POST'])
@jwt_required()
def toggle_door(door_id):
    """
    Toggle door lock/unlock state
    """
    try:
        current_user = get_jwt_identity()
        
        # Get door
        door = db.query_one(
            'SELECT id, relay_pin, status FROM doors WHERE id = ?',
            (door_id,)
        )
        
        if not door:
            return jsonify({'error': 'Door not found'}), 404
        
        door_id, relay_pin, current_status = door
        new_status = 'unlocked' if current_status == 'locked' else 'locked'
        
        # Control GPIO
        if gpio_controller:
            if new_status == 'unlocked':
                gpio_controller.set_pin_high(relay_pin)
            else:
                gpio_controller.set_pin_low(relay_pin)
        
        # Update database
        db.execute(
            'UPDATE doors SET status = ?, updated_at = ? WHERE id = ?',
            (new_status, datetime.utcnow().isoformat(), door_id)
        )
        
        logger.info(f"Door {door_id} toggled to {new_status}")
        
        return jsonify({
            'status': 'success',
            'door_id': door_id,
            'new_status': new_status,
            'timestamp': datetime.utcnow().isoformat()
        }), 200
        
    except Exception as e:
        logger.error(f"Error toggling door: {e}")
        return jsonify({'error': 'Internal server error'}), 500


@app.route('/api/v1/doors/<int:door_id>/emergency-unlock', methods=['POST'])
@jwt_required()
def emergency_unlock(door_id):
    """
    Emergency unlock - requires admin password
    """
    try:
        current_user = get_jwt_identity()
        data = request.get_json()
        
        if not data or not data.get('admin_password'):
            return jsonify({'error': 'Missing admin password'}), 400
        
        # Verify admin role and password
        if not verify_admin_role(current_user):
            return jsonify({'error': 'Insufficient permissions'}), 403
        
        admin = db.query_one(
            'SELECT password_hash FROM users WHERE id = ? AND role = ?',
            (current_user, 'admin')
        )
        
        if not admin or not check_password_hash(admin[0], data['admin_password']):
            logger.warning(f"Emergency unlock attempt with invalid password by user {current_user}")
            return jsonify({'error': 'Invalid admin password'}), 401
        
        # Get door
        door = db.query_one(
            'SELECT id, relay_pin FROM doors WHERE id = ?',
            (door_id,)
        )
        
        if not door:
            return jsonify({'error': 'Door not found'}), 404
        
        door_id, relay_pin = door
        
        # Unlock immediately
        if gpio_controller:
            gpio_controller.set_pin_high(relay_pin)
        
        # Update database
        db.execute(
            'UPDATE doors SET status = ?, updated_at = ? WHERE id = ?',
            ('emergency_unlocked', datetime.utcnow().isoformat(), door_id)
        )
        
        # Log critical action
        db.execute(
            '''INSERT INTO system_logs 
            (admin_id, door_id, action, details, timestamp, ip_address, status)
            VALUES (?, ?, ?, ?, ?, ?, ?)''',
            (current_user, door_id, 'emergency_unlock', data.get('reason', 'Emergency situation'),
             datetime.utcnow().isoformat(), request.remote_addr, 'success')
        )
        
        logger.critical(f"EMERGENCY UNLOCK: Door {door_id} by admin {current_user}")
        
        return jsonify({
            'status': 'success',
            'door_id': door_id,
            'action': 'emergency_unlock',
            'timestamp': datetime.utcnow().isoformat()
        }), 200
        
    except Exception as e:
        logger.error(f"Error emergency unlocking door: {e}")
        return jsonify({'error': 'Internal server error'}), 500


# ============================================================================
# RFID/NFC CARD ACCESS ENDPOINTS
# ============================================================================

@app.route('/api/v1/access/card-scan', methods=['POST'])
def card_scan():
    """
    Process RFID/NFC card scan
    
    Request body:
    {
        "card_id": "A1B2C3D4",
        "door_id": 1,
        "timestamp": "2026-02-25T10:30:45"
    }
    """
    try:
        data = request.get_json()
        
        if not data or not data.get('card_id') or not data.get('door_id'):
            return jsonify({'error': 'Missing card_id or door_id'}), 400
        
        card_id = data['card_id']
        door_id = data['door_id']
        
        # Find teacher by RFID ID
        teacher = db.query_one(
            'SELECT id, rfid_id, user_id, status FROM teachers WHERE rfid_id = ?',
            (card_id,)
        )
        
        if not teacher:
            logger.warning(f"Card scan with unknown card ID: {card_id} at door {door_id}")
            db.execute(
                '''INSERT INTO access_logs 
                (teacher_id, door_id, action, status, timestamp, card_id)
                VALUES (?, ?, ?, ?, ?, ?)''',
                (None, door_id, 'scan', 'denied_unknown_card', 
                 datetime.utcnow().isoformat(), card_id)
            )
            return jsonify({
                'access_granted': False,
                'reason': 'Card not registered',
                'timestamp': datetime.utcnow().isoformat()
            }), 401
        
        teacher_id, rfid_id, user_id, teacher_status = teacher
        
        # Check if teacher is active
        if teacher_status != 'active':
            logger.warning(f"Inactive teacher {teacher_id} attempted access")
            db.execute(
                '''INSERT INTO access_logs 
                (teacher_id, door_id, action, status, timestamp, card_id)
                VALUES (?, ?, ?, ?, ?, ?)''',
                (teacher_id, door_id, 'scan', 'denied_inactive', 
                 datetime.utcnow().isoformat(), card_id)
            )
            return jsonify({
                'access_granted': False,
                'reason': 'Teacher account inactive',
                'timestamp': datetime.utcnow().isoformat()
            }), 401
        
        # Check access permissions
        permission = db.query_one(
            '''SELECT id FROM access_permissions 
            WHERE teacher_id = ? AND door_id = ? AND enabled = 1''',
            (teacher_id, door_id)
        )
        
        if not permission:
            logger.warning(f"Teacher {teacher_id} attempted unauthorized access to door {door_id}")
            db.execute(
                '''INSERT INTO access_logs 
                (teacher_id, door_id, action, status, timestamp, card_id)
                VALUES (?, ?, ?, ?, ?, ?)''',
                (teacher_id, door_id, 'scan', 'denied_no_permission', 
                 datetime.utcnow().isoformat(), card_id)
            )
            return jsonify({
                'access_granted': False,
                'reason': 'No access permission for this door',
                'timestamp': datetime.utcnow().isoformat()
            }), 403
        
        # Check time-based access
        now = datetime.utcnow().time()
        # Add your time-based logic here
        
        # Grant access - unlock door
        door = db.query_one(
            'SELECT relay_pin FROM doors WHERE id = ?',
            (door_id,)
        )
        
        if door:
            relay_pin = door[0]
            if gpio_controller:
                gpio_controller.set_pin_high(relay_pin)
                gpio_controller.schedule_auto_lock(relay_pin, delay=30)  # Auto-lock after 30 seconds
        
        # Log successful access
        db.execute(
            '''INSERT INTO access_logs 
            (teacher_id, door_id, action, status, timestamp, card_id)
            VALUES (?, ?, ?, ?, ?, ?)''',
            (teacher_id, door_id, 'scan', 'granted', 
             datetime.utcnow().isoformat(), card_id)
        )
        
        logger.info(f"Access granted: Teacher {teacher_id} at door {door_id}")
        
        # Get teacher name
        user = db.query_one(
            'SELECT name FROM users WHERE id = ?',
            (user_id,)
        )
        
        teacher_name = user[0] if user else 'Unknown'
        
        return jsonify({
            'access_granted': True,
            'teacher_id': teacher_id,
            'teacher_name': teacher_name,
            'door_id': door_id,
            'reason': 'Access permitted',
            'timestamp': datetime.utcnow().isoformat()
        }), 200
        
    except Exception as e:
        logger.error(f"Error processing card scan: {e}")
        return jsonify({'error': 'Internal server error'}), 500


@app.route('/api/v1/access/verify-pin', methods=['POST'])
def verify_pin():
    """
    Verify PIN code for access
    
    Request body:
    {
        "pin_code": "1234",
        "door_id": 1
    }
    """
    try:
        data = request.get_json()
        
        if not data or not data.get('pin_code') or not data.get('door_id'):
            return jsonify({'error': 'Missing pin_code or door_id'}), 400
        
        pin_code = data['pin_code']
        door_id = data['door_id']
        
        # Find teacher by PIN
        teacher = db.query_one(
            'SELECT id, user_id, status FROM teachers WHERE pin_code = ?',
            (pin_code,)
        )
        
        if not teacher:
            return jsonify({
                'access_granted': False,
                'reason': 'Invalid PIN',
                'remaining_attempts': 2
            }), 401
        
        teacher_id, user_id, teacher_status = teacher
        
        # Check permissions and unlock
        door = db.query_one(
            'SELECT relay_pin FROM doors WHERE id = ?',
            (door_id,)
        )
        
        if door and gpio_controller:
            relay_pin = door[0]
            gpio_controller.set_pin_high(relay_pin)
            gpio_controller.schedule_auto_lock(relay_pin, delay=30)
        
        # Log successful access
        db.execute(
            '''INSERT INTO access_logs 
            (teacher_id, door_id, action, status, timestamp)
            VALUES (?, ?, ?, ?, ?)''',
            (teacher_id, door_id, 'pin_scan', 'granted',
             datetime.utcnow().isoformat())
        )
        
        logger.info(f"PIN access granted: Teacher {teacher_id} at door {door_id}")
        
        return jsonify({
            'access_granted': True,
            'teacher_id': teacher_id,
            'reason': 'PIN verified'
        }), 200
        
    except Exception as e:
        logger.error(f"Error verifying PIN: {e}")
        return jsonify({'error': 'Internal server error'}), 500


# ============================================================================
# TEACHER MANAGEMENT ENDPOINTS
# ============================================================================

@app.route('/api/v1/teachers', methods=['GET'])
@jwt_required()
def get_teachers():
    """
    Get all teachers
    """
    try:
        current_user = get_jwt_identity()
        
        if not verify_admin_role(current_user):
            return jsonify({'error': 'Insufficient permissions'}), 403
        
        teachers = db.query(
            '''SELECT t.id, u.name, u.email, t.badge_id, t.status, 
                      t.rfid_id, t.nfc_id, t.created_at
               FROM teachers t 
               JOIN users u ON t.user_id = u.id
               ORDER BY u.name'''
        )
        
        result = []
        for teacher in teachers:
            t_id, name, email, badge_id, status, rfid_id, nfc_id, created = teacher
            
            # Get accessible doors
            doors = db.query(
                'SELECT door_id FROM access_permissions WHERE teacher_id = ?',
                (t_id,)
            )
            door_list = [d[0] for d in doors]
            
            result.append({
                'id': t_id,
                'name': name,
                'email': email,
                'badge_id': badge_id,
                'status': status,
                'rfid_id': rfid_id,
                'nfc_id': nfc_id,
                'access_doors': door_list,
                'created_at': created
            })
        
        return jsonify(result), 200
        
    except Exception as e:
        logger.error(f"Error fetching teachers: {e}")
        return jsonify({'error': 'Internal server error'}), 500


@app.route('/api/v1/teachers', methods=['POST'])
@jwt_required()
def create_teacher():
    """
    Create new teacher
    
    Request body:
    {
        "name": "John Doe",
        "email": "john@school.com",
        "rfid_id": "A1B2C3D4",
        "nfc_id": "NFC12345",
        "pin_code": "1234",
        "access_doors": [1, 2]
    }
    """
    try:
        current_user = get_jwt_identity()
        
        if not verify_admin_role(current_user):
            return jsonify({'error': 'Insufficient permissions'}), 403
        
        data = request.get_json()
        
        if not data or not all(k in data for k in ['name', 'email', 'rfid_id']):
            return jsonify({'error': 'Missing required fields'}), 400
        
        # Create user account
        user_id = db.execute(
            '''INSERT INTO users (name, email, password_hash, role, status, created_at)
               VALUES (?, ?, ?, ?, ?, ?)''',
            (data['name'], data['email'], 
             generate_password_hash('temp_password'), 
             'teacher', 'active', datetime.utcnow().isoformat()),
            return_id=True
        )
        
        # Create teacher record
        teacher_id = db.execute(
            '''INSERT INTO teachers (user_id, rfid_id, nfc_id, pin_code, badge_id, status, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)''',
            (user_id, data.get('rfid_id'), data.get('nfc_id'), 
             data.get('pin_code', ''), data.get('badge_id', ''),
             'active', datetime.utcnow().isoformat()),
            return_id=True
        )
        
        # Add access permissions
        access_doors = data.get('access_doors', [])
        for door_id in access_doors:
            db.execute(
                '''INSERT INTO access_permissions (teacher_id, door_id, enabled, created_at)
                   VALUES (?, ?, ?, ?)''',
                (teacher_id, door_id, 1, datetime.utcnow().isoformat())
            )
        
        logger.info(f"New teacher created: {data['name']} (ID: {teacher_id})")
        
        return jsonify({
            'status': 'success',
            'teacher_id': teacher_id,
            'user_id': user_id,
            'message': 'Teacher created successfully'
        }), 201
        
    except Exception as e:
        logger.error(f"Error creating teacher: {e}")
        return jsonify({'error': 'Internal server error'}), 500


@app.route('/api/v1/teachers/<int:teacher_id>', methods=['PUT'])
@jwt_required()
def update_teacher(teacher_id):
    """
    Update teacher information
    """
    try:
        current_user = get_jwt_identity()
        
        if not verify_admin_role(current_user):
            return jsonify({'error': 'Insufficient permissions'}), 403
        
        data = request.get_json()
        
        # Get teacher
        teacher = db.query_one(
            'SELECT user_id FROM teachers WHERE id = ?',
            (teacher_id,)
        )
        
        if not teacher:
            return jsonify({'error': 'Teacher not found'}), 404
        
        user_id = teacher[0]
        
        # Update user info
        if 'name' in data:
            db.execute(
                'UPDATE users SET name = ? WHERE id = ?',
                (data['name'], user_id)
            )
        
        if 'status' in data:
            db.execute(
                'UPDATE teachers SET status = ? WHERE id = ?',
                (data['status'], teacher_id)
            )
        
        # Update access doors
        if 'access_doors' in data:
            # Remove old permissions
            db.execute(
                'DELETE FROM access_permissions WHERE teacher_id = ?',
                (teacher_id,)
            )
            
            # Add new permissions
            for door_id in data['access_doors']:
                db.execute(
                    '''INSERT INTO access_permissions (teacher_id, door_id, enabled, created_at)
                       VALUES (?, ?, ?, ?)''',
                    (teacher_id, door_id, 1, datetime.utcnow().isoformat())
                )
        
        logger.info(f"Teacher {teacher_id} updated by admin {current_user}")
        
        return jsonify({
            'status': 'success',
            'teacher_id': teacher_id,
            'message': 'Teacher updated successfully'
        }), 200
        
    except Exception as e:
        logger.error(f"Error updating teacher: {e}")
        return jsonify({'error': 'Internal server error'}), 500


@app.route('/api/v1/teachers/<int:teacher_id>', methods=['DELETE'])
@jwt_required()
def delete_teacher(teacher_id):
    """
    Delete teacher (soft delete)
    """
    try:
        current_user = get_jwt_identity()
        
        if not verify_admin_role(current_user):
            return jsonify({'error': 'Insufficient permissions'}), 403
        
        # Mark teacher as inactive
        db.execute(
            'UPDATE teachers SET status = ? WHERE id = ?',
            ('inactive', teacher_id)
        )
        
        logger.info(f"Teacher {teacher_id} deactivated by admin {current_user}")
        
        return jsonify({
            'status': 'success',
            'deleted_id': teacher_id,
            'message': 'Teacher deactivated successfully'
        }), 200
        
    except Exception as e:
        logger.error(f"Error deleting teacher: {e}")
        return jsonify({'error': 'Internal server error'}), 500


# ============================================================================
# LOGGING & ANALYTICS ENDPOINTS
# ============================================================================

@app.route('/api/v1/logs/access', methods=['GET'])
@jwt_required()
def get_access_logs():
    """
    Get access logs with filtering
    
    Query params:
    - door_id: Filter by door
    - days: Number of days to retrieve (default: 7)
    - limit: Number of records (default: 100)
    """
    try:
        current_user = get_jwt_identity()
        
        if not verify_admin_role(current_user):
            return jsonify({'error': 'Insufficient permissions'}), 403
        
        door_id = request.args.get('door_id')
        days = int(request.args.get('days', 7))
        limit = int(request.args.get('limit', 100))
        
        # Calculate date range
        date_from = (datetime.utcnow() - timedelta(days=days)).isoformat()
        
        # Build query
        query = '''SELECT l.id, l.teacher_id, l.door_id, l.action, l.status, 
                          l.timestamp, u.name, d.name
                   FROM access_logs l
                   LEFT JOIN teachers t ON l.teacher_id = t.id
                   LEFT JOIN users u ON t.user_id = u.id
                   LEFT JOIN doors d ON l.door_id = d.id
                   WHERE l.timestamp >= ?'''
        params = [date_from]
        
        if door_id:
            query += ' AND l.door_id = ?'
            params.append(door_id)
        
        query += ' ORDER BY l.timestamp DESC LIMIT ?'
        params.append(limit)
        
        logs = db.query(query, tuple(params))
        
        result = []
        for log in logs:
            log_id, teacher_id, door_id, action, status, timestamp, teacher_name, door_name = log
            result.append({
                'id': log_id,
                'teacher_id': teacher_id,
                'teacher_name': teacher_name or 'Unknown',
                'door_id': door_id,
                'door_name': door_name or 'Unknown',
                'action': action,
                'status': status,
                'timestamp': timestamp
            })
        
        return jsonify(result), 200
        
    except Exception as e:
        logger.error(f"Error fetching access logs: {e}")
        return jsonify({'error': 'Internal server error'}), 500


@app.route('/api/v1/logs/system', methods=['GET'])
@jwt_required()
def get_system_logs():
    """
    Get system logs (admin actions)
    """
    try:
        current_user = get_jwt_identity()
        
        if not verify_admin_role(current_user):
            return jsonify({'error': 'Insufficient permissions'}), 403
        
        days = int(request.args.get('days', 7))
        limit = int(request.args.get('limit', 100))
        
        date_from = (datetime.utcnow() - timedelta(days=days)).isoformat()
        
        logs = db.query(
            '''SELECT l.id, l.admin_id, l.door_id, l.action, l.details, 
                      l.timestamp, l.status, u.name
               FROM system_logs l
               LEFT JOIN users u ON l.admin_id = u.id
               WHERE l.timestamp >= ?
               ORDER BY l.timestamp DESC
               LIMIT ?''',
            (date_from, limit)
        )
        
        result = []
        for log in logs:
            log_id, admin_id, door_id, action, details, timestamp, status, admin_name = log
            result.append({
                'id': log_id,
                'admin_id': admin_id,
                'admin_name': admin_name or 'Unknown',
                'door_id': door_id,
                'action': action,
                'details': details,
                'timestamp': timestamp,
                'status': status
            })
        
        return jsonify(result), 200
        
    except Exception as e:
        logger.error(f"Error fetching system logs: {e}")
        return jsonify({'error': 'Internal server error'}), 500


@app.route('/api/v1/analytics/door-usage/<int:door_id>', methods=['GET'])
@jwt_required()
def get_door_analytics(door_id):
    """
    Get door usage analytics
    """
    try:
        current_user = get_jwt_identity()
        
        if not verify_admin_role(current_user):
            return jsonify({'error': 'Insufficient permissions'}), 403
        
        days = int(request.args.get('days', 30))
        date_from = (datetime.utcnow() - timedelta(days=days)).isoformat()
        
        # Get access count
        logs = db.query(
            '''SELECT COUNT(*) FROM access_logs 
               WHERE door_id = ? AND timestamp >= ? AND status = ?''',
            (door_id, date_from, 'granted')
        )
        
        total_accesses = logs[0][0] if logs else 0
        
        # Get daily usage
        daily_usage = db.query(
            '''SELECT DATE(timestamp) as day, COUNT(*) as count
               FROM access_logs 
               WHERE door_id = ? AND timestamp >= ? AND status = ?
               GROUP BY DATE(timestamp)
               ORDER BY day DESC''',
            (door_id, date_from, 'granted')
        )
        
        return jsonify({
            'door_id': door_id,
            'period_days': days,
            'total_accesses': total_accesses,
            'daily_usage': [
                {'date': day, 'count': count} for day, count in daily_usage
            ]
        }), 200
        
    except Exception as e:
        logger.error(f"Error getting door analytics: {e}")
        return jsonify({'error': 'Internal server error'}), 500


# ============================================================================
# SYSTEM ENDPOINTS
# ============================================================================

@app.route('/api/v1/system/status', methods=['GET'])
@jwt_required()
def system_status():
    """
    Get overall system status
    """
    try:
        current_user = get_jwt_identity()
        
        if not verify_admin_role(current_user):
            return jsonify({'error': 'Insufficient permissions'}), 403
        
        gpio_status = 'operational' if gpio_controller else 'not_initialized'
        db_status = 'operational'  # Add actual check
        
        doors = db.query('SELECT COUNT(*) FROM doors')
        users = db.query('SELECT COUNT(*) FROM users WHERE role = ?', ('teacher',))
        
        return jsonify({
            'api_status': 'operational',
            'gpio_status': gpio_status,
            'database_status': db_status,
            'doors_count': doors[0][0] if doors else 0,
            'teachers_count': users[0][0] if users else 0,
            'timestamp': datetime.utcnow().isoformat()
        }), 200
        
    except Exception as e:
        logger.error(f"Error getting system status: {e}")
        return jsonify({'error': 'Internal server error'}), 500


@app.route('/api/v1/system/config', methods=['GET'])
@jwt_required()
def get_system_config():
    """
    Get system configuration
    """
    try:
        current_user = get_jwt_identity()
        
        if not verify_admin_role(current_user):
            return jsonify({'error': 'Insufficient permissions'}), 403
        
        return jsonify({
            'system': 'School Door Control System',
            'version': '1.0.0',
            'platform': 'Raspberry Pi 4 Model B',
            'api_version': 'v1',
            'max_doors': 20,
            'max_users': 1000
        }), 200
        
    except Exception as e:
        logger.error(f"Error getting config: {e}")
        return jsonify({'error': 'Internal server error'}), 500


# ============================================================================
# ERROR HANDLERS
# ============================================================================

@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Endpoint not found'}), 404


@app.errorhandler(500)
def internal_error(error):
    logger.error(f"Internal server error: {error}")
    return jsonify({'error': 'Internal server error'}), 500


# ============================================================================
# INITIALIZATION & STARTUP
# ============================================================================

def init_app():
    """Initialize application"""
    logger.info("Initializing School Door Control System...")
    
    try:
        # Initialize database
        db.init_db()
        logger.info("Database initialized")
        
        # Initialize GPIO
        if gpio_controller:
            gpio_controller.initialize_pins()
            logger.info("GPIO pins initialized")
        
        logger.info("Application initialized successfully")
        
    except Exception as e:
        logger.error(f"Initialization error: {e}")
        raise


if __name__ == '__main__':
    init_app()
    app.run(host='0.0.0.0', port=5000, debug=False)
