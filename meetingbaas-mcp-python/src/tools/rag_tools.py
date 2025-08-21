"""RAG (Retrieval-Augmented Generation) system for meeting briefings."""

import asyncio
import json
import os
from typing import Any, Dict, List, Optional
from datetime import datetime, timedelta
from pathlib import Path
import sqlite3
from mcp.types import Tool, TextContent
from api.client import MeetingBaasClient, create_client

class RAGBriefingSystem:
    """Handles knowledge management and pre-meeting briefings."""
    
    def __init__(self):
        self.client: Optional[MeetingBaasClient] = None
        self.db_path = Path("knowledge_base.db")
        self._init_database()
    
    def _init_database(self):
        """Initialize the knowledge base database."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Create tables for knowledge management
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            source_type TEXT NOT NULL,
            source_url TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            metadata TEXT
        )
        ''')
        
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS meeting_context (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            meeting_id TEXT NOT NULL,
            bot_id TEXT,
            meeting_url TEXT,
            title TEXT,
            participants TEXT,
            transcript TEXT,
            summary TEXT,
            action_items TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        ''')
        
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS briefing_cache (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            meeting_identifier TEXT UNIQUE,
            briefing_content TEXT,
            generated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            expires_at TIMESTAMP
        )
        ''')
        
        conn.commit()
        conn.close()
    
    async def get_client(self) -> MeetingBaasClient:
        """Get or create API client."""
        if not self.client:
            self.client = await create_client()
        return self.client
    
    def get_tools(self) -> List[Tool]:
        """Get RAG and briefing tools."""
        return [
            Tool(
                name="generate_meeting_briefing",
                description="Generate a comprehensive pre-meeting briefing using RAG",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "meeting_url": {
                            "type": "string",
                            "description": "The upcoming meeting URL"
                        },
                        "meeting_title": {
                            "type": "string",
                            "description": "Meeting title or subject"
                        },
                        "participants": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "List of expected participants"
                        },
                        "meeting_time": {
                            "type": "string",
                            "description": "Meeting time (ISO format or natural language)"
                        }
                    },
                    "required": ["meeting_url"]
                }
            ),
            Tool(
                name="add_context_document",
                description="Add a document to the knowledge base for future briefings",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "title": {
                            "type": "string",
                            "description": "Document title"
                        },
                        "content": {
                            "type": "string",
                            "description": "Document content"
                        },
                        "source_type": {
                            "type": "string",
                            "enum": ["email", "document", "meeting_notes", "calendar_event", "other"],
                            "description": "Type of document source"
                        },
                        "source_url": {
                            "type": "string",
                            "description": "Source URL if applicable"
                        },
                        "metadata": {
                            "type": "object",
                            "description": "Additional metadata as JSON"
                        }
                    },
                    "required": ["title", "content", "source_type"]
                }
            ),
            Tool(
                name="search_knowledge_base",
                description="Search through the knowledge base for relevant information",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "Search query"
                        },
                        "source_types": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "Filter by source types"
                        },
                        "limit": {
                            "type": "integer",
                            "description": "Maximum number of results",
                            "default": 10
                        }
                    },
                    "required": ["query"]
                }
            )
        ]
    
    async def handle_generate_briefing(self, arguments: Dict[str, Any]) -> List[TextContent]:
        """Generate a comprehensive pre-meeting briefing."""
        try:
            meeting_url = arguments["meeting_url"]
            meeting_title = arguments.get("meeting_title", "Upcoming Meeting")
            participants = arguments.get("participants", [])
            meeting_time = arguments.get("meeting_time", "Soon")
            
            # Check for cached briefing
            cached_briefing = self._get_cached_briefing(meeting_url)
            if cached_briefing:
                return [TextContent(
                    type="text",
                    text=f"�� **Cached Meeting Briefing**\n\n{cached_briefing}"
                )]
            
            # Generate new briefing
            briefing_content = await self._generate_comprehensive_briefing(
                meeting_url, meeting_title, participants, meeting_time
            )
            
            # Cache the briefing
            self._cache_briefing(meeting_url, briefing_content)
            
            return [TextContent(
                type="text",
                text=f"📋 **Pre-Meeting Briefing**\n\n{briefing_content}"
            )]
            
        except Exception as e:
            return [TextContent(
                type="text",
                text=f"❌ Error generating briefing: {str(e)}"
            )]
    
    async def handle_add_document(self, arguments: Dict[str, Any]) -> List[TextContent]:
        """Add a document to the knowledge base."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
            INSERT INTO documents (title, content, source_type, source_url, metadata)
            VALUES (?, ?, ?, ?, ?)
            ''', (
                arguments["title"],
                arguments["content"],
                arguments["source_type"],
                arguments.get("source_url"),
                json.dumps(arguments.get("metadata", {}))
            ))
            
            doc_id = cursor.lastrowid
            conn.commit()
            conn.close()
            
            return [TextContent(
                type="text",
                text=f"✅ **Document Added to Knowledge Base**\n\n"
                     f"📄 Title: {arguments['title']}\n"
                     f"🔖 Type: {arguments['source_type']}\n"
                     f"🆔 Document ID: {doc_id}\n"
                     f"📊 Content length: {len(arguments['content'])} characters\n\n"
                     f"This document will now be included in future meeting briefings."
            )]
            
        except Exception as e:
            return [TextContent(
                type="text",
                text=f"❌ Error adding document: {str(e)}"
            )]
    
    async def handle_search_knowledge(self, arguments: Dict[str, Any]) -> List[TextContent]:
        """Search the knowledge base."""
        try:
            results = self._search_documents(
                arguments["query"],
                arguments.get("source_types", []),
                arguments.get("limit", 10)
            )
            
            if not results:
                return [TextContent(
                    type="text",
                    text=f"🔍 **Search Results**\n\nNo documents found for query: '{arguments['query']}'"
                )]
            
            formatted_results = []
            for doc in results:
                formatted_results.append(
                    f"📄 **{doc['title']}** ({doc['source_type']})\n"
                    f"📅 {doc['created_at']}\n"
                    f"📝 {doc['content'][:200]}{'...' if len(doc['content']) > 200 else ''}\n"
                )
            
            return [TextContent(
                type="text",
                text=f"🔍 **Search Results** ({len(results)} found)\n\n" + 
                     "\n---\n".join(formatted_results)
            )]
            
        except Exception as e:
            return [TextContent(
                type="text",
                text=f"❌ Error searching knowledge base: {str(e)}"
            )]
    
    async def _generate_comprehensive_briefing(self, meeting_url: str, title: str, 
                                             participants: List[str], meeting_time: str) -> str:
        """Generate a comprehensive briefing using RAG."""
        
        # 1. Search for relevant documents
        search_terms = [title] + participants + [meeting_url]
        relevant_docs = []
        
        for term in search_terms:
            if term:
                docs = self._search_documents(term, limit=5)
                relevant_docs.extend(docs)
        
        # 2. Get previous meeting context
        previous_meetings = self._get_previous_meeting_context(participants)
        
        # 3. Generate briefing sections
        briefing_sections = []
        
        # Meeting Overview
        briefing_sections.append(f"""**📅 Meeting Overview**
- **Title:** {title}
- **Time:** {meeting_time}
- **URL:** {meeting_url}
- **Participants:** {', '.join(participants) if participants else 'TBD'}""")
        
        # Relevant Context
        if relevant_docs:
            context_section = "**📚 Relevant Context**\n"
            for doc in relevant_docs[:3]:  # Top 3 relevant docs
                context_section += f"• **{doc['title']}** ({doc['source_type']}): {doc['content'][:150]}...\n"
            briefing_sections.append(context_section)
        
        # Previous Meeting History
        if previous_meetings:
            history_section = "**🕐 Previous Meeting History**\n"
            for meeting in previous_meetings[:2]:  # Last 2 meetings
                meeting_title = meeting.get('title', 'Previous Meeting')
                meeting_summary = meeting.get('summary', 'No summary available')[:100]
                history_section += f"• **{meeting_title}**: {meeting_summary}...\n"
            briefing_sections.append(history_section)
        
        # Suggested Preparation
        briefing_sections.append("""**📝 Suggested Preparation**
- Review relevant documents mentioned above
- Prepare updates on ongoing projects
- Check for any pending action items from previous meetings
- Test your audio/video setup before joining""")
        
        # Quick Actions
        briefing_sections.append(f"""**⚡ Quick Actions**
- Join meeting: [Click here]({meeting_url})
- Need meeting bot? Use: `join_meeting` tool with this URL
- Add notes to knowledge base after meeting""")
        
        return "\n\n".join(briefing_sections)
    
    def _search_documents(self, query: str, source_types: List[str] = None, limit: int = 10) -> List[Dict]:
        """Search documents in the knowledge base."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        sql = '''
        SELECT * FROM documents 
        WHERE (title LIKE ? OR content LIKE ?)
        '''
        params = [f"%{query}%", f"%{query}%"]
        
        if source_types:
            placeholders = ','.join(['?' for _ in source_types])
            sql += f" AND source_type IN ({placeholders})"
            params.extend(source_types)
        
        sql += " ORDER BY created_at DESC LIMIT ?"
        params.append(limit)
        
        cursor.execute(sql, params)
        columns = [description[0] for description in cursor.description]
        results = [dict(zip(columns, row)) for row in cursor.fetchall()]
        
        conn.close()
        return results
    
    def _get_previous_meeting_context(self, participants: List[str]) -> List[Dict]:
        """Get context from previous meetings with similar participants."""
        if not participants:
            return []
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Simple search for meetings with similar participants
        participant_search = '%' + '%'.join(participants[:2]) + '%'  # Search top 2 participants
        
        cursor.execute('''
        SELECT * FROM meeting_context 
        WHERE participants LIKE ?
        ORDER BY created_at DESC LIMIT 5
        ''', (participant_search,))
        
        columns = [description[0] for description in cursor.description]
        results = [dict(zip(columns, row)) for row in cursor.fetchall()]
        
        conn.close()
        return results
    
    def _get_cached_briefing(self, meeting_identifier: str) -> Optional[str]:
        """Get cached briefing if available and not expired."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
        SELECT briefing_content FROM briefing_cache 
        WHERE meeting_identifier = ? AND expires_at > datetime('now')
        ''', (meeting_identifier,))
        
        result = cursor.fetchone()
        conn.close()
        
        return result[0] if result else None
    
    def _cache_briefing(self, meeting_identifier: str, content: str, hours_valid: int = 24):
        """Cache briefing for future use."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        expires_at = datetime.now() + timedelta(hours=hours_valid)
        
        cursor.execute('''
        INSERT OR REPLACE INTO briefing_cache 
        (meeting_identifier, briefing_content, expires_at)
        VALUES (?, ?, ?)
        ''', (meeting_identifier, content, expires_at))
        
        conn.commit()
        conn.close()
    
    async def cleanup(self):
        """Cleanup resources."""
        if self.client:
            await self.client.close()
