"""Posts to LinkedIn using the OAuth token saved by oauth.py."""
import json, os
import httpx

TOKEN_FILE = "tokens.json"


def save_token(data: dict):
    with open(TOKEN_FILE, "w") as f:
        json.dump(data, f)


def load_token() -> str | None:
    if not os.path.exists(TOKEN_FILE):
        return None
    with open(TOKEN_FILE) as f:
        return json.load(f).get("access_token")


def publish(text: str) -> str:
    if os.getenv("DRY_RUN", "true").lower() == "true":
        print(f"[DRY RUN] would post:\n{text}")
        return "dry-run"
    token = load_token()
    if not token:
        raise RuntimeError("Not logged in. Open http://localhost:8000/login first.")
    h = {"Authorization": f"Bearer {token}", "X-Restli-Protocol-Version": "2.0.0"}
    r = httpx.get("https://api.linkedin.com/v2/userinfo", headers=h, timeout=30)
    if r.status_code == 401:   # FIX: was an unhelpful KeyError: 'sub'
        raise RuntimeError("LinkedIn token expired/invalid. Open http://localhost:8000/login again.")
    r.raise_for_status()
    me = r.json()["sub"]
    body = {
        "author": f"urn:li:person:{me}",
        "lifecycleState": "PUBLISHED",
        "specificContent": {"com.linkedin.ugc.ShareContent": {
            "shareCommentary": {"text": text}, "shareMediaCategory": "NONE"}},
        "visibility": {"com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"},
    }
    r = httpx.post("https://api.linkedin.com/v2/ugcPosts", headers=h, json=body, timeout=30)
    r.raise_for_status()
    return r.headers.get("x-restli-id", "posted")
