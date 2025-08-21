cat > src/tools/meeting.py << 'EOF'
"""Meeting management tools."""

from typing import Any, Dict, Optional
from ..api.client import MeetingBaasClient, SessionAuth, create_client
from ..config import get_bot_config
from ..utils.auth import create_valid_session

async def join_meeting_tool(
    meeting_url: str,
    bot_name: Optional[str] = None,
    bot_image: Optional[str] = None,
    entry_message: Optional[str] = None,
    recording_mode: str = "speaker_view",
    extra: Optional[Dict[str, Any]] = None,
    **context
) -> str:
    """Have a bot join a meeting now or schedule it for the future."""
    
    session = context.get('session')
    valid_session = create_valid_session(session)
    
    if not valid_session:
        return "Authentication failed. Please configure your API key."
    
    # Get bot configuration
    bot_config = get_bot_config()
    
    # Use provided values or fall back to config
    effective_bot_name = bot_name or bot_config.default_bot_name
    effective_bot_image = bot_image or bot_config.default_bot_image
    effective_entry_message = entry_message or bot_config.default_entry_message
    effective_extra = extra or bot_config.default_extra or {}
    
    if not effective_bot_name:
        return "Please provide a name for the bot that will join the meeting."
    
    # Prepare payload
    payload = {
        "meeting_url": meeting_url,
        "bot_name": effective_bot_name,
        "recording_mode": recording_mode,
        "extra": effective_extra
    }
    
    if effective_bot_image:
        payload["bot_image"] = effective_bot_image
    if effective_entry_message:
        payload["entry_message"] = effective_entry_message
    
    try:
        client = await create_client(valid_session)
        result = await client.join_meeting(**payload)
        await client.close()
        
        response = f"Bot named '{effective_bot_name}' joined meeting successfully. Bot ID: {result['bot_id']}"
        if effective_bot_image:
            response += "\nCustom bot image is being used."
        if effective_entry_message:
            response += "\nThe bot will send an entry message."
        
        return response
        
    except Exception as e:
        return f"Failed to join meeting: {str(e)}"

async def leave_meeting_tool(bot_id: str, **context) -> str:
    """Have a bot leave an ongoing meeting."""
    
    session = context.get('session')
    valid_session = create_valid_session(session)
    
    if not valid_session:
        return "Authentication failed. Please configure your API key."
    
    try:
        client = await create_client(valid_session)
        result = await client.leave_meeting(bot_id)
        await client.close()
        
        if result.get('ok'):
            return "Bot left the meeting successfully"
        else:
            return f"Failed to make bot leave: {result.get('error', 'Unknown error')}"
            
    except Exception as e:
        return f"Failed to leave meeting: {str(e)}"

async def get_meeting_data_tool(meeting_id: str, **context) -> str:
    """Get recording metadata and video URL from a meeting."""
    
    session = context.get('session')
    valid_session = create_valid_session(session)
    
    if not valid_session:
        return "Authentication failed. Please configure your API key."
    
    try:
        client = await create_client(valid_session)
        response = await client.get_meeting_data(meeting_id)
        await client.close()
        
        # Format the meeting duration
        duration = response.get('duration', 0)
        minutes = duration // 60
        seconds = duration % 60
        
        # Extract meeting information
        bot_data = response.get('bot_data', {})
        bot_info = bot_data.get('bot', {})
        meeting_name = bot_info.get('bot_name', 'Unknown Meeting')
        meeting_url = bot_info.get('meeting_url', 'Unknown URL')
        recording_url = response.get('mp4', '')
        
        return f"""Meeting: "{meeting_name}"
URL: {meeting_url}
Duration: {minutes}m {seconds}s

Recording is available at: {recording_url}"""
        
    except Exception as e:
        return f"Failed to get meeting data: {str(e)}"
EOF