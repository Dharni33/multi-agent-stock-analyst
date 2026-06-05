"""
╔══════════════════════════════════════════════════════════╗
║     MULTI-AGENT STOCK ANALYST — Complete System          ║
║     4 Architecture Decisions in one integrated flow      ║
╚══════════════════════════════════════════════════════════╝

DECISION 1 — Agentic Loop      → stop_reason drives everything
DECISION 2 — Coordinator       → hub and spoke, one job each
DECISION 3 — Safety Gates      → programmatic, not prompt-based
DECISION 4 — Structured Errors → coordinator recovers without you
"""

import anthropic
import yfinance as yf
import json
import concurrent.futures
import time

# ── Terminal colours ──────────────────────────────────────
class C:
    RESET   = '\033[0m';  BOLD    = '\033[1m'
    BLUE    = '\033[94m'; GREEN   = '\033[92m'
    YELLOW  = '\033[93m'; RED     = '\033[91m'
    CYAN    = '\033[96m'; PURPLE  = '\033[95m'
    ORANGE  = '\033[38;5;208m'; DIM = '\033[2m'
    WHITE   = '\033[97m'

def banner(title, color=C.BLUE):
    w = 58
    print(f"\n{color}{C.BOLD}{'═'*w}{C.RESET}")
    print(f"{color}{C.BOLD}  {title}{C.RESET}")
    print(f"{color}{C.BOLD}{'═'*w}{C.RESET}\n")

def section(title, color=C.CYAN):
    print(f"\n{color}{C.BOLD}── {title} {'─'*(50-len(title))}{C.RESET}")

def decision(num, title, color):
    print(f"\n{C.DIM}{'·'*58}{C.RESET}")
    print(f"{color}{C.BOLD}  DECISION {num} — {title}{C.RESET}")
    print(f"{C.DIM}{'·'*58}{C.RESET}\n")

def gate(num, name):   print(f"  {C.YELLOW}{C.BOLD}🔒 GATE {num}{C.RESET} — {name}")
def passed(msg):       print(f"  {C.GREEN}  ✓ PASSED{C.RESET}  {msg}")
def blocked(msg):      print(f"  {C.RED}  ✗ BLOCKED{C.RESET} {msg}")
def agent_log(n, c, m):print(f"  {c}[{n}]{C.RESET} {m}")
def ok(msg):           print(f"  {C.GREEN}✓{C.RESET} {msg}")
def warn(msg):         print(f"  {C.YELLOW}⚠{C.RESET}  {msg}")
def err(msg):          print(f"  {C.RED}✗{C.RESET} {msg}")
def info(msg):         print(f"  {C.DIM}→{C.RESET} {msg}")

# ─────────────────────────────────────────────────────────
client = anthropic.Anthropic()

# ══════════════════════════════════════════════════════════
#  DECISION 3 — SAFETY GATES
#  Programmatic enforcement — impossible to skip
# ══════════════════════════════════════════════════════════

class IdentityGate:
    """
    Gate 1: Verify user before any analysis runs.
    WHY: Instructions to 'verify first' have a non-zero failure rate.
         This gate makes it architecturally impossible to skip.
    """
    VERIFIED = {
        "user_001": {"name": "Dharni", "tier": "premium"},
        "user_002": {"name": "Guest",  "tier": "basic"}
    }
    def verify(self, user_id):
        if user_id not in self.VERIFIED:
            return {"verified": False, "isError": True,
                    "errorCategory": "permission", "isRetryable": False,
                    "message": f"User {user_id} not found"}
        return {"verified": True, "user": self.VERIFIED[user_id]}

class DataValidationGate:
    """
    Gate 2: Validate data before passing to agents.
    WHY: Garbage in = garbage out. Gate ensures all agents
         receive clean, valid data to work with.
    """
    def validate(self, ticker):
        try:
            info = yf.Ticker(ticker).fast_info
            if not info.last_price:
                return {"valid": False, "isError": True,
                        "errorCategory": "validation", "isRetryable": True,
                        "message": f"No price data for {ticker}"}
            return {"valid": True, "ticker": ticker,
                    "price": round(info.last_price, 2),
                    "day_high": round(info.day_high, 2),
                    "day_low": round(info.day_low, 2),
                    "volume": int(info.last_volume)}
        except Exception as e:
            return {"valid": False, "isError": True,
                    "errorCategory": "transient", "isRetryable": True,
                    "message": str(e)}

class SynthesisGate:
    """
    Gate 3: Block synthesis if any agent failed.
    WHY: A recommendation based on incomplete analysis is worse
         than no recommendation. This gate enforces completeness.
    """
    def check(self, results):
        failed = [t for t, r in results.items() if r.get("isError")]
        if failed:
            return {"approved": False, "isError": True,
                    "errorCategory": "business", "isRetryable": False,
                    "message": f"Agents failed for: {failed}. Cannot synthesise."}
        return {"approved": True}

# ══════════════════════════════════════════════════════════
#  DECISION 4 — STRUCTURED ERROR HANDLING
#  Give the coordinator enough to recover without you
# ══════════════════════════════════════════════════════════

def make_error(category, message, retryable=False, partial=None):
    """
    Every failure returns a structured object — not a raw exception.
    WHY: The coordinator needs to know:
         - WHAT failed (errorCategory)
         - WHETHER to retry (isRetryable)
         - WHAT succeeded (partialResults)
         Without this, the coordinator is flying blind.
    """
    return {
        "isError":       True,
        "errorCategory": category,   # transient | validation | business | permission
        "isRetryable":   retryable,  # True = retry · False = stop and escalate
        "message":       message,
        "partialResults": partial
    }

# ══════════════════════════════════════════════════════════
#  DECISION 1 — AGENTIC LOOP
#  stop_reason drives termination — not iteration caps
# ══════════════════════════════════════════════════════════

def run_agent_loop(system_prompt, user_message, tools, execute_fn, agent_name, color):
    """
    The agentic loop — correct implementation.
    WHY stop_reason and NOT iteration caps:
      - stop_reason = "tool_use"  → model needs a tool, loop continues
      - stop_reason = "end_turn"  → model is done, return response
      - Iteration caps would terminate mid-task arbitrarily
    """
    messages = [{"role": "user", "content": user_message}]
    iteration = 0

    while True:
        iteration += 1
        response = client.messages.create(
            model="claude-opus-4-5",
            max_tokens=800,
            system=system_prompt,
            tools=tools,
            messages=messages
        )

        # ✅ CORRECT: stop_reason decides what happens next
        if response.stop_reason == "end_turn":
            # Task complete — extract and return text response
            for block in response.content:
                if hasattr(block, "text"):
                    return {"success": True, "result": block.text}
            return make_error("business", "No text in response", retryable=False)

        if response.stop_reason == "tool_use":
            # Tool needed — execute it and append result to history
            messages.append({"role": "assistant", "content": response.content})
            tool_results = []
            for block in response.content:
                if block.type == "tool_use":
                    result = execute_fn(block.name, block.input)
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": result
                    })
            messages.append({"role": "user", "content": tool_results})

        # Safety cap — only as a backstop, not primary mechanism
        if iteration > 10:
            return make_error("transient", "Max iterations reached", retryable=True)

# ══════════════════════════════════════════════════════════
#  DECISION 2 — SPECIALIST AGENTS
#  One job each — isolated context — parallel execution
# ══════════════════════════════════════════════════════════

# Tools — each agent gets ONLY the tools it needs
# WHY: Giving an agent 15 tools degrades selection accuracy significantly
#      Each agent gets exactly the tools its role requires

price_tools = [{
    "name": "get_price",
    "description": "Fetches current stock price, day high/low and volume. Use for real-time price data ONLY. NOT for news or sentiment.",
    "input_schema": {"type": "object", "properties": {"ticker": {"type": "string"}}, "required": ["ticker"]}
}]

news_tools = [{
    "name": "get_news",
    "description": "Fetches recent news headlines for sentiment analysis ONLY. Do NOT use for price data.",
    "input_schema": {"type": "object", "properties": {"ticker": {"type": "string"}}, "required": ["ticker"]}
}]

def execute_price(name, inp):
    """Price agent tool executor"""
    t = yf.Ticker(inp["ticker"]); i = t.fast_info
    return json.dumps({
        "ticker": inp["ticker"],
        "current_price": round(i.last_price, 2),
        "day_high": round(i.day_high, 2),
        "day_low": round(i.day_low, 2),
        "volume": int(i.last_volume)
    })

def execute_news(name, inp):
    """News agent tool executor"""
    t = yf.Ticker(inp["ticker"])
    headlines = [n.get("content", {}).get("title", "") for n in t.news[:3]]
    return json.dumps({"ticker": inp["ticker"], "headlines": headlines})

def price_agent(ticker, validated_data):
    """
    SPECIALIST AGENT 1 — Price Analysis
    Single responsibility: analyse price data only
    Context: receives validated data from coordinator (not shared memory)
    """
    agent_log("PRICE", C.BLUE, f"Analysing {ticker}...")
    result = run_agent_loop(
        system_prompt="You are a stock price analyst. Analyse price data only. Return a concise 2-sentence summary.",
        user_message=f"Analyse price data for {ticker}. Validated data: {json.dumps(validated_data)}",
        tools=price_tools,
        execute_fn=execute_price,
        agent_name="PRICE",
        color=C.BLUE
    )
    if result.get("success"):
        agent_log("PRICE", C.GREEN, f"✓ {ticker} complete")
    else:
        agent_log("PRICE", C.RED, f"✗ {ticker} failed: {result.get('message')}")
    return result

def news_agent(ticker, price_context):
    """
    SPECIALIST AGENT 2 — News & Sentiment
    Single responsibility: news sentiment only
    Context: receives price context EXPLICITLY from coordinator
    WHY explicit: subagents have NO shared memory — they only know what coordinator tells them
    """
    agent_log("NEWS ", C.PURPLE, f"Analysing {ticker}...")
    result = run_agent_loop(
        system_prompt="You are a financial news analyst. Analyse news sentiment only. Return a concise 2-sentence summary.",
        user_message=f"Get news for {ticker}. Price context from coordinator: {price_context[:300] if price_context else 'unavailable'}",
        tools=news_tools,
        execute_fn=execute_news,
        agent_name="NEWS",
        color=C.PURPLE
    )
    if result.get("success"):
        agent_log("NEWS ", C.GREEN, f"✓ {ticker} complete")
    else:
        agent_log("NEWS ", C.RED, f"✗ {ticker} failed: {result.get('message')}")
    return result

# ══════════════════════════════════════════════════════════
#  THE COORDINATOR — Hub and Spoke
#  Manages everything · Never does the analysis itself
# ══════════════════════════════════════════════════════════

def coordinator(tickers, user_id="user_001"):
    """
    The coordinator — hub of the hub-and-spoke architecture.

    WHAT IT DOES:
    1. Runs gates before any work starts
    2. Delegates to specialist agents (never analyses itself)
    3. Passes context explicitly to each agent
    4. Handles structured errors from every step
    5. Synthesises the final output

    WHY A COORDINATOR:
    - Subagents have no shared memory — coordinator manages all communication
    - Single place to handle failures, retries, and escalation
    - Without it: agents make assumptions, failures cascade silently
    """

    banner("MULTI-AGENT STOCK ANALYST", C.ORANGE)
    print(f"  {C.BOLD}Tickers:{C.RESET}  {', '.join(tickers)}")
    print(f"  {C.BOLD}User:{C.RESET}     {user_id}")
    print(f"  {C.DIM}Architecture: Coordinator + {len(tickers)*2} specialist agents{C.RESET}\n")

    # ── DECISION 3: GATE 1 — Identity ────────────────────
    decision(3, "SAFETY GATES", C.YELLOW)
    gate(1, "Identity Verification")
    id_gate = IdentityGate()
    identity = id_gate.verify(user_id)
    if not identity["verified"]:
        # DECISION 4: Structured error — permission category, not retryable
        blocked(f"{identity['message']} [{identity['errorCategory']}]")
        return identity
    passed(f"Welcome {identity['user']['name']} ({identity['user']['tier']})")

    # ── DECISION 3: GATE 2 — Data Validation ─────────────
    gate(2, "Data Validation")
    data_gate = DataValidationGate()
    validated = {}
    for ticker in tickers:
        result = data_gate.validate(ticker)
        if not result["valid"]:
            # DECISION 4: transient or validation error — may be retryable
            warn(f"{ticker}: {result['message']} [retryable: {result['isRetryable']}]")
        else:
            validated[ticker] = result
            passed(f"{ticker} @ ${result['price']} — data valid")

    if not validated:
        return make_error("validation", "No valid tickers to analyse", retryable=False)

    # ── DECISION 2: SPECIALIST AGENTS — parallel ──────────
    decision(2, "SPECIALIST AGENTS — PARALLEL EXECUTION", C.CYAN)
    print(f"  {C.DIM}Subagents have no shared memory.")
    print(f"  Context passed explicitly by coordinator.{C.RESET}\n")

    # Phase 1 — Price agents (all tickers simultaneously)
    section("PHASE 1 — Price agents running in parallel", C.BLUE)
    t0 = time.time()
    with concurrent.futures.ThreadPoolExecutor() as ex:
        price_futures = {
            ticker: ex.submit(price_agent, ticker, validated.get(ticker, {}))
            for ticker in validated
        }
        price_results = {t: f.result() for t, f in price_futures.items()}
    t1 = time.time()
    ok(f"All price agents complete ({t1-t0:.1f}s)\n")

    # Phase 2 — News agents (all tickers simultaneously)
    # NOTE: price context passed EXPLICITLY — not shared memory
    section("PHASE 2 — News agents running in parallel", C.PURPLE)
    t2 = time.time()
    with concurrent.futures.ThreadPoolExecutor() as ex:
        news_futures = {
            ticker: ex.submit(
                news_agent,
                ticker,
                price_results[ticker].get("result", "") # explicit context passing
            )
            for ticker in validated
        }
        news_results = {t: f.result() for t, f in news_futures.items()}
    t3 = time.time()
    ok(f"All news agents complete ({t3-t2:.1f}s)\n")

    # ── DECISION 3: GATE 3 — Synthesis Gate ──────────────
    gate(3, "Synthesis Gate — all agents must succeed")
    synth_gate = SynthesisGate()

    # Check for errors in agent results
    all_results = {**price_results, **news_results}
    error_check = {
        t: r for t, r in all_results.items() if r.get("isError")
    }
    gate_result = synth_gate.check(error_check if error_check else
                                    {t: {"success": True} for t in validated})
    if not gate_result["approved"]:
        # DECISION 4: business error — recommendation blocked
        blocked(f"{gate_result['message']}")
        return gate_result
    passed("All agents returned valid results — proceeding to synthesis")

    # ── DECISION 1: COORDINATOR SYNTHESISES ──────────────
    decision(1, "COORDINATOR SYNTHESIS", C.GREEN)
    print(f"  {C.DIM}Coordinator collects all agent results.")
    print(f"  Never did any analysis itself — only orchestrated.{C.RESET}\n")

    section("PHASE 3 — Coordinator synthesising final report", C.GREEN)

    combined = "\n\n".join([
        f"=== {ticker} ===\n"
        f"PRICE ANALYSIS:\n{price_results[ticker].get('result', 'unavailable')}\n"
        f"NEWS SENTIMENT:\n{news_results[ticker].get('result', 'unavailable')}"
        for ticker in validated
    ])

    synthesis = client.messages.create(
        model="claude-opus-4-5",
        max_tokens=1200,
        messages=[{"role": "user", "content": f"""You are a senior portfolio analyst.
Synthesise these multi-agent analyses into a comparative report.

{combined}

Provide:
1. Individual verdict per stock (2-3 sentences each)
2. Comparative ranking with reasoning
3. One key risk per stock

Keep the total response under 300 words."""}]
    )

    report = synthesis.content[0].text

    # ── FINAL OUTPUT ──────────────────────────────────────
    banner("FINAL SYNTHESIS REPORT", C.GREEN)
    print(report)

    # Summary of architecture decisions used
    print(f"\n{C.DIM}{'─'*58}{C.RESET}")
    print(f"{C.BOLD}  ARCHITECTURE DECISIONS USED IN THIS RUN{C.RESET}")
    print(f"{C.DIM}{'─'*58}{C.RESET}")
    print(f"  {C.YELLOW}Decision 1{C.RESET}  Agentic loop — stop_reason terminated cleanly")
    print(f"  {C.CYAN}Decision 2{C.RESET}  {len(validated)*2} specialist agents ran in parallel")
    print(f"  {C.YELLOW}Decision 3{C.RESET}  3 safety gates enforced programmatically")
    print(f"  {C.PURPLE}Decision 4{C.RESET}  Structured errors throughout — coordinator recovered")
    print(f"{C.DIM}{'─'*58}{C.RESET}\n")

    return {"success": True, "report": report}

# ── ENTRY POINT ───────────────────────────────────────────
if __name__ == "__main__":
    result = coordinator(
        tickers=["AAPL", "MSFT", "GOOGL"],
        user_id="user_001"
    )
