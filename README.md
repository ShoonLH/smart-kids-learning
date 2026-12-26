# Smart Kids Learning

A local educational Flask application with separate sample teacher, parent and student dashboards. Learners browse subjects, complete lessons, take quizzes, receive points and view a leaderboard. Teachers add lessons and quizzes. Parents see progress for their linked sample student.

## Run locally

Use Python 3.10 or newer.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000. A fresh SQLite database is initialized automatically. These fictional demonstration accounts are for local testing.

| Role | Username | Sample password |
| --- | --- | --- |
| Teacher | teacher | teacher123 |
| Student | student | student123 |
| Parent | parent | parent123 |

## Tests

```sh
python -m unittest discover -s tests -v
```

Nine checks cover the landing page, role sign-in, teacher access, hashed credentials, repeated completion, quiz scoring, leaderboard totals, idempotent setup, linked parent access and the local chat response. Verification used Python 3.12 and Flask 3.1.3, pinned here for reproducibility.

## Structure

- `app.py` creates the application and fresh demo schema.
- `templates/` and `static/` contain page layouts and client-side assets.
- `tests/` contains isolated SQLite tests.

The local database is ignored by Git. Chat responses are rule-based. Voice and camera-independent speech features depend on browser support. Use only sample accounts and fictional information. This is a local coursework demo. Production deployment would require a verified anti-CSRF strategy, secure account onboarding and further security review.
