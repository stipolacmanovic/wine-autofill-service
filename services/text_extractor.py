import httpx
from bs4 import BeautifulSoup
from typing import List, Optional
import re


async def extract_text_from_url(url: str, timeout: float = 10.0) -> Optional[str]:
    client = None
    try:
        client = httpx.AsyncClient(timeout=timeout, follow_redirects=True)
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }
        response = await client.get(url, headers=headers)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, "html.parser")
        
        for script in soup(["script", "style", "nav", "footer", "header"]):
            script.decompose()
        
        main_content = None
        
        content_selectors = [
            "main",
            "article",
            "[role='main']",
            ".content",
            ".main-content",
            "#content",
            "#main",
            ".post",
            ".entry"
        ]
        
        for selector in content_selectors:
            main_content = soup.select_one(selector)
            if main_content:
                break
        
        if not main_content:
            main_content = soup.find("body")
        
        if main_content:
            text = main_content.get_text(separator=" ", strip=True)
            text = re.sub(r'\s+', ' ', text)
            return text.strip()
        
        return None
        
    except httpx.HTTPStatusError:
        return None
    except httpx.RequestError:
        return None
    except Exception:
        return None
    finally:
        if client:
            try:
                await client.aclose()
            except (AttributeError, Exception):
                # Suppress cleanup errors that can occur with httpx async clients
                pass


async def extract_text_from_urls(urls: List[str], max_urls: int = 5) -> str:
    texts = []
    
    urls_to_process = urls[:max_urls]
    
    for url in urls_to_process:
        text = await extract_text_from_url(url)
        if text and len(text) > 100:  # Only include substantial content
            texts.append(text)
    
    combined_text = "\n\n---\n\n".join(texts)
    
    return combined_text

