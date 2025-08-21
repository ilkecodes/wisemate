cat > src/tools/transcript.py << 'EOF'
"""Transcript management tools."""

from typing import Any, Dict, List
from ..api.client import create_client
from ..utils.auth import create_valid_session
from ..utils.formatters import format_duration

async def get_meeting_transcript_tool(bot_id: str, **context) -> str:
    """Get a meeting transcript with speaker names and content grouped by speaker."""
    
    session = context.get('session')
    valid_session = create_valid_session(session)
    
    if not valid_session:
        return "Authentication failed. Please configure your API key."
    
    try:
        client = await create_client(valid_session)
        response = await client.get_meeting_data(bot_id)
        await client.close()
        
        # Extract meeting information
        bot_data = response.get('bot_data', {})
        if not bot_data:
            return "Error: Invalid response structure from API."
        
        bot_info = bot_data.get('bot', {})
        meeting_name = bot_info.get('bot_name', 'Unknown Meeting')
        duration = response.get('duration', 0)
        
        # Extract transcripts
        transcripts = bot_data.get('transcripts', [])
        
        if not transcripts:
            formatted_duration = format_duration(duration)
            return f'Meeting "{meeting_name}" has a recording ({formatted_duration}), but no transcript segments are available.'
        
        # Group text by speaker
        speaker_texts: Dict[str, List[str]] = {}
        
        for segment in transcripts:
            speaker = segment.get('speaker', 'Unknown Speaker')
            words = segment.get('words', [])
            
            if not words:
                continue
            
            text = ' '.join(word.get('text', '') for word in words).strip()
            if not text:
                continue
            
            if speaker not in speaker_texts:
                speaker_texts[speaker] = []
            
            speaker_texts[speaker].append(text)
        
        if not speaker_texts:
            formatted_duration = format_duration(duration)
            return f'Meeting "{meeting_name}" has a recording ({formatted_duration}), but could not extract readable transcript.'
        
        # Combine text by speaker
        combined_by_speaker = []
        for speaker, texts in speaker_texts.items():
            combined_text = ' '.join(texts)
            combined_by_speaker.append(f"{speaker}: {combined_text}")
        
        # Format the transcript
        formatted_transcript = '\n\n'.join(combined_by_speaker)
        formatted_duration = format_duration(duration)
        header = f'Meeting: "{meeting_name}"\nDuration: {formatted_duration}\nTranscript:\n\n'
        
        return header + formatted_transcript
        
    except Exception as e:
        return f"Error getting transcript: {str(e)}"
EOF