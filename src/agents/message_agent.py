"""Agent de generation de messages clients"""
from src.models.claim_draft import ClaimDraft, TriageResult, Checklist


class MessageAgent: 
    """Agent pour generer les messages clients"""
    
    def __init__(self, llm):
        self.llm = llm
    
    def generate(self, claim, triage, checklist):
        """Genere un message personnalise pour le client"""
        
        prompt = f"""Génère un message court et professionnel pour un client qui a déclaré un sinistre automobile.
Type: {claim.incident_category}
Urgence: {triage.urgency}

INSTRUCTIONS IMPORTANTES:
- Commence le message par "Madame, Monsieur," (sans utiliser de nom)
- N'utilise JAMAIS de crochets ou de placeholders comme [votre nom], [nom], etc.
- Le message doit accuser réception et rassurer le client
- Maximum 100 mots
- En français formel et professionnel"""

        try:
            response = self.llm.generate(prompt=prompt, temperature=0.7)
            return response.strip()
        except: 
            return "Madame, Monsieur,\n\nNous avons bien reçu votre déclaration de sinistre. Notre équipe technique va examiner votre dossier dans les plus brefs délais. Nous vous tiendrons informé(e) de l'avancement de votre dossier.\n\nCordialement,\nLe Service Sinistres"
    
    def generate_message(self, claim_type: str, urgency: str, missing_elements: list) -> str:
        """Genere un message personnalise pour le client"""
        # Convertir les éléments manquants en strings si nécessaire
        missing_str = [str(m) if not isinstance(m, str) else m for m in missing_elements] if missing_elements else []
        
        prompt = f"""Génère un message court et professionnel pour un client qui a déclaré un sinistre automobile.
Type: {claim_type}
Urgence: {urgency}
Éléments manquants: {', '.join(missing_str) if missing_str else 'Aucun'}

INSTRUCTIONS IMPORTANTES:
- Commence le message par "Madame, Monsieur," (sans utiliser de nom)
- N'utilise JAMAIS de crochets ou de placeholders comme [votre nom], [nom], etc.
- Le message doit accuser réception et rassurer le client
- Si des éléments sont manquants, demande-les poliment
- Maximum 120 mots
- En français formel et professionnel
- Termine par "Cordialement, Le Service Sinistres" """

        try:
            response = self.llm.generate(prompt=prompt, temperature=0.7)
            # Supprimer tout placeholder qui aurait pu être généré
            response = response.replace("[votre nom]", "").replace("[Votre nom]", "")
            response = response.replace("[nom]", "").replace("[Nom]", "")
            response = response.replace("[prénom]", "").replace("[Prénom]", "")
            return response.strip()
        except: 
            return "Madame, Monsieur,\n\nNous avons bien reçu votre déclaration de sinistre. Notre équipe technique va examiner votre dossier dans les plus brefs délais et vous tiendra informé(e) de l'avancement.\n\nCordialement,\nLe Service Sinistres"