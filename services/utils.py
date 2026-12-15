import logging
import re

import pandas as pd
import requests
from bs4 import BeautifulSoup
import json
from urllib.parse import urlparse, parse_qs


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
    url = "https://nptel.ac.in/courses"

    response = requests.get(url, timeout=30)
    response.raise_for_status()

    soup = BeautifulSoup(response.content, "html.parser")

    # Extract structured course catalogue
    script = soup.find("script", id="catalogue-data")

    if script is None:
        raise ValueError("NPTEL catalogue-data not found")

    records = json.loads(script.get_text())

    if not isinstance(records, list) or not records:
        raise ValueError("NPTEL course catalogue is empty")

    # Extract institute ID-to-name mapping from filters
    institutes = {0: "Unknown Institute"}

    for link in soup.find_all("a", href=True):
        params = parse_qs(
            urlparse(link["href"]).query
        )

        values = params.get("institute", [])

        if len(values) != 1 or not values[0].isdigit():
            continue

        institute_id = int(values[0])
        label = link.get_text(" ", strip=True)

        # Remove the course count at the end
        name = re.sub(r"\s*[\d,]+$", "", label).strip()

        if name:
            institutes.setdefault(institute_id, name)

    if not institutes:
        raise ValueError("Institute mapping not found")

    course_map = {}
    seen = set()
    missing_institutes = set()

    for record in records:
        course_id, title, _, institute_id = record[:4]

        if course_id in seen:
            continue

        seen.add(course_id)

        title = title.removeprefix("NOC:").strip()
        institute = institutes.get(institute_id)

        if institute is None:
            missing_institutes.add(institute_id)
            continue

        course_map.setdefault(title, []).append({
            "id": str(course_id),
            "institute": institute
        })

    if missing_institutes:
        raise ValueError(
            f"Unmapped institute IDs: {missing_institutes}"
        )

    if not course_map:
        raise ValueError("Course data is empty")

    logger.info(
        "Loaded %s courses across %s institutes",
        sum(len(courses) for courses in course_map.values()),
        len(institutes)
    )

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
    url = f"https://nptel.ac.in/courses/{course_id}?tab=stats"

    try:
        response = requests.get(url, timeout=20)
        response.raise_for_status()

        soup = BeautifulSoup(response.content, "html.parser")

        aliases = {
            "timeline": "Timeline",
            "course id": "noc_courseid",
            "minimum mark": "min_mark",
            "maximum mark": "max_mark",
            "average": "average",
            "standard deviation": "standard_deviation",
        }

        aliases.update({
            name.lower(): name for name in header
        })

        required = set(header) | {
            "Timeline", "noc_courseid"
        }

        for table in soup.find_all("table"):
            rows = table.find_all("tr")

            if not rows:
                continue

            columns = [
                cell.get_text(" ", strip=True).lower()
                for cell in rows[0].find_all(["th", "td"])
            ]

            columns = [
                aliases.get(col, col) for col in columns
            ]

            if not required.issubset(columns):
                continue

            records = []

            for row in rows[1:]:
                cells = [
                    cell.get_text(" ", strip=True)
                    for cell in row.find_all("td")
                ]

                if len(cells) != len(columns):
                    continue

                record = dict(zip(columns, cells))

                try:
                    for key in header:
                        record[key] = float(
                            record[key].replace(",", "")
                        )
                except ValueError:
                    continue

                records.append({
                    key: record[key] for key in required
                })

            if records:
                return {
                    "data": [{
                        "run_wise_stats": records
                    }]
                }

        logger.warning(
            "No statistics table found for course %s",
            course_id
        )
        return None

    except (requests.RequestException, ValueError) as error:
        logger.warning(
            "Unable to load statistics for course %s: %s",
            course_id, error
        )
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
