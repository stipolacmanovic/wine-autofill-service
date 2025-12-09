from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List
import logging

from db.base import get_db
from services.wine_service import (
    get_wine_by_id, 
    search_wines, 
)
from schemas.wine import SearchRequest, SearchResponse, WineSearchResult
from services.google_search_service import get_search_service


logger = logging.getLogger(__name__)

router = APIRouter(prefix="/wine", tags=["wine"])


def wine_to_search_result(wine) -> WineSearchResult:
    return WineSearchResult(
        id=wine.id,
        display_label=wine.display_label,
        producer=wine.producer,
        wine_name=wine.wine_name,
        vintage=wine.vintage,
        country=wine.country,
        region=wine.region,
        appellation=wine.appellation
    )


@router.post("/search", response_model=SearchResponse)
async def search_wine(
    request: SearchRequest,
    db: AsyncSession = Depends(get_db)
):
    query = request.query.strip()
    if not query:
        return SearchResponse(results=[])
    
    query_lower = query.lower()

    try:
        wines = await search_wines(db, query_lower, limit=request.limit)

        if wines:
            results = [wine_to_search_result(wine) for wine in wines]
            return SearchResponse(results=results)

        try:
            search_service = get_search_service()

            search_results = await search_service.search_wine(query, num_results=5)

            logger.info(f"Found {len(search_results)} google search results for query: {query}")
                
            if not search_results:
                logger.info(f"No google search results for query: {query}")
                return SearchResponse(results=[])
        
            return SearchResponse(results=[])

        except Exception as e:
            logger.error(f"Unexpected error in search wine for query {query}: {e}")
            return SearchResponse(results=[])
    
    except Exception as e:
        logger.error(f"Unexpected error in search wine for query {query}: {e}")
        return SearchResponse(results=[])


