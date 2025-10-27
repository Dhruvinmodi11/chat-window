"""
Configuration and core utilities for the Therapy Training Chat Application
"""

import os
import uuid
import logging
from datetime import datetime, timezone, timedelta
from dotenv import load_dotenv
from supabase import create_client
from langchain_openai import ChatOpenAI
from portkey_ai import Portkey

# Load environment variables
load_dotenv()

# =============================================================================
# ENVIRONMENT CONFIGURATION
# =============================================================================

# API Keys and URLs
PORTKEY_API_KEY = os.getenv("PORTKEY_API_KEY")
PORTKEY_GATEWAY_URL = os.getenv("PORTKEY_GATEWAY_URL", "https://api.portkey.ai/v1")
SUPABASE_URL = os.getenv("SUPABASE_URL", "https://axqnccllolyndpydupyq.supabase.co")
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImF4cW5jY2xsb2x5bmRweWR1cHlxIiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTgwMTQzOTEsImV4cCI6MjA3MzU5MDM5MX0.2j6QxJvalUXr0tn3CT1YgJt2UG6xWY5Wjqu4m5uq8q0")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

# JWT Configuration (for backward compatibility)
SECRET_KEY = os.getenv("SECRET_KEY", "your-secret-key-here")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 300

# =============================================================================
# MODEL CONFIGURATION
# =============================================================================

MODEL_CONFIGS = {
    "persona": {
        "model_name": "@final-mock/gpt-5-nano-2025-08-07",
        "max_retries": 2,
        "path": "persona-generation"
    },
    "chat": {
        "model_name": "@final-mock/gpt-5-nano-2025-08-07", 
        "max_retries": 2,
        "path": "chat-response"
    },
    "assessment": {
        "model_name": "@final-mock/gpt-5-nano-2025-08-07",
        "max_retries": 2,
        "path": "assessment-generation"
    }
}

# =============================================================================
# TIMEZONE CONFIGURATION
# =============================================================================

# IST timezone (UTC+5:30)
IST = timezone(timedelta(hours=5, minutes=30))

def get_utc_now():
    """Get current datetime in UTC timezone"""
    return datetime.now(timezone.utc)

def get_utc_isoformat():
    """Get current datetime in UTC as ISO format string"""
    return get_utc_now().isoformat()

# =============================================================================
# LOGGING CONFIGURATION
# =============================================================================

def get_logs_path():
    """Get the logs file path"""
    return "C:/Users/dhruv/Downloads/Chat window/logs"

def setup_logging():
    """Setup logging configuration"""
    
    logs_path = get_logs_path()
    os.makedirs(os.path.dirname(logs_path), exist_ok=True)
    
    # Clear any existing handlers to avoid console output
    root_logger = logging.getLogger()
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
    
    # Configure logging to only write to file
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(logs_path, mode='a', encoding='utf-8'),
        ],
        force=True  # Override any existing configuration
    )
    
    # Ensure no console output
    root_logger.propagate = False
    
    return logging.getLogger(__name__)

# =============================================================================
# DATABASE CLIENT SETUP
# =============================================================================

def get_supabase_client():
    """Initialize and return Supabase client"""
    if not SUPABASE_URL or not SUPABASE_KEY:
        raise ValueError("SUPABASE_URL and SUPABASE_KEY must be set in environment variables")
    
    return create_client(SUPABASE_URL, SUPABASE_KEY)

# =============================================================================
# OPENAI CLIENT SETUP
# =============================================================================

def get_langchain_model(api_type="chat"):
    """Get LangChain ChatOpenAI model configured for Portkey AI or direct OpenAI"""
    
    model_config = MODEL_CONFIGS.get(api_type, MODEL_CONFIGS["chat"])
    api_path = model_config.get("path", "Chat")
    
    logger.info(f"API Type: {api_type} -> Path: {api_path}")
    
    # Check if we have valid Portkey API key
    if PORTKEY_API_KEY and PORTKEY_API_KEY != "your_portkey_api_key_here":
        try:
            portkey_handler = Portkey(api_key=PORTKEY_API_KEY)
            
            custom_headers = {
                "x-portkey-api-key": PORTKEY_API_KEY,
                "x-portkey-provider": "openai",
                "x-portkey-path": api_path,
                "x-portkey-metadata": f'{{"api_type": "{api_type}"}}'
            }
            
            logger.info(f"Portkey config for {api_type}: path={api_path}")
            logger.info(f"Custom headers being sent: {custom_headers}")
            
            model = ChatOpenAI(
                api_key=PORTKEY_API_KEY,
                model=model_config["model_name"],
                max_retries=model_config["max_retries"],
                base_url=PORTKEY_GATEWAY_URL,
                default_headers=custom_headers,
                temperature=1
            )
            
            logger.info(f"Using Portkey AI for {api_type} ({api_path})")
            return model, portkey_handler
        except Exception as e:
            logger.warning(f"Portkey configuration failed for {api_type}, falling back to direct OpenAI: {e}")
    
    # Fallback to direct OpenAI API
    if not OPENAI_API_KEY:
        raise ValueError("Neither Portkey nor OpenAI API keys are available")
    
    logger.info(f"Using direct OpenAI API for {api_type} ({api_path}) - Portkey not configured")
    
    model = ChatOpenAI(
        api_key=OPENAI_API_KEY,
        model=model_config["model_name"],
        max_retries=model_config["max_retries"],
        temperature=1
    )
    
    return model, None

# =============================================================================
# APPLICATION CONFIGURATION
# =============================================================================

# FastAPI Configuration
APP_CONFIG = {
    "title": "Therapy Training Chat API",
    "description": "AI-powered therapy training application",
    "version": "1.0.0",
    "debug": os.getenv("DEBUG", "False").lower() == "true"
}

# CORS Configuration
CORS_CONFIG = {
    "allow_origins": ["*"],
    "allow_credentials": True,
    "allow_methods": ["*"],
    "allow_headers": ["*"],
}

# =============================================================================
# SESSION MANAGEMENT
# =============================================================================

# In-memory session store
active_sessions = {}

def create_session(user_email, user_role):
    """Create a new session"""
    session_id = str(uuid.uuid4())
    expires_at = datetime.now() + timedelta(hours=2)
    active_sessions[session_id] = {
        "user_id": user_email,
        "role": user_role,
        "created_at": datetime.now(),
        "expires_at": expires_at
    }
    return session_id

def validate_session(session_id):
    """Validate session and return session info"""
    session = active_sessions.get(session_id)
    if not session:
        raise ValueError("Session not found")
    if datetime.now() > session["expires_at"]:
        del active_sessions[session_id]
        raise ValueError("Session expired")
    return {
        "user_id": session["user_id"],
        "role": session["role"],
        "expires_at": session["expires_at"]
    }

# =============================================================================
# INITIALIZATION
# =============================================================================

# Initialize services when module is imported
try:
    logger = setup_logging()
    supabase_client = get_supabase_client()
except Exception as e:
    print(f"Failed to initialize services: {e}")
    logger = None
    supabase_client = None