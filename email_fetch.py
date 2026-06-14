#!/usr/bin/env python3
"""
Gmail helper for the email-reply Claude Code skill.

Modes:
  fetch  [count]      fetch unread emails as JSON (default count: 15)
  thread <thread_id>  fetch full email thread as JSON
  draft               create a Gmail draft from JSON via stdin

Config: ~/.claude/email-reply-config.json
Token:  ~/.claude/gmail-token.json (auto-created on first run)

Usage:
  python3 email_fetch.py fetch 15
  python3 email_fetch.py thread <thread_id>
  echo '<json>' | python3 email_fetch.py draft
"""

import base64
import json
import os
import sys
from email.mime.text import MIMEText

CONFIG_PATH = os.path.expanduser("~/.claude/email-reply-config.json")
TOKEN_PATH = os.path.expanduser("~/.claude/gmail-token.json")
SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.compose",
]


def load_config():
    if not os.path.exists(CONFIG_PATH):
        print(json.dumps({"error": f"Config not found. Please create {CONFIG_PATH} — see README for format."}))
        sys.exit(1)
    with open(CONFIG_PATH) as f:
        return json.load(f)


def get_service(credentials_path):
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build

    creds = None
    if os.path.exists(TOKEN_PATH):
        creds = Credentials.from_authorized_user_file(TOKEN_PATH, SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            expanded = os.path.expanduser(credentials_path)
            if not os.path.exists(expanded):
                print(json.dumps({"error": f"OAuth credentials not found at: {expanded}"}))
                sys.exit(1)
            flow = InstalledAppFlow.from_client_secrets_file(expanded, SCOPES)
            creds = flow.run_local_server(port=0)
        with open(TOKEN_PATH, "w") as f:
            f.write(creds.to_json())

    return build("gmail", "v1", credentials=creds)


def decode_body(payload):
    mime_type = payload.get("mimeType", "")
    if mime_type == "text/plain":
        data = payload.get("body", {}).get("data", "")
        if data:
            return base64.urlsafe_b64decode(data + "==").decode("utf-8", errors="replace").strip()
    if mime_type.startswith("multipart/"):
        for part in payload.get("parts", []):
            result = decode_body(part)
            if result:
                return result
    return ""


def parse_headers(headers):
    result = {}
    for h in headers:
        name = h["name"].lower()
        if name in ("from", "to", "cc", "subject", "date", "message-id", "in-reply-to"):
            result[name] = h["value"]
    return result


def msg_to_dict(msg):
    headers = parse_headers(msg.get("payload", {}).get("headers", []))
    body = decode_body(msg.get("payload", {}))
    if len(body) > 4000:
        body = body[:4000] + "\n[... truncated ...]"
    return {
        "id": msg["id"],
        "thread_id": msg.get("threadId", ""),
        "from": headers.get("from", ""),
        "to": headers.get("to", ""),
        "cc": headers.get("cc", ""),
        "subject": headers.get("subject", "(no subject)"),
        "date": headers.get("date", ""),
        "message_id": headers.get("message-id", ""),
        "body": body,
    }


def cmd_fetch(service, count=15):
    response = service.users().messages().list(
        userId="me",
        labelIds=["INBOX", "UNREAD"],
        maxResults=count,
    ).execute()

    messages = response.get("messages", [])
    if not messages:
        print(json.dumps([]))
        return

    results = []
    for msg_ref in messages:
        msg = service.users().messages().get(
            userId="me", id=msg_ref["id"], format="full"
        ).execute()
        results.append(msg_to_dict(msg))

    print(json.dumps(results, ensure_ascii=False, indent=2))


def cmd_thread(service, thread_id):
    thread = service.users().threads().get(
        userId="me", id=thread_id, format="full"
    ).execute()
    results = [msg_to_dict(msg) for msg in thread.get("messages", [])]
    print(json.dumps(results, ensure_ascii=False, indent=2))


def cmd_draft(service):
    data = json.loads(sys.stdin.read())

    mime = MIMEText(data["body"], "plain", "utf-8")
    mime["To"] = data["to"]
    mime["Subject"] = data["subject"]
    if data.get("message_id"):
        mime["In-Reply-To"] = data["message_id"]
        mime["References"] = data["message_id"]

    raw = base64.urlsafe_b64encode(mime.as_bytes()).decode()
    draft_body = {"message": {"raw": raw}}
    if data.get("thread_id"):
        draft_body["message"]["threadId"] = data["thread_id"]

    draft = service.users().drafts().create(userId="me", body=draft_body).execute()
    print(json.dumps({"ok": True, "draft_id": draft["id"], "to": data["to"], "subject": data["subject"]}))


def main():
    config = load_config()
    credentials_path = config.get("credentials_path", "~/.claude/gmail-credentials.json")
    service = get_service(credentials_path)

    mode = sys.argv[1] if len(sys.argv) > 1 else "fetch"

    if mode == "fetch":
        count = int(sys.argv[2]) if len(sys.argv) > 2 else config.get("fetch_count", 15)
        cmd_fetch(service, count)
    elif mode == "thread":
        if len(sys.argv) < 3:
            print(json.dumps({"error": "thread_id required: python3 email_fetch.py thread <id>"}))
            sys.exit(1)
        cmd_thread(service, sys.argv[2])
    elif mode == "draft":
        cmd_draft(service)
    else:
        print(json.dumps({"error": f"Unknown mode '{mode}'. Use: fetch / thread / draft"}))
        sys.exit(1)


if __name__ == "__main__":
    main()
