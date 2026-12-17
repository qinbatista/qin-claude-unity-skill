"""Links in this repository's own text resolve, including those into the shared Skills of a built plugin."""
import unittest
from urllib.parse import unquote

from support import PLUGIN, REPO, anchors, built_plugin, markdown_links


def broken_links(documents, root):
    broken = []
    for document in documents:
        for line, target in markdown_links(document):
            if target.startswith(("http://", "https://", "mailto:")):
                continue
            path_part, _, fragment = target.partition("#")
            resolved = (document.parent / unquote(path_part)).resolve() if path_part else document
            place = f"{document.relative_to(root)}:{line}"
            if not resolved.exists() or root not in (resolved, *resolved.parents):
                broken.append(f"{place}: missing {target}")
            elif fragment and resolved.suffix == ".md" and fragment.lower() not in anchors(resolved):
                broken.append(f"{place}: missing anchor {target}")
    return broken


class LinkTests(unittest.TestCase):
    def test_repository_documents(self):
        documents = [path for path in REPO.glob("*.md")] + [path for root in ("docs", "skills") for path in (REPO / root).rglob("*.md")]
        self.assertEqual(broken_links(sorted(documents), REPO), [])

    def test_claude_guides_reach_the_shared_skills(self):
        plugin = built_plugin()
        documents = sorted((plugin / "claude").glob("*.md"))
        self.assertEqual(len(documents), len(list((PLUGIN / "claude").glob("*.md"))))
        self.assertEqual(broken_links(documents, plugin), [])


if __name__ == "__main__":
    unittest.main()
