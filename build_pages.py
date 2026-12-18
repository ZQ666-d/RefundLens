"""Build a static, repo-subpath-safe site. Copies allow-listed runtime components only."""

from pathlib import Path
import gzip
import json
import shutil
import argparse
from engine import analyze

ROOT = Path(__file__).resolve().parent


def build(modules, dest):
    web = ROOT / "web"
    dest.mkdir(exist_ok=True, parents=True)
    for name in ["app.js", "pages.js", "style.css", "mark.svg", "hero.svg"]:
        shutil.copyfile(web / name, dest / name)
    (dest / "engine.py").write_text((ROOT / "engine.py").read_text("utf-8-sig"), "utf8")
    doc = (web / "index.html").read_text("utf-8-sig")
    loader = '<script defer src="./sample.js"></script><script defer src="./pages.js"></script>'
    assert '<script src="./app.js"' in doc
    doc = doc.replace('<script src="./app.js"', loader + '<script src="./app.js"')
    (dest / "index.html").write_text(doc, encoding="utf8")
    (dest / ".nojekyll").touch()
    demo = json.loads((ROOT / "example.json").read_text("utf-8-sig"))
    payload = json.dumps({"input": demo, "result": analyze(demo)}, ensure_ascii=False)
    (dest / "sample.js").write_text("window.staticExample=" + payload + ";", encoding="utf-8")
    for name in ["runtime", "pdf", "ocr"]:
        (dest / name).mkdir(exist_ok=True)
    for name in [
        "pyodide.js",
        "pyodide.asm.js",
        "pyodide.asm.wasm",
        "pyodide-lock.json",
        "python_stdlib.zip",
    ]:
        shutil.copyfile(modules / "pyodide" / name, dest / "runtime" / name)
    for f in ["pdf.min.mjs", "pdf.worker.min.mjs"]:
        shutil.copyfile(modules / "pdfjs-dist" / "build" / f, dest / "pdf" / f)
    for d in ["cmaps", "standard_fonts"]:
        shutil.copytree(modules / "pdfjs-dist" / d, dest / "pdf" / d, dirs_exist_ok=True)
    for name in [
        "tesseract.min.js",
        "worker.min.js",
        "worker.min.js.LICENSE.txt",
        "tesseract.min.js.LICENSE.txt",
    ]:
        shutil.copyfile(modules / "tesseract.js" / "dist" / name, dest / "ocr" / name)
    core = "tesseract-core-lstm.wasm.js"
    shutil.copyfile(modules / "tesseract.js-core" / core, dest / "ocr" / core)
    language = "chi_sim.traineddata"
    model = modules / "@tesseract.js-data" / "chi_sim" / "4.0.0" / (language + ".gz")
    (dest / "ocr" / language).write_bytes(gzip.decompress(model.read_bytes()))
    for package in ["pdfjs-dist", "tesseract.js", "tesseract.js-core"]:
        for lic in (modules / package).glob("LICENSE*"):
            if lic.is_file():
                shutil.copyfile(lic, dest / (package + "-LICENSE.txt"))
    for f in (ROOT / "notices").glob("*.txt"):
        shutil.copyfile(f, dest / f.name)
    print("Built", dest, "%.1f MB" % (sum(p.stat().st_size for p in dest.rglob("*") if p.is_file()) / 1e6))


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--modules", type=Path, default=ROOT / "node_modules")
    cli.add_argument("--dest", type=Path, default=ROOT / "site")
    args = cli.parse_args()
    build(args.modules, args.dest)
