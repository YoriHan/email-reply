---
name: email-reply
description: "Scan latest unread Gmail emails, triage by priority and category, draft sharp professional English replies, preview them in chat, then save to Gmail Drafts. Trigger when: 'check my emails', 'email-reply', 'draft replies', 'inbox', 'help me reply', 'what emails do I have'."
---

# Email Reply Assistant

Fetch unread Gmail emails, triage, draft replies, and save them to Gmail Drafts for review.

---

## Step 0: Load User Config

Read `~/.claude/email-reply-config.json` to get:
- `name` — user's full name (for sign-off)
- `email` — user's email address
- `company` — user's company name (optional, used in formal sign-offs)
- `role` — user's role (optional context for drafting)

If the file doesn't exist, tell the user to create it following the README and stop.

Store these as variables for use throughout.

---

## Step 1: Fetch Unread Emails

```bash
python3 ~/.claude/scripts/email_fetch.py fetch 15
```

If error → show the error message and stop.
If 0 results → tell the user their inbox is clear and stop.

---

## Step 2: Fetch Full Thread Context

For every email that has a thread (i.e. `thread_id` is present and the email is a reply, not a first contact), fetch the full conversation:

```bash
python3 ~/.claude/scripts/email_fetch.py thread <thread_id>
```

Run these in parallel where possible. Use thread history to understand context before drafting.

---

## Step 3: Triage — Classify & Prioritize

Assign each email a **category** and **priority**.

**Categories:**
| Tag | Description |
|-----|-------------|
| `REPLY` | General emails needing a real response |
| `PARTNER` | Business partnership, B2B, integrations |
| `PRESS/INVESTOR` | Media inquiries, investor follow-ups |
| `INTERNAL` | Team, co-founder, colleague emails |
| `FINANCE` | PayPal, invoices, receipts — **auto-skip** |
| `SPAM/AUTO` | Newsletters, notifications, no-reply — **auto-skip** |

**Priority:**
- 🔴 **Urgent** — deal at risk, waiting on you, time-sensitive
- 🟡 **Normal** — reply within 24–48h
- ⚪ **Low** — nice to reply, not critical

**Print triage table before drafting:**

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 TRIAGE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 🔴 PARTNER   Alice <alice@company.com> — waiting on proposal
 🟡 REPLY     Bob <bob@example.com> — Re: Quick question
 ⚪ SKIP      PayPal x4 — receipts & invoices
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 Drafting: N | Skipping: N
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

---

## Step 4: Draft Replies

Draft in priority order (🔴 first). Skip FINANCE and SPAM/AUTO entirely.

### Writing rules

**Voice & Tone:**
- Professional but human — not stiff, not overly casual
- Match the sender's energy: short email → short reply; detailed email → more thorough
- Read the full thread before drafting — reply to the latest message with full context
- No filler openers: never start with "Hope this email finds you well", "I wanted to reach out", or "As per my previous email"
- Active voice wherever possible

**Opening:** `Hi [First name],`
- Extract first name from display name or email prefix
- If unclear, use `Hi there,`

**Sign-off:**
- Ongoing contact: `Best, {name}`
- New contact or formal context: `Best, {name} | {company}` (only if company is set in config)

**Placeholder conventions:**
- `[PLACEHOLDER: describe what's needed]` — info the user needs to fill in
- `[YOUR AVAILABILITY]` — for scheduling emails
- `[ATTACH: filename or description]` — for attachments to add before sending

### Category-specific guidance

**REPLY (general):**
- Answer the question or acknowledge the request directly
- Suggest next step if appropriate
- 3–5 sentences unless the email warrants more

**PARTNER / B2B:**
- Lead with what you do in 1 sentence if it's a new or semi-warm contact
- Be concrete about next step: call, demo, or a specific question back
- Keep it tight — no walls of text

**PRESS / INVESTOR:**
- Slightly more formal tone
- Sign with `{name} | {company}`
- Always end with a concrete next step

**INTERNAL:**
- Can be casual and brief
- Direct answers, no pleasantries needed

**If thread shows conversation is already resolved** → mark SKIP (RESOLVED), don't draft.

---

## Step 5: Preview Drafts in Chat

Show every draft before saving:

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 DRAFT #1   🔴 PARTNER
 To:      alice@company.com
 Subject: Re: Partnership Proposal
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Hi Alice,

[draft body]

Best, {name}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

After showing all drafts, ask:
> "Saving N drafts to Gmail now — or want to edit any first? (reply with draft number + changes)"

- If user says go / yes / ok / save → proceed to Step 6
- If user requests edits → apply, show updated draft, then save

---

## Step 6: Save to Gmail Drafts

For each approved draft, run:

```bash
echo '<JSON>' | python3 ~/.claude/scripts/email_fetch.py draft
```

JSON shape:
```json
{
  "to": "sender@example.com",
  "subject": "Re: Original Subject",
  "body": "Hi Name,\n\n[body]\n\nBest, Your Name",
  "thread_id": "<thread_id from fetched email>",
  "message_id": "<message_id of the email being replied to>"
}
```

If a save fails, log the error and continue with the rest.

---

## Step 7: Final Report

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 DONE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 ✓ Saved to Gmail Drafts:
   · Alice — Re: Partnership Proposal   🔴
   · Bob   — Re: Quick question         🟡

 ⚡ Needs your input before sending:
   · Draft #1 has [PLACEHOLDER: attach proposal deck]

 ⏭ Skipped:
   · 4 PayPal receipts
   · 2 newsletter emails

 → Open Gmail Drafts to review and send.
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

---

## Hard rules

- **Never send emails** — only create drafts
- **Never draft for FINANCE or SPAM/AUTO emails**
- **Never fabricate facts** — if context is missing, use a placeholder
- **All reply text in English** regardless of original email language
- If unsure about tone or content, add a note for the user rather than guessing
