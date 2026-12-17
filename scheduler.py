"""Cron: every schedule tick, generate a new draft and ask on Slack."""
import os, itertools
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from .runner import start_run

_topics = itertools.cycle(os.getenv("TOPICS", "AI agents").split("|"))


def job(notify):
    try:   # FIX: one failed tick (LLM/Slack error) is now logged, not lost silently
        thread_id, draft = start_run(next(_topics))
        notify(thread_id, draft)
    except Exception as e:
        print(f"[scheduler] job failed: {e}")


def start(notify):
    s = BackgroundScheduler()
    s.add_job(job, CronTrigger.from_crontab(os.getenv("CRON", "0 9 * * *")), args=[notify])
    s.start()
    return s
