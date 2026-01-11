# Academic Overwhelm Assistant

A simple AI-assisted web app that turns academic text (syllabi, assignments, emails) into clear tasks and a realistic study plan, with anxiety-friendly language and a one-click “I’m behind” mode.

---

## Requirements
- Python 3.9+ (3.10+ recommended)
- Google Gemini API key

---

## How to Run (Windows)

1. **Open the project folder**
```powershell
cd shehacks_planner_project
```

2. **Activate the virtual environment**
```powershell
.venv\Scripts\Activate.ps1
```

3. **Install dependencies**
```powershell
python -m pip install -r requirements.txt
```

4. **Create a `.env` file** (in the project root)
```
GEMINI_API_KEY=your_api_key_here
GEMINI_MODEL=gemini-2.0-flash
```

5. **Run the server**
```powershell
uvicorn app.main:app --reload
```

6. **Open in browser**
```
http://127.0.0.1:8000
```

---

## Basic Usage
1. Paste a syllabus or assignment description.
2. Click **Extract tasks**.
3. Edit tasks if needed.
4. Generate a plan or click **I’m behind** to rebalance.

---

This project focuses on clarity, flexibility, and supportive language to reduce academic overwhelm.
