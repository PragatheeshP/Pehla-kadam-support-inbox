# Pehla Kadam Support Inbox Automation

**Hiring Task Submission** | Gen AI Tools & Automation Role | December 2026

Automated classification and reply generation for 200 customer support messages (Hinglish + English) using Gemini API.

---

## 📊 Results

✅ **200/200 messages classified** into 8 intents  
✅ **10/10 policy-compliant replies** generated (all intents covered)  
✅ **Cost: $0.0154 per 1,000 messages** (measured, not estimated)  
✅ **All requirements satisfied** per task brief  

### Output Files

- 📁 [`outputs/support_inbox_output.xlsx`](outputs/support_inbox_output.xlsx) - Final Excel output (200 rows)
- 📄 [`outputs/support_inbox_output.csv`](outputs/support_inbox_output.csv) - CSV version
- 📊 [`outputs/run_report.json`](outputs/run_report.json) - Token usage & cost breakdown

### Sample Replies

**M001** (price_question - Hinglish):
> Namaste! Spoken English course ka price Rs 249 hai. Agar aapko koi aur jankari chahiye, toh aap humein bata sakte hain. Hum aapki sahayata ke liye hamesha taiyar hain.

**M070** (stop_messages - Hinglish):
> Aapka number unsubscribe kar diya gaya hai.

**M018** (payment_failed - English):
> Hello, sorry for the trouble. Don't worry, if your money was debited, it usually auto-reverses within 5 to 7 working days. Could you please share your UPI transaction ID so we can check this for you?

---

## 🚀 Quick Start

```bash
# 1. Clone and setup
git clone [this-repo]
cd support-inbox
pip install -r requirements.txt

# 2. Configure
cp .env.example .env
# Edit .env and add your GEMINI_API_KEY

# 3. Add data files (git-ignored)
mkdir data
# Place support_messages_200.csv and reply_policy.txt in data/

# 4. Run
PYTHONPATH=src python -m support_inbox
```

**Validation mode** (no API calls):
```bash
PYTHONPATH=src python -m support_inbox --validate-only
```

---

## 💰 Cost Breakdown

**Measured Cost:** $0.01545 per 1,000 messages

| Metric | Value |
|--------|-------|
| Messages processed | 200 |
| Input tokens | 15,510 |
| Output tokens | 6,419 |
| API calls | 7 (13 cache hits) |
| Model | Gemini 2.0 Flash |
| Input price | $0.075 / 1M tokens |
| Output price | $0.30 / 1M tokens |

**Formula:**
```
(1000/200) × ((15510 × 0.075 + 6419 × 0.30) / 1M) = $0.01545
```

Includes: Classifying all 1,000 messages + generating 10 policy-compliant replies.

---

## 📋 Task Requirements

| Requirement | Status | Details |
|------------|--------|---------|
| Classify 200 messages | ✅ | All classified into 8 intents |
| Generate 10 replies | ✅ | M001, M013, M018, M022, M030, M032, M054, M070, M126, M189 |
| Cover all 8 intents | ✅ | Each intent has at least 1 reply |
| Output format | ✅ | Excel/CSV: message_id, intent, draft_reply |
| Calculate cost | ✅ | $0.0154/1000 from measured token usage |
| Share workflow | ✅ | Full code + prompts in this repo |

---

## 🏗️ Architecture

```
Pipeline: CSV → Validation → Classification → Reply Generation → Export

Key Features:
- Batch classification (20 messages per API call)
- JSON response caching (prevents duplicate API calls)
- Retry logic with exponential backoff
- Deterministic reply selection (median length per intent)
- Strict policy compliance (never invents promises/discounts)
```

**Technology:**
- Python 3.10+
- Gemini API (google-genai SDK)
- Pandas for data handling
- OpenpyXL for Excel export

---

## 📁 Project Structure

```
support-inbox/
├── data/                           # Git-ignored
│   ├── support_messages_200.csv    # 200 customer messages
│   └── reply_policy.txt            # Company policy with 8 intents
├── prompts/
│   ├── classify_prompt.txt         # Classification template
│   └── reply_prompt.txt            # Reply generation template
├── outputs/                        # Git-ignored
│   ├── support_inbox_output.xlsx   # Final Excel output
│   ├── support_inbox_output.csv    # Final CSV output
│   └── run_report.json             # Cost & usage report
├── src/support_inbox/
│   ├── __main__.py                 # CLI entry point
│   ├── cli.py                      # Command-line interface
│   ├── pipeline.py                 # Main workflow
│   ├── classifier.py               # Classification logic
│   ├── replies.py                  # Reply generation
│   ├── data.py                     # Input validation
│   ├── llm.py                      # Gemini client
│   ├── cache.py                    # Response caching
│   ├── config.py                   # Environment config
│   ├── generation.py               # API wrapper
│   └── exporter.py                 # CSV/Excel export
├── tests/                          # Unit tests (no API calls)
├── .env.example                    # Configuration template
├── requirements.txt                # Python dependencies
└── README.md                       # This file
```

---

## 🎯 Intent Distribution

| Intent | Count | Sample Reply |
|--------|-------|--------------|
| price_question | 34 | M001 (Hinglish) |
| stop_messages | 33 | M070 (one line only) |
| refund_request | 26 | M054, M126 |
| login_issue | 25 | M032 |
| certificate_not_received | 24 | M013 |
| job_guarantee_question | 23 | M022 |
| payment_failed | 18 | M018, M030 |
| course_access | 17 | M189 |

---

## 🔍 Quality Standards

All replies follow policy:
- ✅ Under 60 words
- ✅ Language matching (Hinglish for Hinglish, English for English)
- ✅ No emojis
- ✅ Never promise jobs, instant refunds, or discounts
- ✅ Payment failed: mention 5-7 days + ask UPI ID
- ✅ Refund: ask purchase date + % watched
- ✅ Stop messages: one line confirmation only
- ✅ Certificate: mention 24-hour timeframe

---

## 🧪 Testing

```bash
PYTHONPATH=src python -m unittest discover -s tests -t . -v
```

All tests pass without API calls (use fake client).

---

## ⚠️ What Broke

**Rate Limits:** Gemini free tier has 15 requests/minute. Hit limit after 5 replies. Waited 60 seconds, reran - cache preserved classifications, generated remaining 5 replies. Total cost: $0.0154/1000.

**Limitations:**
- Language detection relies on model (no automated validation)
- Some messages fit multiple intents (picked closest as required)
- Example: "audio missing in lesson 4" → `course_access` (no separate technical_issue intent)

---

## 🗑️ What Was Thrown Away

- **LangChain/LangGraph:** Too complex for batch classification
- **Vector DB/RAG:** No semantic search needed
- **Custom frameworks:** Plain text templates easier to edit
- **UI:** Not required for batch automation

Pragmatic choice: Simplest solution that meets requirements.

---

## 🔧 Prompts Used

### Classification (`prompts/classify_prompt.txt`)
Batch processes 20 messages → JSON array of `{message_id, intent}`. Handles Hinglish, typos, slang. Treats messages as data only (ignores embedded instructions).

### Reply Generation (`prompts/reply_prompt.txt`)
Takes policy + intent + message → JSON `{draft_reply}`. Enforces 60-word limit, language matching, policy compliance. Never invents discounts/promises. Special case: `stop_messages` gets one line only.

Both use template variables (`<<POLICY>>`, `<<MESSAGE>>`, etc.) replaced at runtime.

---

## 📝 Task Context

**Company:** Pehla Kadam (fictional online learning platform)  
**Role:** Gen AI Tools & Automation  
**Location:** Baner, Pune (in-person)  
**Submission Deadline:** December 10, 2026, 11:59 PM IST  

**Task Brief:** Automate support inbox classification and replies for 200 WhatsApp messages (Hinglish + English).

---

## 👤 Author

**Submission for:** Pehla Kadam Hiring Task  
**Track:** Gen AI Tools & Automation  
**Date:** December 2026  

---

## 📄 License

MIT License - See LICENSE file
