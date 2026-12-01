from flask import jsonify
import utils

course_key = utils.load_file()

def main(subject):
    course, course_id, course_abbr = utils.getSubjectIdAndAbbrivation(
        course_key, False, None
    )
    course_stats = utils.get_course_stats(course_id)
    if course_stats:
        res = utils.average_stat(course_stats)
    else:
        return -1
    if res:
        res = utils.add_parameters(res, course, course_abbr)
        return jsonify(res)
    else:
        return "Not enough Data...Try re-entering the course..."
