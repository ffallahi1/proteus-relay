"""Check the links between the project's own Markdown files: files, images and headings."""

import re
import sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[2]
SKIP = ("vendor/", "licenses/notices/", ".venv/", ".testenv/", "build/")
FENCE = re.compile(r"^(```|~~~).*?^\1\s*$", re.S | re.M)
LINK = re.compile(r"!?\[(?:[^\[\]]|\[[^\]]*\])*\]\(([^)\s]+)\)|<img[^>]*\ssrc=\"([^\"]+)\"")


def anchors(text):
    """Return the names that GitHub gives to the headings of a page."""
    seen, names = {}, set()
    for title in re.findall(r"^#{1,6}\s+(.+?)\s*#*$", FENCE.sub("", text), re.M):
        title = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", title)
        name = re.sub(r"[^\w\- ]", "", title.lower()).replace(" ", "-")
        n = seen.get(name, 0)
        seen[name] = n + 1
        names.add(f"{name}-{n}" if n else name)
    return names


def main():
    pages = {}
    for path in ROOT.rglob("*.md"):
        name = path.relative_to(ROOT).as_posix()
        if not name.startswith(SKIP):
            pages[path] = path.read_text(encoding="utf-8")
    errors, count = [], 0
    for path, text in sorted(pages.items()):
        where = path.relative_to(ROOT).as_posix()
        if len(re.findall(r"^(?:```|~~~)", text, re.M)) % 2:
            errors.append(f"{where}: a code block is not closed")
        for match in LINK.finditer(re.sub(r"`[^`\n]*`", "", FENCE.sub("", text))):
            link = match[1] or match[2]
            if re.match(r"[a-z]+:", link):
                continue
            count += 1
            file, _, anchor = unquote(link).partition("#")
            target = (path.parent / file).resolve() if file else path
            if not target.is_relative_to(ROOT):
                # ../../releases and similar links lead to pages of GitHub, not to files.
                if not re.search(r"/(releases(/tag/v[\d.]+)?|issues)$", link):
                    errors.append(f"{where}: {link} leads out of the repository")
            elif not target.exists():
                errors.append(f"{where}: {link} does not exist")
            elif anchor and anchor not in anchors(pages.get(target, "")):
                errors.append(f"{where}: {link} has no such heading")
    print("\n".join(errors) or f"{count} links in {len(pages)} documents are correct.")
    return bool(errors)


if __name__ == "__main__":
    sys.exit(main())
