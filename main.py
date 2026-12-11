import sys, threading, time
from dotenv import load_dotenv
load_dotenv()
from src.runner import start_run, resume


def cli(topic):
    """Test without Slack: approve in the terminal."""
    tid, draft = start_run(topic)
    while True:
        print(f"\n--- DRAFT ---\n{draft}\n")
        a = input("[a]pprove / [r]evise / [x]reject: ").strip().lower()
        if a == "a":
            s, _ = resume(tid, "approve"); print("Done:", s.get("post_id")); return
        if a == "x":
            resume(tid, "reject"); print("Rejected."); return
        s, _ = resume(tid, "revise", input("Feedback: ")); draft = s["draft"]


def serve():
    import uvicorn
    from src import scheduler, slack_app, oauth
    from slack_bolt.adapter.socket_mode import SocketModeHandler
    import os
    threading.Thread(target=lambda: uvicorn.run(oauth.app, port=8000), daemon=True).start()
    scheduler.start(slack_app.send_for_approval)
    print("Running. Login at http://localhost:8000/login")
    SocketModeHandler(slack_app.app, os.getenv("SLACK_APP_TOKEN")).start()


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "serve":
        serve()
    else:
        cli(" ".join(sys.argv[2:]) or "AI agents in production")
