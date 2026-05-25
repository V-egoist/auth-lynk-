from app.db.session import SessionLocal
from app.models.user import User

db = SessionLocal()
try:
    # Try to count users (should be 1 from your manual test earlier)
    user_count = db.query(User).count()
    print(f"Connection successful! Found {user_count} users in the database.")
except Exception as e:
    print(f"Error: {e}")
finally:
    db.close()