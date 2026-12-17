import os, sys, threading
from dotenv import load_dotenv
load_dotenv()
from src.runner import start_run, resume, AlreadyFinished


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
        try:
            s, waiting = resume(tid, "revise", input("Feedback: "))
        except AlreadyFinished:
            print("Run already finished."); return
        if not waiting:   # FIX: revision limit reached, graph ended
            print("Revision limit reached. Nothing posted."); return
        draft = s["draft"]


def serve():
    import uvicorn
    from src import scheduler, slack_app, oauth
    from slack_bolt.adapter.socket_mode import SocketModeHandler
    if not os.getenv("SLACK_APP_TOKEN") or not os.getenv("SLACK_BOT_TOKEN"):
        sys.exit("Set SLACK_BOT_TOKEN and SLACK_APP_TOKEN in .env first.")
    threading.Thread(target=lambda: uvicorn.run(oauth.app, port=8000), daemon=True).start()
    scheduler.start(slack_app.send_for_approval)
    print("Running. Login at http://localhost:8000/login")
    SocketModeHandler(slack_app.app, os.getenv("SLACK_APP_TOKEN")).start()


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "serve":
        serve()
    else:
        cli(" ".join(sys.argv[2:]) or "AI agents in production")
