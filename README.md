# 🧠 ResumeATS — AI Resume Tailoring & ATS Optimization Platform

> **An AI-powered system that tailors your existing resume to any Job Description — locally, privately, with zero paid APIs.**

---

## ✅ What This System Does

- You upload your **Master Resume** once (PDF or DOCX).
- You paste any **Job Description**.
- The AI:
  - Analyzes the JD for key technologies, skills, and requirements.
  - Ranks your projects by relevance to the JD.
  - Selects the most relevant bullet points.
  - Rewrites bullets using **only facts from your original resume** (no hallucinations).
  - Reorders your skills to put the most relevant first.
  - Generates a tailored **DOCX** and **PDF** resume.
  - Shows a detailed **ATS Score Dashboard**.

## 🔒 What the AI is FORBIDDEN from doing

| Section | Status |
|---|---|
| Your Name, Phone, Email, LinkedIn, GitHub | 🔒 Immutable |
| Education (Institution, Degree, CGPA, Year) | 🔒 Immutable |
| Training (Organization, Dates, Bullets) | 🔒 Immutable |
| Certifications (Name, Issuer, Date) | 🔒 Immutable |
| Project Titles and Dates | 🔒 Immutable |
| Adding new skills or technologies | ❌ Prohibited |
| Inventing metrics or achievements | ❌ Prohibited |
| Project Bullet Rewriting | ✅ AI-Allowed (facts only) |
| Project Order (by JD relevance) | ✅ AI-Allowed |
| Skills Order (most relevant first) | ✅ AI-Allowed |

---

## 🚀 Quick Start (Windows)

### Prerequisites

| Tool | Download |
|---|---|
| Python 3.10+ | https://python.org/downloads |
| Node.js 20+ | https://nodejs.org |
| LibreOffice (for PDF) | https://www.libreoffice.org/download |
| Ollama (for AI rewriting) | https://ollama.ai/download |

### Step 1 — Clone / Open Project

Your project is at: `C:\Users\Nihal Kumar\Downloads\ResumeAts\`

### Step 2 — Backend Setup

```powershell
cd backend

# Copy env file
copy .env.example .env

# Install Python dependencies
.\venv\Scripts\pip install -r requirements.txt

# Install spaCy model
.\venv\Scripts\python -m spacy download en_core_web_sm

# Migrations are already applied. Just start the server:
.\venv\Scripts\python manage.py runserver
```

Or simply double-click: **`start_backend.bat`**

### Step 3 — Frontend Setup

```powershell
cd frontend
npm run dev
```

Or simply double-click: **`start_frontend.bat`**

### Step 4 — Install Ollama (for AI Bullet Rewriting)

```powershell
# After installing Ollama from https://ollama.ai/download
ollama pull qwen2.5:8b-instruct
```

> **Note:** Ollama is optional. Without it, the system still works in NLP-only mode:
> Project ranking, bullet selection, and skill reordering work without Ollama.
> Only bullet text rewriting requires Ollama.

### Step 5 — Open the App

- Frontend: http://localhost:5173
- Backend API: http://localhost:8000
- Django Admin: http://localhost:8000/admin

---

## 📁 Project Structure

```
ResumeAts/
├── backend/
│   ├── core/              # Django settings, URLs, WSGI
│   ├── accounts/          # Custom User model, JWT auth
│   ├── resume/            # Master resume storage & parser
│   │   └── services/
│   │       ├── resume_parser.py    # PDF/DOCX text extraction
│   │       └── section_mapper.py   # Parsed data → DB
│   ├── job_description/   # JD model and NLP parser
│   │   └── services/
│   │       └── jd_parser.py        # JD keyword extraction
│   ├── ai_engine/         # All AI services
│   │   └── services/
│   │       ├── embedding_service.py    # SentenceTransformers
│   │       ├── similarity_engine.py    # Cosine similarity
│   │       ├── ats_engine.py           # ATS scoring
│   │       ├── bullet_optimizer.py     # Bullet selection + Ollama rewriting
│   │       ├── ollama_service.py       # Local LLM client
│   │       └── validation_engine.py    # Hallucination prevention
│   ├── resume_generator/  # DOCX and PDF generation
│   │   └── services/
│   │       ├── docx_generator.py   # Build tailored DOCX
│   │       └── pdf_converter.py    # LibreOffice DOCX→PDF
│   ├── analytics/         # ATS dashboard API
│   ├── history/           # Resume version history
│   └── settings_app/      # User preferences
├── frontend/
│   └── src/
│       ├── api/client.ts  # Axios with JWT interceptors
│       ├── store/         # Zustand global state
│       ├── types/         # TypeScript interfaces
│       └── pages/
│           ├── Auth/      # Login + Register
│           ├── Dashboard/ # Main hub
│           ├── Upload/    # Master resume upload
│           ├── Generate/  # JD paste, ATS dashboard, Preview
│           └── History/   # Resume version history
├── start_backend.bat      # One-click backend start
├── start_frontend.bat     # One-click frontend start
└── README.md
```

---

## 🔌 API Reference

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/auth/register/` | Create account |
| POST | `/api/auth/login/` | Get JWT tokens |
| POST | `/api/auth/refresh/` | Refresh access token |
| GET | `/api/auth/me/` | Get current user |
| POST | `/api/resume/upload/` | Upload master resume |
| GET | `/api/resume/` | Get parsed resume data |
| POST | `/api/jd/analyze/` | Analyze job description |
| POST | `/api/generate/` | Generate tailored resume |
| GET | `/api/generate/{id}/` | Get generation result |
| GET | `/api/generate/ollama/` | Check Ollama status |
| GET | `/api/analytics/{id}/` | Get full ATS breakdown |
| GET | `/api/output/{id}/download/docx/` | Download DOCX |
| GET | `/api/output/{id}/download/pdf/` | Download PDF |
| GET | `/api/history/` | List all generated resumes |

---

## 🧠 How the AI Works

```
1. You paste a Job Description
         ↓
2. jd_parser.py extracts:
   - Role title, experience level
   - Tech stack (languages, frameworks, cloud, databases, DevOps)
   - ATS keywords (via regex + KeyBERT)
         ↓
3. embedding_service.py generates:
   - JD embedding (all-MiniLM-L6-v2)
   - Project embeddings (cached in DB)
   - Bullet embeddings (cached in DB)
         ↓
4. similarity_engine.py calculates:
   - JD ↔ each project: 60% semantic + 40% tech overlap
   - JD ↔ each bullet: cosine similarity
   - JD ↔ each skill: exact match + embedding fallback
         ↓
5. bullet_optimizer.py:
   - Selects top 4 bullets per project by JD similarity
   - Sends to Ollama with strict prompt:
     "Rewrite ONLY using facts in this bullet. No new tech."
   - validation_engine.py checks output for hallucinations
   - If invalid → original bullet used instead
         ↓
6. docx_generator.py builds:
   - DOCX with reordered projects + optimized bullets
   - Preserving all fonts, margins, and formatting
         ↓
7. pdf_converter.py:
   - Runs LibreOffice headless to convert DOCX → PDF
         ↓
8. ats_engine.py calculates final ATS score:
   - Keyword Match: 30%
   - Semantic Match: 30%
   - Skill Relevance: 20%
   - Project Relevance: 20%
```

---

## ⚙️ Configuration

Edit `backend/.env`:

```env
SECRET_KEY=change-this-in-production
DEBUG=True
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_DEFAULT_MODEL=qwen2.5:8b-instruct
MAX_UPLOAD_SIZE_MB=10
```

---

## 🧪 Running Tests

```powershell
cd backend
.\venv\Scripts\python manage.py test
```

---

## 🚨 Troubleshooting

| Issue | Solution |
|---|---|
| `Module not found: fitz` | Run `pip install pymupdf` |
| `Ollama connection refused` | Start Ollama app, then `ollama pull qwen2.5:8b-instruct` |
| `PDF not generated` | Install LibreOffice, restart app |
| `CORS error in browser` | Ensure Django is on port 8000, frontend on 5173 |
| `JWT token expired` | Frontend auto-refreshes; if stuck, log out and log in again |

---

## 🔮 Future Improvements

- [ ] Multiple resume template themes (Academic, Modern, Classic)
- [ ] LinkedIn profile import
- [ ] Cover letter generation
- [ ] Batch processing multiple JDs simultaneously
- [ ] Export to Google Docs
- [ ] Comparison view between two tailored resumes

---

*Built for Nihal Kumar Singh — tailored to CV `12211635_Jcv.pdf`*
