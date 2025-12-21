"""Règles de triage des sinistres"""
from src.models.claim_draft import ClaimDraft, TriageResult


class TriageRules:
    """Règles métier pour le triage"""
    
    URGENCY_KEYWORDS = {
        "high": ["inondation", "incendie", "effondrement", "blessé", "danger", "gaz", "électrique"],
        "medium": ["fuite", "dégât des eaux", "vol", "cambriolage", "collision"],
        "low":  ["rayure", "bris de glace", "dégradation mineure"]
    }
    
    SEVERITY_RULES = {
        "high": ["plusieurs pièces", "structure", "plafond", "effondrement", "total"],
        "medium":  ["parquet", "mur", "meuble", "partiel"],
        "low":  ["surface", "mineur", "léger"]
    }
    
    def evaluate(self, claim:  ClaimDraft) -> TriageResult:
        """Évalue le triage d'un sinistre"""
        # Convertir tous les dommages en strings avant de joindre
        damages_str = [str(d) if not isinstance(d, str) else d for d in claim.damages]
        text = f"{claim.incident_category} {claim.suspected_cause} {' '.join(damages_str)}".lower()
        
        urgency = self._evaluate_urgency(text)
        severity = self._evaluate_severity(text)
        priority = self._calculate_priority(urgency, severity)
        reasons = self._generate_reasons(claim, urgency, severity)
        recommended_actions = self._get_recommended_actions(urgency)
        
        return TriageResult(
            urgency=urgency,
            severity=severity,
            priority=priority,
            reasoning="; ".join(reasons),
            flags=recommended_actions
        )
    
    def _evaluate_urgency(self, text: str) -> str:
        for level, keywords in self. URGENCY_KEYWORDS.items():
            if any(kw in text for kw in keywords):
                return level
        return "low"
    
    def _evaluate_severity(self, text: str) -> str:
        for level, keywords in self.SEVERITY_RULES.items():
            if any(kw in text for kw in keywords):
                return level
        return "low"
    
    def _calculate_priority(self, urgency: str, severity:  str) -> int:
        scores = {"high": 1, "medium": 2, "low":  3}
        return (scores. get(urgency, 3) + scores.get(severity, 3)) // 2
    
    def _generate_reasons(self, claim: ClaimDraft, urgency: str, severity:  str) -> list:
        reasons = []
        reasons.append(f"Catégorie:  {claim.incident_category}")
        reasons.append(f"Urgence évaluée: {urgency}")
        reasons.append(f"Sévérité évaluée: {severity}")
        if claim.damages:
            reasons. append(f"Nombre de dommages: {len(claim.damages)}")
        return reasons
    
    def _get_recommended_actions(self, urgency: str) -> list:
        if urgency == "high":
            return ["Contacter expert sous 24h", "Appeler client immédiatement"]
        elif urgency == "medium": 
            return ["Planifier visite expert sous 48h", "Envoyer confirmation par email"]
        else:
            return ["Traitement standard", "Envoyer accusé de réception"]