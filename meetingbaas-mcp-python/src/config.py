import os
import json
from pathlib import Path
from typing import Dict, Optional, Literal
from pydantic import BaseModel
from pydantic_settings import BaseSettings

Environment = Literal['gmeetbot', 'preprod', 'prod', 'local']

class BotConfig(BaseModel):
    """Bot configuration settings."""
    default_bot_name: Optional[str] = None
    default_bot_image: Optional[str] = None
    default_entry_message: Optional[str] = None
    default_extra: Optional[Dict] = None

class ServerConfig(BaseSettings):
    """Server configuration from environment variables."""
    
    # API Configuration
    meeting_baas_api_key: Optional[str] = None
    baas_url: Optional[str] = None
    redis_url: Optional[str] = None
    qrcode_api_key: Optional[str] = None
    
    # Server Configuration
    port: int = 7017
    endpoint: str = "/mcp"
    environment: Environment = 'prod'
    
    # Bot Configuration
    meeting_bot_name: Optional[str] = None
    meeting_bot_image: Optional[str] = None
    meeting_bot_entry_message: Optional[str] = None
    meeting_bot_extra: Optional[str] = None
    
    class Config:
        env_file = ".env"
        case_sensitive = False

# API URLs for different environments
API_URLS = {
    'gmeetbot': 'https://api.gmeetbot.com',
    'preprod': 'https://api.pre-prod-meetingbaas.com', 
    'prod': 'https://api.meetingbaas.com',
    'local': 'http://localhost:3001',
}

# Recording modes
RECORDING_MODES = ['speaker_view', 'gallery_view', 'audio_only']

# Speech-to-text providers
SPEECH_TO_TEXT_PROVIDERS = ['Gladia', 'Runpod', 'Default']

# Audio frequencies
AUDIO_FREQUENCIES = ['16khz', '24khz']

# Global config instance
config = ServerConfig()

def get_api_base_url(environment: Environment = None) -> str:
    """Get API base URL for the specified environment."""
    # If BAAS_URL is set in environment, use it (remove /sse suffix for REST API)
    if config.baas_url:
        base_url = config.baas_url.replace('/sse', '')
        print(f"[Config] Using BAAS_URL: {base_url}", file=__import__('sys').stderr)
        return base_url
    
    # Otherwise use the default URLs
    env = environment or config.environment
    return API_URLS[env]

def load_claude_desktop_config() -> Optional[Dict]:
    """Load configuration from Claude Desktop config file."""
    try:
        config_path = Path.home() / "Library/Application Support/Claude/claude_desktop_config.json"
        if config_path.exists():
            with open(config_path, 'r') as f:
                config_data = json.load(f)
                return config_data.get('mcpServers', {}).get('meetingbaas', {})
    except Exception as e:
        print(f"Error loading Claude Desktop config: {e}")
    return None

def get_bot_config() -> BotConfig:
    """Get bot configuration from various sources."""
    claude_config = load_claude_desktop_config()
    bot_config_data = {}
    
    if claude_config and 'botConfig' in claude_config:
        claude_bot_config = claude_config['botConfig']
        bot_config_data.update({
            'default_bot_name': claude_bot_config.get('name'),
            'default_bot_image': claude_bot_config.get('image'),
            'default_entry_message': claude_bot_config.get('entryMessage'),
            'default_extra': claude_bot_config.get('extra'),
        })
    
    # Override with environment variables if set
    if config.meeting_bot_name:
        bot_config_data['default_bot_name'] = config.meeting_bot_name
    if config.meeting_bot_image:
        bot_config_data['default_bot_image'] = config.meeting_bot_image
    if config.meeting_bot_entry_message:
        bot_config_data['default_entry_message'] = config.meeting_bot_entry_message
    if config.meeting_bot_extra:
        bot_config_data['default_extra'] = json.loads(config.meeting_bot_extra)
    
    return BotConfig(**bot_config_data)

def get_api_key() -> Optional[str]:
    """Get API key from various sources."""
    # Try environment variable first
    if config.meeting_baas_api_key:
        # Remove quotes if present
        api_key = config.meeting_baas_api_key.strip('"\'')
        return api_key
    
    # Try Claude Desktop config
    claude_config = load_claude_desktop_config()
    if claude_config and 'headers' in claude_config:
        return claude_config['headers'].get('x-api-key')
    
    return None

def get_redis_url() -> Optional[str]:
    """Get Redis URL if configured."""
    if config.redis_url:
        return config.redis_url.strip('"\'')
    return None
