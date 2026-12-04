from app import app, db
from getpass import getpass
with app.app_context():
    db.init_db()
    username = input("Username admin: ").strip()
    name = input("Nama admin: ").strip()
    password = getpass("Password kuat (min. 12 karakter): ")
    if len(password) < 12:
        raise SystemExit("Password minimal 12 karakter.")
    if db.get_user(username):
        raise SystemExit("Username sudah digunakan.")
    db.create_user(username, name, password, "admin")
    print("Admin berhasil dibuat. Simpan kredensial dengan aman.")
