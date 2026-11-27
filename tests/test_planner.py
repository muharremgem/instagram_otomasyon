import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from gem_ig.pack import next_pack_topic, pack_slides, pack_story
from gem_ig.render import THEMES, visual_theme
from gem_ig.content import (
    choose_topic,
    format_for,
    load_topics,
    normalize,
    publish_allowed,
    suggested_cron,
)
from gem_ig.paths import ROOT
from gem_ig.publish import already_posted, next_action, quota_state, story_pending
from gem_ig.store import load_json


class PlannerTests(unittest.TestCase):
    def setUp(self):
        self.topics = load_topics(ROOT / "content" / "topics.json")
        self.schedule = load_json(ROOT / "config" / "schedule.json", {})
        self.pillars = self.schedule["pillars"]

    def test_story_follows_the_feed_post(self):
        self.assertFalse(story_pending({}))
        self.assertFalse(story_pending({"status": "rendered"}))
        self.assertTrue(story_pending({"status": "published"}))
        self.assertFalse(story_pending({"status": "published", "story_media_id": "1"}))

    def test_visual_themes_cover_four_days(self):
        start = date(2026, 11, 27)
        seen = [visual_theme(start + timedelta(days=offset)) for offset in range(4)]
        self.assertEqual(set(seen), set(THEMES))
        self.assertEqual(visual_theme(start), seen[0])

    def test_week_is_posts_and_carousels(self):
        counts = {}
        for name, fmt in self.schedule["formats_by_weekday"].items():
            counts[fmt] = counts.get(fmt, 0) + 1
        self.assertEqual(counts, {"carousel": 4, "image": 3})
        self.assertNotIn("reel", counts)
        thursday = date(2026, 11, 26)
        self.assertEqual(thursday.strftime("%A"), "Thursday")
        self.assertEqual(format_for(self.schedule, thursday), "carousel")
        friday = date(2026, 11, 27)
        self.assertEqual(format_for(self.schedule, friday), "carousel")

    def test_campaign_keeps_day_order_and_skips_recent_topics(self):
        today = date(2026, 11, 28)
        first = next_pack_topic(ROOT, self.topics, [], today, 30)
        self.assertEqual(first["id"], "ads-form-boslugu")
        self.assertEqual(len(pack_slides(ROOT, first["id"])), 6)
        self.assertTrue(pack_story(ROOT, first["id"]).exists())
        history = [
            {
                "date": today.isoformat(),
                "topic_id": "ads-form-boslugu",
                "hook": first["hook"],
                "pillar": "ads",
            }
        ]
        nxt = next_pack_topic(ROOT, self.topics, history, today, 30)
        self.assertEqual(nxt["id"], "seo-niyet")

    def test_topics_cover_a_month_without_repeat(self):
        self.assertGreaterEqual(len(self.topics), 31)
        ids = [topic["id"] for topic in self.topics]
        hooks = [normalize(topic["hook"]) for topic in self.topics]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(len(hooks), len(set(hooks)))

    def test_same_topic_is_blocked_for_30_days_even_with_another_title(self):
        today = date(2026, 11, 26)
        first = self.topics[0]
        history = [
            {
                "date": today.isoformat(),
                "topic_id": first["id"],
                "hook": "bambaşka bir başlık",
                "pillar": first["pillar"],
            }
        ]
        chosen = choose_topic(self.topics, history, today, self.pillars, 30, "tr")
        self.assertNotEqual(chosen["id"], first["id"])
        self.assertNotEqual(normalize(chosen["hook"]), normalize(first["hook"]))

    def test_same_hook_blocks_a_different_id(self):
        today = date(2026, 11, 26)
        sample = dict(self.topics[1])
        history = [
            {
                "date": (today - timedelta(days=2)).isoformat(),
                "topic_id": "baska-kayit",
                "hook": sample["hook"],
                "pillar": "seo",
            }
        ]
        chosen = choose_topic(self.topics, history, today, self.pillars, 30, "tr")
        self.assertNotEqual(normalize(chosen["hook"]), normalize(sample["hook"]))

    def test_topic_returns_after_lookback(self):
        today = date(2026, 11, 26)
        only = [self.topics[0]]
        history = [
            {
                "date": (today - timedelta(days=31)).isoformat(),
                "topic_id": only[0]["id"],
                "hook": only[0]["hook"],
                "pillar": only[0]["pillar"],
            }
        ]
        chosen = choose_topic(only, history, today, ["ads"], 30, "tr")
        self.assertEqual(chosen["id"], only[0]["id"])

    def test_pillar_with_more_posts_waits(self):
        today = date(2026, 11, 26)
        history = [
            {
                "date": (today - timedelta(days=index)).isoformat(),
                "topic_id": f"eski-{index}",
                "hook": f"eski başlık {index}",
                "pillar": "seo",
            }
            for index in range(1, 5)
        ]
        chosen = choose_topic(self.topics, history, today, self.pillars, 30, "tr")
        self.assertNotEqual(chosen["pillar"], "seo")

    def test_publish_needs_three_switches(self):
        settings = {"publish_enabled": False}
        self.assertFalse(publish_allowed(settings, True, {"PUBLISH": "true"}))
        settings["publish_enabled"] = True
        self.assertFalse(publish_allowed(settings, True, {"PUBLISH": "false"}))
        self.assertFalse(publish_allowed(settings, False, {"PUBLISH": "true"}))
        self.assertTrue(publish_allowed(settings, True, {"PUBLISH": "true"}))

    def test_case_study_without_source_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "topics.json"
            path.write_text(
                '[{"id":"x","lang":"tr","pillar":"seo","hook":"a","idea":"b",'
                '"points":[{"title":"t","text":"u"},{"title":"t2","text":"u2"},'
                '{"title":"t3","text":"u3"},{"title":"t4","text":"u4"}],'
                '"case_study":true}]',
                encoding="utf-8",
            )
            with self.assertRaises(ValueError):
                load_topics(path)

    def test_cron_matches_istanbul_1030(self):
        self.assertEqual(suggested_cron("10:30", "Europe/Istanbul"), "30 7 * * *")


class PublishGuardTests(unittest.TestCase):
    def test_quota_states(self):
        self.assertEqual(
            quota_state({"data": [{"quota_usage": 100, "config": {"quota_total": 100}}]}),
            "exhausted",
        )
        self.assertEqual(
            quota_state({"data": [{"quota_usage": 1, "config": {"quota_total": 100}}]}),
            "ok",
        )
        self.assertEqual(quota_state({"data": [{"quota_usage": 1}]}), "unknown")

    def test_existing_caption_blocks_a_second_post(self):
        hook = "Google Ads tıklama alıyor ama form neden gelmiyor?"
        captions = ["Giriş\n\n" + hook + "\n\nhttps://muharremgem.com/"]
        self.assertTrue(already_posted(captions, hook, normalize))
        self.assertFalse(already_posted(["başka bir gönderi"], hook, normalize))

    def test_uncertain_container_is_not_recreated(self):
        slot = {"container_id": "123", "status": "container_ready"}
        self.assertEqual(next_action(slot, None), "stop_uncertain")
        self.assertEqual(next_action(slot, "IN_PROGRESS"), "stop_wait")
        self.assertEqual(next_action(slot, "FINISHED"), "publish_existing")
        self.assertEqual(next_action(slot, "PUBLISHED"), "stop_published")
        self.assertEqual(next_action({"container_id": "1"}, "ERROR"), "retry_once")
        self.assertEqual(next_action({"container_id": "1", "retried": True}, "ERROR"), "stop_failed")
        self.assertEqual(next_action({}, None), "create")


if __name__ == "__main__":
    unittest.main()
