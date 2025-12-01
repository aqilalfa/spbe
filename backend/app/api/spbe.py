"""
SPBE-specific API Endpoints
Provides access to regulation interconnection and compliance features
"""

from fastapi import APIRouter, HTTPException, Depends
from typing import List, Dict, Any, Optional
from pydantic import BaseModel
import logging

from app.services.regulation_interconnection import regulation_interconnection
from app.services.compliance_checker import compliance_checker, InstitutionType, ComplianceLevel
from app.api.dependencies import get_current_user

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/spbe", tags=["SPBE Features"])


# Pydantic Models for Request/Response
class ComplianceCheckRequest(BaseModel):
    """Request model for compliance check"""
    institution_type: str
    requirement_keys: Optional[List[str]] = None


class RegulationSearchRequest(BaseModel):
    """Request model for regulation search by topic"""
    topic: str
    include_inactive: bool = False


# ==================== Regulation Interconnection Endpoints ====================

@router.get("/regulations/interconnection/{doc_number}")
async def get_regulation_interconnection(
    doc_number: str,
    current_user: Dict = Depends(get_current_user)
):
    """
    Get regulation relationships and interconnections
    
    Args:
        doc_number: Document number (e.g., "Perpres 95/2018")
        
    Returns:
        Related regulations with relationship types
        
    Example:
        GET /api/v1/spbe/regulations/interconnection/Perpres 95/2018
    """
    try:
        logger.info(f"User {current_user['id']} requesting interconnection for: {doc_number}")
        
        related = regulation_interconnection.find_related_regulations(doc_number)
        hierarchy = regulation_interconnection.get_regulation_hierarchy(doc_number)
        
        if not related and not hierarchy:
            raise HTTPException(
                status_code=404,
                detail=f"Regulation '{doc_number}' not found in interconnection database"
            )
        
        return {
            "success": True,
            "regulation": doc_number,
            "related_regulations": related,
            "hierarchy": hierarchy,
            "total_related": len(related)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting interconnection for {doc_number}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/regulations/by-topic")
async def get_regulations_by_topic(
    topic: str,
    current_user: Dict = Depends(get_current_user)
):
    """
    Get all regulations related to a specific SPBE topic
    
    Args:
        topic: Topic keyword (e.g., "arsitektur spbe", "keamanan informasi")
        
    Returns:
        List of regulations covering that topic
        
    Example:
        GET /api/v1/spbe/regulations/by-topic?topic=arsitektur%20spbe
    """
    try:
        logger.info(f"User {current_user['id']} searching regulations for topic: {topic}")
        
        regulations = regulation_interconnection.get_regulations_by_topic(topic)
        
        return {
            "success": True,
            "topic": topic,
            "regulations": regulations,
            "total": len(regulations)
        }
        
    except Exception as e:
        logger.error(f"Error searching regulations by topic '{topic}': {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/regulations/active")
async def get_active_regulations(
    current_user: Dict = Depends(get_current_user)
):
    """
    Get all active SPBE regulations
    
    Returns:
        List of all active regulations
        
    Example:
        GET /api/v1/spbe/regulations/active
    """
    try:
        logger.info(f"User {current_user['id']} requesting all active regulations")
        
        active = regulation_interconnection.get_all_active_regulations()
        
        return {
            "success": True,
            "regulations": active,
            "total": len(active)
        }
        
    except Exception as e:
        logger.error(f"Error getting active regulations: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== Compliance Checker Endpoints ====================

@router.post("/compliance/check")
async def check_compliance(
    request: ComplianceCheckRequest,
    current_user: Dict = Depends(get_current_user)
):
    """
    Check SPBE compliance for institution
    
    Request Body:
        - institution_type: Type of institution (instansi_pusat, pemerintah_provinsi, etc.)
        - requirement_keys: Optional list of specific requirements to check
        
    Returns:
        Compliance checklist with applicability
        
    Example:
        POST /api/v1/spbe/compliance/check
        {
            "institution_type": "instansi_pusat",
            "requirement_keys": ["arsitektur_spbe", "keamanan_informasi"]
        }
    """
    try:
        logger.info(f"User {current_user['id']} checking compliance for: {request.institution_type}")
        
        # Parse institution type
        try:
            institution = InstitutionType(request.institution_type)
        except ValueError:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid institution type. Must be one of: {[e.value for e in InstitutionType]}"
            )
        
        if request.requirement_keys:
            # Check specific requirements
            results = []
            for req_key in request.requirement_keys:
                result = compliance_checker.check_requirement(req_key, institution)
                if result:
                    results.append(result)
            
            return {
                "success": True,
                "institution_type": request.institution_type,
                "requirements_checked": len(results),
                "results": results
            }
        else:
            # Get full checklist
            checklist = compliance_checker.get_compliance_checklist(institution)
            summary = compliance_checker.get_compliance_summary(institution)
            
            return {
                "success": True,
                "institution_type": request.institution_type,
                "checklist": checklist,
                "summary": summary
            }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error checking compliance: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/compliance/mandatory/{institution_type}")
async def get_mandatory_requirements(
    institution_type: str,
    current_user: Dict = Depends(get_current_user)
):
    """
    Get only mandatory SPBE requirements for institution type
    
    Args:
        institution_type: Type of institution
        
    Returns:
        List of mandatory requirements
        
    Example:
        GET /api/v1/spbe/compliance/mandatory/instansi_pusat
    """
    try:
        logger.info(f"User {current_user['id']} requesting mandatory requirements for: {institution_type}")
        
        # Parse institution type
        try:
            institution = InstitutionType(institution_type)
        except ValueError:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid institution type. Must be one of: {[e.value for e in InstitutionType]}"
            )
        
        mandatory = compliance_checker.get_mandatory_requirements(institution)
        
        return {
            "success": True,
            "institution_type": institution_type,
            "mandatory_requirements": mandatory,
            "total": len(mandatory)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting mandatory requirements: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/compliance/by-regulation/{regulation_number}")
async def get_requirements_by_regulation(
    regulation_number: str,
    current_user: Dict = Depends(get_current_user)
):
    """
    Get all SPBE requirements from a specific regulation
    
    Args:
        regulation_number: Regulation number (e.g., "Perpres 95/2018")
        
    Returns:
        List of requirements from that regulation
        
    Example:
        GET /api/v1/spbe/compliance/by-regulation/Perpres%2095/2018
    """
    try:
        logger.info(f"User {current_user['id']} requesting requirements from: {regulation_number}")
        
        requirements = compliance_checker.get_requirements_by_regulation(regulation_number)
        
        return {
            "success": True,
            "regulation": regulation_number,
            "requirements": requirements,
            "total": len(requirements)
        }
        
    except Exception as e:
        logger.error(f"Error getting requirements from {regulation_number}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== Health Check ====================

@router.get("/health")
async def spbe_features_health():
    """
    Health check for SPBE features
    
    Returns:
        Status of all SPBE services
    """
    try:
        # Test each service
        services_status = {
            "regulation_interconnection": {
                "available": True,
                "total_regulations": len(regulation_interconnection.get_all_active_regulations())
            },
            "compliance_checker": {
                "available": True,
                "total_requirements": len(compliance_checker.SPBE_REQUIREMENTS)
            }
        }
        
        return {
            "success": True,
            "message": "All SPBE features operational",
            "services": services_status
        }
        
    except Exception as e:
        logger.error(f"SPBE features health check failed: {e}")
        return {
            "success": False,
            "message": "Some SPBE features may not be operational",
            "error": str(e)
        }

