# StudyNest

A local study workspace built with Python and Streamlit that works completely offline with **no API keys**.

## Features
- Log study sessions with confidence ratings
- Track total study time and recent sessions
- Revision shortlist based on confidence and time since last study
- Offline study guide & PDF note extractor/summarizer (selectable text only)
- MCQ generation and answer checking
- Flashcard creation and review
- Study-plan table generation and saved timetable tasks
- Local SQLite storage (`studynest.db`)

## Run locally

Requires Python 3.10+.

```bash
git clone https://github.com/YOUR-USERNAME/studynest.git
cd studynest
python -m venv .venv
```

Activate the environment:

Windows:
```bash
.venv\Scripts\activate
```

macOS/Linux:
```bash
source .venv/bin/activate
```

Install dependencies and run:
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Project structure

```text
studynest/
├── app.py
├── requirements.txt
├── .gitignore
├── README.md
└── studynest/
    ├── __init__.py
    ├── ai.py
    ├── agents.py
    ├── database.py
    └── pdf_utils.py
```
