⭐ GitHub Star Telegram Bot
A Python automation bot that watches your GitHub repository and instantly notifies you on Telegram whenever someone stars or unstars it.

How It Works
Every 60 seconds → Check GitHub star count → New star detected → Send Telegram message

Polls the GitHub API every 60 seconds
Compares current star count with last known count
If a new star is found — sends a Telegram notification with the user's profile
If a star is removed — sends a notification
Saves state between runs so no duplicates


Demo
When the bot starts:
🤖 GitHub Star Bot Started!
📦 Watching: yourname/yourrepo
⭐ Current stars: 42
🍴 Forks: 7
I'll notify you every time someone stars your repo!
When someone stars your repo:
⭐ New Star on yourrepo!
👤 john_doe just starred your repo!
📊 Total stars: 43 | Forks: 7
🔗 View Repo
When someone unstars:
💔 1 Star Removed from yourrepo
📊 Total stars: 42 | Forks: 7

Setup
1. Clone the repo
git clone https://github.com/AmrMahmo0ud/GitHub-Star-Monitoring-Bot
cd github-star-bot
2. Install dependencies
pip install uv
uv sync
3. Get your credentials
GitHub Token:

Go to github.com/settings/tokens
Click "Generate new token (classic)"
Select only the public_repo scope
Copy the token

Telegram Bot Token:

Open Telegram and search for @BotFather
Send /newbot and follow the steps
Copy the token it gives you

Telegram Chat ID:

Search @userinfobot on Telegram
Send it any message → it replies with your chat ID
Search for your bot on Telegram and click START
Send any message to the bot

Copy the Chat ID it prints

4. Create your .env file
GITHUB_TOKEN=ghp_xxxxxxxxxxxxxxxx
GITHUB_USERNAME=your_github_username
GITHUB_REPO=your_repo_name
TELEGRAM_TOKEN=123456789:AAxxxxxxxxxxxxxxxxxxxxxxxx
TELEGRAM_CHAT_ID=123456789
5. Run the bot
uv run main.py



Requirements

Python 3.11+
A GitHub account
A Telegram account


Configuration
You can watch any public GitHub repo — not just your own. Just change these two lines in .env:
GITHUB_USERNAME=any_github_user
GITHUB_REPO=any_public_repo
To change the check interval, edit this line in main.py:
pythonschedule.every(60).seconds.do(check_for_new_stars)  # change 60 to any number

Notes

The bot saves state in state.json — do not delete this file or it will re-notify you for existing stars
GitHub API allows 5000 requests/hour with a token — checking every 60 seconds uses only 60/hour
The bot must be running continuously to work — you can deploy it on a server or leave your PC on