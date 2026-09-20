"""
Constraint Satisfaction Problem (CSP) scheduler for timetable generation.
Uses backtracking with heuristics for efficient scheduling.
"""
from typing import List, Dict, Tuple, Set
import copy
from data_loader import DataLoader, Session, Timeslot, Room, Teacher, Subject, Batch

class TimetableScheduler:
    def __init__(self, data_loader: DataLoader):
        self.loader = data_loader
        self.sessions = []
        self.assignments = {}  # session_id -> (timeslot_id, room_id)
        self.constraints_checked = 0
        
    def schedule(self) -> bool:
        """Main scheduling method using CSP with backtracking."""
        print("Starting timetable generation...")
        
        # Expand sessions to individual instances
        self.sessions = self.loader.expand_sessions()
        
        # Build domains for each session
        self._build_domains()
        
        # Sort sessions by MRV (Most Constrained Variable) heuristic
        self.sessions.sort(key=lambda s: len(s.domain))
        
        print(f"Scheduling {len(self.sessions)} session instances...")
        
        # Start backtracking
        success = self._backtrack(0)
        
        if success:
            print(f"✓ Scheduling successful! ({self.constraints_checked} constraints checked)")
            self._save_assignments()
            return True
        else:
            print(f"✗ Scheduling failed. ({self.constraints_checked} constraints checked)")
            return False
    
    def _build_domains(self):
        """Build domain of possible (timeslot, room) pairs for each session."""
        for session in self.sessions:
            domain = []
            subject = self.loader.get_subject_by_id(session.subject_id)
            
            for timeslot in self.loader.timeslots:
                for room in self.loader.rooms:
                    # Lab sessions need lab rooms
                    if session.is_lab and not room.is_lab:
                        continue
                    # Theory sessions prefer regular rooms (but can use labs if needed)
                    # We'll handle this in the value ordering heuristic
                    
                    # Check if duration fits (for multi-hour sessions)
                    if self._duration_fits(timeslot, session.duration):
                        domain.append((timeslot.timeslot_id, room.room_id))
            
            session.domain = domain
            
        # Print domain statistics
        avg_domain = sum(len(s.domain) for s in self.sessions) / len(self.sessions)
        min_domain = min(len(s.domain) for s in self.sessions)
        print(f"Domain sizes: avg={avg_domain:.1f}, min={min_domain}")
    
    def _duration_fits(self, timeslot: Timeslot, duration: int) -> bool:
        """Check if a session duration fits starting from given timeslot."""
        if duration == 1:
            return True
        
        # For multi-hour sessions, check consecutive slots
        day = timeslot.day
        start_hour = int(timeslot.start_time.split(':')[0])
        
        for i in range(1, duration):
            next_hour = start_hour + i
            next_slot = next((t for t in self.loader.timeslots 
                            if t.day == day and t.start_time.startswith(f"{next_hour:02d}:")), None)
            if not next_slot:
                return False
        
        return True
    
    def _backtrack(self, session_index: int) -> bool:
        """Backtracking algorithm with constraint checking."""
        if session_index >= len(self.sessions):
            return True  # All sessions assigned
        
        session = self.sessions[session_index]
        
        # Order domain values (Least Constraining Value heuristic)
        ordered_values = self._order_domain_values(session)
        
        for timeslot_id, room_id in ordered_values:
            if not self._is_conflict(session, timeslot_id, room_id):
                # Make assignment
                self.assignments[session.session_id] = (timeslot_id, room_id)
                session.assigned = True
                
                # Apply forward checking
                domains_backup = self._forward_check(session, timeslot_id, room_id)
                
                # Recursive call
                if self._backtrack(session_index + 1):
                    return True
                
                # Backtrack: restore domains and remove assignment
                self._restore_domains(domains_backup)
                del self.assignments[session.session_id]
                session.assigned = False
        
        return False
    
    def _is_conflict(self, session: Session, timeslot_id: int, room_id: int) -> bool:
        """Check if assignment creates conflicts."""
        self.constraints_checked += 1
        
        teacher_id = session.teacher_id
        batch_id = session.batch_id
        duration = session.duration
        
        # Check conflicts for all time slots this session will occupy
        for hour_offset in range(duration):
            current_timeslot_id = timeslot_id + hour_offset * 8  # 8 slots per day pattern
            
            for assigned_session_id, (assigned_ts, assigned_room) in self.assignments.items():
                assigned_session = next(s for s in self.sessions if s.session_id == assigned_session_id)
                
                # Check if this assigned session occupies the current timeslot
                assigned_duration = assigned_session.duration
                for assigned_hour_offset in range(assigned_duration):
                    occupied_timeslot = assigned_ts + assigned_hour_offset * 8
                    
                    if occupied_timeslot == current_timeslot_id:
                        # Room conflict
                        if assigned_room == room_id:
                            return True
                        
                        # Teacher conflict
                        if assigned_session.teacher_id == teacher_id:
                            return True
                        
                        # Batch conflict
                        if assigned_session.batch_id == batch_id:
                            return True
        
        return False
    
    def _order_domain_values(self, session: Session) -> List[Tuple[int, int]]:
        """Order domain values using Least Constraining Value heuristic."""
        values_with_scores = []
        
        for timeslot_id, room_id in session.domain:
            # Count how many future sessions this would conflict with
            conflicts = 0
            for other_session in self.sessions:
                if other_session.assigned:
                    continue
                if other_session.session_id == session.session_id:
                    continue
                
                # Count domain values this would eliminate
                conflicts += sum(1 for ts, rm in other_session.domain 
                               if self._would_conflict(session, timeslot_id, room_id, other_session, ts, rm))
            
            # Prefer earlier time slots (morning preference)
            time_score = timeslot_id
            
            # Prefer appropriate room types
            room = self.loader.get_room_by_id(room_id)
            room_score = 0
            if session.is_lab and not room.is_lab:
                room_score = 100  # Heavy penalty for lab in non-lab room
            elif not session.is_lab and room.is_lab:
                room_score = 10   # Light penalty for theory in lab
            
            total_score = conflicts + time_score * 0.1 + room_score
            values_with_scores.append(((timeslot_id, room_id), total_score))
        
        # Sort by score (ascending - fewer conflicts is better)
        values_with_scores.sort(key=lambda x: x[1])
        return [value for value, score in values_with_scores]
    
    def _would_conflict(self, session1: Session, ts1: int, room1: int, 
                       session2: Session, ts2: int, room2: int) -> bool:
        """Check if two assignments would conflict."""
        # Quick check - different timeslots
        if ts1 != ts2:
            return False
        
        # Room conflict
        if room1 == room2:
            return True
        
        # Teacher conflict
        if session1.teacher_id == session2.teacher_id:
            return True
        
        # Batch conflict
        if session1.batch_id == session2.batch_id:
            return True
        
        return False
    
    def _forward_check(self, assigned_session: Session, timeslot_id: int, room_id: int) -> Dict:
        """Apply forward checking to prune domains of unassigned sessions."""
        domains_backup = {}
        
        for session in self.sessions:
            if session.assigned or session.session_id == assigned_session.session_id:
                continue
            
            domains_backup[session.session_id] = session.domain.copy()
            
            # Remove conflicting values from domain
            session.domain = [
                (ts, rm) for ts, rm in session.domain
                if not self._would_conflict(assigned_session, timeslot_id, room_id, session, ts, rm)
            ]
        
        return domains_backup
    
    def _restore_domains(self, domains_backup: Dict):
        """Restore domains after backtracking."""
        for session in self.sessions:
            if session.session_id in domains_backup:
                session.domain = domains_backup[session.session_id]
    
    def _save_assignments(self):
        """Save successful assignments to database."""
        conn = self.loader.db_manager.get_connection()
        cursor = conn.cursor()
        
        # Clear existing assignments
        cursor.execute("DELETE FROM assignments")
        
        # Insert new assignments
        for session_id, (timeslot_id, room_id) in self.assignments.items():
            session = next(s for s in self.sessions if s.session_id == session_id)
            
            cursor.execute("""
                INSERT INTO assignments (timeslot_id, subject_id, teacher_id, room_id, batch_id)
                VALUES (?, ?, ?, ?, ?)
            """, (timeslot_id, session.subject_id, session.teacher_id, room_id, session.batch_id))
        
        conn.commit()
        conn.close()
        print(f"Saved {len(self.assignments)} assignments to database")
    
    def get_statistics(self) -> Dict:
        """Get scheduling statistics."""
        if not self.assignments:
            return {}
        
        # Teacher workload
        teacher_hours = {}
        for session_id, (timeslot_id, room_id) in self.assignments.items():
            session = next(s for s in self.sessions if s.session_id == session_id)
            teacher_id = session.teacher_id
            teacher_hours[teacher_id] = teacher_hours.get(teacher_id, 0) + session.duration
        
        # Room utilization
        room_usage = {}
        for session_id, (timeslot_id, room_id) in self.assignments.items():
            session = next(s for s in self.sessions if s.session_id == session_id)
            room_usage[room_id] = room_usage.get(room_id, 0) + session.duration
        
        return {
            'total_sessions': len(self.assignments),
            'constraints_checked': self.constraints_checked,
            'teacher_workload': teacher_hours,
            'room_utilization': room_usage
        }

if __name__ == "__main__":
    loader = DataLoader()
    loader.load_all_data()
    
    scheduler = TimetableScheduler(loader)
    success = scheduler.schedule()
    
    if success:
        stats = scheduler.get_statistics()
        print(f"Statistics: {stats}")
    else:
        print("Failed to generate timetable")