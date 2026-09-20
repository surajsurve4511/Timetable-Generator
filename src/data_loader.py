"""
Data loader for timetable generator.
Loads CSV data into database and Python objects.
"""
import pandas as pd
import sqlite3
import os
from dataclasses import dataclass
from typing import List, Dict
from database import DatabaseManager

@dataclass
class Teacher:
    teacher_id: int
    code: str
    name: str
    email: str = ""

@dataclass
class Subject:
    subject_id: int
    code: str
    name: str
    is_lab: bool = False

@dataclass
class Room:
    room_id: int
    code: str
    capacity: int
    is_lab: bool = False

@dataclass
class Batch:
    batch_id: int
    code: str
    roll_start: int
    roll_end: int

@dataclass
class Timeslot:
    timeslot_id: int
    day: str
    start_time: str
    end_time: str
    is_break: bool = False

@dataclass
class Session:
    session_id: int
    subject_id: int
    teacher_id: int
    batch_id: int
    weekly_instances: int
    duration: int = 1
    is_lab: bool = False
    # Runtime properties
    domain: List = None
    assigned: bool = False

class DataLoader:
    def __init__(self, data_dir="data", db_path="timetable.db"):
        self.data_dir = data_dir
        self.db_manager = DatabaseManager(db_path)
        self.teachers = []
        self.subjects = []
        self.rooms = []
        self.batches = []
        self.timeslots = []
        self.sessions = []
        
    def load_all_data(self):
        """Load all CSV data into database and objects."""
        print("Loading data from CSV files...")
        
        # Load into database
        self._load_csv_to_db()
        
        # Load into Python objects
        self._load_objects_from_db()
        
        print(f"Loaded: {len(self.teachers)} teachers, {len(self.subjects)} subjects, "
              f"{len(self.rooms)} rooms, {len(self.batches)} batches, "
              f"{len(self.timeslots)} timeslots, {len(self.sessions)} sessions")
    
    def _load_csv_to_db(self):
        """Load CSV files into database tables."""
        conn = self.db_manager.get_connection()
        
        # Load teachers
        df = pd.read_csv(os.path.join(self.data_dir, "teachers.csv"))
        df.to_sql("teachers", conn, if_exists="replace", index=False)
        
        # Load subjects
        df = pd.read_csv(os.path.join(self.data_dir, "subjects.csv"))
        df.to_sql("subjects", conn, if_exists="replace", index=False)
        
        # Load rooms
        df = pd.read_csv(os.path.join(self.data_dir, "rooms.csv"))
        df.to_sql("rooms", conn, if_exists="replace", index=False)
        
        # Load batches
        df = pd.read_csv(os.path.join(self.data_dir, "batches.csv"))
        df.to_sql("batches", conn, if_exists="replace", index=False)
        
        # Load timeslots
        df = pd.read_csv(os.path.join(self.data_dir, "timeslots.csv"))
        df.to_sql("timeslots", conn, if_exists="replace", index=False)
        
        # Load sessions
        df = pd.read_csv(os.path.join(self.data_dir, "sessions.csv"))
        df.to_sql("sessions", conn, if_exists="replace", index=False)
        
        conn.close()
    
    def _load_objects_from_db(self):
        """Load database data into Python objects."""
        conn = self.db_manager.get_connection()
        
        # Load teachers
        cursor = conn.execute("SELECT * FROM teachers")
        self.teachers = [Teacher(*row) for row in cursor.fetchall()]
        
        # Load subjects
        cursor = conn.execute("SELECT * FROM subjects")
        self.subjects = [Subject(*row) for row in cursor.fetchall()]
        
        # Load rooms
        cursor = conn.execute("SELECT * FROM rooms")
        self.rooms = [Room(*row) for row in cursor.fetchall()]
        
        # Load batches
        cursor = conn.execute("SELECT * FROM batches")
        self.batches = [Batch(*row) for row in cursor.fetchall()]
        
        # Load timeslots (exclude breaks)
        cursor = conn.execute("SELECT * FROM timeslots WHERE is_break = 0")
        self.timeslots = [Timeslot(*row) for row in cursor.fetchall()]
        
        # Load sessions
        cursor = conn.execute("SELECT * FROM sessions")
        sessions_data = cursor.fetchall()
        self.sessions = []
        for row in sessions_data:
            session = Session(*row)
            session.domain = []  # Will be populated by scheduler
            session.assigned = False
            self.sessions.append(session)
        
        conn.close()
    
    def get_teacher_by_id(self, teacher_id: int) -> Teacher:
        """Get teacher by ID."""
        return next((t for t in self.teachers if t.teacher_id == teacher_id), None)
    
    def get_subject_by_id(self, subject_id: int) -> Subject:
        """Get subject by ID."""
        return next((s for s in self.subjects if s.subject_id == subject_id), None)
    
    def get_room_by_id(self, room_id: int) -> Room:
        """Get room by ID."""
        return next((r for r in self.rooms if r.room_id == room_id), None)
    
    def get_batch_by_id(self, batch_id: int) -> Batch:
        """Get batch by ID."""
        return next((b for b in self.batches if b.batch_id == batch_id), None)
    
    def get_timeslot_by_id(self, timeslot_id: int) -> Timeslot:
        """Get timeslot by ID."""
        return next((t for t in self.timeslots if t.timeslot_id == timeslot_id), None)
    
    def expand_sessions(self) -> List[Session]:
        """Expand sessions based on weekly_instances to create individual session instances."""
        expanded = []
        session_counter = 1000  # Start from high number to avoid conflicts
        
        for session in self.sessions:
            for instance in range(session.weekly_instances):
                new_session = Session(
                    session_id=session_counter,
                    subject_id=session.subject_id,
                    teacher_id=session.teacher_id,
                    batch_id=session.batch_id,
                    weekly_instances=1,  # Each instance is single
                    duration=session.duration,
                    is_lab=session.is_lab,
                    domain=[],
                    assigned=False
                )
                expanded.append(new_session)
                session_counter += 1
        
        return expanded

if __name__ == "__main__":
    loader = DataLoader()
    loader.load_all_data()
    expanded = loader.expand_sessions()
    print(f"Expanded to {len(expanded)} individual session instances")