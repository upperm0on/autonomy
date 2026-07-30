from selenium import webdriver
from selenium.common.exceptions import TimeoutException, WebDriverException
from selenium.webdriver.chrome.service import Service as ChromeService
from selenium.webdriver.edge.service import Service as EdgeService
from selenium.webdriver.firefox.service import Service as FirefoxService
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from pathlib import Path
import ast
import os
import platform
import shutil
import sys
import time


REAL_BASE_URL = "https://evoting.kstu.edu.gh/access/"
DATA_FILE = Path(__file__).with_name("2026_first_list.txt")


def build_url(hash_value):
    return f"{REAL_BASE_URL}{hash_value}"


def first_existing_path(paths):
    for path in paths:
        if not path:
            continue

        candidate = Path(path).expanduser()
        if candidate.is_file():
            return str(candidate)

    return None


def windows_program_files_paths(*relative_paths):
    roots = [
        os.environ.get("PROGRAMFILES"),
        os.environ.get("PROGRAMFILES(X86)"),
        os.environ.get("LOCALAPPDATA"),
    ]
    return [
        str(Path(root, relative_path))
        for root in roots
        if root
        for relative_path in relative_paths
    ]


def find_executable(names, extra_paths=()):
    for name in names:
        from_path = shutil.which(name)
        if from_path:
            return from_path

    return first_existing_path(extra_paths)


def find_chromium_binary():
    system = platform.system()

    if system == "Windows":
        return find_executable(
            ["chrome.exe", "chromium.exe"],
            windows_program_files_paths(
                "Google/Chrome/Application/chrome.exe",
                "Chromium/Application/chrome.exe",
            ),
        )

    if system == "Darwin":
        return find_executable(
            ["chromium", "google-chrome", "chrome"],
            [
                "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                "/Applications/Chromium.app/Contents/MacOS/Chromium",
            ],
        )

    return find_executable(
        [
            "chromium",
            "chromium-browser",
            "google-chrome",
            "google-chrome-stable",
            "chrome",
        ]
    )


def find_edge_binary():
    system = platform.system()

    if system == "Windows":
        return find_executable(
            ["msedge.exe"],
            windows_program_files_paths("Microsoft/Edge/Application/msedge.exe"),
        )

    if system == "Darwin":
        return find_executable(
            ["microsoft-edge"],
            ["/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"],
        )

    return find_executable(["microsoft-edge", "microsoft-edge-stable", "msedge"])


def find_chromedriver():
    project_dir = Path(__file__).resolve().parent
    system = platform.system()
    driver_name = "chromedriver.exe" if system == "Windows" else "chromedriver"

    return find_executable(
        [driver_name, "chromedriver"],
        [
            project_dir / driver_name,
            project_dir / "drivers" / driver_name,
            project_dir / "bin" / driver_name,
        ],
    )


def find_edgedriver():
    project_dir = Path(__file__).resolve().parent
    system = platform.system()
    driver_name = "msedgedriver.exe" if system == "Windows" else "msedgedriver"

    return find_executable(
        [driver_name, "msedgedriver"],
        [
            project_dir / driver_name,
            project_dir / "drivers" / driver_name,
            project_dir / "bin" / driver_name,
        ],
    )


def find_firefox_binary():
    system = platform.system()

    if system == "Windows":
        return find_executable(
            ["firefox.exe"],
            windows_program_files_paths("Mozilla Firefox/firefox.exe"),
        )

    if system == "Darwin":
        return find_executable(
            ["firefox"],
            ["/Applications/Firefox.app/Contents/MacOS/firefox"],
        )

    return find_executable(["firefox", "firefox-esr"])


def find_geckodriver():
    project_dir = Path(__file__).resolve().parent
    system = platform.system()
    driver_name = "geckodriver.exe" if system == "Windows" else "geckodriver"

    return find_executable(
        [driver_name, "geckodriver"],
        [
            project_dir / driver_name,
            project_dir / "drivers" / driver_name,
            project_dir / "bin" / driver_name,
        ],
    )


def get_chromium_driver():
    chromium_path = find_chromium_binary()
    chromedriver_path = find_chromedriver()

    if not chromium_path:
        raise RuntimeError(
            "Chrome/Chromium was not found. Install one of them first."
        )

    options = webdriver.ChromeOptions()
    options.binary_location = chromium_path
    options.add_argument("--no-first-run")
    options.add_argument("--no-default-browser-check")
    # options.add_argument("--headless")

    if chromedriver_path:
        service = ChromeService(executable_path=chromedriver_path)
        return webdriver.Chrome(service=service, options=options)

    # Selenium Manager can locate/download the matching driver on Windows, macOS,
    # and Linux when chromedriver is not already installed.
    return webdriver.Chrome(options=options)


def get_edge_driver():
    edge_path = find_edge_binary()
    edgedriver_path = find_edgedriver()

    if not edge_path:
        raise RuntimeError("Microsoft Edge was not found. Install Edge first.")

    options = webdriver.EdgeOptions()
    options.binary_location = edge_path
    options.add_argument("--no-first-run")
    options.add_argument("--no-default-browser-check")
    # options.add_argument("--headless")

    if edgedriver_path:
        service = EdgeService(executable_path=edgedriver_path)
        return webdriver.Edge(service=service, options=options)

    return webdriver.Edge(options=options)


def get_firefox_driver():
    firefox_path = find_firefox_binary()
    geckodriver_path = find_geckodriver()

    if not firefox_path:
        raise RuntimeError("Firefox was not found. Install Firefox first.")

    options = webdriver.FirefoxOptions()
    options.binary_location = firefox_path
    # options.add_argument("--headless")

    if geckodriver_path:
        service = FirefoxService(executable_path=geckodriver_path)
        return webdriver.Firefox(service=service, options=options)

    return webdriver.Firefox(options=options)


def get_browser_driver():
    errors = []

    for browser_name, driver_factory in (
        ("Chrome/Chromium", get_chromium_driver),
        ("Microsoft Edge", get_edge_driver),
        ("Firefox", get_firefox_driver),
    ):
        try:
            print(f"Starting {browser_name}...")
            return driver_factory()
        except (RuntimeError, WebDriverException) as e:
            errors.append(f"{browser_name}: {e}")

    raise RuntimeError(
        "Could not start a supported browser.\n"
        + "\n".join(f"- {error}" for error in errors)
    )


def load_data(path):
    rows = []
    with open(path, encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue

            if line.startswith("[") and line.endswith("]"):
                try:
                    parts = ast.literal_eval(line)
                except (SyntaxError, ValueError):
                    print(f"Skipping line {line_number}: invalid list format")
                    continue
            elif "," in line:
                parts = [part.strip() for part in line.split(",")]
            else:
                parts = line.split()

            if len(parts) != 3:
                print(f"Skipping line {line_number}: expected index_number token hash")
                continue

            index_number, token, hash_value = [str(part).strip() for part in parts]
            rows.append(
                {
                    "index_number": index_number,
                    "token": token,
                    "hash": hash_value,
                }
            )
    return rows


def wait_for_new_tab(driver, existing_handles):
    wait = WebDriverWait(driver, 10)
    wait.until(lambda browser: len(browser.window_handles) > len(existing_handles))

    new_handles = [
        handle for handle in driver.window_handles if handle not in existing_handles
    ]
    if not new_handles:
        raise WebDriverException("A new tab was opened, but its handle was not found")

    return new_handles[-1]


def prevent_form_submission(driver):
    driver.execute_script(
        """
        if (window.__browserLoaderPreventSubmit) {
            return;
        }

        window.__browserLoaderPreventSubmit = true;

        const blockSubmit = (event) => {
            event.preventDefault();
            event.stopImmediatePropagation();
            console.warn("browser_loader.py blocked form submission.");
            return false;
        };

        document.addEventListener("submit", blockSubmit, true);
        document.addEventListener("keydown", (event) => {
            if (event.key !== "Enter") {
                return;
            }

            const target = event.target;
            if (!target || !target.closest || !target.closest("form")) {
                return;
            }

            event.preventDefault();
            event.stopImmediatePropagation();
        }, true);

        HTMLFormElement.prototype.submit = function () {
            console.warn("browser_loader.py blocked form.submit().");
            return false;
        };

        if (HTMLFormElement.prototype.requestSubmit) {
            HTMLFormElement.prototype.requestSubmit = function () {
                console.warn("browser_loader.py blocked form.requestSubmit().");
                return false;
            };
        }

        document.querySelectorAll(
            "button[type='submit'], input[type='submit'], button:not([type])"
        ).forEach((control) => {
            control.dataset.browserLoaderOriginalType = control.getAttribute("type") || "";
            control.setAttribute("type", "button");
        });
        """
    )


def open_all_rows_in_tabs(driver, data):
    driver.set_page_load_timeout(30)

    original_handle = driver.current_window_handle
    opened_tabs = []

    for i, row in enumerate(data, start=1):
        url = build_url(row["hash"])
        print(f"Opening tab {i}: {url}")

        existing_handles = set(driver.window_handles)
        driver.execute_script("window.open(arguments[0], '_blank');", url)
        tab_handle = wait_for_new_tab(driver, existing_handles)

        opened_tabs.append((i, row, tab_handle))

    if original_handle in driver.window_handles and opened_tabs:
        driver.switch_to.window(opened_tabs[0][2])

    return opened_tabs


def fill_login_form(driver, index_number, token):
    wait = WebDriverWait(driver, 15)
    wait.until(lambda browser: "evoting.kstu.edu.gh" in browser.current_url)
    print(f"Browser landed on: {driver.current_url}")

    if "evoting.kstu.edu.gh" not in driver.current_url:
        raise WebDriverException(
            f"Expected evoting.kstu.edu.gh, but browser is at {driver.current_url}"
        )

    username = wait.until(EC.presence_of_element_located((By.ID, "username")))
    password = wait.until(EC.presence_of_element_located((By.ID, "userpassword")))

    prevent_form_submission(driver)

    username.clear()
    username.send_keys(index_number)

    password.clear()
    password.send_keys(token)

    print("Filled login form without submitting it.")


def main():
    data_file = Path(sys.argv[1]).expanduser() if len(sys.argv) > 1 else DATA_FILE
    if not data_file.is_absolute():
        data_file = Path(__file__).resolve().parent / data_file

    print(f"Loading data from: {data_file}")
    data = load_data(data_file)

    if not data:
        print(f"No valid rows found in {data_file}")
        return

    try:
        driver = get_browser_driver()
    except RuntimeError as e:
        print(e)
        return

    opened_tabs = open_all_rows_in_tabs(driver, data)

    for i, row, tab_handle in opened_tabs:
        try:
            print(f"Processing row {i}: {row['index_number']}")
            driver.switch_to.window(tab_handle)
            fill_login_form(driver, row["index_number"], row["token"])
            time.sleep(1)
        except TimeoutException:
            print(f"Timeout on row {i}: {row['index_number']}")
        except WebDriverException as e:
            print(f"Selenium error on row {i}: {e}")

    print("Done. Selenium session is still open. Press Enter to close this script.")
    input()


if __name__ == "__main__":
    main()
