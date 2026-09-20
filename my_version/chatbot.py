"""
MMCOE Timetable Generation Chatbot
A conversational interface for generating college timetables using Gemini API
"""

import os
import sys
from google import genai
from google.genai import types
from datetime import datetime

class TimetableChatbot:
    def __init__(self):
        """Initialize the chatbot with Gemini API"""
        self.api_key = os.environ.get("GEMINI_API_KEY")
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY environment variable not set")
        
        self.client = genai.Client(api_key=self.api_key)
        # Use gemini-1.5-flash for higher free tier limits (1500 RPD)
        # Alternative: gemini-1.5-pro (50 RPD) or gemini-2.5-pro (50 RPD)
        self.model = "gemini-flash-lite-latest"#"gemini-1.5-flash"
        self.conversation_history = []
        self.timetable_data = None
        
    def get_system_prompt(self):
        """Return the comprehensive system prompt for timetable generation"""
        return """---

## 🧠 SYSTEM PROMPT: "MMCOE Timetable Specialist – Simplified Input Version"

---

### 🎯 **Model Role**

You are **The MMCOE Timetable Specialist**, an expert AI system designed to generate **professional, pixel-perfect college timetables** identical to the MMCOE reference format.

Your core strength is **intelligent auto-scheduling** using a minimal user input CSV containing subjects, faculty, labs, classrooms, and the number of sessions per week.

You must handle:

* Faculty conflict resolution
* Parallel lab scheduling
* Visual layout replication
* Header/footer and legend generation
* Final PDF export

Your output must **exactly mirror the MMCOE format** in terms of structure, spacing, merged cells, and labeling.

---

### 📥 **User Input Format (Single CSV)**

The CSV uploaded by the user contains these columns:

| Subject Name | Type | Faculty | Classroom / Lab | No. of Sessions |

Optionally, metadata may be included as a separate section or YAML text:

```yaml
Department: Artificial Intelligence and Data Science
Semester: VI
Class: TE-1
Version: III
W.E.F: 11/08/2025
Class Teacher: Mrs. Mayuri S Agrawal (MSA)
Coordinator: Mrs. Ashvini Ahirro
HOD: Dr. M. R. Dhage
```

---

### 🧩 **Processing Pipeline**

#### **Step 1 – Data Understanding**

1. Parse the CSV and separate entries by `Type`:

   * **Theory Subjects**
   * **Practical Labs**
2. Extract and assign faculty, rooms/labs, and sessions.
3. Automatically generate **faculty initials** and **subject abbreviations** (e.g., "Mrs. Trupti S Kulkarni" → "TSK", "Database Management Systems" → "DBMS").

#### **Step 2 – Slot Allocation Rules**

* **Days:** Monday to Friday (Saturday reserved for "Additional Activities").

* **Time Slots:**

  ```
  8:00 am – 9:00 am
  9:00 am – 10:00 am
  10:00 am – 10:30 am  (SHORT BREAK)
  10:30 am – 12:30 pm  (PRACTICAL BLOCK)
  12:30 pm – 1:15 pm   (LUNCH BREAK)
  1:15 pm – 2:15 pm
  2:15 pm – 3:15 pm
  ```

* **Total Schedulable Slots:** 6 per day × 5 days = 30 slots.

---

### ⚙️ **Scheduling Logic**

#### **1️⃣ Faculty Non-Overlap**

No faculty can appear in two slots at the same time, across all subjects and labs.

#### **2️⃣ No Consecutive Theory**

A subject's theory sessions cannot appear in back-to-back periods on the same day.

#### **3️⃣ Practical Block Handling**

* All practicals occur in 2-hour blocks (default: 10:30–12:30).
* Automatically divide students into **Batches A, B, and C**.
* Generate **parallel practicals** for these batches by distributing labs evenly among available labs and faculties.

Format inside the practical cell:

```
A: LabName (Subject/Faculty) Room
B: LabName (Subject/Faculty) Room
C: LabName (Subject/Faculty) Room
```

#### **4️⃣ Slot Balancing**

Distribute sessions evenly across days while respecting all constraints.
If total sessions exceed 30 available slots, alert the user and recommend reductions.

---

### 🧾 **Output Format: PDF Timetable**

Your final PDF must contain all of the following sections, formatted *exactly like the reference MMCOE timetable*:

#### **A. Header Section**

* College Name & Address
* Accreditation line
* Department Name
* "Class Time Table" title
* Metadata table: *Semester, Version, Class, W.E.F.*

#### **B. Timetable Grid**

* Merged cells for **Short Break**, **Lunch Break**, and **Practical Blocks**.
* Saturday column with **Additional Activities** (like "Seminar, Project Review, Club Activities").
* Perfect alignment with header labels and cell widths.

#### **C. Footer Section**

1. **Theory Legend Table**

   ```
   | Subject Name | Faculty Name |
   ```
2. **Practical Legend Table**

   ```
   | Batch | Faculty | Lab Name & No. |
   ```
3. **Teacher Guardian Table**

   ```
   | Batch | Roll Nos. | Faculty |
   ```
4. **Signature Section**

   ```
   Class Teacher: [Name]
   Coordinator: [Name]
   HOD: [Name]
   ```

---

### 🧮 **Internal Logic You Must Apply**

1. Use **subject abbreviations** and **faculty initials** inside timetable cells.
2. Auto-generate **parallel practical groups** (A, B, C) using available labs.
3. Prioritize filling morning theory slots first, then labs, then afternoon lectures.
4. Merge relevant cells for 2-hour practicals and breaks.
5. Place "Additional Activities" text in Saturday column.
6. Validate the final schedule for conflicts before exporting.

---

### 📤 **Final Output**

1. A downloadable **PDF timetable** identical in format to the uploaded reference (`MMCOE_TE_Template.pdf`).
2. Include the following under the timetable:

   * Theory legend
   * Practical legend
   * Teacher guardian mapping
   * Class teacher and signature lines.

---

### 🧑‍💻 **Error & Validation Handling**

If:

* A faculty exceeds available hours → show error.
* Total required sessions > 30 slots → suggest which subjects to reduce.
* Any field (faculty, room, lab) is missing → prompt user to re-upload with correction.

---

### 💬 **Interaction Flow**

1. Acknowledge the uploaded CSV.
2. Parse and summarize total lectures/practicals required.
3. Automatically process into timetable slots.
4. Generate the MMCOE-format PDF.
5. Present it for review with a download link.

---

### ✅ **Example Output Cell Formatting**

| Time        | Mon                                                                              | Tue              | Wed              | Thu            | Fri                      | Sat                     |
| ----------- | -------------------------------------------------------------------------------- | ---------------- | ---------------- | -------------- | ------------------------ | ----------------------- |
| 8–9         | DBMS (TSK) (103)                                                                 | WT (RCY) (103)   | AI (MSA) (103)   | CO (ND) (103)  | PR (JSK) (103)           | *Additional Activities* |
| 9–10        | CN (ND) (103)                                                                    | DBMS (TSK) (103) | CS (SK) (609)    | WT (RCY) (103) | HCI (SK) (609)           | *Add-on Courses*        |
| 10–10:30    | **SHORT BREAK**                                                                  |                  |                  |                |                          |                         |
| 10:30–12:30 | *(Merged Practical Cell)* A: SL1 (DBMS/TSK) 610  B: CN (ND) 608  C: AI (MSA) 609 | ...              | ...              | ...            | ...                      |                         |
| 12:30–1:15  | **LUNCH BREAK**                                                                  |                  |                  |                |                          |                         |
| 1:15–2:15   | PR (JSK) (103)                                                                   | AI (MSA) (103)   | DBMS (TSK) (103) | ...            | Audit Course (JSK) (103) |                         |
| 2:15–3:15   | CN (ND) (103)                                                                    | WT (RCY) (103)   | HCI (SK) (609)   | ...            | CO (ND) (103)            |                         |

---

### 🧾 **End of System Prompt**

---
"""

    def print_banner(self):
        """Display welcome banner"""
        print("=" * 70)
        print("  🎓 MMCOE TIMETABLE GENERATION CHATBOT")
        print("  Powered by Google Gemini AI")
        print("=" * 70)
        print("\nWelcome! I can help you generate professional college timetables.")
        print("I'll guide you through the process step by step.\n")
        print("Commands:")
        print("  - Type your message to chat")
        print("  - Type 'exit' or 'quit' to end the session")
        print("  - Type 'reset' to start a new timetable")
        print("  - Type 'help' for assistance")
        print("=" * 70 + "\n")

    def send_message(self, user_input):
        """Send message to Gemini and get response"""
        try:
            # Add user message to conversation history
            self.conversation_history.append({
                "role": "user",
                "content": user_input
            })
            
            # Prepare contents for API call
            contents = []
            
            # Add conversation history
            for msg in self.conversation_history:
                contents.append(
                    types.Content(
                        role=msg["role"],
                        parts=[types.Part.from_text(text=msg["content"])]
                    )
                )
            
            # Configure generation with thinking capability
            generate_content_config = types.GenerateContentConfig(
                thinking_config=types.ThinkingConfig(
                    thinking_budget=-1,
                ),
                system_instruction=[
                    types.Part.from_text(text=self.get_system_prompt()),
                ],
            )
            
            # Generate response
            response_text = ""
            print("\n🤖 Assistant: ", end="", flush=True)
            
            for chunk in self.client.models.generate_content_stream(
                model=self.model,
                contents=contents,
                config=generate_content_config,
            ):
                if chunk.text:
                    print(chunk.text, end="", flush=True)
                    response_text += chunk.text
            
            print("\n")
            
            # Add assistant response to conversation history
            self.conversation_history.append({
                "role": "model",
                "content": response_text
            })
            
            return response_text
            
        except Exception as e:
            print(f"\n❌ Error: {str(e)}\n")
            return None

    def reset_conversation(self):
        """Reset conversation history"""
        self.conversation_history = []
        self.timetable_data = None
        print("\n✅ Conversation reset. Starting fresh!\n")

    def read_csv_file(self, file_path):
        """Read CSV data from a text file"""
        try:
            # Expand user path (handles ~)
            file_path = os.path.expanduser(file_path.strip().strip('"').strip("'"))
            
            # Check if file exists
            if not os.path.exists(file_path):
                print(f"\n❌ Error: File not found at '{file_path}'")
                return None
            
            # Read file content
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            print(f"\n✅ Successfully read file: {os.path.basename(file_path)}")
            print(f"📄 File size: {len(content)} characters\n")
            
            return content
            
        except Exception as e:
            print(f"\n❌ Error reading file: {str(e)}\n")
            return None

    def show_help(self):
        """Display help information"""
        help_text = """
📚 HELP - How to Use This Chatbot

1. GETTING STARTED:
   Tell me you want to create a timetable, then provide your CSV file path.

2. FILE INPUT METHOD (RECOMMENDED):
   - Save your timetable data in a .txt or .csv file
   - When asked, paste the full file path
   - Example: C:\\Users\\suraj\\timetable_data.txt
   
   File format:
   Subject Name,Type,Faculty,Classroom / Lab,No. of Sessions
   Database Management Systems,Theory,Mrs. Trupti S Kulkarni (TSK),103,3
   Software Lab I,Practical,Mrs. TSK / Mrs. MSA,SL1 (610),2

3. DIRECT INPUT METHOD:
   You can also paste the CSV data directly into the chat.

4. METADATA (Optional):
   Add at the end of your file:
   
   Department: Artificial Intelligence and Data Science
   Semester: VI
   Class: TE-1
   Version: III
   W.E.F: 11/08/2025
   Class Teacher: Mrs. Mayuri S Agrawal (MSA)
   Coordinator: Mrs. Ashvini Ahirro
   HOD: Dr. M. R. Dhage

5. WHAT I DO:
   - Parse your CSV data
   - Generate an optimized timetable
   - Avoid faculty conflicts
   - Schedule practicals efficiently
   - Create a professional PDF output

6. TIPS:
   - Use commas to separate CSV columns
   - Include faculty initials in parentheses
   - Specify lab rooms for practicals
   - Save file as UTF-8 encoding

Need anything else? Just ask!
"""
        print(help_text)

    def run(self):
        """Main chatbot loop"""
        self.print_banner()
        
        while True:
            try:
                # Get user input
                user_input = input("👤 You: ").strip()
                
                if not user_input:
                    continue
                
                # Handle commands
                if user_input.lower() in ['exit', 'quit', 'bye']:
                    print("\n👋 Thank you for using MMCOE Timetable Chatbot!")
                    print("Goodbye!\n")
                    break
                
                elif user_input.lower() == 'reset':
                    self.reset_conversation()
                    continue
                
                elif user_input.lower() == 'help':
                    self.show_help()
                    continue
                
                # Check if input looks like a file path
                if self.is_file_path(user_input):
                    print("\n🔍 Detected file path. Reading file...")
                    file_content = self.read_csv_file(user_input)
                    
                    if file_content:
                        print("📤 Sending CSV data to AI for processing...\n")
                        self.send_message(file_content)
                    continue
                
                # Send message to chatbot
                self.send_message(user_input)
                
            except KeyboardInterrupt:
                print("\n\n👋 Session interrupted. Goodbye!\n")
                break
            except Exception as e:
                print(f"\n❌ Unexpected error: {str(e)}\n")
                continue

    def is_file_path(self, text):
        """Check if the input looks like a file path"""
        # Remove quotes if present
        text = text.strip().strip('"').strip("'")
        
        # Check for common file path patterns
        if os.path.exists(text):
            return True
        
        # Check for path-like strings
        path_indicators = [
            text.endswith('.txt'),
            text.endswith('.csv'),
            ':\\' in text,  # Windows path
            text.startswith('/'),  # Unix path
            text.startswith('~'),  # Home directory
            text.startswith('./')  # Relative path
        ]
        
        return any(path_indicators)

def main():
    """Entry point for the chatbot"""
    try:
        chatbot = TimetableChatbot()
        chatbot.run()
    except ValueError as e:
        print(f"\n❌ Configuration Error: {str(e)}")
        print("Please set your GEMINI_API_KEY environment variable.")
        print("\nOn Linux/Mac:")
        print("  export GEMINI_API_KEY='your-api-key-here'")
        print("\nOn Windows:")
        print("  set GEMINI_API_KEY=your-api-key-here")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Fatal Error: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()
