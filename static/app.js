const search = document.getElementById("search");                   // Search term
const suggestions = document.getElementById("suggestions");         // Suggestion Block
const selected = document.getElementById("selected");               // Selected from suggestion block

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
        remove.textContent = "Remove";

        remove.onclick = () => {
            delete selected_subjects[id];
            saveSubjects();
            renderSubjects();
        };

        box.appendChild(remove);
        selected.appendChild(box);
    });

    plot();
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
    { key: "cert_percent", name: "Certification rate", color: "#2563eb" },
    { key: "success_percent", name: "Success rate", color: "#16a34a" },
    { key: "performance_percent", name: "Elite rate", color: "#f59e0b" },
    { key: "gold_percent", name: "Gold rate", color: "#8b5cf6" }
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
                color: "#6366f1"
            },
            hovertemplate: "<b>%{x}</b><br>%{y:.2f}<extra></extra>"
        }];

    const heading = isPerformanceProfile
        ? "Key Performance Rates by Course"
        : parameter.selectedOptions[0].text + " Statistics";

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
