# School Door Control System - REST API Documentation

## Base URL

```
http://<RASPBERRY_PI_IP>:5000/api/v1
```

## Authentication

All endpoints (except `/auth/login`) require a valid JWT token in the `Authorization` header:

```
Authorization: Bearer <JWT_TOKEN>
```

---

## Authentication Endpoints

### 1. Login

**Endpoint**: `POST /auth/login`

Login with email and password to receive JWT token.

**Request**:
```json
{
  "email": "admin@school.com",
  "password": "admin123"
}
```

**Response** (200 OK):
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "user_id": 1,
  "email": "admin@school.com",
  "role": "admin",
  "expires_in": 86400
}
```

**Error Responses**:
- 400: Missing email or password
- 401: Invalid credentials
- 401: User account inactive

---

### 2. Verify Token

**Endpoint**: `GET /auth/verify-token`

Verify if current JWT token is still valid.

**Headers**:
```
Authorization: Bearer <JWT_TOKEN>
```

**Response** (200 OK):
```json
{
  "valid": true,
  "user_id": 1
}
```

**Error Response**:
- 401: Invalid token

---

### 3. Logout

**Endpoint**: `POST /auth/logout`

Logout current session (client-side token deletion).

**Headers**:
```
Authorization: Bearer <JWT_TOKEN>
```

**Response** (200 OK):
```json
{
  "message": "Logged out successfully"
}
```

---

## Door Control Endpoints

### 1. Get All Doors

**Endpoint**: `GET /doors`

Get list of all doors with current status.

**Headers**:
```
Authorization: Bearer <JWT_TOKEN>
```

**Response** (200 OK):
```json
[
  {
    "id": 1,
    "name": "Classroom A",
    "location": "Building 1, Floor 2",
    "status": "locked",
    "sensor_status": "closed",
    "relay_pin": 17,
    "sensor_pin": 27,
    "last_updated": "2026-02-25T10:30:45.123456"
  },
  {
    "id": 2,
    "name": "Classroom B",
    "location": "Building 1, Floor 2",
    "status": "unlocked",
    "sensor_status": "closed",
    "relay_pin": 22,
    "sensor_pin": 23,
    "last_updated": "2026-02-25T10:35:20.654321"
  }
]
```

---

### 2. Get Door Status

**Endpoint**: `GET /doors/<door_id>/status`

Get detailed status of a specific door.

**Parameters**:
- `door_id` (integer, required): Door ID

**Headers**:
```
Authorization: Bearer <JWT_TOKEN>
```

**Response** (200 OK):
```json
{
  "id": 1,
  "name": "Classroom A",
  "location": "Building 1, Floor 2",
  "status": "locked",
  "relay_pin": 17,
  "sensor_pin": 27,
  "sensor_status": "closed",
  "locked": true,
  "last_updated": "2026-02-25T10:30:45.123456",
  "timestamp": "2026-02-25T10:35:50.123456"
}
```

**Sensor Status Values**:
- `"closed"`: Door sensor shows door closed (GPIO = 0)
- `"open"`: Door sensor shows door open (GPIO = 1)
- `"unknown"`: Cannot read sensor (GPIO error)

**Error Responses**:
- 401: Unauthorized
- 404: Door not found

---

### 3. Lock Door

**Endpoint**: `POST /doors/<door_id>/lock`

Lock a specific door immediately. Requires admin role.

**Parameters**:
- `door_id` (integer, required): Door ID

**Headers**:
```
Authorization: Bearer <JWT_TOKEN>
Content-Type: application/json
```

**Request Body**:
```json
{
  "reason": "Administrative lock for maintenance"
}
```

**Response** (200 OK):
```json
{
  "status": "success",
  "door_id": 1,
  "action": "lock",
  "timestamp": "2026-02-25T10:35:50.123456"
}
```

**Error Responses**:
- 403: Insufficient permissions
- 404: Door not found
- 500: GPIO control error

---

### 4. Unlock Door

**Endpoint**: `POST /doors/<door_id>/unlock`

Unlock a specific door. Requires admin role.

**Parameters**:
- `door_id` (integer, required): Door ID

**Headers**:
```
Authorization: Bearer <JWT_TOKEN>
Content-Type: application/json
```

**Request Body**:
```json
{
  "reason": "Teacher access",
  "duration": 30
}
```

**Response** (200 OK):
```json
{
  "status": "success",
  "door_id": 1,
  "action": "unlock",
  "duration": 30,
  "timestamp": "2026-02-25T10:35:50.123456"
}
```

**Parameters**:
- `reason` (string, optional): Reason for unlock (logged)
- `duration` (integer, optional): Auto-lock after N seconds (default: 30)

**Error Responses**:
- 403: Insufficient permissions
- 404: Door not found

---

### 5. Toggle Door

**Endpoint**: `POST /doors/<door_id>/toggle`

Toggle door lock/unlock state. Requires admin role.

**Parameters**:
- `door_id` (integer, required): Door ID

**Headers**:
```
Authorization: Bearer <JWT_TOKEN>
```

**Response** (200 OK):
```json
{
  "status": "success",
  "door_id": 1,
  "new_status": "unlocked",
  "timestamp": "2026-02-25T10:35:50.123456"
}
```

---

### 6. Emergency Unlock

**Endpoint**: `POST /doors/<door_id>/emergency-unlock`

Emergency unlock with admin password verification. Requires admin role.

**Parameters**:
- `door_id` (integer, required): Door ID

**Headers**:
```
Authorization: Bearer <JWT_TOKEN>
Content-Type: application/json
```

**Request Body**:
```json
{
  "admin_password": "admin_password",
  "reason": "Safety emergency - power outage"
}
```

**Response** (200 OK):
```json
{
  "status": "success",
  "door_id": 1,
  "action": "emergency_unlock",
  "timestamp": "2026-02-25T10:35:50.123456"
}
```

**Error Responses**:
- 400: Missing admin password
- 403: Insufficient permissions
- 401: Invalid admin password

---

## RFID/NFC Card Access Endpoints

### 1. Card Scan

**Endpoint**: `POST /access/card-scan`

Process RFID/NFC card scan for door access. No authentication required.

**Headers**:
```
Content-Type: application/json
```

**Request Body**:
```json
{
  "card_id": "A1B2C3D4",
  "door_id": 1,
  "timestamp": "2026-02-25T10:35:50.123456"
}
```

**Response** (200 OK - Access Granted):
```json
{
  "access_granted": true,
  "teacher_id": 5,
  "teacher_name": "John Doe",
  "door_id": 1,
  "reason": "Access permitted",
  "timestamp": "2026-02-25T10:35:50.123456"
}
```

**Response** (401 - Access Denied):
```json
{
  "access_granted": false,
  "reason": "Card not registered",
  "timestamp": "2026-02-25T10:35:50.123456"
}
```

**Possible Denial Reasons**:
- `"Card not registered"`: Card ID not found in system
- `"Teacher account inactive"`: Teacher status is inactive
- `"No access permission for this door"`: Teacher doesn't have access to this door
- `"Access outside allowed hours"`: Current time outside access window

---

### 2. Verify PIN

**Endpoint**: `POST /access/verify-pin`

Verify PIN code for door access. No authentication required.

**Headers**:
```
Content-Type: application/json
```

**Request Body**:
```json
{
  "pin_code": "1234",
  "door_id": 1
}
```

**Response** (200 OK - PIN Verified):
```json
{
  "access_granted": true,
  "teacher_id": 5,
  "reason": "PIN verified"
}
```

**Response** (401 - Invalid PIN):
```json
{
  "access_granted": false,
  "reason": "Invalid PIN",
  "remaining_attempts": 2
}
```

---

## Teacher Management Endpoints

### 1. Get All Teachers

**Endpoint**: `GET /teachers`

Get list of all teachers. Requires admin role.

**Headers**:
```
Authorization: Bearer <JWT_TOKEN>
```

**Response** (200 OK):
```json
[
  {
    "id": 1,
    "name": "John Doe",
    "email": "john@school.com",
    "badge_id": "BADGE001",
    "status": "active",
    "rfid_id": "A1B2C3D4",
    "nfc_id": "NFC12345",
    "access_doors": [1, 2, 3],
    "created_at": "2026-01-15T08:30:00"
  }
]
```

---

### 2. Create Teacher

**Endpoint**: `POST /teachers`

Create new teacher account. Requires admin role.

**Headers**:
```
Authorization: Bearer <JWT_TOKEN>
Content-Type: application/json
```

**Request Body**:
```json
{
  "name": "Jane Smith",
  "email": "jane@school.com",
  "rfid_id": "E5F6G7H8",
  "nfc_id": "NFC54321",
  "pin_code": "5678",
  "badge_id": "BADGE002",
  "access_doors": [1, 2]
}
```

**Response** (201 Created):
```json
{
  "status": "success",
  "teacher_id": 2,
  "user_id": 3,
  "message": "Teacher created successfully"
}
```

**Error Responses**:
- 400: Missing required fields
- 403: Insufficient permissions

---

### 3. Update Teacher

**Endpoint**: `PUT /teachers/<teacher_id>`

Update teacher information. Requires admin role.

**Parameters**:
- `teacher_id` (integer, required): Teacher ID

**Headers**:
```
Authorization: Bearer <JWT_TOKEN>
Content-Type: application/json
```

**Request Body**:
```json
{
  "name": "Jane Smith Updated",
  "status": "inactive",
  "access_doors": [1, 3]
}
```

**Response** (200 OK):
```json
{
  "status": "success",
  "teacher_id": 2,
  "message": "Teacher updated successfully"
}
```

---

### 4. Delete Teacher

**Endpoint**: `DELETE /teachers/<teacher_id>`

Deactivate teacher account. Requires admin role.

**Parameters**:
- `teacher_id` (integer, required): Teacher ID

**Headers**:
```
Authorization: Bearer <JWT_TOKEN>
```

**Response** (200 OK):
```json
{
  "status": "success",
  "deleted_id": 2,
  "message": "Teacher deactivated successfully"
}
```

---

## Logging & Analytics Endpoints

### 1. Get Access Logs

**Endpoint**: `GET /logs/access`

Get access attempt logs. Requires admin role.

**Query Parameters**:
- `door_id` (integer, optional): Filter by door
- `days` (integer, default: 7): Number of days to retrieve
- `limit` (integer, default: 100): Maximum records to return

**Headers**:
```
Authorization: Bearer <JWT_TOKEN>
```

**Example Request**:
```
GET /logs/access?door_id=1&days=7&limit=50
```

**Response** (200 OK):
```json
[
  {
    "id": 156,
    "teacher_id": 5,
    "teacher_name": "John Doe",
    "door_id": 1,
    "door_name": "Classroom A",
    "action": "scan",
    "status": "granted",
    "timestamp": "2026-02-25T14:30:45.123456"
  },
  {
    "id": 155,
    "teacher_id": null,
    "teacher_name": "Unknown",
    "door_id": 1,
    "door_name": "Classroom A",
    "action": "scan",
    "status": "denied_unknown_card",
    "timestamp": "2026-02-25T14:28:20.654321"
  }
]
```

**Status Values**:
- `"granted"`: Access allowed
- `"denied_unknown_card"`: Card not registered
- `"denied_inactive"`: Teacher inactive
- `"denied_no_permission"`: No access permission

---

### 2. Get System Logs

**Endpoint**: `GET /logs/system`

Get admin action logs. Requires admin role.

**Query Parameters**:
- `days` (integer, default: 7): Number of days to retrieve
- `limit` (integer, default: 100): Maximum records to return

**Headers**:
```
Authorization: Bearer <JWT_TOKEN>
```

**Response** (200 OK):
```json
[
  {
    "id": 45,
    "admin_id": 1,
    "admin_name": "Administrator",
    "door_id": 1,
    "action": "emergency_unlock",
    "details": "Safety emergency - power outage",
    "timestamp": "2026-02-25T14:15:00.123456",
    "status": "success"
  }
]
```

**Action Values**:
- `"lock"`: Door locked
- `"unlock"`: Door unlocked
- `"toggle"`: Door toggled
- `"emergency_unlock"`: Emergency unlock
- `"schedule"`: Access scheduled
- `"user_add"`: Teacher added
- `"user_delete"`: Teacher deleted
- `"config_change"`: Configuration changed

---

### 3. Door Usage Analytics

**Endpoint**: `GET /analytics/door-usage/<door_id>`

Get usage analytics for a specific door. Requires admin role.

**Parameters**:
- `door_id` (integer, required): Door ID

**Query Parameters**:
- `days` (integer, default: 30): Period for analysis

**Headers**:
```
Authorization: Bearer <JWT_TOKEN>
```

**Response** (200 OK):
```json
{
  "door_id": 1,
  "period_days": 30,
  "total_accesses": 245,
  "daily_usage": [
    {
      "date": "2026-02-25",
      "count": 12
    },
    {
      "date": "2026-02-24",
      "count": 8
    }
  ]
}
```

---

## System Endpoints

### 1. System Status

**Endpoint**: `GET /system/status`

Get overall system health status. Requires admin role.

**Headers**:
```
Authorization: Bearer <JWT_TOKEN>
```

**Response** (200 OK):
```json
{
  "api_status": "operational",
  "gpio_status": "operational",
  "database_status": "operational",
  "doors_count": 3,
  "teachers_count": 25,
  "timestamp": "2026-02-25T14:30:45.123456"
}
```

---

### 2. System Configuration

**Endpoint**: `GET /system/config`

Get system configuration details. Requires admin role.

**Headers**:
```
Authorization: Bearer <JWT_TOKEN>
```

**Response** (200 OK):
```json
{
  "system": "School Door Control System",
  "version": "1.0.0",
  "platform": "Raspberry Pi 4 Model B",
  "api_version": "v1",
  "max_doors": 20,
  "max_users": 1000
}
```

---

## Error Handling

### Standard Error Response

```json
{
  "error": "Error message describing what went wrong"
}
```

### HTTP Status Codes

| Code | Meaning |
|------|---------|
| 200 | OK - Request successful |
| 201 | Created - Resource created successfully |
| 400 | Bad Request - Invalid request format |
| 401 | Unauthorized - Missing or invalid token |
| 403 | Forbidden - Insufficient permissions |
| 404 | Not Found - Resource not found |
| 500 | Internal Server Error - Server error |

---

## Rate Limiting

The API implements rate limiting to prevent abuse:

- **Default**: 10 requests per second per IP
- **Burst**: Up to 50 requests allowed
- **Lockout**: 60 seconds if limit exceeded

**Rate Limit Headers**:
```
X-RateLimit-Limit: 10
X-RateLimit-Remaining: 9
X-RateLimit-Reset: 1645786245
```

---

## Example Usage with curl

### Login

```bash
curl -X POST http://192.168.1.100:5000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email":"admin@school.com",
    "password":"admin123"
  }'
```

### Get All Doors

```bash
TOKEN="eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."

curl -X GET http://192.168.1.100:5000/api/v1/doors \
  -H "Authorization: Bearer $TOKEN"
```

### Unlock Door

```bash
curl -X POST http://192.168.1.100:5000/api/v1/doors/1/unlock \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "reason":"Teacher access",
    "duration":30
  }'
```

### Process Card Scan

```bash
curl -X POST http://192.168.1.100:5000/api/v1/access/card-scan \
  -H "Content-Type: application/json" \
  -d '{
    "card_id":"A1B2C3D4",
    "door_id":1,
    "timestamp":"2026-02-25T10:35:50"
  }'
```

---

**API Version**: 1.0  
**Last Updated**: 2026-02-25  
**Status**: Production Ready
