"""Verify issue references in a PR without running code from its branch."""

import json
import os
import re
import sys
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener


class NoRedirect(HTTPRedirectHandler):
    """Keep requests and credentials on api.github.com."""

    def redirect_request(self, *args):
        return None


def get(repository, resource):
    """Fetch metadata without following redirects or logging user content."""
    headers = {"User-Agent": "scrapy-redis-issue-check"}
    if os.getenv("GH_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GH_TOKEN"]
    request = Request(f"https://api.github.com/repos/{repository}/{resource}", headers=headers)
    try:
        with build_opener(NoRedirect).open(request, timeout=15) as response:
            return json.load(response)
    except HTTPError as exc:
        raise SystemExit(
            f"Cannot verify {resource} (HTTP {exc.code}). Check the number and API access."
        ) from None
    except (URLError, OSError, ValueError):
        raise SystemExit(f"Cannot verify {resource}. Check GitHub connectivity and retry.") from None


def without_comments(body):
    """Remove hidden instructions from issue and PR templates."""
    return re.sub(r"<!--.*?(?:-->|$)", " ", body or "", flags=re.S)


def references(body, repository):
    """Ignore template hints, examples and quoted text."""
    text = without_comments(body)
    text = re.sub(r"(`{3}|~{3}).*?(?:\1|$)|`[^`\n]*`", " ", text, flags=re.S)
    pattern = re.compile(
        rf"(?:\b(?:fixes|refs|closes|resolves):?\s+#"
        rf"|(?<![\w/])https://github\.com/{re.escape(repository)}/issues/)"
        r"([1-9][0-9]{0,9})(?:#issuecomment-[0-9]+)?(?=$|[\s,;)!?]|\.(?:\s|$))",
        re.I,
    )
    for line in text.splitlines():
        if not line.startswith(("    ", "\t")) and not line.lstrip().startswith(">"):
            yield from pattern.findall(line)


def verify(repository, pr):
    """Require real issues and leave assessment of their scope to reviewers."""
    if not re.fullmatch(r"[1-9][0-9]{0,9}", pr):
        raise SystemExit("Expected a positive PR number.")
    pull = get(repository, f"pulls/{pr}")
    numbers = list(dict.fromkeys(references(pull["body"], repository)))
    if not numbers:
        raise SystemExit("Add Fixes #123 or Refs #123 to the PR description.")
    for number in numbers:
        issue = get(repository, f"issues/{number}")
        if "pull_request" in issue:
            raise SystemExit(f"#{number} is a pull request. Link an issue.")
        if not without_comments(issue["body"]).strip():
            raise SystemExit(f"Add the problem description to #{number}.")
        print(f"PR #{pr} links issue #{number}. Review its acceptance criteria.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: check_issue.py PR_NUMBER")
    verify(os.environ["GITHUB_REPOSITORY"], sys.argv[1])
