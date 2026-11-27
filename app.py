from flask import Flask, jsonify, request
from sqlalchemy import or_, case
from flask.templating import render_template
from models import Course,db
from services.utils import abbrivate_subject, add_parameters, average_stat, get_course_id, get_course_stats, get_courses


app = Flask(__name__)

app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///courses.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db.init_app(app)

course_list = []


with app.app_context():
    db.create_all()
    count = db.session.query(Course).count()
    if count == 0:
        empty_dataBase = True
    else:
        empty_dataBase = False
    if empty_dataBase:
        data = get_courses()
        for (key, values) in data.items():
            for course in values:
                temp = Course(
                    course_id = course['id'],
                    title = key,
                    institute = course['institute']
                )
                course_list.append(temp)

        db.session.add_all(course_list)
        db.session.commit()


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

@app.route('/look_up')
def look_up():
    course_name = request.args.get('course_name', '').strip()
    institute = request.args.get('institute', '').strip()

    course_id = get_course_id(course_name, institute)

    if course_id is None:
        return "Course not found", 404

    stat = get_course_stats(course_id)
    course_abbr = abbrivate_subject(course_name)

    res = average_stat(stat)
    res = add_parameters(res, course_name, course_abbr)

    return res

if __name__ == '__main__':
    app.run(debug=True)
