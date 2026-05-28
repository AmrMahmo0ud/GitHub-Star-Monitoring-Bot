import os
import time
import json
import logging
import schedule
import requests
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()
logging.basicConfig(level=logging.INFO, format="%(asctime)s  %(message)s")
log = logging.getLogger(__name__)

# ── Config ─────────────────────────────────────────────────────────────────────

GITHUB_TOKEN   = os.getenv("GITHUB_TOKEN")
GITHUB_USER    = os.getenv("GITHUB_USERNAME")
GITHUB_REPO    = os.getenv("GITHUB_REPO")
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
CHAT_ID        = os.getenv("TELEGRAM_CHAT_ID")

# File to remember last known state between runs
STATE_FILE = Path("state.json")


# ── Block 1: State (remember last known stars) ─────────────────────────────────

def load_state() -> dict:
    """
    Loads the last known state from a file.
    This remembers how many stars we had last time so we can detect new ones.
    """
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text())
    return {"star_count": 0, "known_stargazers": []}


def save_state(state: dict) -> None:
    """Saves current state to file so it persists between runs."""
    STATE_FILE.write_text(json.dumps(state, indent=2))


# ── Block 2: GitHub API ────────────────────────────────────────────────────────

def get_repo_info() -> dict:
    """
    Fetches basic repo info from GitHub API.
    Returns star count, fork count, and other details.
    """
    url     = f"https://api.github.com/repos/{GITHUB_USER}/{GITHUB_REPO}"
    headers = {"Authorization": f"token {GITHUB_TOKEN}"}

    response = requests.get(url, headers=headers, timeout=10)
    response.raise_for_status()
    return response.json()


def get_latest_stargazers(count: int = 10) -> list[dict]:
    """
    Fetches the most recent people who starred the repo.
    Returns list of {username, avatar, profile_url, starred_at}
    """
    url     = f"https://api.github.com/repos/{GITHUB_USER}/{GITHUB_REPO}/stargazers"
    headers = {
        "Authorization": f"token {GITHUB_TOKEN}",
        # This header gives us the starred_at timestamp
        "Accept": "application/vnd.github.star+json"
    }
    params = {"per_page": count}

    response = requests.get(url, headers=headers, params=params, timeout=10)
    response.raise_for_status()

    stargazers = []
    for item in response.json():
        user = item.get("user", item)  # format differs based on Accept header
        stargazers.append({
            "username"   : user.get("login", "unknown"),
            "profile_url": user.get("html_url", ""),
            "starred_at" : item.get("starred_at", ""),
        })
    return stargazers


# ── Block 3: Telegram API ──────────────────────────────────────────────────────

def send_telegram(message: str) -> None:
    """
    Sends a message to your Telegram chat.
    Uses Markdown formatting for nice bold/links.
    """
    url  = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    data = {
        "chat_id"    : CHAT_ID,
        "text"       : message,
        "parse_mode" : "Markdown",
        "disable_web_page_preview": True,
    }

    response = requests.post(url, data=data, timeout=10)
    if response.ok:
        log.info("Telegram message sent!")
    else:
        log.warning(f"Telegram failed: {response.text}")


# ── Block 4: Check for new stars ───────────────────────────────────────────────

def check_for_new_stars() -> None:
    """
    Main check function — runs every minute.
    1. Fetches current star count from GitHub
    2. Compares with last known count
    3. If new stars found — sends Telegram notification
    4. Updates saved state
    """
    try:
        log.info(f"Checking {GITHUB_USER}/{GITHUB_REPO}...")

        # Get current repo info
        repo  = get_repo_info()
        stars = repo["stargazers_count"]
        forks = repo["forks_count"]

        # Load what we knew before
        state      = load_state()
        last_stars = state.get("star_count", 0)

        log.info(f"Stars: {stars} (was {last_stars})")

        if stars > last_stars:
            new_stars = stars - last_stars
            log.info(f"New stars detected: {new_stars}")

            # Get who starred recently
            stargazers = get_latest_stargazers(count=new_stars + 5)

            # Find new stargazers not in our known list
            known = set(state.get("known_stargazers", []))
            new_users = [
                s for s in stargazers
                if s["username"] not in known
            ][:new_stars]

            # Send one notification per new star
            for user in new_users:
                message = (
                    f"⭐ *New Star on {GITHUB_REPO}!*\n\n"
                    f"👤 [{user['username']}]({user['profile_url']}) just starred your repo!\n\n"
                    f"📊 Total stars: *{stars}* | Forks: *{forks}*\n"
                    f"🔗 [View Repo](https://github.com/{GITHUB_USER}/{GITHUB_REPO})"
                )
                send_telegram(message)
                time.sleep(0.5)

            # If we couldn't identify who, send a general notification
            if not new_users:
                message = (
                    f"⭐ *{new_stars} New Star(s) on {GITHUB_REPO}!*\n\n"
                    f"📊 Total stars: *{stars}* | Forks: *{forks}*\n"
                    f"🔗 [View Repo](https://github.com/{GITHUB_USER}/{GITHUB_REPO})"
                )
                send_telegram(message)

            # Update state
            state["star_count"]       = stars
            state["known_stargazers"] = [s["username"] for s in stargazers]
            save_state(state)

        elif stars < last_stars:
            # Someone unstarred
            removed = last_stars - stars
            log.info(f"{removed} star(s) removed")

            message = (
                f"💔 *{removed} Star(s) Removed from {GITHUB_REPO}*\n\n"
                f"📊 Total stars: *{stars}* | Forks: *{forks}*"
            )
            send_telegram(message)

            state["star_count"] = stars
            save_state(state)

        else:
            log.info("No changes")

    except requests.RequestException as e:
        log.error(f"API error: {e}")
    except Exception as e:
        log.error(f"Unexpected error: {e}")


# ── Block 5: Send startup message ─────────────────────────────────────────────

def send_startup_message() -> None:
    """Sends a message when the bot first starts."""
    try:
        repo  = get_repo_info()
        stars = repo["stargazers_count"]
        forks = repo["forks_count"]

        state               = load_state()
        state["star_count"] = stars
        save_state(state)

        message = (
            f"🤖 *GitHub Star Bot Started!*\n\n"
            f"📦 Watching: *{GITHUB_USER}/{GITHUB_REPO}*\n"
            f"⭐ Current stars: *{stars}*\n"
            f"🍴 Forks: *{forks}*\n\n"
            f"I'll notify you every time someone stars your repo!"
        )
        send_telegram(message)
        log.info(f"Bot started — watching {GITHUB_USER}/{GITHUB_REPO} ({stars} stars)")

    except Exception as e:
        log.error(f"Startup failed: {e}")


# ── Main ───────────────────────────────────────────────────────────────────────

def main():
    log.info("=== GitHub Star Bot starting ===")

    # Send startup message
    send_startup_message()

    # Check every 60 seconds
    schedule.every(60).seconds.do(check_for_new_stars)

    log.info("Watching for new stars every 60 seconds... (Ctrl+C to stop)")

    while True:
        schedule.run_pending()
        time.sleep(1)


if __name__ == "__main__":
    main()