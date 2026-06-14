# email-reply — Gmail AI Reply Assistant for Claude Code

A Claude Code skill that scans your unread Gmail, triages by priority, drafts professional English replies, previews them in chat, and saves them directly to your Gmail Drafts — ready for you to review and send.

**Flow:** Fetch emails → Triage → Draft → Preview in chat → Save to Gmail Drafts → You send

---

## Features

- Reads your **full email thread** for context before drafting (not just the latest message)
- **Triage table** categorizes each email: PARTNER, PRESS/INVESTOR, INTERNAL, FINANCE, SPAM
- **Priority flags**: 🔴 Urgent / 🟡 Normal / ⚪ Low
- **Draft preview in chat** — you see every reply before it's saved
- Saves drafts **directly to Gmail** via API, properly threaded as replies
- Uses `[PLACEHOLDER: ...]` markers for anything it can't fill in without your input
- Never sends — only drafts

---

## Requirements

- macOS or Linux
- Python 3.9+
- [Claude Code](https://claude.ai/code) installed
- A Gmail account
- A Google Cloud project with the Gmail API enabled

---

## Setup

### 1. Install Python dependencies

```bash
pip3 install google-auth google-auth-oauthlib google-api-python-client
```

### 2. Set up Gmail API credentials

1. Go to [console.cloud.google.com](https://console.cloud.google.com)
2. Create a new project (or use an existing one)
3. Search for **Gmail API** → click **Enable**
4. Go to **APIs & Services → Credentials → Create Credentials → OAuth 2.0 Client ID**
5. You'll be asked to configure a consent screen first:
   - App name: anything (e.g. `Email Reply`)
   - User support email: your Gmail
   - Click through the steps and hit **Create**
6. Back in Credentials, create a **Desktop app** OAuth client
7. Download the JSON file → save it anywhere (e.g. `~/.claude/gmail-credentials.json`)

### 3. Install the skill files

Copy `SKILL.md` to your Claude Code skills directory:

```bash
mkdir -p ~/.claude/skills/email-reply
cp SKILL.md ~/.claude/skills/email-reply/SKILL.md
```

Copy the helper script:

```bash
mkdir -p ~/.claude/scripts
cp email_fetch.py ~/.claude/scripts/email_fetch.py
```

### 4. Create your config file

Create `~/.claude/email-reply-config.json`:

```json
{
  "name": "Your Name",
  "email": "you@example.com",
  "company": "Your Company",
  "role": "Your Role",
  "credentials_path": "~/.claude/gmail-credentials.json",
  "fetch_count": 15
}
```

| Field | Required | Description |
|-------|----------|-------------|
| `name` | Yes | Your full name — used in email sign-offs |
| `email` | Yes | Your Gmail address |
| `company` | No | Used in formal sign-offs: `Best, Name \| Company` |
| `role` | No | Your role — gives the AI context when drafting |
| `credentials_path` | Yes | Path to the OAuth JSON file you downloaded |
| `fetch_count` | No | How many unread emails to fetch (default: 15) |

### 5. Authorize Gmail access (first run only)

Run the script once to open the OAuth browser flow:

```bash
python3 ~/.claude/scripts/email_fetch.py fetch 1
```

A browser window will open asking you to sign in to Google and grant access. After you approve, the token is saved to `~/.claude/gmail-token.json` and reused automatically — you won't need to do this again.

> **Note:** If your Google Cloud project is in "testing" mode, you may see a warning screen ("Google hasn't verified this app"). Click **Advanced → Go to [app name] (unsafe)** to proceed — this is normal for personal OAuth apps.

---

## Usage

In Claude Code, type:

```
/email-reply
```

Or trigger it naturally:

```
check my emails
help me reply to my inbox
what emails do I have
draft replies
```

### What happens

1. Fetches your latest unread emails
2. Fetches the full thread history for context
3. Prints a triage table (which emails get replies, which are skipped)
4. Drafts a reply for each email that needs one
5. Shows you all drafts in the chat for review
6. Asks for confirmation before saving
7. Saves approved drafts to your Gmail Drafts folder
8. Prints a summary with any placeholders you need to fill in

### Editing a draft before saving

After previewing, you can say:

```
Edit draft 2 — make it shorter and more casual
```

The skill will update the draft and show it again before saving.

---

## File Structure

```
~/.claude/
├── skills/
│   └── email-reply/
│       ├── SKILL.md              ← skill definition (Claude reads this)
│       └── README.md             ← this file
├── scripts/
│   └── email_fetch.py            ← Gmail API helper script
├── email-reply-config.json       ← your personal config
└── gmail-token.json              ← auto-generated OAuth token (do not commit)
```

---

## Security

- **Your emails never leave your machine** — the script calls Gmail API directly from your local Python, not through any third-party server
- The OAuth token (`gmail-token.json`) is stored locally and grants read + compose access to your Gmail
- The skill only creates **drafts** — it cannot send emails
- Add `gmail-token.json` and `email-reply-config.json` to your `.gitignore` if you're in a repo

---

## Troubleshooting

**"Credentials not found"**
→ Check that `credentials_path` in your config points to the correct file.

**"The OAuth client was not found"**
→ Make sure you downloaded the credentials JSON from the correct Google Cloud project.

**"Access blocked: email-reply has not completed the Google verification process"**
→ Click **Advanced → Go to [app name] (unsafe)**. This is expected for personal apps not submitted for verification.

**Token expired / auth error**
→ Delete `~/.claude/gmail-token.json` and run the fetch command again to re-authorize.

**Draft not threading correctly in Gmail**
→ Make sure the `thread_id` and `message_id` fields in the draft payload match the original email exactly. The script handles this automatically.

---

## Contributing

PRs welcome. Some ideas for future improvements:

- Multi-account support
- Support for Outlook / other IMAP providers
- Configurable reply language
- Auto-mark emails as read after drafting
- Notion / Slack integration for logging drafted replies
