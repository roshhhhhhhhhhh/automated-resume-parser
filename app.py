import os
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, flash, redirect, render_template, request, url_for
from flask_wtf.csrf import CSRFProtect
from sqlalchemy import or_
from sqlalchemy.exc import SQLAlchemyError
from werkzeug.utils import secure_filename

from config import Config
from models import Resume, db
from utils.parser import ParserError, parse_resume


load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
ALLOWED_EXTENSIONS = {"pdf", "docx"}


def create_app() -> Flask:
    app = Flask(__name__)
    app.config.from_object(Config)
    app.config["UPLOAD_FOLDER"] = str(BASE_DIR / "uploads")

    Path(app.config["UPLOAD_FOLDER"]).mkdir(parents=True, exist_ok=True)
    db.init_app(app)
    CSRFProtect(app)

    with app.app_context():
        db.create_all()

    register_routes(app)
    return app


def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def register_routes(app: Flask) -> None:
    @app.route("/")
    def home():
        try:
            total_resumes = Resume.query.count()
            latest_resumes = Resume.query.order_by(Resume.uploaded_at.desc()).limit(5).all()
        except SQLAlchemyError:
            total_resumes = 0
            latest_resumes = []
            flash("Could not load dashboard data. Please check the database connection.", "danger")

        return render_template(
            "home.html",
            total_resumes=total_resumes,
            latest_resumes=latest_resumes,
        )

    @app.route("/upload", methods=["GET", "POST"])
    def upload_resume():
        if request.method == "GET":
            return render_template("upload.html")

        uploaded_file = request.files.get("resume")
        if not uploaded_file or uploaded_file.filename == "":
            flash("Please choose a PDF or DOCX resume to upload.", "warning")
            return redirect(url_for("upload_resume"))

        if not allowed_file(uploaded_file.filename):
            flash("Unsupported file type. Upload a PDF or DOCX resume.", "danger")
            return redirect(url_for("upload_resume"))

        original_filename = secure_filename(uploaded_file.filename)
        if not original_filename:
            flash("The selected filename is not valid.", "danger")
            return redirect(url_for("upload_resume"))

        upload_folder = Path(app.config["UPLOAD_FOLDER"])
        stored_filename = make_unique_filename(original_filename, upload_folder)
        file_path = upload_folder / stored_filename

        try:
            uploaded_file.save(file_path)
            parsed_data = parse_resume(file_path)

            resume = Resume(
                candidate_name=parsed_data.get("candidate_name") or "Not detected",
                email=parsed_data.get("email") or "Not detected",
                phone=parsed_data.get("phone") or "Not detected",
                skills=parsed_data.get("skills") or "Not detected",
                education=parsed_data.get("education") or "Not detected",
                experience=parsed_data.get("experience") or "Not detected",
                file_name=stored_filename,
            )
            db.session.add(resume)
            db.session.commit()

            flash("Resume uploaded and parsed successfully.", "success")
            return redirect(url_for("resume_results", resume_id=resume.id))
        except ParserError as exc:
            db.session.rollback()
            file_path.unlink(missing_ok=True)
            flash(str(exc), "danger")
        except SQLAlchemyError:
            db.session.rollback()
            file_path.unlink(missing_ok=True)
            flash("The resume was parsed, but saving to the database failed.", "danger")
        except Exception:
            db.session.rollback()
            file_path.unlink(missing_ok=True)
            flash("An unexpected error occurred while processing the resume.", "danger")

        return redirect(url_for("upload_resume"))

    @app.route("/results/<int:resume_id>")
    def resume_results(resume_id: int):
        resume = Resume.query.get_or_404(resume_id)
        return render_template("results.html", resume=resume)

    @app.route("/resumes")
    def all_resumes():
        try:
            resumes = Resume.query.order_by(Resume.uploaded_at.desc()).all()
        except SQLAlchemyError:
            resumes = []
            flash("Could not load parsed resumes from the database.", "danger")
        return render_template("resumes.html", resumes=resumes)

    @app.route("/search")
    def search():
        query = request.args.get("q", "").strip()
        resumes = []

        if query:
            search_term = f"%{query}%"
            try:
                resumes = (
                    Resume.query.filter(
                        or_(
                            Resume.candidate_name.ilike(search_term),
                            Resume.email.ilike(search_term),
                            Resume.phone.ilike(search_term),
                            Resume.skills.ilike(search_term),
                            Resume.education.ilike(search_term),
                            Resume.experience.ilike(search_term),
                            Resume.file_name.ilike(search_term),
                        )
                    )
                    .order_by(Resume.uploaded_at.desc())
                    .all()
                )
            except SQLAlchemyError:
                flash("Search failed because the database could not be queried.", "danger")

        return render_template("search.html", query=query, resumes=resumes)


def make_unique_filename(filename: str, upload_folder: str | Path) -> str:
    stem, ext = os.path.splitext(filename)
    candidate = filename
    counter = 1

    while (Path(upload_folder) / candidate).exists():
        candidate = f"{stem}_{counter}{ext}"
        counter += 1

    return candidate


app = create_app()


if __name__ == "__main__":
    app.run(debug=False)
