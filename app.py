from flask import Flask, request, render_template, flash, redirect, url_for
import requests
import os
from dotenv import load_dotenv
from pymongo import MongoClient

# Load environment variables
load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "your-secret-key-here")

# Configuration
client_id = os.getenv("CLIENT_ID")
client_secret = os.getenv("CLIENT_SECRET")
access_token = os.getenv("ACCESS_TOKEN")
mongo_uri = os.getenv("MONGO_URI", "mongodb://localhost:27017/")

# MongoDB setup
mongo_client = MongoClient(mongo_uri)
db = mongo_client["speak_database"]
collection = db["users"]
collection2 = db["creds"]

# API URL
url = "https://speak.some.education/admin/api/v2/users"

def make_db():
    """Rebuild the database by fetching users from the API"""
    all_users = []
    all_admins = []
    
    try:
        # Fetch regular users
        for i in range(25): 
            querystring = {
                "role": "user",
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

        # Fetch admin users
        for i in range(1): 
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
                admins = data.get("data", [])
                all_admins.extend(admins)
                print(f"Fetched {len(admins)} admins from page {i}")
            else:
                print(f"Error on page {i}: {response.status_code}, {response.text}")
                continue

        if all_users or all_admins:
            # Clear old data and insert new
            collection.delete_many({})
            if all_users:
                collection.insert_many(all_users)
            if all_admins:
                collection.insert_many(all_admins)
            return f"Inserted {len(all_users)} users and {len(all_admins)} admins into MongoDB."
        else:
            return "No users or admins fetched."
    except Exception as e:
        return f"Error rebuilding database: {str(e)}"

def signin(email, password):
    """Sign in a user (register their credentials)"""
    user = collection.find_one({"email": email})
    if user:
        user_data = {
            "email": email,
            "password": password
        }
        # Remove existing credentials for this email
        collection2.delete_many({"email": email})
        collection2.insert_one(user_data)
        return True, "Sign in successful"
    else:
        return False, f"No user found with email: {email}"

def login(email, password):
    """Login a user"""
    user = collection.find_one({"email": email})
    if user:
        verify = collection2.find_one({"email": email, "password": password})
        if verify:
            role = "Admin" if user.get("is_admin", False) else "User"
            return True, f"Login Successful. Role: {role}", role
        else:
            return False, "Invalid password.", None
    else:
        return False, f"No user found with email: {email}", None

# Routes
@app.route('/')
def index():
    return redirect(url_for('login_page'))

@app.route('/signin', methods=['GET', 'POST'])
def signin_page():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        
        success, message = signin(email, password)
        if success:
            flash(message, 'success')
            return redirect(url_for('login_page'))
        else:
            # If signin fails, try reloading the database
            flash('User not found. Reloading database...', 'warning')
            db_result = make_db()
            print(f"Database reload result: {db_result}")
            
            # Try signin again after reload
            success, message = signin(email, password)
            if success:
                flash(f"Database reloaded. {message}", 'success')
                return redirect(url_for('login_page'))
            else:
                flash(f"Database reloaded but user still not found: {message}", 'error')
    
    return render_template('signin.html')

@app.route('/login', methods=['GET', 'POST'])
def login_page():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        
        success, message, role = login(email, password)
        if success:
            flash(message, 'success')
        else:
            flash(message, 'error')
    
    return render_template('login.html')

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5032)
