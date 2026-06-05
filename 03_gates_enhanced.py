"""
DECISION 3 — Safety Gates
Programmatic enforcement: architecturally impossible to skip
"""
import yfinance as yf
from datetime import datetime

class C:
    RESET  = '\033[0m'; BOLD = '\033[1m'; BLUE = '\033[94m'
    GREEN  = '\033[92m'; YELLOW = '\033[93m'; RED = '\033[91m'
    CYAN   = '\033[96m'; DIM = '\033[2m'; PURPLE = '\033[95m'

def header(title):
    print(f"\n{C.BOLD}{C.RED}{'═'*55}{C.RESET}")
    print(f"{C.BOLD}{C.RED}  {title}{C.RESET}")
    print(f"{C.BOLD}{C.RED}{'═'*55}{C.RESET}\n")

def gate(n, name): print(f"\n  {C.BOLD}{C.CYAN}GATE {n}{C.RESET} — {name}")
def blocked(msg):  print(f"  {C.RED}✗ BLOCKED{C.RESET}  {msg}")
def passed(msg):   print(f"  {C.GREEN}✓ PASSED{C.RESET}   {msg}")
def rule():        print(f"{C.DIM}  {'─'*50}{C.RESET}")
def test(n, desc): print(f"\n{C.BOLD}{C.YELLOW}  TEST {n}{C.RESET} — {desc}")

class IdentityGate:
    verified = {"user_001": {"name": "Alice", "tier": "premium"}, "user_002": {"name": "Bob", "tier": "basic"}}
    def verify(self, user_id):
        if user_id not in self.verified:
            return {"verified": False, "isError": True, "errorCategory": "permission", "isRetryable": False, "message": f"User {user_id} not found."}
        return {"verified": True, "user": self.verified[user_id]}

class DataSourceGate:
    def validate(self, ticker):
        try:
            info = yf.Ticker(ticker).fast_info
            if not info.last_price:
                return {"valid": False, "isError": True, "errorCategory": "validation", "isRetryable": True, "message": f"No data for {ticker}"}
            return {"valid": True, "ticker": ticker, "price": info.last_price}
        except Exception as e:
            return {"valid": False, "isError": True, "errorCategory": "transient", "isRetryable": True, "message": str(e)}

class ComplianceGate:
    MAX_TRADE = 10000
    BLOCKED   = ["GME", "AMC"]
    def check(self, ticker, shares, price, tier):
        value = shares * price
        if ticker in self.BLOCKED:
            return {"approved": False, "isError": True, "errorCategory": "business", "isRetryable": False, "message": f"{ticker} is restricted for trading"}
        if value > self.MAX_TRADE:
            return {"approved": False, "isError": True, "errorCategory": "business", "isRetryable": False, "message": f"Trade value ${value:,.2f} exceeds ${self.MAX_TRADE:,.0f} limit"}
        if tier == "basic" and value > 1000:
            return {"approved": False, "isError": True, "errorCategory": "business", "isRetryable": False, "message": f"Basic tier limited to $1,000. Upgrade to premium."}
        return {"approved": True, "trade_value": value}

def execute_gated_trade(user_id, ticker, shares):
    ig = IdentityGate(); dg = DataSourceGate(); cg = ComplianceGate()

    gate(1, "Identity Verification")
    id_result = ig.verify(user_id)
    if not id_result["verified"]:
        blocked(id_result["message"]); return id_result
    passed(f"Welcome {id_result['user']['name']} ({id_result['user']['tier']})")

    gate(2, "Data Source Validation")
    data = dg.validate(ticker)
    if not data["valid"]:
        blocked(data["message"]); return data
    passed(f"{ticker} @ ${data['price']:.2f}")

    gate(3, "Compliance Check")
    comp = cg.check(ticker, shares, data["price"], id_result["user"]["tier"])
    if not comp["approved"]:
        blocked(comp["message"]); return comp
    passed(f"Trade value ${comp['trade_value']:,.2f} approved")

    print(f"\n  {C.BOLD}{C.GREEN}🚀 ALL GATES PASSED — executing trade{C.RESET}")
    return {"success": True, "user": id_result["user"]["name"], "ticker": ticker, "shares": shares, "price": data["price"], "total": comp["trade_value"]}

header("DECISION 3 — SAFETY GATES")
print(f"  {C.BOLD}Principle:{C.RESET}  Instructions fail sometimes. Constraints never do.")
print(f"  {C.BOLD}Pattern:{C.RESET}    3 programmatic gates — each one blocks bad requests\n")
rule()

test(1, "Valid premium user — AAPL × 10")
execute_gated_trade("user_001", "AAPL", 10)

test(2, "Unknown user — should block at Gate 1")
execute_gated_trade("user_999", "AAPL", 10)

test(3, "Restricted stock — should block at Gate 3")
execute_gated_trade("user_001", "GME", 10)

test(4, "Basic user exceeding $1k limit — should block at Gate 3")
execute_gated_trade("user_002", "AAPL", 10)

print(f"\n{C.BOLD}{C.RED}{'═'*55}{C.RESET}")
print(f"{C.BOLD}  ERROR CATEGORIES{C.RESET}")
print(f"{C.BOLD}{C.RED}{'═'*55}{C.RESET}")
print(f"  {C.RED}permission{C.RESET}   → user not authorised")
print(f"  {C.YELLOW}transient{C.RESET}    → retry — temporary failure")
print(f"  {C.CYAN}validation{C.RESET}   → retry — bad input format")
print(f"  {C.PURPLE}business{C.RESET}     → no retry — rule violation\n")
