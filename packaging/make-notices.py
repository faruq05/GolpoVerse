"""Writes THIRD_PARTY_NOTICES.txt from the packages actually shipped.

Run with the packaging tools' Python after `npm ci` in web-ui:  python -I packaging/make-notices.py
"""

from __future__ import annotations

import re
import sys
from importlib.metadata import distribution
from pathlib import Path

PACKAGING = Path(__file__).resolve().parent
ROOT = PACKAGING.parent
NOTICES = PACKAGING / "notices"
LICENCE_FILE = re.compile(r"^(LICEN[SC]E|COPYING|NOTICE|ThirdPartyNotices|AUTHORS)", re.I)
RULE = "-" * 100


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace").strip()


def section(title: str, body: str) -> str:
    return f"\n\n{RULE}\n{title}\n{RULE}\n\n{body}"


def python_packages() -> str:
    lines = (ROOT / "companion" / "requirements.txt").read_text(encoding="utf-8").splitlines()
    names = [line.split("==")[0] for line in lines if "==" in line]
    out = []
    for name in names + ["pyinstaller"]:
        package = distribution(name)
        files = [f for f in package.files or [] if LICENCE_FILE.match(Path(str(f)).name)
                 and Path(str(f)).suffix not in (".py", ".pyc")]
        if not files:
            sys.exit(f"No licence file found for {name}; add its text by hand before releasing.")
        body = "\n\n".join(f"[{f}]\n{read(Path(package.locate_file(f)))}" for f in files)
        out.append(section(f"{name} {package.version}", body))
    return "".join(out)


def web_packages() -> str:
    out = []
    for name in ("react", "react-dom", "scheduler"):
        out.append(section(name, read(ROOT / "web-ui" / "node_modules" / name / "LICENSE")))
    return "".join(out)


def main() -> None:
    text = read(NOTICES / "header.txt") + python_packages() + web_packages()
    for title, name in (
        ("Python 3.12 licence", "cpython-LICENSE.txt"),
        ("Software incorporated in Python", "cpython-bundled.rst"),
        ("SNAC licence", "snac-LICENSE.txt"),
        ("Apache License 2.0", "apache-2.0.txt"),
        ("Llama 3.2 Community License", "llama32-LICENSE.txt"),
        ("Llama 3.2 Acceptable Use Policy", "llama32-USE_POLICY.md"),
    ):
        text += section(title, read(NOTICES / name))
    (ROOT / "THIRD_PARTY_NOTICES.txt").write_text(text + "\n", encoding="utf-8")
    print(f"THIRD_PARTY_NOTICES.txt: {len(text) // 1024} KB")


if __name__ == "__main__":
    main()
