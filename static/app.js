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
        // For Subject Title,ID and Institute
        const box = document.createElement("div");
        box.className = "subject";

        box.innerHTML = `
            <h3>${subject.name}</h3>
            <p>Subject ID: ${id}</p>
            <p>Institute: ${subject.institute}</p>
        `;

      // For displaying statistical data about respective subjects
        const data = document.createElement("pre");
        data.textContent = JSON.stringify(subject.data, null, 2);

        const remove = document.createElement("button");
        remove.textContent = "Remove";

        remove.onclick = () => {
            delete selected_subjects[id];
            saveSubjects();
            renderSubjects();
        };

        box.appendChild(data);
        box.appendChild(remove);
        selected.appendChild(box);
    });
}

renderSubjects();

// Searching the typed input
search.addEventListener("input", async () => {

    const query = search.value.trim();
    suggestions.innerHTML = "";

    if (query.length < 2) return;

    // Look up for Course ID & Institute offering the course from the iput keyword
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
