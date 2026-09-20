# Timetable Generator

A constraint satisfaction problem (CSP) based timetable generator for educational institutions.

## Project Structure
```
Time Table Generator/
├── src/
│   ├── data_loader.py      # Loads data from CSV/JSON into objects
│   ├── scheduler.py        # CSP/backtracking algorithm
│   ├── exporter.py         # Generates consolidated PDF output
│   ├── database.py         # SQLite database management
│   └── main.py            # Main application entry point
├── data/
│   ├── teachers.csv       # Faculty data
│   ├── subjects.csv       # Subject information
│   ├── rooms.csv          # Room/lab data
│   ├── batches.csv        # Student batch information
│   ├── timeslots.csv      # Available time slots
│   └── sessions.csv       # Required sessions
├── output/                # Generated timetables
│   └── consolidated_timetable.pdf  # Main output
├── timetable.db          # SQLite database
├── USAGE.md             # Detailed usage guide
└── README.md           # This file
```

## Features
- **Constraint Programming (CSP)** with backtracking and heuristics
- **Hard constraints**: teacher, room, batch conflicts prevention
- **Soft constraints**: workload balancing, time preferences
- **Consolidated output**: Single PDF with all batches and days
- **Configurable data input**: Easy CSV-based configuration
- **Automatic conflict resolution**: Intelligent scheduling algorithm

## Quick Start
```bash
# Install dependencies
pip install -r requirements.txt

# Generate complete timetable
python src/main.py
```

This creates `output/consolidated_timetable.pdf` with the complete schedule.

## Output Format
The generated timetable shows:
- All batches (A, B, C) in parallel columns
- All days (Monday-Saturday) and time slots (8:00 AM - 3:15 PM)
- Subject codes, teacher codes, and room assignments
- Clear indication of lab sessions

## Customization
Edit CSV files in the `data/` directory to customize:
- Faculty and subjects
- Room and lab assignments  
- Time slots and constraints
- Required sessions per week

See `USAGE.md` for detailed instructions.