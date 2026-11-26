import re
import shutil
import struct
import subprocess
from pathlib import Path

from gem_ig.paths import PILLAR_LABELS, ROOT

HEX_COLOR = re.compile(r"^#[0-9a-fA-F]{6}$")


def find_chrome() -> str:
    import os

    configured = os.environ.get("CHROME_PATH")
    if configured and Path(configured).exists():
        return configured
    candidates = [
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
        "google-chrome",
        "google-chrome-stable",
        "chromium",
        "chromium-browser",
    ]
    for candidate in candidates:
        if candidate.startswith("/"):
            if Path(candidate).exists():
                return candidate
            continue
        found = shutil.which(candidate)
        if found:
            return found
    raise RuntimeError("Chrome bulunamadı. CHROME_PATH ile yol verebilirsiniz.")


def png_size(path: Path) -> tuple[int, int]:
    with path.open("rb") as handle:
        header = handle.read(24)
    if header[:8] != b"\x89PNG\r\n\x1a\n":
        raise RuntimeError(f"PNG değil: {path}")
    return struct.unpack(">II", header[16:24])


def color(brand: dict, name: str, fallback: str) -> str:
    value = (brand.get("colors") or {}).get(name, fallback)
    return value if HEX_COLOR.match(value or "") else fallback


def escape(text: str) -> str:
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def stage_assets(build: Path) -> None:
    fonts = build / "fonts"
    fonts.mkdir(parents=True, exist_ok=True)
    for name in ("Livvic-Bold.ttf", "Livvic-Regular.ttf", "NunitoSans.ttf"):
        shutil.copy(ROOT / "assets" / "fonts" / name, fonts / name)
    shutil.copy(ROOT / "assets" / "brand" / "logo.png", build / "logo.png")


def stylesheet(brand: dict, width: int, height: int, template: str) -> str:
    ink = color(brand, "ink", "#1a1b1e")
    orange = color(brand, "orange", "#ff3900")
    amber = color(brand, "amber", "#ff7100")
    navy = color(brand, "navy", "#2a284f")
    blue = color(brand, "blue", "#2966be")
    paper = color(brand, "paper", "#fef4f0")
    muted = color(brand, "muted", "#d9d3ce")
    white = color(brand, "white", "#ffffff")
    display = brand.get("fonts", {}).get("display", "Livvic")
    body = brand.get("fonts", {}).get("body", "Nunito Sans")
    pad_bottom = 300 if height > width else 72
    return f"""
@font-face {{
  font-family: "Nunito Sans";
  src: url("fonts/NunitoSans.ttf") format("truetype");
  font-weight: 200 900;
  font-style: normal;
  font-display: block;
}}
@font-face {{
  font-family: "Livvic";
  src: url("fonts/Livvic-Regular.ttf") format("truetype");
  font-weight: 400;
  font-style: normal;
  font-display: block;
}}
@font-face {{
  font-family: "Livvic";
  src: url("fonts/Livvic-Bold.ttf") format("truetype");
  font-weight: 700;
  font-style: normal;
  font-display: block;
}}
* {{ box-sizing: border-box; }}
html, body {{
  margin: 0;
  width: {width}px;
  height: {height}px;
  overflow: hidden;
  background: {ink};
  color: {paper};
  font-family: "{body}", "Segoe UI", sans-serif;
  -webkit-font-smoothing: antialiased;
}}
.frame {{
  width: {width}px;
  height: {height}px;
  position: relative;
  padding: {86 if height > width else 68}px 78px {pad_bottom}px;
  display: flex;
  flex-direction: column;
  background:
    radial-gradient(circle at 88% 8%, rgba(255,57,0,0.42), transparent 36%),
    radial-gradient(circle at 0% 100%, rgba(41,102,190,0.38), transparent 42%),
    {ink};
}}
.frame.screen {{
  background:
    linear-gradient(180deg, {navy} 0%, {ink} 42%),
    {ink};
}}
.top {{
  display: flex;
  align-items: center;
  gap: 18px;
}}
.mark {{
  width: 84px;
  height: 84px;
  border-radius: 22px;
  overflow: hidden;
  border: 2px solid {orange};
  flex: 0 0 auto;
  background: #000;
}}
.mark img {{ width: 100%; height: 100%; object-fit: cover; display: block; }}
.brand {{
  font-family: "{display}", sans-serif;
  font-weight: 700;
  letter-spacing: 0.12em;
  font-size: 28px;
  color: {white};
}}
.sub {{ color: {muted}; font-size: 20px; margin-top: 2px; }}
.kicker {{
  margin-top: 42px;
  color: {amber};
  font-weight: 800;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  font-size: 22px;
}}
h1 {{
  margin: 18px 0 0;
  font-family: "{display}", sans-serif;
  font-weight: 700;
  font-size: {64 if height > width else 58}px;
  line-height: 1.05;
  letter-spacing: -0.03em;
  color: {white};
  max-width: 920px;
}}
.rule {{
  width: 120px;
  height: 8px;
  border-radius: 99px;
  background: {orange};
  margin-top: 28px;
}}
.idea {{
  margin-top: 28px;
  font-size: 30px;
  line-height: 1.35;
  color: {paper};
  max-width: 900px;
}}
.num {{
  font-family: "{display}", sans-serif;
  font-weight: 700;
  font-size: 92px;
  color: {orange};
  line-height: 0.9;
  margin-top: 36px;
}}
.body {{
  margin-top: 18px;
  font-size: 32px;
  line-height: 1.4;
  color: {paper};
  max-width: 900px;
}}
.foot {{
  position: absolute;
  left: 78px;
  right: 78px;
  bottom: {210 if height > width else 48}px;
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  gap: 24px;
  color: {muted};
  font-size: 22px;
}}
.foot strong {{ color: {white}; font-family: "{display}", sans-serif; font-size: 26px; }}
.progress {{
  position: absolute;
  left: 0;
  top: 0;
  height: 10px;
  background: {orange};
}}
.window {{
  margin-top: 36px;
  background: {paper};
  color: {ink};
  border-radius: 28px;
  overflow: hidden;
  box-shadow: 0 24px 60px rgba(0,0,0,0.28);
}}
.chrome-bar {{
  height: 64px;
  background: #efe8e3;
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 0 22px;
}}
.dot {{ width: 14px; height: 14px; border-radius: 50%; background: {orange}; display: inline-block; }}
.dot:nth-child(2) {{ background: {amber}; }}
.dot:nth-child(3) {{ background: {blue}; }}
.url {{
  margin-left: 12px;
  background: white;
  border-radius: 999px;
  padding: 8px 16px;
  font-size: 18px;
  color: #5c564f;
}}
.window-body {{ padding: 36px 36px 42px; }}
.window-body .num {{ margin-top: 0; font-size: 72px; }}
.window-body h1 {{ color: {ink}; font-size: 48px; }}
.window-body .body {{ color: #3a342f; font-size: 28px; }}
.frame.reel .top {{
  position: absolute;
  top: 72px;
  left: 78px;
  right: 78px;
}}
.frame.reel {{
  justify-content: center;
}}
.frame.reel .kicker {{
  margin-top: 0;
}}
.frame.reel h1 {{
  font-size: 68px;
}}
"""


def slide_document(
    brand: dict,
    width: int,
    height: int,
    template: str,
    kind: str,
    kicker: str,
    title: str,
    body: str,
    index: int,
    total: int,
) -> str:
    progress = max(8, int(width * index / total))
    footer = f"""
    <div class="foot">
      <div><strong>{escape(brand['website_display'])}</strong><br>@{escape(brand['instagram_handle'])}</div>
      <div>{index:02d} / {total:02d}</div>
    </div>
    <div class="progress" style="width:{progress}px"></div>
    """
    top = f"""
    <div class="top">
      <div class="mark"><img src="logo.png" alt=""></div>
      <div>
        <div class="brand">{escape(brand['name'])}</div>
        <div class="sub">{escape(brand['subtitle'])}</div>
      </div>
    </div>
    """
    if template == "screen":
        inner = f"""
        <div class="window">
          <div class="chrome-bar">
            <span class="dot"></span><span class="dot"></span><span class="dot"></span>
            <span class="url">{escape(brand['website_display'])}/kontrol</span>
          </div>
          <div class="window-body">
            <div class="num">{index:02d}</div>
            <h1>{escape(title)}</h1>
            <p class="body">{escape(body)}</p>
          </div>
        </div>
        """
        main = top + f'<div class="kicker">{escape(kicker)}</div>' + inner
    elif kind == "point":
        main = top + f"""
        <div class="kicker">{escape(kicker)}</div>
        <div class="num">{index:02d}</div>
        <h1>{escape(title)}</h1>
        <p class="body">{escape(body)}</p>
        """
    else:
        main = top + f"""
        <div class="kicker">{escape(kicker)}</div>
        <h1>{escape(title)}</h1>
        <div class="rule"></div>
        <p class="idea">{escape(body)}</p>
        """
    if template == "screen":
        frame_class = "frame screen reel"
    elif height > width:
        frame_class = "frame reel"
    else:
        frame_class = "frame"
    return f"""<!DOCTYPE html>
<html lang="tr">
<head>
  <meta charset="utf-8">
  <style>{stylesheet(brand, width, height, template)}</style>
</head>
<body>
  <article class="{frame_class}">
    {main}
    {footer}
  </article>
</body>
</html>
"""


def screenshot(html_path: Path, png_path: Path, width: int, height: int) -> None:
    import os

    chrome = find_chrome()
    command = [
        chrome,
        "--headless=new",
        "--disable-gpu",
        "--hide-scrollbars",
        "--force-device-scale-factor=1",
        f"--window-size={width},{height}",
        "--no-sandbox",
        "--disable-dev-shm-usage",
        "--virtual-time-budget=4000",
        f"--screenshot={png_path}",
        html_path.as_uri(),
    ]
    if os.environ.get("CI"):
        command.append("--disable-setuid-sandbox")
    completed = subprocess.run(command, capture_output=True, text=True, timeout=60)
    if completed.returncode != 0 or not png_path.exists():
        detail = (completed.stderr or completed.stdout or "çıktı yok")[-800:]
        raise RuntimeError(f"Slayt görüntüsü alınamadı: {detail}")
    actual_w, actual_h = png_size(png_path)
    expected_ratio = width / height
    actual_ratio = actual_w / actual_h
    if abs(actual_ratio - expected_ratio) > 0.03:
        raise RuntimeError(
            f"Slayt oranı bozuk: gelen {actual_w}x{actual_h}, beklenen {width}x{height}"
        )


def to_jpeg(png_path: Path, jpeg_path: Path, width: int, height: int) -> None:
    command = [
        "ffmpeg",
        "-y",
        "-i",
        str(png_path),
        "-vf",
        f"scale={width}:{height}:flags=lanczos",
        "-q:v",
        "2",
        str(jpeg_path),
    ]
    completed = subprocess.run(command, capture_output=True, text=True)
    if completed.returncode != 0:
        raise RuntimeError((completed.stderr or "ffmpeg jpeg hatası")[-800:])


def frames_for(topic: dict, brand: dict, kind: str) -> list[dict]:
    label = PILLAR_LABELS.get(topic["pillar"], topic["pillar"])
    total = 6
    slides = [
        {
            "kind": "cover",
            "kicker": f"{label} · bugün uygula",
            "title": topic["hook"],
            "body": topic["idea"],
            "index": 1,
            "total": total,
        }
    ]
    for offset, point in enumerate(topic["points"], start=2):
        slides.append(
            {
                "kind": "point",
                "kicker": label,
                "title": point["title"],
                "body": point["text"],
                "index": offset,
                "total": total,
            }
        )
    slides.append(
        {
            "kind": "cta",
            "kicker": "Bu hafta kontrol edin",
            "title": "Kendi hesabınızda bir adımı bugün uygulayın.",
            "body": f"Ayrıntı ve hizmetler {brand['website_display']} adresinde.",
            "index": 6,
            "total": total,
        }
    )
    if kind == "image":
        cover = dict(slides[0])
        cover["total"] = 1
        return [cover]
    return slides


def render_slides(
    topic: dict,
    brand: dict,
    build: Path,
    template: str,
    width: int,
    height: int,
    as_jpeg: bool,
) -> list[Path]:
    build.mkdir(parents=True, exist_ok=True)
    stage_assets(build)
    rendered = []
    slide_kind = "image" if template == "image" else "deck"
    for slide in frames_for(topic, brand, slide_kind):
        html_path = build / f"slide-{slide['index']:02d}.html"
        png_path = build / f"slide-{slide['index']:02d}.png"
        html_path.write_text(
            slide_document(
                brand=brand,
                width=width,
                height=height,
                template=template,
                kind=slide["kind"],
                kicker=slide["kicker"],
                title=slide["title"],
                body=slide["body"],
                index=slide["index"],
                total=slide["total"],
            ),
            encoding="utf-8",
        )
        screenshot(html_path, png_path, width, height)
        if as_jpeg:
            jpeg_path = build / f"slide-{slide['index']:02d}.jpg"
            to_jpeg(png_path, jpeg_path, width, height)
            rendered.append(jpeg_path)
        else:
            rendered.append(png_path)
    return rendered
