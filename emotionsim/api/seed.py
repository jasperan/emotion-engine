"""API endpoint to seed the database with example scenarios"""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from emotionsim.core.database import get_db
from emotionsim.models.scenario import Scenario
from emotionsim.scenarios import create_rising_flood_scenario
from emotionsim.scenarios.library import rename_former_builtins, scenario_row

router = APIRouter(prefix="/seed", tags=["seed"])


@router.post("/rising-flood")
async def seed_rising_flood(db: AsyncSession = Depends(get_db)):
    """Seed the database with the Rising Flood example scenario"""

    # Check if it already exists
    await rename_former_builtins(db)
    result = await db.execute(
        select(Scenario).where(Scenario.name == "Rising Flood", Scenario.tenant_id.is_(None))
    )
    existing = result.scalars().first()

    if existing:
        return {
            "status": "exists",
            "message": "Rising Flood scenario already exists",
            "id": existing.id,
        }

    # Create the scenario
    scenario = scenario_row(create_rising_flood_scenario())
    db.add(scenario)
    await db.commit()
    await db.refresh(scenario)

    return {
        "status": "created",
        "message": "Rising Flood scenario created successfully",
        "id": scenario.id,
    }
