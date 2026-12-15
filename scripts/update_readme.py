#!/usr/bin/env python3
"""Update the profile README repository table from the GitHub API."""
import json
import os
import urllib.parse
import urllib.request

owner = os.environ["GITHUB_REPOSITORY"].split("/")[0]
repo_name = os.environ["GITHUB_REPOSITORY"].split("/")[1]
token = os.environ["GITHUB_TOKEN"]

url = f"https://api.github.com/users/{urllib.parse.quote(owner)}/repos?per_page=100&sort=updated&type=owner"
request = urllib.request.Request(url, headers={
    "Accept": "application/vnd.github+json",
    "Authorization": f"Bearer {token}",
    "X-GitHub-Api-Version": "2022-11-28",
})
with urllib.request.urlopen(request) as response:
    repos = json.load(response)

def safe(value):
    return (value or "Project under development.").replace("|", r"\|").replace("\r", " ").replace("\n", " ").strip()

rows = []
for repo in repos:
    if repo.get("fork") or repo["name"].lower() == repo_name.lower():
        continue
    rows.append(
        f"| [{repo['name']}]({repo['html_url']}) | "
        f"{safe(repo.get('language') or 'Other')} | {safe(repo.get('description'))} |"
    )
    if len(rows) >= 10:
        break

if not rows:
    rows = ["| No public repositories yet | — | New public projects will appear here. |"]

path = "README.md"
with open(path, encoding="utf-8") as file:
    content = file.read()

start_marker, end_marker = "<!-- PROJECTS:START -->", "<!-- PROJECTS:END -->"
if start_marker not in content or end_marker not in content:
    raise SystemExit("Project markers missing; refusing to modify README.")

start = content.index(start_marker) + len(start_marker)
end = content.index(end_marker)
table = "\n| PROJECT | LANGUAGE | DESCRIPTION |\n|:--|:--:|:--|\n" + "\n".join(rows) + "\n"
content = content[:start] + table + content[end:]

with open(path, "w", encoding="utf-8") as file:
    file.write(content)
