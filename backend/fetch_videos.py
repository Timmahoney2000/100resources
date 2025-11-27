import os
import json
import requests
from config import get_settings
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class YouTubeVideoFetcher:
    def __init__(self):
        settings = get_settings()
        self.api_key = settings.youtube_api_key
        self.base_url = "https://www.googleapis.com/youtube/v3"
    
    def get_channel_id(self, channel_handle: str) -> str:
        """Get channel ID from channel handle."""
        # Remove @ if present
        handle = channel_handle.replace('@', '')
        
        url = f"{self.base_url}/search"
        params = {
            'part': 'snippet',
            'q': handle,
            'type': 'channel',
            'key': self.api_key
        }
        
        response = requests.get(url, params=params)
        data = response.json()
        
        if 'items' in data and len(data['items']) > 0:
            channel_id = data['items'][0]['snippet']['channelId']
            logger.info(f"Found channel ID: {channel_id}")
            return channel_id
        else:
            raise Exception("Channel not found")
    
    def get_all_videos(self, channel_id: str, max_results: int = 500) -> list:
        """Fetch all videos from a channel."""
        videos = []
        next_page_token = None
        
        while len(videos) < max_results:
            url = f"{self.base_url}/search"
            params = {
                'part': 'snippet',
                'channelId': channel_id,
                'type': 'video',
                'maxResults': 50,
                'order': 'date',
                'key': self.api_key
            }
            
            if next_page_token:
                params['pageToken'] = next_page_token
            
            response = requests.get(url, params=params)
            data = response.json()
            
            if 'items' not in data:
                break
            
            for item in data['items']:
                video_id = item['id']['videoId']
                title = item['snippet']['title']
                videos.append([video_id, title])
                logger.info(f"Found: {title}")
            
            next_page_token = data.get('nextPageToken')
            if not next_page_token:
                break
        
        logger.info(f"Total videos found: {len(videos)}")
        return videos
    
    def get_playlist_videos(self, playlist_id: str) -> list:
        """Fetch all videos from a specific playlist."""
        videos = []
        next_page_token = None
        
        while True:
            url = f"{self.base_url}/playlistItems"
            params = {
                'part': 'snippet',
                'playlistId': playlist_id,
                'maxResults': 50,
                'key': self.api_key
            }
            
            if next_page_token:
                params['pageToken'] = next_page_token
            
            response = requests.get(url, params=params)
            data = response.json()
            
            if 'items' not in data:
                break
            
            for item in data['items']:
                video_id = item['snippet']['resourceId']['videoId']
                title = item['snippet']['title']
                videos.append([video_id, title])
                logger.info(f"Found: {title}")
            
            next_page_token = data.get('nextPageToken')
            if not next_page_token:
                break
        
        logger.info(f"Total videos in playlist: {len(videos)}")
        return videos
    
    def save_to_file(self, videos: list, filename: str = 'video_list.json'):
        """Save video list to JSON file."""
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(videos, f, indent=2, ensure_ascii=False)
        logger.info(f"Saved {len(videos)} videos to {filename}")


def main():
    fetcher = YouTubeVideoFetcher()
    
    # Leon's 3 playlists
    playlist_ids = [
        'PLBf-QcbaigsJysJ-KFZvLGJvvW-3sfk1S',  # Playlist 1
        'PLBf-QcbaigsKwq3k2YEBQS17xUwfOA3O3',  # Playlist 2
        'PLBf-QcbaigsJmwKnDgm990KBo-dI5BVA2'   # Playlist 3
    ]
    
    all_videos = []
    seen_video_ids = set()
    
    for i, playlist_id in enumerate(playlist_ids, 1):
        try:
            logger.info(f"\n{'='*60}")
            logger.info(f"Fetching playlist {i}/3: {playlist_id}")
            logger.info(f"{'='*60}\n")
            
            videos = fetcher.get_playlist_videos(playlist_id)
            
            # Remove duplicates
            for video in videos:
                if video[0] not in seen_video_ids:
                    all_videos.append(video)
                    seen_video_ids.add(video[0])
            
            logger.info(f"Added {len(videos)} videos from playlist {i}")
            
        except Exception as e:
            logger.error(f"Error fetching playlist {playlist_id}: {e}")
    
    logger.info(f"\n{'='*60}")
    logger.info(f"Total unique videos from all playlists: {len(all_videos)}")
    logger.info(f"{'='*60}\n")
    
    fetcher.save_to_file(all_videos, 'all_leon_videos.json')


if __name__ == "__main__":
    main()