"""Exercise the public asset review commands against disposable Unity source trees."""

import csv
from hashlib import sha256
import http.client
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace
from urllib.parse import urlsplit
import unittest
from unittest.mock import patch

try:
    from PIL import Image
except ImportError as error:  # The image scripts under test import Pillow at module level.
    raise unittest.SkipTest(f"Requires Pillow 10.1 or newer for the image scripts ({error})") from None

ROOT = Path(__file__).resolve().parents[4]
SCRIPTS = ROOT / "plugin/skills/unity-game-assets-list-skill/scripts"
sys.path.insert(0, str(SCRIPTS))
import audit_assets as audit
import asset_routes
import player_assets
from hidden_process import hidden_process_options

LEAF = "Assets/Old.png"
ART = "Assets/Resources/Preview.png"
SHADER = "Assets/Beam.shader"
FX = "Assets/Beam.prefab"
SKILL = "Assets/Orb.png"
SCENE = "Assets/Start.unity"


class AssetAuditTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.project = self.root / "Game"
        for name in ("Assets/Resources", "Assets/Diagnostics", "ProjectSettings", "Packages"):
            (self.project / name).mkdir(parents=True)
        self.guid = {}
        for i, name in enumerate([LEAF, ART, SKILL, SHADER, FX, SCENE], 1):
            self.guid[name] = f"{i:032x}"
            path = self.project / name
            Path(str(path) + ".meta").write_text(f"guid: {self.guid[name]}\n")
            if name.endswith(".png"):
                image = Image.new("RGBA", (64, 32), (231, 74, 0, 0))
                image.putpixel((7, 4), (255, 255, 255, 255))
                image.save(path)
            else:
                path.write_text("guid: " + self.guid[SHADER] if name == FX else "source")
        self.write("Game/Assets/Rules.json", {"classes": [{"key": 4, "skill": [91]}],
                                            "skills": [{"key": 91, "fx": 8, "icon": SKILL}]})
        self.git("init", "-q")
        self.commit()
        self.inventory = dict(schema="unity-player-assets/1", target="Android", profile="test",
                              editorVersion="6000", capturedAt="test", issues=[], sizeBasis="source-file",
                              scenes=[SCENE], sceneGuids=[self.guid[SCENE]], addressableScenes=[],
                              sourceChangedDuringCapture=False, assets=[self.packed(SCENE, "scene"), self.packed(ART)])
        self.probe = dict(schema="unity-asset-probe/1", target="Android", version="6000", project=str(self.project),
                          fullGraph=True, rows=[dict(path=p, guid=g, incoming=[], observations=[]) for p, g in self.guid.items()])
        self.routes = dict(schema="unity-asset-routes/1", unresolved=[], roots=dict(
            live=[], saved=[], remote=[], fallback=[], test=["preview"], authoring=[]),
            tables=[dict(file="Assets/Rules.json", rows="classes", id="key", prefix="class:",
                         links={"skill": "skill:"}, root="live"),
                    dict(file="Assets/Rules.json", rows="skills", id="key", prefix="skill:",
                         links={"fx": "fx:"}, assets=["icon"])],
            nodes=[dict(id="fx:8", assets=[FX], links=["class:4"]), dict(id="preview", assets=[ART, SHADER])],
            reviews=[dict(path=p, guid=g, checks={k: f"Fixture reviewed {k} at revision one" for k in asset_routes.CHECKS})
                     for p, g in self.guid.items()])
        self.refresh()
        self.options = ("--inventory", "inventory.json", "--probe", "probe.json", "--routes", "routes.json")

    def write(self, name, data):
        (self.root / name).write_text(json.dumps(data), encoding="utf-8")

    def packed(self, name, cause="resources"):
        return dict(path=name, bytes=(self.project / name).stat().st_size,
                    includedBy=[cause], sceneIndices=[0] if cause == "scene" else [])

    def refresh(self):
        stamp = player_assets.source_fingerprint(self.project, direct=True)
        self.inventory["sourceInputsFingerprint"] = self.probe["sourceInputsFingerprint"] = stamp
        self.routes["sourceInputsFingerprint"] = stamp
        self.write("inventory.json", self.inventory)
        self.probe["inventorySha256"] = audit.digest(self.root / "inventory.json")
        self.write("probe.json", self.probe)
        self.write("routes.json", self.routes)

    def git(self, *args):
        return audit.git(self.project, "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                         "-c", "commit.gpgsign=false", *args)

    def commit(self):
        self.git("add", "Assets")
        self.git("commit", "-qm", "Update disposable inputs")

    def run_cli(self, *args, fails=False):
        result = subprocess.run([sys.executable, "-B", str(SCRIPTS / "audit_assets.py"),
                                 args[0], "--project", str(self.project), *args[1:]], cwd=self.root,
                                text=True, capture_output=True, timeout=30, **hidden_process_options())
        self.assertEqual(result.returncode, 2 if fails else 0, result.stderr or result.stdout)
        return result.stderr if fails else json.loads(result.stdout)

    def scan(self, name, *args):
        self.run_cli("scan", *self.options, "--out", name, *args)
        return audit.unique(audit.read(self.root / name / "audit.json")["rows"])

    def texture_cli(self, *args, fails=False):
        command = [sys.executable, "-B", str(SCRIPTS / "optimize_textures.py"), *args]
        r = subprocess.run(command, cwd=self.root, text=True, capture_output=True, timeout=40,
                           **hidden_process_options())
        self.assertEqual(r.returncode, 2 if fails else 0, r.stderr or r.stdout)
        return r.stderr if fails else json.loads(r.stdout)

    def test_bounds_include_fallback_peak_and_never_infer_dead_from_absence(self):
        from texture_budget import budget
        row = dict(path=ART, guid=self.guid[ART], image=dict(width=1400, height=1364))
        hidden = dict(state="home", kind="hidden", proof="Camera takes this slot")
        wide = dict(state="wide", kind="draw", proof="Open departure", box=[1087, 1060], fit="contain", zoom=1)
        other = dict(state="portrait", kind="fallback", proof="Bag layout", box=[1478, 1439], fit="contain", zoom=1)
        record = dict(guid=row["guid"], coverage="Both layouts and camera", complete=True, uses=[hidden])
        self.assertEqual(budget(row, record)["decision"], "inspect")
        record["uses"].extend([wide, other])
        self.assertEqual(budget(row, record)["decision"], "preserve")
        for kind in ["loaded", "unknown", "authoring", "special"]:
            partial = dict(record, uses=[wide, dict(hidden, kind=kind)])
            self.assertEqual(budget(row, partial)["decision"], "inspect")
        self.assertEqual(budget(row, dict(record, complete=False))["decision"], "inspect")
        with self.assertRaisesRegex(ValueError, "identity"):
            budget(row, dict(record, guid="0"*32))

    def test_frame_grid_scale_limit_and_uv_coverage(self):
        from texture_budget import budget, projected
        row = dict(path=ART, guid=self.guid[ART], image=dict(width=2048, height=2048))
        burst = dict(state="burst", kind="draw", proof="Emission and panel caps", fit="effect",
                     box=[390, 390], longCap=1280, maxScale=2, fraction=.132, zoom=1.75)
        item = dict(guid=row["guid"], complete=True, coverage="All hosts", grid=[8, 8],
                    align=16, independentCells=True, uses=[burst])
        result = budget(row, item)
        self.assertEqual((result["peakCell"], result["target"]), ([181, 181], [1536, 1536]))
        self.assertEqual(projected(dict(burst, box=[390, 780]), [256, 256]), [148, 148])
        self.assertEqual(budget(row, dict(item, independentCells=False))["decision"], "inspect")
        use = dict(box=[100, 200], fit="cover", zoom=1.5, uv=[.5, 1])
        self.assertEqual(projected(use, [400, 100]), [1200, 300])
        self.assertEqual(projected(dict(use, fit="stretch"), [400, 100]), [300, 300])
        self.assertEqual(projected(dict(use, fit="contain"), [400, 100]), [300, 75])
        with self.assertRaises(ValueError):
            budget(row, dict(item, grid=[7, 8]))
        for bad in (0, -1, False, float("inf"), float("nan")):
            with self.assertRaises(ValueError):
                projected(dict(burst, zoom=bad), [256, 256])
        row["unity"] = dict(observations=[dict(width=1600, height=100)])
        self.assertEqual(budget(row, item)["decision"], "inspect")

    def test_optimize_png_cli_and_check_native_receipt(self):
        (self.project / ".gitignore").write_text("/Cache/\n")
        run = self.project / "Cache/temp-check"
        run.mkdir(parents=True)
        picture = self.project / LEAF
        meta = Path(str(picture) + ".meta")
        meta.write_text(meta.read_text() + "TextureImporter:\n  textureType: 0\n  spriteMode: 0\n"
                        "  isReadable: 0\n  nPOTScale: 0\n  sRGBTexture: 1\n")
        sheet = Image.new("RGBA", (64, 32), (252, 10, 0, 255))
        sheet.paste((0, 0, 255, 255), (32, 0, 64, 32))
        sheet.save(picture, compress_level=0)
        self.commit()
        self.refresh()
        self.scan("initial")
        before = picture.read_bytes(), meta.read_bytes()
        args = ["--audit", "initial/audit.json"]
        template = self.texture_cli("plan", *args, "--template")
        item = audit.unique(template["rows"])[LEAF]
        item.update(complete=True, role="flipbook", coverage="All active poses",
                    grid=[2, 1], independentCells=True, uses=[
                        dict(state="play", proof="Limited cell size", kind="draw",
                             fit="stretch", box=[16, 16], zoom=1)])
        self.write("bounds.json", template)
        args += ["--bounds", "bounds.json"]
        self.assertEqual(audit.unique(self.texture_cli("plan", *args)["rows"])[LEAF]["target"], [32, 16])
        apply = ["apply", *args, "--work", str(run), "--project", str(self.project), "--path", LEAF]
        self.texture_cli(*apply, "--path", SKILL, fails=True)
        self.assertEqual(before, (picture.read_bytes(), meta.read_bytes()))
        self.write("bounds.json", dict(template, target="other"))
        self.assertIn("fingerprint", self.texture_cli(*apply, fails=True))
        self.write("bounds.json", template)
        receipt = self.texture_cli(*apply, "--rgb-error", "2")
        self.write("delivery.json", receipt)
        self.assertEqual(before[1], meta.read_bytes())
        self.assertLess(picture.stat().st_size, len(before[0]))
        with Image.open(picture) as png:
            self.assertEqual(png.size, (32, 16))
            self.assertEqual(png.getpixel((15, 0)), (250, 10, 0, 255))
            self.assertEqual(png.getpixel((16, 0)), (0, 0, 255, 255))
        self.assertIn("inputs changed", self.texture_cli(*apply, fails=True))
        native = audit.unique(self.probe["rows"])[LEAF]
        native.update(width=32, height=16)
        self.refresh()
        self.scan("after")
        verify = ["verify", "--audit", "after/audit.json", "--receipt", "delivery.json", "--probe", "probe.json"]
        result = self.texture_cli(*verify)
        self.assertEqual(result["sourceBytesSaved"], len(before[0])-picture.stat().st_size)
        native["width"] = 16
        self.refresh()
        self.assertIn("pixel budget", self.texture_cli(*verify, fails=True))

    def test_lossless_png_preserves_hidden_color_and_rejects_custom_metadata(self):
        from optimize_textures import encode
        from io import BytesIO
        from PIL.PngImagePlugin import PngInfo
        file = self.project / LEAF
        with Image.open(file) as image:
            new = encode(file, list(image.size), [1, 1])
            with Image.open(BytesIO(new)) as got:
                self.assertEqual(got.tobytes(), image.tobytes())
            meta = PngInfo()
            meta.add_text("author", "Source")
            image.save(file, pnginfo=meta)
        with self.assertRaisesRegex(ValueError, "metadata"):
            encode(file, [32, 16], [1, 1])

    def test_matching_groups_and_verified_use(self):
        import texture_review

        (self.project / "Assets/Editor").mkdir()
        copy = self.project / "Assets/Editor/Copy.png"
        with Image.open(self.project / ART) as original:
            original.save(copy, compress_level=0)
        with Path(str(copy) + ".meta").open("w") as stream:
            stream.write("TextureImporter:\n  maxTextureSize: 256\n  platformSettings:\n")
            stream.write("  - serializedVersion: 4\n    buildTarget: DefaultTexturePlatform\n    maxTextureSize: 512\n    overridden: 0\n")
            stream.write("  - serializedVersion: 4\n    buildTarget: Android\n    maxTextureSize: 128\n    overridden: 1\n")
        self.refresh()
        self.scan("group")
        report = audit.read(self.root / "group/audit.json")
        note = dict(path=ART, action="resized", use="Control", zoom="1x", proof="Desktop", peak=[48, 24], native=[64, 32], before=[128, 64, 1200])
        evidence = dict(schema="unity-texture-use/1", sourceInputsFingerprint=report["sourceInputsFingerprint"], rows=[note])
        summary = texture_review.analyze(report, evidence)
        sources = audit.unique(report["rows"])
        editor = sources["Assets/Editor/Copy.png"]["textureReview"]
        self.assertTrue(editor["editor"])
        self.assertEqual((editor["match"], editor["defaultLimit"]), ("pixels", 512))
        self.assertEqual(editor["overrides"], {"Android": 128})
        self.assertEqual(summary["repeatedBytes"], sources[ART]["bytes"] * 2)
        self.assertEqual(sources[ART]["textureReview"]["peak"], [48, 24])
        self.assertEqual(sources[ART]["textureReview"]["group"], editor["group"])
        with self.assertRaisesRegex(ValueError, "stale"):
            texture_review.analyze(report, dict(evidence, sourceInputsFingerprint="old"))
        del note["peak"]
        with self.assertRaisesRegex(ValueError, "peak"):
            texture_review.analyze(report, evidence)

    def test_packed_plan_and_bottom_up_native_png_proof(self):
        self.scan("before")
        report = audit.read(self.root / "before/audit.json")
        report["playerStatus"] = "current"
        report["player"] = self.inventory
        self.write("review.json", report)
        args = ["--audit", "review.json"]
        plan = self.texture_cli("plan", *args, "--packed")
        self.assertEqual([row["path"] for row in plan["rows"]], [ART])
        self.assertEqual(plan["withoutScene"], 1)
        self.assertEqual(plan["sourceBytes"], (self.project / ART).stat().st_size)
        with Image.open(self.project / ART) as image:
            pixels = image.transpose(Image.Transpose.FLIP_TOP_BOTTOM).tobytes()
        row = dict(path=ART, guid=self.guid[ART], format="RGBA32", mips=1, width=64, height=32,
                   nativeRgbaSha256=sha256(pixels).hexdigest())
        proof = dict(self.probe, rows=[row])
        self.write("pixels.json", proof)
        self.write("baseline.json", dict(proof, sourceInputsFingerprint="original"))
        command = ["verify-native", *args, "--probe", "pixels.json"]
        self.assertEqual(self.texture_cli(*command, "--before", "baseline.json")["verified"], 1)
        for field, bad in (("format", "ETC2_RGBA8"), ("mips", 2), ("guid", "f"*32), ("nativeRgbaSha256", "0"*64)):
            self.write("pixels.json", dict(proof, rows=[dict(row, **{field: bad})]))
            self.texture_cli(*command, fails=True)
        self.write("pixels.json", proof)
        self.write("baseline.json", dict(proof, rows=[dict(row, nativeRgbaSha256="f"*64)]))
        self.assertIn("Baseline", self.texture_cli(*command, "--before", "baseline.json", fails=True))

    def test_git_package_staging_requires_the_exact_unity_lock(self):
        name, version = "com.example.game", "https://example.invalid/game.git#v1"
        cached = self.project / "Library/PackageCache" / (name + "@abc")
        cached.mkdir(parents=True)
        self.write(cached / "package.json", dict(name=name, version="1.0"))
        link = self.project / "Library/PackageManager/ProjectCache"
        link.parent.mkdir()
        record = (f"packages:\n- packageId: {name}@{version}\n  isInstalled: 1\n"
                  f"  resolvedPath: {json.dumps(str(cached))}\n  git:\n    hash: {'a'*40}\n")
        self.write(self.project / "Packages/packages-lock.json",
                   dict(dependencies={name: dict(source="git", version=version, hash="a"*40)}))
        dest = self.root / "staging"
        dest.mkdir()
        for mismatch in (record.replace("a"*40, "b"*40), record + record, record.replace("#v1", "#v2")):
            link.write_text(mismatch)
            player_assets.embed_resolved_packages(self.project, dest)
            self.assertFalse((dest / name).exists())
        link.write_text(record)
        player_assets.embed_resolved_packages(self.project, dest)
        self.assertEqual((dest / name / "package.json").read_bytes(), (cached / "package.json").read_bytes())

    def test_live_reopens_current_cache_and_expires_only_when_idle(self):
        from review_project import saved_gallery
        (self.project / ".gitignore").write_text("/Cache/\n")
        (self.project / "ProjectSettings/ProjectVersion.txt").write_text("m_EditorVersion: 6000.0.0f1")
        for row, kind in zip(self.inventory["assets"], ("SceneAsset", "Texture2D")):
            row.update(type=kind, sceneIndices=[0])
        self.refresh()
        command = [sys.executable, "-B", str(SCRIPTS / "review_project.py"), "--project", str(self.project)]
        options = dict(cwd=self.root, env=dict(os.environ, HOME=str(self.root), USERPROFILE=str(self.root)),
                       **hidden_process_options())
        captured = subprocess.run(command + ["--inventory", "inventory.json", "--language", "zh"],
                                  check=True, capture_output=True, timeout=30, **options)
        page = Path(json.loads(captured.stdout)["index"])
        page.write_text(page.read_text(encoding="utf-8").replace("</body>", "<script>stale()</script></body>"),
                        encoding="utf-8")
        self.assertIn(b"stale()", page.read_bytes())
        args = SimpleNamespace(build_target="iOS", title=None, language="zh", initial_scene=None, idle_timeout=2)
        self.assertIsNone(saved_gallery(self.project, args))
        args.build_target = "Android"
        ready = self.root / "ready.txt"
        with ready.open("wb") as log:
            proc = subprocess.Popen(command + ["--live", "--build-target", "Android", "--idle-timeout", "2"],
                                    stdout=log, stderr=subprocess.STDOUT, **options)
            try:
                deadline = time.monotonic() + 12
                while b"\n" not in ready.read_bytes() and proc.poll() is None and time.monotonic() < deadline:
                    time.sleep(.05)
                summary = json.loads(ready.read_bytes())
                self.assertTrue(summary["reused"])
                self.assertEqual(Path(summary["index"]), page)
                url = urlsplit(summary["url"])

                def get(path):
                    conn = http.client.HTTPConnection(url.hostname, url.port, timeout=4)
                    try:
                        conn.request("GET", path)
                        response = conn.getresponse()
                        return response.status, response.read()
                    finally:
                        conn.close()

                self.assertEqual(get("/")[0], 404)
                self.assertEqual(get(url.path + "audit.json")[0], 404)
                status, content = get(url.path)
                self.assertEqual(status, 200)
                self.assertNotIn(b"stale()", content)
                self.assertIn(b"setTimeout(checkFiles, 800)", content)
                self.assertIn(ART.encode(), content)
                revision = get(url.path + "revision")
                for _ in range(3):
                    time.sleep(.8)
                    self.assertEqual(get(url.path + "revision"), revision)
                (self.project / ART).unlink()
                self.assertNotEqual(get(url.path + "revision"), revision)
                self.assertNotIn(ART.encode(), get(url.path)[1])
                self.assertIsNone(saved_gallery(self.project, args))
                self.assertEqual(proc.wait(timeout=8), 0)
            finally:
                if proc.poll() is None:
                    proc.terminate()
                    proc.wait(timeout=5)

    def test_isolated_import_size_requires_same_serialized_identity(self):
        from review_project import reconcile_serialized_sizes
        isolated = self.root / "Isolated"
        (isolated / "Assets").mkdir(parents=True)
        name = "Assets/Generated.asset"
        for root, data in ((self.project, b"source"), (isolated, b"reserialized")):
            (root / name).write_bytes(data)
            (root / (name + ".meta")).write_text("guid: " + "a" * 32)
        receipt = {"assets": [dict(path=name, bytes=12)]}
        reconcile_serialized_sizes(self.project, isolated, receipt)
        self.assertEqual(receipt["assets"][0]["bytes"], 6)
        self.assertEqual(receipt["isolatedImportBytes"][name], 12)
        (isolated / (name + ".meta")).write_text("guid: " + "b" * 32)
        with self.assertRaisesRegex(ValueError, "does not match"):
            reconcile_serialized_sizes(self.project, isolated, {"assets": [dict(path=name, bytes=12)]})

    def test_inline_styles_and_dynamic_keys_are_distinct_evidence(self):
        (self.project / "Assets/UI").mkdir()
        markup = "Assets/UI/Profile.uxml"
        (self.project / markup).write_text(
            """<ui:Image style="background-image: url('../Resources/Preview.png');" />""")
        script = "Assets/Loader.cs"
        (self.project / script).write_text('Load("caption-" + name); Load("Assets/" + root);')
        caption = "Assets/UI/caption-title.png"
        selected = {caption, ART, LEAF}
        _, incoming, hints = asset_routes.source_graph(self.project, list(audit.sources(self.project)), selected)
        self.assertIn(markup, incoming[ART])
        self.assertIn(script, hints[caption])
        self.assertFalse(incoming[caption])
        self.assertNotIn(script, hints[LEAF])

    def test_live_scene_removes_missing_identity_and_refreshes_replacements(self):
        from live_gallery import Gallery
        from player_gallery import render_page
        review = self.project / "Cache/temp-gallery/review"
        review.mkdir(parents=True)
        file = self.project / ART
        meta = Path(str(file) + ".meta")
        self.write(review / "audit.json", dict(project=str(self.project), playerStatus="current",
                                                rows=[dict(path=ART, guid=self.guid[ART])]))
        item = dict(path=ART, bytes=file.stat().st_size, type="Texture2D", sceneIndices=[0])
        render_page(review / "index.html", dict(sceneOnly=True, standalone=True, assets=[item],
                                                scenes=[SCENE], issues=[]))
        gallery = Gallery(self.project, review, "Start")

        def assets():
            gallery.refresh()
            return json.loads(gallery.page.split(b'id="data">')[1].split(b'</script>')[0])["assets"]

        self.assertEqual(assets(), [item])
        initial = gallery.revision
        file.unlink()
        self.assertFalse(assets())
        self.assertNotEqual(initial, gallery.revision)
        file.write_bytes((self.project / LEAF).read_bytes())
        self.assertIn("preview", assets()[0])
        meta.write_text("guid: " + "f" * 32)
        self.assertFalse(assets())
        self.assertIn(b'fetch("revision"', gallery.page)

    def test_review_binds_all_three_outputs_to_the_game_cache(self):
        (self.project / "ProjectSettings/ProjectVersion.txt").write_text("m_EditorVersion: 6000.0.0f1")
        command = [sys.executable, "-B", str(SCRIPTS / "review_project.py"), "--project", str(self.project),
                   "--language", "zh", "--title", "Game </script>", "--edge", "64"]
        # Exercise the standalone install even on a host with a personal Workflow installation.
        options = dict(cwd=self.root, env=dict(os.environ, HOME=str(self.root), USERPROFILE=str(self.root)), timeout=30, text=True, capture_output=True, **hidden_process_options())
        denied = subprocess.run(command, **options)
        self.assertEqual(denied.returncode, 2, denied.stderr)
        self.assertFalse((self.project / "Cache").exists())
        (self.project / ".gitignore").write_text("/Cache/\n")
        before = player_assets.source_fingerprint(self.project, direct=True)
        first = json.loads(subprocess.run(command, check=True, **options).stdout)
        page = Path(first["index"])
        self.assertEqual(page.parents[2], self.project / "Cache")
        self.assertTrue(page.parents[1].name.startswith("temp-"))
        self.assertEqual({p.name for p in page.parent.iterdir()}, {"index.html", "assets.csv", "audit.json"})
        raw = page.read_text(encoding="utf-8")
        view = json.loads(re.search(r'<script type="application/json" id="data">(.*?)</script>', raw)[1])
        self.assertEqual((view["title"], view["locale"], view["scenes"]), ("Game </script>", "zh", []))
        self.assertNotIn(str(self.project), raw)
        self.assertTrue(view["sceneOnly"])
        self.assertEqual(view["assets"], [])
        self.assertEqual(first["previews"], 0)
        self.assertNotIn("audit", view)
        report = audit.read(page.parent / "audit.json")
        rows = audit.unique(report["rows"])
        self.assertEqual((rows[ART]["image"]["width"], rows[ART]["image"]["height"]), (64, 32))
        self.assertIn("long-edge", rows[ART]["flags"])
        self.assertIn(LEAF, rows)
        self.assertFalse(any(name.endswith(".meta") for name in rows))
        with (page.parent / "assets.csv").open(encoding="utf-8-sig", newline="") as stream:
            self.assertEqual({r["path"] for r in csv.DictReader(stream)}, set(rows))
        self.assertEqual(report["bytes"], sum(r["bytes"] for r in rows.values()))
        self.assertEqual(player_assets.source_fingerprint(self.project, direct=True), before)
        (self.project / "Assets/Added.txt").write_text("new")
        fresh = json.loads(subprocess.run(command, check=True, **options).stdout)
        self.assertNotEqual(first["index"], fresh["index"])
        self.assertEqual(fresh["count"], first["count"] + 1)
        self.assertEqual(page.read_text(encoding="utf-8"), raw)

    def test_review_resolves_only_the_registered_current_player_gallery(self):
        (self.project / ".gitignore").write_text("/Cache/\n")
        (self.project / "ProjectSettings/ProjectVersion.txt").write_text("m_EditorVersion: 6000.0.0f1")
        self.refresh()
        for row, kind in zip(self.inventory["assets"], ("SceneAsset", "Texture2D")):
            row.update(type=kind, sceneIndices=[0])
        owner = self.root / "YoFaAssets"
        (owner / "website/package-size").mkdir(parents=True)
        registry = "YoFaAssets/website/project-links.json"
        self.write(registry, {"game-systems-example": {"projectPath": "../Game"}})
        self.write("YoFaAssets/website/package-size/sources.json", {"inventoryTargets": {"example": "Android"}})
        receipt = owner / "Cache/remote-yofa-assets-site/player-assets/example/inventory.json"
        receipt.parent.mkdir(parents=True)
        self.write(receipt, self.inventory)
        command = [sys.executable, "-B", str(SCRIPTS / "review_project.py"), "--project", str(self.project)]

        def review(*args):
            return subprocess.run(command + list(args), cwd=self.root, timeout=30, text=True, capture_output=True,
                                  env=dict(os.environ, HOME=str(self.root), USERPROFILE=str(self.root)),
                                  **hidden_process_options())

        result = review()
        self.assertEqual(result.returncode, 0, result.stderr)
        summary = json.loads(result.stdout)
        page = Path(summary["index"])
        text = page.read_text()
        view = json.loads(re.search(r'<script type="application/json" id="data">(.*?)</script>', text)[1])
        self.assertEqual((view["projectId"], view["target"], view["sceneGuids"]), ("example", "Android", [self.guid[SCENE]]))
        self.assertEqual(summary["playerBytes"], sum(row["bytes"] for row in self.inventory["assets"]))
        player = audit.unique(view["assets"])
        self.assertTrue(view["sceneOnly"])
        self.assertEqual(set(player), {ART, SCENE})
        self.assertEqual(summary["previews"], 1)
        self.assertNotIn("audit", view)
        self.assertNotIn("flags", player[ART])
        self.assertNotIn("review", player[ART])
        self.assertEqual(player[ART]["dimensions"], [64, 32])
        self.assertTrue(player[ART]["preview"].startswith("data:image/webp;base64,"))
        for unwanted in (LEAF, "extraSources", "review-tools", "optgroup", "choices.push", "function createProjectBrowser"):
            self.assertNotIn(unwanted, text)
        report = audit.read(page.parent / "audit.json")
        rows = audit.unique(report["rows"])
        self.assertEqual(rows[ART]["textureReview"]["group"], rows[LEAF]["textureReview"]["group"])
        self.assertEqual(rows[ART]["sceneIndices"], [0])
        self.assertEqual(report["player"]["bytes"], summary["playerBytes"])
        seed = self.texture_cli("plan", "--audit", str(page.parent / "audit.json"), "--template", "--scene", "Start")
        self.assertEqual([r["path"] for r in seed["rows"]], [ART])
        seed["rows"][0].update(coverage="Both orientations", complete=True, uses=[
            dict(kind="draw", state="open", proof="Control", box=[32, 16], fit="cover", zoom=1)])
        self.write("bounds.json", seed)
        checked = json.loads(review("--bounds", "bounds.json", "--probe", "probe.json").stdout)
        checked_file = Path(checked["index"]).parent / "audit.json"
        details = audit.unique(audit.read(checked_file)["rows"])[ART]["textureReview"]
        self.assertEqual(details["budget"]["target"], [32, 16])
        self.assertNotIn("Both orientations", checked_file.with_name("index.html").read_text())
        comparison = self.texture_cli("compare", "--scene", "Start", "--before", str(page.parent / "audit.json"),
                                      "--audit", str(checked_file))
        self.assertEqual(comparison["changes"], [])
        self.assertEqual(comparison["sourceBytesSaved"], 0)
        # Shared images belong once in each referencing scene. Unassigned images stay off the page.
        other = "Assets/Other.unity"
        multi = dict(self.inventory, addressableScenes=[other], sceneGuids=[self.guid[SCENE], "a" * 32],
                     assets=[self.inventory["assets"][0], dict(self.inventory["assets"][1], sceneIndices=[0, 1]),
                             dict(self.packed(LEAF), type="Texture2D")])
        self.write(receipt, multi)
        evidence = {"schema": "unity-texture-use/1", "sourceInputsFingerprint": report["sourceInputsFingerprint"],
                    "rows": [dict(path=ART, action="preserve", use="Modal", zoom="Full display", proof="Scene inspection")]}
        self.write("usage.json", evidence)
        shared = json.loads(review("--usage", "usage.json", "--language", "zh").stdout)
        html = Path(shared["index"]).read_text(encoding="utf-8")
        gallery = json.loads(re.search(r'id="data">(.*?)</script>', html)[1])
        self.assertEqual(gallery["scenes"] + gallery["addressableScenes"], [SCENE, other])
        self.assertEqual(set(audit.unique(gallery["assets"])), {ART, SCENE})
        self.assertEqual(audit.unique(gallery["assets"])[ART]["sceneIndices"], [0, 1])
        self.assertEqual(shared["textures"]["reviewed"], 1)
        self.assertEqual(shared["previews"], 1)
        for unwanted in (LEAF, "Scene inspection", "Project review", "All build inputs", "review-tools"):
            self.assertNotIn(unwanted, html)
        changed = dict(self.inventory["assets"][1], bytes=999)
        self.write(receipt, dict(self.inventory, assets=[self.inventory["assets"][0], changed]))
        isolated = json.loads(review("--inventory", str(receipt)).stdout)
        separate = audit.read(Path(isolated["output"]) / "audit.json")
        self.assertEqual(audit.unique(separate["rows"])[ART]["packedBy"], [])
        self.assertEqual(separate["bytes"], report["bytes"])
        self.assertEqual(isolated["playerBytes"], self.inventory["assets"][0]["bytes"] + 999)
        self.write(receipt, dict(self.inventory, target="iOS"))
        self.assertEqual(json.loads(review().stdout)["playerStatus"], "unavailable")
        self.write(receipt, self.inventory)
        (self.project / "Assets/Changed.txt").write_text("new revision")
        stale = json.loads(review("--yofa-root", str(owner)).stdout)
        self.assertEqual(stale["playerStatus"], "unavailable")
        self.assertIsNone(stale["playerBytes"])
        self.assertEqual(stale["previews"], 0)
        self.assertNotIn("player", audit.read(Path(stale["output"]) / "audit.json"))
        self.assertEqual(review("--inventory", str(receipt)).returncode, 2)
        self.write(registry, {"game-systems-example": {"projectPath": "../Other"}})
        self.assertEqual(review("--yofa-root", str(owner)).returncode, 2)

    def test_asset_sizes_reasons_and_quick_scene_scope(self):
        self.run_cli("scan", "--inventory", "inventory.json", "--scene-id", self.guid[SCENE], "--quick", "--out", "fast")
        self.assertEqual(audit.read(self.root / "fast/audit.json")["count"], 1)
        self.write("expected.json", [dict(path=SKILL, ppu=1000, sourcePixels=[12, 12], maxDisplayPixels=[8, 4])])
        self.probe["rows"][2].update(width=16, height=8, effectivePPU=100, sprites=1)
        self.refresh()
        row = self.scan("deep", "--edge", "64", "--max-bytes", "1", "--spec", "expected.json")[SKILL]
        self.assertEqual(row["decision"], "keep")
        self.assertEqual(row["image"]["hiddenColorPixels"], 2047)
        self.assertEqual(row["image"]["alpha16Bounds"], [7, 4, 8, 5])
        self.assertTrue({"long-edge", "large-file", "import-resized", "hidden-rgb", "mostly-transparent",
                         "wrong-ppu", "wrong-source-size", "check-oversampling"}.issubset(row["flags"]))
        with (self.root / "deep/assets.csv").open(encoding="utf-8-sig") as stream:
            record = next(x for x in csv.DictReader(stream) if x["path"] == SKILL)
        self.assertEqual(int(record["bytes"]), (self.project / SKILL).stat().st_size)

    def test_hidden_skill_cycle_and_shared_test_shader(self):
        rows = self.scan("result")
        self.assertEqual(rows[SHADER]["routes"]["live"], ["class:4", "skill:91", "fx:8", FX, SHADER])
        self.assertIn("test", rows[SHADER]["routes"])
        self.assertEqual(rows[SHADER]["decision"], "keep")
        self.assertEqual(rows[ART]["decision"], "exclude")
        self.assertEqual(rows[LEAF]["decision"], "retire")
        self.run_cli("retire", *self.options, "--path", SKILL, "--apply", fails=True)
        self.assertTrue((self.project / SKILL).is_file())

    def test_any_persistent_or_fallback_route_wins(self):
        for kind in ("saved", "remote", "fallback", "authoring"):
            self.routes["roots"][kind] = ["secret"]
            self.routes["nodes"].append(dict(id="secret", assets=[LEAF]))
            self.refresh()
            self.assertEqual(self.scan(kind)[LEAF]["decision"], "keep")
            self.routes["roots"][kind] = []
            self.routes["nodes"].pop()

    def test_gaps_partial_graph_or_missing_checks_block_retirement(self):
        self.routes["roots"]["remote"] = ["event:404"]
        self.refresh()
        self.assertEqual(self.scan("gap")[LEAF]["decision"], "review")
        self.routes["roots"]["remote"] = []
        self.probe["fullGraph"] = False
        self.refresh()
        self.assertEqual(self.scan("partial")[LEAF]["decision"], "review")
        self.probe["fullGraph"] = True
        self.routes["reviews"][0]["checks"]["savesAndRemote"] = "<migration and catalog revisions checked>"
        self.refresh()
        self.assertEqual(self.scan("placeholders")[LEAF]["decision"], "review")
        self.routes["reviews"][0]["checks"].pop("savesAndRemote")
        self.refresh()
        self.assertEqual(self.scan("incomplete")[LEAF]["decision"], "review")
        self.run_cli("retire", *self.options, "--path", LEAF, "--apply", fails=True)

    def test_test_only_shader_exclude_by_root_and_preserve(self):
        self.routes["tables"] = []
        self.routes["nodes"] = [dict(id="preview", assets=[FX])]
        self.inventory["assets"].append(self.packed(SHADER, "local-addressables"))
        self.refresh()
        self.assertEqual(self.scan("test-only")[SHADER]["decision"], "exclude")
        self.run_cli("retire", *self.options, "--path", SHADER, "--apply", fails=True)
        self.run_cli("exclude", *self.options, "--path", SHADER, "--to", "Assets/Diagnostics/Beam.shader",
                     "--apply", fails=True)
        self.assertTrue((self.project / SHADER).exists())

    def test_runtime_binding_direct_dependency_or_literal_veto(self):
        self.probe["rows"][0]["observations"] = [dict(width=0, height=0, kind="material-slot")]
        self.refresh()
        self.assertEqual(self.scan("seen")[LEAF]["decision"], "keep")
        self.probe["rows"][0].update(observations=[], incoming=[SCENE])
        self.refresh()
        self.assertEqual(self.scan("linked")[LEAF]["decision"], "review")
        self.probe["rows"][0]["incoming"] = []
        (self.project / "Assets/Load.cs").write_text('Load("atlas/Old");')
        self.refresh()
        self.assertEqual(self.scan("literal")[LEAF]["literalHints"], ["Assets/Load.cs"])

    def test_wrong_profile_snapshot_or_tampered_inventory(self):
        self.probe["target"] = "StandaloneOSX"
        self.refresh()
        self.run_cli("scan", *self.options, "--out", "wrong", fails=True)
        self.probe["target"] = "Android"
        self.refresh()
        self.inventory["assets"].pop()
        self.write("inventory.json", self.inventory)
        self.assertEqual(self.scan("altered")[LEAF]["decision"], "review")
        (self.project / LEAF).write_bytes(b"changed after the scan")
        self.run_cli("retire", *self.options, "--path", LEAF, "--apply", fails=True)
        self.assertTrue((self.project / LEAF).exists())

    def test_dirty_git_and_paths_block_mutation(self):
        self.run_cli("retire", *self.options, "--path", "Assets/../Old.png", "--apply", fails=True)
        self.run_cli("retire", *self.options, "--path", ART, "--apply", fails=True)
        (self.project / "Assets/Changed.txt").write_text("pending")
        self.refresh()
        self.run_cli("retire", *self.options, "--path", LEAF, "--apply", fails=True)
        self.assertTrue((self.project / LEAF).is_file())

    def test_retire_dry_run_then_disk_and_guid_verification(self):
        self.scan("before")
        params = ("retire", *self.options, "--path", LEAF)
        self.assertTrue(self.run_cli(*params)["dryRun"])
        self.assertTrue((self.project / LEAF).is_file())
        self.run_cli(*params, "--apply")
        self.assertFalse((self.project / LEAF).exists())
        self.assertFalse((self.project / (LEAF + ".meta")).exists())
        self.refresh()
        result = self.run_cli("verify", "--path", LEAF, "--before", "before/audit.json", "--inventory", "inventory.json")
        self.assertEqual(result["verified"], "retired")

    def test_preserve_guid_while_disconnect_requires_new_inventory(self):
        dest = "Assets/Diagnostics/Preview.png"
        self.routes["reviews"][1]["checks"]["moveTo"] = dest
        self.refresh()
        self.scan("before")
        self.run_cli("exclude", *self.options, "--path", ART, "--to", dest, "--apply")
        params = ("verify", "--path", ART, "--to", dest, "--before", "before/audit.json", "--inventory", "inventory.json")
        self.run_cli(*params, fails=True)
        self.inventory["assets"][1] = self.packed(dest)
        self.refresh()
        self.run_cli(*params, fails=True)
        self.inventory["assets"].pop()
        self.refresh()
        self.assertEqual(self.run_cli(*params)["verified"], "excluded")
        (self.project / dest).write_bytes(b"changed")
        self.refresh()
        self.run_cli(*params, fails=True)

    def test_pair_failure_restores_original_from_git(self):
        from types import SimpleNamespace
        orig = Path.unlink
        def fail_second(path):
            if path == self.project / (LEAF + ".meta"):
                raise OSError("second unlink failed")
            return orig(path)
        self.scan("rollback")
        before = audit.read(self.root / "rollback/audit.json")
        before["rows"] = [audit.unique(before["rows"])[LEAF]]
        with patch.object(Path, "unlink", fail_second), self.assertRaises(OSError):
            audit.change(SimpleNamespace(operation="retire", apply=True), before)
        self.assertEqual(self.git("status", "--porcelain", "--", "Assets"), b"")
