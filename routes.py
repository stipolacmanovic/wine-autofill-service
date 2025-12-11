from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List
import logging

from db.base import get_db
from services.wine_service import (
    get_wine_by_id, 
    search_wines,
    create_wine,
    get_wines_by_ids,
    get_cached_search,
    cache_search
)
from schemas.wine import SearchRequest, SearchResponse, WineSearchResult, WineObject
from services.google_search_service import get_search_service
from services.text_extractor import extract_text_from_urls
from services.llm_extractor import get_wine_extractor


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


def wine_to_object(wine) -> WineObject:
    grapes = None
    if wine.grapes:
        from schemas.wine import GrapeVarietal
        try:
            if isinstance(wine.grapes, list):
                grapes = [GrapeVarietal(**g) if isinstance(g, dict) else g for g in wine.grapes]
        except Exception as e:
            logger.warning(f"Error converting grapes for wine {wine.id}: {e}")
            grapes = None
    
    return WineObject(
        id=wine.id,
        display_label=wine.display_label,
        producer=wine.producer,
        wine_name=wine.wine_name,
        vintage=wine.vintage,
        country=wine.country,
        region=wine.region,
        appellation=wine.appellation,
        style=wine.style,
        colour=wine.colour,
        sweetness=wine.sweetness,
        sparkling=wine.sparkling if wine.sparkling is not None else False,
        grapes=grapes,
        abv=wine.abv,
        notes=wine.notes,
        source=wine.source,
        confidence=wine.confidence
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
        cached = await get_cached_search(db, query_lower)
        logger.info(f"Cached: {cached}")
        if cached:
            wine_ids = cached.wine_ids[:request.limit * 2]
            wines = await get_wines_by_ids(db, wine_ids)
            
            if wines:
                wines = wines[:request.limit]
                
                results = [wine_to_search_result(wine) for wine in wines]
                logger.info(f"Cache hit for query: {query}")
                return SearchResponse(results=results)

        # wines = await search_wines(db, query_lower, limit=request.limit)

        # if wines:
        #     results = [wine_to_search_result(wine) for wine in wines]
        #     return SearchResponse(results=results)

        try:
            search_service = get_search_service()

            search_results = await search_service.search_wine(query, num_results=5)                
            if not search_results:
                logger.info(f"No google search results for query: {query}")
                return SearchResponse(results=[])
        
            urls = [result['link'] for result in search_results[:3]]
            extracted_text = await extract_text_from_urls(urls, max_urls=3)

            if not extracted_text:
                logger.warning(f"Insufficient text extracted for query: {query}")
                return SearchResponse(results=[])

            try:
                extractor = get_wine_extractor()
                extracted_wines = await extractor.extract_wines_from_text(
                    extracted_text,
                    query,
                    max_wines=request.limit
                )

                if not extracted_wines:
                    logger.info(f"LLM extracted no wines for query: {query}")
                    return SearchResponse(results=[])

                wine_ids = []
                for wine_data in extracted_wines:
                    try:
                        existing_wine = await get_wine_by_id(db, wine_data["id"])
                        if not existing_wine:
                            created_wine = await create_wine(db, wine_data)
                            wine_ids.append(created_wine.id)
                            logger.info(f"Created new win: {created_wine.id}")
                        else:
                            wine_ids.append(existing_wine.id)
                    except Exception as e:
                        logger.error(f"Failed to save wine {wine_data.get('id', 'unknown')}: {e}")
                        continue

                logger.info(f"Wine IDs: {wine_ids}")
                
                if not wine_ids:
                    logger.warning(f"No wines saved to database for query: {query}")
                    return SearchResponse(results=[])
                
                wines = await get_wines_by_ids(db, wine_ids)
                logger.info(f"Wines--------: {wines}")
                results = [wine_to_search_result(wine) for wine in wines]

                await cache_search(db, query_lower, wine_ids)
                
                return SearchResponse(results=results)
                    
            except ValueError as e:
                logger.warning(f"OpenAI API not configured: {e}")
                return SearchResponse(results=[])

            return SearchResponse(results=[])

        except Exception as e:
            logger.error(f"Unexpected error in search wine for query {query}: {e}")
            return SearchResponse(results=[])
    
    except Exception as e:
        logger.error(f"Unexpected error in search wine for query {query}: {e}")
        return SearchResponse(results=[])


@router.get("/{wine_id}", response_model=WineObject)
async def get_wine_details(
    wine_id: str,
    db: AsyncSession = Depends(get_db)
):
    wine = await get_wine_by_id(db, wine_id)
    
    if not wine:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Wine with ID '{wine_id}' not found"
        )
    
    return wine_to_object(wine)
