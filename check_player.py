import os
import time
import requests
from playwright.sync_api import sync_playwright

# Put the Franchise Ball player IDs you want to watch here
PLAYER_IDS = [
    1864717,
    1845489,
]

FB_COOKIE = os.environ.get("FB_COOKIE", "").strip()
DISCORD_WEBHOOK = os.environ.get("DISCORD_WEBHOOK", "").strip()

CHECKS_PER_RUN = 4
WAIT_SECONDS = 60


def notify_discord(message: str):
    if not DISCORD_WEBHOOK:
        print("DISCORD_WEBHOOK not set, skipping alert.")
        return
    try:
        requests.post(DISCORD_WEBHOOK, json={"content": message}, timeout=10)
    except Exception as e:
        print(f"Failed to send Discord alert: {e}")


def check_and_acquire(page, remaining_ids):
    acquired_this_pass = []

    for pid in remaining_ids:
        url = f"https://www.franchiseball.com/player.php?id={pid}"
        print(f"Checking player {pid}: {url}")

        try:
            page.goto(url, wait_until="domcontentloaded", timeout=30000)
            page.wait_for_timeout(1500)

            acquire_btn = page.locator(
                "button:has-text('Acquire'):visible, input[value*='Acquire' i]:visible, a:has-text('Acquire'):visible"
            ).first

            if acquire_btn.is_visible():
                print(f"Acquire button found for {pid}! Clicking...")
                acquire_btn.click()

                confirm_btn = page.locator(
                    "button:has-text('Confirm'):visible, input[value*='Confirm' i]:visible"
                ).first

                try:
                    confirm_btn.wait_for(state="visible", timeout=5000)
                    confirm_btn.click()
                    page.wait_for_timeout(1500)

                    msg = f"✅ Auto-acquired player {pid}! {url}"
                    print(msg)
                    notify_discord(msg)
                    acquired_this_pass.append(pid)
                except Exception:
                    # Usually means minor team roster is full (over 24 players)
                    msg = f"⚠️ Acquire clicked for {pid}, but Confirm button did not appear (check roster space <= 24). {url}"
                    print(msg)
                    notify_discord(msg)
            else:
                print(f"Player {pid} is not available yet.")

        except Exception as e:
            print(f"Error checking player {pid}: {e}")

    return acquired_this_pass


def main():
    if not FB_COOKIE:
        raise ValueError("FB_COOKIE environment variable is missing!")

    remaining_ids = list(PLAYER_IDS)
    if not remaining_ids:
        print("No PLAYER_IDS configured. Exiting.")
        return

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context()

        context.add_cookies([
            {
                "name": "PHPSESSID",
                "value": FB_COOKIE,
                "domain": "www.franchiseball.com",
                "path": "/",
            }
        ])

        page = context.new_page()

        for attempt in range(CHECKS_PER_RUN):
            print(f"\n--- Check #{attempt + 1} of {CHECKS_PER_RUN} ---")
            acquired = check_and_acquire(page, remaining_ids)

            # Stop watching players we already signed during this run
            for pid in acquired:
                remaining_ids.remove(pid)

            if not remaining_ids:
                print("All target players acquired! Ending run early.")
                break

            if attempt < CHECKS_PER_RUN - 1:
                print(f"Waiting {WAIT_SECONDS} seconds before next check...")
                time.sleep(WAIT_SECONDS)

        browser.close()


if __name__ == "__main__":
    main()
