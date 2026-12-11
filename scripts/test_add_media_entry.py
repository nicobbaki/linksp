import unittest

from add_media_entry import parse_issue_body


class ParseIssueBodyTests(unittest.TestCase):
    def make_body(self, credit: str | None) -> str:
        credit_section = "" if credit is None else f"### Credit\n\n{credit}\n\n"
        return (
            credit_section
            + "### Post/media Link\n\nhttps://example.com/media\n\n"
            + "### Media categories\n\nGeneric\n"
        )

    def test_missing_optional_credit_becomes_unknown(self):
        entry = parse_issue_body(self.make_body(None))
        self.assertEqual(entry["credit"], "Unknown")

    def test_blank_optional_credit_becomes_unknown(self):
        entry = parse_issue_body(self.make_body(""))
        self.assertEqual(entry["credit"], "Unknown")

    def test_github_no_response_placeholder_becomes_unknown(self):
        for placeholder in ("*No response*", "_No response_", "No response"):
            with self.subTest(placeholder=placeholder):
                entry = parse_issue_body(self.make_body(placeholder))
                self.assertEqual(entry["credit"], "Unknown")

    def test_supplied_credit_is_preserved(self):
        entry = parse_issue_body(self.make_body("@creator on Bluesky"))
        self.assertEqual(entry["credit"], "@creator on Bluesky")


if __name__ == "__main__":
    unittest.main()
