"""Agent d'extraction des informations de sinistre - Version robuste et exhaustive"""
import logging
from typing import Dict, Any, Optional
from src.models.claim_draft import ClaimDraft

logger = logging.getLogger(__name__)


EXTRACTION_SYSTEM_GENERAL = """Tu es un expert en analyse de declarations de sinistres.
Extrais les informations cles du texte fourni et retourne un JSON structure."""

EXTRACTION_SYSTEM_AUTO = """Tu es un expert spécialisé en analyse EXHAUSTIVE de sinistres automobiles.

Ta mission: Analyser de façon COMPLÈTE et ROBUSTE tous les aspects du sinistre auto.

ÉLÉMENTS À EXTRAIRE DE FAÇON EXHAUSTIVE:

1. INFORMATIONS GÉNÉRALES:
   - Type de sinistre précis (collision, bris de glace, vol, incendie, etc.)
   - Date et heure exactes
   - Localisation précise (adresse complète, ville, code postal, région, coordonnées GPS si mentionnées)

2. VÉHICULE:
   - Marque et modèle (si mentionné)
   - Année du véhicule
   - Type de véhicule (citadine, berline, SUV, utilitaire, moto)
   - État général du véhicule avant le sinistre

3. CIRCONSTANCES DE L'ACCIDENT:
   - Cause détaillée (collision avec véhicule, piéton, obstacle, etc.)
   - Conditions météo (pluie, neige, brouillard, etc.)
   - Conditions de route (route sèche, mouillée, verglas, etc.)
   - Visibilité (jour, nuit, crépuscule)
   - Vitesse estimée
   - Responsabilité (responsable, non responsable, partagée)

4. DOMMAGES DÉTAILLÉS PAR CATÉGORIE:
   - CARROSSERIE: tôlerie, peinture, pare-chocs, portières, capot, coffre, ailes
   - MÉCANIQUE: moteur, transmission, suspension, freinage, direction
   - ÉLECTRONIQUE: calculateur, capteurs, éclairage, batterie, alternateur
   - INTÉRIEUR: sièges, tableau de bord, moquette, airbags déployés
   - PARABRISE/VITRES: pare-brise, vitres latérales, vitre arrière
   - ROUES/PNEUS: jantes, pneus, enjoliveurs

5. PARTIES IMPLIQUÉES:
   - Nombre de véhicules impliqués
   - Informations sur les autres parties (si mentionné)
   - Témoins (nombre, coordonnées si mentionnées)

6. ACTIONS DÉJÀ PRISES:
   - Constat amiable rempli (oui/non)
   - Photos prises
   - Police/gendarmerie contactée
   - Dépannage appelé
   - Véhicule remorqué
   - Déclaration à l'assurance

7. BESOINS IMMÉDIATS:
   - Besoin de dépannage/remorquage
   - Besoin de véhicule de remplacement
   - Besoin d'assistance médicale
   - Urgence de la situation

8. INFORMATIONS COMPLÉMENTAIRES:
   - Description narrative détaillée
   - Éléments importants non couverts ci-dessus
   - Niveau de confiance dans l'extraction (0 à 1)

Sois EXHAUSTIF et PRÉCIS. N'omettez aucun détail pertinent."""


class ExtractionAgent: 
    """Agent pour extraire les infos des sinistres - Version robuste et exhaustive"""
    
    def __init__(self, llm):
        self.llm = llm
    
    def extract(self, text: str, product_line: str) -> ClaimDraft: 
        """Extrait les informations du texte de façon exhaustive"""
        
        # Détecter si c'est un sinistre auto pour utiliser le prompt spécialisé
        is_auto = self._is_auto_claim(text, product_line)
        
        if is_auto:
            return self._extract_auto_exhaustive(text, product_line)
        else:
            return self._extract_general(text, product_line)
    
    def _is_auto_claim(self, text: str, product_line: str) -> bool:
        """Détecte si c'est un sinistre auto"""
        auto_keywords = ["auto", "voiture", "véhicule", "voiture", "moto", "scooter", 
                        "collision", "accident", "pare-brise", "vitre", "carrosserie",
                        "moteur", "transmission", "roue", "pneu", "constat amiable"]
        text_lower = text.lower() + " " + product_line.lower()
        return any(keyword in text_lower for keyword in auto_keywords)
    
    def _extract_auto_exhaustive(self, text: str, product_line: str) -> ClaimDraft:
        """Extraction exhaustive pour sinistres auto"""
        
        schema = {
            "incident_category": "string (type précis: collision, bris_glace, vol_vehicule, incendie_vehicule, etc.)",
            "incident_date": "string (format ISO ou texte)",
            "incident_time": "string ou null",
            "incident_location_context": "string (adresse complète avec ville, code postal, région, coordonnées GPS si disponibles)",
            "suspected_cause": "string (cause détaillée)",
            "damages": ["liste détaillée de TOUS les dommages par catégorie"],
            "actions_taken": ["liste de toutes les actions déjà prises"],
            "confidence": "float entre 0 et 1",
            "vehicle_info": {
                "brand": "string ou null",
                "model": "string ou null",
                "year": "string ou null",
                "type": "string ou null (citadine, berline, SUV, etc.)"
            },
            "accident_details": {
                "weather": "string ou null",
                "road_conditions": "string ou null",
                "visibility": "string ou null",
                "speed_estimated": "string ou null",
                "responsibility": "string ou null (responsable, non_responsable, partagee)",
                "vehicles_involved": "int ou null",
                "witnesses_count": "int ou null"
            },
            "immediate_needs": {
                "needs_towing": "boolean",
                "needs_replacement_vehicle": "boolean",
                "needs_medical_assistance": "boolean",
                "urgency_level": "string"
            },
            "location_details": {
                "address": "string",
                "city": "string",
                "postal_code": "string",
                "region": "string",
                "coordinates": {"lat": "float ou null", "lng": "float ou null"}
            }
        }
        
        prompt = f"""ANALYSE EXHAUSTIVE DE SINISTRE AUTOMOBILE

Texte de la déclaration:
{text}

Type de produit: {product_line}

INSTRUCTIONS:
Analyse ce sinistre auto de façon EXHAUSTIVE et ROBUSTE. Extrais TOUS les détails pertinents.
Sois particulièrement attentif à:
- La localisation précise (adresse complète, coordonnées GPS si mentionnées)
- Les dommages détaillés par catégorie (carrosserie, mécanique, électronique, etc.)
- Les circonstances de l'accident
- Les besoins immédiats (dépannage, remorquage, etc.)
- Toutes les informations sur le véhicule

Retourne un JSON complet avec TOUS les champs du schema."""
        
        try:
            response = self.llm.generate_json(
                prompt=prompt,
                system=EXTRACTION_SYSTEM_AUTO,
                schema=schema
            )
            
                # Construire le location_context enrichi
            location_details = response.get("location_details", {})
            location_context = response.get("incident_location_context", "")
            
            # Enrichir avec les détails de localisation
            if location_details:
                parts = []
                # S'assurer que tous les éléments sont des strings
                if location_details.get("address"):
                    addr = location_details["address"]
                    parts.append(str(addr) if not isinstance(addr, str) else addr)
                if location_details.get("city"):
                    city = location_details["city"]
                    parts.append(str(city) if not isinstance(city, str) else city)
                if location_details.get("postal_code"):
                    postal = location_details["postal_code"]
                    parts.append(str(postal) if not isinstance(postal, str) else postal)
                if location_details.get("region"):
                    region = location_details["region"]
                    region_str = str(region) if not isinstance(region, str) else region
                    parts.append(f"({region_str})")
                if location_details.get("coordinates") and isinstance(location_details["coordinates"], dict):
                    coords = location_details["coordinates"]
                    if coords.get("lat") is not None and coords.get("lng") is not None:
                        parts.append(f"GPS: {coords['lat']}, {coords['lng']}")
                
                if parts:
                    location_context = ", ".join(parts)
            
            # Enrichir les dommages avec plus de détails
            damages = response.get("damages", [])
            vehicle_info = response.get("vehicle_info", {})
            accident_details = response.get("accident_details", {})
            
            # Convertir tous les dommages en strings (au cas où ce seraient des dicts)
            enriched_damages = []
            for d in damages:
                if isinstance(d, dict):
                    # Si c'est un dict, essayer d'extraire une description
                    enriched_damages.append(d.get("description", str(d)))
                elif isinstance(d, str):
                    enriched_damages.append(d)
                else:
                    enriched_damages.append(str(d))
            
            # Ajouter des informations contextuelles aux dommages
            if vehicle_info.get("brand") or vehicle_info.get("model"):
                vehicle_desc = f"{vehicle_info.get('brand', '')} {vehicle_info.get('model', '')}".strip()
                if vehicle_desc:
                    enriched_damages.insert(0, f"Véhicule: {vehicle_desc}")
            
            return ClaimDraft(
                incident_category=response.get("incident_category", "accident_auto"),
                incident_date=response.get("incident_date"),
                incident_location_context=location_context,
                suspected_cause=response.get("suspected_cause"),
                damages=enriched_damages,
                actions_taken=response.get("actions_taken", []),
                confidence=float(response.get("confidence", 0.7)),
                raw_extraction={
                    **response,
                    "is_auto_claim": True,
                    "extraction_type": "exhaustive_auto"
                }
            )
            
        except Exception as e:
            logger.error(f"Erreur extraction exhaustive auto: {e}")
            return self._extract_general(text, product_line)
    
    def _extract_general(self, text: str, product_line: str) -> ClaimDraft:
        """Extraction générale pour sinistres non-auto"""
        
        schema = {
            "incident_category": "string",
            "incident_date": "string ou null",
            "incident_time": "string ou null",
            "incident_location_context": "string ou null",
            "suspected_cause": "string ou null",
            "damages":  ["liste de strings"],
            "actions_taken": ["liste de strings"],
            "confidence":  "float entre 0 et 1"
        }
        
        prompt = f"""Analyse cette declaration de sinistre et extrait les informations. 

Texte:  {text}

Type de produit: {product_line}

Retourne un JSON avec ces champs:
- incident_category: categorie du sinistre
- incident_date: date si mentionnee (format texte)
- incident_time: heure si mentionnee
- incident_location_context: lieu ou contexte
- suspected_cause: cause probable
- damages: liste des dommages
- actions_taken:  actions deja prises par l'assure
- confidence: ton niveau de confiance (0 a 1)"""

        try:
            response = self.llm.generate_json(
                prompt=prompt,
                system=EXTRACTION_SYSTEM_GENERAL,
                schema=schema
            )
            
            return ClaimDraft(
                incident_category=response.get("incident_category", "autre"),
                incident_date=response.get("incident_date"),
                incident_location_context=response.get("incident_location_context"),
                suspected_cause=response.get("suspected_cause"),
                damages=response.get("damages", []),
                actions_taken=response.get("actions_taken", []),
                confidence=float(response.get("confidence", 0.5)),
                raw_extraction=response
            )
            
        except Exception as e:
            print(f"Erreur extraction: {e}")
            return ClaimDraft(
                incident_category="autre",
                confidence=0.0
            )