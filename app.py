import os, sqlite3, secrets, string, calendar
from datetime import datetime
from functools import wraps
from pathlib import Path
from flask import Flask, g, render_template, request, redirect, url_for, flash, session, send_from_directory, abort
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from dotenv import load_dotenv
from flask_wtf.csrf import CSRFProtect

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")
INSTANCE = ROOT / "instance"
UPLOADS = ROOT / "uploads"
INSTANCE.mkdir(exist_ok=True); UPLOADS.mkdir(exist_ok=True)
DB_PATH = INSTANCE / "osis49.sqlite3"
ALLOWED = {"png","jpg","jpeg","webp","gif","mp4","webm"}
app = Flask(__name__)
app.config.update(
    SECRET_KEY=os.environ.get("SECRET_KEY", "dev-only-change-this-secret-before-public"),
    MAX_CONTENT_LENGTH=30 * 1024 * 1024,
    UPLOAD_FOLDER=str(UPLOADS),
)
csrf = CSRFProtect(app)

class Database:
    def connect(self):
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        return conn
    def init_db(self):
        with self.connect() as c:
            c.executescript("""
            CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL, name TEXT NOT NULL, password_hash TEXT NOT NULL, role TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
            CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS proker(id INTEGER PRIMARY KEY, title TEXT NOT NULL, section TEXT NOT NULL, description TEXT, deadline TEXT, status TEXT DEFAULT 'Belum dimulai', owner_id INTEGER, documentation TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP, FOREIGN KEY(owner_id) REFERENCES users(id));
            CREATE TABLE IF NOT EXISTS agenda(id INTEGER PRIMARY KEY, title TEXT NOT NULL, event_date TEXT NOT NULL, location TEXT, description TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
            CREATE TABLE IF NOT EXISTS achievements(id INTEGER PRIMARY KEY, title TEXT NOT NULL, student_name TEXT, category TEXT, level TEXT, year TEXT, description TEXT, image TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
            CREATE TABLE IF NOT EXISTS news(id INTEGER PRIMARY KEY, title TEXT NOT NULL, author_id INTEGER, excerpt TEXT, body TEXT, image TEXT, published INTEGER DEFAULT 0, created_at TEXT DEFAULT CURRENT_TIMESTAMP, FOREIGN KEY(author_id) REFERENCES users(id));
            CREATE TABLE IF NOT EXISTS gallery(id INTEGER PRIMARY KEY, title TEXT NOT NULL, caption TEXT, filename TEXT NOT NULL, uploader_id INTEGER, approved INTEGER DEFAULT 0, created_at TEXT DEFAULT CURRENT_TIMESTAMP, FOREIGN KEY(uploader_id) REFERENCES users(id));
            CREATE TABLE IF NOT EXISTS complaints(id INTEGER PRIMARY KEY, tracking_code TEXT UNIQUE NOT NULL, category TEXT, subject TEXT NOT NULL, message TEXT NOT NULL, status TEXT DEFAULT 'Diterima', response TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
            """)
            defaults = {
              "school_profile":"SMK Negeri 49 Jakarta",
              "osis_profile":"OSIS dan MPK 49 Jakarta merupakan wadah organisasi, aspirasi, dan kolaborasi siswa.",
              "website_profile":"Digital Hub OSIS MPK 49 Jakarta hadir sebagai bentuk adaptasi terhadap perkembangan teknologi.",
              "vision":"Mewujudkan organisasi siswa yang adaptif, aspiratif, transparan, dan berintegritas.",
              "mission":"Mengembangkan layanan digital, memperkuat partisipasi siswa, dan mengawal program kerja secara bertanggung jawab.",
              "hero_title":"OSIS MPK 49 Jakarta",
              "hero_subtitle":"Beradaptasi dengan zaman. Berkarya untuk sekolah."
            }
            for k,v in defaults.items(): c.execute("INSERT OR IGNORE INTO settings(key,value) VALUES(?,?)",(k,v))
    def get_user(self, username):
        with self.connect() as c: return c.execute("SELECT * FROM users WHERE username=?",(username,)).fetchone()
    def create_user(self, username, name, password, role):
        with self.connect() as c:
            c.execute("INSERT INTO users(username,name,password_hash,role) VALUES(?,?,?,?)",(username,name,generate_password_hash(password),role))
    def setting(self,key):
        with self.connect() as c:
            row=c.execute("SELECT value FROM settings WHERE key=?",(key,)).fetchone()
            return row["value"] if row else ""
    def settings(self):
        with self.connect() as c: return {r["key"]:r["value"] for r in c.execute("SELECT * FROM settings")}
db=Database()
with app.app_context():
    db.init_db()
    # Migrasi otomatis untuk kolom baru
    with db.connect() as c:
        cols = [r[1] for r in c.execute("PRAGMA table_info(proker)").fetchall()]
        if "sekbid" not in cols:
            c.execute("ALTER TABLE proker ADD COLUMN sekbid TEXT")
        cols_agenda = [r[1] for r in c.execute("PRAGMA table_info(agenda)").fetchall()]
        if "tentative" not in cols_agenda:
            c.execute("ALTER TABLE agenda ADD COLUMN tentative INTEGER DEFAULT 0")
        c.execute("INSERT OR IGNORE INTO settings(key,value) VALUES('gallery_auto_approve','0')")

# Daftar Sekbid
SEKBID = [
    "Sekbid 1 — Keagamaan",
    "Sekbid 2 — Budi Pekerti",
    "Sekbid 3 — Kepribadian Unggul & Wawasan Kebangsaan",
    "Sekbid 4 — Literasi & Prestasi Akademik",
    "Sekbid 5 — Organisasi, Pendidikan Politik & Kepemimpinan",
    "Sekbid 6 — Keterampilan & Kewirausahaan",
    "Sekbid 7 — Kesegaran Jasmani & Daya Kreasi",
    "Sekbid 8 — Persepsi, Apresiasi & Kreasi Seni",
    "Sekbid 9 — Teknologi Informasi & Komunikasi",
]

def current_user():
    uid=session.get("uid")
    if not uid: return None
    with db.connect() as c: return c.execute("SELECT * FROM users WHERE id=?",(uid,)).fetchone()
def login_required(f):
    @wraps(f)
    def wrapped(*a,**kw):
        if not current_user(): flash("Silakan login terlebih dahulu.","warning"); return redirect(url_for("login",next=request.path))
        return f(*a,**kw)
    return wrapped
def roles(*allowed):
    def deco(f):
        @wraps(f)
        def wrapped(*a,**kw):
            u=current_user()
            if not u: flash("Silakan login admin terlebih dahulu.","warning"); return redirect(url_for("admin_login"))
            if u["role"] not in allowed: abort(403)
            return f(*a,**kw)
        return wrapped
    return deco
def upload_file(field="file"):
    f=request.files.get(field)
    if not f or not f.filename: return None
    ext=f.filename.rsplit(".",1)[-1].lower() if "." in f.filename else ""
    if ext not in ALLOWED: raise ValueError("Format file tidak diizinkan.")
    name=secrets.token_hex(12)+"_"+secure_filename(f.filename)
    f.save(UPLOADS/name)
    return name
def rows(table, where="", params=(), order="id DESC"):
    allowed={"proker","agenda","achievements","news","gallery"}
    if table not in allowed: raise ValueError("Invalid table")
    with db.connect() as c: return c.execute(f"SELECT * FROM {table} {where} ORDER BY {order}",params).fetchall()
def one(table,id):
    if table not in {"proker","agenda","achievements","news","gallery"}: raise ValueError()
    with db.connect() as c: return c.execute(f"SELECT * FROM {table} WHERE id=?",(id,)).fetchone()

@app.context_processor
def inject():
    return {"user":current_user(),"site":db.settings(),"year":datetime.now().year,"sekbid_list":SEKBID,"css_v":int((ROOT/"static"/"style.css").stat().st_mtime)}

@app.after_request
def no_stale_pages(resp):
    # Halaman dinamis jangan di-cache browser, supaya tampilan selalu terbaru tanpa refresh manual
    if request.endpoint != "static" and resp.mimetype == "text/html":
        resp.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    return resp

@app.route("/")
def home():
    today=datetime.now().strftime("%Y-%m-%d")
    upcoming=[a for a in rows("agenda",order="event_date ASC") if (a["event_date"] or "")>=today][:4]
    return render_template("home.html",agenda=upcoming,news=rows("news","WHERE published=1")[:3],achievements=rows("achievements")[:3],gallery=rows("gallery","WHERE approved=1")[:6])

@app.route("/profil")
def profil(): return render_template("profil.html")

@app.route("/program-kerja")
def program_kerja(): return render_template("proker.html",items=rows("proker"))

@app.route("/agenda")
def agenda():
    today=datetime.now()
    try:
        year=int(request.args.get("year",today.year)); month=int(request.args.get("month",today.month))
        if month<1 or month>12 or year<2020 or year>2100: raise ValueError()
    except ValueError:
        year,month=today.year,today.month
    cal=calendar.Calendar(firstweekday=0)
    weeks=cal.monthdayscalendar(year,month)
    with db.connect() as c:
        events=c.execute("SELECT * FROM agenda WHERE substr(event_date,1,7)=? ORDER BY event_date ASC",(f"{year:04d}-{month:02d}",)).fetchall()
    event_map={}
    for e in events: event_map.setdefault(int(e["event_date"][8:10]),[]).append(e)
    prev_month=12 if month==1 else month-1; prev_year=year-1 if month==1 else year
    next_month=1 if month==12 else month+1; next_year=year+1 if month==12 else year
    month_names=["","Januari","Februari","Maret","April","Mei","Juni","Juli","Agustus","September","Oktober","November","Desember"]
    return render_template("agenda.html",items=rows("agenda",order="event_date ASC"),weeks=weeks,event_map=event_map,month=month,year=year,month_name=month_names[month],prev_month=prev_month,prev_year=prev_year,next_month=next_month,next_year=next_year)

@app.route("/prestasi")
def prestasi(): return render_template("prestasi.html",items=rows("achievements"))

@app.route("/berita")
def berita(): return render_template("berita.html",items=rows("news","WHERE published=1"))

@app.route("/berita/<int:id>")
def berita_detail(id):
    item=one("news",id)
    if not item or not item["published"]: abort(404)
    return render_template("news_detail.html",item=item)

@app.route("/galeri")
def galeri(): return render_template("galeri.html",items=rows("gallery","WHERE approved=1"))

@app.route("/uploads/<path:name>")
def uploaded(name): return send_from_directory(UPLOADS,name)

@app.route("/koraslan",methods=["GET","POST"])
def koraslan():
    code=None
    if request.method=="POST":
        subject=request.form.get("subject","").strip(); message=request.form.get("message","").strip()
        category=request.form.get("category","Lainnya")
        if not subject or not message:
            flash("Judul dan isi aspirasi wajib diisi.","danger")
        else:
            alphabet=string.ascii_uppercase+string.digits
            code="K49-"+ "".join(secrets.choice(alphabet) for _ in range(8))
            with db.connect() as c: c.execute("INSERT INTO complaints(tracking_code,category,subject,message) VALUES(?,?,?,?)",(code,category,subject,message))
            flash("Aspirasi berhasil dikirim. Simpan kode pelacakan Anda.","success")
    return render_template("koraslan.html",code=code)

@app.route("/lacak",methods=["GET","POST"])
def lacak():
    result=None
    if request.method=="POST":
        code=request.form.get("code","").strip().upper()
        with db.connect() as c: result=c.execute("SELECT tracking_code,category,subject,status,response,created_at FROM complaints WHERE tracking_code=?",(code,)).fetchone()
        if not result: flash("Kode tidak ditemukan. Periksa kembali kode Anda.","warning")
    return render_template("lacak.html",result=result)

STAFF_ROLES={"admin","humas","pengurus"}
def _login(allowed, template, wrong_msg):
    if request.method=="POST":
        u=db.get_user(request.form.get("username","").strip())
        if u and check_password_hash(u["password_hash"],request.form.get("password","")):
            if u["role"] not in allowed:
                flash(wrong_msg,"warning")
                return render_template(template)
            session.clear(); session["uid"]=u["id"]
            flash("Berhasil login.","success")
            return redirect(url_for("dashboard"))
        flash("Username atau password salah.","danger")
    return render_template(template)

@app.route("/login",methods=["GET","POST"])
def login():
    return _login({"siswa"},"login.html","Akun ini milik pengurus/admin. Silakan masuk lewat halaman Login Admin.")

@app.route("/admin/login",methods=["GET","POST"])
def admin_login():
    return _login(STAFF_ROLES,"admin_login.html","Akun ini adalah akun siswa. Silakan masuk lewat halaman Login Siswa.")

@app.route("/logout")
def logout(): session.clear(); flash("Anda telah logout.","info"); return redirect(url_for("home"))

@app.route("/dashboard")
@login_required
def dashboard():
    u=current_user()
    if u["role"]=="siswa":
        return render_template("dashboard_student.html",mine=rows("gallery","WHERE uploader_id=?",(u["id"],)),proker=rows("proker","WHERE owner_id=?",(u["id"],)))
    return render_template("dashboard.html",proker=rows("proker"),complaints=complaints(),pending=rows("gallery","WHERE approved=0"),users_count=user_count())

def complaints():
    with db.connect() as c: return c.execute("SELECT * FROM complaints ORDER BY id DESC LIMIT 30").fetchall()
def user_count():
    with db.connect() as c: return c.execute("SELECT COUNT(*) n FROM users").fetchone()["n"]

@app.route("/dashboard/users",methods=["GET","POST"])
@roles("admin")
def users():
    if request.method=="POST":
        username=request.form.get("username","").strip(); name=request.form.get("name","").strip(); password=request.form.get("password",""); role=request.form.get("role","siswa")
        if role not in {"admin","humas","pengurus","siswa"}: abort(400)
        if len(password)<12: flash("Password minimal 12 karakter.","danger")
        elif not username or not name: flash("Username dan nama wajib.","danger")
        else:
            try: db.create_user(username,name,password,role); flash("Akun dibuat.","success")
            except sqlite3.IntegrityError: flash("Username sudah digunakan.","danger")
    with db.connect() as c: data=c.execute("SELECT id,username,name,role,created_at FROM users ORDER BY id DESC").fetchall()
    return render_template("users.html",items=data)

@app.route("/dashboard/users/bulk", methods=["GET","POST"])
@roles("admin")
def users_bulk():
    created, failed = [], []
    if request.method == "POST":
        raw = request.form.get("data","").strip()
        default_pw = request.form.get("default_password","").strip()
        for line in raw.splitlines():
            line = line.strip()
            if not line: continue
            parts = [p.strip() for p in line.split(",")]
            if len(parts) < 2:
                failed.append(f"{line} — format: username,nama"); continue
            username, name = parts[0], parts[1]
            password = default_pw or f"Siswa49!{username}"
            if len(password) < 12:
                failed.append(f"{username} — password < 12"); continue
            try:
                db.create_user(username, name, password, "siswa")
                created.append(f"{username} — {name} — pw: {password}")
            except sqlite3.IntegrityError:
                failed.append(f"{username} — sudah terdaftar")
        flash(f"{len(created)} akun dibuat, {len(failed)} gagal.", "success" if created else "warning")
    return render_template("users_bulk.html", created=created, failed=failed)

@app.route("/dashboard/settings",methods=["GET","POST"])
@roles("admin")
def settings():
    if request.method=="POST":
        keys=["school_profile","osis_profile","website_profile","vision","mission","hero_title","hero_subtitle"]
        with db.connect() as c:
            for k in keys: c.execute("INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",(k,request.form.get(k,"").strip()))
        flash("Profil website diperbarui.","success")
    return render_template("settings.html",values=db.settings())

@app.route("/dashboard/proker/new",methods=["GET","POST"])
@roles("admin","pengurus")
def proker_new():
    if request.method=="POST":
        with db.connect() as c:
            c.execute("INSERT INTO proker(title,section,description,deadline,status,owner_id) VALUES(?,?,?,?,?,?)",(request.form.get("title","").strip(),request.form.get("section","").strip(),request.form.get("description","").strip(),request.form.get("deadline") or None,request.form.get("status","Belum dimulai"),request.form.get("owner_id") or current_user()["id"]))
        flash("Program kerja ditambahkan.","success"); return redirect(url_for("dashboard"))
    with db.connect() as c: users=c.execute("SELECT id,name FROM users WHERE role IN ('pengurus','admin')").fetchall()
    return render_template("form.html",title="Tambah Program Kerja",kind="proker",item=None,users=users)

@app.route("/dashboard/proker/<int:id>/edit",methods=["GET","POST"])
@roles("admin","pengurus")
def proker_edit(id):
    item=one("proker",id)
    if not item: abort(404)
    if current_user()["role"]=="pengurus" and item["owner_id"]!=current_user()["id"]: abort(403)
    if request.method=="POST":
        doc=item["documentation"]
        try: newdoc=upload_file()
        except ValueError as e: flash(str(e),"danger"); return redirect(request.url)
        if newdoc: doc=newdoc
        with db.connect() as c:
            c.execute("UPDATE proker SET title=?,section=?,description=?,deadline=?,status=?,documentation=?,owner_id=? WHERE id=?",(request.form.get("title"),request.form.get("section"),request.form.get("description"),request.form.get("deadline") or None,request.form.get("status"),doc,request.form.get("owner_id") or item["owner_id"],id))
        flash("Program kerja diperbarui.","success"); return redirect(url_for("dashboard"))
    with db.connect() as c: users=c.execute("SELECT id,name FROM users WHERE role IN ('pengurus','admin')").fetchall()
    return render_template("form.html",title="Edit Program Kerja",kind="proker",item=item,users=users)

@app.route("/dashboard/<kind>/new",methods=["GET","POST"])
@roles("admin","humas")
def content_new(kind):
    config={"agenda":("agenda","Tambah Agenda"),"achievements":("achievements","Tambah Prestasi"),"news":("news","Tambah Berita")}
    if kind not in config: abort(404)
    table,title=config[kind]
    if request.method=="POST":
        try: image=upload_file()
        except ValueError as e: flash(str(e),"danger"); return redirect(request.url)
        if table=="agenda":
            with db.connect() as c: c.execute("INSERT INTO agenda(title,event_date,location,description) VALUES(?,?,?,?)",(request.form.get("title"),request.form.get("event_date"),request.form.get("location"),request.form.get("description")))
        elif table=="achievements":
            with db.connect() as c: c.execute("INSERT INTO achievements(title,student_name,category,level,year,description,image) VALUES(?,?,?,?,?,?,?)",(request.form.get("title"),request.form.get("student_name"),request.form.get("category"),request.form.get("level"),request.form.get("year"),request.form.get("description"),image))
        else:
            with db.connect() as c: c.execute("INSERT INTO news(title,author_id,excerpt,body,image,published) VALUES(?,?,?,?,?,?)",(request.form.get("title"),current_user()["id"],request.form.get("excerpt"),request.form.get("body"),image,1 if request.form.get("published") else 0))
        flash("Konten ditambahkan.","success"); return redirect(url_for("dashboard"))
    return render_template("form.html",title=title,kind=kind,item=None,users=[])

@app.route("/dashboard/<kind>/<int:id>/edit",methods=["GET","POST"])
@roles("admin","humas")
def content_edit(kind,id):
    config={"agenda":"agenda","achievements":"achievements","news":"news"}
    if kind not in config: abort(404)
    table=config[kind]; item=one(table,id)
    if not item: abort(404)
    if request.method=="POST":
        try: image=upload_file()
        except ValueError as e: flash(str(e),"danger"); return redirect(request.url)
        if table=="agenda":
            with db.connect() as c: c.execute("UPDATE agenda SET title=?,event_date=?,location=?,description=? WHERE id=?",(request.form.get("title"),request.form.get("event_date"),request.form.get("location"),request.form.get("description"),id))
        elif table=="achievements":
            with db.connect() as c: c.execute("UPDATE achievements SET title=?,student_name=?,category=?,level=?,year=?,description=?,image=COALESCE(?,image) WHERE id=?",(request.form.get("title"),request.form.get("student_name"),request.form.get("category"),request.form.get("level"),request.form.get("year"),request.form.get("description"),image,id))
        else:
            with db.connect() as c: c.execute("UPDATE news SET title=?,excerpt=?,body=?,image=COALESCE(?,image),published=? WHERE id=?",(request.form.get("title"),request.form.get("excerpt"),request.form.get("body"),image,1 if request.form.get("published") else 0,id))
        flash("Konten diperbarui.","success"); return redirect(url_for("dashboard"))
    return render_template("form.html",title="Edit "+kind,item=item,kind=kind,users=[])

@app.route("/dashboard/<kind>/<int:id>/delete",methods=["POST"])
@roles("admin")
def content_delete(kind,id):
    table={"proker":"proker","agenda":"agenda","achievements":"achievements","news":"news","gallery":"gallery"}.get(kind)
    if not table: abort(404)
    with db.connect() as c: c.execute(f"DELETE FROM {table} WHERE id=?",(id,))
    flash("Konten dihapus.","info"); return redirect(url_for("dashboard"))

@app.route("/dashboard/gallery/upload",methods=["GET","POST"])
@login_required
def gallery_upload():
    if request.method=="POST":
        title=request.form.get("title","").strip()
        try: filename=upload_file()
        except ValueError as e: flash(str(e),"danger"); return redirect(request.url)
        if not title or not filename: flash("Judul dan file wajib diisi.","danger")
        else:
            with db.connect() as c: c.execute("INSERT INTO gallery(title,caption,filename,uploader_id,approved) VALUES(?,?,?,?,0)",(title,request.form.get("caption"),filename,current_user()["id"]))
            flash("Unggahan masuk antrean moderasi.","success"); return redirect(url_for("dashboard"))
    return render_template("form.html",title="Unggah Galeri",kind="gallery",item=None,users=[])

@app.route("/dashboard/gallery/<int:id>/approve",methods=["POST"])
@roles("admin","humas")
def gallery_approve(id):
    with db.connect() as c: c.execute("UPDATE gallery SET approved=1 WHERE id=?",(id,))
    flash("Unggahan disetujui.","success"); return redirect(url_for("dashboard"))

@app.route("/dashboard/koraslan/<int:id>",methods=["POST"])
@roles("admin","humas")
def complaint_update(id):
    status=request.form.get("status","Diterima"); response=request.form.get("response","").strip()
    if status not in {"Diterima","Ditinjau","Ditindaklanjuti","Selesai"}: abort(400)
    with db.connect() as c: c.execute("UPDATE complaints SET status=?,response=? WHERE id=?",(status,response,id))
    flash("Status aspirasi diperbarui.","success"); return redirect(url_for("dashboard"))

@app.errorhandler(403)
def forbidden(e): return render_template("error.html",code=403,message="Akses tidak diizinkan."),403
@app.errorhandler(404)
def not_found(e): return render_template("error.html",code=404,message="Halaman tidak ditemukan."),404
@app.errorhandler(413)
def too_large(e): return "File terlalu besar (maksimal 30 MB).",413

if __name__=="__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG")=="1")
