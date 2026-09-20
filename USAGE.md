# Timetable Generator - Usage Guide

## Quick Start

To generate a complete timetable, simply run:
```bash
python src/main.py
```

This will:
1. Set up the database with your CSV data
2. Generate an optimized timetable using constraint satisfaction
3. Export a single consolidated PDF: `output/consolidated_timetable.pdf`

## Output Format

The generated `consolidated_timetable.pdf` contains:
- **All three batches (A, B, C)** in a single view
- **All days** (Monday through Saturday)
- **Time slots** from 8:00 AM to 3:15 PM
- **Subject codes, teacher codes, and room assignments**
- **Lab sessions** clearly marked as (LAB)

## Advanced Usage

### Individual Commands
```bash
# Setup database only
python src/main.py --setup

# Generate timetable only (requires setup first)
python src/main.py --generate

# Export PDF only (requires generated timetable)
python src/main.py --export

# Check project status
python src/main.py --status
```

### Customizing Data

Edit the CSV files in the `data/` directory:
- `teachers.csv` - Faculty information
- `subjects.csv` - Subject codes and names
- `rooms.csv` - Available rooms and labs
- `batches.csv` - Student batch definitions
- `timeslots.csv` - Available time periods
- `sessions.csv` - Required weekly sessions

After editing data files, run:
```bash
python src/main.py --setup
python src/main.py --generate
python src/main.py --export
```

## Constraints Enforced

### Hard Constraints (Must be satisfied)
- **No teacher conflicts** - Teacher cannot be in two places simultaneously
- **No room conflicts** - Room cannot host multiple sessions simultaneously  
- **No batch conflicts** - Batch cannot have overlapping classes
- **Lab requirements** - Lab sessions must be assigned to lab rooms
- **Time continuity** - Multi-hour sessions get consecutive time slots

### Soft Constraints (Optimized when possible)
- **Balanced teacher workload** - Distribute hours evenly
- **Morning preference** - Earlier time slots preferred for theory
- **Appropriate room types** - Theory in classrooms, labs in lab rooms
- **Minimal conflicts** - Least constraining value heuristic

## Files Generated

- `output/consolidated_timetable.pdf` - Main output with all batches
- `timetable.db` - SQLite database with all data and assignments

## Troubleshooting

**Permission Error on Export:**
- If the PDF is open in a viewer, a timestamped version will be created
- Close the PDF viewer and run export again for clean filename

**No Solution Found:**
- Check if constraints are too restrictive
- Verify sufficient rooms and time slots are available
- Review teacher assignments for conflicts

**Data Loading Issues:**
- Ensure CSV files are in the correct format
- Check for missing or invalid data in CSV files
- Run `--status` to verify project setup