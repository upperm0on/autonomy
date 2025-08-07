import requests
import random
import time

# =============== CONFIG ===============
BASE_URL = "https://evoting.kstu.edu.gh"
LOGIN_URL = f"{BASE_URL}/authenticate-voter"
DASHBOARD_URL = f"{BASE_URL}/app/dashboard"
LOAD_POSITION_URL = f"{BASE_URL}/app/load-next-position"
SUBMIT_VOTE_URL = f"{BASE_URL}/app/submit-dynamic-votes"
LOGOUT_URL = f"{BASE_URL}/voter-logout"
PRESIDENTIAL_ID = "805"  # The candidate ID you always want to vote for
ELECTION_ID_DEFAULT = 136

# =============== ACCOUNT LIST ===============
accounts = [
['052141360029', 'EYB2VN', 'd66252f82817d351884b414fc9ea99b4'],
['052422550134', 'ZPR46B', '5528745f727d83aa8bc0eb3d6f008cc2'],
['052412130070', '4YPF4Q', '0f864581ac02c4befda9b485ea853f1e'],
['052341230136', 'NZ7U4J', '5f7e665f5ad930541bb8697bbac59b57'],
['052443100298', 'R4LLH4', '818f28419f173d06e738b63a1a7df3e9'],
['052420810016', '2CWPG3', 'e7e87c45d97253dd70cec539680c7a34'],
['052241130005', 'WKP247', '36c55096f5964a1c5b7eee176ed0a726'],
['052441340035', '2W8472', '6d4675650b8dc65329e32ae0f21ce43f'],
['052430420042', 'JQB6R7', '629a20ff37090cee45a0c4feecd6ac3c'],
['052341360010', 'UQRR4A', '2c5a4f1f4a676a34351875fb649c681f'],
['052341980005', '9Q3P4Z', '4d7dc6af6f818854d45f25f3ddadfb9b'],
['052341230122', 'TN64BJ', '5ace8ed2f6d2bfe434027ba118b1466a'],
['052420810115', 'B48EXA', 'ce53acfbb2cb58df20e37df84c279161'],
['052420720009', 'W46P53', '20329bb119a9d2206fee23dd96ef875b'],
['052430420033', 'Q8PX46', '2e9d7bea25dfeb67bb70de3ee8cfbaaa'],
['052430420030', '2BJLKM', '9283121f487bccab37f8a1aabeaf1970'],
['052430420002', '3PEWYR', '7bacdd3e0379e5fa245e6a61a2c21403']
]

# =============== HELPERS ===============
def load_position(session, position_id):
    try:
        res = session.get(f"{LOAD_POSITION_URL}/{position_id}", timeout=10)
        if res.status_code == 200:
            return res.json()
        else:
            print(f"❌ Failed to load position {position_id} - HTTP {res.status_code}")
            return None
    except Exception as e:
        print(f"❌ Exception while loading position {position_id}: {e}")
        return None

def submit_vote(session, vote_payload):
    try:
        res = session.post(SUBMIT_VOTE_URL, data=vote_payload, timeout=10)
        print("\n📤 Submitted payload:", vote_payload)
        print("🌐 Status:", res.status_code)
        print("🔍 Response:", res.text[:300])
        if res.status_code == 200:
            return res.json()
        else:
            return {"status": "fail", "message": f"HTTP {res.status_code}"}
    except Exception as e:
        print("❌ Exception while submitting vote:", e)
        return {"status": "fail", "message": "Exception occurred"}

def print_vote_choice(payload):
    if "candidate" in payload:
        print(f"🗳️ Voted for: Candidate ID {payload['candidate']}")
    else:
        for key, value in payload.items():
            if value in ["yes", "no"]:
                print(f"🗳️ Voted: {value.upper()} for position {key}")

def build_vote_payload(position_data):
    pos_id = position_data['position_id']
    pos_type = position_data['position_type']
    election_id = position_data.get('election_id') or ELECTION_ID_DEFAULT
    button = position_data['button']
    next_position = position_data['next_position']
    position_name = position_data['position_name'].upper()
    candidates = position_data['candidates']

    payload = {
        "position": pos_id,
        "position-type": pos_type,
        "election": election_id,
        "next-position": next_position,
        "submit": button
    }

    if pos_type == "multiple":
        if position_name == "PRESIDENT":
            payload["candidate"] = PRESIDENTIAL_ID
        else:
            payload["candidate"] = random.choice(candidates)["id"]

    elif pos_type == "unopposed":
        payload[str(pos_id)] = random.choice(["yes", "no"])

    return payload

# =============== VOTING FUNCTION ===============
def vote(username, password, url_hash):
    session = requests.Session()

    login_payload = {
        "username": username,
        "password": password,
        "url": url_hash
    }

    login_response = session.post(LOGIN_URL, data=login_payload)

    try:
        login_json = login_response.json()
        print("\n[+] Login response:", login_json)
        if login_json.get("login_status") != "success":
            print("❌ Login failed for", username)
            return
    except Exception as e:
        print("❌ Unexpected login response for", username, ":", login_response.text)
        return

    position_id = 1
    visited_positions = set()
    tries = 0
    max_tries = 3

    while tries < max_tries:
        position_data = load_position(session, position_id)
        if not position_data:
            print("❌ No position data received.")
            break

        pos_id = position_data['position_id']
        if pos_id in visited_positions:
            print("🚨 Already voted for position", pos_id)
            break

        visited_positions.add(pos_id)
        print(f"\n📌 Voting for: {position_data['position_name']} (type: {position_data['position_type']})")

        vote_payload = build_vote_payload(position_data)
        print_vote_choice(vote_payload)

        response = submit_vote(session, vote_payload)

        if response is None or response.get("status") == "fail":
            print("❌ Voting failed or response was empty.")
            break

        if response.get("message") == "success":
            print("🎉 All votes submitted successfully.")
            break

        try:
            position_id = int(response["message"])
        except Exception as e:
            print(f"❌ Couldn't parse next position ID: {response['message']}")
            break

        tries += 1
        time.sleep(4)

    session.get(LOGOUT_URL)
    print("👋 Logged out", username)

# =============== RUN LOOP ===============
for user, pwd, hash_url in accounts:
    vote(user, pwd, hash_url)
    time.sleep(2)
