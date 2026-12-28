"""Which commit this copy was built from.

Empty in the source tree. The GitHub Actions build overwrites this file with the real commit just
before making the exe, and the update check compares it with the newest build on GitHub.
"""

COMMIT = ""
