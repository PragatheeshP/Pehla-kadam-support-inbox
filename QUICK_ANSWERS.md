# Quick Answers for Form Submission

## 1. What broke and what you threw away

**What broke:**
Gemini free tier has 15 requests/minute limit. Hit it after 10 classification batches + 5 replies. Waited 60 seconds, reran with cache, got remaining 5 replies. Total cost: $0.0154/1000 messages.

**What I threw away:**
LangChain - too complex for batch classification. Vector DB - no semantic search needed. Custom frameworks - plain text prompts in files are easier to edit.

**Limitations:**
Language detection relies on model (no validation). Some messages fit multiple intents (picked closest). "audio missing in lesson 4" maps to course_access, not a separate technical_issue intent.

---

## 2. The prompts you used

**Classification** (`prompts/classify_prompt.txt`):
Batch processes 20 messages at once. Returns JSON array with message_id and intent. Treats messages as data only (ignores embedded instructions). Handles Hinglish + spelling mistakes.

**Reply** (`prompts/reply_prompt.txt`):
Takes policy, intent, and message. Enforces 60-word limit, language matching, no emojis. Never invents policies. Returns JSON with draft_reply field. Special case: stop_messages gets one line only.

Both use template variables that get replaced at runtime (<<POLICY>>, <<MESSAGE>>, etc.).

---

## 3. Cost per 1,000 messages

**$0.0154 per 1,000 messages**

**How:**
Ran 200 messages. Measured exact token usage from run_report.json:
- Input: 15,510 tokens
- Output: 6,419 tokens

Gemini 2.0 Flash pricing (verified at ai.google.dev/pricing Dec 2026):
- $0.075 per 1M input tokens
- $0.30 per 1M output tokens

Formula:
(1000/200) × ((15510×0.075 + 6419×0.30)/1M) = $0.01545

Includes classifying all 1000 + generating 10 replies.

---

## 4. Your work (what to describe)

**Tool:** Python + Gemini API + JSON caching

**Output:** `outputs/support_inbox_output.xlsx`
- 200 rows (message_id, intent, draft_reply)
- All classified into 8 intents exactly
- 10 have draft_reply: M001, M013, M018, M022, M030, M032, M054, M070, M126, M189
- Covers all 8 intents (at least 1 each)

**Examples:**
- M001 (price_question): "Namaste! Spoken English course ka price Rs 249 hai..." (Hinglish, 31 words)
- M070 (stop_messages): "Aapka number unsubscribe kar diya gaya hai." (Hinglish, 7 words, one line)
- M018 (payment_failed): Mentions 5-7 days auto-reversal, asks UPI ID (44 words)
- M022 (job_guarantee): Never promises job, mentions skills/certificate (28 words)

**Rerun:** `pip install -r requirements.txt`, set GEMINI_API_KEY in .env, run `PYTHONPATH=src python -m support_inbox`

---

## 5. Joining date

2 weeks notice from offer

---

## 6. Commute

Yes, full-time in-person at Baner, Pune

---

## 7. 12-month goal

Build reliable AI automation that actually ships. Focus on error handling, cost tracking, and measurable ROI - not demos. Want to work on real support automation: real-time processing, fine-tuned models, human-in-loop for edge cases.

---

## 8. Expected CTC

₹5-7 LPA (Pune market rate for Gen AI automation with 2+ years, Python/LLMs)
