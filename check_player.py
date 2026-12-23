import os
import requests
from bs4 import BeautifulSoup

PLAYER_URL = "https://franchiseball.com/player.php?id=1864717"
NTFY_TOPIC = os.environ["NTFY_TOPIC"]
WATCH_FOR_TEXT = "free agent"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
}

def main():
    resp = requests.get(PLAYER_URL, headers=HEADERS, timeout=15)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")
    text = " ".join(soup.get_text(" ").split()).lower()

    if WATCH_FOR_TEXT.lower() in text:
        msg = f"Player became a FREE AGENT! {PLAYER_URL}"
        print(msg)
        requests.post(
            f"https://ntfy.sh/{NTFY_TOPIC}",
            data=msg.encode("utf-8"),
            headers={"Title": "Franchise Ball FA Alert", "Click": PLAYER_URL},
            timeout=15,
        )
    else:
        print("Not a free agent yet.")

if __name__ == "__main__":
    main()
