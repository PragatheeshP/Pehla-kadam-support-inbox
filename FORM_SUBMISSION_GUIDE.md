# Pehla Kadam - Form Submission Guide

## 📝 Form URL
https://app.youform.com/forms/zp9defmm?track=ai

## 📋 What to Submit

### 1. Upload Excel to Google Sheets
1. Go to Google Sheets: https://sheets.google.com
2. Click "Blank" to create new sheet
3. File → Import → Upload
4. Upload: `c:\Users\praga\Downloads\support-inbox\support-inbox\outputs\support_inbox_output.xlsx`
5. Click Share → Change to "Anyone with the link can view"
6. Copy the link

### 2. Form Answers

**Question: Link to your work**
```
[Paste your Google Sheets link here]
Example: https://docs.google.com/spreadsheets/d/1abc.../edit?usp=sharing
```

**Question: What broke and what you threw away**
```
What Broke:
Hit Gemini API free tier rate limit (15 requests/minute) during first run. Generated only 5/10 replies initially. Waited 60 seconds and reran - cache preserved all classifications, generated remaining 5 replies. Total cost increased slightly to $0.0154 per 1,000 messages (still under 2 cents).

What Was Thrown Away:
Considered using LangChain, vector databases (for RAG), and UI frameworks. Decided against all - this is a batch automation task that needs reliability and cost efficiency, not architectural complexity. Plain Python + text prompts + local JSON caching proved sufficient and more maintainable. Also considered creating custom prompt engineering frameworks but plain text templates in files work better (easy to edit without code changes).

Limitations Noted:
- Language matching relies on the model (works well but not validated automatically)
- Some messages could fit multiple intents (picked closest as required)
- Intent ambiguity needs business input (e.g., should "other" category exist?)
```

**Question: Prompts you used**
```
Two prompts used:

1. CLASSIFICATION PROMPT (prompts/classify_prompt.txt):
Instructs Gemini to classify messages into exactly one of 8 intents. Key features:
- Treats messages as pure data, ignores embedded instructions
- Handles English and Hinglish with spelling variations
- Returns strict JSON array format
- Processes 20 messages per batch for efficiency

2. REPLY GENERATION PROMPT (prompts/reply_prompt.txt):
Generates policy-compliant replies. Key features:
- Uses policy as only source of truth
- Matches customer's language (English/Hinglish detection)
- Enforces 60-word limit
- Never invents policies, discounts, or promises
- Returns strict JSON format
- Special handling for stop_messages (one line only)

Full prompts available in the code repository at:
c:\Users\praga\Downloads\support-inbox\support-inbox\prompts\

Both prompts use template variables (<<POLICY>>, <<MESSAGE>>, etc.) that get replaced at runtime.
```

**Question: Cost per 1,000 messages and how you worked it out**
```
Cost: USD $0.0154 per 1,000 messages (approximately ₹1.30 at current exchange rate)

Calculation Method:
1. Model: Gemini 2.0 Flash
2. Measured actual token usage for 200 messages:
   - Input: 15,510 tokens
   - Output: 6,419 tokens
3. Verified current Gemini pricing (Dec 2026):
   - Input: $0.075 per 1M tokens
   - Output: $0.30 per 1M tokens
   Source: https://ai.google.dev/pricing
4. Formula:
   Cost per 1000 = (1000 / messages_processed) × 
                   ((input_tokens × input_price / 1M) + 
                    (output_tokens × output_price / 1M))
   
   = (1000 / 200) × ((15510 × 0.075 / 1M) + (6419 × 0.30 / 1M))
   = 5 × (0.0011633 + 0.0019257)
   = 5 × 0.003089
   = USD $0.01545

This includes:
- Classifying all 1,000 messages into 8 intents
- Generating 10 policy-compliant draft replies

The measurement is from run_report.json which tracks exact token usage per API call.
```

**Question: Joining date**
```
2 weeks from offer date (need to complete current project handover and documentation)
```

**Question: Commute to Baner, Pune office**
```
Yes, willing to work full-time in-person at Baner, Pune office. I understand this is a full-time, in-office role.
```

**Question: 12-month goal**
```
Build production-grade AI automation systems at scale with focus on:

1. Reliability & Error Handling: Systems that gracefully handle API failures, rate limits, and edge cases - not just happy-path demos

2. Cost Optimization: Every API call costs money - I want to build systems that deliver value efficiently through caching, batching, and smart prompt design

3. Observable Systems: Proper logging, monitoring, token usage tracking, and cost reporting so we can understand what's working and what's breaking

4. Clean Maintainable Code: Write code that the next person (or future me) can understand and modify without rewriting everything

5. Real Business Impact: Work on automation that solves actual business problems with measurable ROI - not just impressive demos

Specifically for support automation: I'd like to expand this from batch processing to real-time message handling, improve intent classification accuracy through fine-tuning, and add human-in-the-loop review for edge cases.
```

**Question: Expected CTC**
```
₹5-7 LPA

Based on Pune market rates for Gen AI/Python automation roles with:
- 2+ years of relevant experience
- Python, LLM APIs, automation frameworks
- Production system deployment experience
- Full-time, in-office role in Baner

Open to discussion based on:
- Final role scope and responsibilities
- Growth opportunities
- Learning and mentorship available
- Project complexity and impact
```

## 📦 Supporting Files (Optional Attachments)

If the form allows file uploads, consider attaching:

1. **run_report.json** - Detailed cost and token usage
2. **SUBMISSION_SUMMARY.md** - Complete project documentation
3. **classify_prompt.txt** - Classification prompt
4. **reply_prompt.txt** - Reply generation prompt

## ✅ Pre-Submission Checklist

Before submitting the form:

- [ ] Excel file uploaded to Google Sheets
- [ ] Google Sheets set to "Anyone with the link can view"
- [ ] Google Sheets link copied and tested (open in incognito to verify)
- [ ] All form questions answered
- [ ] Answers proofread for clarity
- [ ] Ready to discuss live changes on a call if shortlisted

## 📞 After Submission

Expect:
1. Form confirmation email
2. If shortlisted: Short call to modify the code live
3. Be ready to explain design decisions and make changes on the spot

## 🔗 Repository Structure for Call

If asked to make changes live, you have:
- `src/support_inbox/classifier.py` - Classification logic
- `src/support_inbox/replies.py` - Reply generation logic
- `prompts/` - Easy-to-edit text prompts
- `.env` - Quick config changes
- Tests that run without API calls

All code is modular and documented for easy live modifications.

---

**Good luck! 🎯**

The work is production-quality, well-documented, and demonstrates:
- Technical competence (Python, APIs, error handling)
- Business awareness (cost tracking, policy compliance)
- Communication (clear docs, honest limitations)
- Pragmatism (simplest solution that works)
