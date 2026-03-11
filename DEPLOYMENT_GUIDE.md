# School Door Control System - Complete Deployment Guide

## Table of Contents
1. [Hardware Setup](#hardware-setup)
2. [Raspberry Pi Configuration](#raspberry-pi-configuration)
3. [Installation Steps](#installation-steps)
4. [Configuration](#configuration)
5. [Testing](#testing)
6. [Operation](#operation)
7. [Troubleshooting](#troubleshooting)
8. [Security Hardening](#security-hardening)

---

## Hardware Setup

### Components Required

#### Raspberry Pi 4 Model B
- 4GB RAM minimum (8GB recommended)
- 32GB microSD card or larger
- 5V 3A power supply
- Heatsinks and cooling case

#### Door Lock Hardware
- 12V Solenoid Locks (3 units): $30-50 each
- Relay Modules (8-channel 5V): $8-15 each
- Magnetic Door Sensors: $5-10 each
- Terminal Connectors & Wiring
- 12V Power Supply 2A: $15-20

#### RFID/NFC Hardware (Optional)
- RC522 RFID Reader Module: $5-10
- PN532 NFC Reader Module: $15-25
- RFID Tags/Cards: $0.50 each
- NFC Cards: $1-2 each

### Circuit Diagram

```
RASPBERRY PI GPIO PINS:
├─ GPIO 17 → Relay 1 (Door 1 Lock)
├─ GPIO 27 → Magnetic Switch 1 (Door 1 Status)
├─ GPIO 22 → Relay 2 (Door 2 Lock)
├─ GPIO 23 → Magnetic Switch 2 (Door 2 Status)
├─ GPIO 24 → Relay 3 (Door 3 Lock)
├─ GPIO 25 → Magnetic Switch 3 (Door 3 Status)
├─ GPIO 2 (SDA) → I2C Data (RFID/NFC)
├─ GPIO 3 (SCL) → I2C Clock (RFID/NFC)
├─ GPIO 14 (TX) → Serial Transmit
└─ GPIO 15 (RX) → Serial Receive

RELAY WIRING:
5V GPIO Pin → Relay Signal (IN)
GND → Relay Ground
12V Power → Relay VCC
12V Power → Solenoid (through relay contacts)
GND → Solenoid (through relay contacts)

DOOR SENSOR WIRING:
Door Sensor Contact 1 → GPIO Pin
Door Sensor Contact 2 → GND
(Magnetic switch: closed = 0, open = 1)
```

### Hardware Assembly Steps

1. **Mount Relay Modules**
   - Attach relay modules to GPIO breakout board
   - Connect signal pins to GPIO pins
   - Connect VCC and GND

2. **Connect Solenoid Locks**
   - Wire 12V solenoids through relay contacts
   - Add diode across solenoid coil for protection
   - Secure wiring in conduit

3. **Install Magnetic Sensors**
   - Mount sensors on door frame and door
   - Wire to GPIO input pins via pull-up resistors
   - Test open/close detection

4. **Connect RFID Reader (Optional)**
   - Wire RC522 to I2C pins
   - Or use UART connection for serial RFID reader

5. **Test All Connections**
   - Verify no short circuits
   - Test continuity with multimeter
   - Power up and check GPIO states

---

## Raspberry Pi Configuration

### Initial Setup

1. **Prepare SD Card**
   ```bash
   # Download Raspberry Pi OS from https://www.raspberrypi.com/downloads/
   # Use Raspberry Pi Imager to write to microSD
   ```

2. **First Boot**
   - Insert SD card
   - Connect display, keyboard, mouse
   - Power on and complete initial setup

3. **Enable Interfaces**
   ```bash
   sudo raspi-config
   # Navigate to:
   # - Interface Options → GPIO → Enable
   # - Interface Options → I2C → Enable
   # - Interface Options → Serial Port → Enable
   # - Interface Options → SSH → Enable
   ```

4. **Network Setup**
   ```bash
   # Connect to WiFi or Ethernet
   # Check IP address:
   hostname -I
   ```

### System Updates

```bash
sudo apt-get update
sudo apt-get upgrade -y
sudo apt-get autoremove -y
```

### Enable SSH for Remote Access

```bash
sudo systemctl enable ssh
sudo systemctl start ssh

# Generate SSH key on your computer:
ssh-keygen -t rsa -b 4096
ssh-copy-id -i ~/.ssh/id_rsa.pub pi@<PI_IP>

# Then SSH without password:
ssh pi@<PI_IP>
```

---

## Installation Steps

### Step 1: Clone or Copy Application

```bash
# Option 1: Clone from GitHub
cd ~
git clone https://github.com/yourschool/door-control-system.git
cd door-control-system

# Option 2: Copy files manually
mkdir -p ~/door-control-system
cd ~/door-control-system
# Copy all .py files, requirements.txt, etc.
```

### Step 2: Install Dependencies

```bash
sudo apt-get install -y python3-pip python3-dev python3-venv git sqlite3

# Install Python packages
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt --break-system-packages
```

### Step 3: Initialize Database

```bash
# Create database and tables
python3 database.py

# Output should show:
# Database initialization completed!
# Default admin credentials:
#   Email: admin@school.com
#   Password: admin123
```

### Step 4: Configure Environment

Create `.env` file:

```bash
cat > .env << 'EOF'
# Flask Configuration
FLASK_ENV=production
FLASK_SECRET_KEY=$(python3 -c 'import secrets; print(secrets.token_hex(32))')
JWT_SECRET_KEY=$(python3 -c 'import secrets; print(secrets.token_hex(32))')

# Database
DB_PATH=school_doors.db

# Server
SERVER_HOST=0.0.0.0
SERVER_PORT=5000

# Security
MAX_LOGIN_ATTEMPTS=5
LOCKOUT_DURATION=900

# GPIO
GPIO_MODE=BCM
GPIO_WARNINGS=False

# Features
ENABLE_RFID=True
ENABLE_NFC=True
ENABLE_PIN=True
EOF
```

### Step 5: Test Application Locally

```bash
# Start Flask development server
python3 app.py

# In another terminal, test API:
curl -X GET http://localhost:5000/api/v1/system/status
```

### Step 6: Setup Systemd Service

```bash
# Copy service file
sudo cp door-control.service /etc/systemd/system/

# Edit paths in service file if needed
sudo nano /etc/systemd/system/door-control.service

# Enable and start
sudo systemctl daemon-reload
sudo systemctl enable door-control.service
sudo systemctl start door-control.service

# Check status
sudo systemctl status door-control.service

# View logs
sudo journalctl -u door-control -f
```

### Step 7: Setup Web Server (Nginx)

```bash
# Install Nginx
sudo apt-get install -y nginx

# Create configuration
sudo tee /etc/nginx/sites-available/door-control > /dev/null <<'EOF'
server {
    listen 80;
    server_name _;

    client_max_body_size 10M;

    location /api/ {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 60s;
    }

    location / {
        root /var/www/door-control-dashboard;
        try_files $uri $uri/ /index.html;
    }
}
EOF

# Enable site
sudo ln -s /etc/nginx/sites-available/door-control /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

### Step 8: Deploy Web Dashboard

```bash
# Build React dashboard (requires Node.js)
cd dashboard
npm install
npm run build

# Copy built files
sudo mkdir -p /var/www/door-control-dashboard
sudo cp -r build/* /var/www/door-control-dashboard/
sudo chown -R www-data:www-data /var/www/door-control-dashboard
```

---

## Configuration

### API Configuration

Edit `config.py`:

```python
# Security settings
JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=24)
RATE_LIMIT_REQUESTS = 10  # Requests per second

# Door control
DEFAULT_UNLOCK_DURATION = 30  # Seconds
AUTO_LOCK_ENABLED = True
AUTO_LOCK_TIMEOUT = 30  # Seconds

# Features
ENABLE_RFID = True
ENABLE_NFC = True
ENABLE_PIN = True
```

### GPIO Pin Configuration

Edit `gpio_controller.py`:

```python
# Customize pins based on your wiring
DOOR_1_RELAY = 17
DOOR_1_SENSOR = 27
DOOR_2_RELAY = 22
DOOR_2_SENSOR = 23
DOOR_3_RELAY = 24
DOOR_3_SENSOR = 25
```

### Default Admin Account

**⚠️ CRITICAL: Change immediately after first login**

Default credentials:
- Email: `admin@school.com`
- Password: `admin123`

To change:

```bash
python3 << 'EOF'
from database import Database
from werkzeug.security import generate_password_hash

db = Database()
new_password = input("Enter new admin password: ")
db.execute(
    'UPDATE users SET password_hash = ? WHERE role = ?',
    (generate_password_hash(new_password), 'admin')
)
print("Admin password updated!")
EOF
```

---

## Testing

### Unit Tests

```bash
# Run GPIO tests
python3 -m pytest tests/test_gpio.py -v

# Run database tests
python3 -m pytest tests/test_database.py -v

# Run API tests
python3 -m pytest tests/test_api.py -v
```

### Manual Testing

```bash
# Test API endpoints
# Login
curl -X POST http://localhost:5000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@school.com","password":"admin123"}'

# Get doors (use token from login)
curl -X GET http://localhost:5000/api/v1/doors \
  -H "Authorization: Bearer <TOKEN>"

# Control door
curl -X POST http://localhost:5000/api/v1/doors/1/unlock \
  -H "Authorization: Bearer <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{"reason":"Test unlock"}'
```

### Hardware Testing

```bash
# Test GPIO functionality
python3 gpio_controller.py

# Test individual pins
python3 << 'EOF'
from gpio_controller import GPIOController
gpio = GPIOController()
gpio.initialize_pins()

# Test relay
gpio.set_pin_high(17)  # Unlock
print("Door 1 relay activated")
gpio.set_pin_low(17)   # Lock
print("Door 1 relay deactivated")

# Test sensor
state = gpio.read_pin(27)
print(f"Door 1 sensor state: {state}")

gpio.cleanup()
EOF
```

---

## Operation

### Daily Operations

```bash
# Check system status
curl http://localhost:5000/api/v1/system/status

# Monitor logs
sudo journalctl -u door-control -f

# Check database integrity
sqlite3 school_doors.db "PRAGMA integrity_check;"

# View access logs
sqlite3 school_doors.db "SELECT * FROM access_logs ORDER BY timestamp DESC LIMIT 20;"
```

### Adding Teachers

```python
# Via API
POST /api/v1/teachers
{
  "name": "John Doe",
  "email": "john@school.com",
  "rfid_id": "A1B2C3D4",
  "nfc_id": "NFC12345",
  "pin_code": "1234",
  "access_doors": [1, 2]
}
```

### Managing Access Permissions

```python
# Grant access to door
POST /api/v1/teachers/1/access
{
  "door_id": 2,
  "access_type": "standard"
}

# Revoke access
DELETE /api/v1/teachers/1/access/2
```

### Emergency Procedures

```bash
# Emergency unlock (requires admin password)
curl -X POST http://localhost:5000/api/v1/doors/1/emergency-unlock \
  -H "Authorization: Bearer <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{"admin_password":"password","reason":"Emergency situation"}'

# Manual unlock via GPIO
python3 << 'EOF'
from gpio_controller import GPIOController
gpio = GPIOController()
gpio.initialize_pins()
gpio.unlock_door(17)  # Unlock door 1
print("Door 1 manually unlocked")
gpio.cleanup()
EOF
```

---

## Troubleshooting

### Common Issues

#### API Server Not Starting

```bash
# Check logs
sudo journalctl -u door-control -n 50

# Manually start
cd ~/door-control-system
source venv/bin/activate
python3 app.py

# Check port availability
sudo netstat -tulpn | grep 5000
```

#### GPIO Errors

```bash
# Check if GPIO is initialized
cat /proc/device-tree/model

# Test GPIO directly
gpio readall  # Requires wiringpi

# Reset GPIO
python3 << 'EOF'
import RPi.GPIO as GPIO
GPIO.setmode(GPIO.BCM)
GPIO.cleanup()
print("GPIO cleaned up")
EOF
```

#### Database Issues

```bash
# Check database
sqlite3 school_doors.db ".tables"

# Backup and restore
cp school_doors.db school_doors.db.backup
sqlite3 school_doors.db < backup.sql
```

#### WiFi Connectivity Issues

```bash
# Check WiFi status
sudo iwconfig
sudo wpa_cli status

# Reconnect
sudo systemctl restart networking
```

---

## Security Hardening

### 1. Change Default Credentials

```bash
# Done during initial setup
```

### 2. Enable Firewall

```bash
sudo apt-get install -y ufw
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow ssh
sudo ufw allow http
sudo ufw allow https
sudo ufw enable
```

### 3. SSL/TLS Certificate

```bash
# Use Let's Encrypt with Certbot
sudo apt-get install -y certbot python3-certbot-nginx
sudo certbot certonly --nginx -d yourdomain.com

# Configure Nginx for HTTPS
# Update /etc/nginx/sites-available/door-control
```

### 4. Regular Backups

```bash
# Create backup script
cat > backup.sh << 'EOF'
#!/bin/bash
BACKUP_DIR="/var/backups/door-control"
mkdir -p $BACKUP_DIR
sqlite3 school_doors.db ".backup $BACKUP_DIR/school_doors_$(date +%Y%m%d_%H%M%S).db"
find $BACKUP_DIR -mtime +30 -delete  # Keep only 30 days
EOF

chmod +x backup.sh

# Add to crontab
(crontab -l 2>/dev/null; echo "0 2 * * * /home/pi/door-control-system/backup.sh") | crontab -
```

### 5. User Account Security

```bash
# Disable pi default password
sudo passwd -l pi

# Create application user
sudo useradd -m -s /bin/bash doorctl
sudo usermod -aG gpio doorctl

# Run service as non-root
# Update door-control.service: User=doorctl
```

### 6. Regular Updates

```bash
# Automatic updates
sudo apt-get install -y unattended-upgrades
sudo dpkg-reconfigure -plow unattended-upgrades
```

---

## Support & Maintenance

### Monthly Checklist

- [ ] Review access logs for anomalies
- [ ] Test all doors manually
- [ ] Verify backup integrity
- [ ] Update system packages
- [ ] Rotate expired credentials
- [ ] Review system logs
- [ ] Check storage usage
- [ ] Test emergency procedures

### Documentation

- Keep wiring diagram updated
- Document GPIO pin assignments
- Maintain list of teachers and access permissions
- Record all system changes
- Document emergency procedures

---

**Version**: 1.0
**Last Updated**: 2026
**Status**: Complete and Ready for Deployment
