"""API client for Meeting BaaS API."""

import httpx
from typing import Any, Dict, Optional, Literal
import sys
import os

# Add the src directory to the path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from config import get_api_base_url, get_api_key

class SessionAuth:
    """Session authentication holder."""
    def __init__(self, api_key: str):
        self.api_key = api_key

class MeetingBaasClient:
    """HTTP client for Meeting BaaS API."""
    
    def __init__(self, api_key: Optional[str] = None, environment: str = 'prod'):
        self.api_key = api_key or get_api_key()
        if not self.api_key:
            raise ValueError("API key is required")
        
        self.base_url = get_api_base_url(environment)
        self.client = httpx.AsyncClient(
            base_url=self.base_url,
            headers={
                'Content-Type': 'application/json',
                'x-meeting-baas-api-key': self.api_key,
            },
            timeout=30.0
        )
    
    async def request(
        self, 
        method: Literal['GET', 'POST', 'PUT', 'DELETE'],
        endpoint: str,
        data: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Make an API request."""
        try:
            response = await self.client.request(
                method=method,
                url=endpoint,
                json=data if method in ['POST', 'PUT'] else None,
                params=params if method == 'GET' else None
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 401:
                raise Exception("Authentication failed: Invalid API key")
            elif e.response.status_code == 403:
                raise Exception("Forbidden: Insufficient permissions")
            else:
                raise Exception(f"API Error {e.response.status_code}: {e.response.text}")
        except Exception as e:
            raise Exception(f"Request error: {str(e)}")
    
    async def join_meeting(self, **params) -> Dict[str, Any]:
        """Join a meeting with a bot."""
        return await self.request('POST', '/bots', data=params)
    
    async def leave_meeting(self, bot_id: str) -> Dict[str, Any]:
        """Leave a meeting."""
        return await self.request('DELETE', f'/bots/{bot_id}')
    
    async def get_meeting_data(self, bot_id: str) -> Dict[str, Any]:
        """Get meeting data."""
        return await self.request('GET', '/bots/meeting_data', params={'bot_id': bot_id})
    
    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()

async def create_client(session: Optional[SessionAuth] = None) -> MeetingBaasClient:
    """Create an API client with session authentication."""
    api_key = session.api_key if session else get_api_key()
    if not api_key:
        raise Exception("No API key available")
    return MeetingBaasClient(api_key)
