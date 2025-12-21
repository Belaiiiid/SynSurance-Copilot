"""Orchestrateur principal du pipeline d'agents - VERSION AVEC PRICING."""
import logging
import time
import uuid
from datetime import datetime
from typing import Dict, Any, List

from src.llm.client import LLMClient
from src.agents.privacy_agent import PrivacyAgent
from src.agents.extraction_agent import ExtractionAgent
from src.agents.triage_agent import TriageAgent
from src.agents.checklist_agent import ChecklistAgent
from src.agents.message_agent import MessageAgent
from src.agents.quality_agent import QualityAgent
from src.agents.pricing_agent import PricingAgent
from src.agents.assistance_agent import AssistanceAgent
from src.models.claim_draft import (
    ClaimDraft,
    PrivacyReport,
    TriageResult,
    Checklist,
    QualityReport,
    PricingResult,
    ProcessingResult,
    AssistanceResult,
    ClaimType,
)
from src.models.reports import ProcessingReport, AgentExecution
logger = logging.getLogger(__name__)


class ClaimOrchestrator:
    """Orchestrateur du pipeline de traitement des sinistres."""

    def __init__(self, llm: LLMClient | None = None):
        self.llm = llm or LLMClient()

        self.privacy_agent = PrivacyAgent(self.llm)
        self.extraction_agent = ExtractionAgent(self.llm)
        self.triage_agent = TriageAgent(self.llm)
        self.checklist_agent = ChecklistAgent(self.llm)
        self.message_agent = MessageAgent(self.llm)
        self.quality_agent = QualityAgent(self.llm)
        self.pricing_agent = PricingAgent(self.llm)
        self.assistance_agent = AssistanceAgent(self.llm)

        self.executions: List[AgentExecution] = []

    def process_claim(self, raw_text: str, product_line: str) -> ProcessingResult:
        """Traite un sinistre de bout en bout."""
        start_time = time.time()
        draft_id = str(uuid.uuid4())
        self.executions = []

        logger.info(f"Début traitement sinistre {draft_id}")

        try:
            # 1. Privacy Agent
            anonymized_text, pii_stats = self._execute_agent(
                "PrivacyAgent",
                lambda: self.privacy_agent.anonymize(raw_text),
            )

            # 2. Extraction Agent
            extracted_data = self._execute_agent(
                "ExtractionAgent",
                lambda: self.extraction_agent.extract(anonymized_text, product_line),
            )

            # 3. Triage Agent
            triage_result: TriageResult = self._execute_agent(
                "TriageAgent",
                lambda: self.triage_agent.triage(extracted_data),
            )

            # 4. Pricing Agent - Convertir incident_category en ClaimType
            claim_type_str = extracted_data.incident_category.lower()
            claim_type = ClaimType.OTHER
            if "eau" in claim_type_str or "degat" in claim_type_str:
                claim_type = ClaimType.WATER_DAMAGE
            elif "vol" in claim_type_str or "cambriolage" in claim_type_str:
                claim_type = ClaimType.THEFT
            elif "incendie" in claim_type_str or "feu" in claim_type_str:
                claim_type = ClaimType.FIRE
            elif "glace" in claim_type_str or "pare-brise" in claim_type_str or "vitre" in claim_type_str:
                claim_type = ClaimType.AUTO_GLASS
            elif "accident" in claim_type_str or "collision" in claim_type_str or "auto" in claim_type_str:
                claim_type = ClaimType.AUTO_ACCIDENT
            
            # S'assurer que damages contient uniquement des strings pour le pricing
            pricing_damages = [
                str(d) if not isinstance(d, str) else d 
                for d in extracted_data.damages
            ]
            pricing_raw: Dict[str, Any] = self._execute_agent(
                "PricingAgent",
                lambda: self.pricing_agent.calculate(
                    claim_type,
                    pricing_damages,
                    triage_result,
                    {
                        "incident_category": extracted_data.incident_category,
                        "damages": pricing_damages,
                        "incident_date": extracted_data.incident_date,
                        "suspected_cause": extracted_data.suspected_cause,
                        "raw_extraction": extracted_data.raw_extraction or {}
                    },
                ),
            )
            pricing = PricingResult(**pricing_raw)

            # 4.5. Assistance Agent (uniquement pour sinistres auto) - Intégré dans l'analyse
            assistance_result = None
            map_data = None
            if claim_type in [ClaimType.AUTO_ACCIDENT, ClaimType.AUTO_GLASS]:
                # Extraire les informations de localisation depuis l'extraction exhaustive
                location_info = None
                raw_extraction = extracted_data.raw_extraction or {}
                location_details = raw_extraction.get("location_details", {})
                
                if location_details:
                    location_info = {
                        "address": location_details.get("address", ""),
                        "coordinates": location_details.get("coordinates"),
                        "city": location_details.get("city", ""),
                        "postal_code": location_details.get("postal_code", ""),
                        "region": location_details.get("region", "")
                    }
                
                # Si pas de location_details, essayer depuis incident_location_context
                if not location_info or not location_info.get("address"):
                    if extracted_data.incident_location_context:
                        location_info = {
                            "address": extracted_data.incident_location_context,
                            "coordinates": None,
                            "city": "",
                            "postal_code": "",
                            "region": ""
                        }
                
                assistance_raw = self._execute_agent(
                    "AssistanceAgent",
                    lambda: self.assistance_agent.find_assistance(
                        extracted_data,
                        triage_result,
                        location_info=location_info
                    ),
                )
                
                # Générer les données de carte pour le SOS le plus proche
                map_data = self._execute_agent(
                    "AssistanceAgent-Map",
                    lambda: self.assistance_agent.generate_map_data(assistance_raw),
                )
                
                assistance_result = AssistanceResult(
                    location=assistance_raw.get("location", {}),
                    sos_services=assistance_raw.get("sos_services", []),
                    garages=assistance_raw.get("garages", []),
                    recommendations=assistance_raw.get("recommendations", {}),
                    map_data=map_data
                )

            # 5. Checklist Agent
            checklist_data = self._execute_agent(
                "ChecklistAgent",
                lambda: self.checklist_agent.verify(
                    extracted_data.incident_category,
                    extracted_data,
                ),
            )

            # 6. Message Agent
            missing_elements = checklist_data.get("missing_elements", [])
            # S'assurer que missing_elements contient uniquement des strings
            missing_elements_str = [
                str(elem) if not isinstance(elem, str) else elem 
                for elem in missing_elements
            ]
            client_message: str = self._execute_agent(
                "MessageAgent",
                lambda: self.message_agent.generate_message(
                    extracted_data.incident_category,
                    triage_result.urgency,
                    missing_elements_str,
                ),
            )

            # 7. Quality Agent
            # S'assurer que damages contient uniquement des strings
            quality_damages = [
                str(d) if not isinstance(d, str) else d 
                for d in extracted_data.damages
            ]
            quality_raw = self._execute_agent(
                "QualityAgent",
                lambda: self.quality_agent.assess(
                    {
                        "claim_type": extracted_data.incident_category,
                        "facts": "",
                        "damages": quality_damages,
                        "completeness_score": checklist_data.get(
                            "completeness_score", 0.5
                        ),
                        "missing_elements": missing_elements_str,
                        "client_message": client_message,
                    }
                ),
            )
            quality_report = QualityReport(
                quality_score=int(quality_raw.get("overall_score", 0) * 100),
                completeness_score=int(
                    quality_raw.get("completeness_score", 0) * 100
                ),
                clarity_score=int(quality_raw.get("clarity_score", 0) * 100),
                missing_fields=quality_raw.get("missing_fields", []),
                suggestions=quality_raw.get("suggestions", []),
            )

            # 8. Construction du draft minimal (extracted_data est déjà un ClaimDraft)
            claim_draft = extracted_data

            total_time_ms = int((time.time() - start_time) * 1000)

            processing_result = ProcessingResult(
                claim_draft=claim_draft,
                privacy_report=PrivacyReport(
                    original_text=raw_text,
                    scrubbed_text=anonymized_text,
                    pii_detected_count=pii_stats.get("detected", 0),
                    pii_types=pii_stats.get("types", []),
                ),
                triage=triage_result,
                checklist=Checklist(
                    required_documents=[
                        str(doc) if not isinstance(doc, str) else doc 
                        for doc in checklist_data.get("required_documents", [])
                    ],
                    immediate_actions=[
                        str(action) if not isinstance(action, str) else action 
                        for action in checklist_data.get("immediate_actions", [])
                    ],
                    follow_up_actions=[
                        str(action) if not isinstance(action, str) else action 
                        for action in checklist_data.get("follow_up_actions", [])
                    ],
                ),
                quality_report=quality_report,
                customer_message=client_message,
                pricing=pricing,
                assistance=assistance_result,
                map_data=map_data if map_data else None,  # Données de carte directement dans ProcessingResult
                audit_trail={
                    "draft_id": draft_id,
                    "product_line": product_line,
                    "total_time_ms": total_time_ms,
                    "steps": [
                        {"step": e.agent_name, "status": e.status}
                        for e in self.executions
                    ],
                },
            )

            return processing_result

        except Exception as e:
            logger.error(f"Erreur traitement: {e}", exc_info=True)
            raise

    def _execute_agent(self, agent_name: str, func):
        """Exécute un agent et trace son exécution."""
        execution = AgentExecution(
            agent_name=agent_name,
            started_at=datetime.now(),
            status="success",
        )

        try:
            logger.info(f"Exécution {agent_name}...")
            result = func()
            execution.completed_at = datetime.now()
            execution.duration_ms = int(
                (execution.completed_at - execution.started_at).total_seconds()
                * 1000
            )
            self.executions.append(execution)
            return result

        except Exception as e:
            execution.status = "failed"
            execution.error_message = str(e)
            execution.completed_at = datetime.now()
            self.executions.append(execution)
            raise


orchestrator = ClaimOrchestrator
