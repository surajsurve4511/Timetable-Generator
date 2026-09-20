"""
Database setup and management for timetable generator.
"""
import sqlite3
import os

class DatabaseManager:
    def __init__(self, db_path="timetable.db"):
        self.db_path = db_path
        self.setup_database()
    
    def setup_database(self):
        """Create all required tables."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Teachers table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS teachers (
                teacher_id INTEGER PRIMARY KEY,
                code VARCHAR(8) UNIQUE,
                name TEXT NOT NULL,
                email TEXT
            )
        ''')
        
        # Subjects table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS subjects (
                subject_id INTEGER PRIMARY KEY,
                code VARCHAR(16) UNIQUE,
                name TEXT NOT NULL,
                is_lab BOOLEAN DEFAULT 0
            )
        ''')
        
        # Rooms table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS rooms (
                room_id INTEGER PRIMARY KEY,
                code VARCHAR(32) UNIQUE,
                capacity INTEGER,
                is_lab BOOLEAN DEFAULT 0
            )
        ''')
        
        # Batches table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS batches (
                batch_id INTEGER PRIMARY KEY,
                code VARCHAR(8) UNIQUE,
                roll_start INTEGER,
                roll_end INTEGER
            )
        ''')
        
        # Timeslots table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS timeslots (
                timeslot_id INTEGER PRIMARY KEY,
                day VARCHAR(16),
                start_time TIME,
                end_time TIME,
                is_break BOOLEAN DEFAULT 0
            )
        ''')
        
        # Sessions table (requirements)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS sessions (
                session_id INTEGER PRIMARY KEY,
                subject_id INTEGER,
                teacher_id INTEGER,
                batch_id INTEGER,
                weekly_instances INTEGER,
                duration INTEGER DEFAULT 1,
                is_lab BOOLEAN DEFAULT 0,
                FOREIGN KEY (subject_id) REFERENCES subjects(subject_id),
                FOREIGN KEY (teacher_id) REFERENCES teachers(teacher_id),
                FOREIGN KEY (batch_id) REFERENCES batches(batch_id)
            )
        ''')
        
        # Constraints table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS constraints (
                constraint_id INTEGER PRIMARY KEY AUTOINCREMENT,
                type VARCHAR(32),
                ref_id INTEGER,
                day VARCHAR(16),
                start_time TIME,
                end_time TIME,
                note TEXT
            )
        ''')
        
        # Assignments table (generated timetable)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS assignments (
                assignment_id INTEGER PRIMARY KEY AUTOINCREMENT,
                timeslot_id INTEGER,
                subject_id INTEGER,
                teacher_id INTEGER,
                room_id INTEGER,
                batch_id INTEGER,
                note TEXT,
                FOREIGN KEY (timeslot_id) REFERENCES timeslots(timeslot_id),
                FOREIGN KEY (subject_id) REFERENCES subjects(subject_id),
                FOREIGN KEY (teacher_id) REFERENCES teachers(teacher_id),
                FOREIGN KEY (room_id) REFERENCES rooms(room_id),
                FOREIGN KEY (batch_id) REFERENCES batches(batch_id)
            )
        ''')
        
        # Create indexes for performance
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_assignments_timeslot ON assignments(timeslot_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_assignments_teacher ON assignments(teacher_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_assignments_room ON assignments(room_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_assignments_batch ON assignments(batch_id)')
        
        conn.commit()
        conn.close()
        print(f"Database setup complete: {self.db_path}")
    
    def clear_assignments(self):
        """Clear all generated assignments."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('DELETE FROM assignments')
        conn.commit()
        conn.close()
        print("Cleared all assignments")
    
    def get_connection(self):
        """Get database connection."""
        return sqlite3.connect(self.db_path)

if __name__ == "__main__":
    db = DatabaseManager()
    print("Database initialized successfully!")