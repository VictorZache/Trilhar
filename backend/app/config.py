import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
BACKEND_DIR = os.path.dirname(BASE_DIR)
PROJECT_DIR = os.path.dirname(BACKEND_DIR)

if os.environ.get("VERCEL"):
    DATA_DIR = "/tmp/trilhar_data"
else:
    DATA_DIR = os.path.join(PROJECT_DIR, "data")

DB_PATH = os.path.join(DATA_DIR, "app.db")
TEMPLATES_DIR = os.path.join(PROJECT_DIR, "front", "templates")
SESSION_DURATION_DAYS = 7
SECRET_KEY = "dev-secret-key-change-in-production"
TURSO_DATABASE_URL = os.environ.get("TURSO_DATABASE_URL", "").strip()
TURSO_AUTH_TOKEN = os.environ.get("TURSO_AUTH_TOKEN", "").strip()
