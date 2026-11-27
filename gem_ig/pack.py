import csv
from datetime import date
from pathlib import Path

from gem_ig.content import recent_posts

SLIDES = (
    "01-kapak.png",
    "02-icerik.png",
    "03-icerik.png",
    "04-icerik.png",
    "05-icerik.png",
    "06-iletisim.png",
)


def pack_dir(root: Path) -> Path:
    return root / "assets" / "campaign" / "36-gun"


def load_plan(root: Path) -> list[dict]:
    path = pack_dir(root) / "00-Yayin-Plani.csv"
    if not path.exists():
        return []
    with path.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle, delimiter=";"))
    plan = []
    for row in rows:
        folder = (row.get("Dosya adı") or "").strip()
        if not folder or "-" not in folder:
            continue
        plan.append(
            {
                "day": int(row["Gün"]),
                "folder": folder,
                "topic_id": folder.split("-", 1)[1],
                "hook": (row.get("Kapak başlığı") or "").strip(),
            }
        )
    return plan


def pack_slides(root: Path, topic_id: str) -> list[Path] | None:
    row = next((item for item in load_plan(root) if item["topic_id"] == topic_id), None)
    if row is None:
        return None
    folder = pack_dir(root) / "02-Kaydirmali-Postlar" / row["folder"]
    files = [folder / name for name in SLIDES]
    if not all(path.exists() for path in files):
        return None
    return files


def pack_story(root: Path, topic_id: str) -> Path | None:
    row = next((item for item in load_plan(root) if item["topic_id"] == topic_id), None)
    if row is None:
        return None
    path = pack_dir(root) / "03-Story" / f"{row['folder']}.png"
    return path if path.exists() else None


def next_pack_topic(
    root: Path,
    topics: list[dict],
    history: list[dict],
    today: date,
    lookback_days: int,
) -> dict | None:
    recent = {item.get("topic_id") for item in recent_posts(history, today, lookback_days)}
    by_id = {topic["id"]: topic for topic in topics if topic.get("lang", "tr") == "tr"}
    for row in load_plan(root):
        if row["topic_id"] in recent:
            continue
        topic = by_id.get(row["topic_id"])
        if topic is not None and pack_slides(root, topic["id"]):
            return topic
    return None
