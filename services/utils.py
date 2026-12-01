import logging
import re

import pandas as pd
import requests
from bs4 import BeautifulSoup

from models import Course

logger = logging.getLogger(__name__)

# For Excel
header = [
    "Enrolled",
    "Registered",
    "Certified",
    "Gold",
    "Silver",
    "Elite",
    "Success",
    "Participation",
    "Toppers",
    "max_mark",
    "min_mark",
    "average",
    "standard_deviation",
]


def get_courses():
    res = requests.get("https://nptel.ac.in/courses/", timeout=20)
    res.raise_for_status()

    soup = BeautifulSoup(res.content, "html.parser")
    content = soup.find("script")

    if not content:
        raise ValueError("Unable to find course data script")

    pattern = r'id:(\d+),\s*title:"([^"]+)".*?instituteName:"([^"]+)"'
    pairs = re.findall(pattern, content.text)

    if not pairs:
        raise ValueError("Course data is empty")

    course_map = {}

    for course_id, title, institute in pairs:
        title = title.replace("NOC:", "").strip()
        course_map.setdefault(title, []).append({
            "id": int(course_id),
            "institute": institute
        })
    return course_map


def load_data_from_db(course_name):
    courses = Course.query.filter_by(
        title=course_name
    ).order_by(
        Course.course_id
    ).all()

    return [
        {
            "id": course.course_id,
            "institute": course.institute
        }
        for course in courses
    ]

def abbrivate_subject(subject_name):
    words = [
        w
        for w in subject_name.split()
        if w.lower() not in ["and", "to", "for", "of", "in"]
    ]
    if len(words) >= 2:
        return "".join([word[0].upper() for word in words])
    else:
        return subject_name


def get_course_stats(course_id):
    url = f"https://nptel.ac.in/api/stats/{course_id}"
    try:
        response = requests.get(url, timeout=20)
        response.raise_for_status()
        return response.json()
    except (requests.RequestException, ValueError) as error:
        logger.warning("Unable to load statistics for course %s: %s", course_id, error)
        return None


def get_course_id(course_name, institute):
    course = Course.query.filter_by(
        title=course_name,
        institute=institute
    ).first()

    return course.course_id if course else None


# For calculating the mean in case of data from multiple years available
def average_stat(stat):
    if not stat.get("data") or len(stat["data"]) == 0:
        logger.info("No statistical data available for this course on NPTEL.")
        return None
    # Cleaning
    course_stats = stat["data"][0]["run_wise_stats"]
    # Mean calculation
    df = pd.DataFrame(course_stats)
    df = df.drop(columns=["Timeline", "noc_courseid"]).astype(float)
    df = df.mean().to_dict()
    if df:
        return df
    else:
        logger.warning("NPTEL returned an empty statistics table.")
        return None


# To add helper parameters to the subject's stat list (calculated from existing data)
def add_parameters(result, subject, abbr):
    res = result.copy()
    registered = res["Registered"]
    if registered <= 0:
        raise ValueError("Registered learner count must be greater than zero.")

    res["cert_percent"] = (res["Certified"] / registered) * 100
    res["gold_percent"] = (res["Gold"] / registered) * 100
    res["performance_percent"] = ((res["Elite"]) / registered) * 100
    res["success_percent"] = ((res["Success"] + res["Elite"]) / registered) * 100

    base_score = (
        (res["cert_percent"] * 0.85)
        + (res["performance_percent"] * 0.70)
        + (res["gold_percent"] * 0.50)
        + (res["average"] * 1.00)
    )

    std_dev_penalty = res["standard_deviation"] * 1.5
    enrollment_penalty = min(20, res["Enrolled"] * 0.005)
    final_score = base_score - std_dev_penalty - enrollment_penalty
    res["score"] = max(0, round(final_score, 2))
    res["Subject Abbreviation"] = abbr
    res["Subject"] = subject

    return res
