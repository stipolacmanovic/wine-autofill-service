import json
import hashlib
import logging
from typing import List, Dict, Optional
from openai import AsyncOpenAI
from core.config import OPENAI_API_KEY, OPENAI_MODEL

logger = logging.getLogger(__name__)


class WineExtractor:    
    def __init__(self):
        if not OPENAI_API_KEY:
            raise ValueError(
                "OpenAI API key not configured. Please set OPENAI_API_KEY in .env file"
            )

        self.client = AsyncOpenAI(api_key=OPENAI_API_KEY)
        self.model = OPENAI_MODEL
    
    def _generate_wine_id(self, producer: str, wine_name: str, vintage: Optional[int]) -> str:
        id_string = f"{producer}_{wine_name}_{vintage or 'NV'}"
        hash_obj = hashlib.md5(id_string.lower().encode())
        return f"wine_{hash_obj.hexdigest()[:10]}"
    
    def _create_display_label(
        self,
        producer: Optional[str],
        wine_name: Optional[str],
        vintage: Optional[int],
        appellation: Optional[str],
        style: Optional[str],
        country: Optional[str]
    ) -> str:
        parts = []
        if producer:
            parts.append(producer)
        if wine_name:
            parts.append(wine_name)
        if vintage:
            parts.append(str(vintage))
        if appellation:
            parts.append(appellation)
        if style:
            parts.append(style)
        if country:
            parts.append(country)
        
        return " - ".join(parts) if parts else "Unknown Wine"
    
    def _calculate_confidence(self, extracted_data: Dict) -> float:
        required_fields = ["producer", "wine_name"]
        optional_fields = ["vintage", "country", "region", "style", "grapes"]
        
        score = 0.0
        required_count = sum(1 for field in required_fields if extracted_data.get(field))
        optional_count = sum(1 for field in optional_fields if extracted_data.get(field))
        
        score += (required_count / len(required_fields)) * 0.6
        
        score += (optional_count / len(optional_fields)) * 0.4
        
        return round(score, 2)
    
    async def extract_wines_from_text(
        self,
        text: str,
        query: str,
        max_wines: int = 5
    ) -> List[Dict]:        
        prompt = f"""You are a wine expert assistant. Extract structured wine information from the following text.

Original search query: "{query}"

Text content:
{text[:4000]}  # Limit text to avoid token limits

Extract wine information and return a JSON array of wine objects. Each wine object should have:
- producer (string, required): Winery or producer name
- wine_name (string, required): Name of the wine
- vintage (integer, optional): Year of production
- country (string, optional): Country of origin
- region (string, optional): Wine region
- appellation (string, optional): Appellation or designation
- style (string, optional): Wine style (Red, White, Rosé, Sparkling, etc.)
- colour (string, optional): Wine color
- sweetness (string, optional): Sweetness level (Dry, Off-Dry, Sweet, etc.)
- sparkling (boolean, optional): Whether it's sparkling wine
- grapes (array, optional): Array of objects with "name" and "percentage" fields
- abv (float, optional): Alcohol by volume percentage
- notes (string, optional): Additional notes or description

Return ONLY a valid JSON array. If no wine information is found, return an empty array [].

Example format:
[
  {{
    "producer": "Marchesi Antinori",
    "wine_name": "Tignanello",
    "vintage": 2019,
    "country": "Italy",
    "region": "Tuscany",
    "appellation": "Toscana IGT",
    "style": "Red",
    "colour": "Red",
    "sweetness": "Dry",
    "sparkling": false,
    "grapes": [
      {{"name": "Sangiovese", "percentage": 80}},
      {{"name": "Cabernet Sauvignon", "percentage": 15}},
      {{"name": "Cabernet Franc", "percentage": 5}}
    ],
    "abv": 14.0,
    "notes": "Aged in French oak barrels"
  }}
]

JSON array:"""

        logger.debug(f"Prompt length: {len(prompt)} characters")

        print(f"Prompt----------------------------------------: {prompt}")
        print(f"Text----------------------------------------: {text}")
        print(f"Query----------------------------------------: {query}")
        print(f"Max wines----------------------------------------: {max_wines}")

        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a wine expert assistant. Extract wine information from text and return only valid JSON arrays."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.3,  # Lower temperature for more consistent extraction
                max_tokens=2000
            )
            
            content = response.choices[0].message.content.strip()
            
            if content.startswith("```"):
                lines = content.split("\n")
                content = "\n".join(lines[1:-1]) if len(lines) > 2 else content
            
            wines_data = json.loads(content)
            
            if not isinstance(wines_data, list):
                wines_data = [wines_data]
            
            processed_wines = []
            for wine_data in wines_data[:max_wines]:
                wine_id = self._generate_wine_id(
                    wine_data.get("producer", ""),
                    wine_data.get("wine_name", ""),
                    wine_data.get("vintage")
                )
                
                display_label = self._create_display_label(
                    wine_data.get("producer"),
                    wine_data.get("wine_name"),
                    wine_data.get("vintage"),
                    wine_data.get("appellation"),
                    wine_data.get("style"),
                    wine_data.get("country")
                )
                
                confidence = self._calculate_confidence(wine_data)
                
                wine_obj = {
                    "id": wine_id,
                    "display_label": display_label,
                    "producer": wine_data.get("producer"),
                    "wine_name": wine_data.get("wine_name"),
                    "vintage": wine_data.get("vintage"),
                    "country": wine_data.get("country"),
                    "region": wine_data.get("region"),
                    "appellation": wine_data.get("appellation"),
                    "style": wine_data.get("style"),
                    "colour": wine_data.get("colour") or wine_data.get("style"),
                    "sweetness": wine_data.get("sweetness"),
                    "sparkling": wine_data.get("sparkling", False),
                    "grapes": wine_data.get("grapes"),
                    "abv": wine_data.get("abv"),
                    "notes": wine_data.get("notes"),
                    "source": "web+llm",
                    "confidence": confidence
                }
                
                processed_wines.append(wine_obj)
            
            return processed_wines
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse LLM response as JSON: {e}")
            return []
        except Exception as e:
            error_msg = str(e)
            if "429" in error_msg or "insufficient_quota" in error_msg or "quota" in error_msg.lower():
                logger.error(
                    f"OpenAI API quota exceeded or billing issue. "
                    f"Please check your OpenAI account billing and usage limits. "
                    f"Error: {error_msg}"
                )
            else:
                logger.error(f"Error extracting wine data: {error_msg}")
            return []


_extractor: Optional[WineExtractor] = None


def get_wine_extractor() -> WineExtractor:
    global _extractor
    if _extractor is None:
        _extractor = WineExtractor()
    return _extractor

