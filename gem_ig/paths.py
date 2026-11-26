from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

WEEKDAYS = (
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
    "saturday",
    "sunday",
)

PILLAR_LABELS = {
    "seo": "SEO",
    "geo": "GEO",
    "ads": "Reklam",
    "brand": "Marka",
    "web": "Web",
    "software": "Yazılım",
}

SECRET_NAMES = (
    "META_PAGE_ACCESS_TOKEN",
    "IG_USER_ID",
    "FACEBOOK_PAGE_ID",
)
