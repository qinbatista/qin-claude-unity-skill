"""Check discovery and local reference resolution for the public Skill packages."""

import importlib.util
import io
import json
import struct
import zlib
import re
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock


PROJECT = Path(__file__).resolve().parents[4]
PLUGIN = PROJECT / "plugin"
SKILLS = PLUGIN / "skills"
PLUGIN_NAME = "qin-claude-unity-skill"
MARKDOWN_LINK = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
UNITY_CLI_GUIDE = SKILLS / "unity-code-skill/references/unity-cli.md"
UNITY_ROUTING_GUIDE = SKILLS / "unity-code-skill/references/global-skill-routing.md"
SHARED_GUIDES = {UNITY_CLI_GUIDE, SKILLS / "unity-code-skill/references/contributing.md"}
PERFORMANCE = SKILLS / "unity-performance-skill"
TECH_EXPLAIN = SKILLS / "unity-tech-explain-skill/SKILL.md"
DUO_ENTRY = SKILLS / "unity-iphone-duo-skill/SKILL.md"
DUO_OWNERS = {
    SKILLS / "unity-ui-skill/SKILL.md",
    SKILLS / "unity-ui-skill/references/layout-and-input.md",
    SKILLS / "unity-ui-skill/references/screen-adaptation.md",
    SKILLS / "unity-ui-skill/references/screen-profiles.md",
    SKILLS / "unity-testing-skill/SKILL.md",
    SKILLS / "unity-testing-skill/references/runtime-and-artifact-evidence.md",
}
# Repository documents that catalog every published Skill when they are present.
CATALOG_DOCUMENTS = (PROJECT / "README.md", PROJECT / "docs/yofaassets-comparison.md")


def frontmatter(source):
    """Read the flat YAML frontmatter Claude Code uses for a Skill, without third-party parsers."""
    prefix, header, instructions = source.split("---\n", 2)
    if prefix:
        raise ValueError("SKILL.md must start with a frontmatter fence")
    fields, key = {}, None
    for line in header.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line[0] in " \t":
            if key is None:
                raise ValueError(f"Continuation without a key: {line!r}")
            fields[key] = (fields[key] + " " + line.strip()).strip()
            continue
        key, separator, value = line.partition(":")
        if not separator or not re.fullmatch(r"[A-Za-z0-9_-]+", key):
            raise ValueError(f"Unsupported frontmatter line: {line!r}")
        value = value.strip()
        if value in {">", ">-", "|", "|-"}:
            value = ""
        elif len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
            value = value[1:-1]
        if key in fields:
            raise ValueError(f"Duplicate frontmatter key: {key}")
        fields[key] = value
    return fields, instructions


class PublicSkillCatalogTests(unittest.TestCase):
    def surface_verifier(self):
        script = SKILLS / "unity-ui-skill/scripts/verify_surface_matrix.py"
        spec = importlib.util.spec_from_file_location("surface_matrix", script)
        verifier = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(verifier)
        return verifier

    def test_native_png_admission_rejects_hidden_rgb_and_single_color(self):
        verifier = self.surface_verifier()

        def chunk(kind, data):
            return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

        def image(pixels):
            header = struct.pack(">IIBBBBB", 2, 1, 8, 6, 0, 0, 0)
            encoded = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
                       + chunk(b"IDAT", zlib.compress(b"\0" + pixels)) + chunk(b"IEND", b""))
            file = Mock()
            file.open.side_effect = lambda mode: io.BytesIO(encoded)
            file.stat.return_value = SimpleNamespace(st_size=len(encoded))
            return file

        transparent = bytes([220, 15, 80, 0, 1, 150, 75, 0])
        for pixels in (transparent, bytes([10, 20, 30, 255]) * 2):
            with self.assertRaisesRegex(ValueError, "Blank"):
                verifier.check_png(image(pixels), 2, 1)
        verifier.check_png(image(bytes([220, 15, 80, 0, 1, 150, 75, 255])), 2, 1)

    def test_dialog_requires_clearance_from_its_painted_face_and_neighbor(self):
        verifier = self.surface_verifier()
        # Half-open framebuffer edges sampled from the shipping example's iOS Simulator capture.
        face = [149, 750, 848, 432]
        leave = [590, 1025, 322, 102]
        stay = [234, 1025, 322, 102]
        route = {"id": "dialog", "state": "confirm", "kind": "modal", "labels": [], "actions": ["leave", "stay"],
                 "spacing": [{"from": "stay", "to": "leave", "relation": "leftOf", "minimum": .30, "scale": "leave"},
                             {"from": "leave", "to": "innerFace", "relation": "inside-bottom",
                              "minimum": .40, "scale": "leave"}]}
        expected = {"profiles": {"outer": [1398, 2034]}, "locales": ["de"], "inputDigest": "a" * 64,
                    "surfaces": [route]}
        row = {"surface": "dialog", "state": "confirm", "profile": "outer", "locale": "de",
               "width": 1398, "height": 2034, "inputDigest": expected["inputDigest"], "pane": [0, 0, 1146, 2034],
               "blocked": [], "returned": True, "backgroundBlocked": True, "file": "duo-outer-dialog.png",
               "checks": [{"id": name, "type": "action", "rect": rect, "slot": face, "hit": True}
                          for name, rect in (("leave", leave), ("stay", stay))], "spacingBounds": {"innerFace": face}}
        captures = PROJECT / "examples/charge-pulse"
        self.assertEqual(verifier.audit(expected, [row], captures), 1)
        # The localized caption is part of the painted Leave button.
        caption = {"id": "leaveCaption", "type": "text", "text": "Verlassen", "rect": [645, 1060, 207, 31],
                   "slot": face}
        caption_route = dict(route, labels=["leaveCaption"], spacingGroups={"leave": ["leaveCaption"]})
        caption_row = dict(row, checks=[*row["checks"], caption])
        self.assertEqual(verifier.audit(dict(expected, surfaces=[caption_route]), [caption_row], captures), 1)
        with self.assertRaisesRegex(ValueError, "extends outside its painted spacing group leave"):
            escaped = dict(caption, rect=[740, 1060, 207, 31])
            verifier.audit(dict(expected, surfaces=[caption_route]), [dict(row, checks=[*row["checks"], escaped])],
                           captures)
        # Adding a native measurement or using it as a scale cannot make unrelated gaps cover a new control.
        token_route = dict(route, labels=["leaveCaption"], spacing=[dict(r, scale="leaveCaption") for r in route["spacing"]])
        with self.assertRaisesRegex(ValueError, "without spacing coverage.*leaveCaption"):
            verifier.audit(dict(expected, surfaces=[token_route]), [caption_row], captures)
        # Keep the outer slot and both hits unchanged while bringing the visible trim up to the button.
        for inset, error in ((-1, "painted content face|spacing"), (0, "spacing 0.000px"), (14, "spacing 14.000px")):
            with self.subTest(inset=inset), self.assertRaisesRegex(ValueError, error):
                visible_face = [face[0], face[1], face[2], leave[1] + leave[3] + inset - face[1]]
                verifier.audit(expected, [dict(row, spacingBounds={"innerFace": visible_face})], captures)
        for bounds, error in (({}, "Missing spacing bounds"), ({"leave": leave}, "Ambiguous spacing bounds")):
            with self.subTest(error=error), self.assertRaisesRegex(ValueError, error):
                verifier.audit(expected, [dict(row, spacingBounds=bounds)], captures)
        with self.assertRaisesRegex(ValueError, "spacing 0.000px"):
            verifier.audit(expected, [dict(row, checks=[row["checks"][0], dict(row["checks"][1],
                           rect=[leave[0] - stay[2], stay[1], stay[2], stay[3]])])], captures)

    def test_spacing_scope_units_and_subpixel_separation(self):
        verifier = self.surface_verifier()
        profiles = {"tall": [320, 640], "wide": [640, 320]}
        rule = {"from": "note", "to": "button", "relation": "above", "minimum": .20, "scale": "button"}
        for changes, error in (({"minimum": 0}, "positive finite"), ({"minimum": float("nan")}, "positive finite"),
                               ({"profiles": ["unknown"]}, "Unknown spacing profiles"),
                               ({"profiles": ["tall"]}, "Missing spacing registration")):
            with self.subTest(changes=changes), self.assertRaisesRegex(ValueError, error):
                verifier.spacing_by_profile({"spacing": [dict(rule, **changes)]}, profiles)
        with self.assertRaisesRegex(ValueError, "Register positive spacing"):
            verifier.spacing_by_profile({}, profiles)
        with self.assertRaisesRegex(ValueError, "Duplicate spacing rule"):
            verifier.spacing_by_profile({"spacing": [rule, dict(rule, profiles=["tall"])]}, profiles)
        with self.assertRaisesRegex(ValueError, "whole clear pixel"):
            verifier.verify_spacing([rule], {"note": (10, 10, 19, 14.2), "button": (10, 15.5, 19, 20.5)})
        with self.assertRaisesRegex(ValueError, "Duplicate JSON field"):
            json.loads('{"spacingBounds":{"paper":[0,0,1,1],"paper":[0,0,8,8]}}',
                       object_pairs_hook=verifier.unique_object)

    def test_each_profile_covers_registered_controls_and_unambiguous_composites(self):
        verifier = self.surface_verifier()
        screens = {"tall": [320, 640], "wide": [640, 320]}
        rule = {"from": "button", "to": "paper", "relation": "inside-bottom", "minimum": .2, "scale": "button"}
        note_rule = dict(rule, **{"from": "note"}, profiles=["tall"])
        route = {"spacing": [rule, note_rule]}
        rules = verifier.spacing_by_profile(route, screens)
        with self.assertRaisesRegex(ValueError, "without spacing coverage in wide.*note"):
            verifier.spacing_groups(route, {"button", "note"}, rules)
        for groups, error in (({"button": ["button"]}, "Ambiguous"), ({"button": ["new"]}, "Unknown"),
                              ({"button": ["note"], "paper": ["note"]}, "Ambiguous"),
                              ({"button": ["note"], "note": ["button"]}, "Cyclic"),
                              ({"note": ["button"]}, "without an endpoint in wide")):
            with self.subTest(groups=groups), self.assertRaisesRegex(ValueError, error):
                verifier.spacing_groups(dict(route, spacingGroups=groups), {"button", "note"}, rules)

    def test_whole_game_reconciles_production_routes_states_locales_and_geometry(self):
        verifier = self.surface_verifier()
        action = {"kind": "page", "labels": [], "actions": ["back"], "spacing": [
            {"from": "back", "to": "face", "relation": "inside-bottom", "minimum": .2, "scale": "back"}]}
        expected = {"profiles": {"compact": [360, 780], "wide": [1440, 900]}, "locales": ["en", "de"],
                    "inputDigest": "a" * 64, "surfaces": [dict(action, id="journal", state="open"),
                    dict(action, id="journal", state="empty"), dict(action, id="confirm", state="open")]}
        discovery = {"profiles": {"wide": [1440, 900], "compact": [360, 780]}, "locales": ["de", "en"],
                     "inputDigest": "a" * 64, "unresolved": [], "surfaces": [
                         {"id": "confirm", "state": "open"}, {"id": "journal", "state": "empty"},
                         {"id": "journal", "state": "open"}]}
        self.assertEqual(verifier.reconcile_inventory(expected, discovery), 12)
        for partial, error in ((dict(expected, surfaces=expected["surfaces"][1:]), "missing registrations.*journal"),
                               (dict(expected, locales=["de"]), "missing registrations.*en"),
                               (dict(expected, profiles={"compact": [360, 780]}), "missing registrations.*wide"),
                               (dict(expected, profiles=dict(expected["profiles"], wide=[900, 1440])), "geometry differs")):
            with self.subTest(error=error), self.assertRaisesRegex(ValueError, error):
                verifier.reconcile_inventory(partial, discovery)
        for changed, error in (({"inputDigest": "b" * 64}, "different input snapshot"),
                               ({"unresolved": ["RuntimeOverlay"]}, "Unresolved production entries"),
                               ({"surfaces": discovery["surfaces"][1:]}, "registrations without a source.*confirm"),
                               ({"surfaces": discovery["surfaces"] * 2}, "duplicate discovered surface")):
            with self.subTest(error=error), self.assertRaisesRegex(ValueError, error):
                verifier.reconcile_inventory(expected, dict(discovery, **changed))

    def linked_entries(self, document):
        targets = MARKDOWN_LINK.findall(document.read_text(encoding="utf-8"))
        local_entries = (
            (document.parent / target).resolve()
            for target in targets
            if target.endswith("/SKILL.md") and "://" not in target
        )
        return {entry for entry in local_entries if entry.parent.parent == SKILLS}

    def test_all_catalogs_list_the_same_public_packages(self):
        entries = set(SKILLS.glob("unity-*-skill/SKILL.md"))
        self.assertEqual(len(entries), 10)
        index = json.loads((PROJECT / "skills/ai-index/index.json").read_text(encoding="utf-8"))
        routed = {
            PROJECT / source / "SKILL.md"
            for module in index["modules"]
            for source in module["sources"]
            if re.fullmatch(r"plugin/skills/unity-[a-z0-9-]+-skill", source)
        }
        self.assertEqual(routed, entries)
        self.assertEqual(self.linked_entries(UNITY_ROUTING_GUIDE), entries)
        testing = SKILLS / "unity-testing-skill/SKILL.md"
        packaging = {
            (UNITY_ROUTING_GUIDE.parent / target.split("#", 1)[0]).resolve()
            for target in MARKDOWN_LINK.findall(UNITY_ROUTING_GUIDE.read_text(encoding="utf-8"))
            if target.endswith("#test-packaging")
        }
        self.assertEqual(packaging, {testing})
        self.assertIn("\n## Test packaging\n", testing.read_text(encoding="utf-8"))

    def test_repository_documents_link_every_published_skill(self):
        entries = set(SKILLS.glob("unity-*-skill/SKILL.md"))
        present = [document for document in CATALOG_DOCUMENTS if document.is_file()]
        if not present:
            self.skipTest("No repository catalog document is present")
        for document in present:
            with self.subTest(document=document.relative_to(PROJECT)):
                self.assertEqual(self.linked_entries(document), entries)

    def test_claude_plugin_discovery_and_skill_metadata(self):
        manifest = json.loads((PLUGIN / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["name"], PLUGIN_NAME)
        for field in ("version", "description"):
            self.assertIsInstance(manifest[field], str)
            self.assertTrue(manifest[field].strip())
        folders = sorted(folder for folder in SKILLS.iterdir() if folder.is_dir())
        self.assertTrue(folders)
        for folder in folders:
            with self.subTest(skill=folder.name):
                metadata, instructions = frontmatter((folder / "SKILL.md").read_text(encoding="utf-8"))
                self.assertEqual(metadata["name"], folder.name)
                self.assertTrue(metadata["description"].strip())
                self.assertTrue(instructions.strip())
                # The Codex packages allowed implicit invocation; keep every Skill model-invocable.
                self.assertNotEqual(metadata.get("disable-model-invocation", "false").lower(), "true")
                self.assertFalse((folder / "agents/openai.yaml").exists())

    def test_frontmatter_reader_handles_quotes_and_folded_values(self):
        fields, body = frontmatter('---\nname: "x-skill"\ndescription: >-\n  First line\n  second line\n---\nBody\n')
        self.assertEqual(fields, {"name": "x-skill", "description": "First line second line"})
        self.assertEqual(body, "Body\n")
        for source in ("name: x\n---\n", "---\nname: x\nname: y\n---\n", "---\n  orphan\n---\n"):
            with self.subTest(source=source), self.assertRaises(ValueError):
                frontmatter(source)

    def test_screen_profiles_and_reader_ship_together(self):
        published = SKILLS / "unity-ui-skill"
        for path in ("SKILL.md", "assets/screen-layouts.json", "assets/ScreenLayoutPolicy.cs", "assets/camera-aperture.svg", "references/screen-profiles.md"):
            with self.subTest(path=path):
                self.assertTrue((published / path).is_file())
        policy = json.loads((published / "assets/screen-layouts.json").read_text(encoding="utf-8"))
        self.assertEqual(policy["version"], 2)
        self.assertEqual(policy["edgeActions"]["sideCameraPlacement"], "shift-inward")
        self.assertEqual(policy["edgeActions"]["sideCameraAppearance"], "authored")
        self.assertEqual(policy["edgeActions"]["duoOuterHeader"], "single-row-at-camera")
        self.assertEqual(policy["edgeActions"]["duoOuterOrientation"], "portrait-and-landscape")
        self.assertIn(
            "references/screen-profiles.md#screen-adaptation-regression",
            (published / "SKILL.md").read_text(encoding="utf-8"),
        )
        limits = [profile["maxWidthOverHeight"] for profile in policy["profiles"]]
        self.assertEqual(limits[-1], 0)
        self.assertGreater(limits[0], 0)
        self.assertEqual(limits[:-1], sorted(set(limits[:-1])))
        self.assertEqual(len({p["id"] for p in policy["profiles"]}), len(limits))

    def test_layout_and_gameplay_skills_route_to_existing_game_architecture(self):
        self.assertIn("\n## Existing-game architecture\n", UNITY_CLI_GUIDE.read_text(encoding="utf-8"))
        for name in ("unity-assets-skill", "unity-code-skill"):
            entry = SKILLS / name / "SKILL.md"
            targets = MARKDOWN_LINK.findall(entry.read_text(encoding="utf-8"))
            with self.subTest(skill=name):
                routes = {
                    (entry.parent / target.split("#", 1)[0]).resolve()
                    for target in targets
                    if target.endswith("#existing-game-architecture")
                }
                self.assertEqual(routes, {UNITY_CLI_GUIDE})

    def test_package_links_resolve_and_references_are_linked(self):
        self.assertIn("\n## Standalone CLI\n", UNITY_CLI_GUIDE.read_text(encoding="utf-8"))
        entries = set(SKILLS.glob("unity-*-skill/SKILL.md"))
        for entry in sorted(entries):
            package = entry.parent
            linked_files = set()
            with self.subTest(package=package.name):
                source = entry.read_text(encoding="utf-8")
                self.assertNotIn("qin-unity-csharp-minimal-style", source)
                instructions = source.split("---\n", 2)[2]
                opening = instructions.strip().split("\n\n", 2)[1]
                self.assertTrue(opening.startswith("**Project rules come first.**"))
                self.assertIn("no project or registered shared owner governs Unity CLI", opening)
                standalone_routes = {
                    (package / target.split("#", 1)[0]).resolve()
                    for target in MARKDOWN_LINK.findall(opening)
                    if target.endswith("#standalone-cli")
                }
                self.assertEqual(standalone_routes, {UNITY_CLI_GUIDE})
            for document in sorted(package.rglob("*.md")):
                targets = MARKDOWN_LINK.findall(document.read_text(encoding="utf-8"))
                for target in targets:
                    local_path = target.split("#", 1)[0]
                    if not local_path or "://" in local_path:
                        continue
                    resolved = (document.parent / local_path).resolve()
                    with self.subTest(document=document.relative_to(SKILLS), target=target):
                        routed_entry = document == UNITY_ROUTING_GUIDE and resolved in entries
                        shared_reader = resolved == SKILLS / "unity-code-skill/scripts/read_topic.py"
                        explanation = resolved == TECH_EXPLAIN
                        audit_handoff = (
                            package.name == "unity-assets-skill"
                            and resolved == SKILLS / "unity-game-assets-list-skill/references/asset-audit.md"
                            and target.partition("#")[2] in {
                                "check-sizes-without-launching-unity", "open-selected-assets-in-unity", "resolve-game-ids"
                            }
                        )
                        asset_handoff = (
                            resolved == SKILLS / "unity-assets-skill/SKILL.md"
                            and target.partition("#")[2] in {
                                "admit-artwork-and-textures",
                                "replace-an-asset-and-delete-the-old-version",
                            }
                        )
                        content_review_cases = {
                            SKILLS / "unity-assets-skill/SKILL.md": "trace-a-ui-image-to-painted-output",
                            SKILLS / "unity-assets-skill/references/texture-intake.md": "gold-panner-resource-dictionary-migration",
                        }
                        case_section = content_review_cases.get(document)
                        asset_review = (case_section is not None
                                        and resolved == PERFORMANCE / "references/mobile-content-review.md"
                                        and target.endswith("#" + case_section))
                        review = resolved == PERFORMANCE / "SKILL.md" and target.endswith("#review-every-unity-task")
                        whole_ui = (document == SKILLS / "unity-testing-skill/SKILL.md" and
                                    resolved == SKILLS / "unity-ui-skill/references/layout-and-input.md" and
                                    target.endswith("#run-whole-game-ui-verification"))
                        image_replay = (
                            resolved == PERFORMANCE / "references/performance-cases.md"
                            and target.endswith("#replay-the-image-optimization-examples")
                        )
                        performance_handoff = package == PERFORMANCE and any(
                            resolved == entry_path or (entry_path.parent / "references") in resolved.parents
                            for entry_path in entries
                        )
                        shared_entry = routed_entry or shared_reader or explanation
                        explanation_style = document == TECH_EXPLAIN and resolved == SKILLS / "unity-code-skill/references/unity-csharp-rules.md"
                        server_data_ownership = (
                            package == TECH_EXPLAIN.parent and resolved == SKILLS / "unity-code-skill/references/so-data-controller.md"
                            and target.partition("#")[2] == "choose-the-owner-for-server-data"
                        )
                        explained_source = (
                            package == TECH_EXPLAIN.parent and resolved.suffix == ".cs"
                            and (SKILLS / "unity-code-skill/assets") in resolved.parents
                        )
                        standard_link = audit_handoff or asset_handoff or asset_review or review or image_replay or explanation_style or server_data_ownership or whole_ui or resolved in SHARED_GUIDES
                        duo_route = document in DUO_OWNERS and resolved == DUO_ENTRY
                        duo_reference = package == DUO_ENTRY.parent and resolved in DUO_OWNERS
                        self.assertTrue(
                            shared_entry or standard_link or performance_handoff or explained_source
                            or duo_route or duo_reference or package in resolved.parents
                        )
                        self.assertTrue(resolved.is_file())
                        linked_files.add(resolved)
            with self.subTest(package=package.name):
                self.assertFalse(set((package / "references").glob("*.md")) - linked_files)
