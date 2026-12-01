const search = document.getElementById("search");                   // Search term
const suggestions = document.getElementById("suggestions");         // Suggestion Block
const selected = document.getElementById("selected");               // Selected from suggestion block
const bulkDialog = document.getElementById("bulk-dialog");
const bulkFile = document.getElementById("bulk-file");
const bulkRows = document.getElementById("bulk-rows");
const bulkStatus = document.getElementById("bulk-status");
const bulkSubmit = document.getElementById("submit-bulk");
const clearSelectedButton = document.getElementById("clear-selected");
const bulkProgress = document.getElementById("bulk-progress");
const bulkProgressTitle = document.getElementById("bulk-progress-title");
const bulkProgressSpinner = document.getElementById("bulk-progress-spinner");
const bulkProgressBar = document.getElementById("bulk-progress-bar");
const bulkProgressPercent = document.getElementById("bulk-progress-percent");
const bulkProgressSummary = document.getElementById("bulk-progress-summary");
const bulkProgressLatest = document.getElementById("bulk-progress-latest");
const bulkCloseButton = document.getElementById("close-bulk-dialog");
const bulkCancelButton = document.getElementById("cancel-bulk-dialog");
const bulkAddRowButton = document.getElementById("add-bulk-row");
const MAX_BULK_ROWS = 100;
let isBulkImporting = false;

// Load saved subjects
const selected_subjects = JSON.parse(
    localStorage.getItem("selected_subjects") || "{}"
);

function saveSubjects() {
    localStorage.setItem(
        "selected_subjects",
        JSON.stringify(selected_subjects)
    );
}

function getBulkEntries() {
    return Array.from(bulkRows.querySelectorAll("tr")).map(row => {
        const inputs = row.querySelectorAll("input");
        return {
            name: inputs[0].value.trim(),
            institute: inputs[1].value.trim()
        };
    });
}

function updateBulkSubmitState() {
    bulkSubmit.disabled = isBulkImporting || !getBulkEntries().some(
        entry => entry.name || entry.institute
    );
}

function updateBulkProgress(processed, total, found, added, alreadySelected, failed) {
    const percent = total ? Math.round((processed / total) * 100) : 100;
    bulkProgressBar.value = percent;
    bulkProgressPercent.textContent = `${percent}%`;
    bulkProgressSummary.textContent =
        `${processed}/${total} checked, ${found} found, ${added} added, ` +
        `${alreadySelected} already selected, ${failed} failures`;
}

function setBulkImporting(importing) {
    isBulkImporting = importing;
    bulkDialog.setAttribute("aria-busy", String(importing));
    bulkFile.disabled = importing;
    bulkCloseButton.disabled = importing;
    bulkCancelButton.disabled = importing;
    bulkAddRowButton.disabled = importing;
    bulkRows.querySelectorAll("input, button").forEach(control => {
        control.disabled = importing;
    });
}

function setBulkStatus(message, isError = false) {
    bulkStatus.textContent = message;
    bulkStatus.setAttribute("data-error", String(isError));
}

function addBulkRow(course = {}) {
    if (bulkRows.children.length >= MAX_BULK_ROWS) {
        setBulkStatus(`You can add up to ${MAX_BULK_ROWS} courses at a time.`, true);
        return;
    }

    const row = document.createElement("tr");
    const nameCell = document.createElement("td");
    const nameInput = document.createElement("input");
    nameInput.type = "text";
    nameInput.maxLength = 255;
    nameInput.placeholder = "Course name";
    nameInput.value = course.name || "";
    nameInput.setAttribute("aria-label", "Course name");
    nameCell.appendChild(nameInput);

    const instituteCell = document.createElement("td");
    const instituteField = document.createElement("div");
    instituteField.className = "bulk-institute-field";
    const instituteInput = document.createElement("input");
    instituteInput.type = "text";
    instituteInput.maxLength = 255;
    instituteInput.placeholder = "Institute offering";
    instituteInput.value = course.institute || "";
    instituteInput.setAttribute("aria-label", "Institute offering");

    const removeRow = document.createElement("button");
    removeRow.type = "button";
    removeRow.className = "bulk-remove-row";
    removeRow.textContent = "×";
    removeRow.setAttribute("aria-label", "Remove this row");
    removeRow.onclick = () => {
        row.remove();
        updateBulkSubmitState();
    };

    instituteField.append(instituteInput, removeRow);
    instituteCell.appendChild(instituteField);
    row.append(nameCell, instituteCell);
    row.querySelectorAll("input").forEach(input => {
        input.addEventListener("input", updateBulkSubmitState);
    });
    bulkRows.appendChild(row);
    updateBulkSubmitState();
}

function closeBulkDialog() {
    if (isBulkImporting) return;

    bulkDialog.close();
    bulkRows.replaceChildren();
    bulkFile.value = "";
    bulkStatus.textContent = "";
    bulkStatus.removeAttribute("data-error");
    bulkSubmit.textContent = "Find and add courses";
    bulkSubmit.disabled = true;
    bulkProgress.hidden = true;
    bulkProgress.setAttribute("aria-busy", "false");
    bulkProgressTitle.textContent = "Import progress";
    bulkProgressSpinner.hidden = true;
    bulkProgressBar.value = 0;
    bulkProgressPercent.textContent = "0%";
    bulkProgressSummary.textContent = "0 of 0 checked, 0 found, 0 failures";
    bulkProgressLatest.hidden = true;
    bulkProgressLatest.textContent = "";
}

async function parseBulkFile() {
    const file = bulkFile.files[0];
    if (!file) return;

    const formData = new FormData();
    formData.append("file", file);
    bulkSubmit.disabled = true;
    setBulkStatus("Reading attachment...");

    try {
        const response = await fetch("/parse_upload", {
            method: "POST",
            body: formData
        });
        const result = await response.json().catch(() => ({}));
        if (!response.ok) {
            throw new Error(result.error || "Unable to read this attachment.");
        }

        bulkRows.replaceChildren();
        result.courses.forEach(addBulkRow);
        setBulkStatus(`Loaded ${result.courses.length} course rows. Review them before adding.`);
    } catch (error) {
        setBulkStatus(error.message, true);
    } finally {
        bulkFile.value = "";
        updateBulkSubmitState();
    }
}

async function importBulkCourses() {
    const entries = getBulkEntries().filter(entry => entry.name || entry.institute);
    if (entries.length === 0) {
        setBulkStatus("Enter or upload at least one course.", true);
        return;
    }
    if (entries.length > MAX_BULK_ROWS) {
        setBulkStatus(`You can add up to ${MAX_BULK_ROWS} courses at a time.`, true);
        return;
    }
    if (entries.some(entry => !entry.name || !entry.institute)) {
        setBulkStatus("Complete both the course name and institute for every row.", true);
        return;
    }

    setBulkImporting(true);
    bulkSubmit.disabled = true;
    bulkSubmit.textContent = "Looking up courses...";
    setBulkStatus(`Checking ${entries.length} course rows...`);
    bulkProgress.hidden = false;
    bulkProgress.setAttribute("aria-busy", "true");
    bulkProgressTitle.textContent = "Finding courses...";
    bulkProgressSpinner.hidden = false;
    bulkProgressLatest.hidden = true;
    bulkProgressLatest.textContent = "";

    const failed = [];
    let processed = 0;
    let found = 0;
    let added = 0;
    let alreadySelected = 0;
    updateBulkProgress(processed, entries.length, found, added, alreadySelected, failed.length);

    for (const entry of entries) {
        try {
            const matchResponse = await fetch(
                `/match_course?title=${encodeURIComponent(entry.name)}&institute=${encodeURIComponent(entry.institute)}`
            );
            const matchResult = await matchResponse.json().catch(() => ({}));
            if (matchResponse.status === 404) {
                failed.push({
                    ...entry,
                    error: matchResult.error || "No exact course and institute match."
                });
                continue;
            }
            if (!matchResponse.ok) {
                failed.push({
                    ...entry,
                    error: matchResult.error || `Course matching failed (HTTP ${matchResponse.status}).`
                });
                continue;
            }

            const course = matchResult;
            found += 1;
            const id = String(course.course_id);
            if (selected_subjects[id]) {
                alreadySelected += 1;
                continue;
            }

            const statsResponse = await fetch(`/look_up/${encodeURIComponent(id)}`);
            const statsResult = await statsResponse.json().catch(() => ({}));
            if (!statsResponse.ok) {
                failed.push({
                    ...entry,
                    error: statsResult.error || "Course statistics could not be loaded."
                });
                continue;
            }

            const data = statsResult;
            if (!data || typeof data !== "object" || data.error) {
                failed.push({ ...entry, error: "Course statistics are unavailable." });
                continue;
            }

            selected_subjects[id] = {
                name: course.title,
                institute: course.institute,
                data
            };
            added += 1;
        } catch (error) {
            failed.push({ ...entry, error: error.message || "Request failed." });
        } finally {
            processed += 1;
            updateBulkProgress(
                processed,
                entries.length,
                found,
                added,
                alreadySelected,
                failed.length
            );
            if (failed.length > 0) {
                const latestFailure = failed[failed.length - 1];
                bulkProgressLatest.textContent =
                    `Latest issue: ${latestFailure.name}: ${latestFailure.error}`;
                bulkProgressLatest.hidden = false;
            }
        }
    }

    if (added > 0) {
        saveSubjects();
        renderSubjects();
    }

    bulkRows.replaceChildren();
    failed.forEach(addBulkRow);
    const summary = `${added} added; ${alreadySelected} already selected; ${failed.length} need correction.`;
    const failureDetails = failed.slice(0, 3).map(
        entry => `${entry.name}: ${entry.error}`
    );
    const moreFailures = failed.length > failureDetails.length
        ? `; and ${failed.length - failureDetails.length} more`
        : "";
    setBulkStatus(
        failed.length
            ? `${summary} ${failureDetails.join("; ")}${moreFailures}`
            : summary,
        failed.length > 0
    );
    setBulkImporting(false);
    bulkProgress.setAttribute("aria-busy", "false");
    bulkProgressTitle.textContent = "Import complete";
    bulkProgressSpinner.hidden = true;
    bulkSubmit.textContent = "Find and add courses";
    updateBulkSubmitState();
}

// Loads the data base info
function renderSubjects() {
    selected.innerHTML = "";

    Object.entries(selected_subjects).forEach(([id, subject]) => {
        const box = document.createElement("div");
        box.className = "subject";

        const details = document.createElement("div");
        details.className = "subject-details";

        const name = document.createElement("h3");
        name.textContent = subject.name;

        const metadata = document.createElement("p");
        metadata.textContent = `${subject.institute} - ID ${id}`;

        details.append(name, metadata);
        box.appendChild(details);

        const remove = document.createElement("button");
        remove.className = "subject-remove";
        remove.textContent = "×";
        remove.setAttribute("aria-label", `Remove ${subject.name}`);
        remove.title = `Remove ${subject.name}`;

        remove.onclick = () => {
            delete selected_subjects[id];
            saveSubjects();
            renderSubjects();
        };

        box.appendChild(remove);
        selected.appendChild(box);
    });

    if (Object.keys(selected_subjects).length === 0) {
        selected.textContent = "Search for a course to add it here.";
        selected.className = "subject-grid empty-subjects";
    } else {
        selected.className = "subject-grid";
    }
    clearSelectedButton.disabled = Object.keys(selected_subjects).length === 0;

    plot();
}

function clearSelectedSubjects() {
    Object.keys(selected_subjects).forEach(id => {
        delete selected_subjects[id];
    });
    saveSubjects();
    renderSubjects();
}

// Searching the typed input
search.addEventListener("input", async () => {

    const query = search.value.trim();
    suggestions.innerHTML = "";

    if (query.length < 2) return;

// Search Suggestion function
    const response = await fetch(
        `/suggest?q=${encodeURIComponent(query)}`
    );

    const courses = await response.json();

    courses.forEach(course => {

        const item = document.createElement("div");
        item.className = "suggestion";
        item.textContent = course.title + " - " + course.institute;

        item.onclick = async () => {

            const id = course.course_id;

            if (selected_subjects[id]) return;

            // Loads the complete statistical data of a selected course from drop down list of suggestions.
            const response = await fetch(`/look_up/${id}`);

            if (!response.ok) {
                alert("Course not found");
                return;
            }

            const data = await response.json();

            // Title, Institute and data are saved as sets in local storage
            selected_subjects[id] = {
                name: course.title,
                institute: course.institute,
                data: data
            };

            saveSubjects();
            renderSubjects();

            search.value = "";
            suggestions.innerHTML = "";
        };

        suggestions.appendChild(item);
    });
});


// Plot


const parameter = document.getElementById("parameter");
const statisticControl = document.getElementById("statistic-control");
const barChartToggle = document.getElementById("bar-chart-toggle");
const lineChartToggle = document.getElementById("line-chart-toggle");
let isPerformanceProfile = false;

// Metrics that represent counts
const countMetrics = new Set([
    "Certified", "Elite", "Enrolled", "Gold",
    "Participation", "Registered", "Silver",
    "Success", "Toppers"
]);

// Metrics that represent percentages
const percentMetrics = new Set([
    "cert_percent", "gold_percent",
    "success_percent", "performance_percent"
]);

const keyPerformanceMetrics = [
    { key: "cert_percent", name: "Certification rate", color: "#b4493b" },
    { key: "success_percent", name: "Success rate", color: "#5f7f65" },
    { key: "performance_percent", name: "Elite rate", color: "#c58a27" },
    { key: "gold_percent", name: "Gold rate", color: "#397c78" }
];

function getPlotData() {
    const subjects = Object.values(selected_subjects);

    const names = subjects.map(subject => subject.name);

    const values = subjects.map(
        subject => Number(subject.data[parameter.value])
    );

    return { names, values };
}

function getKeyPerformanceData() {
    const subjects = Object.values(selected_subjects);

    return keyPerformanceMetrics.map(metric => ({
        x: subjects.map(subject => subject.name),
        y: subjects.map(subject => {
            const rawValue = subject.data[metric.key];
            const value = Number(rawValue);
            return rawValue !== null && rawValue !== undefined && Number.isFinite(value)
                ? value : null;
        }),
        type: "scatter",
        mode: "lines+markers",
        name: metric.name,
        line: {
            color: metric.color,
            width: 2
        },
        marker: {
            color: metric.color,
            size: 7
        },
        hovertemplate: `<b>%{x}</b><br>${metric.name}: %{y:.1f}%<extra></extra>`
    }));
}

function plot() {
    const result = getPlotData();

    const data = isPerformanceProfile
        ? getKeyPerformanceData()
        : [{
            x: result.names,
            y: result.values,
            type: "bar",
            marker: {
                color: "#b4493b"
            },
            hovertemplate: "<b>%{x}</b><br>%{y:.2f}<extra></extra>"
        }];

    const heading = isPerformanceProfile
        ? "Key Performance Rates by Course"
        : parameter.value === "score"
            ? "Course Fit Index"
            : `${parameter.selectedOptions[0].text} by Course`;

    const isPercent = isPerformanceProfile || percentMetrics.has(parameter.value);

    const layout = {
        height: 450,

        title: {
            text: heading,
            font: {
                size: 20,
                color: "#1e293b"
            },
            x: 0.02,
            xanchor: "left"
        },

        font: {
            family: "Arial",
            color: "#334155"
        },

        xaxis: {
            title: "Subjects",
            tickangle: -30,
            tickfont: {
                size: 11,
                color: "#475569"
            },
            automargin: true
        },

        yaxis: {
            title: {
                text: isPercent ? "Percentage (%)" : "Value",
                font: {
                    size: 12,
                    color: "#475569"
                },
                standoff: 8
            },

            tickfont: {
                size: 10,
                color: "#64748b"
            },

            tickformat: countMetrics.has(parameter.value)
                ? "~s" : ".1f",

            ticksuffix: isPercent ? "%" : "",
            rangemode: "tozero",
            gridcolor: "#e2e8f0",
            automargin: true
        },

        margin: {
            b: 130,
            l: 60,
            r: 30,
            t: 70
        },

        showlegend: isPerformanceProfile,
        legend: {
            orientation: "v",
            x: 0.99,
            xanchor: "right",
            y: 0.99,
            yanchor: "top",
            bgcolor: "rgba(255, 255, 255, 0.85)",
            bordercolor: "#e2e8f0",
            borderwidth: 1,
            font: {
                size: 10,
                color: "#475569"
            }
        },

        plot_bgcolor: "#ffffff",
        paper_bgcolor: "#ffffff"
    };

    if (isPerformanceProfile) {
        layout.yaxis.title.text = "Performance rate (%)";
        layout.yaxis.tickformat = ".1f";
    }

    const config = {
        responsive: true,
        displaylogo: false
    };

    Plotly.react("plot", data, layout, config);
}

function setChartType(showPerformanceProfile) {
    isPerformanceProfile = showPerformanceProfile;
    statisticControl.hidden = isPerformanceProfile;
    barChartToggle.setAttribute("aria-pressed", String(!isPerformanceProfile));
    lineChartToggle.setAttribute("aria-pressed", String(isPerformanceProfile));
    plot();
}

// Initial rendering
renderSubjects();

// Update when dropdown changes
parameter.addEventListener("change", plot);
barChartToggle.addEventListener("click", () => setChartType(false));
lineChartToggle.addEventListener("click", () => setChartType(true));

document.getElementById("open-bulk-upload").addEventListener("click", () => {
    if (bulkRows.children.length === 0) addBulkRow();
    bulkDialog.showModal();
});
bulkCloseButton.addEventListener("click", closeBulkDialog);
bulkCancelButton.addEventListener("click", closeBulkDialog);
bulkAddRowButton.addEventListener("click", () => addBulkRow());
document.getElementById("submit-bulk").addEventListener("click", importBulkCourses);
bulkFile.addEventListener("change", parseBulkFile);
clearSelectedButton.addEventListener("click", clearSelectedSubjects);
bulkDialog.addEventListener("cancel", event => {
    if (isBulkImporting) event.preventDefault();
});
