import os
import requests
from playwright.sync_api import sync_playwright

PLAYER_IDS = [
    1864717,
    1845489,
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
          "domain": ".franchiseball.com",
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
      print(f"Checking {url}")
      page.goto(url, wait_until="networkidle", timeout=30000)

      print("Page title:", page.title())
      print("Logged in?", "logout" in page.content().lower() or "log out" in page.content().lower() or "messages" in page.content().lower())

      # Only match actual Acquire buttons or links (not plain page text)
      acquire_btn = page.get_by_role("button", name="Acquire")
      if not acquire_btn.is_visible():
        acquire_btn = page.locator("input[value*='Acquire' i]:visible, a:has-text('Acquire'):visible").first

      if acquire_btn.is_visible():
        print(f"Acquire button found for {pid}! Clicking...")
        acquire_btn.click()

        # Only match a VISIBLE Confirm button (skips the hidden #acquire-drop-confirm)
        confirm_btn = page.locator("button:has-text('Confirm'):visible, input[value*='Confirm' i]:visible").first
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
