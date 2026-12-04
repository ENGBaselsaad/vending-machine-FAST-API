from getpass import getpass
from app.db.session import SessionLocal
from app.models import User
from app.core.security import passwords
from app.repositories.queries import one

username = input("Admin username: ").strip().lower()
password = getpass("Admin password: ")
if not username or len(username) > 50 or len(password) < 8 or len(password) > 256:
    raise SystemExit("Invalid username or password length")
with SessionLocal.begin() as db:
    if one(db, User, username=username):
        raise SystemExit("Username already exists")
    db.add(User(username=username, password_hash=passwords.hash(password), role="ADMIN"))
print("Admin created")
