import os, secrets, warnings
from dotenv import load_dotenv
load_dotenv()
DATABASE_URL=os.getenv("DATABASE_URL","postgresql+psycopg://postgres.YOUR_PROJECT_REF:YOUR_PASSWORD@aws-0-REGION.pooler.supabase.com:5432/postgres")
FRONTEND_ORIGIN=os.getenv("FRONTEND_ORIGIN","http://localhost:5173")
EVENT_NAME=os.getenv("EVENT_NAME","Hackathon 2027")
EVENT_DATE=os.getenv("EVENT_DATE","")
EVENT_VENUE=os.getenv("EVENT_VENUE","")

AUTH_SECRET=os.getenv("AUTH_SECRET","")
if not AUTH_SECRET:
    AUTH_SECRET=secrets.token_urlsafe(48)
    warnings.warn("AUTH_SECRET not set in .env: using a temporary secret, logins reset on restart. Set AUTH_SECRET in backend/.env")
TOKEN_TTL_HOURS=int(os.getenv("TOKEN_TTL_HOURS","12"))

# Distribution (Milestone 10). Mock is the safe default: nothing real is
# sent until MAIL_MODE=smtp AND SMTP settings are filled in backend/.env.
MAIL_MODE=os.getenv("MAIL_MODE","mock").strip().lower()
if MAIL_MODE not in ("mock","smtp"): MAIL_MODE="mock"
SMTP_HOST=os.getenv("SMTP_HOST","")
SMTP_PORT=int(os.getenv("SMTP_PORT","587"))
SMTP_USERNAME=os.getenv("SMTP_USERNAME","")
SMTP_PASSWORD=os.getenv("SMTP_PASSWORD","")
SMTP_FROM=os.getenv("SMTP_FROM","")
SMTP_USE_TLS=os.getenv("SMTP_USE_TLS","true").strip().lower() in ("1","true","yes")
# Extra CORS origins for production, comma-separated (e.g. Vercel URL).
EXTRA_CORS_ORIGINS=[o.strip() for o in os.getenv("CORS_ORIGINS","").split(",") if o.strip()]
