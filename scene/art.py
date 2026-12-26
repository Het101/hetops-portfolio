"""Photograph art.html and pages.html with headless Edge or Chrome and cut out each [data-tex] into scene/tex/<name>.png, at 2x."""
import functools, json, os, re, shutil, subprocess, sys, tempfile, threading, time
from concurrent.futures import ThreadPoolExecutor
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from PIL import Image

HERE = Path(__file__).resolve().parent; TEX = HERE / "tex"; TEX.mkdir(exist_ok=True); SCALE = 2
SHEETS = {"art.html": (3140, 3080), "pages.html?pad": (3040, 2940), "pages.html?waste": (3040, 2140)}
BROWSERS = [r"C:\Program Files\Google\Chrome\Application\chrome.exe", r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe", "google-chrome", "chromium"]
browser = next((b for b in BROWSERS if Path(b).exists() or shutil.which(b)), None) or sys.exit("no browser found")

rects = {}
class Site(SimpleHTTPRequestHandler):   # served, so /assets and /resume/ resolve as on the site
    def log_message(self, *a): pass
    def do_POST(self):   # each page reports where its pieces ended up
        rects[self.path] = json.loads(self.rfile.read(int(self.headers["Content-Length"]))); self.send_response(204); self.end_headers()
server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Site, directory=HERE.parent)); threading.Thread(target=server.serve_forever, daemon=True).start()

def photograph(page):
    W, H = SHEETS[page]
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:   # no outside hosts: the resume page would wait for (and count a visit in) the live analytics
        shot = Path(tmp) / "sheet.png"
        edge = subprocess.Popen([browser, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--user-data-dir={tmp}/profile", "--host-resolver-rules=MAP * ~NOTFOUND , EXCLUDE 127.0.0.1", f"--window-size={W},{H}",
                                 f"--force-device-scale-factor={SCALE}", f"--screenshot={shot}", f"http://127.0.0.1:{server.server_port}/scene/{page}"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        # Wait for the finished picture, not for the browser: Edge often stays open after writing it.
        for _ in range(180):
            time.sleep(.25)
            if shot.exists() and shot.read_bytes()[-8:-4] == b"IEND": break
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(edge.pid)], capture_output=True) if os.name == "nt" else edge.kill()
        sheet = Image.open(shot).convert("RGB")
    pieces = rects[f"/scene/{page}"]
    assert sheet.size == (W * SCALE, H * SCALE), sheet.size
    for name, (x, y, w, h) in pieces.items(): sheet.crop([v * SCALE for v in (x, y, x + w, y + h)]).save(TEX / f"{name}.png", compress_level=1)
    sheet.resize((W // 2, H // 2), Image.LANCZOS).save(TEX / f"_{re.split(r"[.?]", page)[-1].replace("html", "art")}.png"); return f"{page}: {len(pieces)} textures: {', '.join(pieces)}"

if __name__ == "__main__":
    with ThreadPoolExecutor() as pool: print(*pool.map(photograph, [s for s in SHEETS if not sys.argv[1:] or s in sys.argv[1:]]), sep="\n")
