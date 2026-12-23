
import os
import json
import tempfile

from io import BytesIO
from pathlib import Path
from datetime import datetime, timezone
from xml.sax.saxutils import escape

from flask import (
    Flask, render_template, request,
    redirect, url_for, flash, send_file
)

from flask_sqlalchemy import SQLAlchemy

from flask_login import (
    LoginManager, UserMixin, login_user,
    logout_user, login_required, current_user
)

from flask_wtf.csrf import CSRFProtect

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet

from reportlab.platypus import (
    SimpleDocTemplate, Paragraph,
    Spacer, Table, TableStyle
)

from resume_parser import extract_text
from matcher import analyze_resume
from skill_extractor import get_all_skills
from job_search import EMPLOYMENT_TYPES, JobSearchError, infer_role, search_jobs


# APPLICATION CONFIGURATION

app = Flask(__name__)

BASE_DIR = Path(__file__).resolve().parent

app.config["SECRET_KEY"] = os.environ["SECRET_KEY"]
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///skillmatch.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["MAX_CONTENT_LENGTH"] = 6 * 1024 * 1024
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

db = SQLAlchemy(app)
csrf = CSRFProtect(app)

login_manager = LoginManager(app)
login_manager.login_view = "login"


# USER MODEL

class User(UserMixin, db.Model):

    id = db.Column(db.Integer, primary_key=True)

    full_name = db.Column(
        db.String(100), nullable=False
    )

    email = db.Column(
        db.String(150), unique=True, nullable=False
    )

    phone = db.Column(db.String(20))
    qualification = db.Column(db.String(100))
    experience = db.Column(db.Integer, default=0)
    account_type = db.Column(db.String(30))

    password = db.Column(
        db.String(255), nullable=False
    )


# ANALYSIS MODEL

class Analysis(db.Model):

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=False
    )

    resume_name = db.Column(
        db.String(255), nullable=False
    )

    job_title = db.Column(
        db.String(200), nullable=False
    )

    final_score = db.Column(db.Float)
    tfidf_score = db.Column(db.Float)
    bm25_score = db.Column(db.Float)
    semantic_score = db.Column(db.Float)
    skill_coverage = db.Column(db.Float)

    matched_skills = db.Column(db.Text)
    missing_skills = db.Column(db.Text)
    additional_skills = db.Column(db.Text)

    created_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc)
    )


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


with app.app_context():
    db.create_all()


# SKILL RECOMMENDATIONS

def get_recommendations(missing_skills):

    learning_paths = {
        "Python": "Practice Python programming and build small projects.",
        "JavaScript": "Learn JavaScript fundamentals and DOM manipulation.",
        "SQL": "Practice SQL queries, joins and database management.",
        "Git": "Learn version control using Git and GitHub.",
        "Docker": "Learn containers, Docker images and Dockerfiles.",
        "AWS": "Study cloud computing and AWS fundamentals.",
        "Flask": "Build REST APIs and web applications using Flask.",
        "TensorFlow": "Build neural networks using TensorFlow and Keras.",
        "Machine Learning": "Study supervised and unsupervised learning.",
        "Deep Learning": "Learn neural networks, CNNs and transformers.",
        "Communication": "Practice presentations and professional communication.",
        "Teamwork": "Participate in collaborative projects.",
        "Power BI": "Create dashboards and data visualization reports.",
        "Pandas": "Practice data cleaning and analysis using Pandas.",
        "NumPy": "Learn numerical computing and array operations."
    }

    recommendations = []

    for skill in missing_skills:

        recommendations.append({
            "skill": skill,
            "suggestion": learning_paths.get(
                skill,
                f"Learn {skill} fundamentals and complete a practical project."
            )
        })

    return recommendations


# DASHBOARD STATISTICS

def get_statistics(records):

    total = len(records)

    average = round(
        sum(r.final_score for r in records) / total,
        2
    ) if total else 0

    highest = max(
        (r.final_score for r in records),
        default=0
    )

    return total, average, highest


# HOME DASHBOARD

@app.route("/")
def landing():
    return render_template("landing.html")


@app.route("/dashboard")
@login_required
def home():

    metrics_path = BASE_DIR / "models/metrics.json"

    metrics = {}

    if metrics_path.exists():

        with open(metrics_path, encoding="utf-8") as file:
            metrics = json.load(file)

    records = Analysis.query.filter_by(
        user_id=current_user.id
    ).all()

    total, average, highest = get_statistics(records)

    return render_template(
        "index.html",
        metrics=metrics,
        total=total,
        average=average,
        highest=highest
    )


# REGISTRATION

@app.route("/register", methods=["GET", "POST"])
def register():

    if current_user.is_authenticated:
        return redirect(url_for("home"))

    if request.method == "POST":

        full_name = request.form.get(
            "full_name", ""
        ).strip()

        email = request.form.get(
            "email", ""
        ).strip().lower()

        phone = request.form.get(
            "phone", ""
        ).strip()

        qualification = request.form.get(
            "qualification", ""
        ).strip()

        account_type = request.form.get(
            "account_type", ""
        )

        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")

        try:
            experience = int(
                request.form.get("experience", 0)
            )
        except ValueError:
            experience = -1

        if (
            not full_name
            or len(full_name) > 100
            or not email
            or "@" not in email
            or len(email) > 150
            or len(phone) > 20
            or not qualification
            or len(qualification) > 100
            or experience < 0
            or experience > 60
            or account_type not in ["Candidate", "Recruiter"]
        ):

            flash("Please enter valid registration details.")
            return redirect(url_for("register"))

        if password != confirm:
            flash("Passwords do not match.")
            return redirect(url_for("register"))

        if len(password) < 8:
            flash("Password must contain at least 8 characters.")
            return redirect(url_for("register"))

        if User.query.filter_by(email=email).first():
            flash("Email already registered.")
            return redirect(url_for("register"))

        user = User(
            full_name=full_name,
            email=email,
            phone=phone,
            qualification=qualification,
            experience=experience,
            account_type=account_type,
            password=generate_password_hash(password)
        )

        try:
            db.session.add(user)
            db.session.commit()

        except Exception:
            db.session.rollback()
            app.logger.exception("Registration failed")
            flash("Unable to create account.")
            return redirect(url_for("register"))

        flash("Registration successful. Please log in.")

        return redirect(url_for("login"))

    return render_template("register.html")


# LOGIN

@app.route("/login", methods=["GET", "POST"])
def login():

    if current_user.is_authenticated:
        return redirect(url_for("home"))

    if request.method == "POST":

        email = request.form.get(
            "email", ""
        ).strip().lower()

        password = request.form.get("password", "")

        user = User.query.filter_by(email=email).first()

        if user and check_password_hash(
            user.password, password
        ):

            login_user(user)
            return redirect(url_for("home"))

        flash("Invalid email or password.")

    return render_template("login.html")


# LOGOUT

@app.route("/logout", methods=["POST"])
@login_required
def logout():

    logout_user()

    flash("Logged out successfully.")

    return redirect(url_for("login"))


# RESUME ANALYSIS

@app.route("/analyze", methods=["POST"])
@login_required
def analyze():

    resume = request.files.get("resume")

    job_title = request.form.get(
        "job_title", ""
    ).strip()[:200] or "Untitled Position"

    job_description = request.form.get(
        "job_description", ""
    ).strip()

    if not resume or not resume.filename:
        flash("Please upload a resume.")
        return redirect(url_for("home"))

    if not job_description:
        flash("Please enter a job description.")
        return redirect(url_for("home"))

    extension = Path(resume.filename).suffix.lower()

    if extension not in [".pdf", ".docx", ".txt"]:
        flash("Unsupported file format.")
        return redirect(url_for("home"))

    try:

        with tempfile.TemporaryDirectory() as folder:

            file_path = Path(folder) / ("resume" + extension)

            resume.save(file_path)

            if file_path.stat().st_size > 5 * 1024 * 1024:
                flash("Resume must not exceed 5 MB.")
                return redirect(url_for("home"))

            resume_text = extract_text(file_path)

            if not resume_text.strip():
                flash("No readable text found in the resume.")
                return redirect(url_for("home"))

            result = analyze_resume(
                resume_text,
                job_description
            )

        analysis = Analysis(
            user_id=current_user.id,
            resume_name=Path(resume.filename).name[:255],
            job_title=job_title,

            final_score=result["final_score"],
            tfidf_score=result["tfidf_score"],
            bm25_score=result["bm25_score"],
            semantic_score=result["semantic_score"],
            skill_coverage=result["skill_coverage"],

            matched_skills=json.dumps(
                result["matched_skills"]
            ),

            missing_skills=json.dumps(
                result["missing_skills"]
            ),

            additional_skills=json.dumps(
                result["additional_skills"]
            )
        )

        db.session.add(analysis)
        db.session.commit()

        return redirect(
            url_for(
                "view_analysis",
                analysis_id=analysis.id
            )
        )

    except Exception:

        db.session.rollback()

        app.logger.exception("Resume analysis failed")

        flash("Unable to analyze resume. Please try again.")

        return redirect(url_for("home"))


# LIVE JOB DISCOVERY
@app.route("/jobs", methods=["GET", "POST"])
@login_required
def jobs():
    skills = []
    results = []
    searched = False
    error = ""
    query = ""
    role = ""
    location = "India"
    employment = ""
    remote = False
    analysis_id = request.values.get("analysis_id", type=int)
    if analysis_id:
        record = Analysis.query.filter_by(id=analysis_id, user_id=current_user.id).first_or_404()
        skills = sorted(set(json.loads(record.matched_skills)) | set(json.loads(record.additional_skills)))
        role = infer_role(skills)

    if request.method == "POST":
        role = request.form.get("role", "").strip()[:100]
        location = request.form.get("location", "").strip()[:100] or "India"
        employment = request.form.get("employment", "")
        remote = request.form.get("remote") == "1"
        try:
            if employment not in EMPLOYMENT_TYPES:
                raise JobSearchError("Choose a valid employment type.")
            if not analysis_id:
                resume = request.files.get("resume")
                if not resume or not resume.filename:
                    raise JobSearchError("Please upload your resume.")
                extension = Path(resume.filename).suffix.lower()
                if extension not in (".pdf", ".docx", ".txt"):
                    raise JobSearchError("Upload a PDF, DOCX or TXT resume.")
                with tempfile.TemporaryDirectory() as folder:
                    path = Path(folder) / ("resume" + extension)
                    resume.save(path)
                    if path.stat().st_size > 5 * 1024 * 1024:
                        raise JobSearchError("Resume must not exceed 5 MB.")
                    try:
                        resume_text = extract_text(path)
                    except Exception:
                        raise JobSearchError("Unable to read this resume. Try a text-based PDF, DOCX or TXT file.") from None
                    if not resume_text.strip():
                        raise JobSearchError("No readable text found in this resume.")
                    skills = get_all_skills(resume_text)
            if not skills:
                raise JobSearchError("No supported skills were detected. Update your resume with explicit skill names.")
            role = role or infer_role(skills)
            query, results = search_jobs(skills, role, location, employment, remote)
            searched = True
        except JobSearchError as exc:
            error = str(exc)
    return render_template("jobs.html", skills=skills, jobs=results, searched=searched,
                           error=error, query=query, role=role, location=location,
                           employment=employment, remote=remote, analysis_id=analysis_id)


# ANALYSIS HISTORY

@app.route("/history")
@login_required
def history():

    records = Analysis.query.filter_by(
        user_id=current_user.id
    ).order_by(
        Analysis.created_at.desc()
    ).all()

    total, average, highest = get_statistics(records)

    return render_template(
        "history.html",
        records=records,
        total=total,
        average=average,
        highest=highest
    )


# VIEW SAVED REPORT

@app.route("/history/<int:analysis_id>")
@login_required
def view_analysis(analysis_id):

    record = Analysis.query.filter_by(
        id=analysis_id,
        user_id=current_user.id
    ).first_or_404()

    result = {
        "final_score": record.final_score,
        "tfidf_score": record.tfidf_score,
        "bm25_score": record.bm25_score,
        "semantic_score": record.semantic_score,
        "skill_coverage": record.skill_coverage,

        "matched_skills": json.loads(record.matched_skills),
        "missing_skills": json.loads(record.missing_skills),
        "additional_skills": json.loads(record.additional_skills)
    }

    recommendations = get_recommendations(
        result["missing_skills"]
    )

    return render_template(
        "results.html",
        result=result,
        analysis_id=record.id,
        record=record,
        recommendations=recommendations
    )


# DELETE REPORT

@app.route(
    "/history/delete/<int:analysis_id>",
    methods=["POST"]
)
@login_required
def delete_analysis(analysis_id):

    record = Analysis.query.filter_by(
        id=analysis_id,
        user_id=current_user.id
    ).first_or_404()

    db.session.delete(record)
    db.session.commit()

    flash("Analysis deleted successfully.")

    return redirect(url_for("history"))


# DOWNLOAD PDF REPORT

@app.route("/download/<int:analysis_id>")
@login_required
def download_report(analysis_id):

    record = Analysis.query.filter_by(
        id=analysis_id,
        user_id=current_user.id
    ).first_or_404()

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=40
    )

    styles = getSampleStyleSheet()

    elements = []

    elements.append(
        Paragraph("SkillMatch AI", styles["Title"])
    )

    elements.append(
        Paragraph(
            "Resume Compatibility Report",
            styles["Heading2"]
        )
    )

    elements.append(Spacer(1, 15))

    details = [
        ["Account", current_user.full_name],
        ["Job Position", record.job_title],
        ["Resume", record.resume_name],
        ["Date (UTC)", record.created_at.strftime("%d %B %Y")],
        ["Overall Compatibility", f"{record.final_score:.2f}%"]
    ]

    details = [
        [
            Paragraph(escape(str(label)), styles["Normal"]),
            Paragraph(escape(str(value)), styles["Normal"])
        ]
        for label, value in details
    ]

    table = Table(details, colWidths=[160, 350])

    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#e0e7ff")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 10),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 10)
    ]))

    elements.append(table)
    elements.append(Spacer(1, 20))

    elements.append(
        Paragraph("Algorithm Performance", styles["Heading2"])
    )

    scores = [
        ["Algorithm", "Score"],
        ["TF-IDF", f"{record.tfidf_score:.2f}%"],
        ["BM25", f"{record.bm25_score:.2f}%"],
        ["Sentence-BERT", f"{record.semantic_score:.2f}%"],
        ["Skill Coverage", f"{record.skill_coverage:.2f}%"]
    ]

    score_table = Table(scores, colWidths=[350, 160])

    score_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#4338ca")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1),
         [colors.white, colors.HexColor("#f1f5f9")]),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 10)
    ]))

    elements.append(score_table)

    skill_sections = [
        ("Matched Skills", json.loads(record.matched_skills)),
        ("Missing Skills", json.loads(record.missing_skills)),
        ("Additional Skills", json.loads(record.additional_skills))
    ]

    for title, skills in skill_sections:

        elements.append(Spacer(1, 15))

        elements.append(
            Paragraph(title, styles["Heading2"])
        )

        elements.append(
            Paragraph(
                escape(", ".join(skills) or "None detected"),
                styles["Normal"]
            )
        )

    elements.append(Spacer(1, 15))

    elements.append(
        Paragraph(
            "Skill Improvement Recommendations",
            styles["Heading2"]
        )
    )

    recommendations = get_recommendations(
        json.loads(record.missing_skills)
    )

    for item in recommendations:

        elements.append(
            Paragraph(
                "<b>" + escape(item["skill"]) + ":</b> "
                + escape(item["suggestion"]),
                styles["Normal"]
            )
        )

        elements.append(Spacer(1, 7))

    elements.append(Spacer(1, 20))

    elements.append(
        Paragraph(
            "Disclaimer: This report provides an automated "
            "compatibility estimate and should not be used "
            "as the sole basis for hiring decisions.",
            styles["Italic"]
        )
    )

    document.build(elements)

    buffer.seek(0)

    return send_file(
        buffer,
        as_attachment=True,
        download_name=f"SkillMatch_Report_{record.id}.pdf",
        mimetype="application/pdf"
    )


# FILE SIZE ERROR

@app.errorhandler(413)
def file_too_large(error):

    flash("Upload request is too large.")

    return redirect(url_for("home"))


# RUN APPLICATION

if __name__ == "__main__":

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )
