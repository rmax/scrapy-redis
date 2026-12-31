"""Offline checks for issue validation."""

from pathlib import Path
import unittest
from unittest.mock import call, patch

import check_issue

REPO = "rmax/scrapy-redis"


@patch("check_issue.get")
class IssueCheck(unittest.TestCase):
    """Exercise PR metadata with mocked GitHub responses."""

    def test_links(self, get):
        """Check each distinct issue once, including partial work."""
        get.side_effect = [
            {"body": f"Refs #7, Fixes #8. https://github.com/{REPO}/issues/7"},
            {"body": "Problem one"},
            {"body": "Problem two"},
        ]
        check_issue.verify(REPO, "15")
        self.assertEqual(get.call_args_list, [
            call(REPO, "pulls/15"), call(REPO, "issues/7"), call(REPO, "issues/8")
        ])

    def test_comment_link(self, get):
        """Accept links to comments on a specific issue."""
        get.side_effect = [
            {"body": f"[context](https://github.com/{REPO}/issues/42#issuecomment-456)"},
            {"body": "Problem"},
        ]
        check_issue.verify(REPO, "15")
        get.assert_called_with(REPO, "issues/42")

    def test_template(self, get):
        """An untouched template cannot count as a link."""
        template = Path(__file__).parents[1] / "PULL_REQUEST_TEMPLATE.md"
        get.return_value = {"body": template.read_text()}
        with self.assertRaisesRegex(SystemExit, "Add Fixes"):
            check_issue.verify(REPO, "15")

    def test_missing(self, get):
        """Reject placeholders, quoted examples and foreign links."""
        for body in (None, "<!-- Fixes #123 -->", "> Refs #1", "`Fixes #2`",
                     "~~~\nRefs #3\n~~~", "https://github.com/a/b/issues/1"):
            get.return_value = {"body": body}
            with self.assertRaisesRegex(SystemExit, "Add Fixes"):
                check_issue.verify(REPO, "15")

    def test_invalid_target(self, get):
        """Reject PRs, blank issues and inaccessible references."""
        for target in ({"pull_request": {}}, {"body": None}, {"body": "<!-- hint -->"}, SystemExit("404")):
            get.side_effect = [{"body": "Refs #7"}, target]
            with self.assertRaises(SystemExit):
                check_issue.verify(REPO, "15")

    def test_bad_number(self, get):
        """Only numbers may enter the API path."""
        with self.assertRaises(SystemExit):
            check_issue.verify(REPO, "../issues")
        get.assert_not_called()
