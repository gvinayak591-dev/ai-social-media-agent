"""Slack: sends the draft with Approve / Revise / Reject buttons."""
import os
from slack_bolt import App
from .runner import resume, AlreadyFinished

app = App(token=os.getenv("SLACK_BOT_TOKEN"))


def send_for_approval(thread_id: str, draft: str):
    app.client.chat_postMessage(
        channel=os.getenv("SLACK_CHANNEL"), text=f"New draft:\n{draft}",
        blocks=[
            {"type": "section", "text": {"type": "mrkdwn", "text": f"*Draft post:*\n{draft}"}},
            {"type": "actions", "elements": [
                {"type": "button", "text": {"type": "plain_text", "text": "Approve"},
                 "style": "primary", "action_id": "approve", "value": thread_id},
                {"type": "button", "text": {"type": "plain_text", "text": "Revise"},
                 "action_id": "revise", "value": thread_id},
                {"type": "button", "text": {"type": "plain_text", "text": "Reject"},
                 "style": "danger", "action_id": "reject", "value": thread_id}]}])


def _say(body, text):
    app.client.chat_postMessage(channel=body["channel"]["id"], text=text)


@app.action("approve")
def on_approve(ack, body):
    ack()
    try:
        s, _ = resume(body["actions"][0]["value"], "approve")
        _say(body, f"Posted (id: {s.get('post_id')})")
    except AlreadyFinished:
        _say(body, "This draft was already handled.")
    except Exception as e:        # e.g. LinkedIn token expired
        _say(body, f"Could not post: {e}")


@app.action("reject")
def on_reject(ack, body):
    ack()
    try:
        resume(body["actions"][0]["value"], "reject")
        _say(body, "Rejected. Nothing posted.")
    except AlreadyFinished:
        _say(body, "This draft was already handled.")


@app.action("revise")
def on_revise(ack, body, client):
    ack()
    client.views_open(trigger_id=body["trigger_id"], view={
        "type": "modal", "callback_id": "revise_modal",
        "private_metadata": f"{body['actions'][0]['value']}|{body['channel']['id']}",
        "title": {"type": "plain_text", "text": "Revise draft"},
        "submit": {"type": "plain_text", "text": "Send"},
        "blocks": [{"type": "input", "block_id": "fb", "label": {"type": "plain_text", "text": "What should change?"},
                    "element": {"type": "plain_text_input", "action_id": "t"}}]})


@app.view("revise_modal")
def on_revise_submit(ack, body, view):
    ack()
    thread_id, channel = view["private_metadata"].split("|")
    fb = view["state"]["values"]["fb"]["t"]["value"]
    try:
        state, waiting = resume(thread_id, "revise", fb)
    except AlreadyFinished:
        app.client.chat_postMessage(channel=channel, text="This draft was already handled.")
        return
    if waiting:
        send_for_approval(thread_id, state["draft"])   # new draft -> approval again
    else:  # FIX: hitting the revision limit used to fail silently
        app.client.chat_postMessage(channel=channel, text="Revision limit reached. Run stopped, nothing posted.")
