#!/usr/bin/env python3
"""Script to reset user password"""
from pymongo import MongoClient
from passlib.context import CryptContext
from datetime import datetime

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Connect to MongoDB
client = MongoClient('mongodb://admin:adminpassword@localhost:27017')
db = client['yellme_db']

# User to update
username = "testuser"
new_password = "newpassword123"  # Change this to your desired password

# Hash the new password
hashed = pwd_context.hash(new_password)

# Update user
result = db.users.update_one(
    {"username": username},
    {
        "$set": {
            "hashed_password": hashed,
            "password_changed_at": datetime.utcnow(),
            "updated_at": datetime.utcnow(),
            "failed_login_attempts": 0
        }
    }
)

if result.modified_count > 0:
    print(f"✅ Password for '{username}' has been reset to: {new_password}")
    print(f"   You can now login with:")
    print(f"   Username: {username}")
    print(f"   Password: {new_password}")
else:
    print(f"❌ User '{username}' not found")
