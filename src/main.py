"""
Main application for Timetable Generator.
Provides command-line interface and orchestrates the entire process.
"""
import argparse
import sys
import os
import time
from data_loader import DataLoader
from scheduler import TimetableScheduler
from exporter import TimetableExporter

def setup_project():
    """Initialize database and load data."""
    print("=== Timetable Generator Setup ===")
    
    # Change to project directory
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_dir = os.path.dirname(script_dir)
    os.chdir(project_dir)
    
    print(f"Working directory: {os.getcwd()}")
    
    # Initialize data loader
    data_dir = os.path.join(project_dir, "data")
    db_path = os.path.join(project_dir, "timetable.db")
    
    if not os.path.exists(data_dir):
        print(f"Error: Data directory not found: {data_dir}")
        return False
    
    try:
        loader = DataLoader(data_dir=data_dir, db_path=db_path)
        loader.load_all_data()
        print("✓ Database setup and data loading completed successfully!")
        return True
    except Exception as e:
        print(f"✗ Setup failed: {e}")
        return False

def generate_timetable():
    """Generate timetable using CSP scheduler."""
    print("\n=== Generating Timetable ===")
    
    # Change to project directory
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_dir = os.path.dirname(script_dir)
    os.chdir(project_dir)
    
    data_dir = os.path.join(project_dir, "data")
    db_path = os.path.join(project_dir, "timetable.db")
    
    if not os.path.exists(db_path):
        print("Database not found. Running setup first...")
        if not setup_project():
            return False
    
    try:
        # Load data
        loader = DataLoader(data_dir=data_dir, db_path=db_path)
        loader.load_all_data()
        
        # Run scheduler
        start_time = time.time()
        scheduler = TimetableScheduler(loader)
        success = scheduler.schedule()
        end_time = time.time()
        
        if success:
            print(f"✓ Timetable generated successfully in {end_time - start_time:.2f} seconds!")
            
            # Print statistics
            stats = scheduler.get_statistics()
            print(f"\nStatistics:")
            print(f"  - Total sessions scheduled: {stats['total_sessions']}")
            print(f"  - Constraints checked: {stats['constraints_checked']}")
            
            # Teacher workload
            print(f"\nTeacher Workload (hours per week):")
            for teacher_id, hours in stats['teacher_workload'].items():
                teacher = loader.get_teacher_by_id(teacher_id)
                print(f"  - {teacher.code} ({teacher.name}): {hours} hours")
            
            return True
        else:
            print("✗ Failed to generate timetable. Try adjusting constraints or adding more time slots/rooms.")
            return False
            
    except Exception as e:
        print(f"✗ Generation failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def export_timetables():
    """Export generated timetables to Excel and PDF."""
    print("\n=== Exporting Timetables ===")
    
    # Change to project directory
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_dir = os.path.dirname(script_dir)
    os.chdir(project_dir)
    
    data_dir = os.path.join(project_dir, "data")
    db_path = os.path.join(project_dir, "timetable.db")
    output_dir = os.path.join(project_dir, "output")
    
    if not os.path.exists(db_path):
        print("Database not found. Generate timetable first.")
        return False
    
    try:
        # Load data
        loader = DataLoader(data_dir=data_dir, db_path=db_path)
        loader.load_all_data()
        
        # Export timetables
        exporter = TimetableExporter(loader, output_dir=output_dir)
        exporter.export_all_formats()
        
        print(f"✓ All timetables exported to: {output_dir}")
        return True
        
    except Exception as e:
        print(f"✗ Export failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def run_complete_process():
    """Run the complete process: setup -> generate -> export."""
    print("=== Running Complete Timetable Generation Process ===")
    
    # Step 1: Setup
    if not setup_project():
        print("Setup failed. Aborting.")
        return False
    
    # Step 2: Generate
    if not generate_timetable():
        print("Generation failed. Aborting.")
        return False
    
    # Step 3: Export
    if not export_timetables():
        print("Export failed. But timetable was generated successfully.")
        return True
    
    print("\n🎉 Complete timetable generation process finished successfully!")
    print("Check the 'output' directory for generated timetables.")
    return True

def show_status():
    """Show current project status."""
    print("=== Project Status ===")
    
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_dir = os.path.dirname(script_dir)
    
    data_dir = os.path.join(project_dir, "data")
    db_path = os.path.join(project_dir, "timetable.db")
    output_dir = os.path.join(project_dir, "output")
    
    print(f"Project directory: {project_dir}")
    print(f"Data directory: {'✓' if os.path.exists(data_dir) else '✗'} {data_dir}")
    print(f"Database: {'✓' if os.path.exists(db_path) else '✗'} {db_path}")
    print(f"Output directory: {'✓' if os.path.exists(output_dir) else '✗'} {output_dir}")
    
    if os.path.exists(output_dir):
        output_files = os.listdir(output_dir)
        print(f"Output files: {len(output_files)} files")
        for file in output_files[:5]:  # Show first 5 files
            print(f"  - {file}")
        if len(output_files) > 5:
            print(f"  ... and {len(output_files) - 5} more")

def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description="Timetable Generator using Constraint Satisfaction Problem (CSP)")
    
    parser.add_argument('--setup', action='store_true', help='Initialize database and load data')
    parser.add_argument('--generate', action='store_true', help='Generate timetable using CSP scheduler')
    parser.add_argument('--export', action='store_true', help='Export timetables to Excel and PDF')
    parser.add_argument('--run', action='store_true', help='Run complete process (setup + generate + export)')
    parser.add_argument('--status', action='store_true', help='Show project status')
    
    args = parser.parse_args()
    
    # If no arguments provided, run complete process
    if not any(vars(args).values()):
        success = run_complete_process()
        sys.exit(0 if success else 1)
    
    success = True
    
    if args.status:
        show_status()
    
    if args.setup:
        success &= setup_project()
    
    if args.generate:
        success &= generate_timetable()
    
    if args.export:
        success &= export_timetables()
    
    if args.run:
        success = run_complete_process()
    
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()