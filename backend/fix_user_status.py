"""Script to fix user status in database"""
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from app.config import settings

async def fix_user_status():
    try:
        client = AsyncIOMotorClient(
            settings.MONGODB_URL,
            serverSelectionTimeoutMS=5000
        )
        db = client[settings.MONGODB_DB_NAME]
        
        # Check connection
        await client.admin.command('ping')
        print("✅ MongoDB connected successfully")
        
        # Find users with None or invalid status
        users_to_fix = await db.users.find({
            "$or": [
                {"status": None},
                {"status": {"$nin": ["active", "inactive", "suspended", "pending"]}}
            ]
        }).to_list(100)
        
        print(f"\n🔧 Found {len(users_to_fix)} users with invalid status")
        
        if users_to_fix:
            for user in users_to_fix:
                username = user.get('username')
                current_status = user.get('status')
                print(f"\n📝 User: {username}")
                print(f"   Current status: {current_status}")
                
                # Update to active
                result = await db.users.update_one(
                    {"_id": user["_id"]},
                    {"$set": {"status": "active"}}
                )
                
                if result.modified_count > 0:
                    print(f"   ✅ Status updated to: active")
                else:
                    print(f"   ⚠️ No changes made")
        else:
            print("\n✅ All users already have valid status")
        
        # Show final status
        print("\n📊 Final user status:")
        users = await db.users.find().to_list(100)
        for user in users:
            print(f"   - {user.get('username')}: {user.get('status')}")
        
        client.close()
        print("\n✅ Done!")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(fix_user_status())



