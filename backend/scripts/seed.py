"""
Seed script - creates an initial superuser admin.
Run once after migrations:
  cd backend && python scripts/seed.py
"""
import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.config.database import AsyncSessionLocal
from app.models import User
from app.utils.auth import get_password_hash
from sqlalchemy import select
import uuid


async def seed():
    async with AsyncSessionLocal() as db:
        # Check if admin exists
        result = await db.execute(select(User).where(User.username == "admin"))
        existing = result.scalar_one_or_none()
        if existing:
            print("Admin user already exists, skipping.")
            return

        admin = User(
            id=uuid.uuid4(),
            username="admin",
            email="desarrollongeek@gmail.com",
            full_name="Administrator",
            hashed_password=get_password_hash("Admin"),
            is_active=True,
            is_superuser=True,
        )
        db.add(admin)
        await db.commit()
        print("✅ Admin user created: username=admin password=Admin1234!")
        print("⚠️  Change the password immediately!")


if __name__ == "__main__":
    asyncio.run(seed())
