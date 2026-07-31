import requests
import random
import time
import json

# =============== CONFIG ===============
BASE_URL = "https://evoting.kstu.edu.gh"
LOGIN_URL = f"{BASE_URL}/authenticate-voter"
DASHBOARD_URL = f"{BASE_URL}/app/dashboard"
LOAD_POSITION_URL = f"{BASE_URL}/app/load-next-position"
SUBMIT_VOTE_URL = f"{BASE_URL}/app/submit-dynamic-votes"
LOGOUT_URL = f"{BASE_URL}/voter-logout"
ELECTION_ID_DEFAULT = 136

# =============== POSITION AND CANDIDATE CONFIGURATION ===============
# Define all positions with their IDs and candidate IDs
POSITIONS = [
    {
        "id": 689,
        "name": "PRESIDENT",
        "type": "multiple",
        "candidate_id": "971"  # Asare Nana Adu
    },
    {
        "id": 690,
        "name": "GENERAL SECRETARY",
        "type": "multiple",
        "candidate_id": "976"  # Agyemang Daniella
    },
    {
        "id": 691,
        "name": "TREASURER",
        "type": "multiple",
        "candidate_id": "978"  # Nsiah Donkor Richard
    },
    {
        "id": 692,
        "name": "PUBLIC RELATIONS OFFICER",
        "type": "multiple",
        "candidate_id": "980"  # A. Wahab Illiasu Shariffudeen
    },
    {
        "id": 693,
        "name": "WOMEN'S COMMISSIONER",
        "type": "unopposed",
        "candidate_id": None  # Unopposed - will vote YES/NO
    },
    {
        "id": 694,
        "name": "GNUTS AMBASSADOR",
        "type": "multiple",
        "candidate_id": "983"  # Amankwah Opoku Henry
    },
    {
        "id": 695,
        "name": "GNUTS SECRETARY",
        "type": "multiple",
        "candidate_id": "986"  # Coffie Georgina Nana Ama
    },
    {
        "id": 696,
        "name": "GNUTS TREASURER",
        "type": "multiple",
        "candidate_id": "989"  # Angela Dei-Amponsah
    }
]

# =============== ACCOUNT LIST ===============
accounts = [
    ['052442040046', 'JD6W49', '8deca2b798ddb2860b3e90bf92034079'],
    ['052530450005', 'AQLJ6E', 'ef051f0896922b578a0c14a480933711'],
    ['052541360214', '6Z4CR2', '5c82c3d9318f3ef2cd1bad89cb476d0c']
]

# =============== HELPER FUNCTIONS ===============
def login(session, username, password, url_hash):
    """Login to the voting system"""
    login_payload = {
        "username": username,
        "password": password,
        "url": url_hash
    }
    
    try:
        response = session.post(LOGIN_URL, data=login_payload, timeout=10)
        if response.status_code == 200:
            return response.json()
        else:
            print(f"❌ Login failed with status: {response.status_code}")
            return None
    except Exception as e:
        print(f"❌ Login exception: {e}")
        return None

def load_position(session, position_id):
    """Load position data from server"""
    try:
        url = f"{LOAD_POSITION_URL}/{position_id}"
        print(f"📡 Loading position {position_id} from: {url}")
        response = session.get(url, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Position data loaded successfully")
            return data
        else:
            print(f"❌ Failed to load position {position_id} - HTTP {response.status_code}")
            print(f"Response: {response.text[:200]}")
            return None
    except Exception as e:
        print(f"❌ Exception while loading position {position_id}: {e}")
        return None

def submit_vote(session, vote_payload):
    """Submit vote for a position"""
    try:
        print(f"📤 Submitting vote...")
        response = session.post(SUBMIT_VOTE_URL, data=vote_payload, timeout=10)
        
        print(f"🌐 Response Status: {response.status_code}")
        print(f"📝 Response Text: {response.text[:300]}")
        
        if response.status_code == 200:
            try:
                return response.json()
            except:
                return {"status": "success", "message": response.text}
        else:
            return {"status": "fail", "message": f"HTTP {response.status_code}", "text": response.text}
    except Exception as e:
        print(f"❌ Exception while submitting vote: {e}")
        return {"status": "fail", "message": str(e)}

def build_vote_payload(position_data, position_config):
    """Build the vote payload for a specific position"""
    # Extract data from position response
    pos_id = position_data.get('position_id')
    pos_type = position_data.get('position_type')
    election_id = position_data.get('election_id') or ELECTION_ID_DEFAULT
    button = position_data.get('button', 'Vote')
    next_position = position_data.get('next_position', '')
    
    # Get position name from config
    position_name = position_config['name']
    
    # Build base payload
    payload = {
        "position": pos_id,
        "position-type": pos_type,
        "election": election_id,
        "next-position": next_position,
        "submit": button
    }
    
    # Handle different position types
    if pos_type == "multiple":
        # Use the predefined candidate ID
        candidate_id = position_config.get('candidate_id')
        if candidate_id:
            payload["candidate"] = candidate_id
            print(f"✅ Voting for {position_name} with candidate ID: {candidate_id}")
        else:
            # Fallback to random if no candidate specified
            candidates = position_data.get('candidates', [])
            if candidates:
                random_candidate = random.choice(candidates)
                payload["candidate"] = random_candidate.get('id')
                print(f"⚠️ Using random candidate: {random_candidate.get('name')} (ID: {random_candidate.get('id')})")
            else:
                print(f"❌ No candidates found for {position_name}")
                return None
                
    elif pos_type == "unopposed":
        # For unopposed positions, vote YES or NO
        vote_choice = random.choice(["yes", "no"])
        payload[str(pos_id)] = vote_choice
        print(f"✅ Voting {vote_choice.upper()} for unopposed position: {position_name}")
    
    return payload

def process_position_vote(session, position_config, visited_positions):
    """Process voting for a single position"""
    position_id = position_config['id']
    position_name = position_config['name']
    
    # Check if already voted for this position
    if position_id in visited_positions:
        print(f"⏭️ Already voted for {position_name}, skipping...")
        return True, None
    
    # Load position data from server
    print(f"\n{'='*50}")
    print(f"📌 Processing: {position_name} (ID: {position_id})")
    position_data = load_position(session, position_id)
    
    if not position_data:
        print(f"❌ Failed to load data for {position_name}")
        return False, None
    
    # Extract position details from response
    pos_id = position_data.get('position_id', position_id)
    pos_type = position_data.get('position_type', position_config['type'])
    position_name_from_server = position_data.get('position_name', position_name)
    
    print(f"📋 Position: {position_name_from_server}")
    print(f"📋 Type: {pos_type}")
    print(f"📋 ID: {pos_id}")
    
    # Build vote payload
    vote_payload = build_vote_payload(position_data, position_config)
    if not vote_payload:
        print(f"❌ Failed to build payload for {position_name}")
        return False, None
    
    print(f"📦 Payload: {json.dumps(vote_payload, indent=2)}")
    
    # Submit the vote
    response = submit_vote(session, vote_payload)
    
    # Mark as visited
    visited_positions.add(position_id)
    
    # Check if voting was successful
    if response and response.get('status') == 'success':
        print(f"✅ Successfully voted for {position_name}")
        return True, position_data.get('next_position')
    elif response and response.get('message') == 'success':
        print(f"✅ Successfully voted for {position_name}")
        return True, position_data.get('next_position')
    else:
        print(f"❌ Failed to vote for {position_name}")
        if response:
            print(f"Response: {response}")
        return False, None

def logout(session):
    """Logout from the system"""
    try:
        response = session.get(LOGOUT_URL, timeout=5)
        print(f"👋 Logged out successfully")
        return True
    except Exception as e:
        print(f"⚠️ Error during logout: {e}")
        return False

# =============== MAIN VOTING FUNCTION ===============
def vote(username, password, url_hash):
    """Main voting function"""
    print(f"\n{'='*60}")
    print(f"🚀 Starting voting process for: {username}")
    print(f"{'='*60}")
    
    # Create session
    session = requests.Session()
    
    # 1. Login
    print("\n🔐 Attempting login...")
    login_response = login(session, username, password, url_hash)
    
    if not login_response or login_response.get('login_status') != 'success':
        print(f"❌ Login failed for {username}")
        print(f"Response: {login_response}")
        return
    
    print(f"✅ Login successful for {username}")
    print(f"Redirect: {login_response.get('redirect_url', 'N/A')}")
    
    # 2. Vote for each position
    visited_positions = set()
    successful_votes = 0
    failed_votes = 0
    
    for position_config in POSITIONS:
        position_name = position_config['name']
        position_id = position_config['id']
        
        # Check if we've already voted for this position
        if position_id in visited_positions:
            print(f"⏭️ Already voted for {position_name}, skipping...")
            continue
        
        # Process the vote
        success, next_pos = process_position_vote(session, position_config, visited_positions)
        
        if success:
            successful_votes += 1
        else:
            failed_votes += 1
        
        # Add a delay between votes to avoid rate limiting
        if position_config != POSITIONS[-1]:  # Don't wait after the last position
            print(f"⏳ Waiting 2 seconds before next position...")
            time.sleep(2)
    
    # 3. Logout
    print(f"\n{'='*60}")
    print(f"📊 Voting Summary for {username}:")
    print(f"   ✅ Successful votes: {successful_votes}")
    print(f"   ❌ Failed votes: {failed_votes}")
    print(f"   📌 Total positions processed: {successful_votes + failed_votes}")
    print(f"{'='*60}")
    
    logout(session)
    print(f"🎉 Voting process completed for {username}")

# =============== RUN LOOP ===============
if __name__ == "__main__":
    print("🚀 KSTU Voting Bot Starting...")
    print(f"📋 Total accounts to process: {len(accounts)}")
    print(f"📋 Total positions to vote for: {len(POSITIONS)}")
    
    for idx, (user, pwd, hash_url) in enumerate(accounts, 1):
        print(f"\n{'#'*60}")
        print(f"Processing account {idx}/{len(accounts)}: {user}")
        print(f"{'#'*60}")
        
        vote(user, pwd, hash_url)
        
        # Wait between accounts
        if idx < len(accounts):
            print(f"\n⏳ Waiting 5 seconds before next account...")
            time.sleep(5)
    
    print("\n🎯 All accounts processed successfully!")