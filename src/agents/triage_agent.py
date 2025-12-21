"""Agent de triage des sinistres"""
from src.rules.triage_rules import TriageRules
from src.models.claim_draft import ClaimDraft, TriageResult


class TriageAgent:
    """Agent pour le triage des sinistres"""
    
    def __init__(self, llm=None):
        self.llm = llm
        self.rules = TriageRules()
    
    def triage(self, claim:  ClaimDraft) -> TriageResult:
        """Effectue le triage d'un sinistre"""
        return self.rules.evaluate(claim)
    
    def evaluate(self, claim: ClaimDraft) -> TriageResult: 
        """Alias pour triage"""
        return self.rules.evaluate(claim)