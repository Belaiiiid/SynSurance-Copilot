"""Règles pour génération checklist"""
from src.models. claim_draft import ClaimDraft, ChecklistReport


class ChecklistRules:
    """Moteur de règles pour checklist"""
    
    CHECKLISTS = {
        "dégât des eaux": {
            "documents": [
                "Photos des zones endommagées",
                "Photos de l'origine de la fuite (si visible)",
                "Facture / devis de réparation",
                "Rapport du plombier",
                "Factures d'achat des biens endommagés (si applicable)"
            ],
            "actions": [
                "Couper l'arrivée d'eau si la fuite est active",
                "Limiter l'aggravation des dommages (serviettes, seaux... )",
                "Aérer pour éviter moisissures",
                "Ne pas jeter les éléments endommagés avant expertise"
            ],
            "contacts": ["Plombier d'urgence"]
        },
        "vol / cambriolage": {
            "documents": [
                "Dépôt de plainte (obligatoire)",
                "Liste détaillée des objets volés",
                "Factures / preuves d'achat",
                "Photos des dégradations",
                "Attestation de valeur (bijoux, œuvres... )"
            ],
            "actions": [
                "Déposer plainte immédiatement",
                "Ne pas toucher aux traces d'effraction",
                "Sécuriser le logement (serrure provisoire)",
                "Lister tous les objets disparus"
            ],
            "contacts": ["Serrurier", "Police/Gendarmerie"]
        },
        "bris de glace":  {
            "documents":  [
                "Photos du bris de glace",
                "Constat (si collision)",
                "Devis de réparation / remplacement"
            ],
            "actions": [
                "Ne pas conduire si visibilité réduite",
                "Couvrir provisoirement si pluie",
                "Prendre RDV garage agréé"
            ],
            "contacts": ["Garage/Réparateur agréé"]
        },
        "incendie":  {
            "documents": [
                "Rapport pompiers",
                "Photos des dommages",
                "Liste des biens détruits",
                "Factures d'achat",
                "Rapport d'expertise (origine du sinistre)"
            ],
            "actions": [
                "Sécuriser les lieux",
                "Ne rien déplacer avant expertise",
                "Conserver tous les justificatifs"
            ],
            "contacts": ["Pompiers", "Expert", "Entreprise de décontamination si besoin"]
        },
        "default":  {
            "documents": [
                "Photos des dommages",
                "Tout justificatif utile (factures, constats...)",
                "Description détaillée"
            ],
            "actions": [
                "Limiter l'aggravation",
                "Conserver les preuves"
            ],
            "contacts": []
        }
    }
    
    @staticmethod
    def generate(claim:  ClaimDraft) -> ChecklistReport:
        """Génère la checklist selon le type de sinistre"""
        
        category = claim.incident_category. lower()
        
        if category in ChecklistRules. CHECKLISTS:
            data = ChecklistRules.CHECKLISTS[category]
        else: 
            data = ChecklistRules.CHECKLISTS["default"]
            for key in ChecklistRules. CHECKLISTS:
                if key in category or category in key: 
                    data = ChecklistRules.CHECKLISTS[key]
                    break
        
        return ChecklistReport(
            required_documents=data["documents"],
            immediate_actions=data["actions"],
            recommended_contacts=data["contacts"]
        )