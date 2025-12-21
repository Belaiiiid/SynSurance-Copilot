"""Agent d'evaluation de la qualite"""
from src.models.claim_draft import ClaimDraft, QualityReport


class QualityAgent: 
    """Agent pour evaluer la qualite des declarations"""
    
    def __init__(self, llm=None):
        self.llm = llm
    
    def evaluate(self, claim: ClaimDraft) -> QualityReport:
        """Evalue la qualite d'une declaration"""
        return self.assess({
            "claim_type": claim.incident_category,
            "facts": "",
            "damages": claim.damages,
            "completeness_score": 0.5,
            "missing_elements": [],
            "client_message": ""
        })
    
    def assess(self, data: dict) -> dict:
        """Evalue la qualite d'une declaration"""
        
        score = 100
        missing_fields = []
        suggestions = []
        
        # Verifier les champs
        damages = data.get("damages", [])
        missing_elements = data.get("missing_elements", [])
        completeness_score = data.get("completeness_score", 0.5)
        
        if not damages or len(damages) == 0:
            score -= 20
            missing_fields.append("Liste des dommages")
            suggestions.append("Detaillez les dommages constates")
        
        if missing_elements:
            score -= len(missing_elements) * 5
            missing_fields.extend(missing_elements)
        
        if completeness_score < 0.5:
            score -= 10
            suggestions.append("La declaration manque de details")
        
        # Score minimum 0
        score = max(0, score)
        
        return {
            "overall_score": score / 100.0,
            "completeness_score": completeness_score,
            "clarity_score": 0.8 if score > 70 else 0.5,
            "missing_fields": missing_fields,
            "suggestions": suggestions
        }