import csv, re, sys
from datetime import datetime
from zoneinfo import ZoneInfo
from playwright.sync_api import sync_playwright

URL = "https://www.malabargoldanddiamonds.com/in/pan-india/en/live-gold-rate.html"
CSV = "data/rates.csv"

def rate(text, karat):
    m = re.search(rf"([\d,]+(?:\.\d+)?)\s*INR\s*/\s*g(?:ms?)?\W*{karat}\s*k", text, re.I)
    if not m:
        sys.exit(f"{karat}K rate not found. Page starts: {text[:500]!r}")
    value = float(m.group(1).replace(",", ""))
    if not 3000 < value < 100000:
        sys.exit(f"{karat}K rate looks wrong: {value}")
    return value

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(locale="en-IN", timezone_id="Asia/Kolkata")
    page.goto(URL, wait_until="domcontentloaded", timeout=90000)
    page.wait_for_function("/INR\\s*\\/\\s*g/i.test(document.body.innerText)", timeout=60000)
    text = page.inner_text("body")
    browser.close()

now = datetime.now(ZoneInfo("Asia/Kolkata"))
with open(CSV, newline="") as f:
    rows = {r["date"]: r for r in csv.DictReader(f)}
today = now.date().isoformat()
rows[today] = {"date": today, "k22": rate(text, 22), "k24": rate(text, 24),
               "fetched_at": now.isoformat(timespec="seconds")}
with open(CSV, "w", newline="") as f:
    w = csv.DictWriter(f, ["date", "k22", "k24", "fetched_at"])
    w.writeheader()
    w.writerows(rows[d] for d in sorted(rows))
print(rows[today])
