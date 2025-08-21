cat > src/utils/auth.py << 'EOF'
"""Authentication utilities."""

from typing import Optional
from ..api.client import SessionAuth
from ..config import get_api_key

def create_valid_session(session: Optional[SessionAuth] = None) -> Optional[SessionAuth]:
    """Create a valid session with API key fallbacks."""
    
    # Try session first
    if session and session.api_key:
        return session
    
    # Try getting API key from config
    api_key = get_api_key()
    if api_key:
        return SessionAuth(api_key)
    
    return None
EOF