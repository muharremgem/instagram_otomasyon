import re
import unicodedata
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from gem_ig.paths import WEEKDAYS
from gem_ig.store import load_json


class TopicError(ValueError):
    pass


def normalize(text: str) -> str:
    value = unicodedata.normalize("NFKC", text or "").casefold()
    value = re.sub(r"[^\w\s]", " ", value, flags=re.UNICODE)
    return re.sub(r"\s+", " ", value).strip()


def load_topics(path: Path) -> list[dict]:
    topics = load_json(path, [])
    if not isinstance(topics, list) or not topics:
        raise TopicError("Konu listesi boş.")
    seen_ids = set()
    seen_hooks = set()
    for topic in topics:
        topic_id = topic.get("id") or ""
        hook = topic.get("hook") or ""
        if topic_id in seen_ids:
            raise TopicError(f"Yinelenen konu kimliği: {topic_id}")
        hook_key = normalize(hook)
        if hook_key in seen_hooks:
            raise TopicError(f"Aynı konu farklı başlıkla duruyor: {topic_id}")
        seen_ids.add(topic_id)
        seen_hooks.add(hook_key)
        if topic.get("case_study") and not str(topic.get("source") or "").strip():
            raise TopicError(f"Kaynaksız vaka kullanılamaz: {topic_id}")
        points = topic.get("points") or []
        if len(points) < 4:
            raise TopicError(f"Konuda dört adım yok: {topic_id}")
        for point in points:
            if not point.get("title") or not point.get("text"):
                raise TopicError(f"Eksik adım: {topic_id}")
    return topics


def local_today(timezone_name: str, when: date | None = None) -> date:
    if when is not None:
        return when
    return datetime.now(ZoneInfo(timezone_name)).date()


def format_for(schedule: dict, day: date) -> str | None:
    name = WEEKDAYS[day.weekday()]
    value = schedule["formats_by_weekday"].get(name)
    if value in (None, "", "off", "none"):
        return None
    if value not in {"reel", "carousel", "image"}:
        raise TopicError(f"Bilinmeyen format: {value}")
    return value


def recent_posts(history: list[dict], today: date, lookback_days: int) -> list[dict]:
    cutoff = today - timedelta(days=lookback_days)
    kept = []
    for item in history:
        try:
            posted = date.fromisoformat(item["date"])
        except (KeyError, ValueError):
            continue
        if posted >= cutoff:
            kept.append(item)
    return kept


def choose_topic(
    topics: list[dict],
    history: list[dict],
    today: date,
    pillars: list[str],
    lookback_days: int,
    language: str,
) -> dict | None:
    recent = recent_posts(history, today, lookback_days)
    used_ids = {item.get("topic_id") for item in recent}
    used_hooks = {normalize(item.get("hook", "")) for item in recent}
    pool = []
    for topic in topics:
        if topic.get("lang", "tr") != language:
            continue
        if topic["id"] in used_ids or normalize(topic["hook"]) in used_hooks:
            continue
        pool.append(topic)
    if not pool:
        return None
    counts = Counter(item.get("pillar") for item in recent)
    rotation = len(recent) % len(pillars)

    def rank(pillar: str) -> tuple:
        index = pillars.index(pillar) if pillar in pillars else len(pillars)
        distance = (index - rotation) % len(pillars)
        return (counts[pillar], distance)

    for pillar in sorted(pillars, key=rank):
        contenders = sorted(
            (topic for topic in pool if topic["pillar"] == pillar),
            key=lambda topic: topic["id"],
        )
        if contenders:
            return contenders[today.toordinal() % len(contenders)]
    return None


def reel_template(history: list[dict]) -> str:
    reel_count = sum(1 for item in history if item.get("format") == "reel")
    return "kinetic" if reel_count % 2 == 0 else "screen"


def build_caption(topic: dict, brand: dict) -> str:
    ready = str(topic.get("caption") or "").strip()
    if ready:
        site = brand["website"]
        if site not in ready:
            return f"{ready}\n\n{site}"
        return ready
    steps = "\n".join(
        f"{index}. {point['title']}" for index, point in enumerate(topic["points"], start=1)
    )
    tags = " ".join(f"#{tag.lstrip('#')}" for tag in topic.get("hashtags", []))
    lines = [
        topic["hook"],
        "",
        topic["idea"],
        "",
        "Bugün bakılacak yer:",
        steps,
        "",
        "Bunu kendi hesabınızda kontrol edin. Ölçmediğiniz bir sonucu vaat etmiyoruz.",
        brand["website"],
        "",
        tags,
    ]
    return "\n".join(lines).strip()


def suggested_cron(post_time: str, timezone_name: str) -> str:
    hour, minute = (int(part) for part in post_time.split(":"))
    local = datetime(2026, 1, 15, hour, minute, tzinfo=ZoneInfo(timezone_name))
    utc = local.astimezone(ZoneInfo("UTC"))
    return f"{utc.minute} {utc.hour} * * *"


def publish_allowed(settings: dict, cli_flag: bool, env: dict) -> bool:
    return bool(
        cli_flag
        and settings.get("publish_enabled") is True
        and env.get("PUBLISH") == "true"
    )
