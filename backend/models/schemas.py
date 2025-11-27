from pydantic import BaseModel
from typing import List, Optional

class Timestamp(BaseModel):
    start: int
    text: str

class VideoResult(BaseModel):
    id: str
    videoId: str
    title: str
    thumbnail: str
    timestamps: List[Timestamp]

class SearchRequest(BaseModel):
    query: str

class SearchResponse(BaseModel):
    results: List[VideoResult]
    total: int

class PineconeMatch(BaseModel):
    id: str
    score: float
    metadata: dict