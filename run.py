import os
from dotenv import load_dotenv  # type: ignore # ✅ Import this to load environment variables

# ✅ Load .env variables
load_dotenv()

# ✅ Print to confirm .env is loaded (optional for debugging)
print("🔍 Environment Configuration:")
print("DB_USER:", os.getenv("DB_USER"))
print("DB_PASSWORD:", os.getenv("DB_PASSWORD"))
print("DB_HOST:", os.getenv("DB_HOST"))
print("DB_NAME:", os.getenv("DB_NAME"))
print("SECRET_KEY:", os.getenv("SECRET_KEY"))

from app import create_app

app = create_app()

if __name__ == '__main__':
    app.run(debug=False)
