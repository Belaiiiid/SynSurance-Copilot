"""Agent d'estimation du montant d'indemnisation."""
import logging
from typing import Dict, Any, List
from src.llm.client import LLMClient
from src.models.claim_draft import TriageResult, ClaimType, UrgencyLevel

logger = logging.getLogger(__name__)


class PricingAgent:
    """Agent d'estimation de l'indemnisation."""

    # Plafonds moyens par type de sinistre (en dinars tunisiens - prix réels Tunisie)
    BASE_AMOUNTS = {
        ClaimType.WATER_DAMAGE: {"min": 200, "avg": 1200, "max": 6000},
        ClaimType.THEFT: {"min": 100, "avg": 800, "max": 20000},
        ClaimType.FIRE: {"min": 2000, "avg": 10000, "max": 80000},
        ClaimType.AUTO_GLASS: {"min": 100, "avg": 250, "max": 600},
        ClaimType.AUTO_ACCIDENT: {"min": 200, "avg": 1500, "max": 12000},
        ClaimType.OTHER: {"min": 200, "avg": 2000, "max": 8000},
    }

    # Multiplicateurs selon l'urgence
    URGENCY_MULTIPLIERS = {
        UrgencyLevel.CRITICAL.value: 1.5,
        UrgencyLevel.HIGH.value: 1.3,
        UrgencyLevel.MEDIUM.value: 1.0,
        UrgencyLevel.LOW.value: 0.8,
    }

    PRICING_SYSTEM_PROMPT = """Tu es un expert en estimation d'indemnisation d'assurance AUTO.

Ta mission: Estimer le montant probable d'indemnisation basé sur des variables explicatives bien déterminées pour l'assurance auto.

VARIABLES EXPLICATIVES POUR ASSURANCE AUTO:
1. Type de sinistre: collision, bris de glace, vol, incendie, dégât des eaux
2. Type de dommages:
   - Carrosserie: tôlerie, peinture, pare-chocs, portières
   - Mécanique: moteur, transmission, suspension, freinage
   - Électronique: calculateur, capteurs, éclairage
   - Intérieur: sièges, tableau de bord, moquette
3. Gravité des dommages: léger, moyen, important, total
4. Responsabilité: responsable, non responsable, partagée
5. Type de véhicule: citadine, berline, SUV, utilitaire, moto
6. Valeur du véhicule: estimée selon l'âge et le modèle
7. Franchise: standard 100-300 DT selon le contrat (prix Tunisie)
8. Coûts spécifiques (prix réels Tunisie):
   - Réparation carrosserie: 100-800 DT selon gravité
   - Remplacement pare-brise: 100-400 DT
   - Réparation mécanique: 200-2000 DT
   - Remplacement pièces: selon pièce (30-800 DT)
   - Main d'œuvre: 20-40 DT/heure (2-20h selon complexité)
   - Location véhicule de remplacement: 15-40 DT/jour (si prévu au contrat)

Réponds en JSON avec:
{
  "estimated_amount": float (montant estimé),
  "confidence_level": "faible|moyen|élevé",
  "amount_breakdown": {
    "carrosserie": float,
    "mecanique": float,
    "electronique": float,
    "interieur": float,
    "main_oeuvre": float,
    "franchise": float,
    "location_vehicule": float,
    "autres": float
  },
  "reasoning": "explication détaillée avec variables explicatives",
  "risk_factors": ["facteur 1", "facteur 2"],
  "recommendations": ["recommandation 1", "recommandation 2"],
  "variables_explicatives": {
    "type_dommages": ["liste des types"],
    "gravite": "léger|moyen|important|total",
    "responsabilite": "responsable|non responsable|partagée",
    "type_vehicule": "estimation si mentionné",
    "valeur_vehicule_estimee": float
  }
}

RÈGLES:
- Sois conservateur dans tes estimations (prix réels Tunisie)
- Tiens compte de la franchise standard (100-300 DT)
- Pour assurance auto: franchise typique 150-300 DT
- Détaille chaque poste de coût avec justification
- Mentionne les facteurs d'incertitude
- Propose des fourchettes réalistes
"""

    def __init__(self, llm_client: LLMClient):
        self.llm = llm_client

    def calculate(
        self,
        claim_type: ClaimType,
        damages: List[str],
        triage: TriageResult,
        extracted_data: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Calcule l'estimation d'indemnisation."""
        try:
            base_estimate = self._calculate_base_estimate(claim_type, damages, triage)

            llm_estimate = self._llm_estimation(
                claim_type,
                damages,
                triage,
                extracted_data,
                base_estimate,
            )

            final_estimate = self._merge_estimates(
                base_estimate, 
                llm_estimate,
                extracted_data,
                damages,
                triage
            )

            logger.info(f"Estimation finale: {final_estimate['estimated_amount']} DT")

            return final_estimate

        except Exception as e:
            logger.error(f"Erreur estimation pricing: {e}")
            return self._fallback_estimate(claim_type)

    def _calculate_base_estimate(
        self,
        claim_type: ClaimType,
        damages: List[str],
        triage: TriageResult,
    ) -> Dict[str, Any]:
        """Calcul d'estimation de base par règles métier avec variables explicatives pour auto."""

        amounts = self.BASE_AMOUNTS.get(claim_type, self.BASE_AMOUNTS[ClaimType.OTHER])

        # Variables explicatives pour assurance auto
        damage_count = len(damages)
        base_amount = amounts["avg"]
        
        # Analyse des dommages pour déterminer la gravité
        # Convertir tous les dommages en strings avant de joindre
        damages_str = [str(d) if not isinstance(d, str) else d for d in damages]
        damage_text = " ".join(damages_str).lower()
        gravite_mult = 1.0
        
        # Détection de la gravité selon les mots-clés
        if any(word in damage_text for word in ["total", "epave", "irreparable", "destruction"]):
            gravite_mult = 2.5
        elif any(word in damage_text for word in ["important", "majeur", "severe", "grave"]):
            gravite_mult = 1.8
        elif any(word in damage_text for word in ["moyen", "modere", "partiel"]):
            gravite_mult = 1.2
        elif any(word in damage_text for word in ["leger", "mineur", "superficiel", "egratignure"]):
            gravite_mult = 0.6
        
        # Type de dommages spécifiques auto (prix réels Tunisie)
        if claim_type in [ClaimType.AUTO_ACCIDENT, ClaimType.AUTO_GLASS]:
            # Carrosserie
            if any(word in damage_text for word in ["carrosserie", "tolerie", "peinture", "pare-chocs", "portiere"]):
                base_amount += 300 * gravite_mult
            
            # Mécanique
            if any(word in damage_text for word in ["moteur", "transmission", "suspension", "freinage", "mecanique"]):
                base_amount += 600 * gravite_mult
            
            # Électronique
            if any(word in damage_text for word in ["electronique", "calculateur", "capteur", "eclairage"]):
                base_amount += 250 * gravite_mult
            
            # Intérieur
            if any(word in damage_text for word in ["interieur", "siege", "tableau", "moquette"]):
                base_amount += 150 * gravite_mult
            
            # Bris de glace spécifique (prix Tunisie)
            if claim_type == ClaimType.AUTO_GLASS:
                if "pare-brise" in damage_text:
                    base_amount = 200
                elif "vitre" in damage_text or "glace" in damage_text:
                    base_amount = 120
                else:
                    base_amount = 150
        else:
            # Pour les autres types de sinistres
            if damage_count == 0:
                base_amount = amounts["min"]
            elif damage_count <= 2:
                base_amount = amounts["avg"]
            else:
                base_amount = amounts["avg"] * 1.5

        urgency_mult = self.URGENCY_MULTIPLIERS.get(triage.urgency, 1.0)
        base_amount *= urgency_mult

        # Plafonnement
        base_amount = max(amounts["min"], min(base_amount, amounts["max"]))

        return {
            "estimated_amount": round(base_amount, 2),
            "confidence_level": "moyen",
            "method": "rules_based",
            "min_amount": amounts["min"],
            "max_amount": amounts["max"],
        }

    def _llm_estimation(
        self,
        claim_type: ClaimType,
        damages: List[str],
        triage: TriageResult,
        extracted_data: Dict[str, Any],
        base_estimate: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Estimation détaillée par LLM."""

        # Variables explicatives pour assurance auto - Convertir en strings si nécessaire
        damages_text = "\n".join(f"- {str(d)}" for d in damages)
        incident_category = extracted_data.get('incident_category', '')
        suspected_cause = extracted_data.get('suspected_cause', '')
        raw_extraction = extracted_data.get('raw_extraction', {})
        
        context = f"""
SINISTRE ASSURANCE AUTO - VARIABLES EXPLICATIVES

Type de sinistre: {claim_type.value}
Catégorie: {incident_category}
Cause probable: {suspected_cause}

Nombre de dégâts: {len(damages)}
Dégâts détaillés:
{damages_text}

Urgence: {triage.urgency}
Sévérité: {triage.severity}
Flags spéciaux: {', '.join(str(f) for f in triage.flags) if triage.flags else 'Aucun'}

Estimation de base (règles métier): {base_estimate['estimated_amount']} DT
Fourchette: {base_estimate['min_amount']} DT - {base_estimate['max_amount']} DT

INSTRUCTIONS:
- Analyse chaque dommage et estime le coût par poste (carrosserie, mécanique, électronique, intérieur)
- Détermine la gravité (léger, moyen, important, total)
- Estime la main d'œuvre selon la complexité (2-20h à 20-40 DT/h - prix Tunisie)
- Applique une franchise standard de 150-300 DT pour assurance auto (prix Tunisie)
- Si location véhicule mentionnée: 15-40 DT/jour (prix Tunisie)
- Sois précis dans le breakdown avec variables explicatives
"""

        try:
            schema = {
                "estimated_amount": "float",
                "confidence_level": "string (faible|moyen|élevé)",
                "amount_breakdown": {
                    "carrosserie": "float",
                    "mecanique": "float",
                    "electronique": "float",
                    "interieur": "float",
                    "main_oeuvre": "float",
                    "franchise": "float",
                    "location_vehicule": "float",
                    "autres": "float"
                },
                "reasoning": "string",
                "risk_factors": ["liste de strings"],
                "recommendations": ["liste de strings"],
                "variables_explicatives": {
                    "type_dommages": ["liste de strings"],
                    "gravite": "string",
                    "responsabilite": "string",
                    "type_vehicule": "string",
                    "valeur_vehicule_estimee": "float"
                }
            }
            
            result = self.llm.generate_json(
                prompt=f"Estime l'indemnisation pour ce sinistre:\n\n{context}",
                system=self.PRICING_SYSTEM_PROMPT,
                schema=schema
            )

            return result

        except Exception as e:
            logger.warning(f"Erreur estimation LLM: {e}")
            return {}

    def _merge_estimates(
        self,
        base_estimate: Dict[str, Any],
        llm_estimate: Dict[str, Any],
        extracted_data: Dict[str, Any],
        damages: List[str],
        triage: TriageResult,
    ) -> Dict[str, Any]:
        """Fusionne l'estimation règles + LLM."""

        if not llm_estimate:
            return base_estimate

        base_amount = base_estimate["estimated_amount"]
        llm_amount = llm_estimate.get("estimated_amount", base_amount)

        final_amount = (llm_amount * 0.7) + (base_amount * 0.3)

        final_amount = max(
            base_estimate["min_amount"],
            min(final_amount, base_estimate["max_amount"]),
        )

        # Extraire les variables explicatives depuis extracted_data
        variables_explicatives = {}
        raw_extraction = extracted_data.get("raw_extraction", {})
        if raw_extraction:
            variables_explicatives = {
                "vehicle_info": raw_extraction.get("vehicle_info", {}),
                "accident_details": raw_extraction.get("accident_details", {}),
                "immediate_needs": raw_extraction.get("immediate_needs", {}),
                "damage_types": self._extract_damage_types_from_damages(damages),
                "urgency": triage.urgency,
                "severity": triage.severity
            }
        
        return {
            "estimated_amount": round(final_amount, 2),
            "confidence_level": llm_estimate.get("confidence_level", "moyen"),
            "amount_breakdown": llm_estimate.get(
                "amount_breakdown",
                {
                    "carrosserie": final_amount * 0.4,
                    "mecanique": final_amount * 0.2,
                    "electronique": final_amount * 0.1,
                    "interieur": final_amount * 0.05,
                    "main_oeuvre": final_amount * 0.15,
                    "franchise": 200,  # Prix Tunisie
                    "location_vehicule": 0,
                    "autres": final_amount * 0.1,
                },
            ),
            "reasoning": llm_estimate.get(
                "reasoning", "Estimation basée sur les règles métier"
            ),
            "risk_factors": llm_estimate.get("risk_factors", []),
            "recommendations": llm_estimate.get("recommendations", []),
            "base_estimate": base_amount,
            "llm_estimate": llm_amount,
            "min_amount": base_estimate["min_amount"],
            "max_amount": base_estimate["max_amount"],
            "variables_explicatives": variables_explicatives  # Ajouter les variables explicatives
        }
    
    def _extract_damage_types_from_damages(self, damages: List[str]) -> List[str]:
        """Extrait les types de dommages depuis la liste des dommages."""
        damage_text = " ".join([str(d) for d in damages]).lower()
        types = []
        
        if any(word in damage_text for word in ["carrosserie", "tôlerie", "peinture", "pare-chocs", "portière"]):
            types.append("carrosserie")
        if any(word in damage_text for word in ["moteur", "transmission", "suspension", "freinage", "mécanique"]):
            types.append("mécanique")
        if any(word in damage_text for word in ["électronique", "calculateur", "capteur", "éclairage", "batterie"]):
            types.append("électronique")
        if any(word in damage_text for word in ["pare-brise", "vitre", "glace"]):
            types.append("pare-brise")
        if any(word in damage_text for word in ["intérieur", "siège", "tableau", "moquette"]):
            types.append("intérieur")
        
        return types if types else ["général"]

    def _fallback_estimate(
        self,
        claim_type: ClaimType,
    ) -> Dict[str, Any]:
        """Estimation de secours en cas d'erreur."""
        amounts = self.BASE_AMOUNTS.get(claim_type, self.BASE_AMOUNTS[ClaimType.OTHER])

        return {
            "estimated_amount": amounts["avg"],
            "confidence_level": "faible",
            "amount_breakdown": {
                "carrosserie": amounts["avg"] * 0.4,
                "mecanique": amounts["avg"] * 0.2,
                "electronique": amounts["avg"] * 0.1,
                "interieur": amounts["avg"] * 0.05,
                "main_oeuvre": amounts["avg"] * 0.15,
                "franchise": 200,  # Prix Tunisie
                "location_vehicule": 0,
                "autres": amounts["avg"] * 0.1,
            },
            "reasoning": "Estimation par défaut suite à une erreur",
            "risk_factors": ["estimation_automatique_echouee"],
            "recommendations": ["Vérification manuelle recommandée"],
            "base_estimate": amounts["avg"],
            "llm_estimate": None,
            "min_amount": amounts["min"],
            "max_amount": amounts["max"],
        }
