"""Compare TTF and WOFF2 on a canvas in a local browser with a temporary profile."""
import argparse
import json
import secrets
import shutil
import subprocess
import tempfile
import time
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGE = b"""<!doctype html><meta charset=utf-8><script>
async function run(){
  const canvas = document.createElement("canvas");
  canvas.width = 850; canvas.height = 60;
  const ctx = canvas.getContext("2d", {willReadFrequently:true});
  const strings = ["\\u041f\\u0440\\u0438\\u043c\\u0435\\u043d\\u0438\\u043c 100%  13:45", "AV To office 1234567890", "X\\u0323 A\\u20dd \\u0416\\u20de"];
  let checks=0;
  for (const style of ["Regular","Medium","SemiBold","Bold","Italic"]){
    for (const ext of ["ttf","woff2"]){
      const face = new FontFace(style+ext, "url(LumeoSans-"+style+"."+ext+")");
      document.fonts.add(await face.load());
    }
    for(let px=9;px<=32;px++)for(const text of strings)for(const dark of [false,true]){
      function draw(ext){
        ctx.fillStyle=dark?"#172238":"white";ctx.fillRect(0,0,850,60);
        ctx.font=px+"px "+style+ext;
        ctx.fillStyle=dark?"white":"#172238";ctx.fillText(text,6,42);
        return ctx.getImageData(0,0,850,60).data;
      }
      const a=draw("ttf"), b=draw("woff2");
      if(!a.some((v,i)=>i%4===0 && v!==a[0]) || a.some((v,i)=>v!==b[i]))
        throw Error(style+" "+px+"px "+text+" dark="+dark);
      checks++;
    }
  }
  return {checks};
}
run().catch(e=>({error:String(e)})).then(result=>fetch(location.pathname,{method:"POST",body:JSON.stringify(result)}));
</script>"""


@contextmanager
def temporary_profile():
    """Wait for browser subprocesses to release Windows file locks on exit."""
    profile = tempfile.mkdtemp(prefix="lumeo-browser-")
    try:
        yield profile
    finally:
        deadline = time.monotonic() + 15
        while True:
            try:
                shutil.rmtree(profile)
                break
            except OSError:
                if time.monotonic() >= deadline:
                    raise
                time.sleep(0.2)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("browser", help="Path to Chrome, Chromium or Firefox")
    args = parser.parse_args()
    files = {p.name: p for folder, ext in [("fonts", "ttf"), ("web", "woff2")]
             for p in (ROOT / folder / "static").glob(f"*.{ext}")}
    key = "/" + secrets.token_hex(16)
    results = []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            if self.path == key:
                content, mime = PAGE, "text/html"
            elif self.path[1:] in files:
                path = files[self.path[1:]]
                content, mime = path.read_bytes(), "font/" + path.suffix[1:]
            else:
                return self.send_error(404)
            self.send_response(200)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)

        def do_POST(self):
            if self.path != key:
                return self.send_error(404)
            results.append(json.loads(self.rfile.read(min(4096, int(self.headers["Content-Length"])))))
            self.send_response(204)
            self.end_headers()

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server, temporary_profile() as profile:
        server.timeout = 1
        url = f"http://127.0.0.1:{server.server_port}{key}"
        flags = (["-headless", "-no-remote", "-profile", profile] if "firefox" in args.browser.lower()
                 else ["--headless", "--disable-background-networking", "--no-first-run",
                       "--user-data-dir=" + profile])
        proc = subprocess.Popen([args.browser, *flags, url], stderr=subprocess.DEVNULL)
        try:
            limit = time.monotonic() + 100
            while not results and time.monotonic() < limit and proc.poll() is None:
                server.handle_request()
        finally:
            if proc.poll() is None:
                proc.terminate()
            proc.wait(timeout=15)
        if not results or results[0].get("checks") != 720:
            raise SystemExit(str(results or "No browser result"))
    print(args.browser, "720 matching canvas renders")


if __name__ == "__main__":
    main()
