"""
Regulation Interconnection Service
Maps relationships between SPBE regulations at all levels
"""

import logging
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)


class RegulationInterconnection:
    """
    Track and display regulation relationships:
    - Hierarchical (UU -> Perpres -> PP -> Permen -> SE)
    - References (Pasal X refers to Regulation Y)
    - Amendments (Regulation A amends Regulation B)
    - Implementation (Framework vs Operational regulations)
    """
    
    # SPBE Regulation Hierarchy and Relationships
    SPBE_REGULATION_HIERARCHY = {
        'UU 11/2008': {
            'title': 'UU Informasi dan Transaksi Elektronik (ITE)',
            'level': 1,
            'category': 'framework',
            'implements': [],
            'implemented_by': ['UU 19/2016', 'PP 71/2019', 'Perpres 95/2018'],
            'related_topics': ['transaksi elektronik', 'tanda tangan elektronik', 'pse'],
            'status': 'amended'
        },
        'UU 19/2016': {
            'title': 'Perubahan atas UU 11/2008 tentang ITE',
            'level': 1,
            'category': 'framework',
            'implements': [],
            'amends': ['UU 11/2008'],
            'implemented_by': ['PP 71/2019'],
            'related_topics': ['ite', 'transaksi elektronik', 'pse'],
            'status': 'active'
        },
        'Perpres 95/2018': {
            'title': 'Sistem Pemerintahan Berbasis Elektronik',
            'level': 2,
            'category': 'framework',
            'implements': ['UU 11/2008', 'UU 14/2008'],
            'implemented_by': ['Permenpan RB 59/2020', 'Permen Kominfo 5/2020', 'SE Menpan RB 7/2021'],
            'related_topics': ['spbe', 'arsitektur spbe', 'interoperabilitas', 'tata kelola tik'],
            'status': 'active',
            'key_articles': ['Pasal 1 (Definisi)', 'Pasal 12 (Arsitektur SPBE)', 'Pasal 17 (Keamanan Informasi)']
        },
        'PP 71/2019': {
            'title': 'Penyelenggaraan Sistem dan Transaksi Elektronik',
            'level': 2,
            'category': 'operational',
            'implements': ['UU 19/2016'],
            'implemented_by': ['Permen Kominfo 20/2016'],
            'related_topics': ['pse', 'transaksi elektronik', 'data center'],
            'status': 'active'
        },
        'Permenpan RB 59/2020': {
            'title': 'Arsitektur SPBE',
            'level': 3,
            'category': 'operational',
            'implements': ['Perpres 95/2018'],
            'implemented_by': [],
            'related_topics': ['arsitektur spbe', 'domain spbe', 'referensi arsitektur', 'peta rencana spbe'],
            'status': 'active',
            'key_articles': ['Pasal 5 (Domain SPBE)', 'Pasal 12 (Referensi Arsitektur)', 'Pasal 20 (Peta Rencana SPBE)']
        },
        'Permen Kominfo 5/2020': {
            'title': 'Penyelenggara Sistem Elektronik Lingkup Privat',
            'level': 3,
            'category': 'operational',
            'implements': ['Perpres 95/2018', 'PP 71/2019'],
            'implemented_by': [],
            'related_topics': ['pse lingkup privat', 'keamanan informasi', 'audit tik'],
            'status': 'active'
        },
        'SE Menpan RB 7/2021': {
            'title': 'Akselerasi Implementasi SPBE',
            'level': 4,
            'category': 'guideline',
            'implements': ['Perpres 95/2018', 'Permenpan RB 59/2020'],
            'implemented_by': [],
            'related_topics': ['implementasi spbe', 'akselerasi spbe', 'monitoring spbe'],
            'status': 'active'
        },
        # Legacy BSSN regulations (for backward compatibility)
        'Perka BSSN 4/2021': {
            'title': 'Keamanan Informasi di Lingkungan Instansi Pusat dan Daerah',
            'level': 3,
            'category': 'operational',
            'implements': ['Perpres 95/2018'],
            'implemented_by': [],
            'related_topics': ['keamanan informasi', 'proteksi data', 'manajemen keamanan'],
            'status': 'active'
        }
    }
    
    def __init__(self):
        """Initialize regulation interconnection service"""
        pass
    
    def find_related_regulations(self, doc_number: str) -> List[Dict[str, Any]]:
        """
        Find all regulations related to given document
        
        Args:
            doc_number: Document number (e.g., "Perpres 95/2018")
            
        Returns:
            List of related regulations with relationship type
        """
        doc_number = doc_number.strip()
        
        if doc_number not in self.SPBE_REGULATION_HIERARCHY:
            logger.warning(f"Regulation {doc_number} not found in hierarchy")
            return []
        
        regulation = self.SPBE_REGULATION_HIERARCHY[doc_number]
        related = []
        
        # Add parent regulations (implements)
        for parent in regulation.get('implements', []):
            if parent in self.SPBE_REGULATION_HIERARCHY:
                related.append({
                    'number': parent,
                    'title': self.SPBE_REGULATION_HIERARCHY[parent]['title'],
                    'relation': 'mengimplementasikan',
                    'level': self.SPBE_REGULATION_HIERARCHY[parent]['level']
                })
        
        # Add child regulations (implemented_by)
        for child in regulation.get('implemented_by', []):
            if child in self.SPBE_REGULATION_HIERARCHY:
                related.append({
                    'number': child,
                    'title': self.SPBE_REGULATION_HIERARCHY[child]['title'],
                    'relation': 'diimplementasikan oleh',
                    'level': self.SPBE_REGULATION_HIERARCHY[child]['level']
                })
        
        # Add amendments
        if 'amends' in regulation:
            for amended in regulation['amends']:
                if amended in self.SPBE_REGULATION_HIERARCHY:
                    related.append({
                        'number': amended,
                        'title': self.SPBE_REGULATION_HIERARCHY[amended]['title'],
                        'relation': 'mengubah',
                        'level': self.SPBE_REGULATION_HIERARCHY[amended]['level']
                    })
        
        # Sort by level (hierarchical order)
        related.sort(key=lambda x: x['level'])
        
        logger.info(f"Found {len(related)} related regulations for {doc_number}")
        return related
    
    def get_regulation_hierarchy(self, doc_number: str) -> Dict[str, Any]:
        """
        Get hierarchical structure of regulation
        
        Args:
            doc_number: Document number
            
        Returns:
            Dict with hierarchical information
        """
        doc_number = doc_number.strip()
        
        if doc_number not in self.SPBE_REGULATION_HIERARCHY:
            return {}
        
        regulation = self.SPBE_REGULATION_HIERARCHY[doc_number]
        
        # Build hierarchy path
        hierarchy_path = [doc_number]
        current = doc_number
        
        # Traverse up to root (UU level)
        while current:
            reg = self.SPBE_REGULATION_HIERARCHY.get(current, {})
            parents = reg.get('implements', [])
            if parents:
                parent = parents[0]  # Take first parent
                if parent not in hierarchy_path:
                    hierarchy_path.insert(0, parent)
                    current = parent
                else:
                    break
            else:
                break
        
        return {
            'regulation': doc_number,
            'title': regulation['title'],
            'level': regulation['level'],
            'category': regulation['category'],
            'hierarchy_path': hierarchy_path,
            'hierarchy_labels': [
                self.SPBE_REGULATION_HIERARCHY[h]['title']
                for h in hierarchy_path
            ],
            'status': regulation.get('status', 'unknown'),
            'key_articles': regulation.get('key_articles', [])
        }
    
    def get_regulations_by_topic(self, topic: str) -> List[Dict[str, Any]]:
        """
        Get all regulations related to a specific SPBE topic
        
        Args:
            topic: Topic keyword (e.g., "arsitektur spbe", "keamanan informasi")
            
        Returns:
            List of regulations covering that topic
        """
        topic_lower = topic.lower()
        matching = []
        
        for doc_number, reg_info in self.SPBE_REGULATION_HIERARCHY.items():
            topics = [t.lower() for t in reg_info.get('related_topics', [])]
            
            if any(topic_lower in t or t in topic_lower for t in topics):
                matching.append({
                    'number': doc_number,
                    'title': reg_info['title'],
                    'level': reg_info['level'],
                    'category': reg_info['category'],
                    'status': reg_info.get('status', 'unknown')
                })
        
        # Sort by level (UU first)
        matching.sort(key=lambda x: x['level'])
        
        logger.info(f"Found {len(matching)} regulations for topic '{topic}'")
        return matching
    
    def get_all_active_regulations(self) -> List[Dict[str, Any]]:
        """
        Get all active SPBE regulations
        
        Returns:
            List of all active regulations
        """
        active = []
        
        for doc_number, reg_info in self.SPBE_REGULATION_HIERARCHY.items():
            if reg_info.get('status') == 'active':
                active.append({
                    'number': doc_number,
                    'title': reg_info['title'],
                    'level': reg_info['level'],
                    'category': reg_info['category']
                })
        
        active.sort(key=lambda x: x['level'])
        return active


# Global instance
regulation_interconnection = RegulationInterconnection()

