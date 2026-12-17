import os
import json
from pathlib import Path

from flask import Flask, jsonify, request
from sqlalchemy import or_, case, func
from flask.templating import render_template
from models import Course, db
from services.utils import (
    abbrivate_subject,
    add_parameters,
    average_stat,
    get_course_stats,
    get_courses
)
from services.upload_parser import MAX_UPLOAD_BYTES, parse_course_upload

app = Flask(__name__)

app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get(
    "DATABASE_URL", "sqlite:///courses.db"
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_BYTES + 64 * 1024

db.init_app(app)


def initialize_catalog():
    os.makedirs(app.instance_path, exist_ok=True)
    db.create_all()

    count = db.session.query(Course).count()
    if count:
        return 0

    snapshot = Path(app.root_path) / "courses.json"

    with snapshot.open(encoding="utf-8") as f:
   	 data = json.load(f)

    course_list = [
        Course(
            course_id=str(course["id"]),
            title=title,
            institute=course["institute"],
        )
        for title, courses in data.items()
        for course in courses
    ]
    if not course_list:
        raise ValueError("The NPTEL course catalog is empty.")

    db.session.add_all(course_list)
    db.session.commit()
    return len(course_list)



@app.cli.command("init-catalog")
def init_catalog_command():
    """Create the database and load the NPTEL course catalog if empty."""
    added = initialize_catalog()
    if added:
        print(f"Loaded {added} courses.")
    else:
        print("The course catalog is already initialized.")


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/suggest')
def suggest():
    query = request.args.get('q', '').strip()

    if len(query) < 2:
        return jsonify([])

    courses = (
        Course.query
        .filter(
            or_(
                Course.title.ilike(f"%{query}%"),
                Course.institute.ilike(f"%{query}%")
            )
        )
        .order_by(
            case(
                (Course.title.ilike(f"{query}%"), 0),
                else_=1
            ),
            Course.title.asc()
        )
        .limit(10)
        .all()
    )

    return jsonify([
        {
            "title": course.title,
            "institute": course.institute,
            "course_id": course.course_id
        }
        for course in courses
    ])


@app.route('/parse_upload', methods=['POST'])
def parse_upload():
    upload = request.files.get("file")
    if upload is None or not upload.filename:
        return jsonify({"error": "Choose a file to upload."}), 400

    try:
        courses = parse_course_upload(upload.filename, upload.read())
    except ValueError as error:
        return jsonify({"error": str(error)}), 400

    return jsonify({"courses": courses})


@app.route('/match_course')
def match_course():
    title = request.args.get("title", "").strip()
    institute = request.args.get("institute", "").strip()
    if not title or not institute:
        return jsonify({"error": "Course name and institute are required."}), 400

    course = (
        Course.query
        .filter(
            func.lower(Course.title) == title.lower(),
            func.lower(Course.institute) == institute.lower()
        )
        .order_by(Course.course_id.asc())
        .first()
    )
    if course is None:
        if Course.query.first() is None:
            return jsonify({
                "error": "The course catalog is empty. Run `flask --app app init-catalog`."
            }), 503
        return jsonify({"error": "No exact course and institute match."}), 404

    return jsonify({
        "title": course.title,
        "institute": course.institute,
        "course_id": course.course_id
    })


@app.errorhandler(413)
def request_entity_too_large(_error):
    return jsonify({"error": "Files must be 5 MB or smaller."}), 413


@app.route('/look_up/<course_id>')
def look_up(course_id):

    course = Course.query.filter_by(course_id=course_id).first()

    if course is None:
        return jsonify({"error": "Course not found"}), 404

    stat = get_course_stats(course_id)
    if stat is None:
        return jsonify({"error": "Course statistics are unavailable."}), 502

    course_abbr = abbrivate_subject(course.title)

    try:
        res = average_stat(stat)
        if res is None:
            return jsonify({"error": "Course statistics are unavailable."}), 502
        res = add_parameters(res, course.title, course_abbr)
    except (KeyError, TypeError, ValueError, ZeroDivisionError):
        app.logger.warning("Invalid statistics returned for course %s.", course_id)
        return jsonify({"error": "Course statistics are unavailable."}), 502

    return jsonify(res)


if __name__ == '__main__':
    debug = os.environ.get("FLASK_DEBUG", "").lower() in {"1", "true", "yes"}
    app.run(debug=debug)
