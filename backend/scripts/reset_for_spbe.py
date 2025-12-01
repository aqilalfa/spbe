"""
Database Reset Script for SPBE Transformation
CAUTION: This will delete ALL existing documents and conversations!

This script:
1. Clears all ChromaDB collections
2. Clears MongoDB documents and conversations
3. Optionally uploads core SPBE documents

Usage:
    python -m scripts.reset_for_spbe --confirm
    python -m scripts.reset_for_spbe --confirm --upload-docs
"""

import asyncio
import argparse
import sys
import os
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.database import Database, get_vector_db
from app.config import settings
from app.services.document_service import DocumentService
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def reset_vector_database():
    """
    Clear all collections in ChromaDB
    """
    logger.info("=" * 70)
    logger.info("RESETTING CHROMADB VECTOR DATABASE")
    logger.info("=" * 70)
    
    try:
        # Get ChromaDB client
        await Database.connect_chroma()
        client = get_vector_db()
        
        if not client:
            logger.error("Failed to connect to ChromaDB")
            return False
        
        # List all collections
        collections = client.list_collections()
        logger.info(f"Found {len(collections)} collection(s) in ChromaDB")
        
        # Delete each collection
        for collection in collections:
            collection_name = collection.name
            logger.info(f"Deleting collection: {collection_name}")
            try:
                client.delete_collection(name=collection_name)
                logger.info(f"✅ Deleted: {collection_name}")
            except Exception as e:
                logger.error(f"❌ Error deleting {collection_name}: {e}")
        
        logger.info("✅ ChromaDB reset complete")
        return True
        
    except Exception as e:
        logger.error(f"❌ Error resetting ChromaDB: {e}")
        return False


async def reset_mongodb_documents():
    """
    Clear documents and conversations from MongoDB
    """
    logger.info("\n" + "=" * 70)
    logger.info("RESETTING MONGODB DOCUMENTS & CONVERSATIONS")
    logger.info("=" * 70)
    
    try:
        # Connect to MongoDB
        await Database.connect_db()
        db = Database.get_db()
        
        # Collections to clear
        collections_to_clear = [
            "documents",
            "conversations",
            "messages"
        ]
        
        for collection_name in collections_to_clear:
            try:
                result = await db[collection_name].delete_many({})
                logger.info(f"✅ Cleared {collection_name}: {result.deleted_count} documents deleted")
            except Exception as e:
                logger.error(f"❌ Error clearing {collection_name}: {e}")
        
        logger.info("✅ MongoDB reset complete")
        return True
        
    except Exception as e:
        logger.error(f"❌ Error resetting MongoDB: {e}")
        return False


async def upload_core_spbe_documents():
    """
    Upload core SPBE documents to the system
    
    Expected documents (place in uploads/spbe_core/):
    1. Perpres_95_2018_SPBE.pdf
    2. Permenpan_RB_59_2020_Arsitektur_SPBE.pdf
    3. PP_71_2019_PSE.pdf
    4. UU_19_2016_ITE.pdf
    """
    logger.info("\n" + "=" * 70)
    logger.info("UPLOADING CORE SPBE DOCUMENTS")
    logger.info("=" * 70)
    
    # Define core documents
    core_documents = [
        {
            "filename": "Perpres_95_2018_SPBE.pdf",
            "description": "Peraturan Presiden Nomor 95 Tahun 2018 tentang Sistem Pemerintahan Berbasis Elektronik"
        },
        {
            "filename": "Permenpan_RB_59_2020_Arsitektur_SPBE.pdf",
            "description": "Peraturan Menteri Pendayagunaan Aparatur Negara dan Reformasi Birokrasi Nomor 59 Tahun 2020 tentang Arsitektur SPBE"
        },
        {
            "filename": "PP_71_2019_PSE.pdf",
            "description": "Peraturan Pemerintah Nomor 71 Tahun 2019 tentang Penyelenggaraan Sistem dan Transaksi Elektronik"
        },
        {
            "filename": "UU_19_2016_ITE.pdf",
            "description": "Undang-Undang Nomor 19 Tahun 2016 tentang Perubahan atas UU 11/2008 tentang ITE"
        }
    ]
    
    # Path to SPBE documents
    spbe_docs_path = Path("uploads/spbe_core")
    
    if not spbe_docs_path.exists():
        logger.warning(f"⚠️ Directory not found: {spbe_docs_path}")
        logger.info("Creating directory for SPBE documents...")
        spbe_docs_path.mkdir(parents=True, exist_ok=True)
        logger.info(f"\n📁 Please place SPBE documents in: {spbe_docs_path.absolute()}")
        logger.info("\nExpected files:")
        for doc in core_documents:
            logger.info(f"  - {doc['filename']}")
        logger.info("\nRun this script again with --upload-docs after placing the files.")
        return False
    
    # Initialize document service
    document_service = DocumentService()
    
    uploaded_count = 0
    failed_count = 0
    
    for doc in core_documents:
        file_path = spbe_docs_path / doc["filename"]
        
        if not file_path.exists():
            logger.warning(f"⚠️ File not found: {doc['filename']}")
            logger.info(f"   Expected at: {file_path.absolute()}")
            failed_count += 1
            continue
        
        try:
            logger.info(f"\n📄 Uploading: {doc['filename']}")
            logger.info(f"   Description: {doc['description']}")
            
            # Open and upload file
            with open(file_path, 'rb') as f:
                result = document_service.upload_document(
                    file=f,
                    filename=doc["filename"],
                    collection_name=settings.CHROMA_COLLECTION_NAME
                )
            
            logger.info(f"   ✅ Uploaded successfully!")
            logger.info(f"   - Document ID: {result['document_id']}")
            logger.info(f"   - Chunks created: {result['chunks_created']}")
            logger.info(f"   - Processing time: {result['processing_time']:.2f}s")
            uploaded_count += 1
            
        except Exception as e:
            logger.error(f"   ❌ Error uploading {doc['filename']}: {e}")
            failed_count += 1
    
    logger.info("\n" + "=" * 70)
    logger.info(f"UPLOAD SUMMARY: {uploaded_count} successful, {failed_count} failed")
    logger.info("=" * 70)
    
    return uploaded_count > 0


async def main():
    """
    Main reset function
    """
    parser = argparse.ArgumentParser(
        description="Reset database for SPBE transformation",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  Reset databases (interactive confirmation):
    python -m scripts.reset_for_spbe

  Reset databases (skip confirmation):
    python -m scripts.reset_for_spbe --confirm

  Reset and upload SPBE documents:
    python -m scripts.reset_for_spbe --confirm --upload-docs
        """
    )
    
    parser.add_argument(
        "--confirm",
        action="store_true",
        help="Skip confirmation prompt"
    )
    
    parser.add_argument(
        "--upload-docs",
        action="store_true",
        help="Upload core SPBE documents after reset"
    )
    
    args = parser.parse_args()
    
    # Warning message
    print("\n" + "=" * 70)
    print("⚠️  WARNING: SPBE DATABASE RESET")
    print("=" * 70)
    print("\nThis will:")
    print("  1. DELETE all documents from ChromaDB")
    print("  2. DELETE all conversations and messages from MongoDB")
    print("  3. CLEAR the entire vector database")
    print("\nThis action CANNOT be undone!")
    print("=" * 70)
    
    if not args.confirm:
        response = input("\nAre you sure you want to continue? Type 'YES' to confirm: ")
        if response != "YES":
            print("\n❌ Reset cancelled.")
            return
    
    print("\n🚀 Starting SPBE database reset...\n")
    
    try:
        # Step 1: Reset ChromaDB
        success_chromadb = await reset_vector_database()
        
        # Step 2: Reset MongoDB
        success_mongodb = await reset_mongodb_documents()
        
        # Step 3: Upload SPBE documents (if requested)
        if args.upload_docs:
            success_upload = await upload_core_spbe_documents()
        else:
            logger.info("\n⚠️ Skipping document upload (use --upload-docs to enable)")
            success_upload = None
        
        # Summary
        print("\n" + "=" * 70)
        print("RESET SUMMARY")
        print("=" * 70)
        print(f"ChromaDB Reset:  {'✅ SUCCESS' if success_chromadb else '❌ FAILED'}")
        print(f"MongoDB Reset:   {'✅ SUCCESS' if success_mongodb else '❌ FAILED'}")
        if success_upload is not None:
            print(f"Document Upload: {'✅ SUCCESS' if success_upload else '⚠️ INCOMPLETE'}")
        print("=" * 70)
        
        if success_chromadb and success_mongodb:
            print("\n✅ Database reset complete!")
            print("\n📝 Next steps:")
            print("   1. If you haven't uploaded documents, place SPBE PDFs in: uploads/spbe_core/")
            print("   2. Run: python -m scripts.reset_for_spbe --confirm --upload-docs")
            print("   3. Start the application and verify the SPBE Knowledge Assistant")
        else:
            print("\n❌ Reset incomplete. Please check errors above.")
        
    except Exception as e:
        logger.error(f"\n❌ Fatal error during reset: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        # Close connections
        try:
            await Database.close_db()
            await Database.close_chroma()
        except:
            pass


if __name__ == "__main__":
    asyncio.run(main())


