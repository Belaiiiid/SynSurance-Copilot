"""Agent de generation de checklist"""
from typing import Dict, Any
from src.models.claim_draft import ClaimDraft, Checklist

class ChecklistAgent: 
    """Agent pour generer les checklists"""
    
    def __init__(self, llm=None):
        self.llm = llm
    
    def generate(self, claim:  ClaimDraft) -> Checklist:
        """Genere une checklist pour le sinistre"""
        return self.verify(claim.incident_category, claim)
    
    def verify(self, claim_type: str, claim: ClaimDraft) -> Dict[str, Any]: 
        """Genere une checklist pour le sinistre"""
        
        category = claim.incident_category. lower()
        
        # Documents par categorie
        docs_map = {
            "degat des eaux": [
                "Photos des degats",
                "Factures des biens endommages",
                "Constat amiable degat des eaux",
                "Devis de reparation"
            ],
            "incendie": [
                "Rapport des pompiers",
                "Photos des degats",
                "Depot de plainte si origine criminelle",
                "Liste des biens detruits"
            ],
            "vol": [
                "Depot de plainte",
                "Photos des degats",
                "Liste des objets voles",
                "Factures des biens voles"
            ],
            "cambriolage": [
                "Depot de plainte",
                "Photos des effraction",
                "Liste des objets voles",
                "Factures des biens"
            ],
            "collision": [
                "Constat amiable",
                "Photos des vehicules",
                "Permis de conduire",
                "Carte grise"
            ],
            "bris de glace": [
                "Photos du bris",
                "Devis de remplacement"
            ]
        }
        
        # Actions par categorie
        actions_map = {
            "degat des eaux": [
                "Couper l'arrivee d'eau",
                "Aerer les pieces",
                "Proteger les biens non endommages"
            ],
            "incendie": [
                "Ne pas toucher aux decombres",
                "Securiser les lieux",
                "Conserver les restes calcines"
            ],
            "vol": [
                "Deposer plainte sous 24h",
                "Ne rien toucher avant police",
                "Lister les objets manquants"
            ],
            "cambriolage": [
                "Deposer plainte sous 24h",
                "Ne rien toucher",
                "Faire constater les degats"
            ],
            "collision": [
                "Remplir le constat",
                "Prendre des photos",
                "Relever les coordonnees des temoins"
            ],
            "bris de glace": [
                "Proteger le vehicule",
                "Ne pas rouler si pare-brise fissure"
            ]
        }
        
        # Trouver les documents et actions
        required_docs = ["Piece d'identite", "Numero de contrat"]
        immediate_actions = ["Conserver tous les justificatifs"]
        
        for key in docs_map: 
            if key in category:
                required_docs.extend(docs_map[key])
                break
        
        for key in actions_map:
            if key in category:
                immediate_actions.extend(actions_map[key])
                break
        
        checklist = Checklist(
            required_documents=required_docs,
            immediate_actions=immediate_actions,
            follow_up_actions=[]
        )
        return {
            "required_documents": required_docs,
            "immediate_actions": immediate_actions,
            "follow_up_actions": [],
            "missing_elements": [],
            "completeness_score": 0.8
        }