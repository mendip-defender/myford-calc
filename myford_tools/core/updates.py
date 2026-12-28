"""Check GitHub for a newer build.

Every push to main replaces the exe on the release tagged "latest", so the version number alone
cannot tell two builds apart. Instead the exe carries the commit it was built from (build_info.py)
and that is compared with the commit of the "latest" release.
"""

from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from typing import Callable

REPO = "mendip-defender/myford-calc"
API = f"https://api.github.com/repos/{REPO}"
EXE_NAME = "MyfordLatheTools.exe"
DOWNLOAD_URL = f"https://github.com/{REPO}/releases/download/latest/{EXE_NAME}"
TIMEOUT_S = 15

UP_TO_DATE = "up_to_date"
UPDATE = "update"
UNKNOWN = "unknown"  # cannot tell whether the GitHub build is newer than this copy


class UpdateError(Exception):
    """The check could not be made. The message is written for the user."""


class NotFound(UpdateError):
    pass


@dataclass
class UpdateResult:
    status: str
    built: str = ""  # date of the newest build, YYYY-MM-DD
    changes: list[str] = field(default_factory=list)  # newest first


def fetch_json(url: str) -> dict:
    request = urllib.request.Request(url, headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": "MyfordLatheTools",
    })
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_S) as response:
            data = json.load(response)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            raise NotFound("GitHub could not find what was asked for.") from e
        if e.code in (403, 429):
            raise UpdateError("GitHub is limiting requests from this connection. "
                              "Try again in an hour.") from e
        raise UpdateError(f"GitHub returned an error ({e.code}). Try again later.") from e
    except ValueError as e:
        raise UpdateError("GitHub sent a reply the app could not read.") from e
    except OSError as e:  # no network, DNS failure, timeout, certificate problem
        raise UpdateError("Could not reach GitHub. Check the internet connection.") from e
    if not isinstance(data, dict):
        raise UpdateError("GitHub sent a reply the app could not read.")
    return data


def _changes(comparison: dict) -> list[str]:
    """First line of each commit message, newest first, leaving out merge commits."""
    out = []
    for c in comparison.get("commits", []):
        lines = c["commit"]["message"].strip().splitlines()
        if lines and len(c.get("parents", [])) < 2:
            out.append(lines[0])
    return out[::-1]


def check(commit: str, fetch: Callable[[str], dict] = fetch_json) -> UpdateResult:
    """Compare ``commit`` (what this copy was built from, "" if not known) with the newest build."""
    try:
        release = fetch(f"{API}/releases/tags/latest")
    except NotFound as e:
        # The build deletes and recreates the release, so it is missing for a few seconds.
        raise UpdateError("There is no build on GitHub at the moment. "
                          "Try again in a few minutes.") from e
    if not any(a.get("name") == EXE_NAME for a in release.get("assets", [])):
        raise UpdateError("The newest build on GitHub is not ready yet. "
                          "Try again in a few minutes.")
    built = (release.get("published_at") or "")[:10]
    newest = release.get("target_commitish") or ""

    if commit and commit == newest:
        return UpdateResult(UP_TO_DATE, built)
    if not commit or not re.fullmatch(r"[0-9a-f]{40}", newest):
        return UpdateResult(UNKNOWN, built)
    try:
        comparison = fetch(f"{API}/compare/{commit}...{newest}")
    except NotFound:
        return UpdateResult(UNKNOWN, built)  # built from a commit GitHub does not have
    status = comparison.get("status")
    if status == "ahead":
        return UpdateResult(UPDATE, built, _changes(comparison))
    if status in ("identical", "behind"):
        return UpdateResult(UP_TO_DATE, built)
    return UpdateResult(UNKNOWN, built)  # a test build from a branch
