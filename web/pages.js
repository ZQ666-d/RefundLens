/* GitHub Pages: no remote contract processing. Every URL is relative to the project site. */
(() => {
  const url = (path) => new URL(path, document.baseURI).href;
  let pyReady, ocrReady;
  const js = (path) =>
    new Promise((resolve, reject) => {
      const s = document.createElement("script");
      s.src = url(path);
      s.onload = resolve;
      s.onerror = () => reject(new Error("识别组件未加载，请确认网络后刷新。"));
      document.head.appendChild(s);
    });
  async function prepare() {
    await js("runtime/pyodide.js");
    const py = await loadPyodide({ indexURL: url("runtime/") });
    const src = await (await fetch(url("engine.py"))).text();
    py.runPython(
      src +
        "\nimport json\ndef analyze_json(payload):\n    return json.dumps(analyze(json.loads(payload)), ensure_ascii=False)",
    );
    return py.globals.get("analyze_json");
  }
  async function recognize(image) {
    if (!ocrReady)
      ocrReady = (async () => {
        await js("ocr/tesseract.min.js");
        return Tesseract.createWorker("chi_sim", 1, {
          workerPath: url("ocr/worker.min.js"),
          langPath: url("ocr/"),
          corePath: url("ocr/tesseract-core-lstm.wasm.js"),
          workerBlobURL: false,
          cacheMethod: "none",
          gzip: false,
        });
      })();
    const w = await ocrReady;
    const {
      data: { text },
    } = await w.recognize(image);
    return text.trim();
  }
  async function fileText(file) {
    let text = "",
      note = "浏览器图片识别";
    if (file.type === "application/pdf" || /\.pdf$/i.test(file.name)) {
      const pdfjs = await import("./pdf/pdf.min.mjs");
      pdfjs.GlobalWorkerOptions.workerSrc = url("pdf/pdf.worker.min.mjs");
      const task = pdfjs.getDocument({
        data: await file.arrayBuffer(),
        cMapUrl: url("pdf/cmaps/"),
        cMapPacked: true,
        standardFontDataUrl: url("pdf/standard_fonts/"),
        isEvalSupported: false,
      });
      try {
        const pdf = await task.promise;
        if (pdf.numPages > 12) throw Error("网页版最多读取 12 页，请截取关键页。");
        let count = 0,
          blanks = 0;
        for (let n = 1; n <= pdf.numPages; n++) {
          const p = await pdf.getPage(n),
            raw = await p.getTextContent();
          let body = raw.items.map((item) => item.str + (item.hasEOL ? "\n" : " ")).join("");
          if (body.replace(/\s/g, "").length < 7 || /�{3,}/.test(body)) {
            const c = document.createElement("canvas");
            const vp = p.getViewport({ scale: 1 });
            const viewport = p.getViewport({ scale: Math.min(3, 2000 / Math.max(vp.width, vp.height)) });
            c.width = viewport.width;
            c.height = viewport.height;
            await p.render({ canvasContext: c.getContext("2d"), viewport }).promise;
            body = (await recognize(c)) || body;
            count++;
            c.width = c.height = 0;
          }
          if (!body.trim()) blanks++;
          text += body + "\n";
          p.cleanup();
        }
        note =
          `共 ${pdf.numPages} 页，图像识别 ${count} 页` + (blanks ? `，${blanks} 页未读出，请补充` : "");
      } finally {
        await task.destroy();
      }
    } else {
      const img = await createImageBitmap(file);
      const c = document.createElement("canvas"),
        ratio = Math.min(2, 2200 / Math.max(img.width, img.height));
      c.width = Math.round(img.width * ratio);
      c.height = Math.round(img.height * ratio);
      const ctx = c.getContext("2d");
      ctx.fillStyle = "#fff";
      ctx.fillRect(0, 0, c.width, c.height);
      ctx.drawImage(img, 0, 0, c.width, c.height);
      img.close();
      text = await recognize(c);
    }
    if (!text.trim()) throw Error("没有识别出文字，请重新拍照或粘贴原文。");
    return { text: text.trim(), note };
  }
  window.RefundPages = async (action, data) => {
    if (action === "recognize") return fileText(data);
    if (
      !Object.keys(data.manual || {}).length &&
      Object.keys(window.staticExample.input).every((k) => data[k] === window.staticExample.input[k])
    )
      return window.staticExample.result;
    try {
      if (!pyReady) pyReady = prepare();
      const analyze = await pyReady;
      return JSON.parse(analyze(JSON.stringify(data)));
    } catch (error) {
      pyReady = null;
      console.error(error.name, String(error.message).slice(0, 200));
      throw Error("试算程序暂时无法加载，请确认网络、刷新后重试，或先查看示例报告。");
    }
  };
})();
