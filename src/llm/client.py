"""LLM Gateway - Multi-Provider (Groq + OpenRouter)"""
import json
import requests
from groq import Groq
from src.config import GROQ_API_KEY, OPENROUTER_API_KEY, MODEL_NAME, OPENROUTER_MODEL
from typing import Optional

class LLMClient:
    """Client Multi-Provider LLM"""

    

    def __init__(self, provider: str = "groq", model: Optional[str] = None):
        self.provider = provider
        
        if provider == "openrouter":
            self.model = model or OPENROUTER_MODEL
            if not OPENROUTER_API_KEY: 
                raise ValueError("OPENROUTER_API_KEY manquante dans . env")
            self.api_key = OPENROUTER_API_KEY
        else:
            self.model = model or MODEL_NAME
            if not GROQ_API_KEY: 
                raise ValueError("GROQ_API_KEY manquante dans . env")
            self.client = Groq(api_key=GROQ_API_KEY)

    def generate(self, prompt: str, system:  str = None,
                 response_format: Optional[str] = None, temperature=0.3) -> str:
        """Genere une reponse"""
        
        if self.provider == "openrouter":
            return self._generate_openrouter(prompt, system, response_format, temperature)
        else:
            return self._generate_groq(prompt, system, response_format, temperature)

    def _generate_groq(self, prompt:  str, system: str = None,
                       response_format=None, temperature=0.3) -> str:
        """Genere via Groq"""
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        kwargs = {
            "model": self.model,
            "messages":  messages,
            "temperature": temperature
        }

        if response_format == "json":
            kwargs["response_format"] = {"type": "json_object"}

        try:
            response = self.client. chat.completions. create(**kwargs)
            return response.choices[0].message. content
        except Exception as e:
            raise Exception(f"Erreur Groq: {str(e)}")

    def _generate_openrouter(self, prompt: str, system: str = None,
                             response_format=None, temperature=0.3) -> str:
        """Genere via OpenRouter"""
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://smart-claims-copilot.app",
            "X-Title": "Smart Claims Copilot"
        }

        data = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature
        }

        if response_format == "json":
            data["response_format"] = {"type": "json_object"}

        try:
            response = requests.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers=headers,
                json=data,
                timeout=60
            )
            response.raise_for_status()
            return response.json()["choices"][0]["message"]["content"]
        except Exception as e:
            raise Exception(f"Erreur OpenRouter: {str(e)}")

    def generate_json(self, prompt: str, system:  str = None,
                     schema: dict = None) -> dict:
        """Genere une reponse JSON"""
        if schema:
            prompt += f"\n\nReponds UNIQUEMENT avec un JSON valide:\n{json.dumps(schema, indent=2, ensure_ascii=False)}"
        
        try: 
            response_text = self.generate(
                prompt=prompt,
                system=system,
                response_format="json",
                temperature=0.2
            )
            return json.loads(response_text)
        except json.JSONDecodeError: 
            return self._repair_json(response_text)

    def _repair_json(self, text:  str) -> dict:
        """Repare un JSON invalide"""
        try: 
            start = text.find('{')
            end = text.rfind('}') + 1
            if start != -1 and end > start:
                return json.loads(text[start:end])
        except: 
            pass
        raise ValueError(f"JSON invalide: {text[: 200]}")