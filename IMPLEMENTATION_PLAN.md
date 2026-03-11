# School Door Control System - Complete Implementation Plan
## Raspberry Pi 4 Model B with REST APIs

---

## 1. SYSTEM ARCHITECTURE OVERVIEW

```
┌─────────────────────────────────────────────────────────────────┐
│                    SCHOOL DOOR CONTROL SYSTEM                    │
└─────────────────────────────────────────────────────────────────┘

┌──────────────────────┐         ┌──────────────────────┐
│  ADMINISTRATOR APP   │         │  TEACHER CARD/PASS   │
│  (Web Dashboard)     │         │  (RFID/NFC Card)     │
│  - Monitor Doors     │         │  - Access Card       │
│  - Control Locks     │         │  - PIN Badge         │
│  - Manage Users      │         │  - Mobile PIN        │
│  - View Logs         │         │                      │
└──────────────────────┘         └──────────────────────┘
          │                               │
          │                               │
          ▼                               ▼
    ┌─────────────────────────────────────────────┐
    │          RASPBERRY PI 4 MODEL B             │
    │                                             │
    │  ┌───────────────────────────────────────┐  │
    │  │   REST API Server (Flask/FastAPI)     │  │
    │  │   - Authentication Endpoints          │  │
    │  │   - Door Control Endpoints            │  │
    │  │   - Status & Monitoring               │  │
    │  │   - Logging & Analytics               │  │
    │  └───────────────────────────────────────┘  │
    │                                             │
    │  ┌───────────────────────────────────────┐  │
    │  │   SQLite Database                     │  │
    │  │   - Users/Teachers                    │  │
    │  │   - Door Configurations               │  │
    │  │   - Access Logs                       │  │
    │  │   - Credentials                       │  │
    │  └───────────────────────────────────────┘  │
    │                                             │
    │  ┌───────────────────────────────────────┐  │
    │  │   GPIO Controller Module              │  │
    │  │   - Relay Control (Solenoid Locks)    │  │
    │  │   - Door Sensors (Magnetic Switches)  │  │
    │  │   - RFID/NFC Reader Support           │  │
    │  │   - Motion Sensors (Optional)         │  │
    │  └───────────────────────────────────────┘  │
    └──────────────────────────────────────────────┘
          │                      │
          │ GPIO Pins           │ Hardware Interface
          ▼                      ▼
    ┌──────────────────────────────────────┐
    │         HARDWARE CONNECTIONS         │
    │                                      │
    │  GPIO 17: Door 1 Lock Relay         │
    │  GPIO 27: Door 1 Status Sensor      │
    │  GPIO 22: Door 2 Lock Relay         │
    │  GPIO 23: Door 2 Status Sensor      │
    │  GPIO 24: Door 3 Lock Relay         │
    │  GPIO 25: Door 3 Status Sensor      │
    │  I2C: RFID Reader Module            │
    │  Serial/USB: NFC Card Reader        │
    │                                      │
    └──────────────────────────────────────┘
```

---

## 2. DATA FLOW DIAGRAM

```
┌─────────────────────────────────────────────────────────────────┐
│                         REQUEST FLOW                             │
└─────────────────────────────────────────────────────────────────┘

SCENARIO 1: Teacher Opens Door with RFID Card
─────────────────────────────────────────────

Teacher Card (RFID) ──► Card Reader ──► REST API
                                        │
                                        ▼
                                  Authentication
                                        │
                                        ├─ Verify Card ID
                                        ├─ Check Access Rights
                                        ├─ Check Time Schedule
                                        └─ Check Access Points
                                        │
                                    ✓/✗ Result
                                        │
                              ┌─────────┴─────────┐
                              ▼                   ▼
                           GRANTED              DENIED
                              │                   │
                              ▼                   ▼
                        Activate Relay      Log Attempt
                              │               │
                              ▼               ▼
                        Door Unlocks    Send Alert
                              │
                              ▼
                        Log Entry
                              │
                              ▼
                    Update Dashboard


SCENARIO 2: Admin Controls Door via Web App
─────────────────────────────────────────────

Admin Login
    │
    ▼
Dashboard Authentication
    │
    ├─ Verify JWT Token
    ├─ Check Admin Role
    └─ Validate Session
    │
    ▼
Select Door & Action
    │
    ├─ Lock
    ├─ Unlock
    └─ Force Disable
    │
    ▼
Send REST Request
    │
    ▼
API Verification
    │
    ├─ Authenticate Admin
    ├─ Validate Door ID
    └─ Check Permissions
    │
    ▼
GPIO Control
    │
    ├─ Set Pin HIGH (Activate Relay)
    └─ Set Pin LOW (Deactivate Relay)
    │
    ▼
Update Database
    │
    ├─ Log Action
    ├─ Timestamp
    └─ Update Status
    │
    ▼
Response to Dashboard
    │
    ▼
Real-time UI Update
```

---

## 3. DATABASE SCHEMA

```sql
┌─────────────────────────────────────────────┐
│              USERS TABLE                    │
├──────────┬──────────┬──────────┬────────────┤
│ id (PK)  │ email    │ password │ role       │
│ name     │ created  │ status   │ last_login │
└──────────┴──────────┴──────────┴────────────┘

┌─────────────────────────────────────────────┐
│            TEACHERS TABLE                   │
├──────────┬──────────┬──────────┬────────────┤
│ id (PK)  │ user_id  │ rfid_id  │ nfc_id     │
│ badge_id │ pin_code │ status   │ created    │
└──────────┴──────────┴──────────┴────────────┘

┌─────────────────────────────────────────────┐
│            DOORS TABLE                      │
├──────────┬──────────┬──────────┬────────────┤
│ id (PK)  │ name     │ location │ relay_pin  │
│ sensor_pin│ status  │ created  │ updated    │
└──────────┴──────────┴──────────┴────────────┘

┌─────────────────────────────────────────────┐
│        ACCESS_PERMISSIONS TABLE             │
├──────────┬──────────┬──────────┬────────────┤
│ id (PK)  │teacher_id│ door_id  │ access_type│
│ start_time│end_time │ enabled  │ created    │
└──────────┴──────────┴──────────┴────────────┘

┌─────────────────────────────────────────────┐
│           ACCESS_LOGS TABLE                 │
├──────────┬──────────┬──────────┬────────────┤
│ id (PK)  │ teacher_id│ door_id │ timestamp  │
│ action   │ status   │ ip_addr  │ device_id  │
└──────────┴──────────┴──────────┴────────────┘

┌─────────────────────────────────────────────┐
│          SYSTEM_LOGS TABLE                  │
├──────────┬──────────┬──────────┬────────────┤
│ id (PK)  │ admin_id │ action   │ timestamp  │
│ door_id  │ details  │ ip_addr  │ status     │
└──────────┴──────────┴──────────┴────────────┘
```

---

## 4. REST API ENDPOINTS STRUCTURE

```
BASE URL: http://raspberry-pi-ip:5000/api/v1

┌─ AUTHENTICATION ENDPOINTS
│
├─ POST /auth/login
│  ├─ Input: { email, password }
│  └─ Output: { token, user_id, role }
│
├─ POST /auth/logout
│  └─ Input: { token }
│
├─ POST /auth/verify-token
│  └─ Input: { token }
│
└─ POST /auth/refresh-token
   └─ Input: { refresh_token }

┌─ DOOR CONTROL ENDPOINTS
│
├─ GET /doors
│  └─ Returns: [ { id, name, status, location, last_updated } ]
│
├─ GET /doors/<door_id>/status
│  └─ Returns: { id, name, status, locked, sensor_status, timestamp }
│
├─ POST /doors/<door_id>/lock
│  ├─ Input: { user_id, admin_password }
│  └─ Output: { status, timestamp, door_id }
│
├─ POST /doors/<door_id>/unlock
│  ├─ Input: { user_id, admin_password }
│  └─ Output: { status, timestamp, door_id }
│
├─ POST /doors/<door_id>/toggle
│  ├─ Input: { user_id, admin_password }
│  └─ Output: { status, timestamp, door_id }
│
├─ POST /doors/<door_id>/schedule
│  ├─ Input: { start_time, end_time, auto_lock }
│  └─ Output: { status, schedule_id }
│
└─ POST /doors/<door_id>/emergency-unlock
   ├─ Input: { admin_password, reason }
   └─ Output: { status, logged_action_id }

┌─ RFID/NFC READER ENDPOINTS
│
├─ POST /access/card-scan
│  ├─ Input: { card_id, door_id, timestamp }
│  └─ Output: { access_granted, teacher_name, reason }
│
├─ POST /access/verify-pin
│  ├─ Input: { pin_code, door_id }
│  └─ Output: { access_granted, remaining_attempts }
│
└─ GET /access/last-scan/<door_id>
   └─ Returns: { teacher_id, timestamp, status }

┌─ TEACHER MANAGEMENT ENDPOINTS
│
├─ GET /teachers
│  └─ Returns: [ { id, name, badge_id, status, access_doors } ]
│
├─ POST /teachers
│  ├─ Input: { name, email, rfid_id, nfc_id, pin_code }
│  └─ Output: { id, teacher_id, status }
│
├─ PUT /teachers/<teacher_id>
│  ├─ Input: { name, email, status, doors_access }
│  └─ Output: { id, updated_fields }
│
├─ DELETE /teachers/<teacher_id>
│  └─ Output: { status, deleted_id }
│
└─ POST /teachers/<teacher_id>/credentials
   ├─ Input: { rfid_id, nfc_id, pin_code }
   └─ Output: { status, credentials_updated }

┌─ LOGGING & ANALYTICS ENDPOINTS
│
├─ GET /logs/access?door_id=<id>&days=<n>
│  └─ Returns: [ { timestamp, teacher_id, action, status } ]
│
├─ GET /logs/system?days=<n>
│  └─ Returns: [ { timestamp, admin_id, action, status } ]
│
├─ GET /analytics/door-usage/<door_id>
│  └─ Returns: { daily_usage, peak_hours, failure_rate }
│
└─ GET /analytics/teacher-activity/<teacher_id>
   └─ Returns: { access_count, doors_accessed, last_access }

┌─ SYSTEM ENDPOINTS
│
├─ GET /system/status
│  └─ Returns: { pi_status, gpio_status, db_status, api_status }
│
├─ GET /system/config
│  └─ Returns: { doors_count, max_users, uptime }
│
├─ POST /system/backup
│  └─ Output: { backup_file, timestamp }
│
└─ POST /system/settings
   ├─ Input: { setting_key, setting_value }
   └─ Output: { status, updated_setting }
```

---

## 5. HARDWARE REQUIREMENTS & GPIO MAPPING

```
RASPBERRY PI 4 GPIO PIN LAYOUT:
================================

Door 1: Classroom A
├─ GPIO 17: Relay Control (Lock Solenoid)
├─ GPIO 27: Door Status Sensor (Magnetic Switch)
└─ Power: 12V Relay with 5V GPIO trigger

Door 2: Classroom B
├─ GPIO 22: Relay Control (Lock Solenoid)
├─ GPIO 23: Door Status Sensor (Magnetic Switch)
└─ Power: 12V Relay with 5V GPIO trigger

Door 3: Lab
├─ GPIO 24: Relay Control (Lock Solenoid)
├─ GPIO 25: Door Status Sensor (Magnetic Switch)
└─ Power: 12V Relay with 5V GPIO trigger

I2C Interface (for future expansion):
├─ SDA (GPIO 2): I2C Data Line
├─ SCL (GPIO 3): I2C Clock Line
└─ Address: 0x50-0x77 (for additional sensors)

UART/Serial (Optional - for card reader):
├─ TX (GPIO 14): Serial Transmit
└─ RX (GPIO 15): Serial Receive

POWER CONSIDERATIONS:
- Relay Module: 5V @ 500mA per relay
- Total Current: ~1.5A for 3 doors
- Pi Supply: 5V @ 3A minimum recommended
- External Power for Relays: 12V @ 2A PSU
```

---

## 6. TECHNOLOGY STACK

```
┌─────────────────────────────────────────┐
│       BACKEND (RASPBERRY PI)            │
├─────────────────────────────────────────┤
│ Framework: Flask / FastAPI              │
│ Python Version: 3.8+                    │
│ Database: SQLite                        │
│ GPIO Control: RPi.GPIO / gpiozero       │
│ Authentication: JWT (PyJWT)             │
│ ORM: SQLAlchemy (optional)              │
│ HTTP Server: Gunicorn                   │
│ Scheduler: APScheduler                  │
└─────────────────────────────────────────┘

┌─────────────────────────────────────────┐
│       FRONTEND (WEB DASHBOARD)          │
├─────────────────────────────────────────┤
│ Framework: React / Vue.js / Vanilla JS  │
│ HTTP Client: Axios / Fetch              │
│ State Management: Redux / Pinia / Context│
│ Charts: Chart.js / Recharts             │
│ UI Framework: Bootstrap / Tailwind      │
│ Real-time: WebSocket (Optional)         │
└─────────────────────────────────────────┘

┌─────────────────────────────────────────┐
│       DEPLOYMENT                        │
├─────────────────────────────────────────┤
│ OS: Raspberry Pi OS (32/64-bit)         │
│ Process Manager: systemd / supervisord  │
│ Reverse Proxy: Nginx (optional)         │
│ Backup: Daily automated snapshots       │
│ Monitoring: Custom health check         │
└─────────────────────────────────────────┘
```

---

## 7. SECURITY CONSIDERATIONS

```
┌─ AUTHENTICATION & AUTHORIZATION
│  ├─ JWT Token-based Authentication
│  ├─ Role-based Access Control (RBAC)
│  │  ├─ ADMIN: Full system control
│  │  ├─ TEACHER: Card-based access only
│  │  └─ SUPERVISOR: Limited control
│  ├─ Password Hashing: bcrypt
│  └─ Token Expiration: 24-48 hours

├─ NETWORK SECURITY
│  ├─ HTTPS/TLS (Self-signed cert or Let's Encrypt)
│  ├─ CORS Policy: Restrict to school domain
│  ├─ Rate Limiting: Max 10 requests/second
│  └─ DDoS Protection: Simple IP-based rate limiting

├─ DATA PROTECTION
│  ├─ Database Encryption: At-rest encryption
│  ├─ Logs: Encrypted storage with rotation
│  ├─ Credentials: Never stored in plain text
│  └─ Backup: Encrypted backup files

├─ PHYSICAL SECURITY
│  ├─ Tamper Detection: Hardware integrity checks
│  ├─ Emergency Override: Manual key override
│  ├─ Power Failure: Battery backup UPS
│  └─ Network Isolation: Dedicated WiFi network

└─ AUDIT & COMPLIANCE
   ├─ Complete Access Logging
   ├─ Change Tracking: Who, When, What
   ├─ Alert System: Unauthorized access alerts
   └─ Monthly Reports: Usage analytics
```

---

## 8. INSTALLATION & DEPLOYMENT STEPS

```
STEP 1: RASPBERRY PI SETUP
===========================
1. Flash Raspberry Pi OS (Lite or Desktop)
2. Enable SSH: sudo raspi-config → Interface Options → SSH
3. Enable I2C: sudo raspi-config → Interface Options → I2C
4. Enable UART: sudo raspi-config → Interface Options → Serial
5. Update system:
   - sudo apt-get update
   - sudo apt-get upgrade

STEP 2: INSTALL DEPENDENCIES
=============================
sudo apt-get install python3-pip python3-dev
sudo apt-get install python3-rpi.gpio
sudo apt-get install sqlite3
pip install -r requirements.txt

STEP 3: CONFIGURE GPIO & HARDWARE
==================================
1. Install GPIO Python library:
   pip install RPi.GPIO gpiozero

2. Connect relays and sensors to GPIO pins
3. Test GPIO functionality with test script
4. Verify door operation manually

STEP 4: SETUP DATABASE
=======================
python3 db_initialize.py
- Creates SQLite database
- Initializes tables
- Creates admin account

STEP 5: CONFIGURE API SERVER
=============================
1. Copy config files
2. Set environment variables
3. Start Flask/FastAPI server:
   gunicorn -w 4 -b 0.0.0.0:5000 app:app
4. Enable service:
   sudo systemctl enable door-control
   sudo systemctl start door-control

STEP 6: SETUP WEB DASHBOARD
============================
1. Build React/Vue frontend
2. Deploy to static folder
3. Configure Nginx reverse proxy
4. Enable HTTPS

STEP 7: TESTING & VALIDATION
=============================
1. Unit tests for API endpoints
2. Integration tests for GPIO control
3. Load testing: Simulate 100+ concurrent requests
4. Security testing: SQL injection, auth bypass
5. Hardware testing: All doors and sensors
```

---

## 9. MONITORING & MAINTENANCE

```
┌─ DAILY CHECKS
│  ├─ System status: /api/v1/system/status
│  ├─ Database integrity: sqlite3 check
│  ├─ Disk space: df -h
│  └─ Network connectivity: ping test

├─ WEEKLY TASKS
│  ├─ Review access logs for anomalies
│  ├─ Backup database
│  ├─ Check for firmware updates
│  └─ Verify all doors operating correctly

├─ MONTHLY TASKS
│  ├─ Rotate and archive old logs
│  ├─ Generate analytics reports
│  ├─ Update user access permissions
│  ├─ Security audit
│  └─ Performance analysis

└─ ALERTS & NOTIFICATIONS
   ├─ Failed access attempts (3+ failures)
   ├─ Door forced open (sensor malfunction)
   ├─ System errors (API down, GPIO failure)
   ├─ Unauthorized access attempts
   └─ Storage capacity warnings
```

---

## 10. SCALABILITY & FUTURE ENHANCEMENTS

```
CURRENT: 3 Doors, 50-100 Users
│
├─ Expandable to 10+ doors via additional relay modules
├─ Support for facial recognition integration
├─ Mobile app with push notifications
├─ LDAP/Active Directory integration for school directory
├─ Advanced scheduling (recurring, exceptions)
├─ Biometric authentication (fingerprint readers)
├─ Cloud backup and remote monitoring
├─ Multi-site management (multiple schools)
├─ Analytics dashboard with ML predictions
└─ Emergency lockdown mode
```

---

## 11. ERROR HANDLING & RECOVERY

```
ERROR SCENARIOS:
================

1. GPIO Pin Failure
   ├─ Detection: Read operation returns NULL
   ├─ Action: Log error, alert admin
   ├─ Recovery: Retry with exponential backoff
   └─ Fallback: Manual override option

2. Database Connection Loss
   ├─ Detection: Query timeout
   ├─ Action: Attempt reconnection (3 retries)
   ├─ Recovery: Cache critical data in memory
   └─ Fallback: Local access cache

3. API Server Crash
   ├─ Detection: Systemd monitoring
   ├─ Action: Auto-restart with delay
   ├─ Recovery: Check logs for root cause
   └─ Fallback: Manual restart via SSH

4. Network Disconnection
   ├─ Detection: Ping test failure
   ├─ Action: Queue requests locally
   ├─ Recovery: Retry when connection restored
   └─ Fallback: Local-only operation mode

5. Power Loss
   ├─ Detection: UPS monitoring
   ├─ Action: Graceful shutdown sequence
   ├─ Recovery: Auto-restart on power restoration
   └─ Fallback: Manual key emergency unlock
```

---

## 12. PERFORMANCE METRICS

```
TARGET METRICS:
===============

API Response Time:
├─ Door Lock/Unlock: < 500ms
├─ Status Check: < 100ms
├─ Authentication: < 200ms
└─ Database Query: < 50ms

System Reliability:
├─ Uptime: > 99.5%
├─ Mean Time Between Failures: > 720 hours
├─ Mean Time to Recovery: < 5 minutes
└─ Data Loss Events: 0

Scalability:
├─ Concurrent Users: 100+
├─ Requests/Second: 1000+
├─ Database Records: 1M+
└─ Log Retention: 1 Year
```

---

## Document Version
- Version: 1.0
- Last Updated: 2026
- Status: Ready for Implementation
