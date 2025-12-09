from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any


class GrapeVarietal(BaseModel):
    name: str
    percentage: int = Field(ge=0, le=100)


class WineObject(BaseModel):
    """Complete wine object for form autofill"""
    id: str
    display_label: str
    producer: Optional[str] = None
    wine_name: Optional[str] = None
    vintage: Optional[int] = None
    country: Optional[str] = None
    region: Optional[str] = None
    appellation: Optional[str] = None
    style: Optional[str] = None
    colour: Optional[str] = None
    sweetness: Optional[str] = None
    sparkling: bool = False
    grapes: Optional[List[GrapeVarietal]] = None
    abv: Optional[float] = None
    notes: Optional[str] = None
    source: str = "web+llm"
    confidence: Optional[float] = Field(None, ge=0.0, le=1.0)

    class Config:
        from_attributes = True 


class WineSearchResult(BaseModel):
    id: str
    display_label: str
    producer: Optional[str] = None
    wine_name: Optional[str] = None
    vintage: Optional[int] = None
    country: Optional[str] = None
    region: Optional[str] = None
    appellation: Optional[str] = None

    class Config:
        from_attributes = True


class SearchRequest(BaseModel):
    query: str = Field(..., min_length=1, description="Search query string")
    limit: int = Field(5, ge=1, le=50, description="Maximum number of results to return")


class SearchResponse(BaseModel):
    results: List[WineSearchResult]
