from fastapi import APIRouter, HTTPException
from models.schemas import SearchRequest, SearchResponse, VideoResult, Timestamp
from services.embedding_service import EmbeddingService
from services.pinecone_service import PineconeService
from services.llm_service import LLMService
from typing import List, Dict
import logging

logger = logging.getLogger(__name__)
router = APIRouter()

# Initialize services
embedding_service = EmbeddingService()
pinecone_service = PineconeService()
llm_service = LLMService()

@router.post("/search", response_model=SearchResponse)
async def search_videos(request: SearchRequest):
    """Search for relevant video segments."""
    try:
        logger.info(f"Search query: {request.query}")
        
        # Generate embedding for query
        query_embedding = embedding_service.generate_embedding(request.query)
        
        # Search Pinecone with more results
        matches = pinecone_service.search(query_embedding, top_k=50)
        
        logger.info(f"Found {len(matches)} total matches from Pinecone")
        
        # Group results by video
        videos_dict = {}
        
        for i, match in enumerate(matches):
            metadata = match.metadata
            video_id = metadata.get('video_id')
            
            if i < 5:  # Log first 5 for debugging
                logger.info(f"Match {i+1}: VideoID={video_id}, Score={match.score}, Timestamp={metadata.get('timestamp_start')}")
            
            if video_id not in videos_dict:
                videos_dict[video_id] = VideoResult(
                    id=video_id,
                    videoId=video_id,
                    title=metadata.get('title', 'Unknown Video'),
                    thumbnail=f"https://img.youtube.com/vi/{video_id}/maxresdefault.jpg",
                    timestamps=[]
                )
            
            # Add timestamp
            timestamp = Timestamp(
                start=int(metadata.get('timestamp_start', 0)),
                text=metadata.get('text', '')[:200]
            )
            
            videos_dict[video_id].timestamps.append(timestamp)
        
        # Convert to list and limit results
        results = list(videos_dict.values())
        
        logger.info(f"Grouped into {len(results)} unique videos")
        logger.info(f"Video IDs: {[v.videoId for v in results[:5]]}")
        
        return SearchResponse(
            results=results,
            total=len(results)
        )
        
    except Exception as e:
        logger.error(f"Search error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}
