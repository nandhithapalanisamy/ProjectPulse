# ProjectPulse
### Department Project Lifecycle & Student Contribution Management System

[![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688?style=flat&logo=fastapi)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/Frontend-React_19-61DAFB?style=flat&logo=react)](https://react.dev/)
[![MongoDB](https://img.shields.io/badge/Database-MongoDB-47A248?style=flat&logo=mongodb)](https://www.mongodb.com/)
[![License](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

**ProjectPulse** is an enterprise-grade academic project management and evaluation platform designed specifically for college **Computer Science & Engineering (CSE) and AI/Data Science** departments. 

It unifies the full academic capstone lifecycle:
> **Project Registration** → **Team Formation** → **Guide Allocation** → **Approval** → **Milestone Planning** → **Task Assignment** → **Document Submission** → **Review Scheduling** → **Faculty Evaluation** → **GitHub Telemetry** → **AI Health Diagnostics** → **Student Contribution Analysis** → **Final Thesis Defense**.

---

## 🌟 Key Highlights & Innovations

### 1. Explainable AI Project Health Score (0–100)
Rather than an uninterpretable score or simple CRUD status, ProjectPulse incorporates an assistive, explainable scoring engine:

$$\text{Health Score} = 0.25(M) + 0.15(T) + 0.15(S) + 0.15(R) + 0.15(G) + 0.10(F) + 0.05(V)$$

- **$M$ (Milestone Completion — 25%)**: Average milestone progress minus penalties for delayed deliverables.
- **$T$ (Task Completion — 15%)**: Ratio of completed assigned tasks vs overdue tasks.
- **$S$ (Submission Timeliness — 15%)**: On-time submissions vs days overdue.
- **$R$ (Review Performance — 15%)**: Aggregated committee marks across formal review phases.
- **$G$ (GitHub Activity — 15%)**: Commit recency, branch merges, and PR activity.
- **$F$ (Guide Feedback — 10%)**: Qualitative and quantitative feedback marks.
- **$V$ (Activity Trend — 5%)**: Recent development velocity index.

**Classification**:
- `75 – 100` : **HEALTHY** (Emerald)
- `50 – 74`  : **NEEDS ATTENTION** (Amber)
- `0 – 49`   : **AT RISK** (Rose/Red)

*Thresholds and factor weights are fully configurable by the Department Administrator.*

### 2. Explainable Diagnosis ("Why is this score assigned?")
The platform automatically generates actionable, natural-language explanations and recommendations:
- *Diagnosis*: "2 milestones are overdue; last repository commit was 18 days ago; task completion rate is 45%."
- *Action*: "Schedule a 1-on-1 guide review and clear pending milestone submissions."

### 3. Assistive Student Contribution Analysis
Synthesizes multiple evidence signals (task completion, commits, PRs, deliverables submitted, review attendance) into **HIGH**, **MODERATE**, or **ATTENTION RECOMMENDED** indicators with explicit evidence. Automatically identifies team workload imbalances while strictly preserving academic ethics (never auto-penalizes students; assists faculty decision-making).

---

## 👥 Role-Based Access Control (RBAC)

| Role | Default Demo Account | Password | Primary Capabilities |
| :--- | :--- | :--- | :--- |
| **Student** | `aarav.patel@student.pulse.edu` | `Pulse@123` | My Project, team roster, task execution, deliverable submissions with timeliness tracking, review schedule. |
| **Project Guide** | `guide.sharma@pulse.edu` | `Pulse@123` | Mentorship dashboard, milestone tracking, grading submissions, committee marks entry, AI health analysis. |
| **Coordinator** | `coordinator@pulse.edu` | `Pulse@123` | Department console, live project registry, health distribution charts, guide workload balance, review panels. |
| **Dept Admin** | `admin@pulse.edu` | `Pulse@123` | System settings, user directories, academic cycles, formula weight config, database re-seed triggers. |

---

## 🏗️ Architecture & Tech Stack

```
ProjectPulse/
├── backend/
│   ├── app/
│   │   ├── api/             # REST API routers (auth, projects, teams, milestones, tasks, submissions, reviews, health, etc.)
│   │   ├── auth/            # JWT authentication & RBAC dependencies
│   │   ├── ai/              # Explainable AI Health Score & Contribution Engines
│   │   ├── db/              # MongoDB connection manager, indexes, and realistic seed data
│   │   ├── integrations/    # GitHub REST API telemetry service
│   │   ├── schemas/         # Pydantic validation models
│   │   ├── utils/           # Local file storage service (size & type validation)
│   │   ├── config.py        # Settings and formula weight parameters
│   │   └── main.py          # FastAPI application entrypoint
│   ├── tests/               # Pytest test suite
│   ├── requirements.txt     # Python backend dependencies
│   └── .env.example         # Environment template
│
└── frontend/
    ├── src/
    │   ├── components/      # StatusBadge, HealthScoreCard, ContributionCard, ProgressBar, Modal, Navbar, Sidebar
    │   ├── context/         # AuthContext with JWT & quick evaluator demo role switcher
    │   ├── pages/           # Student, Guide, Coordinator, Admin dashboards & ProjectDetailsPage
    │   ├── services/        # Axios API client with interceptors
    │   ├── App.jsx          # Route declarations & role guards
    │   ├── index.css        # Enterprise SaaS Design System
    │   └── main.jsx
    ├── package.json
    └── vite.config.js       # Vite dev server with proxy to backend
```

- **Backend**: Python 3.13, FastAPI, Pydantic v2, Motor / PyMongo, PyJWT, Bcrypt, Scikit-learn, Pandas, NumPy.
- **Frontend**: React 19, Vite, React Router v7, Axios, Recharts, Lucide React, Modern CSS Design System.
- **Database**: MongoDB (with automatic high-fidelity in-memory fallback for local offline testing).
- **Storage**: Non-database local object storage for reports & deliverable archives.

---

## 🚀 Getting Started Locally

### 1. Prerequisites
- **Python 3.10+** (Tested on Python 3.13)
- **Node.js 18+** & **npm**
- **MongoDB** (Optional: local MongoDB, Atlas, or automatic high-fidelity fallback)

### 2. Backend Setup
```bash
# Navigate to backend directory
cd backend

# Install dependencies
python -m pip install -r requirements.txt

# Create .env from example
cp .env.example .env

# Run Pytest verification
python -m pytest tests/test_api.py

# Start FastAPI backend server
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
The backend will automatically initialize indexes, verify database connectivity, and seed realistic demo projects on startup.
- Swagger API Docs: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- Alternative ReDoc: [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc)

### 3. Frontend Setup
```bash
# In a new terminal, navigate to frontend directory
cd frontend

# Install packages
npm install

# Start Vite dev server
npm run dev
```
Open **[http://localhost:5173/](http://localhost:5173/)** in your browser.

---

## 🧪 Testing & Verification

1. **Pytest Unit Suite**:
   ```bash
   cd backend
   python -m pytest tests/test_api.py
   ```
2. **End-to-End API Integration Suite**:
   ```bash
   python test_e2e.py
   ```
3. **Frontend Production Build**:
   ```bash
   cd frontend
   npm run build
   ```

---

## ⚙️ Environment Variables

```env
MONGODB_URL=mongodb://localhost:27017
DATABASE_NAME=projectpulse_db
USE_MOCK_DB_IF_UNAVAILABLE=true
JWT_SECRET=super_secret_projectpulse_jwt_key_2026_cse_aiml
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=1440
GITHUB_TOKEN=your_personal_access_token_here
FRONTEND_URL=http://localhost:5173
PORT=8000
UPLOAD_DIR=./uploads
```

---

## 📜 Academic Integrity & AI Ethics Principle
ProjectPulse is designed as an **assistive diagnostic system**. It provides early warnings and visibility to faculty mentors. The AI score and contribution indicators **never automatically penalize, fail, or discipline students**. Final academic decisions remain exclusively with the faculty evaluation committee.
