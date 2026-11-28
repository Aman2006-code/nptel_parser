
const search = document.getElementById("search");
const suggestions = document.getElementById("suggestions");
const selected = document.getElementById("selected");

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

function renderSubjects() {
    selected.innerHTML = "";

    Object.entries(selected_subjects).forEach(([id, subject]) => {

        const box = document.createElement("div");
        box.className = "subject";

        box.innerHTML = `
            <h3>${subject.name}</h3>
            <p>Subject ID: ${id}</p>
            <p>Institute: ${subject.institute}</p>
        `;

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

search.addEventListener("input", async () => {

    const query = search.value.trim();
    suggestions.innerHTML = "";

    if (query.length < 2) return;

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

            const response = await fetch(`/look_up/${id}`);

            if (!response.ok) {
                alert("Course not found");
                return;
            }

            const data = await response.json();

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
