## 5. Step 4: Slack Bot Integration for Real-Time Billing Reports

By now, your LLM router is catching expensive API leaks and routing simple queries to budget-friendly models. But optimization means nothing if your firm's partners are blind to the numbers. Tax firm tech leads do not have time to log into a separate dashboard every morning to check token consumption. They live in Slack.

In this chapter, you will build and deploy a Slack Bot that pushes daily financial summaries straight to management channels and answers on-demand usage queries via slash commands. No fluff, no bloated middleware—just clean, direct automation.

---

### Step 5.1: Create Your Custom Slack App

First, we need a dedicated home for your bot within your firm’s Slack workspace.

1. Head over to [api.slack.com/apps](https://api.slack.com/apps) and click **Create New App**.
2. Select **From scratch**.
3. Name your app (e.g., `TaxLLM-CostOps`) and select your firm’s primary Slack workspace. Click **Create App**.

#### Configuring Bot Token Scopes
Your bot needs permission to post messages and read slash commands. Navigate to **OAuth & Permissions** in the left sidebar, scroll down to **Scopes**, and add the following **Bot Token Scopes**:
* `chat:write` (Allows the bot to post messages in channels)
* `commands` (Enables custom slash commands like `/llm-usage`)
* `im:write` (Optional: allows direct messaging to partners)

Scroll back to the top of the **OAuth & Permissions** page and click **Install to Workspace**. Authorize the permissions. Copy the **Bot User OAuth Token** (`xoxb-...`) and save it securely in your `.env` file as `SLACK_BOT_TOKEN`.

---

### Step 5.2: Build the Daily Financial Summary Automation

Let’s write the Python script that queries your cost-tracking database (or log file) and formats a clean, readable financial summary for management.

Create a file named `slack_reporter.py` and paste the following code:

```python
import os
import requests
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

SLACK_BOT_TOKEN = os.getenv("SLACK_BOT_TOKEN")
MANAGEMENT_CHANNEL = "#firm-ai-costs"

def fetch_daily_costs():
    # Replace this mock function with your actual database or router log query
    return {
        "total_spend": 42.50,
        "budget_limit": 100.00,
        "departments": {
            "Tax Prep": 24.10,
            "IRS Notice Research": 14.20,
            "Client Intake": 4.20
        },
        "top_model": "gpt-4o-mini"
    }

def send_daily_report():
    data = fetch_daily_costs()
    pct_used = (data["total_spend"] / data["budget_limit"]) * 100
    
    # Choose color based on budget threshold
    status_emoji = "🟢" if pct_used < 80 else "🚨"

    payload = {
        "channel": MANAGEMENT_CHANNEL,
        "text": f"{status_emoji} *Daily LLM Cost Summary — {datetime.now().strftime('%Y-%m-%d')}*",
        "blocks": [
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"{status_emoji} *Daily LLM Cost Summary — {datetime.now().strftime('%Y-%m-%d')}*"
                }
            },
            {
                "type": "section",
                "fields": [
                    {"type": "mrkdwn", "text": f"*Total Spend Today:*\n${data['total_spend']:.2f}"},
                    {"type": "mrkdwn", "text": f"*Monthly Budget Used:*\n{pct_used:.1f}%"}
                ]
            },
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": "*Department Breakdown:*\n• Tax Prep: $" + f"{data['departments']['Tax Prep']:.2f}\n• IRS Notice Research: $" + f"{data['departments']['IRS Notice Research']:.2f}\n• Client Intake: $" + f"{data['departments']['Client Intake']:.2f}"
                }
            },
            {
                "type": "context",
                "elements": [
                    {
                        "type": "mrkdwn",
                        "text": f"Most utilized model today: `{data['top_model']}` | Managed by EA Cost Router"
                    }
                ]
            }
        ]
    }

    headers = {
        "Authorization": f"Bearer {SLACK_BOT_TOKEN}",
        "Content-Type": "application/json"
    }

    response = requests.post("https://slack.com/api/chat.postMessage", json=payload, headers=headers)
    
    if not response.json().get("ok"):
        print(f"Failed to send Slack report: {response.json().get('error')}")
    else:
        print("Daily financial report successfully delivered to Slack.")

if __name__ == "__main__":
    send_daily_report()
```

#### Automating the Schedule
To run this automatically every weekday at 6:00 PM (after your firm’s working hours), add a simple cron job on your server or local machine:

```bash
0 18 * * 1-5 /usr/bin/python3 /path/to/your/slack_reporter.py
```

---

### Step 5.3: Add Interactive Slash Commands for Partners

Partners don't want to wait for the 6 PM report if they are evaluating a heavy document-processing run. Let's build a lightweight Flask endpoint to handle live on-demand checks via the `/llm-usage` slash command.

#### 1. Configure the Command in Slack
1. Go back to your Slack App settings dashboard.
2. Click on **Slash Commands** in the left menu and click **Create New Command**.
3. Fill out the fields:
   * **Command:** `/llm-usage`
   * **Request URL:** `https://your-server-domain.com/slack/command` (Use a tool like `ngrok` for local testing).
   * **Short Description:** Check live LLM token usage and spend.
   * **Usage Hint:** `[department]`
4. Click **Save**.

#### 2. Write the Flask Endpoint
Create a file named `app.py`:

```python
import os
from flask import Flask, request, jsonify
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

@app.route("/slack/command", methods=["POST"])
def handle_slash_command():
    # Verify request comes from Slack (Production best practice)
    slack_token = request.form.get("token")
    if slack_token != os.getenv("SLACK_VERIFICATION_TOKEN"):
        return jsonify({"error": "Unauthorized"}), 403

    user_text = request.form.get("text", "").strip().lower()
    
    # Mock lookup logic based on user input
    if user_text == "tax":
        response_text = "📊 *Tax Prep Department Live Spend:* $24.10 today (1,450 tokens processed)."
    elif user_text == "notice":
        response_text = "📊 *IRS Notice Research Live Spend:* $14.20 today (890 tokens processed)."
    else:
        response_text = "📊 *Firm-Wide Live Spend:* $42.50 today across all active routes. (Tip: Type `/llm-usage tax` for department-specific data)."

    return jsonify({
        "response_type": "in_channel",
        "text": response_text
    })

if __name__ == "__main__":
    app.run(port=5000, debug=True)
```

---

### Implementation Checklist

Before closing out this step, verify your setup against this checklist:

- [ ] Custom Slack App created with `chat:write` and `commands` scopes.
- [ ] Bot token safely stored in `.env` as `SLACK_BOT_TOKEN`.
- [ ] Dedicated management channel (e.g., `#firm-ai-costs`) created, and the bot added to it (`/invite @TaxLLM-CostOps`).
- [ ] Daily cron job tested and verified to push messages without formatting errors.
- [ ] Slash command endpoint (`/llm-usage`) tested via `ngrok` or production server.

### What's Next?
Your firm now has real-time cost visibility and automated financial reporting running directly inside Slack. In the final chapter, we will tie everything together into a production deployment checklist, ensuring your router remains fail-safe, secure, and fully compliant with tax data privacy standards.
