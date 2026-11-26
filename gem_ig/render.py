import re
import shutil
import struct
import subprocess
from datetime import date
from pathlib import Path

from gem_ig.paths import PILLAR_LABELS, ROOT

THEMES = ("atelier", "midnight", "split", "ticket")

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


def stylesheet(brand: dict, width: int, height: int) -> str:
    orange = color(brand, "orange", "#ff3900")
    navy = color(brand, "navy", "#2a284f")
    ink = color(brand, "ink", "#1a1b1e")
    blue = color(brand, "blue", "#2966be")
    paper = color(brand, "paper", "#fef4f0")
    white = color(brand, "white", "#ffffff")
    display = brand.get("fonts", {}).get("display", "Livvic")
    body = brand.get("fonts", {}).get("body", "Nunito Sans")
    title = 60 if height >= 1600 else (56 if height > width else 52)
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
}}
.frame {{
  width: {width}px;
  height: {height}px;
  position: relative;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  font-family: "{body}", "Segoe UI", sans-serif;
  -webkit-font-smoothing: antialiased;
}}
.slab {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 24px;
  padding: 64px 72px 0;
}}
.top {{ display: flex; align-items: center; gap: 16px; min-width: 0; }}
.mark {{
  width: 78px;
  height: 78px;
  border-radius: 20px;
  overflow: hidden;
  flex: 0 0 auto;
  background: #000;
}}
.mark img {{ width: 100%; height: 100%; object-fit: cover; display: block; }}
.brand {{
  font-family: "{display}", sans-serif;
  font-weight: 700;
  letter-spacing: 0.14em;
  font-size: 22px;
}}
.sub {{ font-size: 18px; margin-top: 4px; }}
.num {{
  font-family: "{display}", sans-serif;
  font-weight: 700;
  line-height: 0.8;
  letter-spacing: -0.04em;
}}
.pillar {{ display: none; }}
.copyblock {{
  flex: 1;
  display: flex;
  flex-direction: column;
  min-height: 0;
  padding: 36px 72px 56px;
}}
.kicker {{
  display: flex;
  align-items: center;
  gap: 12px;
  margin: 0;
  font-weight: 800;
  letter-spacing: 0.16em;
  text-transform: uppercase;
  font-size: 18px;
}}
.dash {{
  width: 28px;
  height: 4px;
  border-radius: 99px;
  background: {orange};
  display: inline-block;
}}
h1 {{
  margin: 18px 0 0;
  font-family: "{display}", sans-serif;
  font-weight: 700;
  font-size: {title}px;
  line-height: 1.08;
  letter-spacing: -0.035em;
  max-width: 100%;
  overflow-wrap: break-word;
}}
.copy {{
  margin: 26px 0 0;
  font-size: 30px;
  line-height: 1.4;
  max-width: 100%;
  overflow-wrap: break-word;
}}
.foot {{
  margin-top: auto;
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  gap: 24px;
  padding-top: 28px;
  font-size: 20px;
}}
.foot strong {{
  font-family: "{display}", sans-serif;
  font-size: 26px;
  font-weight: 700;
}}
.window {{
  margin-top: 8px;
  background: {white};
  color: {ink};
  border-radius: 28px;
  overflow: hidden;
  border: 1px solid rgba(22, 18, 40, 0.08);
  box-shadow: 0 22px 50px rgba(16, 12, 32, 0.16);
}}
.chrome-bar {{
  height: 62px;
  background: #efe8e2;
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 0 22px;
}}
.dot {{ width: 13px; height: 13px; border-radius: 50%; background: {orange}; display: inline-block; }}
.dot:nth-child(2) {{ background: {navy}; }}
.dot:nth-child(3) {{ background: {blue}; }}
.url {{
  margin-left: 12px;
  background: {white};
  border-radius: 999px;
  padding: 8px 16px;
  font-size: 18px;
  color: #5c564f;
}}
.window-body {{ padding: 36px 40px 42px; }}
.win-num {{
  font-family: "{display}", sans-serif;
  font-weight: 700;
  font-size: 22px;
  letter-spacing: 0.14em;
  color: {orange};
}}
.window-body h2 {{
  margin: 14px 0 0;
  font-family: "{display}", sans-serif;
  font-weight: 700;
  font-size: 48px;
  line-height: 1.08;
  letter-spacing: -0.03em;
  color: {ink};
}}
.window-body p {{
  margin: 16px 0 0;
  font-size: 28px;
  line-height: 1.4;
  color: #3c3844;
}}
.layout-deck .window {{ display: none; }}
.layout-screen h1, .layout-screen .copy {{ display: none; }}
.layout-screen.theme-atelier .num,
.layout-screen.theme-midnight .num,
.layout-screen.theme-ticket .num {{ display: none; }}

.theme-atelier {{ background: #f4efe8; color: {navy}; }}
.theme-atelier .brand {{ color: {navy}; }}
.theme-atelier .sub {{ color: #6e6878; }}
.theme-atelier .num {{ font-size: 132px; color: {orange}; }}
.theme-atelier .kicker {{ color: {orange}; }}
.theme-atelier h1 {{ color: {navy}; }}
.theme-atelier .copy {{ color: #3a3646; }}
.theme-atelier .foot {{ color: #6e6878; border-top: 1px solid rgba(42, 40, 79, 0.16); }}
.theme-atelier .foot strong {{ color: {navy}; }}

.theme-midnight {{ background: #12101c; color: {paper}; }}
.theme-midnight::before {{
  content: "";
  position: absolute;
  width: 640px;
  height: 640px;
  border: 1px solid rgba(255, 57, 0, 0.45);
  border-radius: 50%;
  right: -250px;
  top: -210px;
}}
.theme-midnight .copyblock {{ position: relative; z-index: 1; }}
.theme-midnight .brand, .theme-midnight h1, .theme-midnight .foot strong {{ color: {white}; }}
.theme-midnight .sub, .theme-midnight .copy, .theme-midnight .foot {{ color: #d9d3ea; }}
.theme-midnight .kicker {{ color: {orange}; }}
.theme-midnight .num {{
  position: absolute;
  right: 36px;
  bottom: 18px;
  font-size: 200px;
  color: transparent;
  -webkit-text-stroke: 2px {orange};
  z-index: 0;
}}
.theme-midnight .foot {{
  justify-content: flex-start;
  gap: 36px;
  max-width: 68%;
}}
.theme-midnight.shape-reel .num {{ bottom: 170px; }}

.theme-split {{
  flex-direction: row;
  background: #f6f1ea;
  padding: 0;
}}
.theme-split .slab {{
  width: 280px;
  align-self: stretch;
  flex-direction: column;
  align-items: flex-start;
  justify-content: space-between;
  padding: 48px 32px;
  background: {orange};
  color: {white};
}}
.theme-split .top {{ flex-direction: column; align-items: flex-start; gap: 16px; }}
.theme-split .brand {{ letter-spacing: 0.06em; font-size: 22px; }}
.theme-split .brand, .theme-split .sub {{ color: {white}; }}
.theme-split .sub {{ opacity: 0.9; font-size: 16px; }}
.theme-split .num {{
  font-size: 104px;
  color: {white};
  margin: 24px 0;
}}
.theme-split .pillar {{
  display: block;
  font-weight: 800;
  letter-spacing: 0.16em;
  text-transform: uppercase;
  font-size: 18px;
}}
.theme-split .copyblock {{
  background: #f6f1ea;
  padding: 56px 52px 44px;
}}
.theme-split h1 {{ font-size: 46px; }}
.theme-split .kicker {{ display: none; }}
.theme-split h1 {{ color: {navy}; }}
.theme-split .copy {{ color: #3a3646; }}
.theme-split .foot {{ color: #6e6878; }}
.theme-split .foot strong {{ color: {navy}; }}

.theme-ticket {{
  background: linear-gradient(145deg, {orange} 0%, #2a1848 46%, {navy} 100%);
  padding: 42px;
}}
.theme-ticket .slab {{
  background: #fbf7f2;
  border-radius: 32px 32px 0 0;
  padding: 48px 56px 0;
}}
.theme-ticket .copyblock {{
  background: #fbf7f2;
  border-radius: 0 0 32px 32px;
  padding: 28px 56px 44px;
}}
.theme-ticket .brand {{ color: {navy}; }}
.theme-ticket .sub {{ color: #6e6878; }}
.theme-ticket .num {{
  width: 116px;
  height: 116px;
  flex: 0 0 auto;
  border-radius: 50%;
  background: {orange};
  color: {white};
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 40px;
  letter-spacing: 0;
}}
.theme-ticket .kicker {{ color: {orange}; }}
.theme-ticket h1 {{ color: {navy}; }}
.theme-ticket .copy {{ color: #3a3646; }}
.theme-ticket .foot {{ color: #6e6878; border-top: 1px dashed rgba(255, 57, 0, 0.45); }}
.theme-ticket .foot strong {{ color: {navy}; }}

.shape-portrait .copy {{ font-size: 32px; }}
.shape-portrait .slab {{ padding: 72px 80px 0; }}
.shape-portrait .copyblock {{ padding: 28px 80px 72px; }}
.shape-reel .num,
.shape-reel .pillar {{ display: none; }}
.shape-reel .slab {{ padding: 300px 100px 0; }}
.shape-reel .copyblock {{
  padding: 28px 100px 360px;
  justify-content: center;
}}
.shape-reel h1 {{ font-size: 58px; }}
.shape-reel .copy {{ font-size: 32px; }}
.shape-reel .foot {{ max-width: 100%; }}
.shape-reel.theme-split {{
  flex-direction: column;
  background: #f6f1ea;
  border-left: 22px solid {orange};
}}
.shape-reel.theme-split .slab {{
  width: auto;
  flex-direction: row;
  align-items: center;
  justify-content: flex-start;
  background: transparent;
  padding: 300px 100px 0;
}}
.shape-reel.theme-split .top {{ flex-direction: row; align-items: center; }}
.shape-reel.theme-split .brand,
.shape-reel.theme-split .sub {{ color: {navy}; }}
.shape-reel.theme-split .copyblock {{
  background: transparent;
  padding: 28px 100px 360px;
}}
.shape-reel.theme-split .kicker {{ display: flex; }}
.shape-reel.theme-split h1 {{ font-size: 58px; color: {navy}; }}
.shape-reel.theme-midnight .num {{ display: none; }}
.shape-reel.theme-ticket {{
  padding: 270px 64px 300px;
}}
.shape-reel.theme-ticket .slab {{
  padding: 40px 48px 0;
  border-radius: 28px 28px 0 0;
}}
.shape-reel.theme-ticket .copyblock {{
  padding: 24px 48px 40px;
  border-radius: 0 0 28px 28px;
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
) -> str:
    chosen = theme if theme in THEMES else THEMES[0]
    if height >= 1600:
        shape = "reel"
    elif height > width:
        shape = "portrait"
    else:
        shape = "square"
    layout = "screen" if mode == "screen" else "deck"
    window = f"""
    <div class="window">
      <div class="chrome-bar">
        <span class="dot"></span><span class="dot"></span><span class="dot"></span>
        <span class="url">{escape(brand['website_display'])}</span>
      </div>
      <div class="window-body">
        <div class="win-num">{index:02d} / {total:02d}</div>
        <h2>{escape(title)}</h2>
        <p>{escape(body)}</p>
      </div>
    </div>
    """
    return f"""<!DOCTYPE html>
<html lang="tr">
<head>
  <meta charset="utf-8">
  <style>{stylesheet(brand, width, height)}</style>
</head>
<body>
  <article class="frame theme-{chosen} shape-{shape} layout-{layout} kind-{escape(kind)}">
    <div class="slab">
      <div class="top">
        <div class="mark"><img src="logo.png" alt=""></div>
        <div>
          <div class="brand">{escape(brand['name'])}</div>
          <div class="sub">{escape(brand['subtitle'])}</div>
        </div>
      </div>
      <div class="num">{index:02d}</div>
      <div class="pillar">{escape(kicker)}</div>
    </div>
    <div class="copyblock">
      <p class="kicker"><span class="dash"></span>{escape(kicker)}</p>
      <h1>{escape(title)}</h1>
      <p class="copy">{escape(body)}</p>
      {window}
      <footer class="foot">
        <div><strong>{escape(brand['website_display'])}</strong><br>@{escape(brand['instagram_handle'])}</div>
        <div>{index:02d} / {total:02d}</div>
      </footer>
    </div>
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


def render_story(topic: dict, brand: dict, build: Path, theme: str) -> Path:
    build.mkdir(parents=True, exist_ok=True)
    stage_assets(build)
    cover = dict(frames_for(topic, brand, "deck")[0])
    cover["index"] = 1
    cover["total"] = 1
    html_path = build / "story.html"
    png_path = build / "story.png"
    jpeg_path = build / "story.jpg"
    html_path.write_text(
        slide_document(
            brand=brand,
            width=1080,
            height=1920,
            theme=theme,
            mode="deck",
            kind=cover["kind"],
            kicker=cover["kicker"],
            title=cover["title"],
            body=cover["body"],
            index=1,
            total=1,
        ),
        encoding="utf-8",
    )
    screenshot(html_path, png_path, 1080, 1920)
    to_jpeg(png_path, jpeg_path, 1080, 1920)
    return jpeg_path
