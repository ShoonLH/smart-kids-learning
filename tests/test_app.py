import os
import sys
import tempfile
import unittest
from pathlib import Path
import sqlite3

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))
import app as learning

class LearningTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        learning.DB = str(Path(self.temp.name) / "demo.sqlite")
        learning.app.config.update(TESTING=True, PROPAGATE_EXCEPTIONS=False)
        learning.init_db()
        self.client = learning.app.test_client()
    def login(self, role):
        return self.client.post("/login", data={"username": role, "password": role+"123"}, follow_redirects=True)
    def test_role_protection(self):
        self.assertEqual(self.client.get("/student").status_code, 302)
        for role in ("teacher", "parent", "student"):
            with self.subTest(role=role):
                self.client.get("/logout")
                response = self.login(role)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.request.path, "/" + role)
    def test_home(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"English", response.data)
    def test_secret_password_not_persisted_in_session(self):
        response = self.login("student")
        self.assertEqual(response.status_code, 200)
        with sqlite3.connect(learning.DB) as con:
            columns = [row[1] for row in con.execute("PRAGMA table_info(users)")]
            password_column = "password_hash" if "password_hash" in columns else "password"
            value = con.execute(f"SELECT {password_column} FROM users WHERE username='student'").fetchone()[0]
            self.assertNotEqual(value, "student123")
        with self.client.session_transaction() as sess:
            self.assertNotIn("password", repr(dict(sess)).lower())
    def test_repeat_and_score(self):
        self.login("student")
        for lid in (1, 1, 2):
            self.assertTrue(self.client.post(f"/lesson/{lid}/complete").json["ok"])
        response = self.client.post("/quiz/1/submit", data={"q1":"A","q2":"B"})
        self.assertEqual(response.status_code, 200)
        with sqlite3.connect(learning.DB) as con:
            self.assertEqual(con.execute("SELECT COUNT(*) FROM progress").fetchone()[0],2)
            self.assertEqual(con.execute("SELECT score,total FROM quiz_results").fetchone(),(20,20))
            self.assertEqual(con.execute("SELECT SUM(points) FROM rewards").fetchone()[0],40)
        leaderboard=self.client.get("/leaderboard")
        self.assertIn(b"<b>40</b>",leaderboard.data)
        self.assertNotIn(b"<b>80</b>",leaderboard.data)
    def test_teacher_role_refusal(self):
        self.login("student")
        response=self.client.post("/lesson/add",data={"subject_id":1,"title":"Unwanted","content":"test"})
        self.assertEqual(response.status_code,302)
        with sqlite3.connect(learning.DB) as con:
            self.assertFalse(con.execute("SELECT 1 FROM lessons WHERE title='Unwanted'").fetchone())
    def test_empty_quiz_and_teacher_create(self):
        self.login("teacher")
        response=self.client.post("/lesson/add",data={"subject_id":2,"title":"Sample Counting","content":"Count three objects","level":"KG","points":"10"},follow_redirects=True)
        self.assertIn(b"Sample Counting",response.data)
        with sqlite3.connect(learning.DB) as con:
            lid=con.execute("SELECT id FROM lessons WHERE title='Sample Counting'").fetchone()[0]
        self.client.post("/quiz/add",data={"lesson_id":lid,"title":"Empty sample quiz","description":"Test"})
        with sqlite3.connect(learning.DB) as con:
            qid=con.execute("SELECT id FROM quizzes WHERE title='Empty sample quiz'").fetchone()[0]
        self.client.get("/logout")
        self.login("student")
        self.assertIn(b"Sample Counting",self.client.get("/student").data)
        response=self.client.post(f"/quiz/{qid}/submit",data={})
        self.assertEqual(response.status_code,400)
        with sqlite3.connect(learning.DB) as con:
            self.assertEqual(con.execute("SELECT COUNT(*) FROM quiz_results").fetchone()[0],0)
    def test_init_is_idempotent(self):
        learning.init_db()
        with sqlite3.connect(learning.DB) as con:
            self.assertEqual(con.execute("SELECT COUNT(*) FROM subjects").fetchone()[0],6)
    def test_local_chat(self):
        self.login("student")
        res=self.client.post("/chat",json={"message":"math"})
        self.assertIn("2 + 3 = 5",res.json["response"])
        with sqlite3.connect(learning.DB) as con:
            self.assertEqual(con.execute("SELECT COUNT(*) FROM chat_history").fetchone()[0],1)
    def test_unlinked_parent(self):
        self.login("parent")
        res=self.client.get("/parent")
        self.assertIn(b"Demo Student",res.data)
        with sqlite3.connect(learning.DB) as con:
            con.execute("UPDATE users SET parent_id=NULL WHERE username='student'")
        self.assertNotIn(b"Demo Student",self.client.get("/parent").data)

if __name__=="__main__":unittest.main()
