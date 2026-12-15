"""Open a read-only Unity source review with all output in the selected game's Cache."""

import argparse
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import sys
import time
from uuid import uuid4

from audit_assets import audit, exact_path, git, read, save
from texture_budget import attach
from texture_review import analyze
from hidden_process import hidden_process_options
from player_gallery import project_view, write_review
from live_gallery import Gallery
from player_assets import capture, publish_complete_report, source_fingerprint
from scene_assets import META_GUID, scene_guids
from unity_task_workspace import workflow_scripts


FILES = ("index.html", "assets.csv", "audit.json")
WORKFLOW = workflow_scripts()


@contextmanager
def review_directory(project, task, keep):
    """Allocate one fresh run and protect only a requested, complete snapshot."""
    cache = project / "Cache"
    if cache.resolve() != cache or cache.is_symlink():
        raise ValueError("The game's Cache must be a local directory, not a link.")
    if not WORKFLOW.is_dir():
        run = cache / ("temp-asset-review-" + uuid4().hex)
        if any((root / ".git").exists() for root in (project, *project.parents)):
            ignored = subprocess.run(["git", "-C", str(project), "check-ignore", "-q", "--", run.relative_to(project).as_posix()], capture_output=True, timeout=30, **hidden_process_options())
            if ignored.returncode:
                raise ValueError("Ignore the game's Cache in Git before reviewing.")
            if git(project, "ls-files", "-z", "--", "Cache"):
                raise ValueError("The game's Cache contains tracked files.")
        run.mkdir(mode=0o700, parents=True)
        complete = False
        try:
            yield run / "review"
            complete = keep
        finally:
            if not complete:
                shutil.rmtree(run)
        return

    sys.path.insert(0, str(WORKFLOW))
    import task_artifact_paths as paths
    import task_cache_cleanup as cleanup

    run = paths.resolve_task_artifact_root(project, task, create=True)
    if not keep:
        try:
            yield run / "review"
        finally:
            # Unity can finish writing its import database just after the CLI exits.
            # Only retry this exact registered run. A live consumer always wins.
            try:
                for attempt in range(3):
                    result = cleanup.checkpoint(project, task, phase="delivery", current_run=run,
                                                apply=True, requested_only=True, budget_seconds=120)
                    if result["requested_complete"]:
                        break
                    reasons = {item.get("reason") for item in result["results"] if item.get("reason")}
                    if attempt == 2 or not reasons <= {"run changed during consumer readback",
                                                        "active open files or working directory"}:
                        print(f"Unity review cleanup pending for {run}: {reasons}", file=sys.stderr)
                        break
                    time.sleep(1 + attempt)
            except (OSError, ValueError, RuntimeError) as error:
                print(f"Unity review cleanup pending for {run}: {error}", file=sys.stderr)
        return

    plan = dict(purpose="Saved Unity asset review", delete=["."], outputs=[], trigger="verified-result-reported",
                retain=[dict(path="review/" + name, kind="user-hold", consumer="Local project asset review", reason="Requested offline report and source inventory", until="The owner retires this saved review") for name in FILES])
    try:
        cleanup.plan_run(project, task, run, plan)
        yield run / "review"
        cleanup.touch_run(project, task, run, state="retained", reason="Saved local asset review for this game")
    except BaseException:
        cleanup.plan_run(project, task, run, dict(plan, retain=[]))
        result = cleanup.checkpoint(project, task, phase="delivery", current_run=run, apply=True, requested_only=True)
        if not result["requested_complete"]:
            print(f"Review cleanup pending: {run}", file=sys.stderr)
        raise


def serve(page, summary, gallery=None, *, idle_timeout=3600):
    """Serve just the generated page, with no directory or source-file access."""
    route = "/" + secrets.token_urlsafe(24) + "/"

    class ReviewHandler(BaseHTTPRequestHandler):
        timeout = 10

        def do_GET(self):
            revision = gallery is not None and self.path == route + "revision"
            if (self.path != route and not revision) or self.headers.get("Host") != host:
                self.send_error(404)
                return
            self.server.last_seen = time.monotonic()
            content = page
            if gallery is not None:
                with gallery.lock:
                    gallery.refresh()
                    content = gallery.revision.encode() if revision else gallery.page
            self.send_response(200)
            self.send_header("Content-Type", ("text/plain" if revision else "text/html") + "; charset=utf-8")
            self.send_header("Content-Length", str(len(content)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("X-Frame-Options", "DENY")
            self.end_headers()
            try:
                self.wfile.write(content)
            except (BrokenPipeError, ConnectionResetError, TimeoutError):
                return

        def log_message(self, *args):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), ReviewHandler) as server:
        host = f"127.0.0.1:{server.server_port}"
        server.timeout = min(1, idle_timeout / 4)
        server.last_seen = time.monotonic()
        print(json.dumps(dict(summary, url="http://" + host + route, idleSeconds=idle_timeout)), flush=True)
        while time.monotonic() - server.last_seen < idle_timeout:
            server.handle_request()


def registered_game(project, owner):
    """Resolve a local registration by the full checkout path, never by folder name."""
    if owner:
        roots = [owner.expanduser().resolve(strict=True)]
    else:
        roots = [parent / folder for parent in project.parents
                 for folder in ("YoFaAssets", "YoFa/YoFaAssets", "YoFaGames/YoFaAssets")]
        if os.environ.get("YOFA_ASSETS_ROOT"):
            roots.append(Path(os.environ["YOFA_ASSETS_ROOT"]).expanduser().resolve())
    for root in roots:
        registry = root / "website/project-links.json"
        if not registry.is_file():
            continue
        links = read(registry)
        if not isinstance(links, dict):
            raise ValueError(f"Invalid YoFaAssets project registry: {registry}")
        matches = []
        for key, link in links.items():
            match = re.fullmatch(r"game-systems-([a-z0-9][a-z0-9_-]*)", key)
            path = link.get("projectPath") if isinstance(link, dict) else None
            if (match and isinstance(path, str) and path and not Path(path).is_absolute()
                    and (root / path).resolve() == project):
                matches.append(match[1])
        if len(matches) > 1:
            raise ValueError("Multiple registered games point to this checkout.")
        if matches:
            return root, matches[0]
    if owner:
        raise ValueError("The selected YoFaAssets registry does not point to this Unity project.")
    return None, None


def reconcile_serialized_sizes(project, isolated, receipt):
    """A Unity import can reserialize a cache asset in the isolated copy."""
    changes = {}
    for item in receipt["assets"]:
        name = exact_path(item["path"])
        if not name.startswith("Assets/") or not name.lower().endswith((".asset", ".mat")):
            continue
        source = project / name
        if not source.is_file() or source.stat().st_size == item["bytes"]:
            continue
        identities = []
        for root in (project, isolated):
            path = root / name
            meta = root / (name + ".meta")
            if path.resolve() != path or meta.resolve() != meta or not path.is_file():
                raise ValueError(f"Unexpected serialized asset location: {name}")
            match = META_GUID.search(meta.read_bytes())
            if not match:
                raise ValueError(f"Missing serialized asset identity: {name}")
            identities.append(match[1])
        if identities[0] != identities[1] or (isolated / name).stat().st_size != item["bytes"]:
            raise ValueError(f"Isolated import does not match the saved asset: {name}")
        changes[name] = item["bytes"]
        item["bytes"] = source.stat().st_size
    if changes:
        receipt["isolatedImportBytes"] = changes


def local_inventory(project, task, policy, build_target=None):
    """Run the local Unity exporter in a disposable copy without registry lookups."""
    import unity_task_workspace as workspace
    launcher = [sys.executable, "-B", str(policy.resolve(strict=True))] if policy else ["unity"]
    with review_directory(project, task + "-inputs", False) as work:
        workspace.begin(project, work.parent, task + "-inputs")
        work.mkdir()
        try:
            receipt = capture(project, work, launcher, build_target=build_target)
            if build_target and receipt.get("target") != build_target:
                raise ValueError(f"Requested {build_target}, but Unity reported {receipt.get('target')}.")
            reconcile_serialized_sizes(project, work / "Project", receipt)
        except (OSError, ValueError, RuntimeError) as error:
            details = []
            for log in (work / "launcher.log", work / "unity.log"):
                if log.is_file():
                    with log.open("rb") as stream:
                        stream.seek(max(0, log.stat().st_size - 2048))
                        details.append(stream.read().decode("utf-8", errors="replace"))
            raise RuntimeError(f"{error}\n" + "\n".join(details)) from error
        publish_complete_report(work / "verified.json", receipt)
        return receipt


def review_player(args, report, local=None):
    """Only use a complete Player snapshot for this exact set of saved Unity inputs."""
    project = Path(report["project"])
    file = args.player_inventory
    game = None
    target = None
    if local is None and not file:
        root, game = registered_game(project, args.yofa_root)
        if not root:
            return None, "unregistered"
        file = root / "Cache/remote-yofa-assets-site/player-assets" / game / "inventory.json"
        catalog = root / "resources/art-collections/project-art-registry.json"
        if not args.title and catalog.is_file():
            args.title = next((row["displayName"] for row in read(catalog)["projects"] if row["id"] == game), None)
        settings = root / "website/package-size/sources.json"
        if settings.is_file():
            target = read(settings).get("inventoryTargets", {}).get(game)
        if not file.is_file() or file.resolve() != file:
            return None, "missing"
    try:
        receipt = read(file) if local is None else local
        if (not isinstance(receipt, dict) or not receipt.get("assets") or not receipt.get("target")
                or receipt.get("sourceChangedDuringCapture") is not False or receipt.get("sizeBasis") != "source-file"
                or receipt.get("sourceInputsFingerprint") != report["sourceInputsFingerprint"]
                or (target and receipt["target"] != target)):
            raise ValueError("The Player inventory is stale or belongs to another project or target.")
        # Reuse the gallery validator. The audit supplies the previews in a single pass.
        view = project_view(receipt, None, args.title or project.name, args.language)
        view["projectId"] = game
        if "sceneGuids" not in receipt:
            view["sceneGuids"] = scene_guids(receipt, project)
    except (OSError, ValueError, KeyError, TypeError) as error:
        if local is not None or args.player_inventory:
            raise
        print(f"Using project sources only: {error}", file=sys.stderr)
        return None, "unavailable"
    report["player"] = {k: view[k] for k in ("projectId", "target", "editorVersion", "capturedAt", "scenes", "sceneGuids")}
    report["player"]["addressableScenes"] = view.get("addressableScenes", [])
    if local is not None and local.get("isolatedImportBytes"):
        report["player"]["isolatedImportBytes"] = local["isolatedImportBytes"]
    inputs = {row["path"]: row for row in view["assets"]}
    report["player"]["bytes"] = sum(row["bytes"] for row in inputs.values())
    report.update(target=view["target"], packedBytes=report["player"]["bytes"])
    for row in report["rows"]:
        entry = inputs.get(row["path"])
        if entry and entry["bytes"] == row["bytes"]:
            row.update(packedBy=entry["includedBy"], sceneIndices=entry.get("sceneIndices", []))
    return view, "current"


def saved_gallery(project, args):
    """Reuse only a complete, unchanged scene review in this exact Unity project's Cache."""
    cache = project / "Cache"
    if cache.resolve() != cache or not cache.is_dir():
        return None
    fingerprint = source_fingerprint(project, direct=True)
    candidates = []
    for run in cache.glob("temp-*"):
        review = run / "review"
        try:
            if (run.resolve() == run and review.resolve() == review
                    and all((review / name).is_file() and (review / name).resolve() == review / name
                            for name in FILES)):
                candidates.append(((review / "audit.json").stat().st_mtime_ns, review))
        except (OSError, RuntimeError):
            continue
    for _, review in sorted(candidates, reverse=True):
        try:
            gallery = Gallery(project, review, args.initial_scene, idle_timeout=args.idle_timeout,
                              expected=(fingerprint, args.build_target, args.title, args.language))
        except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError):
            continue
        if source_fingerprint(project, direct=True) == fingerprint:
            return review, gallery
        break
    return None


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, required=True, help="Root containing Assets, Packages and ProjectSettings")
    parser.add_argument("--probe", type=Path, help="Native texture probes from these same Unity inputs and target")
    parser.add_argument("--bounds", type=Path, help="Compute texture budgets from current consumer measurements")
    parser.add_argument("--usage", type=Path, help="Snapshot-bound game review of peak display and zoom")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--local", action="store_true", help="Capture fresh scenes and Addressables from the local Unity project")
    source.add_argument("--live", action="store_true", help="Open a local scene review, reusing matching game inputs")
    parser.add_argument("--build-target", help="Unity build target in the isolated copy, for example Android")
    parser.add_argument("--idle-timeout", type=int, default=3600, help="Seconds without a page request or heartbeat")
    parser.add_argument("--unity-policy", type=Path, help="Project Unity CLI launcher for --local")
    parser.add_argument("--initial-scene", help="Scene to select on the live website")
    source.add_argument("--yofa-root", type=Path, help="Registered YoFaAssets checkout for this game")
    source.add_argument("--inventory", dest="player_inventory", type=Path, help="Complete matching Player inventory")
    parser.add_argument("--title", help="Display name of this game")
    parser.add_argument("--language", choices=("en", "zh"))
    parser.add_argument("--max-bytes", type=int, default=1000000)
    parser.add_argument("--edge", type=int, default=4092)
    parser.add_argument("--task-id", default=os.environ.get("CLAUDE_CODE_SESSION_ID") or "asset-review-" + uuid4().hex)
    parser.add_argument("--serve", action="store_true", help="Print a private loopback URL while the review is active")
    parser.add_argument("--keep", action="store_true", help="Keep the offline snapshot after serving")
    parser.set_defaults(inventory=None, probe=None, spec=None, path=None, scene_id=None, routes=None)
    args = parser.parse_args(argv)
    args.language = args.language or ("zh" if args.live else "en")
    if args.live:
        args.local = args.serve = args.keep = True
    if args.idle_timeout <= 0:
        parser.error("Use a positive idle timeout.")
    if args.build_target and not args.local:
        parser.error("--build-target requires --local or --live.")
    args.quick = not (args.local or args.probe)
    if min(args.max_bytes, args.edge) <= 0:
        parser.error("Use positive byte and pixel thresholds.")
    try:
        project = args.project.resolve(strict=True)
        if not (project / "ProjectSettings/ProjectVersion.txt").is_file():
            parser.error("Select a Unity project root containing ProjectSettings/ProjectVersion.txt.")
        if args.unity_policy and not args.local:
            parser.error("--unity-policy requires --local.")
        if args.initial_scene and not args.serve:
            parser.error("--initial-scene requires --serve.")
        if (args.live and not (args.probe or args.bounds or args.usage)
                and args.max_bytes == 1000000 and args.edge == 4092):
            existing = saved_gallery(project, args)
            if existing:
                output, gallery = existing
                summary = dict(output=str(output), index=str(output / "index.html"), kept=True,
                               playerStatus="current", playerBytes=gallery.player_bytes, reused=True,
                               target=gallery.view["target"], previews=sum("preview" in a for a in gallery.assets.values()))
                serve(b"", summary, gallery, idle_timeout=args.idle_timeout)
                return 0
        local = local_inventory(project, args.task_id, args.unity_policy, args.build_target) if args.local else None
        keep = args.keep or not args.serve
        with review_directory(project, args.task_id, keep) as output:
            os.environ.update(TMP=str(output.parent), TEMP=str(output.parent), TMPDIR=str(output.parent))
            report = audit(args)
            probe_target = report["target"]
            player, state = review_player(args, report, local)
            if probe_target and player and probe_target != player["target"]:
                raise ValueError("Probe and Player inventory targets differ")
            report["playerStatus"] = state
            findings = analyze(report, read(args.usage), graph_ready=not args.quick)
            if args.bounds:
                attach(report, read(args.bounds))
            args.out = output
            summary = save(args, report)
            index = output / FILES[0]
            previews = write_review(report, index, title=args.title, language=args.language, player=player)
            gallery = (Gallery(project, output, args.initial_scene, idle_timeout=args.idle_timeout)
                       if args.serve and player else None)
            page = b"" if gallery else index.read_bytes()
            summary.update(target=report.get("target"), reused=False, textures=findings, index=str(index), previews=previews, kept=keep, playerStatus=state,
                           playerBytes=report.get("player", {}).get("bytes"))
            if not keep:
                serve(page, summary, gallery, idle_timeout=args.idle_timeout)
        if not args.serve:
            print(json.dumps(summary))
        elif keep:
            serve(page, summary, gallery, idle_timeout=args.idle_timeout)
    except KeyboardInterrupt:
        return 130
    except (OSError, ValueError, TypeError, KeyError, RuntimeError, ImportError, subprocess.SubprocessError) as error:
        parser.exit(2, f"Asset review stopped: {error}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
