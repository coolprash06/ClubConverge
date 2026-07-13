# ClubConverge: Council Event Decision Platform

## 1. Problem Statement
A university technology club has multiple council members proposing events and disagreeing about support, availability, date suitability, venue readiness, and affordability. This is the classic "too many cooks" problem. It causes delays, inconsistent event approval, and conflict.

## 2. Solution Overview
ClubConverge turns multiple members' conflicting inputs into one transparent, authoritative recommendation. By ingesting votes, calendar rules, and logistics data, it automatically calculates a feasibility score and ranks proposals, ending subjective disagreements.

## 3. Core Features
- 11 predefined demo accounts (1 President, 10 Council Members).
- Role-based login.
- Event creation and proposal logic.
- Council voting.
- Volunteer availability pledging.
- Deterministic feasibility analysis.
- Hard calendar rules for exam and vacation periods.
- Event ranking and deterministic tie-breaking.
- President-only Analyze/Reanalyze authority.
- Separate Groq AI Verdict for advisory interpretation.
- Graceful AI failure handling.
- Animated login UI.

## 4. Decision Engine
The deterministic score is out of 100 points, broken down as follows:
- **Council Support**: 25
- **Volunteer Coverage**: 25
- **Calendar Suitability**: 20
- **Venue Readiness**: 15
- **Cost Practicality**: 15

## 5. Ranking and Tie-Breaking
When comparing events, the system ranks them strictly in this order:
1. Higher final score
2. Higher positive-vote ratio
3. Better volunteer coverage
4. Better venue readiness
5. Lower net club cost
6. Shorter event duration
7. Earlier creation time
8. Alphabetical event title

## 6. AI Verdict Architecture
The Groq AI integration serves purely as an advisory layer:
1. **Deterministic Python engine** → Authoritative score and level
2. **Groq advisory interpretation** → Stored AI Verdict
*The AI never changes the ranking, score, or hard rule results.*

## 7. Technology Stack
- **Frontend**: React, Vite, JavaScript, CSS
- **Backend**: FastAPI, Python 3.11, SQLAlchemy, SQLite, Pydantic, JWT authentication, bcrypt, Pytest
- **Optional AI**: Groq API (llama-3.1-8b-instant)

## 8. Project Structure
```
ClubConverge/
├── backend/
│   ├── app/
│   │   ├── models/
│   │   ├── routers/
│   │   ├── schemas/
│   │   ├── seed/
│   │   └── services/
│   ├── tests/
│   ├── .env.example
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── pages/
│   │   ├── services/
│   │   └── styles/
│   └── package.json
├── .gitignore
└── README.md
```

## 9. Prerequisites
- Python 3.11
- Node.js
- npm
- Groq API key (only required if AI Verdicts are enabled)

## 10. Local Setup
(Commands are Windows-friendly)

### Backend setup:
```cmd
python -m venv backend\venv
backend\venv\Scripts\activate
pip install -r backend\requirements.txt
```

### Environment setup:
Copy `backend\.env.example` to `backend\.env`.
Example safe `.env` contents:
```env
DATABASE_URL=sqlite:///./clubconverge.db
SECRET_KEY=replace-with-a-long-random-secret
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60

CURRENCY=AED
MAX_PRACTICAL_CLUB_CONTRIBUTION=2000
RULE_VERSION=1.0

GROQ_ENABLED=true
GROQ_API_KEY=your-groq-api-key-here
GROQ_MODEL=llama-3.1-8b-instant
GROQ_TIMEOUT_SECONDS=15
```
**Warning**: Never commit `backend/.env` or a real API key to GitHub.
If Groq is not needed, you can run the application by setting `GROQ_ENABLED=false` and leaving the key blank.

## 11. Run Commands
From the project root:

**Backend:**
```cmd
backend\venv\Scripts\uvicorn app.main:app --app-dir backend --reload
```

**Frontend:**
```cmd
cd frontend
npm install
npm run dev
```

**URLs:**
- Frontend: http://localhost:5173
- Backend API: http://localhost:8000
- FastAPI docs: http://localhost:8000/docs

## 12. Demo Credentials
These are predefined demo accounts seeded automatically upon application startup.

**President:**
- User ID: `PRESIDENT001`
- Password: `demo_password_president`

**Council Members:**
- User IDs: `MTC001` to `MTC010`
- Password: `demo_password_member`

## 13. Testing
To run tests locally:
```cmd
backend\venv\Scripts\pytest backend\tests -v
```

Focused test examples:
```cmd
backend\venv\Scripts\pytest backend\tests\test_groq_ai_verdict.py -v
backend\venv\Scripts\pytest backend\tests\test_verdicts.py -v
backend\venv\Scripts\pytest backend\tests\test_verdict_ranking.py -v
```

To build the frontend for production validation:
```cmd
cd frontend
npm run build
```

## 14. Example Workflow
1. Council Member logs in.
2. Council Member creates an event proposal.
3. Other members vote and pledge volunteer availability.
4. President logs in.
5. President analyzes the event.
6. The deterministic result is generated natively.
7. Groq produces a separate advisory AI Verdict.
8. Analyzed events are ranked automatically on the Verdicts page.

## 15. Known Limitations
- Local SQLite database.
- Demo users are predefined.
- No email notifications.
- No external calendar synchronization.
- No production deployment yet.
- Groq requires network access and a valid API key.
- Final decision remains manually with the President.

## 16. Future Improvements
- Event editing and deletion controls.
- Google Calendar integration.
- Notifications.
- Configurable scoring weights.
- Analytics dashboard.
- Exportable reports.
- Cloud deployment.
- Richer audit history.

## 17. Assignment Alignment
This project accurately meets the requirements of realistic multi-user input, implementing strict decision logic with fair voting, ranking, conflict resolution, and complex tie-breaking, producing one clear final recommendation.

## 18. License
Created as a solo academic technical-round project.
