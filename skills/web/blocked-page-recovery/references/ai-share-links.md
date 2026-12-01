---
title: AI share links (Gemini, Claude, ChatGPT, DeepSeek, Google AI Mode)
type: reference
description: Rules for generating public, verifiable AI chat links per rulebook
---

# AI Share Links

Per AgriHack 0x0b rulebook, any AI-assisted write-up or solution must include a **public link** to the chat history in the AI Source column and the write-up. A public link is one that can be opened anonymously (outside the account) without sign-in, permissions, or review gating.

Tool-specific notes:

| AI | Steps (web) | Public? Check | Export alternative |
|----|-------------|---------------|--------------------|
| **Gemini** | 🟢 ⋮ → Share conversation → Copy link | Open in incognito, no login. If it shows landing page, not transcript, ask user to retry from web. | Share/export → copy to write-up/attach file. |
| **ChatGPT** | ⭐ Share → link auto-copies | Same anonymous test. | Screenshot entire session. |
| **DeepSeek** | 🔗 top-right ⬆ → Create public link → Copy | Same anonymous test. | Text export, screenshot. |
| **Claude** | ➤ Share → "Anyone with the link" → Save → Copy | Open in private window without Claude account. | Download as PDF → link file or attach PDF. |
| **Google AI Mode** | 🔗 share (in Google AI expansion) → Copy | If only accessible via Google account, supplement with text/file. No link required when staying within Google AI Search results; treat only expanded chat as auditable. |

## Common pitfalls

- **Agent-based services**: Tools that automatically run commands/bypass gates (Claude 3.5 Sonnet agent, Cursor, Copilot Terminal, etc.) are explicitly disallowed as AI Policy violations — they are "agent-based AI that can access terminal". Never use them for CTF write-ups or solutions.

- **Embedding private sessions in docs**: Do not native-embed private links (airdrop, Bluesky, unindexed web chat, ephemeral channels). Use permanent public links or text/file exports that will persist for months.

- **Assuming share URL = public**: Server-side extractors may fail on JavaScript apps and return empty shells or app wrappers even when the share is actually accessible. Recommend the user test in an anonymous browser window and confirm before trusting the link is verifiable.

## When to require additional evidence

If the public link is ambiguous, expired, or appears to be account-locked after testing, you may still satisfy the rulebook by attaching:
- A full-page screenshot of the shareable chat
- A text export or copy-paste of the conversation
- A PDF of the exported chat

These evidence artifacts should still be linked/attributed under the same AI source field.

## Citation in deliverables

In CTF write-ups and AI policy verification:

```
[AI Source: Gemini (public link)]; additional screenshots provided in write-up (full-page, annotated).
```

Never describe "{name} link" or “share from {tool}” without indicating whether it’s verified as public using the anonymous test above.
