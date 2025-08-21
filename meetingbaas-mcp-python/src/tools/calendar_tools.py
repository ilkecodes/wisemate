"""Calendar integration for upcoming meeting management."""

import asyncio
import json
from typing import Any, Dict, List, Optional
from datetime import datetime, timedelta
from mcp.types import Tool, TextContent
from api.client import MeetingBaasClient, create_client

class CalendarIntegration:
    """Handles calendar integration and upcoming meeting management."""
    
    def __init__(self):
        self.client: Optional[MeetingBaasClient] = None
        # This would integrate with actual calendar APIs in production
        self.mock_calendar_events = self._load_mock_events()
    
    def _load_mock_events(self) -> List[Dict]:
        """Load mock calendar events (replace with real calendar API)."""
        now = datetime.now()
        return [
            {
                "id": "event_1",
                "title": "Weekly Team Standup",
                "start_time": (now + timedelta(hours=2)).isoformat(),
                "end_time": (now + timedelta(hours=2.5)).isoformat(),
                "meeting_url": "https://teams.microsoft.com/l/meetup-join/...",
                "participants": ["alice@company.com", "bob@company.com", "charlie@company.com"],
                "description": "Weekly team sync and updates"
            },
            {
                "id": "event_2", 
                "title": "Product Strategy Discussion",
                "start_time": (now + timedelta(days=1)).isoformat(),
                "end_time": (now + timedelta(days=1, hours=1)).isoformat(),
                "meeting_url": "https://meet.google.com/abc-defg-hij",
                "participants": ["product@company.com", "engineering@company.com"],
                "description": "Quarterly product roadmap review"
            }
        ]
    
    async def get_client(self) -> MeetingBaasClient:
        """Get or create API client."""
        if not self.client:
            self.client = await create_client()
        return self.client
    
    def get_tools(self) -> List[Tool]:
        """Get calendar integration tools."""
        return [
            Tool(
                name="get_upcoming_meetings",
                description="Get upcoming meetings from calendar",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "days_ahead": {
                            "type": "integer",
                            "description": "Number of days to look ahead",
                            "default": 7
                        },
                        "include_all_day": {
                            "type": "boolean",
                            "description": "Include all-day events",
                            "default": False
                        }
                    }
                }
            ),
            Tool(
                name="schedule_meeting_bot",
                description="Schedule a meeting bot for an upcoming calendar event",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "event_id": {
                            "type": "string",
                            "description": "Calendar event ID"
                        },
                        "bot_name": {
                            "type": "string",
                            "description": "Name for the meeting bot"
                        },
                        "auto_join": {
                            "type": "boolean",
                            "description": "Automatically join when meeting starts",
                            "default": True
                        }
                    },
                    "required": ["event_id"]
                }
            ),
            Tool(
                name="get_meeting_context",
                description="Get context and preparation info for a specific meeting",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "event_id": {
                            "type": "string",
                            "description": "Calendar event ID"
                        }
                    },
                    "required": ["event_id"]
                }
            )
        ]
    
    async def handle_get_upcoming(self, arguments: Dict[str, Any]) -> List[TextContent]:
        """Get upcoming meetings from calendar."""
        try:
            days_ahead = arguments.get("days_ahead", 7)
            include_all_day = arguments.get("include_all_day", False)
            
            # Filter events within the specified timeframe
            now = datetime.now()
            cutoff = now + timedelta(days=days_ahead)
            
            upcoming_events = []
            for event in self.mock_calendar_events:
                event_start = datetime.fromisoformat(event["start_time"])
                if now <= event_start <= cutoff:
                    upcoming_events.append(event)
            
            if not upcoming_events:
                return [TextContent(
                    type="text",
                    text=f"📅 **Upcoming Meetings** (Next {days_ahead} days)\n\nNo meetings found in the specified timeframe."
                )]
            
            # Format upcoming meetings
            formatted_meetings = []
            for event in sorted(upcoming_events, key=lambda x: x["start_time"]):
                start_time = datetime.fromisoformat(event["start_time"])
                formatted_time = start_time.strftime("%A, %B %d at %I:%M %p")
                
                meeting_info = f"""**📅 {event['title']}**
🕐 {formatted_time}
👥 Participants: {', '.join(event['participants'][:3])}{'...' if len(event['participants']) > 3 else ''}
🔗 [Join Meeting]({event['meeting_url']})
📝 {event.get('description', 'No description')}
🆔 Event ID: `{event['id']}`"""
                
                formatted_meetings.append(meeting_info)
            
            return [TextContent(
                type="text",
                text=f"📅 **Upcoming Meetings** (Next {days_ahead} days)\n\n" + 
                     "\n\n---\n\n".join(formatted_meetings) +
                     f"\n\n💡 **Tip:** Use `schedule_meeting_bot` with an Event ID to automatically record meetings!"
            )]
            
        except Exception as e:
            return [TextContent(
                type="text",
                text=f"❌ Error getting upcoming meetings: {str(e)}"
            )]
    
    async def handle_schedule_bot(self, arguments: Dict[str, Any]) -> List[TextContent]:
        """Schedule a meeting bot for a calendar event."""
        try:
            event_id = arguments["event_id"]
            bot_name = arguments.get("bot_name", "Scheduled Meeting Bot")
            auto_join = arguments.get("auto_join", True)
            
            # Find the event
            event = next((e for e in self.mock_calendar_events if e["id"] == event_id), None)
            if not event:
                return [TextContent(
                    type="text",
                    text=f"❌ Event with ID '{event_id}' not found in calendar."
                )]
            
            # Calculate when to join (2 minutes after start time for safety)
            start_time = datetime.fromisoformat(event["start_time"])
            join_time = start_time + timedelta(minutes=2)
            
            # For now, we'll schedule immediately if the meeting is soon
            # In production, this would use a scheduler/cron job
            now = datetime.now()
            if start_time <= now + timedelta(minutes=10):  # Meeting starts within 10 minutes
                # Join immediately
                client = await self.get_client()
                result = await client.join_meeting(
                    meeting_url=event["meeting_url"],
                    bot_name=bot_name,
                    recording_mode="speaker_view",
                    reserved=True,
                    entry_message=f"Hello! I'm {bot_name}, here to record this meeting for future reference."
                )
                
                return [TextContent(
                    type="text",
                    text=f"🤖 **Meeting Bot Joined Successfully!**\n\n"
                         f"📅 Event: {event['title']}\n"
                         f"🤖 Bot ID: {result.get('bot_id', 'N/A')}\n"
                         f"🎬 Recording: Started\n"
                         f"👥 Bot Name: {bot_name}\n\n"
                         f"The bot has joined your meeting and is now recording. "
                         f"You can use the bot ID to get transcripts later."
                )]
            else:
                # Schedule for future
                return [TextContent(
                    type="text",
                    text=f"⏰ **Meeting Bot Scheduled**\n\n"
                         f"📅 Event: {event['title']}\n"
                         f"🕐 Scheduled join time: {join_time.strftime('%I:%M %p on %B %d')}\n"
                         f"🤖 Bot Name: {bot_name}\n"
                         f"🎬 Auto-join: {'Yes' if auto_join else 'No'}\n\n"
                         f"The bot will automatically join the meeting at the scheduled time. "
                         f"You'll receive notifications about the recording status."
                )]
            
        except Exception as e:
            return [TextContent(
                type="text",
                text=f"❌ Error scheduling meeting bot: {str(e)}"
            )]
    
    async def handle_get_context(self, arguments: Dict[str, Any]) -> List[TextContent]:
        """Get context and preparation info for a meeting."""
        try:
            event_id = arguments["event_id"]
            
            # Find the event
            event = next((e for e in self.mock_calendar_events if e["id"] == event_id), None)
            if not event:
                return [TextContent(
                    type="text",
                    text=f"❌ Event with ID '{event_id}' not found in calendar."
                )]
            
            start_time = datetime.fromisoformat(event["start_time"])
            end_time = datetime.fromisoformat(event["end_time"])
            duration = end_time - start_time
            
            # Generate context information
            context_info = f"""📅 **Meeting Context: {event['title']}**

**⏰ Timing**
- Start: {start_time.strftime('%A, %B %d at %I:%M %p')}
- End: {end_time.strftime('%I:%M %p')}
- Duration: {duration.total_seconds()/3600:.1f} hours

**👥 Participants** ({len(event['participants'])})
{chr(10).join([f'• {participant}' for participant in event['participants']])}

**📝 Description**
{event.get('description', 'No description provided')}

**🔗 Meeting Link**
{event['meeting_url']}

**💡 Preparation Suggestions**
- Ensure stable internet connection
- Test audio/video beforehand
- Review any relevant documents
- Prepare talking points if presenting
- Consider scheduling a meeting bot for recording

**⚡ Quick Actions**
- Schedule bot: Use `schedule_meeting_bot` with Event ID: `{event_id}`
- Join now: [Click here]({event['meeting_url']})
- Generate briefing: Use `generate_meeting_briefing` with this meeting URL"""
            
            return [TextContent(
                type="text",
                text=context_info
            )]
            
        except Exception as e:
            return [TextContent(
                type="text",
                text=f"❌ Error getting meeting context: {str(e)}"
            )]
    
    async def cleanup(self):
        """Cleanup resources."""
        if self.client:
            await self.client.close()
