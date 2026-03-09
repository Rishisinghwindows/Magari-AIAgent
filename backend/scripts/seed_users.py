"""
Seed script for Magari AiGENT demo users.

Usage: python -m scripts.seed_users
"""

import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import select
from app.db.session import AsyncSessionLocal, init_db
from app.models.user import User, UserRole, UserStatus
from app.core.security import get_password_hash


SEED_USERS = [
    {
        "email": "admin@magari.com",
        "full_name": "Magari Admin",
        "role": UserRole.SUPER_ADMIN,
        "department": "Technology",
        "job_title": "System Administrator",
        "password": "magari2024",
        "access_brains": ["product", "materials", "ergonomics", "design", "sops", "training"],
    },
    {
        "email": "marco.rossi@magari.com",
        "full_name": "Marco Rossi",
        "role": UserRole.LEADERSHIP,
        "department": "Executive",
        "job_title": "Director of Operations",
        "password": "magari2024",
        "access_brains": ["product", "materials", "ergonomics", "design", "sops", "training"],
    },
    {
        "email": "sofia.bianchi@magari.com",
        "full_name": "Sofia Bianchi",
        "role": UserRole.DESIGN,
        "department": "Design",
        "job_title": "Senior Interior Designer",
        "password": "magari2024",
        "access_brains": ["product", "materials", "ergonomics", "design"],
    },
    {
        "email": "luca.ferrari@magari.com",
        "full_name": "Luca Ferrari",
        "role": UserRole.SALES,
        "department": "Sales",
        "job_title": "Sales Consultant",
        "password": "magari2024",
        "access_brains": ["product", "materials", "ergonomics"],
    },
    {
        "email": "elena.romano@magari.com",
        "full_name": "Elena Romano",
        "role": UserRole.OPERATIONS,
        "department": "Operations",
        "job_title": "Operations Manager",
        "password": "magari2024",
        "access_brains": ["product", "materials", "sops", "training"],
    },
]


async def seed():
    await init_db()
    async with AsyncSessionLocal() as db:
        for user_data in SEED_USERS:
            password = user_data.pop("password")
            existing = await db.execute(
                select(User).where(User.email == user_data["email"])
            )
            if existing.scalar_one_or_none():
                print(f"User {user_data['email']} already exists, skipping.")
                continue

            user = User(
                **user_data,
                password_hash=get_password_hash(password),
                status=UserStatus.ACTIVE,
                email_verified=True,
            )
            db.add(user)
            print(f"Created user: {user_data['email']} ({user_data['role'].value})")

        await db.commit()
    print("Seed complete!")


if __name__ == "__main__":
    asyncio.run(seed())
