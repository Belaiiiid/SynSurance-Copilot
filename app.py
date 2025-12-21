"""Smart Claims Copilot - UI Corporate Premium"""
import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime
import json
import base64
import logging
from PIL import Image
import io

from src.orchestrator import ClaimOrchestrator
from src.llm. client import LLMClient
from src.config import MODEL_NAME, OPENROUTER_MODEL, APP_NAME, APP_VERSION
from src.export.pdf_generator import generate_claim_pdf

logging.basicConfig(level=logging.INFO)
logger = logging. getLogger(__name__)

# === PAGE CONFIG ===
st. set_page_config(
    page_title=APP_NAME,
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# === SESSION STATE ===
if "messages" not in st. session_state: 
    st.session_state.messages = []
if "analysis_history" not in st. session_state: 
    st.session_state.analysis_history = []
if "current_result" not in st. session_state: 
    st.session_state.current_result = None

# === CSS CORPORATE GREEN ===
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800;900&display=swap');
    
    /* === KEYFRAME ANIMATIONS === */
    @keyframes fadeInUp {
        from {
            opacity: 0;
            transform: translateY(30px);
        }
        to {
            opacity: 1;
            transform: translateY(0);
        }
    }
    
    @keyframes fadeInScale {
        from {
            opacity: 0;
            transform: scale(0.95);
        }
        to {
            opacity: 1;
            transform: scale(1);
        }
    }
    
    @keyframes slideInRight {
        from {
            opacity: 0;
            transform: translateX(-20px);
        }
        to {
            opacity: 1;
            transform: translateX(0);
        }
    }
    
    @keyframes pulse {
        0%, 100% { opacity: 1; }
        50% { opacity: 0.7; }
    }
    
    @keyframes float {
        0%, 100% { transform: translateY(0px); }
        50% { transform: translateY(-8px); }
    }
    
    @keyframes shimmer {
        0% { background-position: -200% 0; }
        100% { background-position: 200% 0; }
    }
    
    @keyframes gradientShift {
        0% { background-position: 0% 50%; }
        50% { background-position: 100% 50%; }
        100% { background-position: 0% 50%; }
    }
    
    @keyframes glow {
        0%, 100% { box-shadow: 0 0 20px rgba(16, 185, 129, 0.3); }
        50% { box-shadow: 0 0 40px rgba(16, 185, 129, 0.5); }
    }
    
    @keyframes ripple {
        0% { transform: scale(0); opacity: 0.6; }
        100% { transform: scale(4); opacity: 0; }
    }
    
    @keyframes borderGlow {
        0%, 100% { border-color: rgba(16, 185, 129, 0.3); }
        50% { border-color: rgba(16, 185, 129, 0.6); }
    }
    
    @keyframes rotate3d {
        0% { transform: perspective(1000px) rotateY(0deg); }
        100% { transform: perspective(1000px) rotateY(360deg); }
    }
    
    @keyframes particleFloat {
        0%, 100% { 
            transform: translate(0, 0) rotate(0deg);
            opacity: 0.3;
        }
        25% {
            transform: translate(10px, -20px) rotate(90deg);
            opacity: 0.6;
        }
        50% {
            transform: translate(-5px, -40px) rotate(180deg);
            opacity: 0.3;
        }
        75% {
            transform: translate(-15px, -20px) rotate(270deg);
            opacity: 0.6;
        }
    }
    
    * {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
    }
    
    /* === MAIN APP BACKGROUND === */
    .stApp {
        background: linear-gradient(135deg, #f0fdf4 0%, #ecfdf5 25%, #d1fae5 50%, #ecfdf5 75%, #f0fdf4 100%);
        background-size: 400% 400%;
        animation: gradientShift 15s ease infinite;
    }
    
    .stApp::before {
        content: '';
        position: fixed;
        top: 0;
        left: 0;
        right: 0;
        bottom: 0;
        background: 
            radial-gradient(circle at 20% 80%, rgba(16, 185, 129, 0.08) 0%, transparent 50%),
            radial-gradient(circle at 80% 20%, rgba(5, 150, 105, 0.08) 0%, transparent 50%),
            radial-gradient(circle at 40% 40%, rgba(52, 211, 153, 0.05) 0%, transparent 40%);
        pointer-events: none;
        z-index: 0;
    }
    
    /* === HEADER - ULTRA PREMIUM === */
    .main-header {
        background: linear-gradient(135deg, #064e3b 0%, #047857 30%, #059669 60%, #10b981 100%);
        background-size: 200% 200%;
        animation: gradientShift 8s ease infinite;
        padding: 4.5rem 4rem;
        border-radius: 0 0 40px 40px;
        margin: -1rem -1rem 3rem -1rem;
        box-shadow: 
            0 20px 60px rgba(4, 120, 87, 0.4),
            0 10px 30px rgba(0, 0, 0, 0.15),
            inset 0 2px 0 rgba(255, 255, 255, 0.15),
            inset 0 -2px 0 rgba(0, 0, 0, 0.1);
        position: relative;
        overflow: hidden;
        transform-style: preserve-3d;
    }
    
    .main-header::before {
        content: '';
        position: absolute;
        top: -100%;
        right: -20%;
        width: 80%;
        height: 300%;
        background: radial-gradient(ellipse, rgba(255,255,255,0.15) 0%, transparent 60%);
        pointer-events: none;
        animation: float 6s ease-in-out infinite;
    }
    
    .main-header::after {
        content: '';
        position: absolute;
        bottom: 0;
        left: 0;
        right: 0;
        height: 4px;
        background: linear-gradient(90deg, 
            transparent, 
            rgba(255,255,255,0.8), 
            transparent);
        animation: shimmer 3s linear infinite;
        background-size: 200% 100%;
    }
    
    .main-header h1 {
        color: white;
        font-size: 2.8rem;
        font-weight: 900;
        margin: 0;
        text-shadow: 0 4px 8px rgba(0,0,0,0.2);
        letter-spacing: -0.02em;
        animation: fadeInUp 0.8s ease-out;
    }
    
    .main-header p {
        color: rgba(255,255,255,0.95);
        font-size: 1.15rem;
        margin: 1rem 0 0 0;
        font-weight: 400;
        text-shadow: 0 1px 2px rgba(0,0,0,0.1);
        animation: fadeInUp 0.8s ease-out 0.2s both;
        line-height: 1.6;
    }
    
    .version-tag {
        background: rgba(255,255,255,0.2);
        backdrop-filter: blur(20px);
        -webkit-backdrop-filter: blur(20px);
        color: white;
        padding: 0.6rem 1.5rem;
        border-radius: 30px;
        font-size: 0.9rem;
        font-weight: 700;
        border: 1px solid rgba(255,255,255,0.4);
        box-shadow: 0 8px 25px rgba(0,0,0,0.15);
        animation: fadeInScale 0.8s ease-out 0.4s both;
    }
    
    /* === STAT CARDS - PREMIUM === */
    .stat-card {
        background: rgba(255, 255, 255, 0.9);
        backdrop-filter: blur(20px);
        -webkit-backdrop-filter: blur(20px);
        border-radius: 20px;
        padding: 1.75rem;
        box-shadow: 
            0 4px 20px rgba(0,0,0,0.08),
            0 1px 3px rgba(0,0,0,0.05),
            inset 0 1px 0 rgba(255,255,255,0.8);
        border: 1px solid rgba(209, 250, 229, 0.6);
        transition: all 0.4s cubic-bezier(0.4, 0, 0.2, 1);
        animation: fadeInUp 0.6s ease-out both;
        position: relative;
        overflow: hidden;
    }
    
    .stat-card::before {
        content: '';
        position: absolute;
        top: 0;
        left: -100%;
        width: 100%;
        height: 100%;
        background: linear-gradient(90deg, transparent, rgba(255,255,255,0.4), transparent);
        transition: left 0.6s ease;
    }
    
    .stat-card:hover {
        transform: translateY(-8px) scale(1.02);
        box-shadow: 
            0 20px 40px rgba(4, 120, 87, 0.2),
            0 8px 16px rgba(0,0,0,0.1),
            inset 0 1px 0 rgba(255,255,255,0.9);
        border-color: #10b981;
    }
    
    .stat-card:hover::before {
        left: 100%;
    }
    
    .stat-icon {
        width: 56px;
        height: 56px;
        border-radius: 16px;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 1.6rem;
        margin-bottom: 1rem;
        transition: all 0.4s ease;
        position: relative;
    }
    
    .stat-card:hover .stat-icon {
        transform: scale(1.1) rotate(-5deg);
        animation: float 2s ease-in-out infinite;
    }
    
    .stat-icon.red { 
        background: linear-gradient(135deg, #fee2e2, #fecaca); 
        box-shadow: 0 4px 12px rgba(239, 68, 68, 0.2);
    }
    .stat-icon.green { 
        background: linear-gradient(135deg, #d1fae5, #a7f3d0); 
        box-shadow: 0 4px 12px rgba(16, 185, 129, 0.2);
    }
    .stat-icon.blue { 
        background: linear-gradient(135deg, #dbeafe, #bfdbfe); 
        box-shadow: 0 4px 12px rgba(59, 130, 246, 0.2);
    }
    .stat-icon.yellow { 
        background: linear-gradient(135deg, #fef3c7, #fde68a); 
        box-shadow: 0 4px 12px rgba(245, 158, 11, 0.2);
    }
    .stat-icon.money { 
        background: linear-gradient(135deg, #d1fae5, #a7f3d0);
        border: 2px solid #6ee7b7;
        box-shadow: 0 4px 12px rgba(16, 185, 129, 0.25);
    }
    
    .stat-label {
        color: #6b7280;
        font-size: 0.75rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.1em;
    }
    
    .stat-value {
        color: #111827;
        font-size: 2rem;
        font-weight: 900;
        margin-top: 0.25rem;
        background: linear-gradient(135deg, #064e3b, #059669);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
    }
    
    /* === CONTENT CARDS - GLASSMORPHISM === */
    .content-card {
        background: rgba(255, 255, 255, 0.85);
        backdrop-filter: blur(20px);
        -webkit-backdrop-filter: blur(20px);
        border-radius: 20px;
        padding: 1.75rem;
        box-shadow: 
            0 4px 24px rgba(0,0,0,0.06),
            0 1px 3px rgba(0,0,0,0.04),
            inset 0 1px 0 rgba(255,255,255,0.9);
        border: 1px solid rgba(229, 231, 235, 0.6);
        margin-bottom: 1.75rem;
        transition: all 0.4s cubic-bezier(0.4, 0, 0.2, 1);
        animation: fadeInUp 0.6s ease-out both;
        position: relative;
        overflow: hidden;
    }
    
    .content-card::before {
        content: '';
        position: absolute;
        top: 0;
        left: 0;
        right: 0;
        height: 3px;
        background: linear-gradient(90deg, #059669, #10b981, #34d399);
        opacity: 0;
        transition: opacity 0.3s ease;
    }
    
    .content-card:hover {
        transform: translateY(-4px);
        box-shadow: 
            0 12px 40px rgba(4, 120, 87, 0.12),
            0 4px 12px rgba(0,0,0,0.08);
        border-color: #a7f3d0;
    }
    
    .content-card:hover::before {
        opacity: 1;
    }
    
    .card-header {
        display: flex;
        align-items: center;
        gap: 1rem;
        margin-bottom: 1.5rem;
        padding-bottom: 1.25rem;
        border-bottom: 2px solid rgba(240, 253, 244, 0.8);
        position: relative;
    }
    
    .card-header::after {
        content: '';
        position: absolute;
        bottom: -2px;
        left: 0;
        width: 60px;
        height: 2px;
        background: linear-gradient(90deg, #059669, #10b981);
        border-radius: 1px;
    }
    
    .card-header h3 {
        margin: 0;
        font-size: 1.1rem;
        font-weight: 800;
        color: #111827;
        letter-spacing: -0.01em;
    }
    
    .card-icon {
        width: 42px;
        height: 42px;
        border-radius: 12px;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 1.2rem;
        background: linear-gradient(135deg, #d1fae5, #a7f3d0);
        box-shadow: 0 4px 12px rgba(16, 185, 129, 0.2);
        transition: all 0.3s ease;
    }
    
    .content-card:hover .card-icon {
        transform: rotate(-10deg) scale(1.1);
    }
    
    /* === BADGES - PREMIUM === */
    .badge {
        display: inline-flex;
        align-items: center;
        gap: 0.5rem;
        padding: 0.6rem 1.25rem;
        border-radius: 50px;
        font-weight: 800;
        font-size: 0.8rem;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        transition: all 0.3s ease;
        position: relative;
        overflow: hidden;
    }
    
    .badge::before {
        content: '';
        position: absolute;
        top: 0;
        left: -100%;
        width: 100%;
        height: 100%;
        background: linear-gradient(90deg, transparent, rgba(255,255,255,0.3), transparent);
        animation: shimmer 2s infinite;
        background-size: 200% 100%;
    }
    
    .badge-high {
        background: linear-gradient(135deg, #dc2626, #ef4444);
        color: white;
        box-shadow: 0 6px 20px rgba(220, 38, 38, 0.35);
        animation: pulse 2s ease-in-out infinite;
    }
    
    .badge-medium {
        background: linear-gradient(135deg, #f59e0b, #fbbf24);
        color: white;
        box-shadow: 0 6px 20px rgba(245, 158, 11, 0.35);
    }
    
    .badge-low {
        background: linear-gradient(135deg, #059669, #10b981);
        color: white;
        box-shadow: 0 6px 20px rgba(5, 150, 105, 0.35);
    }
    
    /* === INFO ROWS - ENHANCED === */
    .info-row {
        background: linear-gradient(135deg, #f9fafb, #f3f4f6);
        border-radius: 14px;
        padding: 1rem 1.25rem;
        margin-bottom: 0.75rem;
        border-left: 5px solid #10b981;
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        position: relative;
        overflow: hidden;
    }
    
    .info-row::before {
        content: '';
        position: absolute;
        left: 0;
        top: 0;
        bottom: 0;
        width: 0;
        background: linear-gradient(90deg, rgba(16, 185, 129, 0.1), transparent);
        transition: width 0.3s ease;
    }
    
    .info-row:hover {
        background: linear-gradient(135deg, #f0fdf4, #ecfdf5);
        transform: translateX(8px);
        box-shadow: 0 4px 12px rgba(16, 185, 129, 0.1);
    }
    
    .info-row:hover::before {
        width: 100%;
    }
    
    .info-row .label {
        color: #6b7280;
        font-size: 0.7rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.1em;
    }
    
    .info-row .value {
        color: #111827;
        font-size: 1rem;
        font-weight: 700;
        margin-top: 0.2rem;
    }
    
    /* === LIST ITEMS - ANIMATED === */
    .list-item {
        padding: 0.85rem 1.25rem;
        border-radius: 12px;
        margin-bottom: 0.5rem;
        font-size: 0.9rem;
        font-weight: 600;
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        position: relative;
        overflow: hidden;
    }
    
    .list-item::after {
        content: '→';
        position: absolute;
        right: 1rem;
        opacity: 0;
        transform: translateX(-10px);
        transition: all 0.3s ease;
        font-weight: 700;
    }
    
    .list-item:hover {
        transform: translateX(8px);
        padding-right: 2.5rem;
    }
    
    .list-item:hover::after {
        opacity: 1;
        transform: translateX(0);
    }
    
    .list-item.damage {
        background: linear-gradient(135deg, #fef2f2, #fee2e2);
        border-left: 5px solid #ef4444;
        color: #991b1b;
    }
    
    .list-item.damage:hover {
        background: linear-gradient(135deg, #fee2e2, #fecaca);
        box-shadow: 0 4px 12px rgba(239, 68, 68, 0.15);
    }
    
    .list-item.doc {
        background: linear-gradient(135deg, #f0fdf4, #dcfce7);
        border-left: 5px solid #10b981;
        color: #065f46;
    }
    
    .list-item.doc:hover {
        background: linear-gradient(135deg, #dcfce7, #bbf7d0);
        box-shadow: 0 4px 12px rgba(16, 185, 129, 0.15);
    }
    
    .list-item.action {
        background: linear-gradient(135deg, #eff6ff, #dbeafe);
        border-left: 5px solid #3b82f6;
        color: #1e40af;
    }
    
    .list-item.action:hover {
        background: linear-gradient(135deg, #dbeafe, #bfdbfe);
        box-shadow: 0 4px 12px rgba(59, 130, 246, 0.15);
    }
    
    /* === MESSAGE BOX - PREMIUM === */
    .message-box {
        background: linear-gradient(135deg, #f0fdf4, #ecfdf5);
        border-radius: 18px;
        padding: 1.75rem;
        border-left: 6px solid #059669;
        line-height: 1.8;
        font-size: 0.95rem;
        color: #374151;
        box-shadow: 0 4px 16px rgba(16, 185, 129, 0.1);
        position: relative;
        overflow: hidden;
    }
    
    .message-box::before {
        content: '"';
        position: absolute;
        top: -10px;
        left: 20px;
        font-size: 6rem;
        color: rgba(16, 185, 129, 0.1);
        font-family: Georgia, serif;
        line-height: 1;
    }
    
    /* === CHAT BUBBLES - MODERN === */
    .chat-bubble {
        padding: 1.25rem 1.5rem;
        border-radius: 18px;
        margin-bottom: 1rem;
        max-width: 85%;
        box-shadow: 0 2px 12px rgba(0,0,0,0.06);
        animation: fadeInUp 0.4s ease-out;
        transition: all 0.3s ease;
    }
    
    .chat-bubble:hover {
        transform: scale(1.01);
    }
    
    .chat-user {
        background: linear-gradient(135deg, #d1fae5 0%, #a7f3d0 100%);
        margin-left: auto;
        border-bottom-right-radius: 6px;
        border: 1px solid rgba(16, 185, 129, 0.2);
    }
    
    .chat-bot {
        background: rgba(255, 255, 255, 0.95);
        backdrop-filter: blur(10px);
        border: 1px solid #e5e7eb;
        border-bottom-left-radius: 6px;
    }
    
    /* === SIDEBAR - GLASSMORPHISM === */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #064e3b 0%, #047857 50%, #059669 100%) !important;
        box-shadow: 4px 0 30px rgba(4, 120, 87, 0.3) !important;
    }
    
    [data-testid="stSidebar"]::before {
        content: '';
        position: absolute;
        top: 0;
        left: 0;
        right: 0;
        bottom: 0;
        background: 
            radial-gradient(circle at 30% 20%, rgba(255,255,255,0.1) 0%, transparent 50%),
            radial-gradient(circle at 70% 80%, rgba(255,255,255,0.08) 0%, transparent 40%);
        pointer-events: none;
    }
    
    [data-testid="stSidebar"] * {
        color: white !important;
    }
    
    [data-testid="stSidebar"] .stSelectbox > div > div {
        background: rgba(255,255,255,0.15) !important;
        backdrop-filter: blur(10px) !important;
        border: 1px solid rgba(255,255,255,0.3) !important;
        border-radius: 12px !important;
        transition: all 0.3s ease !important;
    }
    
    [data-testid="stSidebar"] .stSelectbox > div > div:hover {
        background: rgba(255,255,255,0.2) !important;
        border-color: rgba(255,255,255,0.5) !important;
    }
    
    /* === BUTTONS - PREMIUM RIPPLE === */
    .stButton > button {
        position: relative;
        overflow: hidden;
        transition: all 0.4s cubic-bezier(0.4, 0, 0.2, 1) !important;
    }
    
    .stButton > button[kind="primary"] {
        background: linear-gradient(135deg, #059669 0%, #047857 50%, #064e3b 100%) !important;
        background-size: 200% 200% !important;
        border: none !important;
        border-radius: 14px !important;
        padding: 0.75rem 2rem !important;
        font-weight: 700 !important;
        font-size: 1rem !important;
        letter-spacing: 0.02em !important;
        box-shadow: 
            0 6px 20px rgba(5, 150, 105, 0.35),
            0 3px 8px rgba(0, 0, 0, 0.1),
            inset 0 1px 0 rgba(255,255,255,0.2) !important;
    }
    
    .stButton > button[kind="primary"]:hover {
        transform: translateY(-3px) scale(1.02) !important;
        background-position: 100% 50% !important;
        box-shadow: 
            0 12px 35px rgba(5, 150, 105, 0.45),
            0 6px 15px rgba(0, 0, 0, 0.15),
            inset 0 1px 0 rgba(255,255,255,0.3) !important;
    }
    
    .stButton > button[kind="primary"]:active {
        transform: translateY(-1px) scale(1.01) !important;
    }
    
    /* Secondary buttons */
    .stButton > button:not([kind="primary"]) {
        background: rgba(255, 255, 255, 0.9) !important;
        backdrop-filter: blur(10px) !important;
        border: 2px solid #d1fae5 !important;
        border-radius: 14px !important;
        color: #047857 !important;
        font-weight: 600 !important;
        box-shadow: 0 4px 12px rgba(0,0,0,0.05) !important;
    }
    
    .stButton > button:not([kind="primary"]):hover {
        background: #f0fdf4 !important;
        border-color: #10b981 !important;
        transform: translateY(-2px) !important;
        box-shadow: 0 8px 20px rgba(16, 185, 129, 0.15) !important;
    }
    
    /* === INPUTS - ENHANCED === */
    .stTextArea textarea {
        border-radius: 16px !important;
        border: 2px solid #e5e7eb !important;
        padding: 1.25rem !important;
        font-size: 1rem !important;
        background: rgba(255, 255, 255, 0.9) !important;
        backdrop-filter: blur(10px) !important;
        transition: all 0.3s ease !important;
        box-shadow: 0 2px 8px rgba(0,0,0,0.04) !important;
    }
    
    .stTextArea textarea:focus {
        border-color: #10b981 !important;
        box-shadow: 
            0 0 0 4px rgba(16, 185, 129, 0.1),
            0 4px 16px rgba(16, 185, 129, 0.1) !important;
        background: white !important;
    }
    
    /* === PROGRESS BAR - ANIMATED === */
    .stProgress > div > div {
        background: linear-gradient(90deg, #059669, #10b981, #34d399, #10b981, #059669) !important;
        background-size: 200% 100% !important;
        animation: shimmer 2s linear infinite !important;
        border-radius: 10px !important;
        box-shadow: 0 2px 8px rgba(16, 185, 129, 0.3) !important;
    }
    
    /* === TABS - ULTRA MODERN === */
    .stTabs [data-baseweb="tab-list"] {
        gap: 12px;
        background: rgba(255, 255, 255, 0.9);
        backdrop-filter: blur(20px);
        padding: 12px;
        border-radius: 20px;
        box-shadow: 
            0 4px 20px rgba(0,0,0,0.08),
            inset 0 1px 0 rgba(255,255,255,0.9);
        border: 1px solid rgba(229, 231, 235, 0.6);
    }
    
    .stTabs [data-baseweb="tab"] {
        border-radius: 14px;
        padding: 1rem 2rem;
        font-weight: 700;
        font-size: 1rem;
        color: #6b7280;
        background: transparent;
        border: none;
        transition: all 0.4s cubic-bezier(0.4, 0, 0.2, 1);
        position: relative;
        overflow: hidden;
    }
    
    .stTabs [data-baseweb="tab"]::before {
        content: '';
        position: absolute;
        bottom: 0;
        left: 50%;
        width: 0;
        height: 3px;
        background: linear-gradient(90deg, #059669, #10b981);
        transition: all 0.3s ease;
        transform: translateX(-50%);
        border-radius: 3px;
    }
    
    .stTabs [data-baseweb="tab"]:hover {
        background: rgba(240, 253, 244, 0.8);
        color: #047857;
        transform: translateY(-2px);
    }
    
    .stTabs [data-baseweb="tab"]:hover::before {
        width: 30px;
    }
    
    .stTabs [aria-selected="true"] {
        background: linear-gradient(135deg, #059669 0%, #047857 100%) !important;
        color: white !important;
        box-shadow: 
            0 8px 25px rgba(5, 150, 105, 0.35),
            inset 0 1px 0 rgba(255,255,255,0.2);
        transform: translateY(-2px);
    }
    
    .stTabs [aria-selected="true"]::before {
        display: none;
    }
    
    .stTabs [data-baseweb="tab-panel"] {
        padding-top: 2.5rem;
        animation: fadeInUp 0.5s ease-out;
    }
    
    /* === FILE UPLOADER - PREMIUM === */
    [data-testid="stFileUploader"] {
        border: 3px dashed #a7f3d0 !important;
        border-radius: 20px !important;
        padding: 2.5rem !important;
        background: linear-gradient(135deg, rgba(240, 253, 244, 0.8), rgba(236, 253, 245, 0.8)) !important;
        backdrop-filter: blur(10px) !important;
        transition: all 0.4s ease !important;
        position: relative;
        overflow: hidden;
    }
    
    [data-testid="stFileUploader"]::before {
        content: '';
        position: absolute;
        top: 50%;
        left: 50%;
        width: 100px;
        height: 100px;
        background: rgba(16, 185, 129, 0.1);
        border-radius: 50%;
        transform: translate(-50%, -50%);
        transition: all 0.4s ease;
    }
    
    [data-testid="stFileUploader"]:hover {
        border-color: #10b981 !important;
        background: linear-gradient(135deg, rgba(220, 252, 231, 0.9), rgba(209, 250, 229, 0.9)) !important;
        transform: scale(1.01);
        box-shadow: 0 8px 30px rgba(16, 185, 129, 0.15) !important;
    }
    
    [data-testid="stFileUploader"]:hover::before {
        width: 200px;
        height: 200px;
        opacity: 0.5;
    }
    
    /* === METRICS - ENHANCED === */
    [data-testid="stMetricValue"] {
        font-weight: 900 !important;
        background: linear-gradient(135deg, #064e3b, #059669);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
    }
    
    /* === EXPANDER - MODERN === */
    .streamlit-expanderHeader {
        background: rgba(255, 255, 255, 0.9) !important;
        backdrop-filter: blur(10px) !important;
        border-radius: 14px !important;
        border: 1px solid #e5e7eb !important;
        font-weight: 700 !important;
        transition: all 0.3s ease !important;
    }
    
    .streamlit-expanderHeader:hover {
        background: #f0fdf4 !important;
        border-color: #10b981 !important;
        transform: translateX(4px);
    }
    
    /* === ALERTS - PREMIUM === */
    .stAlert {
        border-radius: 16px !important;
        border: none !important;
        box-shadow: 0 4px 16px rgba(0,0,0,0.08) !important;
        animation: fadeInUp 0.4s ease-out;
    }
    
    /* === SCROLLBAR - CUSTOM === */
    ::-webkit-scrollbar {
        width: 10px;
        height: 10px;
    }
    
    ::-webkit-scrollbar-track {
        background: #f0fdf4;
        border-radius: 10px;
    }
    
    ::-webkit-scrollbar-thumb {
        background: linear-gradient(180deg, #10b981, #059669);
        border-radius: 10px;
        border: 2px solid #f0fdf4;
    }
    
    ::-webkit-scrollbar-thumb:hover {
        background: linear-gradient(180deg, #059669, #047857);
    }
    
    /* === SELECTION === */
    ::selection {
        background: rgba(16, 185, 129, 0.3);
        color: #064e3b;
    }
    
    /* === ANIMATION DELAYS FOR STAGGERED EFFECT === */
    .stat-card:nth-child(1) { animation-delay: 0.1s; }
    .stat-card:nth-child(2) { animation-delay: 0.2s; }
    .stat-card:nth-child(3) { animation-delay: 0.3s; }
    .stat-card:nth-child(4) { animation-delay: 0.4s; }
    .stat-card:nth-child(5) { animation-delay: 0.5s; }
    
    .content-card:nth-child(1) { animation-delay: 0.15s; }
    .content-card:nth-child(2) { animation-delay: 0.25s; }
    .content-card:nth-child(3) { animation-delay: 0.35s; }
    
    .list-item:nth-child(1) { animation: slideInRight 0.4s ease-out 0.1s both; }
    .list-item:nth-child(2) { animation: slideInRight 0.4s ease-out 0.15s both; }
    .list-item:nth-child(3) { animation: slideInRight 0.4s ease-out 0.2s both; }
    .list-item:nth-child(4) { animation: slideInRight 0.4s ease-out 0.25s both; }
    .list-item:nth-child(5) { animation: slideInRight 0.4s ease-out 0.3s both; }
    .list-item:nth-child(6) { animation: slideInRight 0.4s ease-out 0.35s both; }
    
</style>
""", unsafe_allow_html=True)


# === HELPER FUNCTIONS ===
def get_logo_base64(path):
    try:
        with open(path, "rb") as f:
            return base64.b64encode(f.read()).decode()
    except: 
        return None


# === SIDEBAR ===
# === SIDEBAR ===
def get_logo_base64(path):
    try:
        with open(path, "rb") as f:
            return base64.b64encode(f.read()).decode()
    except: 
        return None

with st.sidebar:
    logo_b64 = get_logo_base64("assets/LOGO ASS 2.png")
    
    # Logo Section with enhanced styling
    if logo_b64:
        st.markdown(f"""
        <div style="text-align: center; padding: 1.5rem 0;">
            <img src="data:image/png;base64,{logo_b64}" style="width: 100%; max-width: 280px; height: auto;">
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown("""
        <div style="text-align: center; padding: 1.5rem 0;">
            <div style="font-size: 2.5rem; margin-bottom: 0.5rem;">🛡️</div>
            <h2 style="margin: 0; font-size: 1.25rem; font-weight: 700;">Smart Claims</h2>
            <p style="opacity: 0.8; font-size: 0.85rem; margin-top: 0.25rem;">Copilot</p>
        </div>
        """, unsafe_allow_html=True)
    
    # Divider with gradient
    st.markdown("""
    <div style="height: 2px; background: linear-gradient(90deg, transparent, rgba(255,255,255,0.3), transparent); margin: 0.5rem 0 1.5rem 0;"></div>
    """, unsafe_allow_html=True)
    
    # Configuration Section
    st.markdown("""
    <div style="margin-bottom: 1rem;">
        <div style="display: flex; align-items: center; gap: 0.5rem; margin-bottom: 1rem;">
            <span style="font-size: 1.25rem;">⚙️</span>
            <span style="font-weight: 700; font-size: 1rem; letter-spacing: 0.02em;">Configuration</span>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    # Product Type Card - Enhanced
    product_line = "auto"
    st.markdown("""
    <div style="background: linear-gradient(135deg, rgba(255,255,255,0.2), rgba(255,255,255,0.1)); padding: 1.25rem; border-radius: 16px; margin-bottom: 1.25rem; border: 1px solid rgba(255,255,255,0.2); backdrop-filter: blur(10px);">
        <div style="display: flex; align-items: center; gap: 1rem;">
            <div style="width: 48px; height: 48px; background: linear-gradient(135deg, #fef3c7, #fde68a); border-radius: 12px; display: flex; align-items: center; justify-content: center; font-size: 1.5rem;">🚗</div>
            <div>
                <div style="font-weight: 700; font-size: 1.1rem; margin-bottom: 0.25rem;">Automobile</div>
                <div style="opacity: 0.75; font-size: 0.8rem;">Sinistres véhicules</div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    # Model Selection - Without parentheses
    st.markdown("""
    <div style="margin-bottom: 0.5rem;">
        <span style="font-size: 0.85rem; opacity: 0.9;">🤖 Modèle IA</span>
    </div>
    """, unsafe_allow_html=True)
    
    llm_provider = st.selectbox(
        "Modèle IA",
        ["groq", "openrouter"],
        format_func=lambda x: "⚡ Groq" if x == "groq" else "🧠 Claude",
        label_visibility="collapsed"
    )
    
    # Divider
    st.markdown("""
    <div style="height: 1px; background: linear-gradient(90deg, transparent, rgba(255,255,255,0.2), transparent); margin: 1.5rem 0;"></div>
    """, unsafe_allow_html=True)
    
    # Session Stats Section - Enhanced
    st.markdown("""
    <div style="margin-bottom: 1rem;">
        <div style="display: flex; align-items: center; gap: 0.5rem; margin-bottom: 1rem;">
            <span style="font-size: 1.25rem;">📊</span>
            <span style="font-weight: 700; font-size: 1rem; letter-spacing: 0.02em;">Session</span>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    # Stats Cards Row
    st.markdown(f"""
    <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 0.75rem; margin-bottom: 1rem;">
        <div style="background: linear-gradient(135deg, rgba(16,185,129,0.3), rgba(16,185,129,0.15)); padding: 1rem; border-radius: 12px; text-align: center; border: 1px solid rgba(16,185,129,0.3);">
            <div style="font-size: 1.75rem; font-weight: 800;">{len(st.session_state.analysis_history)}</div>
            <div style="font-size: 0.75rem; opacity: 0.85;">Analyses</div>
        </div>
        <div style="background: linear-gradient(135deg, rgba(59,130,246,0.3), rgba(59,130,246,0.15)); padding: 1rem; border-radius: 12px; text-align: center; border: 1px solid rgba(59,130,246,0.3);">
            <div style="font-size: 1.75rem; font-weight: 800;">{len(st.session_state.messages)}</div>
            <div style="font-size: 0.75rem; opacity: 0.85;">Messages</div>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    # History Section - Enhanced
    if st.session_state.analysis_history:
        st.markdown("""
        <div style="height: 1px; background: linear-gradient(90deg, transparent, rgba(255,255,255,0.2), transparent); margin: 1rem 0;"></div>
        <div style="display: flex; align-items: center; gap: 0.5rem; margin-bottom: 0.75rem;">
            <span style="font-size: 1rem;">📜</span>
            <span style="font-weight: 600; font-size: 0.9rem;">Historique récent</span>
        </div>
        """, unsafe_allow_html=True)
        
        for i, h in enumerate(st.session_state.analysis_history[-3:]):
            st.markdown(f"""
            <div style="background: linear-gradient(135deg, rgba(255,255,255,0.12), rgba(255,255,255,0.06)); padding: 0.75rem 1rem; border-radius: 10px; margin-bottom: 0.5rem; border-left: 3px solid rgba(16,185,129,0.6); transition: all 0.3s ease;">
                <div style="font-size: 0.7rem; opacity: 0.65; margin-bottom: 0.25rem;">🕐 {h['time']}</div>
                <div style="font-size: 0.85rem; font-weight: 500;">{h['category'][:30]}...</div>
            </div>
            """, unsafe_allow_html=True)

# === HEADER ===
st.markdown(f"""
<div class="main-header">
    <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 2rem;">
        <div>
            <h1 style="font-size: 2. 5rem; font-weight: 800; margin-bottom: 0.5rem;">{APP_NAME}</h1>
            <p style="font-size:  1. 1rem; opacity: 0.9;">Assistant IA pour les sinistres, rapide, intelligent et sans données personnelles.
Transformez un simple récit client en un dossier structuré, priorisé et prêt à être traité en toute confidentialité.</p>
        </div>
    </div>
</div>
""", unsafe_allow_html=True)

# === MAIN TABS ===
tab1, tab2, tab3, tab4 = st.tabs([
    "📝 Nouvelle Analyse ",
    "💬 Chat IA ", 
    "📊 Dashboard ",
    "📁 Documents "
])


# === TAB 1: NOUVELLE ANALYSE ===
with tab1:
    col_form, col_info = st.columns([2, 1])
    
    with col_form:
        st. markdown("""
        <div class="content-card">
            <div class="card-header">
                <div class="card-icon">📝</div>
                <h3>Déclaration de Sinistre</h3>
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        example = """Je soussigné Sami Trabelsi, né le 5 juin 2003, titulaire de la CIN n° 87654321, domicilié au 45, rue de la Liberté, La Marsa, Tunis, téléphone +216 98 765 432, email sami.trabelsi@email.com, assuré auprès de votre compagnie sous le numéro de contrat AUTO/456321, déclare par la présente un sinistre automobile.

Le sinistre est survenu le 20 décembre 2025 à 17h15, au rond-point de l'Aéroport de Tunis-Carthage, Tunis.

Alors que je circulais normalement au volant de mon véhicule Renault Clio, immatriculé 456 TU 789, un autre véhicule m'a heurté sur le côté droit lors d'un dépassement.

Les dommages constatés sont matériels : portière droite et rétroviseur endommagés. Heureusement, aucune blessure corporelle n'est à signaler."""
        
        user_text = st.text_area(
            "Description",
            value=example,
            height=180,
            placeholder="Décrivez votre sinistre automobile en détail...",
            label_visibility="collapsed"
        )
        
        col_btn1, col_btn2, col_btn3 = st.columns([1, 1, 2])
        with col_btn1:
            analyze_btn = st. button("🚀 Analyser", type="primary", use_container_width=True)
        with col_btn2:
            if st.button("🗑️ Effacer", use_container_width=True):
                st.session_state. current_result = None
                st.rerun()
    
    with col_info:
        st.markdown("""
        <div class="content-card">
            <div class="card-header">
                <div class="card-icon">💡</div>
                <h3>Conseils</h3>
            </div>
            <div style="font-size: 0.9rem; color: #6b7280; line-height: 1.8;">
                ✓ Indiquez la date et l'heure<br>
                ✓ Décrivez les dommages<br>
                ✓ Mentionnez les actions prises<br>
                ✓ Précisez le lieu exact
            </div>
        </div>
        """, unsafe_allow_html=True)
        st.markdown("""
        <div class="content-card">
            <div class="card-header">
                <div class="card-icon" style="background: linear-gradient(135deg, #dbeafe, #bfdbfe);">🚗</div>
                <h3>Types de Sinistres Auto</h3>
            </div>
            <div style="font-size: 0.85rem; color: #6b7280; line-height: 1.9;">
                🔹 Accident de circulation<br>
                🔹 Vol ou tentative de vol<br>
                🔹 Bris de glace<br>
                🔹 Vandalisme<br>
                🔹 Catastrophe naturelle
            </div>
        </div>
        """, unsafe_allow_html=True)

    # === PROCESS ===
    if analyze_btn and user_text. strip():
        try:
            progress = st.progress(0)
            status = st.empty()
            
            steps = [
                (15, "🔒 Protection des données... "),
                (35, "🔍 Extraction des informations..."),
                (55, "🚨 Analyse de triage..."),
                (75, "📋 Génération checklist..."),
                (90, "📊 Évaluation qualité..."),
            ]
            
            for pct, msg in steps:
                progress.progress(pct)
                status.info(msg)
                
            model = OPENROUTER_MODEL if llm_provider == "openrouter" else MODEL_NAME
            llm = LLMClient(provider=llm_provider, model=model)
            orchestrator = ClaimOrchestrator(llm)
            result = orchestrator.process_claim(user_text, product_line)

            progress.progress(100)
            status.success("✅ Analyse terminée!")
            
            st.session_state. current_result = result
            st.session_state.analysis_history.append({
                "time": datetime.now().strftime("%H:%M"),
                "category":  result.claim_draft.incident_category,
                "urgency": result.triage. urgency
            })
            
            import time
            time.sleep(1)
            progress.empty()
            status.empty()
            
        except Exception as e: 
            logger.error(str(e), exc_info=True)
            st.error(f"❌ Erreur:  {str(e)}")

    # === RESULTS ===
    if st.session_state.current_result:
        result = st.session_state.current_result
        claim = result.claim_draft
        triage = result.triage
        
        st.markdown("---")
        st.markdown("### 📊 Résultats de l'Analyse")
        
        # Metrics Row
        m1, m2, m3, m4 = st.columns(4)
        
        with m1:
            emoji = {"high": "🔴", "medium":  "🟡", "low": "🟢"}.get(triage.urgency, "⚪")
            st.markdown(f"""
            <div class="stat-card">
                <div class="stat-icon red">{emoji}</div>
                <div class="stat-label">Urgence</div>
                <div class="stat-value">{triage.urgency. upper()}</div>
            </div>
            """, unsafe_allow_html=True)
        
        with m2:
            st.markdown(f"""
            <div class="stat-card">
                <div class="stat-icon green">📊</div>
                <div class="stat-label">Priorité</div>
                <div class="stat-value">P{triage.priority}</div>
            </div>
            """, unsafe_allow_html=True)
        
        with m3:
            score = result.quality_report.quality_score
            st.markdown(f"""
            <div class="stat-card">
                <div class="stat-icon blue">📈</div>
                <div class="stat-label">Qualité</div>
                <div class="stat-value">{score}%</div>
            </div>
            """, unsafe_allow_html=True)
        
        with m4:
            st.markdown(f"""
            <div class="stat-card">
                <div class="stat-icon yellow">🔒</div>
                <div class="stat-label">PII Détectées</div>
                <div class="stat-value">{result.privacy_report.pii_detected_count}</div>
            </div>
            """, unsafe_allow_html=True)
        
        st.markdown("<br>", unsafe_allow_html=True)
        
        # Two Columns Content
        col_left, col_right = st.columns(2)
        
        with col_left:
            # Extracted Info
            st.markdown("""
            <div class="content-card">
                <div class="card-header">
                    <div class="card-icon">📋</div>
                    <h3>Informations Extraites</h3>
                </div>
            """, unsafe_allow_html=True)
            
            st.markdown(f"""
                <div class="info-row">
                    <div class="label">Catégorie</div>
                    <div class="value">{claim.incident_category}</div>
                </div>
                <div class="info-row">
                    <div class="label">Date</div>
                    <div class="value">{claim. incident_date or "Non précisée"}</div>
                </div>
                <div class="info-row">
                    <div class="label">Lieu</div>
                    <div class="value">{claim. incident_location_context or "Non précisé"}</div>
                </div>
                <div class="info-row">
                    <div class="label">Cause suspectée</div>
                    <div class="value">{claim.suspected_cause or "Non précisée"}</div>
                </div>
            </div>
            """, unsafe_allow_html=True)
            
            # Damages
            if claim.damages:
                st.markdown("""
                <div class="content-card">
                    <div class="card-header">
                        <div class="card-icon" style="background: linear-gradient(135deg, #fee2e2, #fecaca);">💥</div>
                        <h3>Dommages Constatés</h3>
                    </div>
                """, unsafe_allow_html=True)
                
                for d in claim.damages:
                    st. markdown(f'<div class="list-item damage">• {d}</div>', unsafe_allow_html=True)
                
                st.markdown("</div>", unsafe_allow_html=True)
        
        with col_right:
            # Triage
            st. markdown("""
            <div class="content-card">
                <div class="card-header">
                    <div class="card-icon" style="background: linear-gradient(135deg, #fee2e2, #fecaca);">🚨</div>
                    <h3>Analyse de Triage</h3>
                </div>
            """, unsafe_allow_html=True)
            
            badge_class = f"badge-{triage.urgency}"
            emoji = {"high": "🔴", "medium": "🟡", "low":  "🟢"}.get(triage.urgency, "⚪")
            st.markdown(f"""
                <span class="badge {badge_class}">{emoji} {triage.urgency.upper()}</span>
                <div style="margin-top: 1rem;">
                    <p><strong>Sévérité:</strong> {triage. severity. upper()}</p>
                    <p><strong>Priorité:</strong> P{triage.priority}</p>
                </div>
            </div>
            """, unsafe_allow_html=True)
            
            # Documents
            st.markdown("""
            <div class="content-card">
                <div class="card-header">
                    <div class="card-icon">📄</div>
                    <h3>Documents Requis</h3>
                </div>
            """, unsafe_allow_html=True)
            
            for doc in result.checklist.required_documents[: 5]:
                st. markdown(f'<div class="list-item doc">📎 {doc}</div>', unsafe_allow_html=True)
            
            st. markdown("</div>", unsafe_allow_html=True)
        
        # Actions
        st.markdown("""
        <div class="content-card">
            <div class="card-header">
                <div class="card-icon" style="background:  linear-gradient(135deg, #dbeafe, #bfdbfe);">⚡</div>
                <h3>Actions Immédiates</h3>
            </div>
        """, unsafe_allow_html=True)
        
        action_cols = st.columns(3)
        for i, action in enumerate(result.checklist.immediate_actions[: 6]):
            with action_cols[i % 3]:
                st.markdown(f'<div class="list-item action">✓ {action}</div>', unsafe_allow_html=True)
        
        st. markdown("</div>", unsafe_allow_html=True)
        
        # Customer Message
        st.markdown("""
        <div class="content-card">
            <div class="card-header">
                <div class="card-icon" style="background: linear-gradient(135deg, #e0e7ff, #c7d2fe);">💬</div>
                <h3>Message Client</h3>
            </div>
        """, unsafe_allow_html=True)
        
        st. markdown(f'<div class="message-box">{result.customer_message}</div>', unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)
        
        # Pricing - Estimation actuarielle avec fourchette
        if result.pricing:
            st.markdown("<br>", unsafe_allow_html=True)
            st.markdown("---")
            st.markdown("### 💰 Estimation Actuarielle d'Indemnisation")
            
            pricing = result.pricing
            
            # Métriques principales avec fourchette actuarielle
            pricing_cols = st.columns(4)
            
            with pricing_cols[0]:
                st.markdown(f"""
                <div class="content-card" style="text-align: center; padding: 1.5rem;">
                    <div style="font-size: 2rem; font-weight: 700; color: #059669; margin-bottom: 0.5rem;">
                        {pricing.estimated_amount:,.0f} DT
                    </div>
                    <div style="color: #6b7280; font-size: 0.9rem;">Montant estimé</div>
                </div>
                """, unsafe_allow_html=True)
            
            with pricing_cols[1]:
                st.markdown(f"""
                <div class="content-card" style="text-align: center; padding: 1.5rem;">
                    <div style="font-size: 1.5rem; font-weight: 600; color: #dc2626; margin-bottom: 0.5rem;">
                        {pricing.min_amount:,.0f} DT
                    </div>
                    <div style="color: #6b7280; font-size: 0.9rem;">Minimum</div>
                </div>
                """, unsafe_allow_html=True)
            
            with pricing_cols[2]:
                st.markdown(f"""
                <div class="content-card" style="text-align: center; padding: 1.5rem;">
                    <div style="font-size: 1.5rem; font-weight: 600; color: #2563eb; margin-bottom: 0.5rem;">
                        {pricing.max_amount:,.0f} DT
                    </div>
                    <div style="color: #6b7280; font-size: 0.9rem;">Maximum</div>
                </div>
                """, unsafe_allow_html=True)
            
            with pricing_cols[3]:
                confidence_emoji = {"faible": "🟡", "moyen": "🟠", "élevé": "🟢"}.get(pricing.confidence_level, "⚪")
                st.markdown(f"""
                <div class="content-card" style="text-align: center; padding: 1.5rem;">
                    <div style="font-size: 1.5rem; margin-bottom: 0.5rem;">
                        {confidence_emoji}
                    </div>
                    <div style="color: #6b7280; font-size: 0.9rem;">Confiance: {pricing.confidence_level.capitalize()}</div>
                </div>
                """, unsafe_allow_html=True)
            
            # Barre de fourchette actuarielle
            st.markdown("<br>", unsafe_allow_html=True)
            range_width = pricing.max_amount - pricing.min_amount
            estimated_position = ((pricing.estimated_amount - pricing.min_amount) / range_width * 100) if range_width > 0 else 50
            
            st.markdown(f"""
            <div class="content-card">
                <div class="card-header">
                    <div class="card-icon" style="background: linear-gradient(135deg, #fef3c7, #fde68a);">📊</div>
                    <h3>Fourchette Actuarielle</h3>
                </div>
                <div style="padding: 1.5rem;">
                    <div style="position: relative; height: 60px; background: #f3f4f6; border-radius: 8px; margin: 1rem 0;">
                        <div style="position: absolute; left: 0; top: 0; height: 100%; width: 100%; background: linear-gradient(to right, #fee2e2, #fef3c7, #dbeafe); border-radius: 8px;"></div>
                        <div style="position: absolute; left: {estimated_position}%; top: 50%; transform: translate(-50%, -50%); width: 4px; height: 80%; background: #059669; border-radius: 2px; box-shadow: 0 2px 4px rgba(0,0,0,0.2);"></div>
                        <div style="position: absolute; left: 0; bottom: -25px; font-size: 0.85rem; color: #6b7280; font-weight: 600;">{pricing.min_amount:,.0f} DT</div>
                        <div style="position: absolute; left: {estimated_position}%; bottom: -25px; transform: translateX(-50%); font-size: 0.9rem; color: #059669; font-weight: 700;">{pricing.estimated_amount:,.0f} DT</div>
                        <div style="position: absolute; right: 0; bottom: -25px; font-size: 0.85rem; color: #6b7280; font-weight: 600;">{pricing.max_amount:,.0f} DT</div>
                    </div>
                    <p style="text-align: center; color: #6b7280; font-size: 0.9rem; margin-top: 1rem;">
                        Estimation basée sur les variables explicatives du sinistre (en dinars tunisiens)
                    </p>
                </div>
            </div>
            """, unsafe_allow_html=True)
            
            # Breakdown détaillé par poste de coût (assurance auto)
            breakdown = pricing.amount_breakdown
            if breakdown:
                st.markdown("<br>", unsafe_allow_html=True)
                st.markdown("""
                <div class="content-card">
                    <div class="card-header">
                        <div class="card-icon" style="background: linear-gradient(135deg, #dbeafe, #bfdbfe);">💸</div>
                        <h3>Décomposition Actuarielle par Poste de Coût</h3>
                    </div>
                """, unsafe_allow_html=True)
                
                # Variables explicatives pour assurance auto
                breakdown_items = []
                if "carrosserie" in breakdown:
                    breakdown_items.append(("🚗 Carrosserie", breakdown.get("carrosserie", 0), "#fee2e2"))
                if "mecanique" in breakdown:
                    breakdown_items.append(("⚙️ Mécanique", breakdown.get("mecanique", 0), "#dbeafe"))
                if "electronique" in breakdown:
                    breakdown_items.append(("🔌 Électronique", breakdown.get("electronique", 0), "#e0e7ff"))
                if "interieur" in breakdown:
                    breakdown_items.append(("🪑 Intérieur", breakdown.get("interieur", 0), "#f3e8ff"))
                if "main_oeuvre" in breakdown:
                    breakdown_items.append(("🔧 Main d'œuvre", breakdown.get("main_oeuvre", 0), "#fef3c7"))
                if "franchise" in breakdown:
                    breakdown_items.append(("📋 Franchise", breakdown.get("franchise", 0), "#fee2e2"))
                if "location_vehicule" in breakdown and breakdown.get("location_vehicule", 0) > 0:
                    breakdown_items.append(("🚙 Location véhicule", breakdown.get("location_vehicule", 0), "#d1fae5"))
                if "autres" in breakdown:
                    breakdown_items.append(("📦 Autres", breakdown.get("autres", 0), "#f3f4f6"))
                
                # Fallback pour ancien format
                if not breakdown_items:
                    if "materiel" in breakdown:
                        breakdown_items.append(("📦 Matériel", breakdown.get("materiel", 0), "#dbeafe"))
                    if "main_oeuvre" in breakdown:
                        breakdown_items.append(("🔧 Main d'œuvre", breakdown.get("main_oeuvre", 0), "#fef3c7"))
                    if "franchise" in breakdown:
                        breakdown_items.append(("📋 Franchise", breakdown.get("franchise", 0), "#fee2e2"))
                    if "autres" in breakdown:
                        breakdown_items.append(("📦 Autres", breakdown.get("autres", 0), "#f3f4f6"))
                
                # Afficher le breakdown
                breakdown_cols = st.columns(min(3, len(breakdown_items)))
                for i, (label, amount, color) in enumerate(breakdown_items):
                    with breakdown_cols[i % 3]:
                        percentage = (amount / pricing.estimated_amount * 100) if pricing.estimated_amount > 0 else 0
                        st.markdown(f"""
                        <div style="padding: 1rem; background: {color}; border-radius: 8px; margin-bottom: 1rem; border-left: 4px solid #374151;">
                            <div style="font-weight: 600; color: #1f2937; margin-bottom: 0.5rem;">{label}</div>
                            <div style="font-size: 1.2rem; font-weight: 700; color: #059669; margin-bottom: 0.25rem;">{amount:,.0f} DT</div>
                            <div style="font-size: 0.85rem; color: #6b7280;">{percentage:.1f}% du total</div>
                        </div>
                        """, unsafe_allow_html=True)
                
                st.markdown("</div>", unsafe_allow_html=True)
            
            # Variables explicatives utilisées
            raw_extraction = claim.raw_extraction or {}
            if raw_extraction.get("is_auto_claim") or claim.incident_category.lower() in ["accident", "collision", "auto"]:
                st.markdown("<br>", unsafe_allow_html=True)
                st.markdown("""
                <div class="content-card">
                    <div class="card-header">
                        <div class="card-icon" style="background: linear-gradient(135deg, #e0e7ff, #c7d2fe);">📐</div>
                        <h3>Variables Explicatives Utilisées (Métier Actuaire)</h3>
                    </div>
                """, unsafe_allow_html=True)
                
                # Extraire les variables explicatives
                vehicle_info = raw_extraction.get("vehicle_info", {})
                accident_details = raw_extraction.get("accident_details", {})
                immediate_needs = raw_extraction.get("immediate_needs", {})
                
                var_cols = st.columns(2)
                
                with var_cols[0]:
                    st.markdown("**🚗 Informations Véhicule:**")
                    if vehicle_info:
                        if vehicle_info.get("brand"):
                            st.markdown(f"- Marque: {vehicle_info.get('brand')}")
                        if vehicle_info.get("model"):
                            st.markdown(f"- Modèle: {vehicle_info.get('model')}")
                        if vehicle_info.get("year"):
                            st.markdown(f"- Année: {vehicle_info.get('year')}")
                        if vehicle_info.get("type"):
                            st.markdown(f"- Type: {vehicle_info.get('type')}")
                    else:
                        st.markdown("- *Non spécifié*")
                    
                    st.markdown("<br>", unsafe_allow_html=True)
                    st.markdown("**💥 Types de Dommages:**")
                    damage_types_detected = []
                    damages_text = " ".join([str(d) for d in claim.damages]).lower()
                    if any(w in damages_text for w in ["carrosserie", "tôlerie", "peinture"]):
                        damage_types_detected.append("Carrosserie")
                    if any(w in damages_text for w in ["moteur", "mécanique", "transmission"]):
                        damage_types_detected.append("Mécanique")
                    if any(w in damages_text for w in ["électronique", "calculateur", "capteur"]):
                        damage_types_detected.append("Électronique")
                    if any(w in damages_text for w in ["pare-brise", "vitre", "glace"]):
                        damage_types_detected.append("Pare-brise")
                    if any(w in damages_text for w in ["intérieur", "siège"]):
                        damage_types_detected.append("Intérieur")
                    
                    if damage_types_detected:
                        for dt in damage_types_detected:
                            st.markdown(f"- {dt}")
                    else:
                        st.markdown("- *À déterminer*")
                
                with var_cols[1]:
                    st.markdown("**🌦️ Circonstances de l'Accident:**")
                    if accident_details:
                        if accident_details.get("weather"):
                            st.markdown(f"- Météo: {accident_details.get('weather')}")
                        if accident_details.get("road_conditions"):
                            st.markdown(f"- Route: {accident_details.get('road_conditions')}")
                        if accident_details.get("visibility"):
                            st.markdown(f"- Visibilité: {accident_details.get('visibility')}")
                        if accident_details.get("responsibility"):
                            st.markdown(f"- Responsabilité: {accident_details.get('responsibility')}")
                    else:
                        st.markdown("- *Non spécifié*")
                    
                    st.markdown("<br>", unsafe_allow_html=True)
                    st.markdown("**⚡ Urgence & Sévérité:**")
                    st.markdown(f"- Urgence: {triage.urgency.upper()}")
                    st.markdown(f"- Sévérité: {triage.severity.upper()}")
                    st.markdown(f"- Priorité: P{triage.priority}")
                
                st.markdown("</div>", unsafe_allow_html=True)
            
            # Raisonnement actuariel
            if pricing.reasoning:
                st.markdown("<br>", unsafe_allow_html=True)
                st.markdown("""
                <div class="content-card">
                    <div class="card-header">
                        <div class="card-icon" style="background: linear-gradient(135deg, #dbeafe, #bfdbfe);">📊</div>
                        <h3>Justification Actuarielle</h3>
                    </div>
                """, unsafe_allow_html=True)
                
                st.markdown(f"""
                <div style="padding: 1rem; background: #f9fafb; border-radius: 8px; margin: 1rem 0;">
                    <p style="margin: 0; color: #374151; line-height: 1.6;">{pricing.reasoning}</p>
                </div>
                """, unsafe_allow_html=True)
                
                # Méthodes d'estimation
                if pricing.base_estimate and pricing.llm_estimate:
                    st.markdown(f"""
                    <div style="padding: 1rem; background: #eff6ff; border-radius: 8px; margin-top: 1rem;">
                        <p style="margin: 0 0 0.5rem 0; font-weight: 600; color: #1e40af;">Méthodes d'estimation combinées:</p>
                        <ul style="margin: 0; padding-left: 1.5rem; color: #374151;">
                            <li>Estimation règles métier (actuaire): <strong>{pricing.base_estimate:,.0f} DT</strong></li>
                            <li>Estimation IA (analyse contextuelle): <strong>{pricing.llm_estimate:,.0f} DT</strong></li>
                            <li>Estimation finale (moyenne pondérée 70% IA / 30% règles): <strong>{pricing.estimated_amount:,.0f} DT</strong></li>
                        </ul>
                    </div>
                    """, unsafe_allow_html=True)
                
                st.markdown("</div>", unsafe_allow_html=True)
            
            # Facteurs de risque et recommandations
            if pricing.risk_factors or pricing.recommendations:
                st.markdown("<br>", unsafe_allow_html=True)
                risk_rec_cols = st.columns(2)
                
                with risk_rec_cols[0]:
                    if pricing.risk_factors:
                        st.markdown("""
                        <div class="content-card">
                            <div class="card-header">
                                <div class="card-icon" style="background: linear-gradient(135deg, #fee2e2, #fecaca);">⚠️</div>
                                <h3>Facteurs de Risque</h3>
                            </div>
                        """, unsafe_allow_html=True)
                        
                        for factor in pricing.risk_factors:
                            st.markdown(f'<div class="list-item damage">• {factor}</div>', unsafe_allow_html=True)
                        
                        st.markdown("</div>", unsafe_allow_html=True)
                
                with risk_rec_cols[1]:
                    if pricing.recommendations:
                        st.markdown("""
                        <div class="content-card">
                            <div class="card-header">
                                <div class="card-icon" style="background: linear-gradient(135deg, #d1fae5, #a7f3d0);">💡</div>
                                <h3>Recommandations Actuarielles</h3>
                            </div>
                        """, unsafe_allow_html=True)
                        
                        for rec in pricing.recommendations:
                            st.markdown(f'<div class="list-item action">✓ {rec}</div>', unsafe_allow_html=True)
                        
                        st.markdown("</div>", unsafe_allow_html=True)
        
        # Assistance Agent & Map (uniquement pour sinistres auto)
        # Afficher si on a des données de carte OU des données d'assistance
        if result.map_data or result.assistance:
            st.markdown("<br>", unsafe_allow_html=True)
            st.markdown("---")
            st.markdown("### 🚗 Assistance Sinistre Automobile")
            
            # Map Section
            map_data = result.map_data or {}
            has_map = map_data.get("has_map", False) or map_data.get("map_markers", [])
            
            if has_map or map_data:
                st.markdown("""
                <div class="content-card">
                    <div class="card-header">
                        <div class="card-icon" style="background: linear-gradient(135deg, #fef3c7, #fde68a);">🗺️</div>
                        <h3>Carte - Services SOS et Garages à Proximité</h3>
                    </div>
                """, unsafe_allow_html=True)
                
                incident_loc = map_data.get("incident_location", {})
                nearest_sos = map_data.get("nearest_sos", {})
                
                # Informations de localisation
                col_map1, col_map2 = st.columns(2)
                with col_map1:
                    st.markdown(f"""
                    <div style="padding: 1rem; background: #f9fafb; border-radius: 8px; margin-bottom: 1rem;">
                        <h4 style="margin: 0 0 0.5rem 0; color: #dc2626;">📍 Lieu du sinistre</h4>
                        <p style="margin: 0; color: #374151;"><strong>Adresse:</strong> {incident_loc.get('address', 'Non spécifiée')}</p>
                        {f"<p style='margin: 0.25rem 0 0 0; color: #6b7280; font-size: 0.9rem;'>{incident_loc.get('city', '')} {incident_loc.get('postal_code', '')}</p>" if incident_loc.get('city') else ''}
                    </div>
                    """, unsafe_allow_html=True)
                
                with col_map2:
                    st.markdown(f"""
                    <div style="padding: 1rem; background: #eff6ff; border-radius: 8px; margin-bottom: 1rem;">
                        <h4 style="margin: 0 0 0.5rem 0; color: #2563eb;">🚨 Service SOS</h4>
                        <p style="margin: 0; color: #374151;"><strong>{nearest_sos.get('name', 'Service SOS')}</strong></p>
                        <p style="margin: 0.25rem 0 0 0; color: #6b7280; font-size: 0.9rem;">📞 {nearest_sos.get('phone', 'N/A')}</p>
                        <p style="margin: 0.25rem 0 0 0; color: #059669; font-size: 0.9rem; font-weight: 600;">📍 Distance: {nearest_sos.get('distance_km', 0):.1f} km</p>
                        <p style="margin: 0.25rem 0 0 0; color: #dc2626; font-size: 0.9rem; font-weight: 600;">⏱️ Arrivée estimée: {nearest_sos.get('estimated_arrival_minutes', 30)} min</p>
                    </div>
                    """, unsafe_allow_html=True)
                
                # Carte interactive avec OpenStreetMap iframe (fonctionne dans Streamlit)
                map_urls = map_data.get("map_urls", {})
                google_maps_url = map_urls.get("google_maps", "")
                map_markers = map_data.get("map_markers", [])
                all_sos = map_data.get("all_sos_services", [])
                all_garages = map_data.get("all_garages", [])
                
                # Récupérer les coordonnées du centre
                center_lat = map_data.get('map_center', {}).get('lat', 48.8566)
                center_lng = map_data.get('map_center', {}).get('lng', 2.3522)
                zoom = map_data.get('map_zoom', 14)
                
                # Option 1: Utiliser st.map() de Streamlit (simple mais fonctionne)
                if map_markers:
                    import pandas as pd
                    
                    # Préparer les données pour st.map
                    map_points = []
                    for m in map_markers:
                        coords = m.get("coordinates", {})
                        if coords and coords.get("lat") and coords.get("lng"):
                            map_points.append({
                                "lat": float(coords.get("lat", 0)),
                                "lon": float(coords.get("lng", 0)),
                            })
                    
                    if map_points:
                        df = pd.DataFrame(map_points)
                        st.map(df, zoom=zoom)
                        
                        # Légende de la carte
                        st.markdown("""
                        <div style="display: flex; gap: 1.5rem; justify-content: center; padding: 0.75rem; background: #f9fafb; border-radius: 8px; margin: 0.5rem 0;">
                            <span style="display: flex; align-items: center; gap: 0.5rem; font-size: 0.85rem;">
                                <span style="width: 12px; height: 12px; background: #dc2626; border-radius: 50%;"></span> Lieu du sinistre
                            </span>
                            <span style="display: flex; align-items: center; gap: 0.5rem; font-size: 0.85rem;">
                                <span style="width: 12px; height: 12px; background: #2563eb; border-radius: 50%;"></span> Services SOS
                            </span>
                            <span style="display: flex; align-items: center; gap: 0.5rem; font-size: 0.85rem;">
                                <span style="width: 12px; height: 12px; background: #059669; border-radius: 50%;"></span> Garages
                            </span>
                        </div>
                        """, unsafe_allow_html=True)
                    
                    # Liens vers les cartes externes
                    st.markdown(f"""
                    <div style="text-align: center; margin-top: 1rem; display: flex; gap: 1rem; justify-content: center; flex-wrap: wrap;">
                        <a href="{google_maps_url}" target="_blank" style="color: #2563eb; text-decoration: none; font-weight: 600; padding: 0.75rem 1.5rem; background: linear-gradient(135deg, #eff6ff, #dbeafe); border-radius: 10px; border: 1px solid #bfdbfe; transition: all 0.3s ease;">
                            🗺️ Ouvrir dans Google Maps
                        </a>
                        <a href="{map_urls.get('openstreetmap', '#')}" target="_blank" style="color: #059669; text-decoration: none; font-weight: 600; padding: 0.75rem 1.5rem; background: linear-gradient(135deg, #ecfdf5, #d1fae5); border-radius: 10px; border: 1px solid #a7f3d0; transition: all 0.3s ease;">
                            🌍 Ouvrir dans OpenStreetMap
                        </a>
                    </div>
                    """, unsafe_allow_html=True)
                else:
                    # Fallback: Afficher une carte centrée sur le lieu du sinistre
                    st.markdown(f"""
                    <div style="padding: 2rem; background: linear-gradient(135deg, #f0fdf4, #ecfdf5); border-radius: 12px; text-align: center;">
                        <div style="font-size: 3rem; margin-bottom: 1rem;">📍</div>
                        <p style="color: #374151; font-size: 1rem; margin-bottom: 1rem;">
                            <strong>Adresse du sinistre:</strong> {incident_loc.get('address', 'Non spécifiée')}
                        </p>
                        <p style="color: #6b7280; font-size: 0.9rem;">
                            Pour une localisation précise, veuillez inclure des coordonnées GPS ou une adresse complète dans votre déclaration.
                        </p>
                    </div>
                    """, unsafe_allow_html=True)
                
                st.markdown("</div>", unsafe_allow_html=True)
            
            # Services SOS disponibles
            if result.assistance.sos_services:
                st.markdown("<br>", unsafe_allow_html=True)
                st.markdown("""
                <div class="content-card">
                    <div class="card-header">
                        <div class="card-icon" style="background: linear-gradient(135deg, #fee2e2, #fecaca);">🚨</div>
                        <h3>Services SOS Disponibles</h3>
                    </div>
                """, unsafe_allow_html=True)
                
                sos_cols = st.columns(min(3, len(result.assistance.sos_services)))
                for i, sos in enumerate(result.assistance.sos_services[:3]):
                    with sos_cols[i % 3]:
                        available_badge = "🟢 24/7" if sos.get("available_24h") else "🟡 Horaires"
                        st.markdown(f"""
                        <div style="padding: 1rem; background: #f9fafb; border-radius: 8px; margin-bottom: 1rem; border-left: 4px solid #2563eb;">
                            <h4 style="margin: 0 0 0.5rem 0; color: #1f2937;">{sos.get('name', 'Service SOS')}</h4>
                            <p style="margin: 0.25rem 0; color: #6b7280; font-size: 0.9rem;">📞 {sos.get('phone', 'N/A')}</p>
                            <p style="margin: 0.25rem 0; color: #059669; font-size: 0.9rem;">📍 {sos.get('distance_km', 0):.1f} km</p>
                            <p style="margin: 0.25rem 0; color: #dc2626; font-size: 0.9rem;">⏱️ {sos.get('estimated_arrival_minutes', 30)} min</p>
                            <p style="margin: 0.5rem 0 0 0; color: #374151; font-size: 0.85rem;">{available_badge}</p>
                        </div>
                        """, unsafe_allow_html=True)
                
                st.markdown("</div>", unsafe_allow_html=True)
            
            # Garages recommandés (tous les garages réels trouvés)
            all_garages = map_data.get("all_garages", result.assistance.garages if result.assistance else [])
            if all_garages:
                st.markdown("<br>", unsafe_allow_html=True)
                st.markdown("""
                <div class="content-card">
                    <div class="card-header">
                        <div class="card-icon" style="background: linear-gradient(135deg, #dbeafe, #bfdbfe);">🔧</div>
                        <h3>Garages et Ateliers Agréés (Données réelles OpenStreetMap)</h3>
                    </div>
                """, unsafe_allow_html=True)
                
                # Afficher tous les garages trouvés
                num_cols = min(3, len(all_garages))
                garage_cols = st.columns(num_cols)
                for i, garage in enumerate(all_garages[:9]):  # Afficher jusqu'à 9 garages
                    with garage_cols[i % num_cols]:
                        type_badge = "✅ Agréé" if garage.get("type") == "agréé" else "🤝 Conventionné"
                        st.markdown(f"""
                        <div style="padding: 1rem; background: #f9fafb; border-radius: 8px; margin-bottom: 1rem; border-left: 4px solid #10b981;">
                            <h4 style="margin: 0 0 0.5rem 0; color: #1f2937;">{garage.get('name', 'Garage')}</h4>
                            <p style="margin: 0.25rem 0; color: #6b7280; font-size: 0.9rem;">{type_badge}</p>
                            <p style="margin: 0.25rem 0; color: #6b7280; font-size: 0.9rem;">📞 {garage.get('phone', 'Non disponible')}</p>
                            <p style="margin: 0.25rem 0; color: #059669; font-size: 0.9rem; font-weight: 600;">📍 {garage.get('distance_km', 0):.1f} km</p>
                            {f'<p style="margin: 0.25rem 0; color: #6b7280; font-size: 0.85rem;">📍 {garage.get("address", "")}</p>' if garage.get("address") else ''}
                            <p style="margin: 0.25rem 0; color: #6b7280; font-size: 0.85rem;">⭐ {garage.get('rating', 4.0):.1f}/5</p>
                            <p style="margin: 0.5rem 0 0 0; color: #374151; font-size: 0.85rem;">🛠️ {', '.join(garage.get('specialties', [])[:2]) if garage.get('specialties') else 'Réparation générale'}</p>
                            {f'<p style="margin: 0.25rem 0; color: #6b7280; font-size: 0.8rem;">🕐 {garage.get("opening_hours", "")}</p>' if garage.get("opening_hours") and garage.get("opening_hours") != "Non spécifié" else ''}
                        </div>
                        """, unsafe_allow_html=True)
                
                if len(all_garages) > 9:
                    st.info(f"📊 {len(all_garages)} garages trouvés au total. Affichage des 9 plus proches.")
                
                st.markdown("</div>", unsafe_allow_html=True)
            
            # Recommandations
            if result.assistance.recommendations:
                recommendations = result.assistance.recommendations
                st.markdown("<br>", unsafe_allow_html=True)
                st.markdown("""
                <div class="content-card">
                    <div class="card-header">
                        <div class="card-icon" style="background: linear-gradient(135deg, #e0e7ff, #c7d2fe);">💡</div>
                        <h3>Recommandations Personnalisées</h3>
                    </div>
                    <p style="color: #6b7280; font-size: 0.9rem; margin-bottom: 1rem;">Conseils adaptés à votre situation pour un traitement optimal de votre dossier</p>
                """, unsafe_allow_html=True)
                
                # Action immédiate avec plus de détails
                st.markdown(f"""
                <div style="padding: 1.25rem; background: linear-gradient(135deg, #fef3c7, #fde68a); border-radius: 12px; margin-bottom: 1rem; border-left: 5px solid #f59e0b;">
                    <div style="display: flex; align-items: center; gap: 0.75rem; margin-bottom: 0.75rem;">
                        <span style="font-size: 1.5rem;">⚡</span>
                        <span style="color: #92400e; font-weight: 700; font-size: 1.1rem;">Action Immédiate Recommandée</span>
                    </div>
                    <p style="margin: 0; color: #78350f; font-size: 1rem; line-height: 1.6;">{recommendations.get('immediate_action', 'Contacter immédiatement votre assurance pour signaler le sinistre')}</p>
                </div>
                """, unsafe_allow_html=True)
                
                # Garage recommandé avec détails
                st.markdown(f"""
                <div style="padding: 1.25rem; background: linear-gradient(135deg, #dbeafe, #bfdbfe); border-radius: 12px; margin-bottom: 1rem; border-left: 5px solid #3b82f6;">
                    <div style="display: flex; align-items: center; gap: 0.75rem; margin-bottom: 0.75rem;">
                        <span style="font-size: 1.5rem;">🔧</span>
                        <span style="color: #1e40af; font-weight: 700; font-size: 1.1rem;">Garage Recommandé pour Réparations</span>
                    </div>
                    <p style="margin: 0; color: #1e3a8a; font-size: 1rem; line-height: 1.6;">{recommendations.get('repair_garage', 'Consultez la liste des garages agréés ci-dessus')}</p>
                </div>
                """, unsafe_allow_html=True)
                
                # Explication détaillée
                if recommendations.get('reasoning'):
                    st.markdown(f"""
                    <div style="padding: 1.25rem; background: linear-gradient(135deg, #f0fdf4, #dcfce7); border-radius: 12px; margin-bottom: 1rem; border-left: 5px solid #10b981;">
                        <div style="display: flex; align-items: center; gap: 0.75rem; margin-bottom: 0.75rem;">
                            <span style="font-size: 1.5rem;">📋</span>
                            <span style="color: #065f46; font-weight: 700; font-size: 1.1rem;">Explication</span>
                        </div>
                        <p style="margin: 0; color: #047857; font-size: 0.95rem; line-height: 1.7;">{recommendations.get('reasoning')}</p>
                    </div>
                    """, unsafe_allow_html=True)
                
                # Étapes à suivre
                st.markdown("""
                <div style="padding: 1.25rem; background: #f9fafb; border-radius: 12px;">
                    <div style="display: flex; align-items: center; gap: 0.75rem; margin-bottom: 1rem;">
                        <span style="font-size: 1.5rem;">📝</span>
                        <span style="color: #374151; font-weight: 700; font-size: 1.1rem;">Prochaines Étapes</span>
                    </div>
                    <div style="display: grid; gap: 0.75rem;">
                        <div style="display: flex; align-items: flex-start; gap: 0.75rem;">
                            <span style="background: #059669; color: white; width: 24px; height: 24px; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 0.8rem; font-weight: 700; flex-shrink: 0;">1</span>
                            <span style="color: #374151;">Contactez le service SOS recommandé pour un dépannage/remorquage</span>
                        </div>
                        <div style="display: flex; align-items: flex-start; gap: 0.75rem;">
                            <span style="background: #059669; color: white; width: 24px; height: 24px; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 0.8rem; font-weight: 700; flex-shrink: 0;">2</span>
                            <span style="color: #374151;">Faites établir un devis par le garage agréé le plus proche</span>
                        </div>
                        <div style="display: flex; align-items: flex-start; gap: 0.75rem;">
                            <span style="background: #059669; color: white; width: 24px; height: 24px; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 0.8rem; font-weight: 700; flex-shrink: 0;">3</span>
                            <span style="color: #374151;">Transmettez votre dossier complet à votre assureur (constat, photos, devis)</span>
                        </div>
                        <div style="display: flex; align-items: flex-start; gap: 0.75rem;">
                            <span style="background: #059669; color: white; width: 24px; height: 24px; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 0.8rem; font-weight: 700; flex-shrink: 0;">4</span>
                            <span style="color: #374151;">Conservez tous les justificatifs et documents originaux</span>
                        </div>
                    </div>
                </div>
                """, unsafe_allow_html=True)
                
                st.markdown("</div>", unsafe_allow_html=True)
        
        # Export
        st.markdown("<br>", unsafe_allow_html=True)
        col_pdf, col_json, _ = st.columns([1, 1, 2])
        
        with col_pdf: 
            if st.button("📄 Exporter PDF", use_container_width=True):
                try:
                    pdf_path = generate_claim_pdf(result)
                    with open(pdf_path, "rb") as f:
                        st.download_button(
                            "⬇️ Télécharger",
                            f. read(),
                            file_name=f"sinistre_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf",
                            mime="application/pdf",
                            use_container_width=True
                        )
                except Exception as e:
                    st.error(f"Erreur:  {e}")
        


# === TAB 2: CHAT ===
with tab2:
    st.markdown("""
    <div class="content-card">
        <div class="card-header">
            <div class="card-icon" style="background: linear-gradient(135deg, #e0e7ff, #c7d2fe);">💬</div>
            <h3>Assistant IA</h3>
        </div>
        <p style="color: #6b7280; font-size: 0.9rem;">Posez vos questions sur votre sinistre ou les procédures. </p>
    </div>
    """, unsafe_allow_html=True)
    
    # Chat History
    chat_container = st.container()
    with chat_container: 
        for msg in st.session_state.messages:
            if msg["role"] == "user": 
                st.markdown(f"""
                <div style="display: flex; justify-content: flex-end; margin-bottom: 0.75rem;">
                    <div class="chat-bubble chat-user">{msg["content"]}</div>
                </div>
                """, unsafe_allow_html=True)
            else:
                st.markdown(f"""
                <div style="display: flex; margin-bottom: 0.75rem;">
                    <div class="chat-bubble chat-bot">{msg["content"]}</div>
                </div>
                """, unsafe_allow_html=True)
    
    # Input
    user_input = st. chat_input("Posez votre question...")
    
    if user_input: 
        st.session_state.messages. append({"role":  "user", "content": user_input})
        
        try:
            model = OPENROUTER_MODEL if llm_provider == "openrouter" else MODEL_NAME
            llm = LLMClient(provider=llm_provider, model=model)
            
            context = ""
            if st. session_state.current_result:
                r = st.session_state.current_result
                context = f"""Contexte:  Catégorie={r.claim_draft.incident_category}, Urgence={r.triage.urgency}"""
            
            system = f"Tu es un assistant expert en assurance.  Réponds en français de manière professionnelle.  {context}"
            response = llm.generate(prompt=user_input, system=system)
            
            st. session_state.messages.append({"role": "assistant", "content": response})
            st.rerun()
            
        except Exception as e:
            st.error(f"Erreur:  {e}")


# === TAB 3: DASHBOARD ===
with tab3:
    st.markdown("""
    <div class="content-card">
        <div class="card-header">
            <div class="card-icon" style="background: linear-gradient(135deg, #e0e7ff, #c7d2fe);">📊</div>
            <h3>Tableau de Bord Analytics</h3>
        </div>
        <p style="color: #6b7280; font-size: 0.9rem; margin: 0;">Visualisez les résultats de votre analyse en temps réel</p>
    </div>
    """, unsafe_allow_html=True)
    
    if st.session_state.current_result:
        result = st.session_state.current_result
        claim = result.claim_draft
        triage = result.triage
        pricing = result.pricing if result.pricing else None
        
        # === ROW 1: KPI CARDS ===
        st.markdown("### 📈 Indicateurs Clés")
        kpi_cols = st.columns(5)
        
        with kpi_cols[0]:
            urgency_colors = {"high": "#dc2626", "medium": "#f59e0b", "low": "#059669"}
            urgency_emoji = {"high": "🔴", "medium": "🟡", "low": "🟢"}.get(triage.urgency, "⚪")
            st.markdown(f"""
            <div class="stat-card" style="text-align: center;">
                <div class="stat-icon red" style="margin: 0 auto 0.75rem auto;">{urgency_emoji}</div>
                <div class="stat-label">Urgence</div>
                <div class="stat-value" style="color: {urgency_colors.get(triage.urgency, '#6b7280')}; -webkit-text-fill-color: {urgency_colors.get(triage.urgency, '#6b7280')};">{triage.urgency.upper()}</div>
            </div>
            """, unsafe_allow_html=True)
        
        with kpi_cols[1]:
            st.markdown(f"""
            <div class="stat-card" style="text-align: center;">
                <div class="stat-icon green" style="margin: 0 auto 0.75rem auto;">📊</div>
                <div class="stat-label">Priorité</div>
                <div class="stat-value">P{triage.priority}</div>
            </div>
            """, unsafe_allow_html=True)
        
        with kpi_cols[2]:
            score = result.quality_report.quality_score
            score_color = "#dc2626" if score < 40 else "#f59e0b" if score < 70 else "#059669"
            st.markdown(f"""
            <div class="stat-card" style="text-align: center;">
                <div class="stat-icon blue" style="margin: 0 auto 0.75rem auto;">📈</div>
                <div class="stat-label">Score Qualité</div>
                <div class="stat-value" style="color: {score_color}; -webkit-text-fill-color: {score_color};">{score}%</div>
            </div>
            """, unsafe_allow_html=True)
        
        with kpi_cols[3]:
            pii_count = result.privacy_report.pii_detected_count
            st.markdown(f"""
            <div class="stat-card" style="text-align: center;">
                <div class="stat-icon yellow" style="margin: 0 auto 0.75rem auto;">🔒</div>
                <div class="stat-label">PII Protégées</div>
                <div class="stat-value">{pii_count}</div>
            </div>
            """, unsafe_allow_html=True)
        
        with kpi_cols[4]:
            if pricing:
                st.markdown(f"""
                <div class="stat-card" style="text-align: center;">
                    <div class="stat-icon money" style="margin: 0 auto 0.75rem auto;">💰</div>
                    <div class="stat-label">Estimation</div>
                    <div class="stat-value">{pricing.estimated_amount:,.0f} DT</div>
                </div>
                """, unsafe_allow_html=True)
            else:
                st.markdown(f"""
                <div class="stat-card" style="text-align: center;">
                    <div class="stat-icon money" style="margin: 0 auto 0.75rem auto;">💰</div>
                    <div class="stat-label">Estimation</div>
                    <div class="stat-value">N/A</div>
                </div>
                """, unsafe_allow_html=True)
        
        st.markdown("<br>", unsafe_allow_html=True)
        
        # === ROW 2: MAIN CHARTS ===
        st.markdown("### 📊 Analyse Détaillée")
        chart_col1, chart_col2 = st.columns(2)
        
        with chart_col1:
            # Quality Score Gauge
            fig_gauge = go.Figure(go.Indicator(
                mode="gauge+number+delta",
                value=result.quality_report.quality_score,
                domain={'x': [0, 1], 'y': [0, 1]},
                title={'text': "Score Qualité du Dossier", 'font': {'size': 16, 'color': '#111827', 'family': 'Inter'}},
                delta={'reference': 70, 'increasing': {'color': "#059669"}, 'decreasing': {'color': "#dc2626"}},
                gauge={
                    'axis': {'range': [0, 100], 'tickwidth': 2, 'tickcolor': "#e5e7eb", 'tickfont': {'size': 12}},
                    'bar': {'color': "#059669", 'thickness': 0.75},
                    'bgcolor': "white",
                    'borderwidth': 3,
                    'bordercolor': "#e5e7eb",
                    'steps': [
                        {'range': [0, 40], 'color': '#fee2e2'},
                        {'range': [40, 70], 'color': '#fef3c7'},
                        {'range': [70, 100], 'color': '#d1fae5'}
                    ],
                    'threshold': {
                        'line': {'color': "#064e3b", 'width': 4},
                        'thickness': 0.85,
                        'value': result.quality_report.quality_score
                    }
                }
            ))
            fig_gauge.update_layout(
                height=300,
                margin=dict(l=30, r=30, t=60, b=30),
                paper_bgcolor='rgba(0,0,0,0)',
                font={'family': 'Inter'}
            )
            st.plotly_chart(fig_gauge, use_container_width=True)
        
        with chart_col2:
            # Radar Chart - Analysis Dimensions
            categories = ['Complétude', 'Clarté', 'Urgence', 'Dommages', 'Actions Prises']
            values = [
                min(100, result.quality_report.quality_score + 10),
                result.claim_draft.confidence * 100,
                {"high": 95, "medium": 60, "low": 30}.get(result.triage.urgency, 50),
                min(100, len(result.claim_draft.damages) * 25),
                min(100, len(result.claim_draft.actions_taken) * 30)
            ]
            
            fig_radar = go.Figure()
            fig_radar.add_trace(go.Scatterpolar(
                r=values + [values[0]],
                theta=categories + [categories[0]],
                fill='toself',
                fillcolor='rgba(16, 185, 129, 0.25)',
                line=dict(color='#059669', width=3),
                name='Score'
            ))
            fig_radar.update_layout(
                polar=dict(
                    radialaxis=dict(visible=True, range=[0, 100], tickfont={'size': 10, 'color': '#6b7280'}, gridcolor='#e5e7eb'),
                    angularaxis=dict(tickfont={'size': 11, 'color': '#374151'}, gridcolor='#e5e7eb')
                ),
                showlegend=False,
                height=300,
                margin=dict(l=70, r=70, t=50, b=50),
                paper_bgcolor='rgba(0,0,0,0)',
                font={'family': 'Inter'},
                title={'text': 'Dimensions d\'Analyse', 'font': {'size': 16, 'color': '#111827'}}
            )
            st.plotly_chart(fig_radar, use_container_width=True)
        
        # === ROW 3: BREAKDOWN CHARTS ===
        if pricing and pricing.amount_breakdown:
            st.markdown("### 💰 Répartition des Coûts")
            breakdown_col1, breakdown_col2 = st.columns(2)
            
            with breakdown_col1:
                # Bar Chart - Cost Breakdown
                breakdown = pricing.amount_breakdown
                labels = []
                values = []
                colors = []
                
                breakdown_config = {
                    "carrosserie": ("🚗 Carrosserie", "#ef4444"),
                    "mecanique": ("⚙️ Mécanique", "#3b82f6"),
                    "electronique": ("🔌 Électronique", "#8b5cf6"),
                    "interieur": ("🪑 Intérieur", "#ec4899"),
                    "main_oeuvre": ("🔧 Main d'œuvre", "#f59e0b"),
                    "franchise": ("📋 Franchise", "#6b7280"),
                    "location_vehicule": ("🚙 Location", "#10b981"),
                    "materiel": ("📦 Matériel", "#06b6d4"),
                    "autres": ("📦 Autres", "#9ca3af")
                }
                
                for key, (label, color) in breakdown_config.items():
                    if key in breakdown and breakdown[key] > 0:
                        labels.append(label)
                        values.append(breakdown[key])
                        colors.append(color)
                
                if labels:
                    fig_bar = go.Figure(go.Bar(
                        x=values,
                        y=labels,
                        orientation='h',
                        marker=dict(
                            color=colors,
                            line=dict(color='white', width=2)
                        ),
                        text=[f'{v:,.0f} DT' for v in values],
                        textposition='auto',
                        textfont=dict(color='white', size=12, family='Inter')
                    ))
                    fig_bar.update_layout(
                        height=300,
                        margin=dict(l=20, r=20, t=40, b=20),
                        paper_bgcolor='rgba(0,0,0,0)',
                        plot_bgcolor='rgba(0,0,0,0)',
                        font={'family': 'Inter'},
                        title={'text': 'Décomposition par Poste', 'font': {'size': 14, 'color': '#111827'}},
                        xaxis=dict(showgrid=True, gridcolor='#f3f4f6', title='Montant (DT)'),
                        yaxis=dict(showgrid=False)
                    )
                    st.plotly_chart(fig_bar, use_container_width=True)
            
            with breakdown_col2:
                # Donut Chart - Percentage Distribution
                if labels:
                    fig_donut = go.Figure(go.Pie(
                        labels=[l.split(' ', 1)[1] if ' ' in l else l for l in labels],
                        values=values,
                        hole=0.6,
                        marker=dict(colors=colors, line=dict(color='white', width=2)),
                        textinfo='percent',
                        textfont=dict(size=12, family='Inter'),
                        hovertemplate='%{label}<br>%{value:,.0f} DT<br>%{percent}<extra></extra>'
                    ))
                    fig_donut.add_annotation(
                        text=f"<b>{pricing.estimated_amount:,.0f}</b><br>DT Total",
                        x=0.5, y=0.5,
                        font=dict(size=16, color='#111827', family='Inter'),
                        showarrow=False
                    )
                    fig_donut.update_layout(
                        height=300,
                        margin=dict(l=20, r=20, t=40, b=20),
                        paper_bgcolor='rgba(0,0,0,0)',
                        font={'family': 'Inter'},
                        title={'text': 'Répartition en %', 'font': {'size': 14, 'color': '#111827'}},
                        showlegend=True,
                        legend=dict(orientation='v', yanchor='middle', y=0.5, xanchor='left', x=1.02, font={'size': 10})
                    )
                    st.plotly_chart(fig_donut, use_container_width=True)
        
        st.markdown("<br>", unsafe_allow_html=True)
        
        # === ROW 4: PIPELINE & SUMMARY ===
        st.markdown("### 📅 Pipeline de Traitement")
        
        if result.audit_trail and "steps" in result.audit_trail:
            steps = result.audit_trail["steps"]
            
            # Create a timeline-style display
            step_cols = st.columns(len(steps))
            gradient_colors = ["#064e3b", "#047857", "#059669", "#10b981", "#34d399", "#6ee7b7"]
            
            for i, step in enumerate(steps):
                with step_cols[i]:
                    duration = step.get("duration_ms", 0)
                    st.markdown(f"""
                    <div style="text-align: center; padding: 1.25rem 0.75rem; background: linear-gradient(135deg, {gradient_colors[i % len(gradient_colors)]}, {gradient_colors[(i+1) % len(gradient_colors)]}); border-radius: 16px; color: white; box-shadow: 0 4px 15px rgba(5, 150, 105, 0.3); transition: transform 0.3s ease;">
                        <div style="font-size: 1.75rem; margin-bottom: 0.5rem;">✓</div>
                        <div style="font-size: 0.7rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em;">{step["step"]}</div>
                        <div style="font-size: 0.65rem; opacity: 0.9; margin-top: 0.25rem;">{duration:.0f}ms</div>
                    </div>
                    """, unsafe_allow_html=True)
            
            total_time = result.audit_trail.get('total_time_ms', 0)
            st.markdown(f"""
            <div style="text-align: center; margin-top: 1.5rem; padding: 1rem; background: linear-gradient(135deg, #f0fdf4, #ecfdf5); border-radius: 12px; border: 1px solid #d1fae5;">
                <span style="font-size: 1.1rem;">⏱️</span>
                <span style="color: #374151; font-weight: 600;"> Temps total de traitement: </span>
                <span style="color: #059669; font-weight: 800; font-size: 1.1rem;">{total_time:.0f} ms</span>
                <span style="color: #6b7280; font-size: 0.9rem;"> ({total_time/1000:.2f}s)</span>
            </div>
            """, unsafe_allow_html=True)
        
        # === ROW 5: SUMMARY CARDS ===
        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown("### 📋 Résumé du Dossier")
        
        summary_cols = st.columns(3)
        
        with summary_cols[0]:
            st.markdown(f"""
            <div class="content-card">
                <div class="card-header">
                    <div class="card-icon" style="background: linear-gradient(135deg, #dbeafe, #bfdbfe);">📂</div>
                    <h3>Catégorie</h3>
                </div>
                <div style="font-size: 1.1rem; font-weight: 700; color: #111827;">{claim.incident_category}</div>
                <div style="color: #6b7280; font-size: 0.85rem; margin-top: 0.5rem;">
                    Date: {claim.incident_date or "Non précisée"}<br>
                    Lieu: {claim.incident_location_context or "Non précisé"}
                </div>
            </div>
            """, unsafe_allow_html=True)
        
        with summary_cols[1]:
            damages_count = len(claim.damages) if claim.damages else 0
            st.markdown(f"""
            <div class="content-card">
                <div class="card-header">
                    <div class="card-icon" style="background: linear-gradient(135deg, #fee2e2, #fecaca);">💥</div>
                    <h3>Dommages</h3>
                </div>
                <div style="font-size: 2rem; font-weight: 800; color: #dc2626;">{damages_count}</div>
                <div style="color: #6b7280; font-size: 0.85rem; margin-top: 0.25rem;">dommages identifiés</div>
            </div>
            """, unsafe_allow_html=True)
        
        with summary_cols[2]:
            docs_count = len(result.checklist.required_documents) if result.checklist and result.checklist.required_documents else 0
            st.markdown(f"""
            <div class="content-card">
                <div class="card-header">
                    <div class="card-icon" style="background: linear-gradient(135deg, #fef3c7, #fde68a);">📄</div>
                    <h3>Documents</h3>
                </div>
                <div style="font-size: 2rem; font-weight: 800; color: #f59e0b;">{docs_count}</div>
                <div style="color: #6b7280; font-size: 0.85rem; margin-top: 0.25rem;">documents requis</div>
            </div>
            """, unsafe_allow_html=True)
    
    else:
        st.markdown("""
        <div style="text-align: center; padding: 4rem 2rem;">
            <div style="font-size: 4rem; margin-bottom: 1rem;">📊</div>
            <h3 style="color: #374151; margin-bottom: 0.5rem;">Aucune analyse en cours</h3>
            <p style="color: #6b7280;">Analysez un sinistre dans l'onglet "Nouvelle Analyse" pour voir les statistiques détaillées.</p>
        </div>
        """, unsafe_allow_html=True)

# === TAB 4: DOCUMENTS ===
with tab4:
    st.markdown("""
    <div class="content-card">
        <div class="card-header">
            <div class="card-icon" style="background: linear-gradient(135deg, #fef3c7, #fde68a);">📁</div>
            <h3>Upload de Documents</h3>
        </div>
        <p style="color: #6b7280; font-size: 0.9rem;">Ajoutez des photos ou documents pour compléter votre dossier.</p>
    </div>
    """, unsafe_allow_html=True)
    
    uploaded = st.file_uploader(
        "Glissez vos fichiers",
        type=["png", "jpg", "jpeg", "pdf"],
        accept_multiple_files=True,
        label_visibility="collapsed"
    )
    
    if uploaded: 
        st.markdown("### 📎 Fichiers uploadés")
        
        cols = st.columns(4)
        for i, file in enumerate(uploaded):
            with cols[i % 4]:
                if file.type. startswith("image"):
                    img = Image.open(file)
                    st.image(img, caption=file.name, use_container_width=True)
                else:
                    st.markdown(f"""
                    <div class="list-item doc" style="text-align: center;">
                        📄 {file. name}<br>
                        <small>{file.size / 1024:.1f} KB</small>
                    </div>
                    """, unsafe_allow_html=True)
        
        st. success(f"✅ {len(uploaded)} fichier(s) prêt(s)")

        # Metrics Row
        m1, m2, m3, m4, m5 = st.columns(5)
        
        with m1:
            emoji = {"high": "🔴", "medium":  "🟡", "low": "🟢"}.get(triage.urgency, "⚪")
            st.markdown(f"""
            <div class="stat-card">
                <div class="stat-icon red">{emoji}</div>
                <div class="stat-label">Urgence</div>
                <div class="stat-value">{triage.urgency. upper()}</div>
            </div>
            """, unsafe_allow_html=True)
        
        with m2:
            st.markdown(f"""
            <div class="stat-card">
                <div class="stat-icon green">📊</div>
                <div class="stat-label">Priorité</div>
                <div class="stat-value">P{triage.priority}</div>
            </div>
            """, unsafe_allow_html=True)
        
        with m3:
            score = result.quality_report.quality_score
            st.markdown(f"""
            <div class="stat-card">
                <div class="stat-icon blue">📈</div>
                <div class="stat-label">Qualité</div>
                <div class="stat-value">{score}%</div>
            </div>
            """, unsafe_allow_html=True)
        
        with m4:
            st.markdown(f"""
            <div class="stat-card">
                <div class="stat-icon yellow">🔒</div>
                <div class="stat-label">PII</div>
                <div class="stat-value">{result.privacy_report.pii_detected_count}</div>
            </div>
            """, unsafe_allow_html=True)
        
        with m5:
            pricing = result.pricing
            st.markdown(f"""
            <div class="stat-card">
                <div class="stat-icon green">💰</div>
                <div class="stat-label">Estimation</div>
                <div class="stat-value">{pricing.estimated_amount} DT</div>
            </div>
            """, unsafe_allow_html=True)
def display_pricing_details(pricing):
    """Affiche les détails du pricing."""
    st.markdown("### 💰 Estimation d'indemnisation")
    
    # Montant principal
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric(
            "Montant estimé",
            f"{pricing.estimated_amount:,.0f} DT",
            delta=None
        )
    
    with col2:
        confidence_colors = {
            "faible": "🟡",
            "moyen": "🟠",
            "élevé": "🟢"
        }
        st.metric(
            "Niveau de confiance",
            f"{confidence_colors.get(pricing.confidence_level, '⚪')} {pricing.confidence_level.capitalize()}"
        )
    
    with col3:
        st.metric(
            "Fourchette",
            f"{pricing.min_amount:,.0f} - {pricing.max_amount:,.0f} DT"
        )
    
    # Détail du pricing
    st.markdown("**💸 Décomposition:**")
    breakdown = pricing.amount_breakdown
    
    col1, col2 = st.columns(2)
    with col1:
        st.markdown(f"- **Matériel:** {breakdown.get('materiel', 0):,.0f} DT")
        st.markdown(f"- **Main d'œuvre:** {breakdown.get('main_oeuvre', 0):,.0f} DT")
    with col2:
        st.markdown(f"- **Franchise:** {breakdown.get('franchise', 0):,.0f} DT")
        st.markdown(f"- **Autres:** {breakdown.get('autres', 0):,.0f} DT")
    
    # Raisonnement
    with st.expander("📊 Détails de l'estimation"):
        st.markdown(f"**Raisonnement:**")
        st.info(pricing.reasoning)
        
        if pricing.base_estimate and pricing.llm_estimate:
            st.markdown(f"- Estimation règles métier: **{pricing.base_estimate:,.0f} DT**")
            st.markdown(f"- Estimation IA: **{pricing.llm_estimate:,.0f} DT**")
            st.markdown(f"- Estimation finale (moyenne pondérée): **{pricing.estimated_amount:,.0f} DT**")
    
    # Facteurs de risque
    if pricing.risk_factors:
        st.warning("**⚠️ Facteurs de risque identifiés:**")
        for factor in pricing.risk_factors:
            st.markdown(f"- {factor}")
    
    # Recommandations
    if pricing.recommendations:
        st.success("**💡 Recommandations:**")
        for rec in pricing.recommendations:
            st.markdown(f"- {rec}")                        
# === FOOTER ===
st.markdown("<br><br>", unsafe_allow_html=True)
st.markdown(f"""
<div style="text-align: center; padding: 1. 5rem; border-top: 1px solid #e5e7eb; color: #9ca3af;">
    🛡️ <strong>{APP_NAME}</strong>| Powered by Groq & OpenRouter
</div>
""", unsafe_allow_html=True)