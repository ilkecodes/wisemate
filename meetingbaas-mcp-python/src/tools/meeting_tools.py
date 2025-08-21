"""Meeting management tools for MCP server."""

import asyncio
from typing import Any, Dict, List, Optional
from mcp.types import Tool, TextContent
from api.client import MeetingBaasClient, create_client
from config import get_bot_config, RECORDING_MODES, SPEECH_TO_TEXT_PROVIDERS, AUDIO_FREQUENCIES

class MeetingTools:
    """Meeting management tools."""
    
    def __init__(self):
        self.client: Optional[MeetingBaasClient] = None
    
    async def get_client(self) -> MeetingBaasClient:
        """Get or create API client."""
        if not self.client:
            self.client = await create_client()
        return self.client
    
    def get_tools(self) -> List[Tool]:
        """Get all available tools."""
        return [
            Tool(
                name="join_meeting",
                description="Join a meeting with a bot to record and transcribe (requires webhook configuration in Meeting BaaS account)",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "meeting_url": {
                            "type": "string",
                            "description": "The meeting URL (Google Meet, Zoom, Teams, etc.)"
                        },
                        "bot_name": {
                            "type": "string",
                            "description": "Name for the bot",
                            "default": "Meeting Bot"
                        },
                        "recording_mode": {
                            "type": "string",
                            "enum": RECORDING_MODES,
                            "description": "Recording mode: speaker_view, gallery_view, or audio_only",
                            "default": "speaker_view"
                        },
                        "speech_to_text_provider": {
                            "type": "string",
                            "enum": SPEECH_TO_TEXT_PROVIDERS,
                            "description": "Speech-to-text provider",
                            "default": "Default"
                        },
                        "entry_message": {
                            "type": "string",
                            "description": "Message the bot will say when joining",
                            "default": "Hello! This meeting is being recorded."
                        },
                        "reserved": {
                            "type": "boolean",
                            "description": "Whether to use a reserved bot from the pool",
                            "default": True
                        }
                    },
                    "required": ["meeting_url"]
                }
            ),
            Tool(
                name="leave_meeting",
                description="Make the bot leave a meeting",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "bot_id": {
                            "type": "string",
                            "description": "The bot ID to remove from the meeting"
                        }
                    },
                    "required": ["bot_id"]
                }
            ),
            Tool(
                name="get_meeting_data",
                description="Get transcription and recording data from a meeting",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "bot_id": {
                            "type": "string",
                            "description": "The bot ID to get data for"
                        }
                    },
                    "required": ["bot_id"]
                }
            )
        ]
    
    async def handle_join_meeting(self, arguments: Dict[str, Any]) -> List[TextContent]:
        """Handle joining a meeting."""
        try:
            client = await self.get_client()
            bot_config = get_bot_config()
            
            # Prepare bot parameters according to API specification
            params = {
                "meeting_url": arguments["meeting_url"],
                "bot_name": arguments.get("bot_name") or bot_config.default_bot_name or "Meeting Bot",
                "reserved": arguments.get("reserved", True),
                "recording_mode": arguments.get("recording_mode", "speaker_view"),
                "entry_message": arguments.get("entry_message") or bot_config.default_entry_message or "Hello! This meeting is being recorded.",
                "speech_to_text": {
                    "provider": arguments.get("speech_to_text_provider", "Default")
                }
            }
            
            # Add bot image if configured
            if bot_config.default_bot_image:
                params["bot_image"] = bot_config.default_bot_image
            
            # Add extra config if available
            if bot_config.default_extra:
                params["extra"] = bot_config.default_extra
            
            result = await client.join_meeting(**params)
            
            return [TextContent(
                type="text",
                text=f"✅ Bot successfully joined meeting!\n\n"
                     f"🤖 Bot ID: {result.get('bot_id', 'N/A')}\n"
                     f"👤 Bot Name: {params['bot_name']}\n"
                     f"📹 Recording Mode: {params['recording_mode']}\n"
                     f"🎤 Speech Provider: {params['speech_to_text']['provider']}\n"
                     f"🔒 Reserved: {params['reserved']}\n"
                     f"💬 Entry Message: {params['entry_message']}\n\n"
                     f"📊 Full Response: {result}"
            )]
            
        except Exception as e:
            error_msg = str(e)
            if "NoWebhookSet" in error_msg:
                return [TextContent(
                    type="text",
                    text=f"❌ **Webhook Configuration Required**\n\n"
                         f"The Meeting BaaS API requires a webhook URL to be configured. Please:\n\n"
                         f"1. **Log into your Meeting BaaS dashboard**\n"
                         f"2. **Configure a webhook URL in your account settings**\n"
                         f"3. **Try joining the meeting again**\n\n"
                         f"🔗 Visit: https://meetingbaas.com/dashboard\n\n"
                         f"📧 Or contact Meeting BaaS support for webhook setup assistance.\n\n"
                         f"**Error details:** {error_msg}"
                )]
            elif "InternalError" in error_msg:
                return [TextContent(
                    type="text",
                    text=f"❌ **Account Configuration Issue**\n\n"
                         f"The Meeting BaaS API is returning an internal error, which typically indicates:\n\n"
                         f"• **Webhook URL needs to be pre-configured** in your account dashboard\n"
                         f"• **Account permissions** may need to be updated\n"
                         f"• **API key** might need additional setup\n\n"
                         f"**Next steps:**\n"
                         f"1. Check your Meeting BaaS dashboard for webhook settings\n"
                         f"2. Contact Meeting BaaS support about bot creation permissions\n"
                         f"3. Verify your account is fully activated for bot features\n\n"
                         f"🔗 Dashboard: https://meetingbaas.com/dashboard\n"
                         f"📧 Support: contact Meeting BaaS support\n\n"
                         f"**Error details:** {error_msg}"
                )]
            else:
                return [TextContent(
                    type="text",
                    text=f"❌ Error joining meeting: {error_msg}"
                )]
    
    async def handle_leave_meeting(self, arguments: Dict[str, Any]) -> List[TextContent]:
        """Handle leaving a meeting."""
        try:
            client = await self.get_client()
            result = await client.leave_meeting(arguments["bot_id"])
            
            return [TextContent(
                type="text",
                text=f"✅ Bot successfully left meeting!\n\n📊 Result: {result}"
            )]
            
        except Exception as e:
            return [TextContent(
                type="text",
                text=f"❌ Error leaving meeting: {str(e)}"
            )]
    
    async def handle_get_meeting_data(self, arguments: Dict[str, Any]) -> List[TextContent]:
        """Handle getting meeting data."""
        try:
            client = await self.get_client()
            result = await client.get_meeting_data(arguments["bot_id"])
            
            return [TextContent(
                type="text",
                text=f"📊 Meeting Data Retrieved!\n\n{result}"
            )]
            
        except Exception as e:
            return [TextContent(
                type="text",
                text=f"❌ Error getting meeting data: {str(e)}"
            )]
    
    async def cleanup(self):
        """Cleanup resources."""
        if self.client:
            await self.client.close()
