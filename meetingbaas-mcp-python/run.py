#!/usr/bin/env python3
"""Meeting BaaS MCP Server - Enhanced with transcript processing and RAG briefings."""

import asyncio
import sys
import os
from pathlib import Path

# Add src to Python path
src_path = Path(__file__).parent / "src"
sys.path.insert(0, str(src_path))

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import CallToolRequest, ListToolsRequest
from tools.meeting_tools import MeetingTools
from tools.transcript_tools import TranscriptProcessor
from tools.rag_tools import RAGBriefingSystem
from tools.calendar_tools import CalendarIntegration
from config import config

async def main():
    """Run the enhanced MCP server."""
    print(f"🚀 Starting Enhanced Meeting BaaS MCP Server...", file=sys.stderr)
    print(f"🔧 Environment: {config.environment}", file=sys.stderr)
    print(f"🌐 API Base URL: {config.baas_url or 'Default'}", file=sys.stderr)
    
    # Initialize all tool systems
    meeting_tools = MeetingTools()
    transcript_processor = TranscriptProcessor()
    rag_system = RAGBriefingSystem()
    calendar_integration = CalendarIntegration()
    
    # Create server
    server = Server("meetingbaas-enhanced-mcp")
    
    @server.list_tools()
    async def list_tools() -> list:
        """List all available tools."""
        tools = []
        tools.extend(meeting_tools.get_tools())
        tools.extend(transcript_processor.get_tools())
        tools.extend(rag_system.get_tools())
        tools.extend(calendar_integration.get_tools())
        return tools
    
    @server.call_tool()
    async def call_tool(name: str, arguments: dict) -> list:
        """Handle tool calls for all systems."""
        
        # Meeting management tools
        if name == "join_meeting":
            return await meeting_tools.handle_join_meeting(arguments)
        elif name == "leave_meeting":
            return await meeting_tools.handle_leave_meeting(arguments)
        elif name == "get_meeting_data":
            return await meeting_tools.handle_get_meeting_data(arguments)
        
        # Transcript processing tools
        elif name == "get_meeting_transcript":
            return await transcript_processor.handle_get_transcript(arguments)
        elif name == "generate_meeting_notes":
            return await transcript_processor.handle_generate_notes(arguments)
        elif name == "search_transcripts":
            return await transcript_processor.handle_search_transcripts(arguments)
        
        # RAG briefing tools
        elif name == "generate_meeting_briefing":
            return await rag_system.handle_generate_briefing(arguments)
        elif name == "add_context_document":
            return await rag_system.handle_add_document(arguments)
        elif name == "search_knowledge_base":
            return await rag_system.handle_search_knowledge(arguments)
        
        # Calendar integration tools
        elif name == "get_upcoming_meetings":
            return await calendar_integration.handle_get_upcoming(arguments)
        elif name == "schedule_meeting_bot":
            return await calendar_integration.handle_schedule_bot(arguments)
        elif name == "get_meeting_context":
            return await calendar_integration.handle_get_context(arguments)
        
        else:
            raise ValueError(f"Unknown tool: {name}")
    
    try:
        async with stdio_server() as (read_stream, write_stream):
            await server.run(
                read_stream,
                write_stream,
                server.create_initialization_options()
            )
    except KeyboardInterrupt:
        print("👋 Enhanced server stopped by user", file=sys.stderr)
    except Exception as e:
        print(f"❌ Server error: {e}", file=sys.stderr)
    finally:
        # Cleanup all systems
        await meeting_tools.cleanup()
        await transcript_processor.cleanup()
        await rag_system.cleanup()
        await calendar_integration.cleanup()

if __name__ == "__main__":
    asyncio.run(main())
