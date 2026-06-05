# Multi-Agent Stock Analyst
### Built by Dharni Shah — Anthropic Certified AI Architect

This project demonstrates 4 core architecture decisions for building reliable multi-agent AI systems. Built as part of preparation for the Anthropic CCA-F certification — but the patterns apply to any multi-agent system you want to build.

---

## What This Project Covers

| Decision | File | What it demonstrates |
|----------|------|---------------------|
| 01 — Agentic Loop | `01_agentic_loop_enhanced.py` | stop_reason drives the loop — not iteration caps |
| 02 — Coordinator | `02_multi_agent_enhanced.py` | Hub-and-spoke, parallel agents, explicit context |
| 03 — Safety Gates | `03_gates_enhanced.py` | Programmatic enforcement — impossible to skip |
| 04 — Structured Errors | `04_structured_errors_enhanced.py` | Coordinator recovers without you watching |
| Complete System | `stock_analyst_complete.py` | All 4 decisions in one integrated flow |

---

## Prerequisites

**Python version:**
Python 3.9 or higher

Check your version:
```bash
python --version
```

**Required libraries:**
```bash
pip install anthropic yfinance
```

---

## Setting Up Your Anthropic API Key

You need an Anthropic API key to run any of these scripts.

**Step 1 — Get your API key:**
Go to [console.anthropic.com](https://console.anthropic.com) → API Keys → Create or copy your key

**Step 2 — Set it in your terminal:**
```bash
export ANTHROPIC_API_KEY="your-api-key-here"
```

**Step 3 — Make it permanent** so you don't have to set it every session:
```bash
echo 'export ANTHROPIC_API_KEY="your-api-key-here"' >> ~/.zshrc
source ~/.zshrc
```

**Step 4 — Verify it's set:**
```bash
echo $ANTHROPIC_API_KEY
```
Should print your key. If it prints nothing, go back to Step 2.

> ⚠️ Never commit your API key to GitHub. It is read from your environment — not hardcoded in any of these files.

---

## How to Run

### Recommended order — individual scripts first, then the complete system

---

### Step 1 — The Agentic Loop
**File:** `01_agentic_loop_enhanced.py`

What to look for:
- `stop_reason = "tool_use"` — loop continues, tool is called
- `stop_reason = "end_turn"` — task complete, loop stops
- The HOW THE LOOP WORKS summary at the bottom

```bash
python 01_agentic_loop_enhanced.py
```

---

### Step 2 — The Coordinator + Specialist Agents
**File:** `02_multi_agent_enhanced.py`

What to look for:
- PHASE 1 — price agents running in parallel
- PHASE 2 — news agents running in parallel
- PHASE 3 — coordinator synthesising
- Timing for each phase — agents run simultaneously not sequentially

```bash
python 02_multi_agent_enhanced.py
```

---

### Step 3 — Safety Gates
**File:** `03_gates_enhanced.py`

What to look for:
- TEST 1 — valid user, trade approved ✓
- TEST 2 — unknown user, blocked at Gate 1 ✗
- TEST 3 — restricted stock, blocked at Gate 3 ✗
- TEST 4 — basic user exceeding limit, blocked at Gate 3 ✗

```bash
python 03_gates_enhanced.py
```

---

### Step 4 — Structured Error Handling
**File:** `04_structured_errors_enhanced.py`

What to look for:
- TEST 1 — retryable error, model corrects itself on retry
- TEST 2 — non-retryable error (missing data), stops immediately
- TEST 3 — real AAPL data, clean result

```bash
python 04_structured_errors_enhanced.py
```

---

### Step 5 — The Complete System
**File:** `stock_analyst_complete.py`

Once you have run all 4 individual scripts and understand each decision, run the complete system to see how they all work together in one integrated flow.

What to look for:
- All 4 DECISION headers appearing in sequence
- Gates running before any agents start
- Agents running in parallel across both phases
- Final synthesis report
- Architecture summary at the bottom showing all 4 decisions used

```bash
python stock_analyst_complete.py
```

Expected runtime: 30-60 seconds depending on API response time.

---

## Project Structure

```
stock-analyst/
│
├── 01_agentic_loop_enhanced.py      # Decision 1 — agentic loop
├── 02_multi_agent_enhanced.py       # Decision 2 — coordinator + agents
├── 03_gates_enhanced.py             # Decision 3 — safety gates
├── 04_structured_errors_enhanced.py # Decision 4 — structured errors
├── stock_analyst_complete.py        # Complete integrated system
└── README.md                        # This file
```

---

## Common Issues

**ModuleNotFoundError: No module named 'anthropic'**
```bash
pip install anthropic yfinance
```

**TypeError: Could not resolve authentication method**
Your API key is not set. Run:
```bash
export ANTHROPIC_API_KEY="your-api-key-here"
```

**No data returned for a ticker**
yfinance occasionally has connection issues. Wait a few seconds and try again. This is a transient error — exactly the kind the structured error handler is designed for.

---

## Architecture Overview

```
Complete System Flow
────────────────────────────────────────
main()
  └── coordinator(tickers)
        ├── Gate 1 — Identity check
        ├── Gate 2 — Data validation
        ├── price_agent(ticker) × N  ──┐ parallel
        ├── news_agent(ticker) × N   ──┘
        ├── Gate 3 — Synthesis gate
        └── synthesise(all results)
              └── structured errors throughout
```

---

## Disclaimer

This project is for educational purposes only. The stock analysis produced by this system is not financial advice. Always consult a qualified financial advisor before making any investment decisions.

---

## Related Resources

- 🎓 Free interactive CCA-F study plan — [dharni33.github.io/Claude-Certified-Architect-Exam](https://dharni33.github.io/Claude-Certified-Architect-Exam)
- 📺 Full video walkthrough — [youtube.com/@DharniShah33](https://www.youtube.com/@DharniShah33)
- 📖 Anthropic documentation — [docs.anthropic.com](https://docs.anthropic.com)
- 🔧 Anthropic SDK — [github.com/anthropics/anthropic-sdk-python](https://github.com/anthropics/anthropic-sdk-python)

---

## About

Built by **Dharni Shah** — Data & Analytics professional, Anthropic Certified AI Architect.

Building and sharing AI architecture patterns for data professionals making the shift into production AI systems.

- YouTube: [youtube.com/@DharniShah33](https://www.youtube.com/@DharniShah33)
- LinkedIn: [link]
