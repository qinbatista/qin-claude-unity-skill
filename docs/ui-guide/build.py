"""Render the public UI guide from the Markdown installed with the Unity Skill."""

import argparse
import os
import shutil
from html import escape
from pathlib import Path
from string import Template
from urllib.parse import quote, urlsplit, urlunsplit
from xml.etree import ElementTree

from markdown import Markdown
from markdown.treeprocessors import Treeprocessor


THEME = Path(__file__).resolve().parent
ROOT = THEME.parents[1]
SKILL = ROOT / "unity-ui-skill"
RECORD = SKILL / "references/screen-adaptation-record.md"
CASEBOOK = SKILL / "references/gold-panner.md"
PAGES = {
    SKILL / "references/adaptation-guide.md": ("index.html", "Guide"),
    CASEBOOK: ("gold-panner.html", "Cases"),
    RECORD: ("template.html", "Template"),
}


class GuideMarkup(Treeprocessor):
    def __init__(self, renderer, source, revision):
        super().__init__(renderer)
        self.source = source
        self.repo_url = f"https://github.com/qinbatista/qin-unity-skills/blob/{quote(revision, safe='')}/"

    def run(self, root):
        for link in root.iter("a"):
            url = urlsplit(link.get("href", ""))
            if url.scheme or url.netloc or not url.path:
                continue
            target = (self.source.parent / url.path).resolve()
            relative = target.relative_to(ROOT).as_posix()
            if not target.is_file():
                raise ValueError(f"Missing guide link in {self.source.name}: {url.path}")
            href = PAGES[target][0] if target in PAGES else self.repo_url + quote(relative)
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


def build(output, revision):
    output.mkdir(parents=True, exist_ok=True)
    theme = Template((THEME / "page.html").read_text(encoding="utf-8"))
    for source in PAGES:
        filename = PAGES[source][0]
        renderer = Markdown(extensions=["tables", "toc"], extension_configs={"toc": {"toc_depth": "2-2"}})
        renderer.treeprocessors.register(GuideMarkup(renderer, source, revision), "guide", 4)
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


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Destination for the static Pages artifact")
    parser.add_argument("--revision", default=os.environ.get("GITHUB_SHA", "master"))
    args = parser.parse_args()
    build(args.output, args.revision)
