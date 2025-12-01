#!/usr/bin/env python3
"""Script to check users in MongoDB"""
from pymongo import MongoClient
import json

# Connect to MongoDB
client = MongoClient('mongodb://admin:adminpassword@localhost:27017')

print("=" * 80)
print("CHECKING MONGODB USERS")
print("=" * 80)

# Check all databases
print("\n📂 Available Databases:")
for db_name in client.list_database_names():
    print(f"  - {db_name}")

# Check yellme_db
print("\n🔍 Checking 'yellme_db':")
db = client['yellme_db']
print(f"  Collections: {db.list_collection_names()}")

if 'users' in db.list_collection_names():
    users = list(db.users.find({}, {'password': 0}))
    print(f"\n👥 Found {len(users)} user(s):")
    print(json.dumps(users, indent=2, default=str))
else:
    print("  ⚠️  No 'users' collection found")

# Check spbe_knowledge_assistant
print("\n🔍 Checking 'spbe_knowledge_assistant':")
db2 = client['spbe_knowledge_assistant']
print(f"  Collections: {db2.list_collection_names()}")

if 'users' in db2.list_collection_names():
    users2 = list(db2.users.find({}, {'password': 0}))
    print(f"\n👥 Found {len(users2)} user(s):")
    print(json.dumps(users2, indent=2, default=str))
else:
    print("  ⚠️  No 'users' collection found")

print("\n" + "=" * 80)
