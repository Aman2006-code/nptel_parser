# NPTEL Statistics String Parser

## The Problem
It was that time of the semester when I had to choose an NPTEL course for my institute elective. I decided to analyze existing courses using the statistics available on the NPTEL site to find the best option for grading. 

However, copying the tabular data from the site strips away all formatting, resulting in a single, unbroken string of digits containing everything from total enrollment and certification levels to max/min marks, averages, and standard deviations. The objective of this project is to scrap data from NPTEL webpage and get statistics using api calls and analyse various parameters for multiple subjects of interests through a plot and make the ideal elective choice.

## Overview
This repository contains a Python script designed to automatically parse and reconstruct the original statistical columns from the NPTEL webpage and make suitable calculations to plot a graph to give a fair idea of subjects.

## Features
*   **Course id mapping:** Maps the input course with its respective course id obtained by scrapping the courses page of NPTEL website.
*   **Automated Data Extraction:** Get the statistical data of the inputed course from NPTEL database by employing api calls using the course id.
*   **Parameter calculation:** Various mathematical parameters (multiple ratios and a final score) are calculated from the hence obtained data.
*   **Graph plotting:** The calculated parameters are employed to plot a graph for better picture of all courses concerned

## How It Works
The script works with both manual input and bulk doc input. For doc input the subject names should be seperated by new lines.
1. **Source data** : For the very first running of the script, it writes the details of every course, course id and institute offering the course into a json file scrapped from NPTEL official website. To update with the latest details just delete the '*courses.json*' file and run the script.
2. **Input** : It either assumes bulk txt input or manual one by one input. For txt input each line is treated as a subject name (same goes with manual input)
3. **Mapping to course data** : Each subject is mapped with its name in the courses.json to find the course id in case of multiple courses the script promt to user input of institute id for identification
4. **Data extraction** : The statistics data is extracted from NPTEL database using api calls using the respective *course id* and added to a list of results
5. **Parameter calculation** : The extracted stastics are employed to calculate other mathematical parameters and a weighted score.
6. **Excel addition** : on completion of input data the result list is populated with courses with their statistics properly mapped, this is added to an excel sheet
7. **Plotting** : Relevant mathematical parameters from the stored list is used to plot for each subject.


## Usage

### 0. Pre-Requisites
After forking the repo get a python virtual enviornment and install the pre requisites by running:
```bash
pip install -r requirements.txt
```

### 1. Execution

Run the script in your terminal environment. It will prompt you to enter the raw, unformatted string copied from the NPTEL statistics page:

```bash
python nptel_parser.py
```

### 2. Input format
```text
Do you have a subject list in .txt format ? (Y/n): 
```
**IF NO Script will proceed to promt manual input**
NOTE : If yes the script will look for any *subject.txt* files in the directory if found it will proceed with it and after processing it will promt to ask whether you have more subjects to add
```text
Do you want to add more subjects? (y/N): 
```
if No it will proceed to give output if Yes it will proceed to get input

### 3. Manual Input

```text
Enter Subject: Principles Of Economics
```
After the script processes...
```text
Do you want to add another subject? (Y/n): 
Y -> for adding more subjects
n -> gives the final output
```

### 4. Output

The script maps the extracted variables and outputs an excel file.
It also calculates parameters for analyses and outputs a graph in png format.
