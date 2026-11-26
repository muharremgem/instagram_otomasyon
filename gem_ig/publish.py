import json
import mimetypes
import time
import uuid
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path


class PublishError(RuntimeError):
    pass


def quota_state(payload: dict) -> str:
    data = payload.get("data", payload) if isinstance(payload, dict) else None
    if isinstance(data, list):
        data = data[0] if data else {}
    if not isinstance(data, dict):
        return "unknown"
    usage = data.get("quota_usage")
    config = data.get("config") or {}
    total = config.get("quota_total")
    if usage is None or total is None:
        return "unknown"
    if usage >= total:
        return "exhausted"
    return "ok"


def already_posted(captions: list[str], hook: str, normalize) -> bool:
    key = normalize(hook)
    if not key:
        return False
    return any(key in normalize(caption or "") for caption in captions)


def story_pending(slot: dict) -> bool:
    return slot.get("status") == "published" and not slot.get("story_media_id")


def next_action(slot: dict, remote_status: str | None) -> str:
    status = (remote_status or "").upper()
    if slot.get("status") == "published" or status == "PUBLISHED":
        return "stop_published"
    if status == "IN_PROGRESS":
        return "stop_wait"
    if status == "FINISHED" and slot.get("container_id"):
        return "publish_existing"
    if status in {"ERROR", "EXPIRED"}:
        return "stop_failed" if slot.get("retried") else "retry_once"
    if slot.get("container_id"):
        return "stop_uncertain"
    return "create"


def redact(text: str, secrets: list[str]) -> str:
    cleaned = text
    for secret in secrets:
        if secret:
            cleaned = cleaned.replace(secret, "***")
    return cleaned


class GraphClient:
    def __init__(self, token: str, version: str, page_id: str, ig_user_id: str):
        self.token = token
        self.version = version
        self.page_id = page_id
        self.ig_user_id = ig_user_id
        self._page_token: str | None = None

    def _secrets(self) -> list[str]:
        return [item for item in (self.token, self._page_token) if item]

    def _url(self, path: str) -> str:
        return f"https://graph.facebook.com/{self.version}/{path.lstrip('/')}"

    def request(
        self,
        method: str,
        url: str,
        payload: dict | None = None,
        timeout: int = 60,
        token: str | None = None,
    ) -> dict:
        data = None
        headers = {"Authorization": f"Bearer {token or self.token}"}
        if payload is not None:
            data = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"
        request = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                raw = response.read().decode("utf-8")
        except urllib.error.HTTPError as error:
            body = error.read().decode("utf-8", errors="replace")
            raise PublishError(redact(f"Meta {error.code}: {body[:900]}", self._secrets())) from None
        except urllib.error.URLError as error:
            raise PublishError(redact(f"Meta bağlantısı kurulamadı: {error.reason}", self._secrets())) from None
        if not raw:
            return {}
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError as error:
            raise PublishError("Meta yanıtı okunamadı.") from error
        if isinstance(parsed, dict) and parsed.get("error"):
            raise PublishError(redact(json.dumps(parsed["error"], ensure_ascii=False)[:900], self._secrets()))
        return parsed

    def get(self, path: str, query: dict | None = None, token: str | None = None) -> dict:
        url = self._url(path)
        if query:
            url = f"{url}?{urllib.parse.urlencode(query)}"
        return self.request("GET", url, token=token)

    def page_token(self) -> str:
        if self._page_token:
            return self._page_token
        payload = self.get(self.page_id, {"fields": "access_token"})
        token = payload.get("access_token")
        if not token:
            raise PublishError("Sayfa adına işlem yapılamadı. Yayın durduruldu.")
        self._page_token = str(token)
        return self._page_token

    def post(self, path: str, payload: dict) -> dict:
        return self.request("POST", self._url(path), payload)

    def publishing_limit(self) -> dict:
        return self.get(
            f"{self.ig_user_id}/content_publishing_limit",
            {"fields": "config,quota_usage"},
        )

    def recent_captions(self) -> list[str]:
        payload = self.get(
            f"{self.ig_user_id}/media",
            {"fields": "caption,timestamp", "limit": "12"},
        )
        rows = payload.get("data") or []
        return [row.get("caption") or "" for row in rows]

    def container_status(self, container_id: str) -> str | None:
        payload = self.get(container_id, {"fields": "status_code"})
        return payload.get("status_code")

    def wait_until_ready(self, container_id: str, attempts: int = 18, pause: int = 8) -> str:
        last = "unknown"
        for _ in range(attempts):
            last = (self.container_status(container_id) or "unknown").upper()
            if last in {"FINISHED", "PUBLISHED", "ERROR", "EXPIRED"}:
                return last
            time.sleep(pause)
        return last

    def upload_unpublished_photo(self, image_path: Path) -> str:
        boundary = f"----GemAgency{uuid.uuid4().hex}"
        file_bytes = image_path.read_bytes()
        mime = mimetypes.guess_type(image_path.name)[0] or "image/jpeg"
        chunks = []

        def add_field(name: str, value: str) -> None:
            chunks.append(
                f"--{boundary}\r\nContent-Disposition: form-data; name=\"{name}\"\r\n\r\n{value}\r\n".encode()
            )

        add_field("published", "false")
        chunks.append(
            (
                f"--{boundary}\r\n"
                f"Content-Disposition: form-data; name=\"source\"; filename=\"{image_path.name}\"\r\n"
                f"Content-Type: {mime}\r\n\r\n"
            ).encode()
        )
        chunks.append(file_bytes)
        chunks.append(f"\r\n--{boundary}--\r\n".encode())
        body = b"".join(chunks)
        page_token = self.page_token()
        request = urllib.request.Request(
            self._url(f"{self.page_id}/photos"),
            data=body,
            headers={
                "Authorization": f"Bearer {page_token}",
                "Content-Type": f"multipart/form-data; boundary={boundary}",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as error:
            detail = error.read().decode("utf-8", errors="replace")
            raise PublishError(redact(f"Görsel yüklenemedi: {detail[:900]}", self._secrets())) from None
        photo_id = payload.get("id")
        if not photo_id:
            raise PublishError("Meta görsel kimliği döndürmedi.")
        info = self.get(str(photo_id), {"fields": "images"}, token=page_token)
        images = info.get("images") or []
        if not images:
            raise PublishError("Yüklenen görselin herkese açık adresi okunamadı. Yayın durduruldu.")
        best = max(images, key=lambda item: item.get("width") or 0)
        source = best.get("source")
        if not source:
            raise PublishError("Görsel adresi boş. Yayın durduruldu.")
        return source

    def create_image_container(self, image_url: str, caption: str | None, carousel_item: bool) -> str:
        payload = {"image_url": image_url}
        if carousel_item:
            payload["is_carousel_item"] = True
        elif caption:
            payload["caption"] = caption
        created = self.post(f"{self.ig_user_id}/media", payload)
        if not created.get("id"):
            raise PublishError("Görsel kapsayıcısı oluşmadı.")
        return str(created["id"])

    def create_carousel(self, children: list[str], caption: str) -> str:
        created = self.post(
            f"{self.ig_user_id}/media",
            {
                "media_type": "CAROUSEL",
                "children": ",".join(children),
                "caption": caption,
            },
        )
        if not created.get("id"):
            raise PublishError("Carousel kapsayıcısı oluşmadı.")
        return str(created["id"])

    def create_story_image(self, image_url: str) -> str:
        created = self.post(
            f"{self.ig_user_id}/media",
            {"media_type": "STORIES", "image_url": image_url},
        )
        if not created.get("id"):
            raise PublishError("Story görseli oluşmadı.")
        return str(created["id"])

    def create_story_video_session(self) -> str:
        created = self.post(
            f"{self.ig_user_id}/media",
            {"media_type": "STORIES", "upload_type": "resumable"},
        )
        if not created.get("id"):
            raise PublishError("Story videosu için oturum açılmadı.")
        return str(created["id"])

    def create_reel_session(self, caption: str) -> str:
        created = self.post(
            f"{self.ig_user_id}/media",
            {
                "media_type": "REELS",
                "upload_type": "resumable",
                "caption": caption,
                "share_to_feed": True,
            },
        )
        if not created.get("id"):
            raise PublishError("Reels yükleme oturumu açılmadı.")
        return str(created["id"])

    def upload_reel_bytes(self, container_id: str, video_path: Path) -> None:
        file_bytes = video_path.read_bytes()
        request = urllib.request.Request(
            f"https://rupload.facebook.com/ig-api-upload/{self.version}/{container_id}",
            data=file_bytes,
            headers={
                "Authorization": f"OAuth {self.token}",
                "offset": "0",
                "file_size": str(len(file_bytes)),
                "Content-Type": "application/octet-stream",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=300) as response:
                payload = json.loads(response.read().decode("utf-8") or "{}")
        except urllib.error.HTTPError as error:
            detail = error.read().decode("utf-8", errors="replace")
            raise PublishError(redact(f"Video yüklenemedi: {detail[:900]}", self._secrets())) from None
        if payload.get("success") is False or (payload.get("debug_info") and not payload.get("success")):
            raise PublishError(redact(json.dumps(payload, ensure_ascii=False)[:900], self._secrets()))

    def publish_container(self, container_id: str) -> str:
        published = self.post(
            f"{self.ig_user_id}/media_publish",
            {"creation_id": container_id},
        )
        media_id = published.get("id")
        if not media_id:
            raise PublishError("Yayın kimliği dönmedi. Durum kontrol edilmeden yeniden yayınlanmayacak.")
        return str(media_id)
