"""
Timetable exporter - generates Excel and PDF outputs from database assignments.
"""
import pandas as pd
import sqlite3
from typing import Dict, List
import os
from data_loader import DataLoader
from reportlab.lib.pagesizes import A4, landscape
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from reportlab.lib.units import inch

class TimetableExporter:
    def __init__(self, data_loader: DataLoader, output_dir="output"):
        self.loader = data_loader
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
    
    def export_all_formats(self):
        """Export consolidated timetable PDF."""
        print("Exporting consolidated timetable...")
        
        # Get assignments from database
        assignments = self._get_assignments()
        
        if not assignments:
            print("No assignments found. Run scheduler first.")
            return
        
        # Export single consolidated timetable
        self._export_consolidated_timetable(assignments)
        
        print(f"✓ Consolidated timetable exported to {self.output_dir}/consolidated_timetable.pdf")
    
    def _get_assignments(self) -> List[Dict]:
        """Get all assignments with joined data from database."""
        conn = self.loader.db_manager.get_connection()
        
        query = """
        SELECT 
            a.assignment_id,
            a.timeslot_id, a.subject_id, a.teacher_id, a.room_id, a.batch_id,
            t.day, t.start_time, t.end_time,
            s.code as subject_code, s.name as subject_name, s.is_lab,
            tc.code as teacher_code, tc.name as teacher_name,
            r.code as room_code, r.is_lab as room_is_lab,
            b.code as batch_code
        FROM assignments a
        JOIN timeslots t ON a.timeslot_id = t.timeslot_id
        JOIN subjects s ON a.subject_id = s.subject_id
        JOIN teachers tc ON a.teacher_id = tc.teacher_id
        JOIN rooms r ON a.room_id = r.room_id
        JOIN batches b ON a.batch_id = b.batch_id
        ORDER BY b.batch_id, t.day, t.start_time
        """
        
        df = pd.read_sql_query(query, conn)
        conn.close()
        
        return df.to_dict('records')
    
    def _export_batch_excel(self, batch_code: str, assignments: List[Dict]):
        """Export timetable for a specific batch to Excel."""
        # Filter assignments for this batch
        batch_assignments = [a for a in assignments if a['batch_code'] == batch_code]
        
        if not batch_assignments:
            return
        
        # Create timetable grid
        days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday']
        time_slots = sorted(set((a['start_time'], a['end_time']) for a in batch_assignments))
        
        # Create DataFrame
        timetable_data = []
        for start_time, end_time in time_slots:
            row = {'Time': f"{start_time} - {end_time}"}
            
            for day in days:
                assignment = next((a for a in batch_assignments 
                                 if a['day'] == day and a['start_time'] == start_time), None)
                
                if assignment:
                    cell_text = f"{assignment['subject_code']}\n{assignment['teacher_code']}\n{assignment['room_code']}"
                    if assignment['is_lab']:
                        cell_text += "\n(LAB)"
                else:
                    cell_text = ""
                
                row[day] = cell_text
            
            timetable_data.append(row)
        
        df = pd.DataFrame(timetable_data)
        
        # Export to Excel
        filename = os.path.join(self.output_dir, f"timetable_batch_{batch_code}.xlsx")
        with pd.ExcelWriter(filename, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name=f'Batch {batch_code}', index=False)
            
            # Format the worksheet
            worksheet = writer.sheets[f'Batch {batch_code}']
            
            # Set column widths
            worksheet.column_dimensions['A'].width = 15
            for col in ['B', 'C', 'D', 'E', 'F', 'G']:
                worksheet.column_dimensions[col].width = 20
            
            # Set row heights
            for row in range(2, len(time_slots) + 2):
                worksheet.row_dimensions[row].height = 60
        
        print(f"✓ Excel export: {filename}")
    
    def _export_batch_pdf(self, batch_code: str, assignments: List[Dict]):
        """Export timetable for a specific batch to PDF."""
        batch_assignments = [a for a in assignments if a['batch_code'] == batch_code]
        
        if not batch_assignments:
            return
        
        filename = os.path.join(self.output_dir, f"timetable_batch_{batch_code}.pdf")
        doc = SimpleDocTemplate(filename, pagesize=landscape(A4))
        
        # Build content
        story = []
        styles = getSampleStyleSheet()
        
        # Title
        title = Paragraph(f"<b>Timetable - Batch {batch_code}</b>", styles['Title'])
        story.append(title)
        story.append(Spacer(1, 12))
        
        # Create table data
        days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday']
        time_slots = sorted(set((a['start_time'], a['end_time']) for a in batch_assignments))
        
        # Table headers
        headers = ['Time'] + days
        table_data = [headers]
        
        # Table rows
        for start_time, end_time in time_slots:
            row = [f"{start_time}\n{end_time}"]
            
            for day in days:
                assignment = next((a for a in batch_assignments 
                                 if a['day'] == day and a['start_time'] == start_time), None)
                
                if assignment:
                    cell_text = f"{assignment['subject_code']}\n{assignment['teacher_code']}\n{assignment['room_code']}"
                    if assignment['is_lab']:
                        cell_text += "\n(LAB)"
                else:
                    cell_text = ""
                
                row.append(cell_text)
            
            table_data.append(row)
        
        # Create table
        table = Table(table_data, colWidths=[1*inch] + [1.2*inch]*6)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('FONTSIZE', (0, 1), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ]))
        
        story.append(table)
        doc.build(story)
        print(f"✓ PDF export: {filename}")
    
    def _export_consolidated_timetable(self, assignments: List[Dict]):
        """Export a single consolidated timetable PDF matching the sample format."""
        import datetime
        
        # Try default filename first, use timestamped if file is locked
        default_filename = os.path.join(self.output_dir, "consolidated_timetable.pdf")
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_filename = os.path.join(self.output_dir, f"consolidated_timetable_{timestamp}.pdf")
        
        # Test if we can write to the default file
        filename = default_filename
        try:
            # Try to open the file for writing to test permissions
            with open(default_filename, 'w') as test_file:
                pass
            os.remove(default_filename)  # Remove the test file
        except (PermissionError, OSError):
            filename = backup_filename
            print(f"Note: Using timestamped filename due to file lock: {backup_filename}")
        
        doc = SimpleDocTemplate(filename, pagesize=landscape(A4), 
                              topMargin=0.5*inch, bottomMargin=0.5*inch,
                              leftMargin=0.5*inch, rightMargin=0.5*inch)
        story = []
        styles = getSampleStyleSheet()
        
        # Create custom styles for the header
        from reportlab.lib.styles import ParagraphStyle
        header_style = ParagraphStyle(
            'CustomHeader',
            parent=styles['Heading1'],
            fontSize=16,
            textColor=colors.black,
            alignment=1,  # Center alignment
            spaceAfter=20
        )
        
        # Academic year and header info
        current_year = datetime.datetime.now().year
        academic_year = f"{current_year}-{current_year+1}"
        
        # Title section
        title_text = f"""
        <b>Savitribai Phule Pune University</b><br/>
        <b>Time Table for TE Computer Engineering</b><br/>
        Academic Year: {academic_year}<br/>
        """
        title = Paragraph(title_text, header_style)
        story.append(title)
        story.append(Spacer(1, 20))
        
        # Get time slots and days
        days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday']
        time_slots = sorted(set((a['start_time'], a['end_time']) for a in assignments))
        
        # Create table for each batch
        for batch in self.loader.batches:
            batch_code = batch.code
            batch_assignments = [a for a in assignments if a['batch_code'] == batch_code]
            
            # Batch header
            batch_header = Paragraph(f"<b>Batch {batch_code} (Roll No: {batch.roll_start} to {batch.roll_end})</b>", 
                                   styles['Heading2'])
            story.append(batch_header)
            story.append(Spacer(1, 10))
            
            # Create table data
            table_data = []
            
            # Headers
            headers = ['Time'] + days
            table_data.append(headers)
            
            # Time slot rows
            for start_time, end_time in time_slots:
                row = [f"{start_time}\nto\n{end_time}"]
                
                for day in days:
                    assignment = next((a for a in batch_assignments 
                                     if a['day'] == day and a['start_time'] == start_time), None)
                    
                    if assignment:
                        # Format: Subject Code\nTeacher\nRoom
                        cell_text = f"{assignment['subject_code']}\n{assignment['teacher_code']}\n{assignment['room_code']}"
                        if assignment['is_lab']:
                            cell_text = f"{assignment['subject_code']} (Lab)\n{assignment['teacher_code']}\n{assignment['room_code']}"
                    else:
                        cell_text = ""
                    
                    row.append(cell_text)
                
                table_data.append(row)
            
            # Create table with appropriate styling
            table = Table(table_data, colWidths=[1.0*inch] + [1.3*inch]*6)
            
            # Table styling to match sample
            table_style = [
                # Header row styling
                ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 10),
                ('FONTSIZE', (0, 1), (-1, -1), 8),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('TOPPADDING', (0, 0), (-1, 0), 12),
                
                # Grid and borders
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
                ('LINEBELOW', (0, 0), (-1, 0), 2, colors.black),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                
                # Cell styling
                ('BACKGROUND', (0, 1), (-1, -1), colors.white),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightblue]),
            ]
            
            # Add break time highlighting
            for i, (start_time, end_time) in enumerate(time_slots):
                if start_time in ['10:00', '12:30']:  # Break times
                    table_style.append(('BACKGROUND', (0, i+1), (-1, i+1), colors.lightyellow))
                    table_style.append(('TEXTCOLOR', (0, i+1), (-1, i+1), colors.red))
            
            table.setStyle(TableStyle(table_style))
            story.append(table)
            
            # Add space between batches
            if batch_code != 'C':  # Don't add space after last batch
                story.append(Spacer(1, 30))
        
        # Footer with generation info
        story.append(Spacer(1, 20))
        footer_text = f"Generated on: {datetime.datetime.now().strftime('%B %d, %Y at %I:%M %p')}"
        footer = Paragraph(footer_text, styles['Normal'])
        story.append(footer)
        
        # Build the PDF
        doc.build(story)
        print(f"✓ Consolidated timetable PDF: {filename}")
    
    def _export_teacher_schedules(self, assignments: List[Dict]):
        """Export individual teacher schedules."""
        teacher_schedules = {}
        
        # Group by teacher
        for assignment in assignments:
            teacher_code = assignment['teacher_code']
            if teacher_code not in teacher_schedules:
                teacher_schedules[teacher_code] = []
            teacher_schedules[teacher_code].append(assignment)
        
        # Create summary Excel file
        filename = os.path.join(self.output_dir, "teacher_schedules.xlsx")
        
        with pd.ExcelWriter(filename, engine='openpyxl') as writer:
            for teacher_code, teacher_assignments in teacher_schedules.items():
                # Create DataFrame for this teacher
                df_data = []
                for assignment in sorted(teacher_assignments, key=lambda x: (x['day'], x['start_time'])):
                    df_data.append({
                        'Day': assignment['day'],
                        'Time': f"{assignment['start_time']} - {assignment['end_time']}",
                        'Subject': assignment['subject_name'],
                        'Batch': assignment['batch_code'],
                        'Room': assignment['room_code'],
                        'Type': 'LAB' if assignment['is_lab'] else 'THEORY'
                    })
                
                df = pd.DataFrame(df_data)
                df.to_excel(writer, sheet_name=teacher_code, index=False)
        
        print(f"✓ Teacher schedules: {filename}")
    
    def _export_room_utilization(self, assignments: List[Dict]):
        """Export room utilization report."""
        room_usage = {}
        
        # Calculate usage by room
        for assignment in assignments:
            room_code = assignment['room_code']
            if room_code not in room_usage:
                room_usage[room_code] = {
                    'total_hours': 0,
                    'sessions': [],
                    'is_lab': assignment['room_is_lab']
                }
            
            room_usage[room_code]['total_hours'] += 1  # Assuming 1-hour slots
            room_usage[room_code]['sessions'].append({
                'day': assignment['day'],
                'time': f"{assignment['start_time']} - {assignment['end_time']}",
                'subject': assignment['subject_code'],
                'batch': assignment['batch_code']
            })
        
        # Create summary DataFrame
        summary_data = []
        for room_code, usage in room_usage.items():
            summary_data.append({
                'Room': room_code,
                'Type': 'LAB' if usage['is_lab'] else 'CLASSROOM',
                'Total Hours': usage['total_hours'],
                'Utilization %': f"{(usage['total_hours'] / 36) * 100:.1f}"  # 36 = 6 slots/day * 6 days
            })
        
        summary_df = pd.DataFrame(summary_data)
        
        # Export to Excel
        filename = os.path.join(self.output_dir, "room_utilization.xlsx")
        with pd.ExcelWriter(filename, engine='openpyxl') as writer:
            summary_df.to_excel(writer, sheet_name='Summary', index=False)
            
            # Detailed usage for each room
            for room_code, usage in room_usage.items():
                sessions_df = pd.DataFrame(usage['sessions'])
                sessions_df.to_excel(writer, sheet_name=room_code, index=False)
        
        print(f"✓ Room utilization: {filename}")

if __name__ == "__main__":
    loader = DataLoader()
    loader.load_all_data()
    
    exporter = TimetableExporter(loader)
    exporter.export_all_formats()