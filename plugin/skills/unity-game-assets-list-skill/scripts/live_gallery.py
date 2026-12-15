"""Refresh only known local sources in a verified scene-only Unity gallery."""

from hashlib import sha256
import json
from pathlib import Path
import re
import secrets
from threading import Lock

from player_gallery import json_script, page_template, project_view, thumbnail


WATCH = """
<script>
const picker = document.getElementById("asset-categories");
const store = (key, value) => {
  try {
    if (value === undefined) return sessionStorage.getItem(location.pathname + key);
    sessionStorage.setItem(location.pathname + key, value);
  } catch {}
};
const savedScene = store("scene");
if (picker && savedScene) {
  const match = Array.from(picker.options).find(o => o.dataset.sceneGuid === savedScene);
  if (match) { picker.selectedIndex = match.index; picker.dispatchEvent(new Event("change")); }
}
picker?.addEventListener("change", () => store("scene", picker.selectedOptions[0]?.dataset.sceneGuid));
const previousY = Number(store("scroll"));
if (previousY > 0) {
  store("scroll", "0");
  requestAnimationFrame(() => window.scrollTo(0, previousY));
}
async function checkFiles() {
  try {
    const response = await fetch("revision", {cache: "no-store"});
    if (response.ok && await response.text() !== "__REV__") {
      store("scroll", String(window.scrollY));
      return location.reload();
    }
  } catch {}
  setTimeout(checkFiles, __POLL__);
}
setTimeout(checkFiles, __POLL__);
</script>
"""


class Gallery:
    def __init__(self, root, review, scene=None, *, expected=None, idle_timeout=3600):
        self.poll_ms = min(4000, idle_timeout * 400)
        report = json.loads((review / "audit.json").read_bytes())
        if report["playerStatus"] != "current" or Path(report["project"]) != root:
            raise ValueError("Capture and review this project's current Player inventory first.")
        page = (review / "index.html").read_text(encoding="utf-8")
        marker = '<script type="application/json" id="data">'
        self.view = json.loads(page.split(marker, 1)[1].split("</script>", 1)[0])
        if not self.view.get("sceneOnly") or not self.view.get("standalone") or not self.view["assets"]:
            raise ValueError("Expected the scene-only gallery.")
        if expected:
            fingerprint, target, title, locale = expected
            player = report["player"]
            if (report["schema"] != "unity-asset-audit/1" or report.get("scene")
                    or report["sourceInputsFingerprint"] != fingerprint or player.get("projectId")
                    or report["target"] != self.view["target"] or (target and target != report["target"])
                    or (title and self.view["title"] != title) or self.view["locale"] != locale
                    or any(player.get(k) != self.view.get(k) for k in
                           ("target", "capturedAt", "scenes", "addressableScenes", "sceneGuids"))):
                raise ValueError("The saved page and current local inputs do not match.")
            project_view(dict(self.view, schema="unity-player-assets/1"), None, self.view["title"], locale)
            sources = {r["path"]: (r["bytes"], r["sceneIndices"]) for r in report["rows"] if r["sceneIndices"]}
            cards = {a["path"]: (a["bytes"], a["sceneIndices"]) for a in self.view["assets"]
                     if a["path"].startswith("Assets/")}
            if cards != sources or any(not a["sceneIndices"] for a in self.view["assets"]):
                raise ValueError("The saved scene cards do not match their audit.")
        self.player_bytes = report.get("player", {}).get("bytes")
        # Only data crosses the cache boundary. Serve the installed template and scripts.
        self.top, body = page_template(self.view).split(marker, 1)
        self.bottom = body.split("</script>", 1)[1]
        self.top = self.top.replace("default-src 'none';", "default-src 'none'; connect-src 'self';")
        initial = "const initialScene = "
        if self.bottom.count(initial) != 1:
            raise ValueError("Check the installed scene picker.")
        if scene:
            paths = self.view["scenes"] + self.view.get("addressableScenes", [])
            matches = [path for path in paths if scene in (path, Path(path).stem)]
            if len(matches) != 1:
                raise ValueError("Select a unique scene name or the full Unity scene path.")
            self.bottom = self.bottom.replace(initial, initial + "sceneFilters.find(s => s.scenePath === "
                                              + json_script(matches[0]) + ") ?? ")
        self.files = {r["path"]: (r.get("guid"), r.get("sha256")) for r in report["rows"]}
        self.lock = Lock()
        self.assets = {a["path"]: a for a in self.view["assets"]}
        self.root = root
        self.states = {}
        self.page = None
        self.refresh()

    def refresh(self):
        """Update known Assets entries. Scene membership always comes from the native scan."""
        dirty = self.page is None
        for entry in self.view["assets"]:
            name = entry["path"]
            if not name.startswith("Assets/"):
                continue  # Package entries belong to Unity's resolved Player snapshot.
            if name not in self.files or ".." in Path(name).parts:
                raise ValueError("Unknown asset path in saved review.")
            source = self.root / name
            meta = source.with_name(source.name + ".meta")
            try:
                info, side = source.stat(), meta.stat()
                stamp = (info.st_mtime_ns, info.st_ctime_ns, info.st_size, side.st_mtime_ns, side.st_ctime_ns)
                if self.states.get(name) == stamp:
                    continue
                guid, expected = self.files[name]
                if (not source.is_file() or not meta.is_file()
                        or source.resolve() != source or meta.resolve() != meta):
                    raise FileNotFoundError(name)
                match = re.search(r"^guid: ([a-f0-9]{32})$", meta.read_text(encoding="utf-8-sig"), re.MULTILINE)
                if not match or (guid and match[1] != guid):
                    raise FileNotFoundError(name)
                # The quick image audit can omit GUIDs for other file types. Pin their first live identity.
                if not guid:
                    self.files[name] = (match[1], expected)
                item = dict(entry, bytes=info.st_size)
                changed = name in self.states or info.st_size != entry["bytes"]
                if not changed and expected and "preview" in entry:
                    with source.open("rb") as stream:
                        changed = sha256(stream.read()).hexdigest() != expected
                if changed:
                    item.pop("preview", None)
                    item.pop("dimensions", None)
                    item.update(thumbnail(source, info.st_size, compact=True) or {})
                self.assets[name] = item
                self.states[name] = stamp
                dirty = True
            except (OSError, UnicodeError):
                self.states[name] = None
                dirty |= self.assets.pop(name, None) is not None
        if dirty:
            self.revision = secrets.token_hex(12)
            data = json_script(dict(self.view, assets=[self.assets[a["path"]] for a in self.view["assets"]
                                                        if a["path"] in self.assets]))
            script = WATCH.replace("__REV__", self.revision).replace("__POLL__", str(self.poll_ms))
            self.page = (self.top + '<script type="application/json" id="data">' + data + "</script>"
                         + self.bottom.replace("</body>", script + "</body>")).encode()
