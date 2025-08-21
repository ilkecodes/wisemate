cat > src/utils/formatters.py << 'EOF'
"""Formatting utilities."""

def format_time(seconds: float) -> str:
    """Format seconds to MM:SS format."""
    minutes = int(seconds // 60)
    remaining_seconds = int(seconds % 60)
    return f"{minutes:02d}:{remaining_seconds:02d}"

def format_duration(seconds: float) -> str:
    """Format seconds to human-readable duration."""
    minutes = int(seconds // 60)
    remaining_seconds = int(seconds % 60)
    return f"{minutes}m {remaining_seconds}s"
EOF