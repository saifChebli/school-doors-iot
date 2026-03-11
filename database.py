"""
Database Module
Handles SQLite database operations and schema initialization
"""

import sqlite3
import logging
from datetime import datetime
from pathlib import Path
from werkzeug.security import generate_password_hash

logger = logging.getLogger(__name__)

class Database:
    """
    SQLite Database Manager
    Handles all database operations for the door control system
    """
    
    def __init__(self, db_path='school_doors.db'):
        """
        Initialize database connection
        
        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path
        self.connection = None
        self.connect()
    
    def connect(self):
        """Establish database connection"""
        try:
            self.connection = sqlite3.connect(self.db_path, check_same_thread=False)
            self.connection.row_factory = sqlite3.Row
            logger.info(f"Database connected: {self.db_path}")
        except Exception as e:
            logger.error(f"Database connection failed: {e}")
            raise
    
    def execute(self, query, params=None, return_id=False):
        """
        Execute database query
        
        Args:
            query: SQL query string
            params: Query parameters tuple
            return_id: Return last inserted row ID
            
        Returns:
            Last row ID if return_id=True, else None
        """
        try:
            cursor = self.connection.cursor()
            
            if params:
                cursor.execute(query, params)
            else:
                cursor.execute(query)
            
            self.connection.commit()
            
            if return_id:
                return cursor.lastrowid
            
            return None
            
        except Exception as e:
            logger.error(f"Query execution error: {e}\nQuery: {query}")
            self.connection.rollback()
            raise
    
    def query(self, query, params=None):
        """
        Execute SELECT query
        
        Args:
            query: SQL query string
            params: Query parameters tuple
            
        Returns:
            List of tuples containing results
        """
        try:
            cursor = self.connection.cursor()
            
            if params:
                cursor.execute(query, params)
            else:
                cursor.execute(query)
            
            return cursor.fetchall()
            
        except Exception as e:
            logger.error(f"Query execution error: {e}\nQuery: {query}")
            raise
    
    def query_one(self, query, params=None):
        """
        Execute SELECT query, return first result
        
        Args:
            query: SQL query string
            params: Query parameters tuple
            
        Returns:
            Tuple containing first result or None
        """
        try:
            cursor = self.connection.cursor()
            
            if params:
                cursor.execute(query, params)
            else:
                cursor.execute(query)
            
            return cursor.fetchone()
            
        except Exception as e:
            logger.error(f"Query execution error: {e}\nQuery: {query}")
            raise
    
    def init_db(self):
        """Initialize database schema"""
        try:
            # Create tables
            self._create_tables()
            
            # Check if admin user exists, if not create default
            admin = self.query_one('SELECT id FROM users WHERE role = ?', ('admin',))
            if not admin:
                self._create_default_admin()
            
            logger.info("Database initialization completed")
            
        except Exception as e:
            logger.error(f"Database initialization failed: {e}")
            raise
    
    def _create_tables(self):
        """Create database tables"""
        
        # Users table
        self.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('admin', 'teacher', 'supervisor')),
                status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active', 'inactive')),
                created_at TEXT NOT NULL,
                updated_at TEXT,
                last_login TEXT,
                UNIQUE(email)
            )
        ''')
        logger.info("Users table created")
        
        # Teachers table
        self.execute('''
            CREATE TABLE IF NOT EXISTS teachers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL UNIQUE,
                rfid_id TEXT UNIQUE,
                nfc_id TEXT UNIQUE,
                pin_code TEXT,
                badge_id TEXT UNIQUE,
                status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active', 'inactive')),
                created_at TEXT NOT NULL,
                updated_at TEXT,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        ''')
        logger.info("Teachers table created")
        
        # Doors table
        self.execute('''
            CREATE TABLE IF NOT EXISTS doors (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                location TEXT,
                relay_pin INTEGER NOT NULL UNIQUE,
                sensor_pin INTEGER NOT NULL UNIQUE,
                status TEXT NOT NULL DEFAULT 'locked' 
                    CHECK(status IN ('locked', 'unlocked', 'emergency_unlocked', 'malfunction')),
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        ''')
        logger.info("Doors table created")
        
        # Access Permissions table
        self.execute('''
            CREATE TABLE IF NOT EXISTS access_permissions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                teacher_id INTEGER NOT NULL,
                door_id INTEGER NOT NULL,
                access_type TEXT DEFAULT 'standard' CHECK(access_type IN ('standard', 'emergency', 'admin')),
                start_time TEXT,
                end_time TEXT,
                enabled INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL,
                updated_at TEXT,
                FOREIGN KEY (teacher_id) REFERENCES teachers(id) ON DELETE CASCADE,
                FOREIGN KEY (door_id) REFERENCES doors(id) ON DELETE CASCADE,
                UNIQUE(teacher_id, door_id)
            )
        ''')
        logger.info("Access Permissions table created")
        
        # Access Logs table (Teacher access attempts)
        self.execute('''
            CREATE TABLE IF NOT EXISTS access_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                teacher_id INTEGER,
                door_id INTEGER NOT NULL,
                action TEXT NOT NULL CHECK(action IN ('scan', 'pin_scan', 'manual')),
                status TEXT NOT NULL CHECK(status IN ('granted', 'denied', 'denied_unknown_card', 
                                                      'denied_inactive', 'denied_no_permission')),
                card_id TEXT,
                timestamp TEXT NOT NULL,
                ip_address TEXT,
                FOREIGN KEY (teacher_id) REFERENCES teachers(id),
                FOREIGN KEY (door_id) REFERENCES doors(id)
            )
        ''')
        logger.info("Access Logs table created")
        
        # System Logs table (Admin actions)
        self.execute('''
            CREATE TABLE IF NOT EXISTS system_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                admin_id INTEGER NOT NULL,
                door_id INTEGER,
                action TEXT NOT NULL CHECK(action IN ('lock', 'unlock', 'toggle', 'emergency_unlock', 
                                                      'schedule', 'user_add', 'user_delete', 'config_change')),
                details TEXT,
                status TEXT NOT NULL CHECK(status IN ('success', 'failed')),
                timestamp TEXT NOT NULL,
                ip_address TEXT,
                FOREIGN KEY (admin_id) REFERENCES users(id),
                FOREIGN KEY (door_id) REFERENCES doors(id)
            )
        ''')
        logger.info("System Logs table created")
        
        # Audit Trail table
        self.execute('''
            CREATE TABLE IF NOT EXISTS audit_trail (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                entity_type TEXT NOT NULL,
                entity_id INTEGER NOT NULL,
                action TEXT NOT NULL,
                old_value TEXT,
                new_value TEXT,
                modified_by INTEGER,
                timestamp TEXT NOT NULL,
                FOREIGN KEY (modified_by) REFERENCES users(id)
            )
        ''')
        logger.info("Audit Trail table created")
        
        # Create indexes for faster queries
        self.execute('''CREATE INDEX IF NOT EXISTS idx_users_email ON users(email)''')
        self.execute('''CREATE INDEX IF NOT EXISTS idx_teachers_rfid ON teachers(rfid_id)''')
        self.execute('''CREATE INDEX IF NOT EXISTS idx_teachers_nfc ON teachers(nfc_id)''')
        self.execute('''CREATE INDEX IF NOT EXISTS idx_access_logs_timestamp ON access_logs(timestamp)''')
        self.execute('''CREATE INDEX IF NOT EXISTS idx_access_logs_door ON access_logs(door_id)''')
        self.execute('''CREATE INDEX IF NOT EXISTS idx_system_logs_timestamp ON system_logs(timestamp)''')
        self.execute('''CREATE INDEX IF NOT EXISTS idx_system_logs_admin ON system_logs(admin_id)''')
        
        logger.info("Database indexes created")
    
    def _create_default_admin(self):
        """Create default admin account"""
        try:
            admin_email = 'admin@school.com'
            admin_password = 'admin123'  # CHANGE THIS IN PRODUCTION!
            
            admin_id = self.execute(
                '''INSERT INTO users (name, email, password_hash, role, status, created_at)
                   VALUES (?, ?, ?, ?, ?, ?)''',
                ('Administrator', admin_email, generate_password_hash(admin_password), 
                 'admin', 'active', datetime.utcnow().isoformat()),
                return_id=True
            )
            
            logger.warning(f"Default admin account created: {admin_email}:{admin_password}")
            logger.warning("⚠️  IMPORTANT: Change the default admin password immediately!")
            
        except Exception as e:
            logger.error(f"Error creating default admin: {e}")
    
    def _create_sample_data(self):
        """Create sample data for testing (only in development)"""
        try:
            # Create sample doors
            doors_data = [
                ('Classroom A', 'Building 1, Floor 2', 17, 27),
                ('Classroom B', 'Building 1, Floor 2', 22, 23),
                ('Lab Room', 'Building 2, Floor 1', 24, 25),
            ]
            
            for name, location, relay_pin, sensor_pin in doors_data:
                self.execute(
                    '''INSERT OR IGNORE INTO doors (name, location, relay_pin, sensor_pin, status, created_at, updated_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?)''',
                    (name, location, relay_pin, sensor_pin, 'locked',
                     datetime.utcnow().isoformat(), datetime.utcnow().isoformat())
                )
            
            logger.info("Sample doors created")
            
        except Exception as e:
            logger.warning(f"Sample data creation skipped: {e}")
    
    def backup_database(self, backup_path=None):
        """
        Backup database to file
        
        Args:
            backup_path: Path for backup file (default: school_doors_backup_TIMESTAMP.db)
            
        Returns:
            Path to backup file
        """
        try:
            if backup_path is None:
                timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
                backup_path = f'school_doors_backup_{timestamp}.db'
            
            backup_connection = sqlite3.connect(backup_path)
            self.connection.backup(backup_connection)
            backup_connection.close()
            
            logger.info(f"Database backed up to: {backup_path}")
            return backup_path
            
        except Exception as e:
            logger.error(f"Database backup failed: {e}")
            raise
    
    def close(self):
        """Close database connection"""
        try:
            if self.connection:
                self.connection.close()
                logger.info("Database connection closed")
        except Exception as e:
            logger.error(f"Error closing database: {e}")


# Test and initialization
if __name__ == '__main__':
    # Setup logging
    logging.basicConfig(level=logging.INFO)
    
    # Initialize database
    db = Database()
    
    print("\nInitializing database...")
    db.init_db()
    
    print("\nDatabase initialization complete!")
    print("Default admin credentials:")
    print("  Email: admin@school.com")
    print("  Password: admin123")
    print("\n⚠️  IMPORTANT: Change these credentials immediately in production!")
    
    # Create sample data
    print("\nCreating sample doors...")
    db._create_sample_data()
    
    # Verify tables
    print("\nDatabase tables created:")
    tables = db.query("SELECT name FROM sqlite_master WHERE type='table'")
    for table in tables:
        print(f"  - {table[0]}")
    
    db.close()
