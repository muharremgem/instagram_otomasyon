import re
import shutil
import struct
import subprocess
from datetime import date
from pathlib import Path

from gem_ig.paths import ROOT

THEMES = ("atelier", "midnight", "split", "ticket")
PILLS = {
    "seo": "SEO İPUCU",
    "geo": "GEO İPUCU",
    "ads": "REKLAM İPUCU",
    "brand": "MARKA İPUCU",
    "web": "WEB İPUCU",
    "software": "YAZILIM İPUCU",
}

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


def visual_theme(day: date) -> str:
    return THEMES[day.toordinal() % len(THEMES)]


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


def accent(title: str) -> str:
    words = str(title).split()
    count = 1 if len(words) <= 3 else 2
    if len(words) <= count:
        return escape(title)
    head = escape(" ".join(words[:-count]))
    tail = escape(" ".join(words[-count:]))
    return f'{head} <span class="hot">{tail}</span>'


def stylesheet(brand: dict, width: int, height: int) -> str:
    orange = color(brand, "orange", "#ff3900")
    white = color(brand, "white", "#ffffff")
    display = brand.get("fonts", {}).get("display", "Livvic")
    body = brand.get("fonts", {}).get("body", "Nunito Sans")
    if height >= 1600:
        title_size = 64
    elif height > width:
        title_size = 60
    else:
        title_size = 58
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
  background: #0c0c0e;
}}
.frame {{
  width: {width}px;
  height: {height}px;
  position: relative;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  background: #0c0c0e;
  color: {white};
  font-family: "{body}", "Segoe UI", sans-serif;
  -webkit-font-smoothing: antialiased;
}}
.rings {{
  position: absolute;
  width: 620px;
  height: 620px;
  right: -230px;
  bottom: -230px;
  border: 2px solid {orange};
  border-radius: 50%;
  opacity: 0.42;
  z-index: 0;
  pointer-events: none;
}}
.rings::before,
.rings::after {{
  content: "";
  position: absolute;
  border-radius: 50%;
  border: 2px solid {orange};
}}
.rings::before {{ inset: 86px; }}
.rings::after {{ inset: 186px; }}
.bar, .copyblock, .foot, .story-safe {{ position: relative; z-index: 1; }}
.bar {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 68px 72px 0;
}}
.pill {{
  display: inline-flex;
  align-items: center;
  background: {orange};
  color: {white};
  font-weight: 800;
  letter-spacing: 0.08em;
  font-size: 18px;
  line-height: 1;
  border-radius: 999px;
  padding: 14px 22px;
}}
.mark {{
  width: 84px;
  height: 84px;
  border-radius: 50%;
  overflow: hidden;
  border: 3px solid {orange};
  background: #000;
  flex: 0 0 auto;
}}
.mark img {{ width: 100%; height: 100%; object-fit: cover; display: block; }}
.copyblock {{
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  justify-content: center;
  padding: 12px 76px 0;
  overflow: hidden;
}}
.num {{ display: none; }}
.kind-point .num {{
  display: block;
  font-family: "{display}", sans-serif;
  font-weight: 700;
  font-size: 108px;
  line-height: 0.82;
  letter-spacing: -0.045em;
  color: {orange};
  margin: 0 0 18px;
}}
h1 {{
  margin: 0;
  font-family: "{display}", sans-serif;
  font-weight: 700;
  font-size: {title_size}px;
  line-height: 1.02;
  letter-spacing: -0.035em;
  max-width: 100%;
  overflow-wrap: break-word;
}}
.hot {{ color: {orange}; }}
.copy {{
  margin: 22px 0 0;
  max-width: 920px;
  font-size: 28px;
  line-height: 1.38;
  color: #b9b9c4;
  overflow-wrap: break-word;
}}
.list {{ display: none; }}
.kind-cta .copy {{ display: none; }}
.kind-cta .list {{
  display: flex;
  flex-direction: column;
  gap: 12px;
  margin-top: 28px;
}}
.kind-cta h1 {{ font-size: 52px; }}
.row {{
  display: flex;
  align-items: center;
  gap: 16px;
  background: #17171b;
  border: 1px solid rgba(255, 255, 255, 0.08);
  border-radius: 18px;
  padding: 16px 18px;
  color: {white};
  font-family: "{display}", sans-serif;
  font-weight: 700;
  font-size: 24px;
  line-height: 1.25;
}}
.badge {{
  width: 36px;
  height: 36px;
  border-radius: 10px;
  background: {orange};
  color: {white};
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 18px;
  flex: 0 0 auto;
}}
.foot {{
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 24px;
  padding: 20px 72px 60px;
}}
.swipe {{
  font-family: "{display}", sans-serif;
  font-weight: 700;
  font-size: 28px;
  color: {white};
  border-bottom: 4px solid {orange};
  line-height: 1.05;
  padding-bottom: 1px;
}}
.kind-point .swipe {{ visibility: hidden; }}
.kind-cta .count {{ display: none; }}
.pager {{
  display: flex;
  align-items: center;
  gap: 14px;
}}
.count {{
  background: {orange};
  color: {white};
  font-weight: 800;
  font-size: 20px;
  border-radius: 999px;
  padding: 10px 16px;
  line-height: 1;
}}
.handle {{
  color: #dedee6;
  font-weight: 700;
  font-size: 22px;
}}
.shape-square .bar {{ padding: 72px 156px 0; }}
.shape-square .copyblock {{ padding: 8px 156px 0; }}
.shape-square .foot {{ padding: 16px 156px 72px; }}
.shape-square.kind-cover h1 {{ font-size: 68px; line-height: 1.04; }}
.shape-square.kind-cover .copy {{ font-size: 26px; max-width: 100%; }}
.shape-portrait .bar {{ padding: 84px 80px 0; }}
.shape-portrait .copyblock {{ padding: 12px 84px 0; }}
.shape-portrait .foot {{ padding: 20px 80px 72px; }}
.shape-reel.layout-deck .bar {{ padding: 280px 96px 0; }}
.shape-reel.layout-deck .copyblock {{ padding: 8px 96px 0; }}
.shape-reel.layout-deck .foot {{ padding: 16px 96px 340px; }}
.shape-reel.layout-deck .rings {{ bottom: 120px; right: -200px; }}
.shape-reel.layout-deck h1 {{ font-size: 68px; }}
.story-safe {{
  height: 100%;
  display: flex;
  flex-direction: column;
  justify-content: center;
  padding: 280px 72px 300px;
  gap: 34px;
}}
.story-top {{
  display: flex;
  align-items: center;
  justify-content: space-between;
}}
.story-top .mark {{ width: 92px; height: 92px; }}
.story-card {{
  position: relative;
  overflow: hidden;
  border: 1.5px solid rgba(255, 255, 255, 0.16);
  border-radius: 36px;
  background: #101014;
  padding: 34px 36px 28px;
}}
.story-card .rings {{
  width: 360px;
  height: 360px;
  right: -120px;
  bottom: -130px;
}}
.story-card .bar {{ padding: 0 0 26px; }}
.story-card .mark {{ width: 70px; height: 70px; }}
.story-card .pill {{ font-size: 15px; padding: 11px 16px; }}
.story-card h1 {{ font-size: 48px; }}
.story-card .copy {{ font-size: 24px; max-width: 100%; margin-top: 16px; }}
.story-card .foot {{ padding: 28px 0 4px; }}
.story-card .swipe {{ font-size: 24px; }}
.story-out {{ text-align: center; }}
.story-line {{
  display: inline-block;
  font-family: "{display}", sans-serif;
  font-weight: 700;
  font-size: 36px;
  color: {white};
  border-bottom: 4px solid {orange};
  line-height: 1.05;
}}
.story-handle {{
  margin-top: 16px;
  font-weight: 700;
  font-size: 26px;
  color: #dedee6;
}}
"""


def slide_document(
    brand: dict,
    width: int,
    height: int,
    theme: str,
    mode: str,
    kind: str,
    kicker: str,
    title: str,
    body: str,
    index: int,
    total: int,
    items: list[str] | None = None,
) -> str:
    chosen = theme if theme in THEMES else THEMES[0]
    if height >= 1600:
        shape = "reel"
    elif height > width:
        shape = "portrait"
    else:
        shape = "square"
    layout = "story" if mode == "story" else "deck"
    kind_name = kind if kind in {"cover", "point", "cta"} else "cover"
    handle = escape(brand["instagram_handle"])
    rows = "".join(
        f'<div class="row"><span class="badge">{number}</span><span>{escape(item)}</span></div>'
        for number, item in enumerate(items or [], start=1)
    )
    swipe = "Bunu kaydet" if kind_name == "cta" else "Kaydır →"
    if layout == "story":
        inner = f"""
    <div class="story-safe">
      <div class="story-top">
        <div class="pill">YENİ GÖNDERİ</div>
        <div class="mark"><img src="logo.png" alt=""></div>
      </div>
      <div class="story-card">
        <div class="rings"></div>
        <div class="bar">
          <div class="pill">{escape(kicker)}</div>
          <div class="mark"><img src="logo.png" alt=""></div>
        </div>
        <h1>{accent(title)}</h1>
        <p class="copy">{escape(body)}</p>
        <footer class="foot">
          <div class="swipe">Kaydır →</div>
          <div class="pager"><span class="count">{index}/{total} →</span><span class="handle">@{handle}</span></div>
        </footer>
      </div>
      <div class="story-out">
        <div class="story-line">Akışta kaydırın</div>
        <div class="story-handle">@{handle}</div>
      </div>
    </div>"""
    else:
        inner = f"""
    <div class="rings"></div>
    <header class="bar">
      <div class="pill">{escape(kicker)}</div>
      <div class="mark"><img src="logo.png" alt=""></div>
    </header>
    <div class="copyblock">
      <div class="num">{(index - 1):02d}</div>
      <h1>{accent(title)}</h1>
      <p class="copy">{escape(body)}</p>
      <div class="list">{rows}</div>
    </div>
    <footer class="foot">
      <div class="swipe">{escape(swipe)}</div>
      <div class="pager"><span class="count">{index}/{total} →</span><span class="handle">@{handle}</span></div>
    </footer>"""
    return f"""<!DOCTYPE html>
<html lang="tr">
<head>
  <meta charset="utf-8">
  <style>{stylesheet(brand, width, height)}</style>
</head>
<body>
  <article class="frame theme-{chosen} shape-{shape} layout-{layout} kind-{kind_name}">
    {inner}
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
    del brand
    label = PILLS.get(topic["pillar"], "İPUCU")
    total = 6
    slides = [
        {
            "kind": "cover",
            "kicker": label,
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
            "kicker": "BU HAFTA",
            "title": topic.get("cta") or "Bugün bir adımı uygulayın.",
            "body": "",
            "items": [point["title"] for point in topic["points"]],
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
    layout: str,
    theme: str,
    width: int,
    height: int,
    as_jpeg: bool,
) -> list[Path]:
    build.mkdir(parents=True, exist_ok=True)
    stage_assets(build)
    rendered = []
    slide_kind = "image" if layout == "image" else "deck"
    mode = "screen" if layout == "screen" else "deck"
    for slide in frames_for(topic, brand, slide_kind):
        html_path = build / f"slide-{slide['index']:02d}.html"
        png_path = build / f"slide-{slide['index']:02d}.png"
        html_path.write_text(
            slide_document(
                brand=brand,
                width=width,
                height=height,
                theme=theme,
                mode=mode,
                kind=slide["kind"],
                kicker=slide["kicker"],
                title=slide["title"],
                body=slide["body"],
                index=slide["index"],
                total=slide["total"],
                items=slide.get("items"),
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


def render_story(topic: dict, brand: dict, build: Path, theme: str, total: int = 6) -> Path:
    build.mkdir(parents=True, exist_ok=True)
    stage_assets(build)
    cover = frames_for(topic, brand, "deck")[0]
    html_path = build / "story.html"
    png_path = build / "story.png"
    jpeg_path = build / "story.jpg"
    html_path.write_text(
        slide_document(
            brand=brand,
            width=1080,
            height=1920,
            theme=theme,
            mode="story",
            kind=cover["kind"],
            kicker=cover["kicker"],
            title=cover["title"],
            body=cover["body"],
            index=1,
            total=total,
        ),
        encoding="utf-8",
    )
    screenshot(html_path, png_path, 1080, 1920)
    to_jpeg(png_path, jpeg_path, 1080, 1920)
    return jpeg_path
