import requests
import time

# =============== CONFIG ===============
BASE_URL = "https://evoting.kstu.edu.gh"
USERNAME = "052341190038"
PASSWORD = "3EZNQY"
LOGIN_URL = f"{BASE_URL}/authenticate-voter"
LOAD_POSITION_URL = f"{BASE_URL}/app/load-next-position"

# =============== LOGIN ===============
session = requests.Session()

payload = {
    "username": USERNAME,
    "password": PASSWORD,
    "url": "1e9049658f6eab1d44121290dba726c5"  # Hidden input value
}

login_response = session.post(LOGIN_URL, data=payload)

try:
    login_json = login_response.json()
    print("[+] Login response:", login_json)
    if login_json.get("login_status") != "success":
        print("❌ Login failed. Exiting...")
        exit()
except Exception as e:
    print("❌ Unexpected login response:", login_response.text)
    exit()

# =============== FETCH POSITIONS ===============
def load_position(position_id):
    try:
        res = session.get(f"{LOAD_POSITION_URL}/{position_id}", timeout=10)
        if res.status_code == 200:
            return res.json()
        else:
            print(f"❌ Failed to load position {position_id}")
            return None
    except Exception as e:
        print(f"❌ Exception while loading position {position_id}:", e)
        return None

# =============== DISPLAY CANDIDATES ===============
def display_candidates():
    position_id = 1
    visited_positions = set()
    tries = 0
    max_tries = 20

    print("\n📋 Listing all candidates by position:\n")

    while tries < max_tries:
        position_data = load_position(position_id)
        if not position_data:
            print("❌ No data received. Exiting.")
            break

        pos_name = position_data.get("position_name")
        pos_type = position_data.get("position_type")
        pos_id = position_data.get("position_id")
        election_id = position_data.get("election_id")
        candidates = position_data.get("candidates", [])
        next_pos = position_data.get("next_position")

        print(f"\n📌 {pos_name} (type: {pos_type}) [position_id: {pos_id}, election_id: {election_id}]")
        
        if pos_type == "unopposed":
            print(" - [UNOPPOSED] You can vote YES or NO.")
        else:
            for c in position_data.get("candidates", []):
                print(f"🔍 RAW: {c}")  # Dump the entire object


        if next_pos in visited_positions or next_pos == -1:
            break

        visited_positions.add(position_id)
        position_id = next_pos
        tries += 1
        time.sleep(4)

display_candidates()
print("\n✅ Done. Send me the list of your chosen candidate IDs for each position.")
