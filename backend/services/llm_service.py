from anthropic import Anthropic
from config import get_settings
from typing import List, Dict
import logging

logger = logging.getLogger(__name__)

class LLMService:
    def __init__(self):
        settings = get_settings()
        if settings.anthropic_api_key:
            self.client = Anthropic(api_key=settings.anthropic_api_key)
            self.model = "claude-sonnet-4-20250514"
        else:
            self.client = None
    
    def format_results(self, query: str, matches: List[Dict]) -> str:
        """Use Claude to format search results naturally."""
        if not self.client:
            return ""
        
        context = self._build_context(matches)
        
        prompt = f"""Given this search query: "{query}"

Here are relevant video segments found:
{context}

Please provide a helpful response that:
1. Summarizes the most relevant information
2. Maintains the video titles and timestamps
3. Is conversational and helpful

Keep your response concise and focused on answering the user's query."""

        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=1000,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )
            return response.content[0].text
        except Exception as e:
            logger.error(f"Error with LLM service: {e}")
            return ""
    
    def _build_context(self, matches: List[Dict]) -> str:
        """Build context string from Pinecone matches."""
        context_parts = []
        for i, match in enumerate(matches, 1):
            metadata = match.get('metadata', {})
            context_parts.append(
                f"{i}. Video: {metadata.get('title', 'Unknown')}\n"
                f"   Timestamp: {metadata.get('timestamp_start', 0)}s\n"
                f"   Content: {metadata.get('text', 'No text available')}\n"
            )
        return "\n".join(context_parts)