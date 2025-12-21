# ============================================
# FILE: src/agents/privacy_agent.py (VERSION FINALE)
# ============================================
"""Agent de protection de la vie privée avec détection PII avancée."""
import re
import logging
from typing import Tuple, List, Dict
from src.llm.client import LLMClient
from src.llm.prompts import PRIVACY_AGENT_SYSTEM

logger = logging.getLogger(__name__)


class PIIDetector:
    """Détecteur de PII par regex (fallback si LLM échoue)."""
    
    # Patterns regex
    PHONE_PATTERN = r'\b0[1-9](?:[\s.-]?\d{2}){4}\b'
    EMAIL_PATTERN = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    POLICY_PATTERN = r'\b[A-Z]{2}\d{6,10}\b'
    PLATE_PATTERN = r'\b[A-Z]{2}-\d{3}-[A-Z]{2}\b'
    IBAN_PATTERN = r'\b[A-Z]{2}\d{2}[A-Z0-9]{10,30}\b'
    
    @classmethod
    def detect_patterns(cls, text: str) -> Dict[str, List[str]]:
        """Détecte les PII par patterns regex."""
        return {
            "phones": re.findall(cls.PHONE_PATTERN, text),
            "emails": re.findall(cls.EMAIL_PATTERN, text),
            "policies": re.findall(cls.POLICY_PATTERN, text),
            "plates": re.findall(cls.PLATE_PATTERN, text),
            "ibans": re.findall(cls.IBAN_PATTERN, text)
        }


class PrivacyAgent:
    """Agent d'anonymisation des données personnelles."""
    
    def __init__(self, llm_client: LLMClient):
        self.llm = llm_client
        self.detector = PIIDetector()
    
    def anonymize(self, text: str) -> Tuple[str, Dict[str, int]]:
        """
        Anonymise le texte en supprimant tous les PII.
        
        Returns:
            (texte_anonymisé, statistiques_pii)
        """
        # Détection préliminaire
        detected = self.detector.detect_patterns(text)
        pii_count = sum(len(v) for v in detected.values())
        
        logger.info(f"PII détectés par regex: {pii_count}")
        
        # Anonymisation LLM
        try:
            result = self.llm.generate(
                prompt=f"{PRIVACY_AGENT_SYSTEM}\n\nAnonymise ce texte:\n\n{text}",
                temperature=0.0
            )
            
            anonymized = result["content"].strip()
            
            # Comptage des tags d'anonymisation
            redacted_count = len(re.findall(
                r'\[(?:NOM|PRENOM|ADRESSE|TEL|EMAIL|ID|IMMAT|POLICE_\w+|IBAN)\]', 
                anonymized
            ))
            
            stats = {
                "detected": pii_count,
                "redacted": redacted_count,
                "tokens_used": result.get("tokens_used", 0)
            }
            
            logger.info(f"Anonymisation réussie: {redacted_count} PII masqués")
            return anonymized, stats
            
        except Exception as e:
            logger.error(f"Erreur anonymisation LLM: {e}")
            # Fallback: anonymisation basique par regex
            fallback_text = self._fallback_anonymize(text, detected)
            return fallback_text, {"detected": pii_count, "redacted": pii_count}
    
    def _fallback_anonymize(self, text: str, detected: Dict[str, List[str]]) -> str:
        """Anonymisation de secours par regex simple."""
        result = text
        
        # Remplacer tous les PII détectés
        for phone in detected.get("phones", []):
            result = result.replace(phone, "[TEL]")
        for email in detected.get("emails", []):
            result = result.replace(email, "[EMAIL]")
        for policy in detected.get("policies", []):
            result = result.replace(policy, "[POLICE_XXX]")
        for plate in detected.get("plates", []):
            result = result.replace(plate, "[IMMAT]")
        for iban in detected.get("ibans", []):
            result = result.replace(iban, "[IBAN]")
        
        return result

# ============================================
# FILE: src/models/claim_draft.py (SANS PrivacyReport)
# ============================================
"""Modèles Pydantic pour la structure des données."""
from datetime import datetime
from typing import Optional, List, Dict, Any
from enum import Enum
from pydantic import BaseModel, Field, validator


class ClaimType(str, Enum):
    """Types de sinistres supportés."""
    AUTO_GLASS = "bris_de_glace"
    AUTO_ACCIDENT = "accident_auto"
    OTHER = "autre"


class UrgencyLevel(str, Enum):
    """Niveaux d'urgence."""
    LOW = "faible"
    MEDIUM = "moyen"
    HIGH = "élevé"
    CRITICAL = "critique"


class AnonymizedInfo(BaseModel):
    """Informations anonymisées."""
    policy_ref: str = Field(..., description="Référence de police anonymisée")
    date: datetime = Field(..., description="Date du sinistre")
    claim_type: ClaimType
    location_type: str = Field(..., description="Type de lieu (ex: domicile, véhicule)")
    
    class Config:
        use_enum_values = True


class TriageResult(BaseModel):
    """Résultat du triage."""
    urgency: UrgencyLevel
    complexity: str = Field(..., description="simple|complex")
    estimated_amount: Optional[float] = Field(None, ge=0)
    special_flags: List[str] = Field(default_factory=list)
    reasoning: str
    
    class Config:
        use_enum_values = True


class ChecklistItem(BaseModel):
    """Item de checklist."""
    item: str
    status: str = Field(..., description="✓|✗|?")
    comment: Optional[str] = None


class QualityScore(BaseModel):
    """Score de qualité du draft."""
    completeness: float = Field(..., ge=0, le=1)
    clarity: float = Field(..., ge=0, le=1)
    compliance: float = Field(..., ge=0, le=1)
    overall: float = Field(..., ge=0, le=1)
    recommendations: List[str] = Field(default_factory=list)


class ClaimDraft(BaseModel):
    """Draft complet d'un sinistre."""
    # Métadonnées
    draft_id: str
    created_at: datetime = Field(default_factory=datetime.now)
    version: str = "1.0"
    
    # Données anonymisées
    anonymized_info: AnonymizedInfo
    
    # Extraction structurée
    summary: str
    facts: List[str]
    damages: List[str]
    witnesses: int = 0
    
    # Triage
    triage: TriageResult
    
    # Checklist
    checklist: List[ChecklistItem]
    missing_elements: List[str] = Field(default_factory=list)
    
    # Message assuré
    client_message: str
    
    # Qualité
    quality_score: QualityScore
    
    # Métadonnées de traitement
    processing_time_ms: Optional[int] = None
    agents_used: List[str] = Field(default_factory=list)
    
    @validator('quality_score')
    def validate_quality(cls, v):
        """Valide que le score global est cohérent."""
        calculated = (v.completeness + v.clarity + v.compliance) / 3
        if abs(calculated - v.overall) > 0.05:
            v.overall = round(calculated, 2)
        return v