"""Render the public UI guide from the Markdown installed with the Unity Skill."""

import argparse
import shutil
import subprocess
from html import escape
from pathlib import Path
from string import Template
from urllib.parse import quote, urlsplit, urlunsplit
from xml.etree import ElementTree

from markdown import Markdown
from markdown.treeprocessors import Treeprocessor


THEME = Path(__file__).resolve().parent
ROOT = THEME.parents[1]
SKILL = ROOT / "plugin/skills/unity-ui-skill"
RECORD = SKILL / "references/screen-adaptation-record.md"
CASEBOOK = SKILL / "references/gold-panner.md"
PAGES = {
    SKILL / "references/adaptation-guide.md": ("index.html", "Guide"),
    CASEBOOK: ("gold-panner.html", "Cases"),
    RECORD: ("template.html", "Template"),
}


class GuideMarkup(Treeprocessor):
    def __init__(self, renderer, source, revision, repo_url=None):
        super().__init__(renderer)
        self.source = source
        # Links to repository files that are not guide pages go to a public file view when one is
        # configured, for example "https://host/owner/repo/blob/{revision}/"; otherwise to the local checkout.
        self.repo_url = repo_url.replace("{revision}", quote(revision, safe="")) if repo_url else None

    def run(self, root):
        for link in root.iter("a"):
            url = urlsplit(link.get("href", ""))
            if url.scheme or url.netloc or not url.path:
                continue
            target = (self.source.parent / url.path).resolve()
            relative = target.relative_to(ROOT).as_posix()
            if not target.is_file():
                raise ValueError(f"Missing guide link in {self.source.name}: {url.path}")
            if target in PAGES:
                href = PAGES[target][0]
            else:
                href = self.repo_url + quote(relative) if self.repo_url else target.as_uri()
            link.set("href", urlunsplit(("", "", href, url.query, url.fragment)))

        for table in root.iter("table"):
            labels = ["".join(cell.itertext()) for cell in table.findall("./thead/tr/th")]
            for row in table.findall("./tbody/tr"):
                for cell, label in zip(row.findall("td"), labels):
                    cell.set("data-label", label)

        if self.source == CASEBOOK:
            introduction = root.find("p")
            if introduction is None:
                raise ValueError("The casebook needs an introduction before its pose diagram")
            root.insert(list(root).index(introduction) + 1, ElementTree.parse(THEME / "duo-poses.html").getroot())


def build(output, revision, repo_url=None):
    output.mkdir(parents=True, exist_ok=True)
    theme = Template((THEME / "page.html").read_text(encoding="utf-8"))
    for source in PAGES:
        filename = PAGES[source][0]
        renderer = Markdown(extensions=["tables", "toc"], extension_configs={"toc": {"toc_depth": "2-2"}})
        renderer.treeprocessors.register(GuideMarkup(renderer, source, revision, repo_url), "guide", 4)
        markdown = source.read_text(encoding="utf-8")
        title = escape(markdown.splitlines()[0].removeprefix("# "))
        body = renderer.convert(markdown)
        nav = []
        for destination, label in PAGES.values():
            current = ' aria-current="page"' if destination == filename else ""
            nav.append(f'<a href="{destination}"{current}>{label}</a>')
        download = '<a class="download" href="screen-adaptation-record.md" download>Download Markdown</a>' if source == RECORD else ""
        page = theme.substitute(title=title, nav="".join(nav), toc=renderer.toc, body=body, download=download, revision=escape(revision))
        (output / filename).write_text(page, encoding="utf-8")
    shutil.copyfile(RECORD, output / "screen-adaptation-record.md")
    shutil.copyfile(THEME / "guide.css", output / "guide.css")


def checkout_revision():
    """Name the local commit the pages were rendered from."""
    try:
        result = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"],
                                capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return "local"
    return result.stdout.strip() if result.returncode == 0 and result.stdout.strip() else "local"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Destination directory for the static site")
    parser.add_argument("--revision", help="Source revision shown on the pages; defaults to the checkout's HEAD")
    parser.add_argument("--repo-url", help="Base URL for links to non-page repository files; may contain {revision}. "
                                           "Without it those links open the local checkout.")
    args = parser.parse_args()
    build(args.output, args.revision or checkout_revision(), args.repo_url)
