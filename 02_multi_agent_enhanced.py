"""
DECISION 2 — The Coordinator + Specialist Agents
Hub and spoke architecture with parallel execution
"""
import anthropic
import yfinance as yf
import json
import concurrent.futures
import time

class C:
    RESET  = '\033[0m'; BOLD = '\033[1m'; BLUE = '\033[94m'
    GREEN  = '\033[92m'; YELLOW = '\033[93m'; RED = '\033[91m'
    CYAN   = '\033[96m'; DIM = '\033[2m'; PURPLE = '\033[95m'
    ORANGE = '\033[38;5;208m'

def header(title):
    print(f"\n{C.BOLD}{C.ORANGE}{'═'*55}{C.RESET}")
    print(f"{C.BOLD}{C.ORANGE}  {title}{C.RESET}")
    print(f"{C.BOLD}{C.ORANGE}{'═'*55}{C.RESET}\n")

def agent_log(name, color, msg): print(f"  {color}[{name}]{C.RESET} {msg}")
def rule():  print(f"{C.DIM}  {'─'*50}{C.RESET}")
def done(msg): print(f"\n{C.BOLD}{C.GREEN}  ✅ {msg}{C.RESET}\n")

client = anthropic.Anthropic()

price_tools = [{"name": "get_stock_price", "description": "Fetches current stock price, day high/low and volume. Use for real-time price data ONLY.", "input_schema": {"type": "object", "properties": {"ticker": {"type": "string"}}, "required": ["ticker"]}}]
news_tools  = [{"name": "get_stock_news",  "description": "Fetches recent news headlines. Use for sentiment analysis ONLY. Do NOT use for price data.", "input_schema": {"type": "object", "properties": {"ticker": {"type": "string"}}, "required": ["ticker"]}}]

def execute_price_tool(name, inp):
    t = yf.Ticker(inp["ticker"]); i = t.fast_info
    return json.dumps({"ticker": inp["ticker"], "current_price": round(i.last_price,2), "day_high": round(i.day_high,2), "day_low": round(i.day_low,2), "volume": int(i.last_volume)})

def execute_news_tool(name, inp):
    t = yf.Ticker(inp["ticker"]); news = t.news[:3]
    headlines = [{"title": n.get("content",{}).get("title","No title")} for n in news]
    return json.dumps({"ticker": inp["ticker"], "headlines": headlines})

def run_agent(system_prompt, user_message, tools, execute_fn):
    messages = [{"role": "user", "content": user_message}]
    while True:
        response = client.messages.create(model="claude-opus-4-5", max_tokens=800, system=system_prompt, tools=tools, messages=messages)
        if response.stop_reason == "end_turn":
            for block in response.content:
                if hasattr(block, "text"): return block.text
        if response.stop_reason == "tool_use":
            messages.append({"role": "assistant", "content": response.content})
            results = []
            for block in response.content:
                if block.type == "tool_use":
                    res = execute_fn(block.name, block.input)
                    results.append({"type": "tool_result", "tool_use_id": block.id, "content": res})
            messages.append({"role": "user", "content": results})

def price_agent(ticker):
    agent_log("PRICE AGENT", C.BLUE, f"Analyzing {ticker}...")
    result = run_agent("You are a stock price analyst. Fetch and return concise price data only.", f"Get current price data for {ticker}", price_tools, execute_price_tool)
    agent_log("PRICE AGENT", C.GREEN, f"✓ {ticker} complete")
    return result

def news_agent(ticker, price_context):
    agent_log("NEWS AGENT", C.PURPLE, f"Analyzing {ticker}...")
    result = run_agent("You are a financial news analyst. Analyse news sentiment. Price context will be provided.", f"Get news for {ticker}. Price context: {price_context[:200]}", news_tools, execute_news_tool)
    agent_log("NEWS AGENT", C.GREEN, f"✓ {ticker} complete")
    return result

def coordinator(tickers):
    header("DECISION 2 — COORDINATOR + SPECIALIST AGENTS")

    print(f"  {C.BOLD}Architecture:{C.RESET} Hub-and-spoke")
    print(f"  {C.BOLD}Tickers:{C.RESET}      {', '.join(tickers)}")
    print(f"  {C.BOLD}Key rule:{C.RESET}     Subagents have NO shared memory\n")
    rule()

    # Phase 1 — parallel price agents
    print(f"\n  {C.BOLD}{C.BLUE}PHASE 1{C.RESET} — Price agents running in parallel...\n")
    t0 = time.time()
    with concurrent.futures.ThreadPoolExecutor() as ex:
        price_futures = {tk: ex.submit(price_agent, tk) for tk in tickers}
        price_results = {tk: f.result() for tk, f in price_futures.items()}
    t1 = time.time()
    print(f"\n  {C.GREEN}✓ All price agents complete{C.RESET} {C.DIM}({t1-t0:.1f}s){C.RESET}")
    rule()

    # Phase 2 — parallel news agents
    print(f"\n  {C.BOLD}{C.PURPLE}PHASE 2{C.RESET} — News agents running in parallel...\n")
    t2 = time.time()
    with concurrent.futures.ThreadPoolExecutor() as ex:
        news_futures = {tk: ex.submit(news_agent, tk, price_results[tk]) for tk in tickers}
        news_results = {tk: f.result() for tk, f in news_futures.items()}
    t3 = time.time()
    print(f"\n  {C.GREEN}✓ All news agents complete{C.RESET} {C.DIM}({t3-t2:.1f}s){C.RESET}")
    rule()

    # Phase 3 — coordinator synthesises
    print(f"\n  {C.BOLD}{C.ORANGE}PHASE 3{C.RESET} — Coordinator synthesising all results...\n")
    combined = "\n\n".join([f"=== {tk} ===\nPRICE:\n{price_results[tk]}\nNEWS:\n{news_results[tk]}" for tk in tickers])
    synthesis = client.messages.create(model="claude-opus-4-5", max_tokens=1000, messages=[{"role": "user", "content": f"Synthesise these analyses into a comparative portfolio recommendation:\n\n{combined}\n\nProvide: individual verdict per stock, comparative ranking, allocation suggestion."}])
    done("Coordinator synthesis complete")
    return synthesis.content[0].text

result = coordinator(["AAPL", "MSFT", "GOOGL"])
print(f"{C.BOLD}SYNTHESIS REPORT:{C.RESET}\n{result}")

print(f"\n{C.BOLD}{C.ORANGE}{'═'*55}{C.RESET}")
print(f"{C.BOLD}  KEY TAKEAWAYS{C.RESET}")
print(f"{C.BOLD}{C.ORANGE}{'═'*55}{C.RESET}")
print(f"  {C.BLUE}Coordinator{C.RESET}  → orchestrates, never does the work itself")
print(f"  {C.PURPLE}Subagents{C.RESET}    → one job each, isolated context")
print(f"  {C.GREEN}Parallel{C.RESET}     → all agents run simultaneously")
print(f"  {C.YELLOW}Context{C.RESET}      → passed explicitly, never inherited\n")
