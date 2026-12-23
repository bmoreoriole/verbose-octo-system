import os
import requests
from playwright.sync_api import sync_playwright

# Add as many player IDs as you want here, separated by commas
PLAYER_IDS = [
    1864717,
    1845489,# <-- Replace with your second player ID
]

SESSION_COOKIE = os.environ["FB_COOKIE"]
DISCORD_WEBHOOK = os.environ.get("DISCORD_WEBHOOK", "")


def notify_discord(msg):
  if DISCORD_WEBHOOK.startswith("http"):
    requests.post(DISCORD_WEBHOOK, json={"content": msg}, timeout=15)


def parse_cookies(cookie_str):
  cookies = []
  for part in cookie_str.split(";"):
    if "=" in part:
      name, value = part.strip().split("=", 1)
      cookies.append({
          "name": name,
          "value": value,
          "domain": "www.franchiseball.com",
          "path": "/",
      })
  return cookies


def main():
  with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    context = browser.new_context()
    context.add_cookies(parse_cookies(SESSION_COOKIE))
    page = context.new_page()

    for pid in PLAYER_IDS:
      url = f"https://www.franchiseball.com/player.php?id={pid}"
      print(f"Checking {url}...")
      page.goto(url, wait_until="networkidle", timeout=30000)
        print("Page title:", page.title())
print("Logged in?", "logout" in page.content().lower() or "messages" in page.content().lower())

      # Check for the "Acquire" button
      acquire_btn = page.get_by_role("button", name="Acquire")
      if not acquire_btn.is_visible():
        acquire_btn = page.locator("text=Acquire").first

      if acquire_btn.is_visible():
        print(f"Acquire button found for {pid}! Clicking...")
        acquire_btn.click()

        # Wait for the popup modal and click "Confirm"
        confirm_btn = page.get_by_role("button", name="Confirm")
        confirm_btn.wait_for(state="visible", timeout=5000)
        confirm_btn.click()

        msg = f"✅ Auto-acquired player! {url}"
        print(msg)
        notify_discord(msg)
      else:
        print(f"Player {pid} not available yet.")

    browser.close()


if __name__ == "__main__":
  main()
