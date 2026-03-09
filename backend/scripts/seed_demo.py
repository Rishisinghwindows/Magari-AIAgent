"""
Demo seed data script for Magari AiGENT - Private AI Knowledge Assistant
"""
import asyncio
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import select, func

from app.db.session import AsyncSessionLocal
from app.models.user import User, UserRole, UserStatus
from app.models.knowledge_document import (
    KnowledgeDocument, KnowledgeBrain, DocumentSensitivity, DocumentStatus,
)
from app.core.security import get_password_hash


async def main() -> None:
    async with AsyncSessionLocal() as db:
        # Seed demo users
        admin = await get_or_create_user(
            db,
            email="admin@magari.com",
            full_name="Magari Admin",
            role=UserRole.SUPER_ADMIN,
        )
        await get_or_create_user(
            db,
            email="rishi@magari.com",
            full_name="Rishi (Leadership)",
            role=UserRole.LEADERSHIP,
        )
        designer = await get_or_create_user(
            db,
            email="designer@magari.com",
            full_name="Priya Patel",
            role=UserRole.DESIGN,
        )
        await get_or_create_user(
            db,
            email="sales@magari.com",
            full_name="Amit Sales",
            role=UserRole.SALES,
        )
        await get_or_create_user(
            db,
            email="ops@magari.com",
            full_name="Suresh Operations",
            role=UserRole.OPERATIONS,
        )

        # Check if documents already exist
        doc_count = await db.execute(
            select(func.count()).select_from(KnowledgeDocument)
        )
        if (doc_count.scalar() or 0) > 0:
            print("Documents already exist. Skipping document seeding.")
            await db.commit()
            return

        # Seed sample knowledge documents
        now = datetime.now(timezone.utc)
        docs = [
            KnowledgeDocument(
                id=uuid4(),
                title="Premium Sofa Collection - Product Catalog",
                description="Complete catalog of premium sofa designs and specifications.",
                file_name="sofa_catalog_2025.pdf",
                file_path="/uploads/sofa_catalog_2025.pdf",
                file_type="pdf",
                file_size_bytes=5242880,
                brain=KnowledgeBrain.PRODUCT,
                sensitivity=DocumentSensitivity.INTERNAL,
                status=DocumentStatus.READY,
                chunk_count=42,
                total_tokens=18500,
                page_count=28,
                uploaded_by_id=admin.id,
                created_at=now,
                updated_at=now,
                processed_at=now,
            ),
            KnowledgeDocument(
                id=uuid4(),
                title="Wood Material Specifications",
                description="Technical specs for all wood types used in Magari furniture.",
                file_name="wood_specs.docx",
                file_path="/uploads/wood_specs.docx",
                file_type="docx",
                file_size_bytes=2097152,
                brain=KnowledgeBrain.MATERIALS,
                sensitivity=DocumentSensitivity.INTERNAL,
                status=DocumentStatus.READY,
                chunk_count=28,
                total_tokens=12000,
                page_count=15,
                uploaded_by_id=admin.id,
                created_at=now,
                updated_at=now,
                processed_at=now,
            ),
            KnowledgeDocument(
                id=uuid4(),
                title="Ergonomic Design Guidelines",
                description="Guidelines for ergonomic furniture design standards.",
                file_name="ergonomics_guide.pdf",
                file_path="/uploads/ergonomics_guide.pdf",
                file_type="pdf",
                file_size_bytes=3145728,
                brain=KnowledgeBrain.ERGONOMICS,
                sensitivity=DocumentSensitivity.PUBLIC,
                status=DocumentStatus.READY,
                chunk_count=35,
                total_tokens=15200,
                page_count=22,
                uploaded_by_id=designer.id,
                created_at=now,
                updated_at=now,
                processed_at=now,
            ),
            KnowledgeDocument(
                id=uuid4(),
                title="Standard Operating Procedures - Assembly",
                description="SOPs for premium furniture assembly processes.",
                file_name="assembly_sops.pdf",
                file_path="/uploads/assembly_sops.pdf",
                file_type="pdf",
                file_size_bytes=4194304,
                brain=KnowledgeBrain.SOPS,
                sensitivity=DocumentSensitivity.RESTRICTED,
                status=DocumentStatus.READY,
                chunk_count=50,
                total_tokens=22000,
                page_count=35,
                uploaded_by_id=admin.id,
                created_at=now,
                updated_at=now,
                processed_at=now,
            ),
        ]

        for doc in docs:
            db.add(doc)

        await db.commit()
        print("Created demo users and sample knowledge documents.")


async def get_or_create_user(
    db,
    email: str,
    full_name: str,
    role: UserRole,
) -> User:
    result = await db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()
    if user:
        return user
    user = User(
        id=uuid4(),
        email=email,
        full_name=full_name,
        role=role,
        status=UserStatus.ACTIVE,
        password_hash=get_password_hash("magari123"),
        email_verified=True,
    )
    db.add(user)
    await db.flush()
    return user


if __name__ == "__main__":
    asyncio.run(main())
