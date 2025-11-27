import os
import json
import time
from typing import List, Dict, Tuple
from youtube_transcript_api import YouTubeTranscriptApi
from services.embedding_service import EmbeddingService
from services.pinecone_service import PineconeService
from config import get_settings
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class VideoIngestion:
    def __init__(self):
        self.embedding_service = EmbeddingService()
        self.pinecone_service = PineconeService()
        self.settings = get_settings()
    
    def get_transcript(self, video_id: str) -> List[Dict]:
        """Fetch transcript for a YouTube video."""
        try:
            # Create an instance and get transcript list
            api = YouTubeTranscriptApi()
            transcript_list = api.list(video_id)
            
            # Find and fetch English transcript
            for transcript in transcript_list:
                if transcript.language_code == 'en':
                    fetched = transcript.fetch()
                    # Convert to list of dicts
                    result = []
                    for item in fetched:
                        result.append({
                            'text': item.text,
                            'start': item.start,
                            'duration': item.duration
                        })
                    logger.info(f"Successfully fetched transcript for video: {video_id}")
                    return result
            
            # If no English found, get the first available
            if transcript_list:
                fetched = transcript_list[0].fetch()
                result = []
                for item in fetched:
                    result.append({
                        'text': item.text,
                        'start': item.start,
                        'duration': item.duration
                    })
                logger.info(f"Successfully fetched transcript for video: {video_id}")
                return result
            
            logger.error(f"No transcripts available for {video_id}")
            return []
            
        except Exception as e:
            logger.error(f"Error fetching transcript for {video_id}: {e}")
            return []
    
    def chunk_transcript(self, transcript: List[Dict], chunk_duration: int = 60) -> List[Dict]:
        """Chunk transcript into segments based on duration."""
        chunks = []
        current_chunk = {
            'text': '',
            'start': 0,
            'end': 0,
            'entries': []
        }
        
        for entry in transcript:
            if current_chunk['entries'] and (entry['start'] - current_chunk['start']) >= chunk_duration:
                chunks.append(current_chunk)
                current_chunk = {
                    'text': '',
                    'start': entry['start'],
                    'end': entry['start'] + entry.get('duration', 0),
                    'entries': []
                }
            
            if not current_chunk['entries']:
                current_chunk['start'] = entry['start']
            
            current_chunk['text'] += ' ' + entry['text']
            current_chunk['end'] = entry['start'] + entry.get('duration', 0)
            current_chunk['entries'].append(entry)
        
        if current_chunk['entries']:
            chunks.append(current_chunk)
        
        logger.info(f"Created {len(chunks)} chunks from transcript")
        return chunks
    
    def ingest_video(self, video_id: str, video_title: str, chunk_duration: int = 60):
        """Ingest a single video: fetch transcript, chunk it, generate embeddings, upload to Pinecone."""
        logger.info(f"Starting ingestion for video: {video_title} ({video_id})")
        
        transcript = self.get_transcript(video_id)
        if not transcript:
            logger.error(f"No transcript available for {video_id}")
            return
        
        chunks = self.chunk_transcript(transcript, chunk_duration)
        vectors = []
        
        for i, chunk in enumerate(chunks):
            try:
                embedding = self.embedding_service.generate_embedding(chunk['text'])
                
                vector = {
                    'id': f"{video_id}_{int(chunk['start'])}",
                    'values': embedding,
                    'metadata': {
                        'video_id': video_id,
                        'title': video_title,
                        'text': chunk['text'][:1000],
                        'timestamp_start': int(chunk['start']),
                        'timestamp_end': int(chunk['end']),
                        'chunk_index': i
                    }
                }
                vectors.append(vector)
                
                if (i + 1) % 10 == 0:
                    logger.info(f"Processed {i + 1}/{len(chunks)} chunks")
                
                time.sleep(0.1)
                
            except Exception as e:
                logger.error(f"Error processing chunk {i} for {video_id}: {e}")
                continue
        
        batch_size = 100
        for i in range(0, len(vectors), batch_size):
            batch = vectors[i:i + batch_size]
            try:
                self.pinecone_service.upsert(batch)
                logger.info(f"Uploaded batch {i//batch_size + 1}/{(len(vectors)-1)//batch_size + 1}")
            except Exception as e:
                logger.error(f"Error uploading batch to Pinecone: {e}")
        
        logger.info(f"Completed ingestion for {video_title}: {len(vectors)} vectors uploaded")


def main():
    """Main function to run the ingestion."""
    ingestion = VideoIngestion()
    
    with open('all_leon_videos.json', 'r', encoding='utf-8') as f:
        all_videos = json.load(f)
    
    test_videos = all_videos
    
    logger.info(f"TEST MODE: Processing only {len(test_videos)} videos out of {len(all_videos)} total")
    logger.info(f"Videos to process: {[v[1] for v in test_videos]}\n")
    
    for i, (video_id, title) in enumerate(test_videos, 1):
        logger.info(f"\n{'='*60}")
        logger.info(f"Processing video {i}/{len(test_videos)}")
        logger.info(f"{'='*60}\n")
        
        try:
            ingestion.ingest_video(video_id, title, chunk_duration=60)
            time.sleep(2)
        except Exception as e:
            logger.error(f"Failed to ingest video {video_id}: {e}")
            continue
    
    logger.info(f"\n{'='*60}")
    logger.info(f"TEST INGESTION COMPLETE!")
    logger.info(f"Processed {len(test_videos)} videos")
    logger.info(f"To process all {len(all_videos)} videos, change test_videos = all_videos[:5] to test_videos = all_videos")
    logger.info(f"{'='*60}\n")


if __name__ == "__main__":
    main()