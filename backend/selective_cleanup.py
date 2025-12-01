"""
Script untuk membersihkan data yang tidak perlu
Tetap mempertahankan:
- Data user (users collection)
- Data chunk di ChromaDB (vector embeddings)

Membersihkan:
- Conversations lama
- Documents lama (atau pilihan)
- Collections lain yang tidak perlu
"""
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from app.config import settings
import chromadb
from pathlib import Path
import sys

async def selective_mongodb_cleanup():
    """Clean MongoDB but keep users collection"""
    print("=" * 70)
    print("🧹 Selective Database Cleanup")
    print("=" * 70)
    print()
    
    try:
        client = AsyncIOMotorClient(
            settings.MONGODB_URL,
            serverSelectionTimeoutMS=5000
        )
        
        # Test connection
        await client.admin.command('ping')
        print("✅ Connected to MongoDB")
        print()
        
        db = client[settings.MONGODB_DB_NAME]
        collections = await db.list_collection_names()
        
        if not collections:
            print("✅ Database is already empty")
            client.close()
            return
        
        # Collections to KEEP (always preserve)
        keep_collections = {
            'users',  # User data - CRITICAL, always keep
        }
        
        # Collections that are safe to clean (default)
        # User can choose to keep or clean these
        safe_to_clean = {
            'conversations',  # Chat history
            'messages',  # Individual messages
            'documents',  # Uploaded documents metadata
            'document_chunks',  # Document chunk metadata (not ChromaDB)
        }
        
        # Show all collections and let user choose
        print("📋 All collections found:")
        collection_info = []
        for col in collections:
            count = await db[col].count_documents({})
            is_protected = col in keep_collections
            collection_info.append({
                'name': col,
                'count': count,
                'protected': is_protected
            })
            
            if is_protected:
                print(f"   🔒 {col}: {count} documents (PROTECTED - users)")
            elif col in safe_to_clean:
                print(f"   ⚠️  {col}: {count} documents (safe to clean)")
            else:
                print(f"   ❓ {col}: {count} documents (unknown - will ask)")
        
        print()
        
        # Collections to CLEAN (default: safe_to_clean, unless user chooses otherwise)
        collections_to_clean = [col for col in collections if col not in keep_collections]
        
        # For unknown collections, ask user
        unknown_collections = [
            col for col in collections 
            if col not in keep_collections and col not in safe_to_clean
        ]
        
        if unknown_collections:
            print(f"⚠️  Found {len(unknown_collections)} unknown collections:")
            for col in unknown_collections:
                print(f"   - {col}")
            print()
            response = input(f"Delete unknown collections? (yes/no, default=no): ")
            if response.lower() != 'yes':
                collections_to_clean = [
                    col for col in collections_to_clean 
                    if col in safe_to_clean
                ]
        
        if not collections_to_clean:
            print("✅ No collections to clean (all collections are protected)")
            client.close()
            return
        
        print(f"📊 Found {len(collections)} collections:")
        print()
        
        # Show collections to keep
        keep_list = [col for col in collections if col in keep_collections]
        if keep_list:
            print("🔒 Collections to KEEP (protected):")
            for col in keep_list:
                count = await db[col].count_documents({})
                print(f"   ✅ {col}: {count} documents")
            print()
        
        # Show collections to clean
        print("🗑️  Collections to CLEAN (will be deleted):")
        total_to_delete = 0
        for col in collections_to_clean:
            count = await db[col].count_documents({})
            total_to_delete += count
            print(f"   ⚠️  {col}: {count} documents")
        print()
        
        if total_to_delete == 0:
            print("✅ No data to clean")
            client.close()
            return
        
        print(f"⚠️  Total documents to be deleted: {total_to_delete}")
        print()
        
        # Show user count for reference
        if 'users' in collections:
            user_count = await db.users.count_documents({})
            print(f"📝 Users will be preserved: {user_count} users")
            print()
        
        # Confirmation
        response = input("Do you want to proceed? (yes/no): ")
        
        if response.lower() != 'yes':
            print("\n❌ Cleanup cancelled. No data was deleted.")
            client.close()
            return
        
        # Delete collections
        print(f"\n🗑️  Deleting collections...")
        deleted_count = 0
        for col in collections_to_clean:
            count = await db[col].count_documents({})
            await db[col].drop()
            deleted_count += count
            print(f"   ✅ Deleted collection '{col}' ({count} documents)")
        
        print(f"\n✅ Cleanup complete!")
        print(f"   - Deleted: {deleted_count} documents from {len(collections_to_clean)} collections")
        if 'users' in collections:
            remaining_users = await db.users.count_documents({})
            print(f"   - Preserved: {remaining_users} users")
        
        client.close()
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


def cleanup_chromadb_selective():
    """Clean ChromaDB but keep important collections"""
    print()
    print("=" * 70)
    print("🧹 ChromaDB Selective Cleanup")
    print("=" * 70)
    print()
    
    try:
        # ChromaDB persistent mode
        chroma_path = Path("./chromadb_data")
        if not chroma_path.exists():
            print("✅ ChromaDB data directory does not exist")
            return
        
        print(f"📂 ChromaDB path: {chroma_path.absolute()}")
        print()
        
        client = chromadb.PersistentClient(path=str(chroma_path))
        
        # List all collections
        collections = client.list_collections()
        
        if not collections:
            print("✅ No collections found in ChromaDB")
            return
        
        print(f"📊 Found {len(collections)} collections:")
        print()
        
        # Important collections to keep (usually chunk/embedding data)
        # Adjust these names based on your actual collection names
        keep_patterns = [
            'spbe_regulations',  # Main regulation collection
            'documents',  # Document chunks
            'chunks',  # Chunks
            # Tambahkan pattern lain yang ingin dipertahankan
        ]
        
        collections_to_keep = []
        collections_to_clean = []
        
        for col in collections:
            col_name = col.name
            # Check if collection matches keep patterns
            should_keep = any(pattern in col_name.lower() for pattern in keep_patterns)
            
            if should_keep:
                collections_to_keep.append(col)
                count = col.count()
                print(f"   🔒 {col_name}: {count} items (KEEP)")
            else:
                collections_to_clean.append(col)
                count = col.count()
                print(f"   ⚠️  {col_name}: {count} items (CLEAN)")
        
        print()
        
        if not collections_to_clean:
            print("✅ No ChromaDB collections to clean (all are protected)")
            return
        
        print(f"⚠️  {len(collections_to_clean)} collections will be deleted")
        response = input("Proceed with ChromaDB cleanup? (yes/no): ")
        
        if response.lower() != 'yes':
            print("\n❌ ChromaDB cleanup cancelled")
            return
        
        # Delete collections
        print(f"\n🗑️  Deleting ChromaDB collections...")
        for col in collections_to_clean:
            client.delete_collection(col.name)
            print(f"   ✅ Deleted collection: {col.name}")
        
        print(f"\n✅ ChromaDB cleanup complete!")
        print(f"   - Preserved: {len(collections_to_keep)} collections")
        print(f"   - Deleted: {len(collections_to_clean)} collections")
        
    except Exception as e:
        print(f"⚠️  ChromaDB cleanup error: {e}")
        print("   (This is OK if ChromaDB is not being used)")


async def main():
    """Main cleanup function"""
    print()
    print("This script will clean unnecessary data while preserving:")
    print("  ✅ User accounts (users collection)")
    print("  ✅ ChromaDB chunks/embeddings (vector data)")
    print()
    print("Will clean:")
    print("  🗑️  Old conversations")
    print("  🗑️  Old documents (if you confirm)")
    print("  🗑️  Other unnecessary collections")
    print()
    
    response = input("Continue with selective cleanup? (yes/no): ")
    if response.lower() != 'yes':
        print("❌ Cleanup cancelled")
        return
    
    # Clean MongoDB
    await selective_mongodb_cleanup()
    
    # Clean ChromaDB
    cleanup_chromadb_selective()
    
    print()
    print("=" * 70)
    print("✅ Selective cleanup complete!")
    print("=" * 70)
    print()
    print("Preserved:")
    print("  ✅ User accounts")
    print("  ✅ ChromaDB vector data")
    print()
    print("Next steps:")
    print("  1. Restart backend if running")
    print("  2. Verify users can still login")
    print("  3. Verify ChromaDB search still works")
    print()


if __name__ == "__main__":
    asyncio.run(main())

