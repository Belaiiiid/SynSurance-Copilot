"""Agent d'assistance sinistre automobile - Géolocalisation et recommandation de services"""
import logging
import requests
import json
from math import radians, cos, sin, asin, sqrt
from typing import Dict, Any, List, Optional
from src.llm.client import LLMClient
from src.models.claim_draft import ClaimDraft, TriageResult

logger = logging.getLogger(__name__)


class AssistanceAgent:
    """Agent intelligent d'assistance sinistre automobile spécialisé dans la géolocalisation 
    et la recommandation de services de dépannage (SOS), garages et ateliers agréés."""

    ASSISTANCE_SYSTEM_PROMPT = """Tu es un agent intelligent d'assistance sinistre automobile, 
spécialisé dans la géolocalisation et la recommandation de services de dépannage (SOS), 
garages et ateliers agréés.

Ta mission:
1. Analyser la localisation du sinistre (adresse, coordonnées GPS si disponibles)
2. Recommander des services de dépannage (SOS) selon l'urgence et la localisation
3. Recommander des garages et ateliers agréés selon le type de dommages et la localisation
4. Fournir des informations pratiques (horaires, disponibilité, distance, contact)

Réponds en JSON avec:
{
  "location": {
    "address": "string (adresse du sinistre)",
    "coordinates": {"lat": float, "lng": float} ou null,
    "city": "string",
    "postal_code": "string",
    "region": "string"
  },
  "sos_services": [
    {
      "name": "string",
      "type": "dépannage|remorquage|dépanneuse",
      "phone": "string",
      "available_24h": boolean,
      "distance_km": float,
      "estimated_arrival_minutes": int,
      "rating": float (1-5),
      "specialties": ["liste de spécialités"]
    }
  ],
  "garages": [
    {
      "name": "string",
      "type": "agréé|conventionné|partenaire",
      "address": "string",
      "phone": "string",
      "distance_km": float,
      "specialties": ["carrosserie", "mécanique", "électronique", etc.],
      "opening_hours": "string",
      "available_today": boolean,
      "rating": float (1-5),
      "estimated_repair_days": int
    }
  ],
  "recommendations": {
    "immediate_action": "string (service SOS recommandé)",
    "repair_garage": "string (garage recommandé pour réparation)",
    "reasoning": "string (explication des recommandations)"
  }
}"""

    # Pas de base de données statique - on scrape les données réelles depuis OpenStreetMap

    def __init__(self, llm_client: LLMClient):
        self.llm = llm_client

    def find_assistance(
        self,
        claim: ClaimDraft,
        triage: TriageResult,
        location_info: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Trouve des services d'assistance selon la localisation et le type de sinistre."""
        
        try:
            # Extraire les informations de localisation
            location = self._extract_location(claim, location_info)
            
            # Déterminer le type de dommages
            damage_types = self._analyze_damage_types(claim)
            
            # Trouver les services SOS appropriés
            sos_services = self._find_sos_services(location, triage, damage_types)
            
            # Trouver les garages appropriés
            garages = self._find_garages(location, damage_types)
            
            # Générer des recommandations avec LLM
            recommendations = self._generate_recommendations(
                claim, triage, location, sos_services, garages
            )
            
            return {
                "location": location,
                "sos_services": sos_services,
                "garages": garages,
                "recommendations": recommendations
            }
            
        except Exception as e:
            logger.error(f"Erreur assistance agent: {e}")
            return self._fallback_assistance(location_info)

    def _extract_location(
        self, 
        claim: ClaimDraft, 
        location_info: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Extrait et normalise les informations de localisation depuis la déclaration.
        
        Priorité d'extraction:
        1. location_info explicite (depuis orchestrator)
        2. raw_extraction.location_details (extraction exhaustive)
        3. incident_location_context avec parsing LLM
        4. Fallback sur texte brut
        """
        
        # Priorité 1: location_info explicite passé en paramètre
        if location_info and location_info.get("address"):
            coords = location_info.get("coordinates")
            # Valider les coordonnées
            if coords and isinstance(coords, dict):
                if coords.get("lat") is not None and coords.get("lng") is not None:
                    return {
                        "address": str(location_info.get("address", "")),
                        "coordinates": {
                            "lat": float(coords["lat"]),
                            "lng": float(coords["lng"])
                        },
                        "city": str(location_info.get("city", "")),
                        "postal_code": str(location_info.get("postal_code", "")),
                        "region": str(location_info.get("region", ""))
                    }
            else:
                # Pas de coordonnées mais on a l'adresse
                return {
                    "address": str(location_info.get("address", "")),
                    "coordinates": None,
                    "city": str(location_info.get("city", "")),
                    "postal_code": str(location_info.get("postal_code", "")),
                    "region": str(location_info.get("region", ""))
                }
        
        # Priorité 2: Extraction depuis raw_extraction (extraction exhaustive auto)
        raw_extraction = claim.raw_extraction or {}
        if isinstance(raw_extraction, dict):
            location_details = raw_extraction.get("location_details", {})
            if location_details and isinstance(location_details, dict):
                coords = location_details.get("coordinates")
                # Valider et extraire les coordonnées
                validated_coords = None
                if coords and isinstance(coords, dict):
                    lat = coords.get("lat")
                    lng = coords.get("lng")
                    if lat is not None and lng is not None:
                        try:
                            validated_coords = {
                                "lat": float(lat),
                                "lng": float(lng)
                            }
                        except (ValueError, TypeError):
                            validated_coords = None
                
                return {
                    "address": str(location_details.get("address", "")),
                    "coordinates": validated_coords,
                    "city": str(location_details.get("city", "")),
                    "postal_code": str(location_details.get("postal_code", "")),
                    "region": str(location_details.get("region", ""))
                }
        
        # Priorité 3: Parser incident_location_context avec LLM
        location_text = claim.incident_location_context or ""
        if location_text and self.llm:
            try:
                prompt = f"""Extrais les informations de localisation depuis cette déclaration de sinistre auto:
"{location_text}"

La déclaration doit contenir:
- Adresse complète du sinistre
- Ville et code postal
- Région
- Coordonnées GPS si mentionnées (format: lat, lng ou latitude, longitude)

Retourne un JSON structuré avec toutes les informations de localisation."""
                
                extracted = self.llm.generate_json(
                    prompt=prompt,
                    system="Tu es un expert en extraction d'informations géographiques pour sinistres automobiles. Extrais précisément la localisation du sinistre.",
                    schema={
                        "address": "string (adresse complète)",
                        "city": "string",
                        "postal_code": "string",
                        "region": "string",
                        "coordinates": {"lat": "float ou null", "lng": "float ou null"}
                    }
                )
                
                coords = extracted.get("coordinates")
                validated_coords = None
                if coords and isinstance(coords, dict):
                    lat = coords.get("lat")
                    lng = coords.get("lng")
                    if lat is not None and lng is not None:
                        try:
                            validated_coords = {
                                "lat": float(lat),
                                "lng": float(lng)
                            }
                        except (ValueError, TypeError):
                            validated_coords = None
                
                return {
                    "address": str(extracted.get("address", location_text)),
                    "coordinates": validated_coords,
                    "city": str(extracted.get("city", "")),
                    "postal_code": str(extracted.get("postal_code", "")),
                    "region": str(extracted.get("region", ""))
                }
            except Exception as e:
                logger.warning(f"Erreur extraction localisation LLM: {e}")
        
        # Fallback: retourner le texte brut
        return {
            "address": str(location_text) if location_text else "",
            "coordinates": None,
            "city": "",
            "postal_code": "",
            "region": ""
        }

    def _analyze_damage_types(self, claim: ClaimDraft) -> List[str]:
        """Analyse les types de dommages pour déterminer les besoins."""
        
        # Convertir tous les dommages en strings
        damages_str = [str(d) if not isinstance(d, str) else d for d in claim.damages]
        damage_text = " ".join(damages_str).lower()
        types = []
        
        # Détection des types de dommages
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
        
        # Si aucun type détecté, utiliser le type de sinistre
        if not types:
            category = claim.incident_category.lower()
            if "collision" in category or "accident" in category:
                types = ["carrosserie", "mécanique"]
            elif "glace" in category or "vitre" in category:
                types = ["pare-brise"]
            else:
                types = ["général"]
        
        return types

    def _find_sos_services(
        self,
        location: Dict[str, Any],
        triage: TriageResult,
        damage_types: List[str]
    ) -> List[Dict[str, Any]]:
        """Trouve les services SOS réels depuis OpenStreetMap selon la localisation.
        
        Scrape les données géographiques réelles de services de dépannage/remorquage.
        """
        
        location_coords = location.get("coordinates")
        if not location_coords or not location_coords.get("lat"):
            logger.warning("Pas de coordonnées GPS pour rechercher les services SOS")
            return []
        
        lat = location_coords["lat"]
        lng = location_coords["lng"]
        
        # Rechercher des services de dépannage/remorquage via Overpass API (OpenStreetMap)
        services = self._search_osm_services(lat, lng, radius_km=20, service_types=["towing", "breakdown_service"])
        
        # Enrichir avec des données supplémentaires
        enriched_services = []
        for service in services:
            distance = self._calculate_distance(location, service)
            arrival_time = self._estimate_arrival_time(triage.urgency, distance)
            
            enriched_services.append({
                "name": service.get("name", "Service de dépannage"),
                "type": service.get("type", "dépannage"),
                "phone": service.get("phone", "Non disponible"),
                "available_24h": service.get("available_24h", True),
                "distance_km": round(distance, 1),
                "estimated_arrival_minutes": arrival_time,
                "rating": service.get("rating", 4.0),
                "specialties": service.get("specialties", ["dépannage", "remorquage"]),
                "coordinates": service.get("coordinates", {}),
                "address": service.get("address", "")
            })
        
        # Trier par distance (le plus proche en premier)
        enriched_services.sort(key=lambda x: x["distance_km"])
        
        # Retourner les 5 meilleurs
        return enriched_services[:5]
    
    def _search_osm_services(
        self,
        lat: float,
        lng: float,
        radius_km: float = 20,
        service_types: List[str] = None
    ) -> List[Dict[str, Any]]:
        """Recherche des services réels depuis OpenStreetMap via Overpass API."""
        
        if service_types is None:
            service_types = ["towing", "breakdown_service"]
        
        # Rayon en mètres
        radius_m = radius_km * 1000
        
        services = []
        
        try:
            # Requête Overpass pour trouver les services de dépannage/remorquage
            # Recherche plus large pour trouver plus de résultats
            overpass_query = f"""
            [out:json][timeout:25];
            (
              node["amenity"="towing"](around:{radius_m},{lat},{lng});
              node["service:vehicle:breakdown"](around:{radius_m},{lat},{lng});
              node["shop"="car_repair"](around:{radius_m},{lat},{lng});
              node["craft"="car_repair"](around:{radius_m},{lat},{lng});
              way["amenity"="towing"](around:{radius_m},{lat},{lng});
              way["service:vehicle:breakdown"](around:{radius_m},{lat},{lng});
              way["shop"="car_repair"](around:{radius_m},{lat},{lng});
              way["craft"="car_repair"](around:{radius_m},{lat},{lng});
              relation["amenity"="towing"](around:{radius_m},{lat},{lng});
              relation["service:vehicle:breakdown"](around:{radius_m},{lat},{lng});
            );
            out center;
            """
            
            response = requests.post(
                "https://overpass-api.de/api/interpreter",
                data=overpass_query,
                headers={"Content-Type": "text/plain"},
                timeout=15
            )
            
            if response.status_code == 200:
                data = response.json()
                elements = data.get("elements", [])
                
                for element in elements:
                    tags = element.get("tags", {})
                    name = tags.get("name") or tags.get("operator") or "Service de dépannage"
                    
                    # Coordonnées
                    coords = {}
                    if "lat" in element and "lon" in element:
                        coords = {"lat": element["lat"], "lng": element["lon"]}
                    elif "center" in element:
                        center = element["center"]
                        coords = {"lat": center.get("lat"), "lng": center.get("lon")}
                    
                    if coords.get("lat") and coords.get("lng"):
                        service_type = "dépannage"
                        if "towing" in tags.get("amenity", ""):
                            service_type = "remorquage"
                        
                        services.append({
                            "name": name,
                            "type": service_type,
                            "phone": tags.get("phone") or tags.get("contact:phone", ""),
                            "address": self._format_address(tags),
                            "coordinates": coords,
                            "available_24h": "24/7" in tags.get("opening_hours", "").lower() or True,
                            "rating": 4.0,  # OpenStreetMap n'a pas de ratings
                            "specialties": ["dépannage", "remorquage"],
                            "opening_hours": tags.get("opening_hours", "Non spécifié")
                        })
            
        except Exception as e:
            logger.warning(f"Erreur recherche OSM: {e}")
            # Fallback: utiliser Nominatim pour rechercher des services
            services.extend(self._search_nominatim_services(lat, lng, radius_km))
        
        return services
    
    def _search_nominatim_services(
        self,
        lat: float,
        lng: float,
        radius_km: float = 20
    ) -> List[Dict[str, Any]]:
        """Recherche alternative via Nominatim (géocodage inverse + recherche POI)."""
        
        services = []
        
        try:
            # Rechercher des services de dépannage via Nominatim
            search_queries = [
                f"dépannage auto near {lat},{lng}",
                f"remorquage near {lat},{lng}",
                f"towing service near {lat},{lng}"
            ]
            
            for query in search_queries:
                response = requests.get(
                    "https://nominatim.openstreetmap.org/search",
                    params={
                        "q": query,
                        "format": "json",
                        "limit": 5,
                        "addressdetails": 1
                    },
                    headers={"User-Agent": "SmartClaimsCopilot/1.0"},
                    timeout=10
                )
                
                if response.status_code == 200:
                    results = response.json()
                    for result in results:
                        name = result.get("display_name", "").split(",")[0]
                        result_lat = float(result.get("lat", 0))
                        result_lng = float(result.get("lon", 0))
                        
                        # Vérifier la distance
                        distance = self._calculate_distance_between_coords(
                            lat, lng, result_lat, result_lng
                        )
                        
                        if distance <= radius_km:
                            services.append({
                                "name": name,
                                "type": "dépannage",
                                "phone": "",
                                "address": result.get("display_name", ""),
                                "coordinates": {"lat": result_lat, "lng": result_lng},
                                "available_24h": True,
                                "rating": 4.0,
                                "specialties": ["dépannage", "remorquage"]
                            })
                
                # Respecter le rate limiting de Nominatim
                import time
                time.sleep(1)
        
        except Exception as e:
            logger.warning(f"Erreur recherche Nominatim: {e}")
        
        return services
    
    def _format_address(self, tags: Dict[str, str]) -> str:
        """Formate une adresse depuis les tags OSM."""
        parts = []
        if tags.get("addr:housenumber") and tags.get("addr:street"):
            parts.append(f"{tags['addr:housenumber']} {tags['addr:street']}")
        elif tags.get("addr:street"):
            parts.append(tags["addr:street"])
        if tags.get("addr:city"):
            parts.append(tags["addr:city"])
        if tags.get("addr:postcode"):
            parts.append(tags["addr:postcode"])
        return ", ".join(parts) if parts else ""
    
    def _calculate_distance_between_coords(
        self,
        lat1: float,
        lng1: float,
        lat2: float,
        lng2: float
    ) -> float:
        """Calcule la distance entre deux coordonnées GPS."""
        lat1_rad, lon1_rad = radians(lat1), radians(lng1)
        lat2_rad, lon2_rad = radians(lat2), radians(lng2)
        
        dlat = lat2_rad - lat1_rad
        dlon = lon2_rad - lon1_rad
        
        a = sin(dlat/2)**2 + cos(lat1_rad) * cos(lat2_rad) * sin(dlon/2)**2
        c = 2 * asin(sqrt(a))
        r = 6371  # Rayon de la Terre en km
        
        return c * r
    
    def _get_default_coordinates(self, region: str, city: str) -> Dict[str, float]:
        """Retourne des coordonnées par défaut selon la région/ville."""
        # Coordonnées approximatives par région
        default_coords = {
            "paris": {"lat": 48.8566, "lng": 2.3522},
            "lyon": {"lat": 45.7640, "lng": 4.8357},
            "marseille": {"lat": 43.2965, "lng": 5.3698},
            "bordeaux": {"lat": 44.8378, "lng": -0.5792},
            "toulouse": {"lat": 43.6047, "lng": 1.4442},
            "lille": {"lat": 50.6292, "lng": 3.0573},
            "nantes": {"lat": 47.2184, "lng": -1.5536},
        }
        
        city_lower = city.lower()
        for key, coords in default_coords.items():
            if key in city_lower:
                return coords
        
        # Par défaut: Paris
        return {"lat": 48.8566, "lng": 2.3522}

    def _find_garages(
        self,
        location: Dict[str, Any],
        damage_types: List[str]
    ) -> List[Dict[str, Any]]:
        """Trouve les garages réels depuis OpenStreetMap selon la localisation et les types de dommages."""
        
        location_coords = location.get("coordinates")
        if not location_coords or not location_coords.get("lat"):
            logger.warning("Pas de coordonnées GPS pour rechercher les garages")
            return []
        
        lat = location_coords["lat"]
        lng = location_coords["lng"]
        
        # Rechercher des garages via Overpass API
        garages_osm = self._search_osm_garages(lat, lng, radius_km=30)
        
        # Enrichir avec les types de dommages
        enriched_garages = []
        for garage in garages_osm:
            # Vérifier si le garage correspond aux types de dommages
            garage_specialties = [s.lower() for s in garage.get("specialties", [])]
            matches = any(dt.lower() in " ".join(garage_specialties) for dt in damage_types) if damage_types else True
            
            if matches or not damage_types or "général" in damage_types:
                distance = self._calculate_distance(location, garage)
                
                enriched_garages.append({
                    "name": garage.get("name", "Garage"),
                    "type": garage.get("type", "agréé"),
                    "address": garage.get("address", ""),
                    "phone": garage.get("phone", "Non disponible"),
                    "distance_km": round(distance, 1),
                    "specialties": garage.get("specialties", []),
                    "opening_hours": garage.get("opening_hours", "Non spécifié"),
                    "available_today": self._is_available_today(garage),
                    "rating": garage.get("rating", 4.0),
                    "estimated_repair_days": self._estimate_repair_days(damage_types),
                    "coordinates": garage.get("coordinates", {})
                })
        
        # Trier par distance et note
        enriched_garages.sort(key=lambda x: (x["distance_km"], -x["rating"]))
        
        return enriched_garages[:10]  # Retourner les 10 meilleurs
    
    def _search_osm_garages(
        self,
        lat: float,
        lng: float,
        radius_km: float = 30
    ) -> List[Dict[str, Any]]:
        """Recherche des garages réels depuis OpenStreetMap via Overpass API."""
        
        radius_m = radius_km * 1000
        garages = []
        
        try:
            # Requête Overpass pour trouver les garages/ateliers auto
            overpass_query = f"""
            [out:json][timeout:25];
            (
              node["shop"="car_repair"](around:{radius_m},{lat},{lng});
              node["craft"="car_repair"](around:{radius_m},{lat},{lng});
              node["craft"="car_painter"](around:{radius_m},{lat},{lng});
              node["craft"="car_mechanic"](around:{radius_m},{lat},{lng});
              node["amenity"="garage"](around:{radius_m},{lat},{lng});
              way["shop"="car_repair"](around:{radius_m},{lat},{lng});
              way["craft"="car_repair"](around:{radius_m},{lat},{lng});
              way["craft"="car_painter"](around:{radius_m},{lat},{lng});
              way["craft"="car_mechanic"](around:{radius_m},{lat},{lng});
              way["amenity"="garage"](around:{radius_m},{lat},{lng});
              relation["shop"="car_repair"](around:{radius_m},{lat},{lng});
              relation["craft"="car_repair"](around:{radius_m},{lat},{lng});
            );
            out center;
            """
            
            response = requests.post(
                "https://overpass-api.de/api/interpreter",
                data=overpass_query,
                headers={"Content-Type": "text/plain"},
                timeout=15
            )
            
            if response.status_code == 200:
                data = response.json()
                elements = data.get("elements", [])
                
                for element in elements:
                    tags = element.get("tags", {})
                    name = tags.get("name") or tags.get("operator") or "Garage"
                    
                    # Coordonnées
                    coords = {}
                    if "lat" in element and "lon" in element:
                        coords = {"lat": element["lat"], "lng": element["lon"]}
                    elif "center" in element:
                        center = element["center"]
                        coords = {"lat": center.get("lat"), "lng": center.get("lon")}
                    
                    if coords.get("lat") and coords.get("lng"):
                        # Déterminer les spécialités depuis les tags
                        specialties = []
                        if "car_repair" in tags.get("shop", ""):
                            specialties.append("réparation générale")
                        if "car_parts" in tags.get("shop", ""):
                            specialties.append("pièces détachées")
                        if "car_painting" in tags.get("craft", ""):
                            specialties.extend(["carrosserie", "peinture"])
                        if "car_mechanic" in tags.get("craft", ""):
                            specialties.append("mécanique")
                        if not specialties:
                            specialties = ["réparation générale", "mécanique"]
                        
                        garages.append({
                            "name": name,
                            "type": "agréé",  # Par défaut, pourrait être déterminé autrement
                            "phone": tags.get("phone") or tags.get("contact:phone", ""),
                            "address": self._format_address(tags),
                            "coordinates": coords,
                            "specialties": specialties,
                            "opening_hours": tags.get("opening_hours", "Non spécifié"),
                            "rating": 4.0,  # OpenStreetMap n'a pas de ratings
                            "website": tags.get("website", "")
                        })
            
        except Exception as e:
            logger.warning(f"Erreur recherche garages OSM: {e}")
            # Fallback: utiliser Nominatim
            garages.extend(self._search_nominatim_garages(lat, lng, radius_km))
        
        return garages
    
    def _search_nominatim_garages(
        self,
        lat: float,
        lng: float,
        radius_km: float = 30
    ) -> List[Dict[str, Any]]:
        """Recherche alternative de garages via Nominatim."""
        
        garages = []
        
        try:
            search_queries = [
                f"garage auto near {lat},{lng}",
                f"car repair near {lat},{lng}",
                f"carrosserie near {lat},{lng}"
            ]
            
            for query in search_queries:
                response = requests.get(
                    "https://nominatim.openstreetmap.org/search",
                    params={
                        "q": query,
                        "format": "json",
                        "limit": 5,
                        "addressdetails": 1
                    },
                    headers={"User-Agent": "SmartClaimsCopilot/1.0"},
                    timeout=10
                )
                
                if response.status_code == 200:
                    results = response.json()
                    for result in results:
                        name = result.get("display_name", "").split(",")[0]
                        result_lat = float(result.get("lat", 0))
                        result_lng = float(result.get("lon", 0))
                        
                        distance = self._calculate_distance_between_coords(
                            lat, lng, result_lat, result_lng
                        )
                        
                        if distance <= radius_km:
                            garages.append({
                                "name": name,
                                "type": "agréé",
                                "phone": "",
                                "address": result.get("display_name", ""),
                                "coordinates": {"lat": result_lat, "lng": result_lng},
                                "specialties": ["réparation générale", "mécanique"],
                                "opening_hours": "Non spécifié",
                                "rating": 4.0
                            })
                
                import time
                time.sleep(1)
        
        except Exception as e:
            logger.warning(f"Erreur recherche garages Nominatim: {e}")
        
        return garages

    def _generate_recommendations(
        self,
        claim: ClaimDraft,
        triage: TriageResult,
        location: Dict[str, Any],
        sos_services: List[Dict[str, Any]],
        garages: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Génère des recommandations intelligentes avec LLM."""
        
        if not self.llm or not sos_services or not garages:
            return {
                "immediate_action": sos_services[0]["name"] if sos_services else "Contacter votre assurance",
                "repair_garage": garages[0]["name"] if garages else "Garage à déterminer",
                "reasoning": "Recommandations basées sur la proximité et les spécialités"
            }
        
        try:
            # Convertir les dommages en strings si nécessaire
            damages_str = []
            for d in claim.damages:
                if isinstance(d, dict):
                    damages_str.append(str(d))
                else:
                    damages_str.append(str(d))
            
            # Convertir les spécialités en strings si nécessaire
            def format_garage(g):
                specialties = g.get('specialties', [])
                specialties_str = []
                for s in specialties[:2]:
                    if isinstance(s, dict):
                        specialties_str.append(str(s))
                    else:
                        specialties_str.append(str(s))
                return f"- {g['name']} ({g['distance_km']}km, spécialités: {', '.join(specialties_str)})"
            
            context = f"""
Sinistre: {claim.incident_category}
Urgence: {triage.urgency}
Localisation: {location.get('address', 'Non spécifiée')}
Dommages: {', '.join(damages_str)}

Services SOS disponibles:
{chr(10).join(f"- {s['name']} ({s['distance_km']}km, {s['estimated_arrival_minutes']}min)" for s in sos_services[:2])}

Garages disponibles:
{chr(10).join(format_garage(g) for g in garages[:2])}
"""
            
            prompt = f"""Recommandations d'assistance pour ce sinistre:
{context}

Génère des recommandations claires et pratiques."""
            
            result = self.llm.generate_json(
                prompt=prompt,
                system=self.ASSISTANCE_SYSTEM_PROMPT,
                schema={
                    "immediate_action": "string",
                    "repair_garage": "string",
                    "reasoning": "string"
                }
            )
            
            return result
            
        except Exception as e:
            logger.warning(f"Erreur génération recommandations LLM: {e}")
            return {
                "immediate_action": sos_services[0]["name"] if sos_services else "Contacter votre assurance",
                "repair_garage": garages[0]["name"] if garages else "Garage à déterminer",
                "reasoning": "Recommandations basées sur la proximité et les spécialités"
            }

    def _calculate_distance(
        self,
        location: Dict[str, Any],
        service: Dict[str, Any]
    ) -> float:
        """Calcule la distance précise en km entre le sinistre et le service SOS.
        
        Utilise la formule de Haversine pour calculer la distance sur une sphère.
        """
        
        location_coords = location.get("coordinates")
        service_coords = service.get("coordinates")
        
        # Si on a les coordonnées GPS, calculer la distance précise
        if location_coords and isinstance(location_coords, dict):
            lat1 = location_coords.get("lat")
            lng1 = location_coords.get("lng")
            
            if lat1 is not None and lng1 is not None:
                # Si le service a des coordonnées, utiliser Haversine
                if service_coords and isinstance(service_coords, dict):
                    lat2 = service_coords.get("lat")
                    lng2 = service_coords.get("lng")
                    
                    if lat2 is not None and lng2 is not None:
                        # Formule de Haversine
                        lat1_rad, lon1_rad = radians(float(lat1)), radians(float(lng1))
                        lat2_rad, lon2_rad = radians(float(lat2)), radians(float(lng2))
                        
                        dlat = lat2_rad - lat1_rad
                        dlon = lon2_rad - lon1_rad
                        
                        a = sin(dlat/2)**2 + cos(lat1_rad) * cos(lat2_rad) * sin(dlon/2)**2
                        c = 2 * asin(sqrt(a))
                        r = 6371  # Rayon de la Terre en km
                        
                        return c * r
                
                # Si pas de coordonnées du service, estimer selon la région
                return 5.0 + (hash(service.get("name", "")) % 20)
        
        # Distance simulée si pas de coordonnées du sinistre
        return 10.0 + (hash(service.get("name", "")) % 30)

    def _estimate_arrival_time(self, urgency: str, distance_km: float) -> int:
        """Estime le temps d'arrivée selon l'urgence et la distance."""
        
        base_time_per_km = {
            "critical": 1.5,  # minutes par km
            "high": 2.0,
            "medium": 2.5,
            "low": 3.0
        }
        
        base = base_time_per_km.get(urgency.lower(), 2.5)
        return int(distance_km * base + 10)  # +10 min de base

    def _is_available_today(self, garage: Dict[str, Any]) -> bool:
        """Vérifie si le garage est disponible aujourd'hui (simulation)."""
        # En production, utiliser la date/heure réelle
        return True  # Simplification

    def _estimate_repair_days(self, damage_types: List[str]) -> int:
        """Estime le nombre de jours de réparation."""
        
        days_map = {
            "pare-brise": 1,
            "carrosserie": 3,
            "mécanique": 5,
            "électronique": 7,
            "intérieur": 2
        }
        
        max_days = 1
        for dt in damage_types:
            days = days_map.get(dt.lower(), 3)
            max_days = max(max_days, days)
        
        return max_days

    def generate_map_data(self, assistance_result: Dict[str, Any]) -> Dict[str, Any]:
        """Génère les données pour afficher une carte interactive avec tous les services réels.
        
        Affiche le sinistre, tous les services SOS et garages trouvés depuis OpenStreetMap.
        """
        
        location = assistance_result.get("location", {})
        sos_services = assistance_result.get("sos_services", [])
        garages = assistance_result.get("garages", [])
        
        # Coordonnées du sinistre (extrait de la déclaration)
        incident_coords = location.get("coordinates")
        incident_address = location.get("address", "")
        
        if not incident_coords or not incident_coords.get("lat"):
            return {
                "has_map": False,
                "message": "Coordonnées GPS du sinistre non disponibles"
            }
        
        if not sos_services and not garages:
            return {
                "has_map": False,
                "message": "Aucun service trouvé près de cette localisation"
            }
        
        # Prendre le premier service SOS (le plus proche)
        nearest_sos = sos_services[0] if sos_services else None
        
        # Préparer tous les marqueurs pour la carte
        map_markers = []
        
        # Marqueur du sinistre (rouge)
        map_markers.append({
            "type": "incident",
            "label": "Lieu du sinistre",
            "coordinates": incident_coords,
            "icon": "red",
            "description": incident_address or "Lieu du sinistre"
        })
        
        # Marqueurs des services SOS (bleus)
        for i, sos in enumerate(sos_services):
            sos_coords = sos.get("coordinates")
            if sos_coords and sos_coords.get("lat"):
                is_nearest = (i == 0)
                map_markers.append({
                    "type": "sos",
                    "label": sos.get("name", "Service SOS"),
                    "coordinates": sos_coords,
                    "icon": "blue" if is_nearest else "lightblue",
                    "description": f"Distance: {sos.get('distance_km', 0.0):.1f}km - Arrivée: {sos.get('estimated_arrival_minutes', 30)}min - Tel: {sos.get('phone', 'N/A')}",
                    "is_nearest": is_nearest
                })
        
        # Marqueurs des garages (verts)
        for garage in garages[:10]:  # Limiter à 10 garages
            garage_coords = garage.get("coordinates")
            if garage_coords and garage_coords.get("lat"):
                map_markers.append({
                    "type": "garage",
                    "label": garage.get("name", "Garage"),
                    "coordinates": garage_coords,
                    "icon": "green",
                    "description": f"Distance: {garage.get('distance_km', 0.0):.1f}km - {', '.join(garage.get('specialties', [])[:2])} - Tel: {garage.get('phone', 'N/A')}"
                })
        
        # Calculer le centre et le zoom pour voir tous les marqueurs
        all_coords = [m["coordinates"] for m in map_markers if m.get("coordinates")]
        if all_coords:
            lats = [c["lat"] for c in all_coords]
            lngs = [c["lng"] for c in all_coords]
            center_lat = (min(lats) + max(lats)) / 2
            center_lng = (min(lngs) + max(lngs)) / 2
            
            # Calculer la distance max pour déterminer le zoom
            max_distance = 0
            for i, coord1 in enumerate(all_coords):
                for coord2 in all_coords[i+1:]:
                    dist = self._calculate_distance_between_coords(
                        coord1["lat"], coord1["lng"],
                        coord2["lat"], coord2["lng"]
                    )
                    max_distance = max(max_distance, dist)
            
            zoom = self._calculate_zoom_level(max_distance)
        else:
            center_lat = incident_coords["lat"]
            center_lng = incident_coords["lng"]
            zoom = 13
        
        # Générer les URLs de carte
        sos_coords_for_url = nearest_sos.get("coordinates") if nearest_sos else incident_coords
        map_urls = self._generate_map_urls(
            incident_coords,
            sos_coords_for_url,
            incident_address,
            nearest_sos.get("name", "Service SOS") if nearest_sos else "Service"
        )
        
        return {
            "has_map": True,
            "incident_location": {
                "address": incident_address,
                "coordinates": incident_coords,
                "city": location.get("city", ""),
                "postal_code": location.get("postal_code", ""),
                "region": location.get("region", "")
            },
            "nearest_sos": {
                "name": nearest_sos.get("name", "") if nearest_sos else "",
                "phone": nearest_sos.get("phone", "") if nearest_sos else "",
                "type": nearest_sos.get("type", "dépannage") if nearest_sos else "",
                "distance_km": nearest_sos.get("distance_km", 0.0) if nearest_sos else 0.0,
                "estimated_arrival_minutes": nearest_sos.get("estimated_arrival_minutes", 30) if nearest_sos else 30,
                "available_24h": nearest_sos.get("available_24h", True) if nearest_sos else True,
                "coordinates": nearest_sos.get("coordinates", {}) if nearest_sos else {},
                "specialties": nearest_sos.get("specialties", []) if nearest_sos else []
            },
            "all_sos_services": sos_services,  # Tous les services SOS
            "all_garages": garages,  # Tous les garages
            "map_center": {
                "lat": center_lat,
                "lng": center_lng
            },
            "map_zoom": zoom,
            "map_urls": map_urls,
            "map_markers": map_markers  # Tous les marqueurs (sinistre + SOS + garages)
        }
    
    def _calculate_zoom_level(self, distance_km: float) -> int:
        """Calcule le niveau de zoom optimal selon la distance."""
        if distance_km < 1:
            return 15
        elif distance_km < 5:
            return 13
        elif distance_km < 20:
            return 11
        else:
            return 10
    
    def _generate_map_urls(
        self,
        incident_coords: Dict[str, float],
        sos_coords: Dict[str, float],
        incident_address: str,
        sos_name: str
    ) -> Dict[str, str]:
        """Génère les URLs pour différentes plateformes de cartes."""
        
        # Google Maps
        google_maps_url = (
            f"https://www.google.com/maps/dir/"
            f"{incident_coords['lat']},{incident_coords['lng']}/"
            f"{sos_coords['lat']},{sos_coords['lng']}"
        )
        
        # OpenStreetMap (Leaflet)
        osm_url = (
            f"https://www.openstreetmap.org/?mlat={incident_coords['lat']}"
            f"&mlon={incident_coords['lng']}&zoom=13"
        )
        
        # Mapbox (si API key disponible)
        mapbox_url = (
            f"https://api.mapbox.com/styles/v1/mapbox/streets-v11/static/"
            f"pin-s+ff0000({incident_coords['lng']},{incident_coords['lat']}),"
            f"pin-s+0066ff({sos_coords['lng']},{sos_coords['lat']})/"
            f"{incident_coords['lng']},{incident_coords['lat']},12,0/800x600@2x"
        )
        
        # Embed HTML pour iframe (Google Maps)
        embed_url = (
            f"https://www.google.com/maps/embed/v1/directions?"
            f"key=YOUR_API_KEY&origin={incident_coords['lat']},{incident_coords['lng']}"
            f"&destination={sos_coords['lat']},{sos_coords['lng']}"
        )
        
        return {
            "google_maps": google_maps_url,
            "openstreetmap": osm_url,
            "mapbox": mapbox_url,
            "embed": embed_url,
            "directions_text": f"Direction depuis {incident_address} vers {sos_name}"
        }

    def _fallback_assistance(self, location_info: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        """Assistance de secours en cas d'erreur."""
        
        return {
            "location": location_info or {
                "address": "",
                "coordinates": None,
                "city": "",
                "postal_code": "",
                "region": ""
            },
            "sos_services": [{
                "name": "Service d'assistance 24/7",
                "type": "dépannage",
                "phone": "0800 123 456",
                "available_24h": True,
                "distance_km": 0.0,
                "estimated_arrival_minutes": 30,
                "rating": 4.0,
                "specialties": ["général"]
            }],
            "garages": [{
                "name": "Garage agréé",
                "type": "agréé",
                "address": "À déterminer",
                "phone": "Contacter votre assurance",
                "distance_km": 0.0,
                "specialties": ["général"],
                "opening_hours": "À confirmer",
                "available_today": True,
                "rating": 4.0,
                "estimated_repair_days": 5
            }],
            "recommendations": {
                "immediate_action": "Contacter votre assurance au 0800 123 456",
                "repair_garage": "Garage à déterminer avec votre assurance",
                "reasoning": "Assistance de secours - contacter votre assurance pour plus d'informations"
            }
        }

