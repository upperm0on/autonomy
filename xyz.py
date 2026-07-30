from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from bs4 import BeautifulSoup
from pathlib import Path
import shutil
import re
import time

def find_first_existing(paths):
    for path in paths:
        if path and Path(path).expanduser().is_file():
            return str(Path(path).expanduser())
    return None

def find_chromedriver():
    project_dir = Path(__file__).resolve().parent
    candidates = [
        shutil.which("chromedriver"),
        project_dir / "chromedriver",
        project_dir / "drivers" / "chromedriver",
        project_dir / "bin" / "chromedriver",
        "~/.local/bin/chromedriver",
        "~/bin/chromedriver",
        "/usr/local/bin/chromedriver",
        "/usr/bin/chromedriver",
        "/snap/bin/chromedriver",
    ]
    chromedriver_path = find_first_existing(candidates)
    if chromedriver_path:
        return chromedriver_path
    raise RuntimeError("chromedriver was not found.")

def find_chromium_binary():
    return (
        shutil.which("chromium")
        or shutil.which("chromium-browser")
        or shutil.which("google-chrome")
        or shutil.which("google-chrome-stable")
    )

def find_search_box(driver, timeout=20):
    selectors = [
        (By.CSS_SELECTOR, 'input[aria-label="Search or start a new chat"]'),
        (By.CSS_SELECTOR, 'input[placeholder="Search or start a new chat"]'),
        (By.CSS_SELECTOR, 'input[role="textbox"][data-tab="3"]'),
        (By.CSS_SELECTOR, 'input[type="text"][data-tab="3"]'),
        (By.XPATH, '//input[@role="textbox" and @aria-label="Search or start a new chat"]'),
        (By.XPATH, '//input[@role="textbox" and @placeholder="Search or start a new chat"]'),
        (By.XPATH, '//div[@contenteditable="true"][@role="textbox"]'),
        (By.CSS_SELECTOR, 'input.html-input.xdj266r.x14z9mp.xat24cr.x1lziwak'),
        (By.CSS_SELECTOR, 'input.xlyipyv.xh8yej3.x1uvtmcs'),
    ]

    wait = WebDriverWait(driver, timeout)
    last_error = None
    for selector in selectors:
        try:
            return wait.until(EC.element_to_be_clickable(selector))
        except Exception as e:
            last_error = e

    raise RuntimeError("Could not find WhatsApp search box with known selectors.") from last_error

# Setup
chrome_options = Options()
# Make sure this path is correct for your system
chrome_options.add_argument("--user-data-dir=/home/barimah/.config/selenium-profile")
chrome_options.add_argument("--profile-directory=Default")

chromium_binary = find_chromium_binary()
if chromium_binary:
    chrome_options.binary_location = chromium_binary

driver = webdriver.Chrome(service=Service(find_chromedriver()), options=chrome_options)

# Load WhatsApp
driver.get("https://web.whatsapp.com")
print("Scan QR if needed...")

input("After logging in and your chats have loaded, press ENTER to continue...")

def open_chat(name):
    try:
        # 1. Search for chat
        search_box = find_search_box(driver)
        search_box.click()
        time.sleep(1)
        
        # Clear search box properly
        search_box.send_keys(Keys.CONTROL + "a")
        search_box.send_keys(Keys.BACKSPACE)
        
        search_box.send_keys(name)
        time.sleep(3)

        # 2. Click the chat in the sidebar
        chat = driver.find_element(By.XPATH, f'//span[@title="{name}"]')
        chat.click()
        print(f"Opened chat: {name}")
        time.sleep(3)

        seen_messages = set()
        data_obj = {}
        i = 0
        
        pattern = re.compile(
            r"Student/Staff ID:\s*(\d+).*?Token:\s*([A-Z0-9]+).*?/access/([a-f0-9]+)",
            re.IGNORECASE | re.DOTALL,
        )

        with open("2026_first_list11.txt", "w") as f:
            print("Listening for messages... Press Ctrl+C in terminal to stop.")
            while True:
                # 3. Get messages using the updated class names
                # We use .text directly from Selenium for better reliability
                messages = driver.find_elements(By.CSS_SELECTOR, "span.selectable-text.copyable-text")
                
                for msg_element in messages:
                    text = msg_element.text
                    if text and text not in seen_messages:
                        match = pattern.search(text)
                        if match:
                            student_id, token, code = match.groups()
                            data_obj[i] = [student_id, token, code]
                            output_str = f"['{student_id}', '{token}', '{code}']"
                            print(f"{i}: {output_str}")
                            
                            f.write(output_str + "\n")
                            f.flush()
                            i += 1
                        seen_messages.add(text)
                
                time.sleep(2)

    except Exception as e:
        print("Error encountered:", e)

# Run the scraper
open_chat("b_")

input('Press ENTER to quit...')
driver.quit()
