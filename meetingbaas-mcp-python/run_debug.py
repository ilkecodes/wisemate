#!/usr/bin/env python3
"""Debug version of Meeting BaaS MCP Server."""

import asyncio
import sys
import traceback
from pathlib import Path

# Add src to Python path
src_path = Path(__file__).parent / "src"
sys.path.insert(0, str(src_path))

from mcp.server import Server
from mcp.server.stdio import stdio_server
from tools.meeting_tools import MeetingTools
from config import config

async def main():
    """Run the debug MCP server."""
    print(f"🚀 Starting DEBUG Meeting BaaS MCP Server...", file=sys.stderr)
    print(f"🔧 Environment: {config.environment}", file=sys.stderr)
    
    try:
        # Initialize basic tools only
        print("📦 Initializing meeting tools...", file=sys.stderr)
        meeting_tools = MeetingTools()
        
        print("✅ Meeting tools initialized successfully!", file=sys.stderr)
        
        # Create server
        server = Server("meetingbaas-debug-mcp")
        
        @server.list_tools()
        async def list_tools() -> list:
            """List available tools."""
            print("🔧 list_tools() called", file=sys.stderr)
            tools = meeting_tools.get_tools()
            print(f"🔧 Returning {len(tools)} tools", file=sys.stderr)
            return tools
        
        @server.call_tool()
        async def call_tool(name: str, arguments: dict) -> list:
            """Handle tool calls."""
            print(f"🔧 call_tool() called with name: {name}", file=sys.stderr)
            
            try:
                if name == "join_meeting":
                    return await meeting_tools.handle_join_meeting(arguments)
                elif name == "leave_meeting":
                    return await meeting_tools.handle_leave_meeting(arguments)
                elif name == "get_meeting_data":
                    return await meeting_tools.handle_get_meeting_data(arguments)
                else:
                    raise ValueError(f"Unknown tool: {name}")
                    
            except Exception as e:
                print(f"❌ Error in call_tool: {e}", file=sys.stderr)
                print(f"❌ Traceback: {traceback.format_exc()}", file=sys.stderr)
                raise
        
        print("🌐 Starting stdio server...", file=sys.stderr)
        async with stdio_server() as (read_stream, write_stream):
            print("✅ Server ready for connections!", file=sys.stderr)
            await server.run(
                read_stream,
                write_stream,
                server.create_initialization_options()
            )
            
    except KeyboardInterrupt:
        print("👋 Debug server stopped by user", file=sys.stderr)
    except Exception as e:
        print(f"❌ Server error: {e}", file=sys.stderr)
        print(f"❌ Full traceback: {traceback.format_exc()}", file=sys.stderr)
    finally:
        print("🧹 Cleaning up...", file=sys.stderr)
        try:
            await meeting_tools.cleanup()
        except:
            pass

if __name__ == "__main__":
    asyncio.run(main())
