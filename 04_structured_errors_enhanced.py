"""
DECISION 4 — Structured Error Handling
Give the coordinator enough to recover without you watching
"""
import anthropic
import yfinance as yf
import json

class C:
    RESET  = '\033[0m'; BOLD = '\033[1m'; BLUE = '\033[94m'
    GREEN  = '\033[92m'; YELLOW = '\033[93m'; RED = '\033[91m'
    CYAN   = '\033[96m'; DIM = '\033[2m'; PURPLE = '\033[95m'

def header(title):
    print(f"\n{C.BOLD}{C.PURPLE}{'═'*55}{C.RESET}")
    print(f"{C.BOLD}{C.PURPLE}  {title}{C.RESET}")
    print(f"{C.BOLD}{C.PURPLE}{'═'*55}{C.RESET}\n")

def rule():       print(f"{C.DIM}  {'─'*50}{C.RESET}")
def test(n, d):   print(f"\n{C.BOLD}{C.YELLOW}  TEST {n}{C.RESET} — {d}")
def retrying(msg): print(f"  {C.YELLOW}↻ Retrying{C.RESET}  {msg}")
def fixed(msg):   print(f"  {C.GREEN}✓ Fixed{C.RESET}     {msg}")
def blocked(msg): print(f"  {C.RED}✗ Blocked{C.RESET}   {msg}")
def ok(msg):      print(f"  {C.GREEN}✓{C.RESET} {msg}")

client = anthropic.Anthropic()

rec_tool = {
    "name": "record_recommendation",
    "description": "Records a structured stock trading recommendation.",
    "input_schema": {
        "type": "object",
        "properties": {
            "ticker":           {"type": "string"},
            "classification":   {"type": "string", "enum": ["STRONG_BUY","BUY","HOLD","AVOID","STRONG_AVOID"]},
            "confidence":       {"type": "string", "enum": ["HIGH","MEDIUM","LOW"]},
            "price_position":   {"type": "number"},
            "volume":           {"type": "integer"},
            "justification":    {"type": "string"},
            "current_price":    {"type": ["number","null"]},
            "key_risk":         {"type": ["string","null"]}
        },
        "required": ["ticker","classification","confidence","price_position","volume","justification","current_price"]
    }
}

def validate(result):
    errors = []
    if result["classification"] == "STRONG_BUY":
        if result["price_position"] > 20:
            errors.append(f"STRONG_BUY needs price <= 20% but got {result['price_position']}%")
        if result["volume"] < 35_000_000:
            errors.append(f"STRONG_BUY needs volume > 35M but got {result['volume']:,}")
    if result.get("current_price") is None:
        errors.append("MISSING_DATA: current_price is null — absent data, cannot retry")
    return len(errors) == 0, errors

def is_retryable(errors):
    return not any("MISSING_DATA" in e for e in errors)

def get_recommendation(data, retry_context=""):
    prompt = f"""Analyze {data['ticker']} and record recommendation.
Criteria:
STRONG_BUY: bottom 20% AND volume > 35M
BUY: bottom 30% OR volume > 35M
HOLD: middle 40%
AVOID: top 30% AND volume declining
STRONG_AVOID: top 20% AND volume < 20M

Data:
- Price position: {data['price_position']}%
- Volume: {data['volume']:,}
- Current price: {data.get('current_price','UNAVAILABLE')}"""
    if retry_context:
        prompt += f"\n\nPREVIOUS ATTEMPT FAILED:\n{retry_context}\nPlease correct."
    response = client.messages.create(
        model="claude-opus-4-5", max_tokens=400,
        tools=[rec_tool], tool_choice={"type":"tool","name":"record_recommendation"},
        messages=[{"role":"user","content":prompt}]
    )
    for block in response.content:
        if block.type == "tool_use": return block.input
    return None

def analyze_with_retry(data, max_retries=3):
    print(f"\n  {C.BOLD}Ticker:{C.RESET} {data['ticker']}  {C.BOLD}Position:{C.RESET} {data['price_position']}%  {C.BOLD}Volume:{C.RESET} {data['volume']:,}")
    rule()
    for attempt in range(1, max_retries + 1):
        print(f"  {C.DIM}Attempt {attempt}...{C.RESET}", end=" ")
        result = get_recommendation(data)
        valid, errors = validate(result, )
        if valid:
            ok(f"Valid → {C.BOLD}{result['classification']}{C.RESET} ({result['confidence']})")
            return result, "success" if attempt == 1 else "retried"
        print(f"{C.RED}invalid{C.RESET}")
        for e in errors: print(f"    {C.RED}✗{C.RESET} {e}")
        if not is_retryable(errors):
            blocked("Non-retryable — absent data, stopping immediately")
            return result, "non_retryable"
        retry_context = f"Classification: {result['classification']}\nErrors: {errors}"
        retrying("Sending specific errors back to model...")
        result = get_recommendation(data, retry_context)
        valid, errors = validate(result)
        if valid:
            fixed(f"{C.BOLD}{result['classification']}{C.RESET} — corrected on retry")
            return result, "retried"
    return result, "max_retries"

header("DECISION 4 — STRUCTURED ERROR HANDLING")
print(f"  {C.BOLD}Key insight:{C.RESET}  Coordinator needs structured errors to decide what to do next.")
print(f"  {C.BOLD}Rule:{C.RESET}         Retryable = format error. Non-retryable = absent data.\n")

test(1, "Wrong classification — retryable, model should fix it")
analyze_with_retry({"ticker":"TEST_HIGH","price_position":95.0,"volume":15_000_000,"current_price":150.00})

test(2, "Missing price data — non-retryable, stop immediately")
analyze_with_retry({"ticker":"TEST_NULL","price_position":45.0,"volume":25_000_000,"current_price":None})

test(3, "Real stock — AAPL")
info = yf.Ticker("AAPL").fast_info
day_range = info.day_high - info.day_low
pos = (info.last_price - info.day_low) / day_range * 100
analyze_with_retry({"ticker":"AAPL","price_position":round(pos,1),"volume":int(info.last_volume),"current_price":round(info.last_price,2)})

print(f"\n{C.BOLD}{C.PURPLE}{'═'*55}{C.RESET}")
print(f"{C.BOLD}  STRUCTURED ERROR FIELDS{C.RESET}")
print(f"{C.BOLD}{C.PURPLE}{'═'*55}{C.RESET}")
print(f"  {C.CYAN}errorCategory{C.RESET}  transient | validation | business | permission")
print(f"  {C.GREEN}isRetryable{C.RESET}    true → retry  |  false → stop")
print(f"  {C.YELLOW}partialResults{C.RESET} what succeeded before the failure")
print(f"  {C.PURPLE}message{C.RESET}        human-readable, coordinator can act on it\n")
