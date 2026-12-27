"""Compare static and variable fonts in both formats on a local browser canvas."""
import argparse
import json
import secrets
import shutil
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from masters import STYLES, slope

FACES = [[f"LumeoSans-{s}", weight, f"LumeoSansVariable-{slope(s)}"] for s, weight in STYLES.items()]
SAMPLES = ["Применим 100%  13:45", "AV To office 1234567890", "X\u0323 A\u20dd Ж\u20de", "Выход нын ЫНЫ ӹ Ӹ", "Вв B8 88 Восемь", "Свет в мастерской",
           "Il1 [ин] (ий) “36” 9‰", "69 ÷ 3 ≈ 23 ≤ 69 ≥ 9", "At 06:45 БЗRЯяBВ 5689",
           "Г7 T7 Т7 A1 А1 ww bdhkl", "её ы ¥ ₽ 69 a≡b 1≪2"]
STEM_WEIGHTS = [415, 416, 417, 418, 419, 509, 510, 511, 513, 514, 531, 532,
                581, 582, 583, 584, 589, 590, 591, 592]
CHECKS = len(FACES) * 24 * len(SAMPLES) * 2 * 3  # sizes, strings, themes and pairs
CHECKS += 2 * 8 * 2 * 24 * 2  # slopes, intervals, adjacent weights, sizes, themes
CHECKS += len(STEM_WEIGHTS) * 2
CHECKS += 2 * 2 * 100  # both slopes and formats, every weight below 200
# Exercise actual canvas transforms at fractional and high backing-store scales.
SCALES = [1, 1.1, 1.25, 1.5, 1.75, 2, 2.5, 3]
SCALED_SIZES = [9, 10, 11, 12, 12.5, 14]
SCALED_TEXT = ["Il1 (б) Ыы Ёё", "№ 69÷3 ≈ 23", "@ § … 9% 8‰", "«Ээ» № 3% 8‰ © ® ™ ¢"]
CHECKS += len(FACES) * len(SCALES) * len(SCALED_SIZES) * len(SCALED_TEXT) * 2 * 3
PAGE = b"""<!doctype html><meta charset=utf-8><script>
async function run(){
  const canvas = document.createElement("canvas");
  canvas.width = 850; canvas.height = 60;
  const ctx = canvas.getContext("2d", {willReadFrequently:true});
  // Compare all four channels together without a callback per byte.
  function identical(a,b){
    if(a.byteLength!==b.byteLength) return false;
    const left=new Uint32Array(a.buffer,a.byteOffset,a.byteLength/4);
    const right=new Uint32Array(b.buffer,b.byteOffset,b.byteLength/4);
    for(let i=0;i<left.length;i++) if(left[i]!==right[i]) return false;
    return true;
  }
  const strings = SAMPLES;
  let checks=0;
  const pixels = (family, weight, px, text, dark, x=6, scale=1) => {
    ctx.resetTransform();
    ctx.fillStyle=dark?"#172238":"white";ctx.fillRect(0,0,850,60);
    ctx.setTransform(scale,0,0,scale,0,0);
    ctx.font=weight+" "+px+"px "+family;
    ctx.fillStyle=dark?"white":"#172238";ctx.fillText(text,x,42/scale);
    return ctx.getImageData(0,0,850,60).data;
  };
  // Each face is compared in both formats. Variable fonts also have to match the static face.
  for (const [name, weight, variable] of FACES){
    const families = [];
    for (const [file, weights] of [[name+".ttf", weight], [name+".woff2", weight],
                                   [variable+".ttf", "100 900"], [variable+".woff2", "100 900"]]){
      const family = file.replace(/[^a-zA-Z0-9]/g, "");
      if (![...document.fonts].some(f=>f.family===family)){
        // Match the native static text instance even at large canvas sizes.
        const props={weight:String(weights)};
        if(weights==="100 900") props.variationSettings='"opsz" 16';
        document.fonts.add(await new FontFace(family, "url("+file+")", props).load());
      }
      families.push(family);
    }
    function compare(px,text,dark,scale=1){
      const draw = (family,x) => pixels(family, weight, px, text, dark, x, scale);
      const tag = name+" "+px+"px x"+scale+" "+text+" dark="+dark;
      const [a, ...others] = families.map(f=>draw(f,6));
      if(!a.some((v,i)=>i%4===0 && v!==a[0])) throw Error("Blank "+tag);
      if(scale!==1 && (ctx.measureText(text).width+6)*scale >= canvas.width)
        throw Error("Text exceeds canvas "+tag);
      others.forEach((b,k)=>{
        // Browsers snap glyphs to fractions of a pixel. A glyph exactly between two
        // steps can go either way after a 0.0001 px rounding difference in a variable
        // advance, so repeat that case with the origin moved off the tie.
        const same = k ? [6,6.02] : [6];
        if(!same.some(x=>{const c=x===6?a:draw(families[0],x), d=x===6?b:draw(families[k+1],x);
                          return identical(c,d)})) throw Error(families[k+1]+" differs from "+tag);
        checks++;
      });
    }
    for(let px=9;px<=32;px++)for(const text of strings)for(const dark of [false,true])
      compare(px,text,dark);
    for(const scale of SCALES)for(const px of SCALED_SIZES)
      for(const text of SCALED_TEXT)for(const dark of [false,true]) compare(px,text,dark,scale);
    if(name === "LumeoSans-Regular"){
      for(const w of STEM_WEIGHTS)for(const dark of [false,true]){
        const text = STEM_TEXT;
        const a = pixels(families[2], w, 9, text, dark);
        const b = pixels(families[3], w, 9, text, dark);
        if(!a.some((v,i)=>i%4===0 && v!==a[0]) || !identical(a,b))
          throw Error("9px stem format mismatch or blank at "+w);
        checks++;
      }
    }
    if(weight === 200){
      for(const family of families.slice(2)){
        const expected = pixels(family, 200, 26, strings[3], false);
        for(let w=100;w<200;w++){
          if(!identical(expected, pixels(family, w, 26, strings[3], false)))
            throw Error(family+" differs from ExtraLight at "+w);
          checks++;
        }
      }
    }
    if(weight < 900){
      const text = "N H 123 50% " + strings[3] + " " + strings[4];
      for(const w of [weight+49, weight+50])for(let px=9;px<=32;px++)for(const dark of [false,true]){
        const a = pixels(families[2], w, px, text, dark);
        const b = pixels(families[3], w, px, text, dark);
        if(!a.some((v,i)=>i%4===0 && v!==a[0]) || !identical(a,b))
          throw Error(variable+" format mismatch or blank at "+w+" "+px+"px");
        checks++;
      }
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
        # Firefox cache workers can outlive the main process under load.
        deadline = time.monotonic() + 120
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
    parser.add_argument("--specimen", action="store_true", help="Exercise the existing specimen controls")
    args = parser.parse_args()
    files = {p.name: p for folder, ext in [("fonts", "ttf"), ("web", "woff2")]
             for p in (ROOT / folder).glob(f"*/*.{ext}")}
    if args.specimen:
        files = {"/" + p.relative_to(ROOT).as_posix(): p for p in (ROOT / "web").glob("*/*")
                 if p.suffix in (".woff2", ".css")}
        for name in ("original-Regular.woff2", "original-Italic.woff2", "inter.ttf", "inter-italic.ttf",
                     "roboto.ttf", "roboto-italic.ttf", "golos.ttf"):
            path = ROOT / "build" / "comparison" / name
            if path.is_file():
                files["/build/comparison/" + name] = path
    else:
        files = {"/" + name: p for name, p in files.items()}
    key = "/" + secrets.token_hex(16)
    results = []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            if self.path == key and args.specimen:
                page = (ROOT / "examples/index.html").read_bytes()
                script = (ROOT / "tests/specimen.js").read_bytes()
                refs = [key.split("/")[-1] for key in files if key.startswith("/build/comparison/")]
                script = b"const references = " + json.dumps(refs).encode() + b";" + script
                content = page.replace(b"</html>", b"<script>" + script + b"</script></html>")
                mime = "text/html"
            elif self.path == key:
                page = PAGE.replace(b"FACES", json.dumps(FACES).encode())
                page = page.replace(b"STEM_WEIGHTS", json.dumps(STEM_WEIGHTS).encode())
                page = page.replace(b"STEM_TEXT", json.dumps("ы ф").encode())
                page = page.replace(b"SCALES", json.dumps(SCALES).encode())
                page = page.replace(b"SCALED_SIZES", json.dumps(SCALED_SIZES).encode())
                page = page.replace(b"SCALED_TEXT", json.dumps(SCALED_TEXT).encode())
                content, mime = page.replace(b"SAMPLES", json.dumps(SAMPLES).encode()), "text/html"
            elif self.path in files:
                path = files[self.path]
                content = path.read_bytes()
                mime = "text/css" if path.suffix == ".css" else "font/" + path.suffix[1:]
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
        if args.specimen and "firefox" not in args.browser.lower():
            # The specimen exercises wide and narrow containers within
            # a desktop viewport. A mobile media query would stack both.
            flags.append("--window-size=1440,1000")
        proc = subprocess.Popen([args.browser, *flags, url], stderr=subprocess.DEVNULL)
        try:
            limit = time.monotonic() + 300
            while not results and time.monotonic() < limit and proc.poll() is None:
                server.handle_request()
        finally:
            if proc.poll() is None:
                proc.terminate()
            # A busy Windows build can leave Chromium flushing its isolated
            # cache after the last canvas assertion. Wait before cleanup.
            proc.wait(timeout=120)
        if not results or results[0].get("checks") != (1 if args.specimen else CHECKS):
            raise SystemExit(str(results or "No browser result"))
    print(args.browser, "specimen passed" if args.specimen else f"{CHECKS} matching canvas renders")


if __name__ == "__main__":
    main()
