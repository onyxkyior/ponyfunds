"""Keep the live Pony Funds site awake.

Free Streamlit Community Cloud puts an app to sleep after 12 hours with no
visitors. A plain web request does not count as a visit, so this script opens
the site in a real (hidden) browser, the same way a person would. If the
"Zzzz" sleep page is showing, it clicks the wake-up button and waits for the
app to finish starting.

Run by .github/workflows/keep_awake.yml on a schedule. You can also run it by
hand:  python scripts/keep_awake.py https://ponyfunds-smu.streamlit.app
"""

import sys

from playwright.sync_api import sync_playwright

URL = sys.argv[1] if len(sys.argv) > 1 else "https://ponyfunds-smu.streamlit.app"
WAKE_BUTTON = "Yes, get this app back up!"


def app_text(page) -> str:
    """All visible text on the page, including the app's inner frame."""
    parts = []
    for frame in page.frames:
        try:
            parts.append(frame.inner_text("body", timeout=5_000))
        except Exception:
            pass
    return "\n".join(parts)


def main() -> int:
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto(URL, wait_until="domcontentloaded", timeout=90_000)
        page.wait_for_timeout(15_000)

        button = page.get_by_role("button", name=WAKE_BUTTON)
        if button.count() > 0:
            print("Site was asleep. Clicking the wake-up button.")
            button.first.click()
            page.wait_for_timeout(120_000)  # waking up can take 1-2 minutes
        else:
            print("Site was already awake.")

        # Give the app time to draw, then make sure it is really showing.
        for _ in range(12):
            text = app_text(page)
            if "Pony" in text and "get this app back up" not in text:
                print("OK: Pony Funds is up.")
                browser.close()
                return 0
            page.wait_for_timeout(10_000)

        print("WARNING: could not confirm the app is showing. Page text was:")
        print(app_text(page)[:1500])
        browser.close()
        return 1


if __name__ == "__main__":
    sys.exit(main())
