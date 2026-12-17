"""Opens the Streamlit app in a headless browser and wakes it if it is asleep."""
import sys
from playwright.sync_api import sync_playwright

URL = "https://cuanto-tendrias.streamlit.app/"

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page()
    page.goto(URL, wait_until="domcontentloaded", timeout=60_000)
    page.wait_for_timeout(8_000)
    button = page.get_by_role("button", name="Yes, get this app back up!")
    if button.count() > 0:
        print("App was asleep -> waking it up")
        button.first.click()
        page.wait_for_timeout(90_000)
    else:
        print("App is awake")
        page.wait_for_timeout(20_000)
    browser.close()
sys.exit(0)
