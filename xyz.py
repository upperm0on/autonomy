from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from bs4 import BeautifulSoup
import time
import re
import time


# Setup
chrome_options = Options()
chrome_options.add_argument("--user-data-dir=/home/barimah/.config/selenium-profile")
chrome_options.add_argument("--profile-directory=Default")

driver = webdriver.Chrome(service=Service("/usr/local/bin/chromedriver"), options=chrome_options)

# Load WhatsApp
driver.get("https://web.whatsapp.com")
print("Scan QR if needed...")

input("After logging in, press ENTER to continue...")

# Scrape chat messages
def open_chat(name):
    try:
        # Search for chat
        search_box = driver.find_element(By.XPATH, '//div[@contenteditable="true"][@data-tab="3"]')
        search_box.click()
        time.sleep(1)
        search_box.clear()
        search_box.send_keys(name)
        time.sleep(3)

        # Click chat
        chat = driver.find_element(By.XPATH, f'//span[@title="{name}"]')
        chat.click()
        print(f"Opened chat: {name}")
        time.sleep(3)

        seen_messages = set()
        data_obj = {}
        i = 0
        def get_messages():
            soup = BeautifulSoup(driver.page_source, "html.parser")
            messages = soup.select("span._ao3e.selectable-text.copyable-text")
            return messages

        pattern = re.compile(
            r"Student/Staff ID:\s*(\d+).*?Token:\s*([A-Z0-9]+).*?/access/([a-f0-9]+)",
            re.IGNORECASE | re.DOTALL,
        )


        with open("list1.txt", "w") as f:
            while True:
                for msg_div in get_messages():
                    span = msg_div.find("span")
                    if span:
                        text = span.get_text(strip=True)
                        if text not in seen_messages:
                            match = pattern.search(text)
                            if match:
                                student_id, token, code = match.groups()
                                data_obj[i] = [student_id, token, code]
                                print(f"{i}: {data_obj[i]}")
                                # Write to file
                                f.write(f"['{student_id}', '{token}', '{code}']\n")
                                f.flush()
                                i += 1
                                seen_messages.add(text)
                time.sleep(2)

    except Exception as e:
        print("Error opening chat:", e)

# Replace "test_group" with your group/chat name
open_chat("c_")

input('Press ENTER to quit...')

# driver.quit()
