"""Modeles de donnees pour les sinistres"""
from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
from enum import Enum  # important


class ClaimType(Enum):
    WATER_DAMAGE = "water_damage"
    THEFT = "theft"
    FIRE = "fire"
    AUTO_GLASS = "auto_glass"
    AUTO_ACCIDENT = "auto_accident"
    OTHER = "other"


class UrgencyLevel(Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


@dataclass
class ClaimDraft:
    """Brouillon de declaration de sinistre"""
    incident_category: str = ""
    incident_date: Optional[str] = None
    incident_location_context: Optional[str] = None
    suspected_cause: Optional[str] = None
    damages: List[str] = field(default_factory=list)
    actions_taken: List[str] = field(default_factory=list)
    confidence: float = 0.0
    raw_extraction: Optional[Dict[str, Any]] = None


@dataclass
class PrivacyReport:
    """Rapport de protection des donnees"""
    original_text: str = ""
    scrubbed_text: str = ""
    pii_detected_count: int = 0
    pii_types: List[str] = field(default_factory=list)


@dataclass
class TriageResult:
    """Resultat du triage"""
    urgency: str = "low"          # keep as str
    severity: str = "low"
    priority: int = 3
    flags: List[str] = field(default_factory=list)
    reasoning: str = ""


@dataclass
class Checklist:
    """Checklist de documents et actions"""
    required_documents: List[str] = field(default_factory=list)
    immediate_actions: List[str] = field(default_factory=list)
    follow_up_actions: List[str] = field(default_factory=list)


@dataclass
class QualityReport:
    """Rapport de qualite"""
    quality_score: int = 0
    completeness_score: int = 0
    clarity_score: int = 0
    missing_fields: List[str] = field(default_factory=list)
    suggestions: List[str] = field(default_factory=list)


@dataclass
class PricingResult:
    """Resultat du pricing (aligné sur ce que PricingAgent retourne)"""
    estimated_amount: float = 0.0
    confidence_level: str = "moyen"
    amount_breakdown: Dict[str, float] = field(default_factory=dict)
    reasoning: str = ""
    risk_factors: List[str] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)
    base_estimate: Optional[float] = None
    llm_estimate: Optional[float] = None
    min_amount: float = 0.0
    max_amount: float = 0.0
    variables_explicatives: Optional[Dict[str, Any]] = None  # Variables explicatives utilisées


@dataclass
class AssistanceResult:
    """Resultat de l'assistance sinistre automobile"""
    location: Dict[str, Any] = field(default_factory=dict)
    sos_services: List[Dict[str, Any]] = field(default_factory=list)
    garages: List[Dict[str, Any]] = field(default_factory=list)
    recommendations: Dict[str, Any] = field(default_factory=dict)
    map_data: Optional[Dict[str, Any]] = None


@dataclass
class ProcessingResult:
    """Resultat complet du traitement"""
    claim_draft: ClaimDraft = None
    privacy_report: PrivacyReport = None
    triage: TriageResult = None
    checklist: Checklist = None
    quality_report: QualityReport = None
    customer_message: str = ""
    pricing: Optional[PricingResult] = None
    assistance: Optional[AssistanceResult] = None
    map_data: Optional[Dict[str, Any]] = None  # Données de carte directement accessibles
    audit_trail: Dict[str, Any] = field(default_factory=dict)
