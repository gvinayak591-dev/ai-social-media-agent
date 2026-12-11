"""Posts to LinkedIn using the OAuth token saved by oauth.py."""
import json, os
import httpx

TOKEN_FILE = "tokens.json"


def save_token(data: dict):
    json.dump(data, open(TOKEN_FILE, "w"))


def load_token() -> str | None:
    if not os.path.exists(TOKEN_FILE):
        return None
    return json.load(open(TOKEN_FILE)).get("access_token")


def publish(text: str) -> str:
    if os.getenv("DRY_RUN", "true").lower() == "true":
        print(f"[DRY RUN] would post:\n{text}")
        return "dry-run"
    token = load_token()
    if not token:
        raise RuntimeError("Not logged in. Open http://localhost:8000/login first.")
    h = {"Authorization": f"Bearer {token}", "X-Restli-Protocol-Version": "2.0.0"}
    me = httpx.get("https://api.linkedin.com/v2/userinfo", headers=h).json()["sub"]
    body = {
        "author": f"urn:li:person:{me}",
        "lifecycleState": "PUBLISHED",
        "specificContent": {"com.linkedin.ugc.ShareContent": {
            "shareCommentary": {"text": text}, "shareMediaCategory": "NONE"}},
        "visibility": {"com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"},
    }
    r = httpx.post("https://api.linkedin.com/v2/ugcPosts", headers=h, json=body)
    r.raise_for_status()
    return r.headers.get("x-restli-id", "posted")
