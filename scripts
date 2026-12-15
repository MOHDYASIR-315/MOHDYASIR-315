
import json
import urllib.request
from pathlib import Path

USERNAME = "MOHDYASIR-315"
README = Path("README.md")

START = "<!-- PROJECTS:START -->"
END = "<!-- PROJECTS:END -->"


def fetch_repositories():
    url = (
        f"https://api.github.com/users/{USERNAME}"
        "/repos?sort=updated&per_page=100&type=owner"
    )

    request = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": USERNAME
        }
    )

    with urllib.request.urlopen(request) as response:
        return json.loads(response.read())


def generate_projects(repositories):
    repositories = [
        repo for repo in repositories
        if not repo["fork"] and not repo["archived"]
    ]

    repositories.sort(
        key=lambda repo: repo["updated_at"],
        reverse=True
    )

    output = [
        "### ⚡ Automatically Updated Projects",
        "",
        "| Project | Language | Description |",
        "|---|---|---|"
    ]

    for repo in repositories[:6]:
        name = repo["name"]
        language = repo["language"] or "Exploring"
        description = (
            repo["description"] or "Project under development."
        ).replace("|", "\\|").replace("\n", " ")

        output.append(
            f"| [{name}]({repo['html_url']}) "
            f"| {language} | {description} |"
        )

    if not repositories:
        output.append(
            "| Coming soon | Python | "
            "Building practical projects. |"
        )

    return "\n".join(output)


def update_readme(projects):
    content = README.read_text(encoding="utf-8")

    if START not in content or END not in content:
        raise ValueError("Project markers missing from README!")

    before, remaining = content.split(START, 1)
    _, after = remaining.split(END, 1)

    updated = (
        before
        + START + "\n"
        + projects + "\n"
        + END
        + after
    )

    README.write_text(updated, encoding="utf-8")


if __name__ == "__main__":
    repositories = fetch_repositories()
    projects = generate_projects(repositories)
    update_readme(projects)

    print("🔥 Dynamic README updated successfully!")
