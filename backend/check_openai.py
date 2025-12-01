"""
Script untuk mengecek ketersediaan OpenAI API dan models
"""

import os
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from app.config import settings
from app.services.llm_service import llm_service
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def check_openai_config():
    """Cek konfigurasi OpenAI"""
    print("=" * 60)
    print("🔍 CHECKING OpenAI CONFIGURATION")
    print("=" * 60)
    
    # Check API Key dari config (via python-dotenv)
    api_key_config = settings.OPENAI_API_KEY or ""
    
    # Check API Key dari environment variable langsung (opsional)
    api_key_env = os.getenv("OPENAI_API_KEY", "")
    
    # Gunakan yang dari config (utama) atau dari env (fallback)
    api_key = api_key_config or api_key_env
    
    print("\n📋 Configuration Check:")
    
    # Check dari config (utama)
    if api_key_config and api_key_config != "" and api_key_config != "sk-your-openai-api-key-here":
        masked_key = f"{api_key_config[:12]}...{api_key_config[-8:]}" if len(api_key_config) > 20 else api_key_config
        print(f"   ✅ OPENAI_API_KEY dari .env file: {masked_key}")
        key_source = "config"
    else:
        print(f"   ❌ OPENAI_API_KEY dari .env file: NOT SET")
        key_source = None
    
    # Check dari environment variable (opsional, hanya info)
    if api_key_env and api_key_env != "":
        masked_key = f"{api_key_env[:12]}...{api_key_env[-8:]}" if len(api_key_env) > 20 else api_key_env
        print(f"   ℹ️  OPENAI_API_KEY dari system env: {masked_key} (opsional)")
    else:
        print(f"   ℹ️  OPENAI_API_KEY dari system env: NOT SET (ini normal, tidak masalah)")
    
    # Final check
    if not api_key or api_key == "" or api_key == "sk-your-openai-api-key-here":
        print("\n❌ ERROR: OPENAI_API_KEY tidak dikonfigurasi!")
        print("\n💡 Solusi:")
        print("   1. Pastikan file .env ada di folder backend/")
        print("   2. Tambahkan: OPENAI_API_KEY=sk-proj-your-key-here")
        print("   3. Simpan file .env")
        print("   4. Restart backend server jika sedang running")
        return False
    
    print(f"\n   ✅ API Key ditemukan dan siap digunakan ({key_source})")
    
    # Check provider setting
    provider = os.getenv("LLM_PROVIDER", settings.LLM_PROVIDER)
    print(f"\n📌 Provider Setting: LLM_PROVIDER={provider}")
    
    if provider.lower() != "openai":
        print(f"   💡 Untuk menggunakan OpenAI, set LLM_PROVIDER=openai di .env")
    
    return True


def check_openai_client():
    """Cek OpenAI client initialization"""
    print("\n" + "=" * 60)
    print("🔌 CHECKING OpenAI CLIENT")
    print("=" * 60)
    
    if llm_service.openai_client is None:
        print("\n❌ ERROR: OpenAI client tidak terinisialisasi")
        print("\n💡 Kemungkinan penyebab:")
        print("   1. API key tidak valid")
        print("   2. Error saat initialization (cek log)")
        print("   3. Library openai tidak terinstall")
        return False
    
    print("   ✅ OpenAI client terinisialisasi")
    return True


def test_openai_connection():
    """Test koneksi ke OpenAI API"""
    print("\n" + "=" * 60)
    print("🌐 TESTING OpenAI API CONNECTION")
    print("=" * 60)
    
    try:
        # Try simple API call
        client = llm_service.openai_client
        if client is None:
            print("\n❌ Client tidak tersedia")
            return False
        
        # List models (simple test)
        print("\n   🔄 Memanggil OpenAI API...")
        models = client.models.list()
        
        # Get available models
        model_ids = [model.id for model in models.data if model.id.startswith('gpt')]
        
        print(f"\n   ✅ Koneksi berhasil!")
        print(f"\n   📊 Total models ditemukan: {len(model_ids)}")
        print(f"\n   🤖 Available GPT Models:")
        for i, model_id in enumerate(sorted(model_ids), 1):
            print(f"      {i}. {model_id}")
        
        return True
        
    except Exception as e:
        print(f"\n❌ ERROR: Gagal koneksi ke OpenAI API")
        print(f"   Error: {str(e)}")
        print("\n💡 Kemungkinan penyebab:")
        print("   1. API key tidak valid atau expired")
        print("   2. Tidak ada kredensial/credits di OpenAI account")
        print("   3. Network/firewall blocking")
        print("   4. API key tidak memiliki akses ke models")
        return False


def test_openai_model():
    """Test generate dengan OpenAI model"""
    print("\n" + "=" * 60)
    print("🧪 TESTING OpenAI MODEL GENERATION")
    print("=" * 60)
    
    try:
        test_messages = [
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": "Say 'Hello' in one word."}
        ]
        
        print("\n   🔄 Testing dengan model: gpt-4o-mini...")
        
        response = llm_service.generate_chat_completion(
            messages=test_messages,
            model="gpt-4o-mini",
            provider="openai",
            max_tokens=10
        )
        
        print(f"\n   ✅ Test berhasil!")
        print(f"   📝 Response: {response.get('content', 'N/A')}")
        print(f"   🔢 Tokens: {response.get('usage', {}).get('total_tokens', 0)}")
        print(f"   🤖 Model used: {response.get('model', 'N/A')}")
        print(f"   🏢 Provider: {response.get('provider', 'N/A')}")
        
        return True
        
    except Exception as e:
        print(f"\n❌ ERROR: Gagal generate dengan OpenAI")
        print(f"   Error: {str(e)}")
        return False


def main():
    """Main function"""
    print("\n")
    print("🚀 OpenAI Configuration & Connection Checker")
    print("=" * 60)
    
    results = {
        "config": False,
        "client": False,
        "connection": False,
        "generation": False
    }
    
    # Step 1: Check config
    if check_openai_config():
        results["config"] = True
        
        # Step 2: Check client
        if check_openai_client():
            results["client"] = True
            
            # Step 3: Test connection
            if test_openai_connection():
                results["connection"] = True
                
                # Step 4: Test generation
                if test_openai_model():
                    results["generation"] = True
    
    # Summary
    print("\n" + "=" * 60)
    print("📊 SUMMARY")
    print("=" * 60)
    print(f"\n   Configuration: {'✅ OK' if results['config'] else '❌ FAILED'}")
    print(f"   Client Init: {'✅ OK' if results['client'] else '❌ FAILED'}")
    print(f"   API Connection: {'✅ OK' if results['connection'] else '❌ FAILED'}")
    print(f"   Model Generation: {'✅ OK' if results['generation'] else '❌ FAILED'}")
    
    if all(results.values()):
        print("\n   🎉 SEMUA TEST PASSED! OpenAI siap digunakan.")
        print("\n   💡 Next steps:")
        print("      - Set LLM_PROVIDER=openai di .env untuk menggunakan OpenAI")
        print("      - Atau pilih model OpenAI di frontend Models page")
    else:
        print("\n   ⚠️  Beberapa test gagal. Cek error di atas.")
    
    print("\n" + "=" * 60)
    
    return all(results.values())


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)

