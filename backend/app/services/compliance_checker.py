"""
Compliance Checker Service
Check institutional compliance with SPBE requirements
"""

import logging
from typing import List, Dict, Any, Optional
from enum import Enum

logger = logging.getLogger(__name__)


class InstitutionType(Enum):
    """Types of government institutions"""
    PUSAT = "instansi_pusat"
    PROVINSI = "pemerintah_provinsi"
    KABUPATEN = "pemerintah_kabupaten"
    KOTA = "pemerintah_kota"


class ComplianceLevel(Enum):
    """Compliance requirement levels"""
    MANDATORY = "wajib"
    RECOMMENDED = "direkomendasikan"
    OPTIONAL = "opsional"


class ComplianceChecker:
    """
    Check compliance against SPBE regulations:
    - Required components (Arsitektur SPBE, PPID, etc.)
    - Mandatory documents
    - Implementation deadlines
    - Audit requirements
    """
    
    # SPBE Requirements based on regulations
    SPBE_REQUIREMENTS = {
        'arsitektur_spbe': {
            'name': 'Arsitektur SPBE',
            'regulation': 'Perpres 95/2018 Pasal 12, Permenpan RB 59/2020',
            'level': ComplianceLevel.MANDATORY,
            'applies_to': [InstitutionType.PUSAT, InstitutionType.PROVINSI, InstitutionType.KABUPATEN, InstitutionType.KOTA],
            'description': 'Setiap instansi wajib memiliki Arsitektur SPBE yang mencakup domain proses bisnis, data dan informasi, infrastruktur, aplikasi, dan keamanan',
            'deadline': '2020 (2 tahun sejak Perpres 95/2018)',
            'deliverables': [
                'Dokumen Arsitektur SPBE',
                'Peta Rencana SPBE',
                'Referensi Arsitektur per Domain'
            ]
        },
        'peta_rencana_spbe': {
            'name': 'Peta Rencana SPBE',
            'regulation': 'Permenpan RB 59/2020 Pasal 20',
            'level': ComplianceLevel.MANDATORY,
            'applies_to': [InstitutionType.PUSAT, InstitutionType.PROVINSI],
            'description': 'Dokumen perencanaan implementasi SPBE dalam periode 5 tahun',
            'deadline': 'Setiap 5 tahun',
            'deliverables': [
                'Peta Rencana SPBE 5 Tahun',
                'Rencana Kerja Tahunan SPBE'
            ]
        },
        'keamanan_informasi': {
            'name': 'Manajemen Keamanan Informasi',
            'regulation': 'Perpres 95/2018 Pasal 17, Perka BSSN 4/2021',
            'level': ComplianceLevel.MANDATORY,
            'applies_to': [InstitutionType.PUSAT, InstitutionType.PROVINSI, InstitutionType.KABUPATEN, InstitutionType.KOTA],
            'description': 'Implementasi manajemen keamanan informasi sesuai standar ISO 27001 atau SNI',
            'deadline': 'Berkelanjutan',
            'deliverables': [
                'Kebijakan Keamanan Informasi',
                'Risk Assessment',
                'Incident Response Plan',
                'Audit Keamanan Berkala'
            ]
        },
        'ppid': {
            'name': 'Pejabat Pengelola Informasi dan Dokumentasi',
            'regulation': 'Perpres 95/2018 Pasal 27',
            'level': ComplianceLevel.MANDATORY,
            'applies_to': [InstitutionType.PUSAT, InstitutionType.PROVINSI, InstitutionType.KABUPATEN, InstitutionType.KOTA],
            'description': 'Penunjukan PPID untuk mengelola dokumentasi dan informasi SPBE',
            'deadline': 'Segera setelah Perpres 95/2018',
            'deliverables': [
                'SK Penunjukan PPID',
                'Tim Pengelola Dokumentasi SPBE'
            ]
        },
        'interoperabilitas': {
            'name': 'Interoperabilitas Sistem',
            'regulation': 'Perpres 95/2018 Pasal 14, Permenpan RB 59/2020 Pasal 15',
            'level': ComplianceLevel.MANDATORY,
            'applies_to': [InstitutionType.PUSAT, InstitutionType.PROVINSI],
            'description': 'Sistem SPBE harus mendukung pertukaran data dan interoperabilitas dengan sistem lain',
            'deadline': 'Pada implementasi sistem baru',
            'deliverables': [
                'Spesifikasi API',
                'Data Exchange Format (JSON/XML)',
                'Katalog Data dan Layanan'
            ]
        },
        'audit_tik': {
            'name': 'Audit TIK Berkala',
            'regulation': 'Perpres 95/2018 Pasal 23',
            'level': ComplianceLevel.MANDATORY,
            'applies_to': [InstitutionType.PUSAT, InstitutionType.PROVINSI],
            'description': 'Audit TIK dilakukan minimal 1 tahun sekali',
            'deadline': 'Setiap tahun',
            'deliverables': [
                'Laporan Hasil Audit TIK',
                'Rekomendasi Perbaikan',
                'Rencana Tindak Lanjut'
            ]
        },
        'penilaian_spbe': {
            'name': 'Penilaian SPBE',
            'regulation': 'Permenpan RB 59/2020 Pasal 30',
            'level': ComplianceLevel.MANDATORY,
            'applies_to': [InstitutionType.PUSAT, InstitutionType.PROVINSI, InstitutionType.KABUPATEN, InstitutionType.KOTA],
            'description': 'Penilaian tingkat kematangan SPBE oleh instansi pembina',
            'deadline': 'Setiap tahun',
            'deliverables': [
                'Self-Assessment SPBE',
                'Dokumentasi Bukti Dukung',
                'Rencana Peningkatan'
            ]
        },
        'data_center': {
            'name': 'Infrastruktur Data Center/Cloud',
            'regulation': 'Perpres 95/2018 Pasal 18',
            'level': ComplianceLevel.RECOMMENDED,
            'applies_to': [InstitutionType.PUSAT, InstitutionType.PROVINSI],
            'description': 'Penggunaan data center pemerintah atau cloud computing yang memenuhi standar',
            'deadline': 'Sesuai roadmap TIK instansi',
            'deliverables': [
                'Dokumen Infrastruktur TIK',
                'SLA dengan Provider',
                'Disaster Recovery Plan'
            ]
        },
        'tte': {
            'name': 'Tanda Tangan Elektronik',
            'regulation': 'UU 11/2008, PP 71/2019',
            'level': ComplianceLevel.RECOMMENDED,
            'applies_to': [InstitutionType.PUSAT, InstitutionType.PROVINSI],
            'description': 'Implementasi TTE untuk dokumen elektronik resmi',
            'deadline': 'Sesuai kebutuhan instansi',
            'deliverables': [
                'Sertifikat Elektronik',
                'Integrasi TTE ke Sistem',
                'SOP Penggunaan TTE'
            ]
        }
    }
    
    def __init__(self):
        """Initialize compliance checker"""
        pass
    
    def check_requirement(self, requirement_key: str, institution_type: InstitutionType) -> Dict[str, Any]:
        """
        Check specific SPBE requirement for institution type
        
        Args:
            requirement_key: Requirement key (e.g., "arsitektur_spbe")
            institution_type: Type of institution
            
        Returns:
            Requirement details with applicability
        """
        if requirement_key not in self.SPBE_REQUIREMENTS:
            logger.warning(f"Requirement '{requirement_key}' not found")
            return {}
        
        requirement = self.SPBE_REQUIREMENTS[requirement_key]
        
        is_applicable = institution_type in requirement['applies_to']
        
        return {
            'requirement_key': requirement_key,
            'name': requirement['name'],
            'regulation': requirement['regulation'],
            'level': requirement['level'].value,
            'is_applicable': is_applicable,
            'description': requirement['description'],
            'deadline': requirement['deadline'],
            'deliverables': requirement['deliverables']
        }
    
    def get_compliance_checklist(self, institution_type: InstitutionType) -> List[Dict[str, Any]]:
        """
        Get full compliance checklist for institution type
        
        Args:
            institution_type: Type of institution
            
        Returns:
            List of all applicable requirements
        """
        checklist = []
        
        for req_key, req_data in self.SPBE_REQUIREMENTS.items():
            if institution_type in req_data['applies_to']:
                checklist.append({
                    'requirement_key': req_key,
                    'name': req_data['name'],
                    'regulation': req_data['regulation'],
                    'level': req_data['level'].value,
                    'description': req_data['description'],
                    'deadline': req_data['deadline'],
                    'deliverables': req_data['deliverables']
                })
        
        # Sort by level (mandatory first)
        level_order = {ComplianceLevel.MANDATORY.value: 0, ComplianceLevel.RECOMMENDED.value: 1, ComplianceLevel.OPTIONAL.value: 2}
        checklist.sort(key=lambda x: level_order.get(x['level'], 999))
        
        logger.info(f"Generated compliance checklist for {institution_type.value}: {len(checklist)} requirements")
        return checklist
    
    def get_mandatory_requirements(self, institution_type: InstitutionType) -> List[Dict[str, Any]]:
        """
        Get only mandatory requirements for institution type
        
        Args:
            institution_type: Type of institution
            
        Returns:
            List of mandatory requirements
        """
        all_requirements = self.get_compliance_checklist(institution_type)
        mandatory = [r for r in all_requirements if r['level'] == ComplianceLevel.MANDATORY.value]
        
        logger.info(f"Found {len(mandatory)} mandatory requirements for {institution_type.value}")
        return mandatory
    
    def get_requirements_by_regulation(self, regulation_number: str) -> List[Dict[str, Any]]:
        """
        Get all requirements from a specific regulation
        
        Args:
            regulation_number: Regulation number (e.g., "Perpres 95/2018")
            
        Returns:
            List of requirements from that regulation
        """
        matching = []
        
        for req_key, req_data in self.SPBE_REQUIREMENTS.items():
            if regulation_number in req_data['regulation']:
                matching.append({
                    'requirement_key': req_key,
                    'name': req_data['name'],
                    'level': req_data['level'].value,
                    'description': req_data['description'],
                    'applies_to': [t.value for t in req_data['applies_to']]
                })
        
        logger.info(f"Found {len(matching)} requirements from {regulation_number}")
        return matching
    
    def get_compliance_summary(self, institution_type: InstitutionType) -> Dict[str, Any]:
        """
        Get summary of compliance requirements
        
        Args:
            institution_type: Type of institution
            
        Returns:
            Summary statistics
        """
        checklist = self.get_compliance_checklist(institution_type)
        
        mandatory_count = sum(1 for r in checklist if r['level'] == ComplianceLevel.MANDATORY.value)
        recommended_count = sum(1 for r in checklist if r['level'] == ComplianceLevel.RECOMMENDED.value)
        optional_count = sum(1 for r in checklist if r['level'] == ComplianceLevel.OPTIONAL.value)
        
        return {
            'institution_type': institution_type.value,
            'total_requirements': len(checklist),
            'mandatory': mandatory_count,
            'recommended': recommended_count,
            'optional': optional_count,
            'key_regulations': [
                'Perpres 95/2018',
                'Permenpan RB 59/2020',
                'Perka BSSN 4/2021'
            ]
        }


# Global instance
compliance_checker = ComplianceChecker()

