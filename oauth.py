"""Tiny web server for the 'Login with LinkedIn' (OAuth 2.0) flow."""
import os, secrets
from urllib.parse import quote
import httpx
from fastapi import FastAPI, HTTPException
from fastapi.responses import RedirectResponse, HTMLResponse
from .publisher import save_token

app = FastAPI()
_states: set[str] = set()


@app.get("/login")
def login():
    state = secrets.token_urlsafe(16)
    _states.add(state)
    url = ("https://www.linkedin.com/oauth/v2/authorization?response_type=code"
           f"&client_id={os.getenv('LINKEDIN_CLIENT_ID')}"
           f"&redirect_uri={quote(os.getenv('REDIRECT_URI', ''), safe='')}"
           f"&state={state}&scope=openid%20profile%20w_member_social")
    return RedirectResponse(url)


@app.get("/callback")
def callback(code: str, state: str):
    if state not in _states:                      # blocks forged requests (CSRF)
        raise HTTPException(400, "bad state")
    _states.discard(state)
    r = httpx.post("https://www.linkedin.com/oauth/v2/accessToken", data={
        "grant_type": "authorization_code", "code": code,
        "redirect_uri": os.getenv("REDIRECT_URI"),
        "client_id": os.getenv("LINKEDIN_CLIENT_ID"),
        "client_secret": os.getenv("LINKEDIN_CLIENT_SECRET")}, timeout=30)
    r.raise_for_status()
    save_token(r.json())
    return HTMLResponse("Logged in. You can close this tab.")
