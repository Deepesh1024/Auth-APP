import requests
import os
import json
from dotenv import load_dotenv
from pymongo import MongoClient

# Load environment variables
load_dotenv()
client_id = os.getenv("CLIENT_ID")
client_secret = os.getenv("CLIENT_SECRET")
access_token = os.getenv("ACCESS_TOKEN")

# MongoDB connection
mongo_uri = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
mongo_client = MongoClient(mongo_uri)
db = mongo_client["speak_database"]
collection = db["users"]
collection2 = db["creds"]

url = "https://speak.some.education/admin/api/v2/users"

# Initialize list to store all users
all_users = []

# Loop through pages
for i in range(1):  # Assuming 18 pages
    querystring = {
        "role": "admin",
        "page": i,
        "items_per_page": 200
    }

    headers = {
        "Accept": "application/json",
        "Authorization": f"Bearer {access_token}",
        "Lw-Client": client_id
    }

    response = requests.get(url, headers=headers, params=querystring)

    if response.status_code == 200:
        data = response.json()
        users = data.get("data", [])
        all_users.extend(users)
        print(f"Fetched {len(users)} users from page {i}")
    else:
        print(f"Error on page {i}: {response.status_code}, {response.text}")
        continue

# Save to admin.json
with open("admin.json", "w", encoding="utf-8") as f:
    json.dump(all_users, f, indent=4, ensure_ascii=False)

print(f"Successfully saved {len(all_users)} admin users to admin.json")
