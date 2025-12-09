import httpx
from typing import List, Dict, Optional
from core.config import GOOGLE_API_KEY, GOOGLE_SEARCH_ENGINE_ID


class GoogleSearchService:

    
    BASE_URL = "https://www.googleapis.com/customsearch/v1"
    
    def __init__(self):
        self.api_key = GOOGLE_API_KEY
        self.search_engine_id = GOOGLE_SEARCH_ENGINE_ID
        
        if not self.api_key or not self.search_engine_id:
            raise ValueError(
                "Google API credentials not configured. Please set GOOGLE_API_KEY and GOOGLE_SEARCH_ENGINE_ID in .env file."
            )

    async def search(
        self, 
        query: str, 
        num_results: int = 10,
        safe_search: str = "active"
    ) -> List[Dict]:        
        params = {
            "key": self.api_key,
            "cx": self.search_engine_id,
            "q": query,
            "num": num_results,
            "safe": safe_search
        }
        
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(self.BASE_URL, params=params)
                response.raise_for_status()
                
                data = response.json()
                
                results = []
                if "items" in data:
                    for item in data["items"]:
                        results.append({
                            "title": item.get("title", ""),
                            "link": item.get("link", ""),
                            "snippet": item.get("snippet", ""),
                            "displayLink": item.get("displayLink", "")
                        })
                
                return results
                
        except httpx.HTTPStatusError as e:
            raise Exception(f"Google Search API error: {e.response.status_code}")
        except httpx.RequestError as e:
            raise Exception(f"Network error during Google search: {str(e)}")
        except Exception as e:
            raise Exception(f"Unexpected error during Google search: {str(e)}")
    

    async def search_wine(self, wine_query: str, num_results: int = 5) -> List[Dict]:
        enhanced_query = f"{wine_query} wine"
        return await self.search(enhanced_query, num_results=num_results)


# Create a singleton instance
_search_service: Optional[GoogleSearchService] = None


def get_search_service() -> Optional[GoogleSearchService]:
    global _search_service
    if _search_service is None:
        try:
            _search_service = GoogleSearchService()
        except ValueError:
            return None
    return _search_service

