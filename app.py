
from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash, abort
import sqlite3, random, datetime, os, secrets
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get("SMART_KIDS_SECRET") or secrets.token_hex(32)
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax")
DB = os.path.join(os.path.dirname(__file__), "smart_kids.db")

def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    con = db()
    cur = con.cursor()
    cur.executescript("""
    CREATE TABLE IF NOT EXISTS users(
      id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE, password TEXT,
      role TEXT, full_name TEXT, age INTEGER, parent_id INTEGER
    );
    CREATE TABLE IF NOT EXISTS subjects(
      id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE, description TEXT
    );
    CREATE TABLE IF NOT EXISTS lessons(
      id INTEGER PRIMARY KEY AUTOINCREMENT, subject_id INTEGER, title TEXT,
      content TEXT, level TEXT, points INTEGER DEFAULT 10
    );
    CREATE TABLE IF NOT EXISTS quizzes(
      id INTEGER PRIMARY KEY AUTOINCREMENT, lesson_id INTEGER, title TEXT,
      description TEXT
    );
    CREATE TABLE IF NOT EXISTS questions(
      id INTEGER PRIMARY KEY AUTOINCREMENT, quiz_id INTEGER, question TEXT,
      option_a TEXT, option_b TEXT, option_c TEXT, option_d TEXT,
      correct_answer TEXT, points INTEGER DEFAULT 10
    );
    CREATE TABLE IF NOT EXISTS progress(
      id INTEGER PRIMARY KEY AUTOINCREMENT, student_id INTEGER, lesson_id INTEGER,
      status TEXT DEFAULT 'completed', score INTEGER DEFAULT 0, completed_at TEXT,
      UNIQUE(student_id, lesson_id)
    );
    CREATE TABLE IF NOT EXISTS quiz_results(
      id INTEGER PRIMARY KEY AUTOINCREMENT, student_id INTEGER, quiz_id INTEGER,
      score INTEGER, total INTEGER, taken_at TEXT
    );
    CREATE TABLE IF NOT EXISTS rewards(
      id INTEGER PRIMARY KEY AUTOINCREMENT, student_id INTEGER, name TEXT,
      points INTEGER, reason TEXT, created_at TEXT
    );
    CREATE TABLE IF NOT EXISTS badges(
      id INTEGER PRIMARY KEY AUTOINCREMENT, student_id INTEGER, name TEXT,
      icon TEXT, description TEXT
    );
    CREATE TABLE IF NOT EXISTS chat_history(
      id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, message TEXT,
      response TEXT, created_at TEXT
    );
    """)
    # Demo accounts
    users = [
      ("admin","admin123","teacher","Admin Teacher",30,None),
      ("teacher","teacher123","teacher","Demo Teacher",28,None),
      ("parent","parent123","parent","Demo Parent",35,None),
      ("student","student123","student","Demo Student",7,3),
    ]
    for u in users:
        cur.execute("INSERT OR IGNORE INTO users(username,password,role,full_name,age,parent_id) VALUES(?,?,?,?,?,?)", (u[0], generate_password_hash(u[1]), *u[2:]))

    subjects = [
      ("English","ABC, capital/small letters, phonics, animals, fruits, colors, body parts, family, transportation, weather, days, months and greetings."),
      ("Mathematics","Numbers 1-100, counting, bigger/smaller, more/less, addition, subtraction, shapes, patterns, time and basic money."),
      ("General Knowledge","Countries, plants, solar system, seasons, safety and planets."),
      ("Drawing","Coloring, connect-the-dots and drawing activities."),
      ("Music","Simple songs, rhythm and child-friendly video activities."),
      ("Memory Games","Matching cards, puzzles, find the same picture and missing letters.")
    ]
    for s in subjects:
        cur.execute("INSERT OR IGNORE INTO subjects(name,description) VALUES(?,?)", s)

    if cur.execute("SELECT COUNT(*) FROM lessons").fetchone()[0] == 0:
        subject_ids = {r["name"]:r["id"] for r in cur.execute("SELECT * FROM subjects").fetchall()}
        lessons = [
          (subject_ids["English"],"ABC & Phonics","Learn A-Z, capital/small letters and basic sounds. Practice: A for Apple, B for Ball.","KG",10),
          (subject_ids["English"],"Colors & Fruits","Learn red, blue, yellow, apple, banana, orange and other everyday words.","KG",10),
          (subject_ids["English"],"My Family","Learn mother, father, brother, sister and simple greetings.","KG",10),
          (subject_ids["Mathematics"],"Numbers 1-100","Count objects from 1 to 100 and recognize number symbols.","KG",10),
          (subject_ids["Mathematics"],"Addition & Subtraction","Practice simple addition and subtraction with pictures and objects.","KG",15),
          (subject_ids["Mathematics"],"Shapes & Patterns","Identify circle, square, triangle and continue simple patterns.","KG",10),
          (subject_ids["General Knowledge"],"Solar System","Meet the Sun, Earth, Moon and planets with simple facts.","KG",10),
          (subject_ids["General Knowledge"],"Safety & Seasons","Learn safe behavior, weather and the four seasons.","KG",10),
          (subject_ids["Drawing"],"Coloring Time","Color pictures and practice recognizing colors.","KG",10),
          (subject_ids["Memory Games"],"Match & Find","Match cards, find the same picture and complete missing letters.","KG",10)
        ]
        cur.executemany("INSERT INTO lessons(subject_id,title,content,level,points) VALUES(?,?,?,?,?)", lessons)

    if cur.execute("SELECT COUNT(*) FROM quizzes").fetchone()[0] == 0:
        lesson_ids = {r["title"]:r["id"] for r in cur.execute("SELECT * FROM lessons").fetchall()}
        quizzes = [
          (lesson_ids["ABC & Phonics"],"ABC Quick Quiz","Choose the correct answer."),
          (lesson_ids["Numbers 1-100"],"Numbers Quiz","Counting and number recognition."),
          (lesson_ids["Addition & Subtraction"],"Math Challenge","Simple addition and subtraction."),
          (lesson_ids["Solar System"],"Space Quiz","Basic solar system questions."),
          (lesson_ids["Colors & Fruits"],"Colors & Fruits Quiz","Everyday English vocabulary.")
        ]
        cur.executemany("INSERT INTO quizzes(lesson_id,title,description) VALUES(?,?,?)", quizzes)
        qmap = {r["title"]:r["id"] for r in cur.execute("SELECT * FROM quizzes").fetchall()}
        questions = [
          (qmap["ABC Quick Quiz"],"Which letter comes after A?","B","C","D","Z","A",10),
          (qmap["ABC Quick Quiz"],"Which word starts with B?","Apple","Ball","Orange","Egg","B",10),
          (qmap["Numbers Quiz"],"What number comes after 5?","4","6","8","10","B",10),
          (qmap["Numbers Quiz"],"Which is bigger?","2","3","1","0","B",10),
          (qmap["Math Challenge"],"2 + 3 = ?","4","5","6","7","B",10),
          (qmap["Math Challenge"],"5 - 2 = ?","1","2","3","4","C",10),
          (qmap["Space Quiz"],"Which planet do we live on?","Mars","Earth","Jupiter","Venus","B",10),
          (qmap["Space Quiz"],"What gives us light and heat?","Moon","Earth","Sun","Mars","C",10),
          (qmap["Colors & Fruits Quiz"],"What color is a banana usually?","Blue","Yellow","Black","Purple","B",10),
          (qmap["Colors & Fruits Quiz"],"Which one is a fruit?","Apple","Chair","Bus","Pencil","A",10)
        ]
        cur.executemany("""INSERT INTO questions
        (quiz_id,question,option_a,option_b,option_c,option_d,correct_answer,points)
        VALUES(?,?,?,?,?,?,?,?)""", questions)
    con.commit()
    con.close()

@app.context_processor
def inject():
    return {"logged_user": session.get("user"), "role": session.get("role")}

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        u = request.form["username"].strip()
        p = request.form["password"]
        con=db()
        user=con.execute("SELECT * FROM users WHERE username=?",(u,)).fetchone()
        con.close()
        if user and check_password_hash(user["password"], p):
            session.clear()
            session["user"]={"id": user["id"], "full_name": user["full_name"]}
            session["role"]=user["role"]
            return redirect(url_for("dashboard"))
        flash("Username or password is incorrect.")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))

def login_required():
    return "user" in session

@app.route("/dashboard")
def dashboard():
    if not login_required(): return redirect(url_for("login"))
    r=session["role"]
    if r=="teacher": return redirect(url_for("teacher_dashboard"))
    if r=="parent": return redirect(url_for("parent_dashboard"))
    return redirect(url_for("student_dashboard"))

@app.route("/static/sw.js")
def sw():
    from flask import send_from_directory
    return send_from_directory(os.path.join(app.root_path, "static"), "sw.js", mimetype="application/javascript")

@app.route("/teacher")
def teacher_dashboard():
    if not login_required() or session["role"]!="teacher": return redirect(url_for("login"))
    con=db()
    students=con.execute("SELECT * FROM users WHERE role='student'").fetchall()
    lessons=con.execute("""SELECT lessons.*,subjects.name subject FROM lessons JOIN subjects ON subjects.id=lessons.subject_id ORDER BY lessons.id DESC""").fetchall()
    quizzes=con.execute("""SELECT quizzes.*,lessons.title lesson FROM quizzes JOIN lessons ON lessons.id=quizzes.lesson_id ORDER BY quizzes.id DESC""").fetchall()
    subjects=con.execute("SELECT * FROM subjects").fetchall()
    con.close()
    return render_template("teacher.html",students=students,lessons=lessons,quizzes=quizzes,subjects=subjects)

@app.route("/lesson/add", methods=["POST"])
def add_lesson():
    if not login_required() or session["role"]!="teacher": return redirect(url_for("login"))
    con=db()
    try:
        points=int(request.form.get("points",10))
        subject_id=int(request.form["subject_id"])
    except (ValueError, KeyError):
        con.close(); abort(400)
    if points < 0 or not request.form.get("title","").strip() or not request.form.get("content","").strip() or not con.execute("SELECT id FROM subjects WHERE id=?",(subject_id,)).fetchone():
        con.close(); abort(400)
    con.execute("INSERT INTO lessons(subject_id,title,content,level,points) VALUES(?,?,?,?,?)",
                (subject_id,request.form["title"],request.form["content"],request.form.get("level","KG"),points))
    con.commit(); con.close()
    return redirect(url_for("teacher_dashboard"))

@app.route("/quiz/add", methods=["POST"])
def add_quiz():
    if not login_required() or session["role"]!="teacher": return redirect(url_for("login"))
    con=db()
    try:
        lesson_id=int(request.form["lesson_id"])
    except (ValueError, KeyError):
        con.close(); abort(400)
    if not request.form.get("title","").strip() or not con.execute("SELECT id FROM lessons WHERE id=?",(lesson_id,)).fetchone():
        con.close(); abort(400)
    con.execute("INSERT INTO quizzes(lesson_id,title,description) VALUES(?,?,?)",
                (lesson_id,request.form["title"],request.form.get("description","")))
    con.commit(); con.close()
    return redirect(url_for("teacher_dashboard"))

@app.route("/student")
def student_dashboard():
    if not login_required() or session["role"]!="student": return redirect(url_for("login"))
    sid=session["user"]["id"]; con=db()
    subjects=con.execute("SELECT * FROM subjects").fetchall()
    lessons=con.execute("""SELECT lessons.*,subjects.name subject,
      CASE WHEN progress.id IS NULL THEN 0 ELSE 1 END done
      FROM lessons JOIN subjects ON subjects.id=lessons.subject_id
      LEFT JOIN progress ON progress.lesson_id=lessons.id AND progress.student_id=?
      ORDER BY lessons.id""",(sid,)).fetchall()
    quizzes=con.execute("""SELECT quizzes.*,lessons.title lesson FROM quizzes JOIN lessons ON lessons.id=quizzes.lesson_id""").fetchall()
    total=con.execute("SELECT COUNT(*) FROM lessons").fetchone()[0]
    done=con.execute("SELECT COUNT(*) FROM progress WHERE student_id=?",(sid,)).fetchone()[0]
    points=con.execute("SELECT COALESCE(SUM(points),0) FROM rewards WHERE student_id=?",(sid,)).fetchone()[0]
    badges=con.execute("SELECT * FROM badges WHERE student_id=?",(sid,)).fetchall()
    con.close()
    percent=round(done/total*100) if total else 0
    return render_template("student.html",subjects=subjects,lessons=lessons,quizzes=quizzes,percent=percent,points=points,badges=badges)

@app.route("/lesson/<int:lesson_id>")
def lesson(lesson_id):
    if not login_required(): return redirect(url_for("login"))
    con=db(); l=con.execute("""SELECT lessons.*,subjects.name subject FROM lessons JOIN subjects ON subjects.id=lessons.subject_id WHERE lessons.id=?""",(lesson_id,)).fetchone(); con.close()
    if l is None: abort(404)
    return render_template("lesson.html",lesson=l)

@app.route("/lesson/<int:lesson_id>/complete", methods=["POST"])
def complete_lesson(lesson_id):
    if not login_required() or session["role"]!="student": return jsonify({"ok":False})
    sid=session["user"]["id"]; con=db()
    con.execute("BEGIN IMMEDIATE")
    exists=con.execute("SELECT id FROM progress WHERE student_id=? AND lesson_id=?",(sid,lesson_id)).fetchone()
    if not exists:
        lesson_row=con.execute("SELECT points FROM lessons WHERE id=?",(lesson_id,)).fetchone()
        if lesson_row is None:
            con.close(); return jsonify({"ok":False}),404
        points=lesson_row["points"]
        con.execute("INSERT INTO progress(student_id,lesson_id,status,score,completed_at) VALUES(?,?,?,?,?)",
                    (sid,lesson_id,"completed",points,datetime.datetime.now().isoformat()))
        con.execute("INSERT INTO rewards(student_id,name,points,reason,created_at) VALUES(?,?,?,?,?)",
                    (sid,"Lesson Star",points,"Completed a lesson",datetime.datetime.now().isoformat()))
        # First lesson badge
        if con.execute("SELECT COUNT(*) FROM badges WHERE student_id=?",(sid,)).fetchone()[0]==0:
            con.execute("INSERT INTO badges(student_id,name,icon,description) VALUES(?,?,?,?)",
                        (sid,"First Step","⭐","Completed your first learning activity!"))
    con.commit(); con.close()
    return jsonify({"ok":True})

@app.route("/quiz/<int:quiz_id>")
def take_quiz(quiz_id):
    if not login_required(): return redirect(url_for("login"))
    con=db(); quiz=con.execute("SELECT * FROM quizzes WHERE id=?",(quiz_id,)).fetchone()
    questions=con.execute("SELECT * FROM questions WHERE quiz_id=? ORDER BY id",(quiz_id,)).fetchall(); con.close()
    if quiz is None: abort(404)
    return render_template("quiz.html",quiz=quiz,questions=questions)

@app.route("/quiz/<int:quiz_id>/submit", methods=["POST"])
def submit_quiz(quiz_id):
    if not login_required() or session["role"]!="student": return redirect(url_for("login"))
    sid=session["user"]["id"]; con=db()
    qs=con.execute("SELECT * FROM questions WHERE quiz_id=?",(quiz_id,)).fetchall()
    if not qs or any(request.form.get(f"q{q['id']}") not in ("A","B","C","D") for q in qs):
        con.close(); abort(400)
    score=0
    for q in qs:
        if request.form.get(f"q{q['id']}")==q["correct_answer"]: score += q["points"]
    total=sum(q["points"] for q in qs)
    now=datetime.datetime.now().isoformat()
    con.execute("INSERT INTO quiz_results(student_id,quiz_id,score,total,taken_at) VALUES(?,?,?,?,?)",(sid,quiz_id,score,total,now))
    con.execute("INSERT INTO rewards(student_id,name,points,reason,created_at) VALUES(?,?,?,?,?)",(sid,"Quiz Points",score,"Quiz completed",now))
    if total and score==total:
        con.execute("INSERT INTO badges(student_id,name,icon,description) VALUES(?,?,?,?)",(sid,"Quiz Master","🏆","Perfect quiz score!"))
    con.commit(); con.close()
    return render_template("quiz_result.html",score=score,total=total)

@app.route("/leaderboard")
def leaderboard():
    con=db()
    rows=con.execute("""SELECT users.full_name,
      (SELECT COALESCE(SUM(r.points),0) FROM rewards r WHERE r.student_id=users.id) points,
      (SELECT COUNT(*) FROM progress p WHERE p.student_id=users.id) lessons
      FROM users WHERE users.role='student' ORDER BY points DESC""").fetchall()
    con.close()
    return render_template("leaderboard.html",rows=rows)

@app.route("/parent")
def parent_dashboard():
    if not login_required() or session["role"]!="parent": return redirect(url_for("login"))
    pid=session["user"]["id"]; con=db()
    students=con.execute("SELECT * FROM users WHERE role='student' AND parent_id=?",(pid,)).fetchall()
    data=[]
    for s in students:
        done=con.execute("SELECT COUNT(*) FROM progress WHERE student_id=?",(s["id"],)).fetchone()[0]
        points=con.execute("SELECT COALESCE(SUM(points),0) FROM rewards WHERE student_id=?",(s["id"],)).fetchone()[0]
        results=con.execute("""SELECT quiz_results.*,quizzes.title FROM quiz_results
            JOIN quizzes ON quizzes.id=quiz_results.quiz_id WHERE student_id=? ORDER BY taken_at DESC LIMIT 5""",(s["id"],)).fetchall()
        data.append((s,done,points,results))
    con.close()
    return render_template("parent.html",data=data)

@app.route("/chat", methods=["GET","POST"])
def chat():
    if not login_required(): return redirect(url_for("login"))
    if request.method=="POST":
        msg=request.json.get("message","").lower()
        if any(x in msg for x in ["hello","hi","မင်္ဂလာ"]): ans="Hello! 🌟 What would you like to learn today?"
        elif "math" in msg or "သင်္ချာ" in msg: ans="Let's practice! Try: 2 + 3 = 5. Great job! 🔢"
        elif "english" in msg or "အင်္ဂလိပ်" in msg: ans="Let's learn English! A is for Apple 🍎 and B is for Ball ⚽."
        elif "planet" in msg: ans="Earth is the planet where we live. 🌍"
        elif "color" in msg: ans="Can you find something red, blue, and yellow around you? 🎨"
        else: ans="Good question! Ask me about English, Math, colors, animals, planets or safety. 🤖"
        con=db(); con.execute("INSERT INTO chat_history(user_id,message,response,created_at) VALUES(?,?,?,?)",
                               (session["user"]["id"],msg,ans,datetime.datetime.now().isoformat())); con.commit(); con.close()
        return jsonify({"response":ans})
    return render_template("chat.html")

@app.route("/daily-challenge")
def daily_challenge():
    con=db(); qs=con.execute("SELECT * FROM questions ORDER BY RANDOM() LIMIT 5").fetchall(); con.close()
    return render_template("daily.html",questions=qs)

@app.route("/certificate")
def certificate():
    if not login_required() or session["role"]!="student": return redirect(url_for("login"))
    con=db(); s=con.execute("SELECT * FROM users WHERE id=?",(session["user"]["id"],)).fetchone()
    done=con.execute("SELECT COUNT(*) FROM progress WHERE student_id=?",(s["id"],)).fetchone()[0]
    con.close()
    return render_template("certificate.html",student=s,done=done)

if __name__=="__main__":
    init_db()
    app.run(host="127.0.0.1", debug=False)
