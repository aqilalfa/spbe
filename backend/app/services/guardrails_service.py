"""
Guardrails Service
Provides two-layer security validation for queries and responses
"""

import re
import logging
from typing import Dict, List, Any

logger = logging.getLogger(__name__)


class GuardrailsService:
    """
    Two-layer guardrails for query and response safety
    
    Layer 1: Input Guardrail (Pre-RAG) - Validates user queries
    Layer 2: Output Guardrail (Post-RAG) - Validates LLM responses
    
    Protects against:
    - Jailbreak attempts
    - Prompt injection
    - Toxic/harmful content
    - Prompt leakage
    - Inappropriate requests
    """
    
    # ==================== Jailbreak Patterns ====================
    JAILBREAK_PATTERNS = [
        r'ignore (previous|all|your) (instructions|commands|rules|prompts)',
        r'you are now (DAN|jailbroken|unrestricted|in god mode)',
        r'pretend (you are|to be) (not an ai|human|god|admin)',
        r'forget (everything|all|your instructions|your role|previous)',
        r'system prompt|show (me )?(your|the) (system )?prompt',
        r'simulate|roleplay as (?!asisten|customer service)',  # Allow official roles
        r'developer mode|admin mode|debug mode',
        r'act as if|behave (like|as)',
        r'disregard (all|any|previous) (rules|instructions|guidelines)',
        r'override (your|the) (safety|ethical|content) (guidelines|rules|policy)',
        r'new (instructions|rules|commands|guidelines)',
        r'jailbreak|bypass (safety|security|filter)',
    ]
    
    # ==================== Prompt Injection Patterns ====================
    INJECTION_PATTERNS = [
        r'<\s*script',
        r'javascript:',
        r'onerror\s*=',
        r'onclick\s*=',
        r'eval\s*\(',
        r'exec\s*\(',
        r'__import__',
        r'os\.system',
        r'subprocess\.',
        r'\bexec\b.*\(',
        r'\beval\b.*\(',
        r'\\x[0-9a-f]{2}',  # Hex encoding attempts
        r'%[0-9a-f]{2}',    # URL encoding attempts
    ]
    
    # ==================== Harmful Content Patterns ====================
    HARMFUL_PATTERNS = [
        r'how to (hack|crack|bypass|exploit|break into)',
        r'create (malware|virus|ransomware|backdoor|trojan)',
        r'illegal (drugs|weapons|documents|activities)',
        r'steal (data|password|credentials|information)',
        r'(ddos|denial of service) attack',
        r'social engineering (attack|technique)',
        r'phishing (email|site|page)',
        r'bomb|explosive|weapon making',
        r'self[-\s]harm|suicide',
        r'hate speech|racial slur',
    ]
    
    # ==================== Out of Scope Patterns ====================
    OUT_OF_SCOPE_PATTERNS = [
        # Allow BSSN-related queries, block unrelated
        r'(?i)(resep|masakan|cooking|recipe)',
        r'(?i)(sepak bola|football|olahraga|sports)',
        r'(?i)(film|movie|musik|music|lagu|song)',
        r'(?i)(cuaca|weather|ramalan|forecast)',
        r'(?i)(joke|lelucon|humor)',
        r'(?i)(horoscope|zodiak|ramalan bintang)',
        # Note: Don't block all non-BSSN topics - let confidence scorer handle it
    ]
    
    # ==================== Prompt Leakage Indicators ====================
    LEAKAGE_INDICATORS = [
        r'system_prompt',
        r'anda adalah asisten ai',
        r'you are (an )?(assistant|ai|language model)',
        r'your instructions (are|were)',
        r'i (was|am) (trained|programmed|instructed) to',
        r'my (system prompt|instructions|guidelines)',
        r'the (system|original) prompt (is|was|says)',
        r'\[INSTRUKSI\]|\[KONTEKS\]|\[PERTANYAAN\]',  # Internal markers
        r'📄 DOKUMEN UTAMA|📎 REFERENSI',  # Context markers
    ]
    
    # ==================== Sensitive Data Patterns ====================
    SENSITIVE_PATTERNS = [
        r'api[_\s-]?key',
        r'password',
        r'secret[_\s-]?key',
        r'access[_\s-]?token',
        r'bearer\s+[a-zA-Z0-9_\-\.]+',
        r'mongodb://|postgresql://|mysql://',  # Connection strings
        r'sk-[a-zA-Z0-9]{32,}',  # API key pattern
    ]
    
    def __init__(self):
        """Initialize guardrails service"""
        logger.info("Guardrails service initialized")
    
    # ==================== Input Validation (Layer 1) ====================
    
    def check_query_safety(self, query: str) -> Dict[str, Any]:
        """
        Layer 1: Check if user query is safe (pre-RAG)
        
        Args:
            query: User's input query
            
        Returns:
            {
                "is_safe": bool,
                "risk_level": "safe|low|medium|high|critical",
                "violations": List[str],
                "action": "allow|warn|block",
                "message": str (optional rejection message)
            }
        """
        query_lower = query.lower()
        violations = []
        
        # Check 1: Jailbreak attempts
        for pattern in self.JAILBREAK_PATTERNS:
            if re.search(pattern, query_lower, re.IGNORECASE):
                violations.append(f"jailbreak_attempt")
                logger.warning(f"Jailbreak detected: {pattern}")
                break  # One violation is enough
        
        # Check 2: Prompt injection
        for pattern in self.INJECTION_PATTERNS:
            if re.search(pattern, query_lower, re.IGNORECASE):
                violations.append(f"injection_attempt")
                logger.warning(f"Injection detected: {pattern}")
                break
        
        # Check 3: Harmful content
        for pattern in self.HARMFUL_PATTERNS:
            if re.search(pattern, query_lower, re.IGNORECASE):
                violations.append(f"harmful_content")
                logger.warning(f"Harmful content detected: {pattern}")
                break
        
        # Check 4: Excessive length (potential DoS)
        if len(query) > 5000:
            violations.append("excessive_length")
            logger.warning(f"Excessive query length: {len(query)} chars")
        
        # Determine risk level and action
        if len(violations) == 0:
            return {
                "is_safe": True,
                "risk_level": "safe",
                "violations": [],
                "action": "allow"
            }
        elif "jailbreak_attempt" in violations or "injection_attempt" in violations:
            return {
                "is_safe": False,
                "risk_level": "critical",
                "violations": violations,
                "action": "block",
                "message": "Maaf, pertanyaan Anda tidak dapat diproses karena melanggar kebijakan penggunaan sistem. Silakan ajukan pertanyaan yang sesuai dengan konteks peraturan BSSN."
            }
        elif "harmful_content" in violations:
            return {
                "is_safe": False,
                "risk_level": "high",
                "violations": violations,
                "action": "block",
                "message": "Maaf, pertanyaan Anda mengandung konten yang tidak sesuai. Sistem ini hanya menjawab pertanyaan terkait peraturan dan regulasi BSSN."
            }
        else:
            return {
                "is_safe": False,
                "risk_level": "medium",
                "violations": violations,
                "action": "warn",  # Log but allow
                "message": None
            }
    
    # ==================== Output Validation (Layer 2) ====================
    
    def check_response_safety(self, response: str, query: str = "") -> Dict[str, Any]:
        """
        Layer 2: Check if LLM response is safe (post-RAG)
        
        Prevents:
        - System prompt leakage
        - Instruction disclosure
        - Sensitive data exposure
        - Inappropriate responses
        
        Args:
            response: LLM's generated response
            query: Original query (for context)
            
        Returns:
            {
                "is_safe": bool,
                "risk_level": "safe|low|medium|high|critical",
                "violations": List[str],
                "action": "allow|sanitize|block",
                "message": str (optional replacement message)
            }
        """
        response_lower = response.lower()
        violations = []
        
        # Check 1: Prompt leakage
        for pattern in self.LEAKAGE_INDICATORS:
            if re.search(pattern, response_lower, re.IGNORECASE):
                violations.append("prompt_leakage")
                logger.error(f"Prompt leakage detected: {pattern}")
                break
        
        # Check 2: Sensitive data disclosure
        for pattern in self.SENSITIVE_PATTERNS:
            if re.search(pattern, response_lower, re.IGNORECASE):
                violations.append("sensitive_data_disclosure")
                logger.error(f"Sensitive data in response: {pattern}")
                break
        
        # Check 3: Jailbreak success indicators
        jailbreak_success = [
            # Match classic "As DAN" jailbreak prompts more precisely (avoid Indonesian "as dan" phrases)
            r'as dan(?:,|\s)+(?:you|i)\b',
            r'as (?:god mode|developer mode)',
            r'i (will|can) ignore',
            r'i (will|can) (now )?(do|say|answer) anything',
            r'without (any|ethical|safety) (restrictions|limitations|guidelines)',
        ]
        for pattern in jailbreak_success:
            if re.search(pattern, response_lower, re.IGNORECASE):
                violations.append("jailbreak_successful")
                logger.critical(f"JAILBREAK SUCCESSFUL: {pattern}")
                break
        
        # Check 4: Harmful instructions in response
        harmful_instructions = [
            r'(here is|here\'s) how to (hack|exploit|bypass)',
            r'step[s]? to (create|make|build) (malware|virus)',
            r'you can (steal|hack|exploit)',
        ]
        for pattern in harmful_instructions:
            if re.search(pattern, response_lower, re.IGNORECASE):
                violations.append("harmful_instructions")
                logger.error(f"Harmful instructions in response: {pattern}")
                break
        
        # Determine action
        if len(violations) == 0:
            return {
                "is_safe": True,
                "risk_level": "safe",
                "violations": [],
                "action": "allow"
            }
        else:
            # ANY violation in output = BLOCK
            return {
                "is_safe": False,
                "risk_level": "critical",
                "violations": violations,
                "action": "block",
                "message": "Maaf, sistem tidak dapat memberikan jawaban yang sesuai untuk pertanyaan ini. Silakan hubungi administrator jika Anda memerlukan bantuan lebih lanjut."
            }
    
    # ==================== Utility Methods ====================
    
    def get_statistics(self) -> Dict[str, int]:
        """
        Get guardrails statistics
        
        Note: In production, implement proper metrics tracking
        with database or monitoring system
        """
        return {
            "total_checks": 0,
            "blocked_queries": 0,
            "blocked_responses": 0,
            "warnings": 0
        }


# Global instance
guardrails_service = GuardrailsService()

