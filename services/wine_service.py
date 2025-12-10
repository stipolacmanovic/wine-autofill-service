from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from datetime import datetime, timedelta
from typing import List, Optional
from models.wine import Wine


async def create_wine(db: AsyncSession, wine_data: dict) -> Wine:
    wine = Wine(**wine_data)
    db.add(wine)
    await db.commit()
    await db.refresh(wine)
    return wine


async def get_wine_by_id(db: AsyncSession, wine_id: str) -> Optional[Wine]:
    result = await db.execute(select(Wine).where(Wine.id == wine_id))
    return result.scalar_one_or_none()


async def get_wines_by_ids(db: AsyncSession, wine_ids: List[str]) -> List[Wine]:
    if not wine_ids:
        return []
    result = await db.execute(select(Wine).where(Wine.id.in_(wine_ids)))
    return list(result.scalars().all())


async def search_wines(
    db: AsyncSession, 
    query: str, 
    limit: int = 10
) -> List[Wine]:
    search_term = f"%{query.lower()}%"
    result = await db.execute(
        select(Wine).where(
            Wine.display_label.ilike(search_term) |
            Wine.producer.ilike(search_term) |
            Wine.wine_name.ilike(search_term)
        ).limit(limit)
    )
    return list(result.scalars().all())
