# Deployment Readiness Review

## Practical Deployment Options

For a production environment, this application's architecture (FastAPI backend, React frontend) can be deployed using modern platform-as-a-service providers.

**Backend**:
- **Platforms**: Render, Railway, Heroku, or Google Cloud Run.
- **Build Command**: `pip install -r requirements.txt`
- **Start Command**: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`

**Frontend**:
- **Platforms**: Vercel, Netlify, or Cloudflare Pages.
- **Build Command**: `npm run build`
- **Output Directory**: `dist`
- **Environment Variable**: `VITE_API_BASE_URL` must point to the deployed backend's URL.

## Important Configurations

- **Environment Variables**: The backend needs `SECRET_KEY`, `DATABASE_URL`, and optionally CORS settings.
- **CORS Configuration**: In `app.main.py`, `CORSMiddleware` must be updated to allow the deployed frontend URL (e.g., `https://clubconverge-frontend.vercel.app`) instead of just `http://localhost:5173`.

## Database Limitations

**Warning**: The MVP currently uses SQLite (`clubconverge.db`). 

SQLite stores data locally in a file. If deployed on ephemeral hosting environments (like Render's free tier, Heroku, or Docker containers without attached persistent volumes), the database file will be wiped every time the application sleeps or restarts. 

**Production Recommendation**: To safely deploy this application, the SQLite database should be replaced with a managed PostgreSQL database. SQLAlchemy makes this transition easy by simply changing the `DATABASE_URL` and installing the `psycopg2-binary` package.

## Note on Assignment Submission

Because a recorded local demo is acceptable for the assignment requirements, full deployment may be skipped if the submission only requires a working demo video. Ensure that the demonstration video effectively shows all required features running locally.
