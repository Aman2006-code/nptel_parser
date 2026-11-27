import json
import re

import matplotlib.pyplot as plt
import pandas as pd
import requests
from bs4 import BeautifulSoup

from models import db,Course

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
        response = requests.get(url)
        if response.status_code == 200:
            posts = response.json()
            return posts
        else:
            print(f"Error: {response.status_code}")
            return None
    except Exception as e:
        print(f"Error: {e}")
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
        print("No statistical data available for this course on NPTEL.")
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
        print("Corrupt data")
        return None


# To add helper parameters to the subject's stat list (calculated from existing data)
def add_parameters(result, subject, abbr):
    res = result.copy()
    registered = res["Registered"]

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

#
# # To save the list of selected subject as excel sheet
# def save_to_excel(df):
#     calculated_columns = [
#         col
#         for col in df.columns
#         if col not in ["Subject", "Subject Abbreviation"] + header
#     ]
#     columns_order = ["Subject", "Subject Abbreviation"] + header + calculated_columns
#     df = df[columns_order]
#     df = df.round(2)
#
#     df.to_excel("nptel_statistics.xlsx", index=False)
#     print("Statistics saved to nptel_statistics.xlsx")
#
#
# # To plot the data and save as png for chosen subject
#
#
# def plot(df):
#     fig, axes = plt.subplots(nrows=2, ncols=1, figsize=(12, 10))
#     subjects = df["Subject Abbreviation"].tolist()
#     calculated_columns = [
#         col
#         for col in df.columns
#         if col
#         in [
#             "min_mark",
#             "max_mark",
#             "average",
#             "standard_deviation",
#             "cert_percent",
#             "gold_percent",
#             "performance_percent",
#             "success_percent",
#             "score",
#         ]
#     ]
#
#     df.plot(
#         x="Subject",
#         y=calculated_columns,
#         kind="line",
#         marker="o",
#         ax=axes[0],
#         colormap="viridis",
#     )
#     axes[0].set_title(
#         "Calculated Metrics & Score by Subject", fontsize=14, fontweight="bold"
#     )
#     axes[0].set_ylabel("Value", fontsize=12)
#     axes[0].legend(loc="upper right")
#
#     axes[0].tick_params(axis="x", which="both", bottom=False, labelbottom=False)
#     axes[0].set_xlabel("")
#
#     for line in axes[0].lines:
#         for x_val, y_val in zip(line.get_xdata(), line.get_ydata()):
#             idx = int(x_val)
#             if 0 <= idx < len(subjects):
#                 axes[0].annotate(
#                     subjects[idx],
#                     xy=(x_val, y_val),
#                     xytext=(0, 6),
#                     textcoords="offset points",
#                     ha="center",
#                     va="bottom",
#                     fontsize=9,
#                 )
#
#     df.plot(
#         x="Subject",
#         y="standard_deviation",
#         kind="line",
#         marker="o",
#         color="tomato",
#         ax=axes[1],
#         legend=False,
#     )
#     axes[1].set_title("Standard Deviation by Subject", fontsize=14, fontweight="bold")
#     axes[1].set_ylabel("Standard Deviation", fontsize=12)
#
#     axes[1].tick_params(axis="x", which="both", bottom=False, labelbottom=False)
#     axes[1].set_xlabel("")
#
#     for line in axes[1].lines:
#         for x_val, y_val in zip(line.get_xdata(), line.get_ydata()):
#             idx = int(x_val)
#             if 0 <= idx < len(subjects):
#                 axes[1].annotate(
#                     subjects[idx],
#                     xy=(x_val, y_val),
#                     xytext=(0, 6),
#                     textcoords="offset points",
#                     ha="center",
#                     va="bottom",
#                     fontsize=9,
#                 )
#
#     plt.tight_layout()
#     plt.savefig("nptel_plot.png", bbox_inches="tight")
#     print("Plot saved as nptel_plot.png")
#
#
# def save_results(result_list):
#     df = pd.DataFrame(result_list)
#     df.rename(columns={"index": "Subject"}, inplace=True)
#
#     save_to_excel(df)
#     plot(df)
