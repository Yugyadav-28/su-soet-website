/* Display the current year */
document.getElementById("year").textContent =
    new Date().getFullYear();

/* Website search functionality */
document.getElementById("searchForm")
    .addEventListener("submit", function(event) {

        event.preventDefault();

        const query = document
            .getElementById("searchInput")
            .value.trim()
            .toLowerCase();

        if (query === "") {
            alert("Please enter something to search.");
            return;
        }

        const sections = document.querySelectorAll(
            "main section, footer"
        );

        let found = false;

        sections.forEach(function(section) {
            if (
                !found &&
                section.innerText.toLowerCase().includes(query)
            ) {
                section.scrollIntoView({
                    behavior: "smooth",
                    block: "start"
                });

                found = true;
            }
        });

        if (!found) {
            alert(
                "No matching section found. Try Academics, Dean, or Events."
            );
        }
    });
