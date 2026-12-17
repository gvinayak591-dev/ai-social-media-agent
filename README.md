# AI Social Media Agent

**Author:** Vinayak Gautam

An agent that writes social posts on a schedule, asks a human on Slack to approve them, then posts them.

## Run (2 minutes, no keys needed)
    # needs Python 3.10+
    pip install -r requirements.txt
    cp .env.example .env
    python main.py run "LangGraph agents"      # approve in the terminal, DRY_RUN=true

## Run for real
1. Fill `.env` (Anthropic key, Slack tokens, LinkedIn client id/secret). Set DRY_RUN=false.
2. `python main.py serve`
3. Open http://localhost:8000/login once to connect LinkedIn.
4. Every CRON tick, a draft appears in Slack with Approve / Revise / Reject.

## Project layout (all code lives in `src/`, `main.py` stays in the root)
- main.py           CLI (`run`) and server (`serve`)
- src/graph.py      LangGraph workflow (generate -> human_approval -> post)
- src/runner.py     start a run / resume a paused run
- src/slack_app.py  Slack buttons
- src/oauth.py      "Login with LinkedIn" (OAuth 2.0)
- src/publisher.py  calls the LinkedIn API
- src/scheduler.py  cron job

# Interview cheat sheet

**One-liner:** "I built an autonomous agent that writes social media posts on a schedule, but a human approves each one on Slack before it goes live."

**How it works (4 steps):**
1. Cron wakes the agent up (APScheduler).
2. LangGraph runs: *generate* a draft with an LLM.
3. Graph *pauses* and sends the draft to Slack. Human clicks Approve, Revise, or Reject.
4. Approve -> post to LinkedIn. Revise -> back to step 2 with feedback. Reject -> stop.

**Key terms in simple words**
- **Agentic workflow:** the AI follows steps and decisions (a graph), not just one prompt.
- **LangGraph:** a library to draw those steps as nodes and arrows, with shared state.
- **Human-in-the-loop (HITL):** the agent stops and waits for a person before doing something risky. Here: `interrupt()`.
- **Checkpointer (SQLite):** saves the paused agent to a database, so it can wait hours or survive a restart, then continue exactly where it stopped.
- **OAuth:** the user logs in on LinkedIn and gives us a token to post for them. We never see their password.
- **Slack integration:** buttons in Slack call `resume()` to wake the paused agent.
- **Cron automation:** a timer that starts the agent daily.

**Likely questions**
- *Why human approval?* LLMs can write wrong or off-brand content. A public post can't be undone, so a person checks first.
- *How does the pause work?* `interrupt()` stops the graph and saves state with a thread_id. `Command(resume=...)` continues it.
- *Why not just a script?* Needs pause/resume, loops (revise), and state. A graph handles that cleanly.
- *How is it secure?* OAuth (no passwords), a random `state` value against forged callbacks, secrets in `.env`, DRY_RUN mode for safe testing.
- *How would you scale it?* Swap SQLite for Postgres, add a queue, support more platforms, store the approved posts to learn style.
- *What would you improve?* Token refresh, image posts, analytics, a style-memory of past approved posts.
