import json
import os
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from gem_ig.content import (
    build_caption,
    choose_topic,
    format_for,
    load_topics,
    local_today,
    publish_allowed,
    reel_template,
)
from gem_ig.paths import ROOT, SECRET_NAMES
from gem_ig.render import render_slides, render_story, visual_theme
from gem_ig.store import load_json, save_json
from gem_ig.video import compose_recording, find_recording, reel_from_frames

DEMO_TOPICS = {
    "carousel": "ads-form-boslugu",
    "kinetic": "geo-ai-cevap",
    "screen": "web-ilk-ekran",
    "image": "brand-tek-cumle",
}


def load_env(root: Path) -> None:
    env_path = root / ".env"
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def load_bundle(root: Path) -> tuple[dict, dict, dict, list[dict]]:
    brand = load_json(root / "config" / "brand.json", {})
    schedule = load_json(root / "config" / "schedule.json", {})
    settings = load_json(root / "config" / "settings.json", {})
    topics = load_topics(root / "content" / "topics.json")
    return brand, schedule, settings, topics


def _write_caption(path: Path, caption: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(caption + "\n", encoding="utf-8")


def render_package(
    root: Path,
    topic: dict,
    brand: dict,
    settings: dict,
    fmt: str,
    template: str | None,
    folder: Path,
    theme: str,
) -> dict:
    caption = build_caption(topic, brand)
    folder.mkdir(parents=True, exist_ok=True)
    _write_caption(folder / "caption.txt", caption)
    from gem_ig.pack import pack_slides

    designed = pack_slides(root, topic["id"]) if fmt in {"carousel", "image"} else None
    if designed:
        files = designed if fmt == "carousel" else designed[:1]
        return {
            "format": fmt,
            "theme": theme,
            "files": [str(path) for path in files],
            "caption": str(folder / "caption.txt"),
            "source": "campaign",
        }
    frame_seconds = float(settings.get("reel_frame_seconds", 4.3))
    if fmt == "carousel":
        files = render_slides(topic, brand, folder / "build", "square", theme, 1080, 1080, True)
        return {"format": fmt, "theme": theme, "files": [str(path) for path in files], "caption": str(folder / "caption.txt")}
    if fmt == "image":
        files = render_slides(topic, brand, folder / "build", "image", theme, 1080, 1350, True)
        return {"format": fmt, "theme": theme, "files": [str(path) for path in files], "caption": str(folder / "caption.txt")}
    chosen = template or "kinetic"
    if chosen == "screen":
        recording = find_recording(root)
        if recording is not None:
            captions = [topic["hook"], *[point["title"] for point in topic["points"]], "muharremgem.com"]
            video = folder / "reel.mp4"
            checked = compose_recording(recording, captions, video, root, frame_seconds)
            return {
                "format": "reel",
                "theme": theme,
                "template": "screen",
                "recording": str(recording),
                "files": [str(video)],
                "caption": str(folder / "caption.txt"),
                "video": checked,
            }
    frames = render_slides(
        topic,
        brand,
        folder / "build",
        "screen" if chosen == "screen" else "kinetic",
        theme,
        1080,
        1920,
        False,
    )
    video = folder / "reel.mp4"
    checked = reel_from_frames(frames, video, root, frame_seconds)
    return {
        "format": "reel",
        "theme": theme,
        "template": chosen,
        "files": [str(video)],
        "frames": [str(path) for path in frames],
        "caption": str(folder / "caption.txt"),
        "video": checked,
    }


def demo(root: Path = ROOT) -> dict:
    brand, _schedule, settings, topics = load_bundle(root)
    by_id = {topic["id"]: topic for topic in topics}
    out = root / "output" / "demo"
    packages = {
        "carousel": render_package(
            root, by_id[DEMO_TOPICS["carousel"]], brand, settings, "carousel", None, out / "carousel", "atelier"
        ),
        "kinetic": render_package(
            root, by_id[DEMO_TOPICS["kinetic"]], brand, settings, "reel", "kinetic", out / "reels" / "kinetic", "midnight"
        ),
        "screen": render_package(
            root, by_id[DEMO_TOPICS["screen"]], brand, settings, "reel", "screen", out / "reels" / "screen-guide", "split"
        ),
        "image": render_package(
            root, by_id[DEMO_TOPICS["image"]], brand, settings, "image", None, out / "image", "ticket"
        ),
    }
    manifest = {
        "mode": "demo",
        "publish": False,
        "packages": packages,
    }
    save_json(out / "manifest.json", manifest)
    return manifest


def _history(root: Path) -> list[dict]:
    return load_json(root / "data" / "history.json", {"posts": []}).get("posts", [])


def _ledger(root: Path) -> dict:
    return load_json(root / "data" / "ledger.json", {"slots": {}})


def _save_ledger(root: Path, ledger: dict) -> None:
    save_json(root / "data" / "ledger.json", ledger)


def dry_run(root: Path, day: date | None) -> dict:
    brand, schedule, settings, topics = load_bundle(root)
    today = local_today(schedule["timezone"], day)
    fmt = format_for(schedule, today)
    folder = root / "output" / "dry-run" / today.isoformat()
    if fmt is None:
        result = {"mode": "dry-run", "date": today.isoformat(), "skipped": "bugun_paylasim_yok"}
        save_json(folder / "result.json", result)
        return result
    history = _history(root)
    from gem_ig.pack import next_pack_topic

    topic = next_pack_topic(
        root, topics, history, today, int(settings["lookback_days"])
    ) or choose_topic(
        topics,
        history,
        today,
        schedule["pillars"],
        int(settings["lookback_days"]),
        settings.get("language", "tr"),
    )
    if topic is None:
        result = {"mode": "dry-run", "date": today.isoformat(), "skipped": "taze_konu_yok"}
        save_json(folder / "result.json", result)
        return result
    from gem_ig.pack import pack_slides

    if pack_slides(root, topic["id"]):
        fmt = "carousel"
    template = reel_template(history) if fmt == "reel" else None
    theme = visual_theme(today)
    rendered = render_package(root, topic, brand, settings, fmt, template, folder, theme)
    result = {
        "mode": "dry-run",
        "date": today.isoformat(),
        "publish": False,
        "topic_id": topic["id"],
        "hook": topic["hook"],
        **rendered,
    }
    save_json(folder / "result.json", result)
    return result


def _remember(root: Path, day: date, topic: dict, fmt: str, template: str | None, media_id: str | None) -> None:
    history_doc = load_json(root / "data" / "history.json", {"posts": []})
    posts = history_doc.setdefault("posts", [])
    if any(item.get("date") == day.isoformat() and item.get("topic_id") == topic["id"] for item in posts):
        return
    posts.append(
        {
            "date": day.isoformat(),
            "topic_id": topic["id"],
            "hook": topic.get("hook", ""),
            "pillar": topic.get("pillar"),
            "format": fmt,
            "template": template,
            "media_id": media_id,
            "source": topic.get("source"),
        }
    )
    save_json(root / "data" / "history.json", history_doc)


def _record_stop(root: Path, day: date, reason: str, extra: dict | None = None) -> dict:
    ledger = _ledger(root)
    slot = ledger.setdefault("slots", {}).setdefault(day.isoformat(), {})
    slot.update(
        {
            "status": "stopped",
            "reason": reason,
            "updated_at": datetime.now(ZoneInfo("UTC")).isoformat(),
        }
    )
    if extra:
        slot.update(extra)
    _save_ledger(root, ledger)
    return {"date": day.isoformat(), "status": "stopped", "reason": reason}


def _ensure_story(root, ledger, client, slot, day, topic, brand, settings, fmt, template) -> str:
    from gem_ig.publish import PublishError, quota_state

    if slot.get("story_media_id"):
        return str(slot["story_media_id"])
    if quota_state(client.publishing_limit()) != "ok":
        raise PublishError("Story için yayın hakkı uygun değil.")
    theme = slot.get("theme") or visual_theme(day)
    folder = root / "output" / "live" / day.isoformat()
    container_id = slot.get("story_container_id")
    if container_id:
        remote = (client.container_status(container_id) or "").upper()
        if remote == "IN_PROGRESS":
            remote = client.wait_until_ready(container_id)
        if remote == "PUBLISHED":
            slot["story_media_id"] = container_id
            slot["story_status"] = "published"
            _save_ledger(root, ledger)
            return str(container_id)
        if remote == "FINISHED":
            media_id = client.publish_container(container_id)
            slot["story_media_id"] = media_id
            slot["story_status"] = "published"
            slot.pop("story_detail", None)
            _save_ledger(root, ledger)
            return media_id
        if remote in {"ERROR", "EXPIRED"} and not slot.get("story_retried"):
            slot["story_retried"] = True
            slot.pop("story_container_id", None)
            _save_ledger(root, ledger)
            container_id = None
        elif remote != "FINISHED":
            raise PublishError(f"Story durumu belirsiz: {remote or 'bilinmiyor'}. Yeni story açılmadı.")
    if fmt == "reel":
        video = folder / "reel.mp4"
        if not video.exists():
            rendered = render_package(root, topic, brand, settings, fmt, template, folder, theme)
            video = Path(rendered["files"][0])
        container_id = client.create_story_video_session()
        slot.update({"story_container_id": container_id, "story_status": "uploading"})
        _save_ledger(root, ledger)
        client.upload_reel_bytes(container_id, video)
    else:
        from gem_ig.pack import pack_story

        image = pack_story(root, topic["id"])
        if image is None:
            total = 1 if fmt == "image" else 6
            image = render_story(topic, brand, folder / "story", theme, total)
        public_url = client.upload_unpublished_photo(image)
        container_id = client.create_story_image(public_url)
        slot.update({"story_container_id": container_id, "story_status": "container_ready"})
        _save_ledger(root, ledger)
    ready = client.wait_until_ready(container_id)
    slot["story_remote_status"] = ready
    _save_ledger(root, ledger)
    if ready == "PUBLISHED":
        slot["story_media_id"] = container_id
        slot["story_status"] = "published"
        _save_ledger(root, ledger)
        return str(container_id)
    if ready != "FINISHED":
        raise PublishError(f"Story hazır değil: {ready}. Yeni story açılmadı.")
    media_id = client.publish_container(container_id)
    slot["story_media_id"] = media_id
    slot["story_status"] = "published"
    slot.pop("story_detail", None)
    _save_ledger(root, ledger)
    return media_id


def _attach_story(root, ledger, client, slot, day, topic, brand, settings, fmt, template, result) -> dict:
    from gem_ig.publish import PublishError, story_pending

    if slot.get("story_media_id"):
        result["story_media_id"] = slot["story_media_id"]
        return result
    if topic is None or not story_pending(slot):
        return result
    try:
        result["story_media_id"] = _ensure_story(
            root, ledger, client, slot, day, topic, brand, settings, fmt, template
        )
    except PublishError as error:
        slot["story_status"] = "failed"
        slot["story_detail"] = str(error)[:700]
        _save_ledger(root, ledger)
        result["story_status"] = "failed"
    return result


def run_daily(root: Path, day: date | None, cli_publish: bool) -> dict:
    load_env(root)
    brand, schedule, settings, topics = load_bundle(root)
    today = local_today(schedule["timezone"], day)
    if not publish_allowed(settings, cli_publish, os.environ):
        return {
            "date": today.isoformat(),
            "status": "live_off",
            "message": "Canlı yayın kapalı. Konu harcanmadı, dosya üretilmedi.",
        }
    missing = [name for name in SECRET_NAMES if not os.environ.get(name)]
    if missing:
        stopped = _record_stop(root, today, "missing_secret", {"missing": missing})
        stopped["exit_code"] = 2
        return stopped
    fmt = format_for(schedule, today)
    if fmt is None:
        return _record_stop(root, today, "no_slot")

    from gem_ig.content import normalize
    from gem_ig.publish import GraphClient, PublishError, already_posted, next_action, quota_state

    client = GraphClient(
        token=os.environ["META_PAGE_ACCESS_TOKEN"],
        version=settings.get("graph_api_version", "v27.0"),
        page_id=os.environ["FACEBOOK_PAGE_ID"],
        ig_user_id=os.environ["IG_USER_ID"],
    )
    ledger = _ledger(root)
    slot = ledger.setdefault("slots", {}).setdefault(today.isoformat(), {})
    if slot.get("status") == "published":
        posted = {
            "date": today.isoformat(),
            "status": "already_published",
            "media_id": slot.get("media_id"),
            "topic_id": slot.get("topic_id"),
        }
        if slot.get("story_media_id"):
            posted["story_media_id"] = slot["story_media_id"]
            return posted
        known = next((item for item in topics if item["id"] == slot.get("topic_id")), None)
        return _attach_story(
            root, ledger, client, slot, today, known, brand, settings, fmt, slot.get("template"), posted
        )

    remote = None
    if slot.get("container_id"):
        try:
            remote = client.container_status(slot["container_id"])
        except PublishError as error:
            return _record_stop(root, today, "status_uncertain", {"detail": str(error)})
    action = next_action(slot, remote)
    if action == "stop_published":
        slot["status"] = "published"
        _save_ledger(root, ledger)
        known = next((item for item in topics if item["id"] == slot.get("topic_id")), None)
        return _attach_story(
            root,
            ledger,
            client,
            slot,
            today,
            known,
            brand,
            settings,
            fmt,
            slot.get("template"),
            {
                "date": today.isoformat(),
                "status": "already_published",
                "media_id": slot.get("media_id"),
                "topic_id": slot.get("topic_id"),
            },
        )
    if action == "stop_wait":
        return _record_stop(root, today, "container_processing", {"container_id": slot.get("container_id")})
    if action == "stop_uncertain":
        return _record_stop(root, today, "status_uncertain", {"container_id": slot.get("container_id")})
    if action == "stop_failed":
        return _record_stop(root, today, "container_failed", {"container_id": slot.get("container_id")})

    try:
        limit_payload = client.publishing_limit()
    except PublishError as error:
        return _record_stop(root, today, "quota_unknown", {"detail": str(error)})
    state = quota_state(limit_payload)
    if state == "unknown":
        return _record_stop(root, today, "quota_unknown")
    if state == "exhausted":
        return _record_stop(root, today, "quota_exhausted")

    history = _history(root)
    topic = None
    if slot.get("topic_id"):
        topic = next((item for item in topics if item["id"] == slot["topic_id"]), None)
    if action in {"create", "retry_once"}:
        try:
            captions = client.recent_captions()
        except PublishError as error:
            return _record_stop(root, today, "status_uncertain", {"detail": str(error)})
        if topic is None:
            from gem_ig.pack import next_pack_topic

            topic = next_pack_topic(
                root, topics, history, today, int(settings["lookback_days"])
            ) or choose_topic(
                topics,
                history,
                today,
                schedule["pillars"],
                int(settings["lookback_days"]),
                settings.get("language", "tr"),
            )
        if topic is None:
            return _record_stop(root, today, "no_fresh_topic")
        if already_posted(captions, topic["hook"], normalize):
            slot.update({"status": "published", "topic_id": topic["id"], "reason": "found_on_account"})
            _save_ledger(root, ledger)
            _remember(root, today, topic, fmt, slot.get("template"), slot.get("media_id"))
            return _attach_story(
                root,
                ledger,
                client,
                slot,
                today,
                topic,
                brand,
                settings,
                fmt,
                slot.get("template"),
                {"date": today.isoformat(), "status": "already_published", "topic_id": topic["id"]},
            )
    if topic is None:
        return _record_stop(root, today, "status_uncertain", {"detail": "Konu kaydı bulunamadı."})

    if action == "publish_existing":
        try:
            container_id = slot["container_id"]
            ready = client.wait_until_ready(container_id)
            slot["remote_status"] = ready
            _save_ledger(root, ledger)
            if ready == "PUBLISHED":
                slot["status"] = "published"
                _save_ledger(root, ledger)
                _remember(root, today, topic, fmt, slot.get("template"), slot.get("media_id"))
                return _attach_story(
                    root,
                    ledger,
                    client,
                    slot,
                    today,
                    topic,
                    brand,
                    settings,
                    fmt,
                    slot.get("template"),
                    {"date": today.isoformat(), "status": "already_published", "topic_id": topic["id"]},
                )
            if ready != "FINISHED":
                return _record_stop(
                    root,
                    today,
                    "container_processing",
                    {"container_id": container_id, "remote_status": ready},
                )
            media_id = client.publish_container(container_id)
        except PublishError as error:
            return _record_stop(
                root,
                today,
                "publish_failed",
                {"detail": str(error), "container_id": slot.get("container_id"), "topic_id": topic["id"]},
            )
        slot.pop("reason", None)
        slot.pop("detail", None)
        slot.update({"status": "published", "media_id": media_id})
        _save_ledger(root, ledger)
        _remember(root, today, topic, fmt, slot.get("template"), media_id)
        return _attach_story(
            root,
            ledger,
            client,
            slot,
            today,
            topic,
            brand,
            settings,
            fmt,
            slot.get("template"),
            {"date": today.isoformat(), "status": "published", "media_id": media_id, "topic_id": topic["id"]},
        )

    from gem_ig.pack import pack_slides

    if pack_slides(root, topic["id"]):
        fmt = "carousel"
    template = slot.get("template") or (reel_template(history) if fmt == "reel" else None)
    folder = root / "output" / "live" / today.isoformat()
    theme = visual_theme(today)
    rendered = render_package(root, topic, brand, settings, fmt, template, folder, theme)
    caption = (folder / "caption.txt").read_text(encoding="utf-8").strip()
    slot.update(
        {
            "topic_id": topic["id"],
            "hook": topic["hook"],
            "pillar": topic["pillar"],
            "format": fmt,
            "template": template,
            "theme": theme,
            "status": "rendered",
            "updated_at": datetime.now(ZoneInfo("UTC")).isoformat(),
        }
    )
    if action == "retry_once":
        slot["retried"] = True
        slot.pop("container_id", None)
    _save_ledger(root, ledger)

    try:
        if fmt == "reel":
            container_id = client.create_reel_session(caption)
            slot.update({"container_id": container_id, "status": "container_ready"})
            _save_ledger(root, ledger)
            client.upload_reel_bytes(container_id, Path(rendered["files"][0]))
        elif fmt == "carousel":
            children = []
            for image in rendered["files"]:
                public_url = client.upload_unpublished_photo(Path(image))
                child_id = client.create_image_container(public_url, None, True)
                child_status = client.wait_until_ready(child_id, attempts=8, pause=3)
                if child_status != "FINISHED":
                    raise PublishError(f"Slayt hazır değil: {child_status}")
                children.append(child_id)
            container_id = client.create_carousel(children, caption)
            slot.update({"container_id": container_id, "children": children, "status": "container_ready"})
            _save_ledger(root, ledger)
        else:
            public_url = client.upload_unpublished_photo(Path(rendered["files"][0]))
            container_id = client.create_image_container(public_url, caption, False)
            slot.update({"container_id": container_id, "status": "container_ready"})
            _save_ledger(root, ledger)
        ready = client.wait_until_ready(container_id)
        slot["remote_status"] = ready
        _save_ledger(root, ledger)
        if ready == "PUBLISHED":
            slot["status"] = "published"
            _save_ledger(root, ledger)
            _remember(root, today, topic, fmt, template, slot.get("media_id"))
            return _attach_story(
                root,
                ledger,
                client,
                slot,
                today,
                topic,
                brand,
                settings,
                fmt,
                template,
                {"date": today.isoformat(), "status": "already_published", "topic_id": topic["id"]},
            )
        if ready != "FINISHED":
            raise PublishError(f"Yayın durumu hazır değil: {ready}. Yeni gönderi açılmadı.")
        media_id = client.publish_container(container_id)
    except PublishError as error:
        return _record_stop(
            root,
            today,
            "publish_failed",
            {"detail": str(error), "container_id": slot.get("container_id"), "topic_id": topic["id"]},
        )

    slot.pop("reason", None)
    slot.pop("detail", None)
    slot.update({"status": "published", "media_id": media_id})
    _save_ledger(root, ledger)
    _remember(root, today, topic, fmt, template, media_id)
    return _attach_story(
        root,
        ledger,
        client,
        slot,
        today,
        topic,
        brand,
        settings,
        fmt,
        template,
        {"date": today.isoformat(), "status": "published", "media_id": media_id, "topic_id": topic["id"]},
    )


def doctor(root: Path = ROOT) -> dict:
    import shutil

    from gem_ig.content import suggested_cron
    from gem_ig.render import find_chrome

    load_env(root)
    brand, schedule, settings, topics = load_bundle(root)
    checks = {
        "ffmpeg": shutil.which("ffmpeg"),
        "ffprobe": shutil.which("ffprobe"),
        "chrome": None,
        "logo": (root / brand["logo"]).exists(),
        "fonts": all(
            (root / "assets" / "fonts" / name).exists()
            for name in ("Livvic-Bold.ttf", "Livvic-Regular.ttf", "NunitoSans.ttf")
        ),
        "topics": len(topics),
        "publish_enabled": settings.get("publish_enabled") is True,
        "publish_env": os.environ.get("PUBLISH") == "true",
        "secrets": {name: bool(os.environ.get(name)) for name in SECRET_NAMES},
        "suggested_cron": suggested_cron(schedule["post_time"], schedule["timezone"]),
    }
    try:
        checks["chrome"] = find_chrome()
    except RuntimeError as error:
        checks["chrome_error"] = str(error)
    return checks


def print_result(payload: dict) -> None:
    print(json.dumps(payload, ensure_ascii=False, indent=2))
