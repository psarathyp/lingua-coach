"""Add an entry for a merged pull request to the changelog section of README.md.

Run by .github/workflows/changelog.yml. All PR details come in through
environment variables, so nothing typed in a PR title or description is
ever executed as code.
"""

import os
import subprocess
import sys
from pathlib import Path

README = Path("README.md")
START = "<!-- CHANGELOG:START -->"
END = "<!-- CHANGELOG:END -->"


def commit_headlines(pr_number: str) -> list[str]:
    """Return the first line of every commit in the pull request."""
    result = subprocess.run(
        [
            "gh", "pr", "view", pr_number,
            "--repo", os.environ["GITHUB_REPOSITORY"],
            "--json", "commits",
            "--jq", ".commits[].messageHeadline",
        ],
        capture_output=True, text=True, check=True,
    )
    return [line for line in result.stdout.splitlines() if line.strip()]


def build_entry() -> str:
    number = os.environ["PR_NUMBER"]
    title = os.environ["PR_TITLE"].strip()
    url = os.environ["PR_URL"]
    author = os.environ["PR_AUTHOR"]
    merged_on = os.environ["MERGED_AT"][:10]  # keep just YYYY-MM-DD
    description = os.environ.get("PR_BODY", "").strip()

    lines = [
        f"### {merged_on} · {title} ([#{number}]({url}))",
        f"Merged by @{author}",
        "",
    ]
    if description:
        lines += [description, ""]

    commits = commit_headlines(number)
    if commits:
        lines.append("Commits:")
        lines += [f"- {c}" for c in commits]
        lines.append("")

    return "\n".join(lines)


def main() -> None:
    text = README.read_text(encoding="utf-8")

    if START not in text or END not in text:
        sys.exit(f"README.md must contain {START} and {END}")

    marker = f"[#{os.environ['PR_NUMBER']}]("
    if marker in text:
        print("This pull request is already in the changelog; nothing to do.")
        return

    before, rest = text.split(START, 1)
    existing, after = rest.split(END, 1)

    # Newest entry goes on top.
    new_section = f"{START}\n{build_entry()}\n{existing.strip()}\n{END}"
    README.write_text(before + new_section.replace("\n\n\n", "\n\n") + after, encoding="utf-8")
    print(f"Added PR #{os.environ['PR_NUMBER']} to the changelog.")


if __name__ == "__main__":
    main()
