#!/usr/bin/env python3
"""
Purrion Auto-Daily — Human-like Full HTTP
Multi-account support via auth.txt
Random delays, jitter, realistic timing, UA rotation.
"""
import json, time, sys, os, random, requests
from datetime import datetime

BASE = "https://purrion.io"
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
AUTH_FILE = os.path.join(SCRIPT_DIR, "auth.txt")
SESSION_DIR = os.path.join(SCRIPT_DIR, "sessions")

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:126.0) Gecko/20100101 Firefox/126.0",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.4 Safari/605.1.15",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Ubuntu; Linux x86_64; rv:127.0) Gecko/20100101 Firefox/127.0",
]

TW_BEARER = "AAAAAAAAAAAAAAAAAAAAANRILgAAAAAAnNwIzUejRCOuH5E6I8xnZz4puTs%3D1Zv7ttfk8LF81IUq16cHjhLTvJu4FA33AGWWjCpTnA"

os.makedirs(SESSION_DIR, exist_ok=True)

def log(msg, prefix=""):
    ts = datetime.now().strftime("%H:%M:%S")
    p = f"[{prefix}] " if prefix else ""
    print(f"[{ts}] {p}{msg}")

def human_delay(min_s=1.0, max_s=3.0):
    base = random.uniform(min_s, max_s)
    jitter = random.gauss(0, 0.3)
    delay = max(0.5, base + jitter)
    time.sleep(delay)

def typing_delay():
    time.sleep(random.uniform(0.5, 2.0))

def scroll_delay():
    time.sleep(random.uniform(2.0, 5.0))

def load_accounts():
    """Load accounts from auth.txt. Format: auth_token:ct0 (one per line)."""
    if not os.path.exists(AUTH_FILE):
        log(f"auth.txt not found at {AUTH_FILE}")
        return []
    accounts = []
    with open(AUTH_FILE) as f:
        for i, line in enumerate(f, 1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split(":")
            if len(parts) >= 2:
                accounts.append({
                    "auth_token": parts[0].strip(),
                    "ct0": parts[1].strip(),
                    "idx": i,
                })
    return accounts

def session_file(idx):
    return os.path.join(SESSION_DIR, f"session_{idx}.json")

def load_session(idx):
    path = session_file(idx)
    if not os.path.exists(path):
        return None
    with open(path) as f:
        return json.load(f)

def save_session(idx, cookies_dict):
    path = session_file(idx)
    with open(path, "w") as f:
        json.dump({"cookies": cookies_dict, "updated": datetime.now().strftime("%Y-%m-%d %H:%M")}, f, indent=2)

def make_session():
    s = requests.Session()
    s.headers.update({
        "User-Agent": random.choice(USER_AGENTS),
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "en-US,en;q=0.9",
        "Accept-Encoding": "gzip, deflate, br",
        "Connection": "keep-alive",
        "Sec-Fetch-Dest": "empty",
        "Sec-Fetch-Mode": "cors",
        "Sec-Fetch-Site": "same-origin",
    })
    return s

def add_cookies(s, cookies_dict):
    for name, value in cookies_dict.items():
        s.cookies.set(name, value, domain="purrion.io", path="/")

def api_headers():
    return {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "Origin": BASE,
        "Referer": f"{BASE}/",
        "X-Requested-With": "XMLHttpRequest",
    }

def refresh_auth(account, idx):
    """Re-auth via Twitter OAuth with human-like delays."""
    import urllib.parse
    prefix = f"#{idx}"
    log("Session expired, logging in...", prefix)
    human_delay(1.5, 3.0)

    CT0 = account["ct0"]
    AT = account["auth_token"]

    TW_HEADERS = {
        "authorization": f"Bearer {TW_BEARER}",
        "x-csrf-token": CT0,
        "x-twitter-auth-type": "OAuth2Session",
        "x-twitter-active-user": "yes",
        "content-type": "application/json",
        "User-Agent": random.choice(USER_AGENTS),
        "Referer": "https://x.com/i/oauth2/authorize",
        "Origin": "https://x.com",
    }
    TW_COOKIES = {"ct0": CT0, "auth_token": AT}

    s = make_session()

    log("  Opening site...", prefix)
    try:
        s.get(BASE, headers={"Accept": "text/html"}, timeout=15)
    except:
        pass
    human_delay(2.0, 4.0)

    log("  Getting auth token...", prefix)
    r = s.get(f"{BASE}/api/auth/csrf", timeout=15)
    if r.status_code != 200:
        log(f"  CSRF failed: {r.status_code}", prefix)
        return None
    csrf = r.json()["csrfToken"]
    human_delay(1.0, 2.5)

    log("  Connecting Twitter...", prefix)
    r = s.post(f"{BASE}/api/auth/signin/twitter",
        data={"csrfToken": csrf, "callbackUrl": f"{BASE}/", "json": "true"},
        allow_redirects=False, timeout=15)
    if r.status_code not in (302, 303):
        log(f"  Signin failed: {r.status_code}", prefix)
        return None
    oauth_url = r.headers.get("location", "")
    human_delay(2.0, 4.0)

    log("  Approving Twitter OAuth...", prefix)
    parsed = urllib.parse.urlparse(oauth_url)
    params = urllib.parse.parse_qs(parsed.query)
    oauth_params = {
        "client_id": params["client_id"][0],
        "code_challenge": params["code_challenge"][0],
        "code_challenge_method": params.get("code_challenge_method", ["S256"])[0],
        "redirect_uri": params["redirect_uri"][0],
        "response_type": params["response_type"][0],
        "scope": params["scope"][0],
        "state": params["state"][0],
    }

    human_delay(1.5, 3.0)
    r = requests.get("https://x.com/i/api/2/oauth2/authorize",
        headers=TW_HEADERS, cookies=TW_COOKIES, params=oauth_params, timeout=15)
    if r.status_code != 200:
        log(f"  Twitter auth failed: {r.status_code}", prefix)
        return None
    auth_code = r.json().get("auth_code")

    human_delay(2.0, 4.0)
    r2 = requests.post("https://x.com/i/api/2/oauth2/authorize",
        headers=TW_HEADERS, cookies=TW_COOKIES,
        json={"approval": True, "code": auth_code}, timeout=15)
    if r2.status_code != 200:
        log(f"  Twitter approve failed: {r2.status_code}", prefix)
        return None
    callback_url = r2.json().get("redirect_uri")

    human_delay(1.5, 3.0)
    log("  Redirecting back...", prefix)
    r = s.get(callback_url, allow_redirects=True, timeout=15)
    if r.status_code != 200:
        log(f"  Callback failed: {r.status_code}", prefix)
        return None

    cookies_dict = {c.name: c.value for c in s.cookies}
    save_session(idx, cookies_dict)
    log("  Logged in!", prefix)
    return cookies_dict

def get_session(account, idx):
    prefix = f"#{idx}"
    data = load_session(idx)
    if data and data.get("cookies"):
        s = make_session()
        add_cookies(s, data["cookies"])
        r = s.get(f"{BASE}/api/game/state", headers=api_headers(), timeout=15)
        if r.status_code == 200:
            state = r.json().get("state")
            if state:
                log(f"Welcome back, {state.get('handle')}!", prefix)
                return s, state

    cookies = refresh_auth(account, idx)
    if not cookies:
        return None, None
    s = make_session()
    add_cookies(s, cookies)
    human_delay(1.0, 2.0)
    r = s.get(f"{BASE}/api/game/state", headers=api_headers(), timeout=15)
    if r.status_code == 200:
        state = r.json().get("state")
        if state:
            return s, state
    log("Failed to get valid session", prefix)
    return None, None

def action(s, payload):
    typing_delay()
    r = s.post(f"{BASE}/api/game/action", headers=api_headers(), json=payload, timeout=15)
    resp = r.json() if r.status_code == 200 else {}
    return r.status_code, resp

def get_box_status(s):
    scroll_delay()
    r = s.get(f"{BASE}/api/game/box-status", headers=api_headers(), timeout=15)
    if r.status_code != 200:
        return None
    return r.json().get("boxStatus")

def browse_state(s):
    scroll_delay()
    r = s.get(f"{BASE}/api/game/state", headers=api_headers(), timeout=15)
    if r.status_code == 200:
        return r.json().get("state", {})
    return {}

def run_daily_for_account(account, idx):
    """Run daily routine for one account."""
    prefix = f"#{idx}"
    log("=" * 55, prefix)
    log("Purrion Daily Care", prefix)
    log("=" * 55, prefix)

    human_delay(1.0, 3.0)
    s, state = get_session(account, idx)
    if not s or not state:
        log("Cannot login. Skipping.", prefix)
        return False

    p = state.get("purrion", {})
    if not p:
        log("No Purrion found! Skipping.", prefix)
        return False

    human_delay(2.0, 4.0)
    log(f"{p.get('name')} | stage: {p.get('stage')} | coins: {p.get('coins')}", prefix)
    log(f"eat: {p.get('eat')} | play: {p.get('play')} | careDays: {p.get('careDays')}", prefix)
    if p.get("sick"):
        log("WARNING: Purrion is sick!", prefix)

    tasks = {t["id"]: t["status"] for t in state.get("tasks", [])}

    # 1. DAILY CHECK
    human_delay(2.0, 4.0)
    if tasks.get("daily-check") == "available":
        log("Checking in...", prefix)
        human_delay(1.5, 3.0)
        status, resp = action(s, {"type": "completeTask", "id": "daily-check"})
        if resp.get("ok"):
            coins = resp.get("state", {}).get("purrion", {}).get("coins", "?")
            log(f"  Checked in! +10 coins (total: {coins})", prefix)
        else:
            log(f"  Failed: {resp.get('error', status)}", prefix)
    else:
        log("Already checked in today", prefix)

    # 2. OPEN BOX
    human_delay(3.0, 6.0)
    log("Checking lucky box...", prefix)
    box = get_box_status(s)
    if box:
        log(f"  window: {box.get('phase')} | claimed: {box.get('claimed')}/{box.get('cap')}", prefix)
        if box.get("canClaim") and not box.get("userClaimedThisWindow"):
            human_delay(2.0, 4.0)
            log("  Opening box...", prefix)
            human_delay(1.5, 3.0)
            status, resp = action(s, {"type": "box"})
            if resp.get("ok"):
                new_coins = resp.get("state", {}).get("purrion", {}).get("coins", "?")
                log(f"  Box opened! Coins: {new_coins}", prefix)
            else:
                log(f"  {resp.get('error', status)}", prefix)
        elif box.get("userClaimedThisWindow"):
            log("  Already claimed this window", prefix)
        else:
            log("  Box not ready yet", prefix)
    else:
        log("  Could not check box", prefix)

    # Refresh state
    state = browse_state(s)
    p = state.get("purrion", {})
    coins = p.get("coins", 0)
    eat = p.get("eat", 0)
    play = p.get("play", 0)
    sick = p.get("sick", False)

    log(f"Status: eat={eat} play={play} coins={coins}", prefix)

    # 3. HEAL IF SICK
    if sick:
        human_delay(2.0, 4.0)
        log("Purrion is sick! Buying elixir...", prefix)
        human_delay(1.5, 3.0)
        status, resp = action(s, {"type": "buy", "itemId": "elixir"})
        if resp.get("ok"):
            human_delay(1.0, 2.5)
            log("  Using elixir...", prefix)
            status, resp = action(s, {"type": "heal", "entryId": "elixir"})
            if resp.get("ok"):
                log("  Healed!", prefix)
                state = browse_state(s)
                p = state.get("purrion", {})
                coins = p.get("coins", 0)
            else:
                log(f"  Heal failed: {resp.get('error')}", prefix)
        else:
            log(f"  Buy failed: {resp.get('error')}", prefix)

    # 4. FEED
    human_delay(2.0, 4.0)
    if eat < 3 and coins >= 4:
        if coins >= 14 and random.random() > 0.3:
            food, name = "sushi", "Sushi"
        elif coins >= 7 and random.random() > 0.4:
            food, name = "meat", "Meat"
        else:
            food, name = "fish", "Fish"

        log(f"Buying {name}...", prefix)
        human_delay(1.5, 3.0)
        status, resp = action(s, {"type": "buy", "itemId": food})
        if resp.get("ok"):
            human_delay(2.0, 4.0)
            log(f"  Feeding {p.get('name')}...", prefix)
            human_delay(1.0, 2.5)
            status, resp = action(s, {"type": "feed", "entryId": food})
            if resp.get("ok"):
                new_p = resp.get("state", {}).get("purrion", {})
                log(f"  Yum! eat: {new_p.get('eat')} | coins: {new_p.get('coins')}", prefix)
            else:
                log(f"  Feed failed: {resp.get('error')}", prefix)
        else:
            log(f"  Buy failed: {resp.get('error')}", prefix)
    elif eat >= 3:
        log("Eat bar is good (>= 3)", prefix)

    # 5. PLAY
    human_delay(3.0, 6.0)
    state = browse_state(s)
    p = state.get("purrion", {})
    coins = p.get("coins", 0)
    play = p.get("play", 0)

    if play < 3 and coins >= 4:
        if coins >= 14 and random.random() > 0.3:
            toy, name = "laser", "Laser Pointer"
        elif coins >= 7 and random.random() > 0.4:
            toy, name = "feather", "Feather"
        else:
            toy, name = "yarn", "Yarn Ball"

        log(f"Buying {name}...", prefix)
        human_delay(1.5, 3.0)
        status, resp = action(s, {"type": "buy", "itemId": toy})
        if resp.get("ok"):
            human_delay(2.0, 4.0)
            log(f"  Playing with {p.get('name')}...", prefix)
            human_delay(1.5, 3.5)
            status, resp = action(s, {"type": "play", "entryId": toy})
            if resp.get("ok"):
                new_p = resp.get("state", {}).get("purrion", {})
                log(f"  Fun! play: {new_p.get('play')} | coins: {new_p.get('coins')}", prefix)
            else:
                log(f"  Play failed: {resp.get('error')}", prefix)
        else:
            log(f"  Buy failed: {resp.get('error')}", prefix)
    elif play >= 3:
        log("Play bar is good (>= 3)", prefix)

    # FINAL STATE
    human_delay(2.0, 4.0)
    state = browse_state(s)
    p = state.get("purrion", {})

    log(f"{'=' * 55}", prefix)
    log(f"Summary", prefix)
    log(f"  Purrion: {p.get('name')} | stage: {p.get('stage')}", prefix)
    log(f"  Coins: {p.get('coins')}", prefix)
    log(f"  eat: {p.get('eat')} | play: {p.get('play')}", prefix)
    log(f"  careDays: {p.get('careDays')} | streak: {p.get('careStreak')}", prefix)
    log(f"  sick: {p.get('sick')}", prefix)
    log(f"  WL: {state.get('wl')}", prefix)
    log(f"  Boxes: {state.get('boxesOpened')}", prefix)

    tasks = state.get("tasks", [])
    done = sum(1 for t in tasks if t["status"] in ("done", "pending"))
    log(f"  Tasks: {done}/{len(tasks)}", prefix)
    log(f"{'=' * 55}", prefix)
    return True

def main():
    accounts = load_accounts()
    if not accounts:
        log("No accounts found in auth.txt")
        log("Format: auth_token:ct0 (one per line)")
        sys.exit(1)

    log(f"Loaded {len(accounts)} account(s)")

    # Random startup delay
    startup_delay = random.uniform(0, 30)
    log(f"Starting in {startup_delay:.0f}s...")
    time.sleep(startup_delay)

    results = []
    for acc in accounts:
        idx = acc["idx"]
        success = run_daily_for_account(acc, idx)
        results.append((idx, success))

        # Delay between accounts (5-15 min)
        if acc != accounts[-1]:
            delay = random.uniform(300, 900)
            log(f"Waiting {delay/60:.1f} min before next account...")
            time.sleep(delay)

    # Summary
    log("\n" + "=" * 55)
    log("ALL ACCOUNTS SUMMARY")
    log("=" * 55)
    for idx, success in results:
        status = "OK" if success else "FAILED"
        log(f"  Account #{idx}: {status}")

if __name__ == "__main__":
    main()
