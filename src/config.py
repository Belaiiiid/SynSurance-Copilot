"""Configuration de l'application, lue depuis les variables d'environnement (fichier .env)."""
import os

from dotenv import load_dotenv

load_dotenv()

APP_NAME = os.getenv("APP_NAME", "SynSurance Copilot")
APP_VERSION = os.getenv("APP_VERSION", "1.0.0")

# Fournisseurs LLM : Groq (par défaut) ou OpenRouter
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
MODEL_NAME = os.getenv("MODEL_NAME", "llama-3.3-70b-versatile")
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "meta-llama/llama-3.3-70b-instruct")
