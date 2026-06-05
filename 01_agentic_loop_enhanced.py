"""
DECISION 1 — The Agentic Loop
How the loop actually works: stop_reason drives everything
"""
import anthropic
import yfinance as yf
import json

# ── Terminal colours ──────────────────────────────
class C:
    RESET  = '\033[0m'
    BOLD   = '\033[1m'
    BLUE   = '\033[94m'
    GREEN  = '\033[92m'
    YELLOW = '\033[93m'
    RED    = '\033[91m'
    CYAN   = '\033[96m'
    DIM    = '\033[2m'
    PURPLE = '\033[95m'

def header(title):
    print(f"\n{C.BOLD}{C.BLUE}{'═'*55}{C.RESET}")
    print(f"{C.BOLD}{C.BLUE}  {title}{C.RESET}")
    print(f"{C.BOLD}{C.BLUE}{'═'*55}{C.RESET}\n")

def step(msg):   print(f"{C.CYAN}  →{C.RESET} {msg}")
def ok(msg):     print(f"{C.GREEN}  ✓{C.RESET} {msg}")
def tool(msg):   print(f"{C.YELLOW}  ⚙{C.RESET} {msg}")
def result(msg): print(f"{C.PURPLE}  ↩{C.RESET} {msg}")
def done(msg):   print(f"\n{C.BOLD}{C.GREEN}  ✅ {msg}{C.RESET}\n")
def rule():      print(f"{C.DIM}  {'─'*50}{C.RESET}")

# ─────────────────────────────────────────────────

client = anthropic.Anthropic()

tools = [{
    "name": "get_stock_price",
    "description": "Fetches current stock price and basic info for a given ticker symbol.",
    "input_schema": {
        "type": "object",
        "properties": {
            "ticker": {"type": "string", "description": "Stock ticker e.g. AAPL"}
        },
        "required": ["ticker"]
    }
}]

def execute_tool(tool_name, tool_input):
    if tool_name == "get_stock_price":
        ticker = yf.Ticker(tool_input["ticker"])
        info = ticker.fast_info
        return json.dumps({
            "ticker": tool_input["ticker"],
            "current_price": round(info.last_price, 2),
            "day_high": round(info.day_high, 2),
            "day_low": round(info.day_low, 2),
            "volume": int(info.last_volume)
        })

def run_agent(user_request):
    messages = [{"role": "user", "content": user_request}]
    iteration = 0

    header("DECISION 1 — THE AGENTIC LOOP")
    print(f"  {C.BOLD}Request:{C.RESET} {user_request}\n")
    rule()

    while True:
        iteration += 1
        step(f"Iteration {iteration} — calling Claude...")

        response = client.messages.create(
            model="claude-opus-4-5",
            max_tokens=1000,
            tools=tools,
            messages=messages
        )

        stop = response.stop_reason
        colour = C.GREEN if stop == "end_turn" else C.YELLOW
        print(f"  {colour}stop_reason = \"{stop}\"{C.RESET}")

        if stop == "end_turn":
            done("Agent completed — stop_reason: end_turn")
            for block in response.content:
                if hasattr(block, "text"):
                    return block.text

        if stop == "tool_use":
            messages.append({"role": "assistant", "content": response.content})
            tool_results = []
            for block in response.content:
                if block.type == "tool_use":
                    tool(f"Tool called: {C.BOLD}{block.name}{C.RESET} → {block.input}")
                    res = execute_tool(block.name, block.input)
                    result(f"Result: {res}")
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": res
                    })
            messages.append({"role": "user", "content": tool_results})
            rule()

output = run_agent("Analyze the current stock price of AAPL — is it a good time to trade?")
print(f"\n{C.BOLD}Final response:{C.RESET}\n{output}")

# ── Summary ───────────────────────────────────────
print(f"\n{C.BOLD}{C.BLUE}{'═'*55}{C.RESET}")
print(f"{C.BOLD}  HOW THE LOOP WORKS{C.RESET}")
print(f"{C.BOLD}{C.BLUE}{'═'*55}{C.RESET}")
print(f"  {C.YELLOW}tool_use{C.RESET}  → execute tool, append result, continue")
print(f"  {C.GREEN}end_turn{C.RESET}  → task complete, return response")
print(f"  {C.RED}❌ NEVER{C.RESET}   → use iteration caps or text parsing to stop")
print(f"{C.DIM}  {'─'*50}{C.RESET}\n")
