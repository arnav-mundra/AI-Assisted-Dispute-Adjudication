"""The rules engine must stay exactly as tagged `rules-engine-frozen-v1`.

The held-out cases were written against that version; any change to the engine after
the freeze would let it be tuned on the held-out set. Bugs go in
docs/phase2/RULES_ENGINE_ISSUES.md instead of being fixed in place.

The file has since moved from src/reasoning_engine/rules_engine.py to models/rules_engine.py,
and the `src` package was renamed `backend`. That rename touched only its three import lines,
so the check undoes exactly that rename and then requires the file to be byte-identical to
the frozen version.
"""

import hashlib
import re
import shutil
import subprocess

import pytest

from backend.config.paths import ROOT

FROZEN_TAG = "rules-engine-frozen-v1"
ENGINE = "models/rules_engine.py"
ENGINE_AT_TAG = "src/reasoning_engine/rules_engine.py"  # its path when it was frozen
# Git blob id of rules_engine.py at the tag (LF line endings), so the check also runs
# without git or without the tag fetched.
FROZEN_BLOB_SHA = "9016d663472ea9f24b5420afdbdde4cd1791dbf0"


def _git_blob_sha(data: bytes) -> str:
    data = data.replace(b"\r\n", b"\n")
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def _as_frozen(data: bytes) -> bytes:
    """Undo the package rename: `from backend.` was `from src.` at the freeze (import lines only)."""
    return re.sub(rb"(?m)^from backend\.", b"from src.", data.replace(b"\r\n", b"\n"))


def test_only_import_lines_were_renamed():
    current = (ROOT / ENGINE).read_bytes().replace(b"\r\n", b"\n")
    changed = [line for line in current.split(b"\n") if line != re.sub(rb"^from backend\.", b"from src.", line)]
    assert len(changed) == 3 and all(line.startswith(b"from backend.") for line in changed)


def test_rules_engine_matches_frozen_blob():
    assert _git_blob_sha(_as_frozen((ROOT / ENGINE).read_bytes())) == FROZEN_BLOB_SHA, (
        f"{ENGINE} differs from {FROZEN_TAG}; record suspected bugs in "
        "docs/phase2/RULES_ENGINE_ISSUES.md instead of editing the engine")


def _git(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)


def test_rules_engine_matches_frozen_tag():
    if shutil.which("git") is None or _git("rev-parse", "--is-inside-work-tree").returncode != 0:
        pytest.skip("not a git checkout")
    tag = _git("rev-parse", "--verify", "--quiet", f"{FROZEN_TAG}^{{commit}}")
    assert tag.returncode == 0, f"tag {FROZEN_TAG} missing — run `git fetch --tags`"
    assert _git("rev-parse", f"{FROZEN_TAG}:{ENGINE_AT_TAG}").stdout.strip() == FROZEN_BLOB_SHA
    frozen = subprocess.run(["git", "show", f"{FROZEN_TAG}:{ENGINE_AT_TAG}"], cwd=ROOT, capture_output=True,
                            check=True).stdout.replace(b"\r\n", b"\n")
    assert _as_frozen((ROOT / ENGINE).read_bytes()) == frozen, f"{ENGINE} differs from {FROZEN_TAG}"
