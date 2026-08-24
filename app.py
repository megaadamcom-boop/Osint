
from flask import Flask, request, render_template, jsonify, redirect, session
import sqlite3, os, datetime, requests, functools

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-me")

ADMIN_LOGIN = os.environ.get("ADMIN_LOGIN", "admin")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "12345")

DB = "osint.db"

SITES = {
    "TikTok": "https://www.tiktok.com/@{}",
    "Instagram": "https://www.instagram.com/{}",
    "Telegram": "https://t.me/{}",
    "VK": "https://vk.com/{}",
    "GitHub": "https://github.com/{}",
    "Reddit": "https://www.reddit.com/user/{}",
    "YouTube": "https://www.youtube.com/@{}"
}

def db():
    return sqlite3.connect(DB)

def init_db():
    con = db()
    cur = con.cursor()
    cur.execute("""
    CREATE TABLE IF NOT EXISTS profiles(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nickname TEXT,
        platform TEXT,
        url TEXT,
        found INTEGER,
        score INTEGER,
        date TEXT
    )
    """)
    con.commit()
    con.close()

init_db()

def check(url):
    try:
        r = requests.get(url, timeout=5, headers={"User-Agent":"Mozilla/5.0"})
        return r.status_code == 200
    except:
        return False

def scan(nick):
    result = []
    for name, template in SITES.items():
        url = template.format(nick)
        found = check(url)
        score = 50 if found else 0
        result.append({
            "platform": name,
            "url": url,
            "found": found,
            "score": score
        })

        con = db()
        con.execute(
            "INSERT INTO profiles(nickname,platform,url,found,score,date) VALUES(?,?,?,?,?,?)",
            (nick,name,url,int(found),score,str(datetime.datetime.now()))
        )
        con.commit()
        con.close()

    return result

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/search", methods=["POST"])
def search():
    nick = request.form["nick"]
    return jsonify(scan(nick))

def admin_required(f):
    @functools.wraps(f)
    def wrap(*a, **kw):
        if not session.get("admin"):
            return redirect("/admin/login")
        return f(*a, **kw)
    return wrap

@app.route("/admin/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        if request.form["login"] == ADMIN_LOGIN and request.form["password"] == ADMIN_PASSWORD:
            session["admin"] = True
            return redirect("/admin")
    return """
    <h2>Admin</h2>
    <form method=post>
    <input name=login placeholder=login>
    <input name=password type=password placeholder=password>
    <button>Login</button>
    </form>
    """

@app.route("/admin")
@admin_required
def admin():
    con = db()
    rows = con.execute("SELECT * FROM profiles ORDER BY id DESC").fetchall()
    con.close()
    return render_template("admin.html", rows=rows)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
