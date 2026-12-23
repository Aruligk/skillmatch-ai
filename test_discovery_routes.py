"""Route tests use a stub for the pre-existing heavyweight NLP model, not live API data."""
import io
import json
import os
import tempfile
import unittest
from unittest.mock import patch
import subprocess
import sys


class DiscoveryRouteTests(unittest.TestCase):
    def test_routes(self):
        # Isolated subprocess avoids altering the real project database or loading the NLP model.
        script = r'''
import sys, types, tempfile, os, io, json, re
from unittest.mock import patch
os.environ["SECRET_KEY"] = "test-only-secret"
from flask_sqlalchemy import SQLAlchemy
original_init = SQLAlchemy.__init__
def isolated_init(self, app=None, *args, **kwargs):
    if app is not None:
        app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"
    original_init(self, app, *args, **kwargs)
stub = types.ModuleType("matcher")
stub.analyze_resume = lambda *_: {
    "final_score": 80, "tfidf_score": 70, "bm25_score": 80, "semantic_score": 80,
    "skill_coverage": 100, "matched_skills": ["Python"], "missing_skills": [],
    "additional_skills": ["SQL"]
}
sys.modules["matcher"] = stub
with patch.object(SQLAlchemy, "__init__", isolated_init):
    from app import app, db, User, Analysis
from werkzeug.security import generate_password_hash
with app.app_context():
    for i in range(2):
        db.session.add(User(full_name="Test User",email=f"test{i}@example.com",account_type="Candidate",password=generate_password_hash("password123")))
    db.session.commit()
    db.session.add(Analysis(user_id=1,resume_name="resume.txt",job_title="Developer",final_score=80,tfidf_score=70,bm25_score=80,semantic_score=80,skill_coverage=100,matched_skills=json.dumps(["Python"]),missing_skills="[]",additional_skills=json.dumps(["SQL"])))
    db.session.commit()
app.config["TESTING"] = True
client = app.test_client()
assert client.get("/").status_code == 200
assert client.get("/dashboard").status_code == 302
assert client.get("/jobs").status_code == 302
token = re.search(rb'name="csrf_token"\s+value="([^"]+)"', client.get("/login").data).group(1).decode()
assert client.post("/login",data={"email":"test0@example.com","password":"password123","csrf_token":token}).status_code == 302
assert client.get("/dashboard").status_code == 200
assert client.get("/history").status_code == 200
report = client.get("/history/1")
assert report.status_code == 200 and b"Find matching jobs" in report.data
form = client.get("/jobs?analysis_id=1")
assert form.status_code == 200 and b"Python" in form.data and b"SQL" in form.data
token = re.search(rb'name="csrf_token"\s+value="([^"]+)"', form.data).group(1).decode()
with patch("app.search_jobs", return_value=("Python jobs in India", [])) as provider:
    response = client.post("/jobs",data={"analysis_id":1,"csrf_token":token})
    assert response.status_code == 200 and b"No jobs found" in response.data
    assert provider.call_args.args[0] == ["Python","SQL"]
    response = client.post("/jobs",data={"csrf_token":token,"resume":(io.BytesIO(b"Python, SQL, Flask"),"resume.txt")},content_type="multipart/form-data")
    assert response.status_code == 200 and b"No jobs found" in response.data
    assert provider.call_args.args[0] == ["Flask","Python","SQL"]
assert client.post("/jobs",data={"analysis_id":1}).status_code == 400
assert client.post("/logout",data={"csrf_token":token}).status_code == 302
token = re.search(rb'name="csrf_token"\s+value="([^"]+)"', client.get("/login").data).group(1).decode()
client.post("/login",data={"email":"test1@example.com","password":"password123","csrf_token":token})
assert client.get("/jobs?analysis_id=1").status_code == 404
print("Discovery routes, authentication, CSRF, saved skills, uploads and report ownership verified.")
'''
        result = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        print(result.stdout.strip())


if __name__ == "__main__":
    unittest.main()
