"""Local recognition: never writes uploaded bytes or downloads model files."""

from io import BytesIO
from threading import Lock
import re

_lock = Lock()
_model = None
MAX_PAGES = 32
MAX_CHARS = 60000


def _ocr(image):
    global _model
    from PIL import Image, ImageOps
    import numpy as np
    from rapidocr_onnxruntime import RapidOCR

    if image.width * image.height > 32_000_000:
        raise ValueError("图片像素过大，请裁剪到关键条款。")
    if _model is None:
        _model = RapidOCR(intra_op_num_threads=3, inter_op_num_threads=1, max_side_len=2000)
    img = ImageOps.exif_transpose(image)
    img.thumbnail((2100, 2400))
    if img.mode in ("RGBA", "LA"):
        bg = Image.new("RGB", img.size, "white")
        bg.paste(img, mask=img.getchannel("A"))
        img = bg
    bgr = np.ascontiguousarray(np.asarray(img.convert("RGB"))[:, :, ::-1])
    rows, _ = _model(bgr)
    # Join adjacent cells on the same baseline (e.g. 学费 / ￥12,800).
    lines = []
    last_y = -1000
    last_height = 0
    for box, text, _ in rows or []:
        y = sum(p[1] for p in box) / 4
        h = max(p[1] for p in box) - min(p[1] for p in box)
        if lines and abs(y - last_y) < 0.46 * min(h, last_height):
            lines[-1] += " " + text
        else:
            lines.append(text)
        last_y, last_height = y, h
    return "\n".join(lines)


def _read_pdf(data):
    import pypdfium2 as pdf

    text = []
    scanned = 0
    empty = []
    with pdf.PdfDocument(data) as doc:
        if not 0 < len(doc) <= MAX_PAGES:
            raise ValueError(f"请先截取 PDF 关键页，每份最多 {MAX_PAGES} 页。")
        for i in range(len(doc)):
            page = doc[i]
            try:
                tp = page.get_textpage()
                raw = tp.get_text_bounded().strip()
                tp.close()
                if len(re.findall(r"[\u4e00-\u9fff0-9A-Za-z]", raw)) < 7 or raw.count("�") > 4:
                    w, h = page.get_size()
                    if min(w, h) <= 0:
                        raise ValueError("PDF 页面尺寸异常。")
                    bmp = page.render(scale=min(3, 2100 / max(w, h)))
                    scanned += 1
                    try:
                        raw = _ocr(bmp.to_pil()) or raw
                    finally:
                        bmp.close()
                if not raw:
                    empty.append(i + 1)
                text.append(raw)
            finally:
                page.close()
    note = f"共 {len(text)} 页，图像识别 {scanned} 页"
    if empty:
        note += "；第 " + "、".join(map(str, empty)) + " 页未读出，请另补"
    return "\n".join(text), note


def recognize(data):
    if not data:
        raise ValueError("文件为空，请重新选择。")
    with _lock:
        if data.startswith(b"%PDF-"):
            result, note = _read_pdf(data)
        else:
            from PIL import Image

            with Image.open(BytesIO(data), formats=["PNG", "JPEG", "WEBP", "BMP"]) as img:
                result = _ocr(img)
            note = "本机图片识别"
    result = result.replace("\x00", "").strip()
    if not result:
        raise ValueError("未读出文字，请换清晰图片或直接粘贴原文。")
    if len(result) > MAX_CHARS:
        raise ValueError("文字过长，请截取费用与退费相关页面。")
    return {"text": result, "note": note}
