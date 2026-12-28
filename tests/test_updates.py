import io
import unittest
import urllib.error
from unittest import mock

from myford_tools.core import updates

OLD, NEW = "a" * 40, "b" * 40


def release(commit=NEW, assets=(updates.EXE_NAME,)):
    return {"target_commitish": commit, "published_at": "2026-12-12T21:27:25Z",
            "assets": [{"name": n} for n in assets]}


def commit(message, parents=1):
    return {"commit": {"message": message}, "parents": [{}] * parents}


def fake(rel, comparison=None):
    def fetch(url):
        if url.endswith("/releases/tags/latest"):
            reply = rel
        elif url.endswith(f"/compare/{OLD}...{NEW}"):
            reply = comparison
        else:
            raise AssertionError(url)
        if isinstance(reply, Exception):
            raise reply
        return reply
    return fetch


class CheckTests(unittest.TestCase):
    def test_same_commit_is_up_to_date(self):
        r = updates.check(NEW, fake(release()))
        self.assertEqual((r.status, r.built), (updates.UP_TO_DATE, "2026-12-12"))

    def test_newer_build_lists_changes_newest_first_without_merges(self):
        r = updates.check(OLD, fake(release(), {"status": "ahead", "commits": [
            commit("First\n\nBody"), commit("Second"), commit("Merge pull request #1", 2)]}))
        self.assertEqual(r.status, updates.UPDATE)
        self.assertEqual(r.changes, ["Second", "First"])

    def test_copy_newer_than_release_is_up_to_date(self):
        r = updates.check(OLD, fake(release(), {"status": "behind", "commits": []}))
        self.assertEqual(r.status, updates.UP_TO_DATE)

    def test_unknown_when_builds_cannot_be_ordered(self):
        for current, rel, comparison in (
            ("", release(), None),
            (OLD, release("main"), None),
            (OLD, release(), updates.NotFound("x")),
            (OLD, release(), {"status": "diverged"}),
        ):
            with self.subTest(current=current, comparison=comparison):
                self.assertEqual(updates.check(current, fake(rel, comparison)).status,
                                 updates.UNKNOWN)

    def test_release_missing_or_without_exe(self):
        for rel in (updates.NotFound("x"), release(assets=())):
            with self.assertRaisesRegex(updates.UpdateError, "few minutes"):
                updates.check(OLD, fake(rel))


class FetchTests(unittest.TestCase):
    def fetch(self, **kw):
        with mock.patch("urllib.request.urlopen", **kw):
            return updates.fetch_json("https://example.invalid")

    def test_errors_become_readable_messages(self):
        def http(code):
            return urllib.error.HTTPError("u", code, "m", {}, None)
        for error, text in ((http(403), "limiting"), (http(500), "500"),
                            (urllib.error.URLError("dns"), "internet"), (TimeoutError(), "internet")):
            with self.subTest(error=error), self.assertRaisesRegex(updates.UpdateError, text):
                self.fetch(side_effect=error)
        with self.assertRaises(updates.NotFound):
            self.fetch(side_effect=http(404))

    def test_bad_reply(self):
        for body in (b"<html>", b"[]"):
            with self.subTest(body=body), self.assertRaisesRegex(updates.UpdateError, "read"):
                self.fetch(return_value=io.BytesIO(body))


if __name__ == "__main__":
    unittest.main()
