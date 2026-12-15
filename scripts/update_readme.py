#!/usr/bin/env python3
"""Refresh the README project table using the GitHub REST API."""
import json
import os
import urllib.request

owner = os.environ["GITHUB_REPOSITORY"].split("/")[0]
token = os.environ["GITHUB_TOKEN"]
profile_repo = os.environ["GITHUB_REPOSITORY"].split("/")[1]
readme_path = "README.md"

request = urllib.request.Request(
    f"https://api.github.com/users/{owner}/repos?per_page=100&sort=updated&type=owner",
    headers={
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {token}",
        "X-GitHub-Api-Version": "2022-11-28",
    },
)
with urllib.request.urlopen(request) as response:
    repos = json.load(response)

def clean(value):
    return (value or "Project under development.").replace("|", r"\|").replace("\n", " ").strip()

rows = []
for repo in repos:
    if repo.get("fork") or repo["name"].lower() == profile_repo.lower():
        continue
    name = repo["name"]
    url = repo["html_url"]
    language = clean(repo.get("language") or "Other")
    description = clean(repo.get("description"))
    rows.append(f"| [{name}]({url}) | {language} | {description} |")
    if len(rows) == 8:
        break

if not rows:
    rows = ["| No public projects found yet | — | New projects will appear here automatically. |"]

with open(readme_path, encoding="utf-8") as file:
    content = file.read()

start_marker = "<!-- PROJECTS:START -->"
end_marker = "<!-- PROJECTS:END -->"
if start_marker not in content or end_marker not in content:
    raise SystemExit("README project markers are missing; refusing to overwrite content.")

start = content.index(start_marker) + len(start_marker)
end = content.index(end_marker)
table = "\n| PROJECT | STACK | WHAT IT DOES |\n|:--|:--:|:--|\n" + "\n".join(rows) + "\n"
updated = content[:start] + table + content[end:]

if updated != content:
    with open(readme_path, "w", encoding="utf-8") as file:
        file.write(updated)
