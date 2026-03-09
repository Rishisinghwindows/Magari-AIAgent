"""
Comprehensive seed data script for Magari AiGENT - Private AI Knowledge Assistant
"""
import asyncio
import sys
from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, text

from app.db.session import AsyncSessionLocal, engine, Base
from app.models.user import User, UserRole, UserStatus
from app.models.knowledge_document import (
    KnowledgeDocument, KnowledgeBrain, DocumentSensitivity, DocumentStatus,
)
from app.core.security import get_password_hash


async def create_tables():
    """Create all database tables"""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("Database tables created")


async def clear_data(db: AsyncSession):
    """Clear existing data"""
    await db.execute(text("TRUNCATE users, knowledge_documents, document_chunks, conversations, messages, query_logs, audit_trail CASCADE"))
    await db.commit()
    print("Cleared existing data")


async def seed_data(db: AsyncSession):
    """Seed comprehensive demo data"""
    now = datetime.now(timezone.utc)

    # ============================================================
    # USERS - Various roles in the furniture business
    # ============================================================
    users = {}
    users_data = [
        # Admin
        ("admin@magari.com", "Vikram Mehta", UserRole.SUPER_ADMIN, "IT", "System Administrator"),

        # Leadership
        ("rishi@magari.com", "Rishi Kapoor", UserRole.LEADERSHIP, "Executive", "CEO"),
        ("cfo@magari.com", "Anita Joshi", UserRole.LEADERSHIP, "Finance", "CFO"),

        # Design Team
        ("priya@magari.com", "Priya Patel", UserRole.DESIGN, "Design", "Lead Interior Designer"),
        ("rahul@magari.com", "Rahul Menon", UserRole.DESIGN, "Design", "Product Designer"),
        ("sneha@magari.com", "Sneha Rao", UserRole.DESIGN, "Design", "3D Visualization Artist"),

        # Sales Team
        ("amit@magari.com", "Amit Kumar", UserRole.SALES, "Sales", "Sales Manager"),
        ("deepak@magari.com", "Deepak Sharma", UserRole.SALES, "Sales", "Senior Sales Consultant"),
        ("meera@magari.com", "Meera Nair", UserRole.SALES, "Sales", "Sales Consultant"),

        # Operations Team
        ("suresh@magari.com", "Suresh Patil", UserRole.OPERATIONS, "Operations", "Operations Manager"),
        ("kiran@magari.com", "Kiran Reddy", UserRole.OPERATIONS, "Manufacturing", "Production Supervisor"),
        ("ganesh@magari.com", "Ganesh Iyer", UserRole.OPERATIONS, "Warehouse", "Warehouse Manager"),
    ]

    for i, (email, name, role, dept, title) in enumerate(users_data):
        user = User(
            id=uuid4(),
            email=email,
            full_name=name,
            role=role,
            status=UserStatus.ACTIVE,
            department=dept,
            job_title=title,
            password_hash=get_password_hash("magari123"),
            email_verified=True,
        )
        db.add(user)
        users[email] = user
    await db.flush()
    print(f"Created {len(users)} users")

    # ============================================================
    # KNOWLEDGE DOCUMENTS - Furniture knowledge base
    # ============================================================
    docs_data = [
        # Product brain
        {
            "title": "Premium Sofa Collection 2025",
            "description": "Complete catalog of premium sofa designs, dimensions, and pricing.",
            "file_name": "sofa_catalog_2025.pdf",
            "file_type": "pdf",
            "file_size": 5242880,
            "brain": KnowledgeBrain.PRODUCT,
            "sensitivity": DocumentSensitivity.INTERNAL,
            "chunks": 42, "tokens": 18500, "pages": 28,
            "uploader": "admin@magari.com",
        },
        {
            "title": "Dining Table Collection",
            "description": "Premium dining tables - solid wood, marble top, and extendable designs.",
            "file_name": "dining_tables_2025.pdf",
            "file_type": "pdf",
            "file_size": 4194304,
            "brain": KnowledgeBrain.PRODUCT,
            "sensitivity": DocumentSensitivity.INTERNAL,
            "chunks": 35, "tokens": 15000, "pages": 22,
            "uploader": "admin@magari.com",
        },
        {
            "title": "Bedroom Furniture Catalog",
            "description": "Bed frames, wardrobes, nightstands, and dressers catalog.",
            "file_name": "bedroom_catalog.pdf",
            "file_type": "pdf",
            "file_size": 6291456,
            "brain": KnowledgeBrain.PRODUCT,
            "sensitivity": DocumentSensitivity.INTERNAL,
            "chunks": 55, "tokens": 24000, "pages": 36,
            "uploader": "priya@magari.com",
        },

        # Materials brain
        {
            "title": "Solid Wood Specifications",
            "description": "Technical specifications for teak, walnut, oak, and sheesham wood.",
            "file_name": "wood_specs.docx",
            "file_type": "docx",
            "file_size": 2097152,
            "brain": KnowledgeBrain.MATERIALS,
            "sensitivity": DocumentSensitivity.INTERNAL,
            "chunks": 28, "tokens": 12000, "pages": 15,
            "uploader": "admin@magari.com",
        },
        {
            "title": "Fabric and Upholstery Guide",
            "description": "Complete fabric types, grades, durability ratings, and care instructions.",
            "file_name": "fabric_guide.pdf",
            "file_type": "pdf",
            "file_size": 3145728,
            "brain": KnowledgeBrain.MATERIALS,
            "sensitivity": DocumentSensitivity.PUBLIC,
            "chunks": 30, "tokens": 13000, "pages": 18,
            "uploader": "priya@magari.com",
        },
        {
            "title": "Hardware and Fittings Catalog",
            "description": "Hinges, drawer slides, handles, and assembly hardware specifications.",
            "file_name": "hardware_catalog.xlsx",
            "file_type": "xlsx",
            "file_size": 1048576,
            "brain": KnowledgeBrain.MATERIALS,
            "sensitivity": DocumentSensitivity.INTERNAL,
            "chunks": 18, "tokens": 8000, "pages": 10,
            "uploader": "suresh@magari.com",
        },

        # Ergonomics brain
        {
            "title": "Ergonomic Design Standards",
            "description": "Human-centered design guidelines for furniture comfort and health.",
            "file_name": "ergonomics_standards.pdf",
            "file_type": "pdf",
            "file_size": 3145728,
            "brain": KnowledgeBrain.ERGONOMICS,
            "sensitivity": DocumentSensitivity.PUBLIC,
            "chunks": 35, "tokens": 15200, "pages": 22,
            "uploader": "priya@magari.com",
        },

        # Design brain
        {
            "title": "Interior Design Trends 2025",
            "description": "Current and upcoming trends in premium furniture and interior design.",
            "file_name": "design_trends_2025.pdf",
            "file_type": "pdf",
            "file_size": 4194304,
            "brain": KnowledgeBrain.DESIGN,
            "sensitivity": DocumentSensitivity.PUBLIC,
            "chunks": 40, "tokens": 17500, "pages": 25,
            "uploader": "rahul@magari.com",
        },

        # SOPs brain
        {
            "title": "Assembly Standard Operating Procedures",
            "description": "Step-by-step assembly SOPs for all product categories.",
            "file_name": "assembly_sops.pdf",
            "file_type": "pdf",
            "file_size": 4194304,
            "brain": KnowledgeBrain.SOPS,
            "sensitivity": DocumentSensitivity.RESTRICTED,
            "chunks": 50, "tokens": 22000, "pages": 35,
            "uploader": "kiran@magari.com",
        },
        {
            "title": "Quality Control Checklist",
            "description": "QC procedures and inspection checklists for furniture production.",
            "file_name": "qc_checklist.pdf",
            "file_type": "pdf",
            "file_size": 2097152,
            "brain": KnowledgeBrain.SOPS,
            "sensitivity": DocumentSensitivity.RESTRICTED,
            "chunks": 22, "tokens": 9500, "pages": 12,
            "uploader": "suresh@magari.com",
        },

        # Training brain
        {
            "title": "New Employee Onboarding - Product Knowledge",
            "description": "Training materials for new sales and design team members.",
            "file_name": "onboarding_product.pdf",
            "file_type": "pdf",
            "file_size": 3145728,
            "brain": KnowledgeBrain.TRAINING,
            "sensitivity": DocumentSensitivity.INTERNAL,
            "chunks": 38, "tokens": 16500, "pages": 24,
            "uploader": "amit@magari.com",
        },
    ]

    for doc_data in docs_data:
        doc = KnowledgeDocument(
            id=uuid4(),
            title=doc_data["title"],
            description=doc_data["description"],
            file_name=doc_data["file_name"],
            file_path=f"/uploads/{doc_data['file_name']}",
            file_type=doc_data["file_type"],
            file_size_bytes=doc_data["file_size"],
            brain=doc_data["brain"],
            sensitivity=doc_data["sensitivity"],
            status=DocumentStatus.READY,
            chunk_count=doc_data["chunks"],
            total_tokens=doc_data["tokens"],
            page_count=doc_data["pages"],
            uploaded_by_id=users[doc_data["uploader"]].id,
            created_at=now,
            updated_at=now,
            processed_at=now,
        )
        db.add(doc)

    await db.commit()
    print(f"Created {len(docs_data)} knowledge documents")

    # Print summary
    print("\nData Summary:")
    print(f"   Users: {len(users)}")
    print(f"   Knowledge Documents: {len(docs_data)}")
    brains = {}
    for d in docs_data:
        b = d["brain"].value
        brains[b] = brains.get(b, 0) + 1
    for brain, count in brains.items():
        print(f"      - {brain}: {count}")


async def main():
    print("\nMagari AiGENT - Seeding Comprehensive Demo Data\n")
    await create_tables()

    async with AsyncSessionLocal() as db:
        await clear_data(db)
        await seed_data(db)

    print("\nDatabase seeding completed!")
    print("\nDemo Credentials (password: magari123 for all):")
    print("   Email                  | Name              | Role")
    print("   -----------------------|-------------------|----------------")
    print("   admin@magari.com       | Vikram Mehta      | Super Admin")
    print("   rishi@magari.com       | Rishi Kapoor      | Leadership")
    print("   priya@magari.com       | Priya Patel       | Design")
    print("   amit@magari.com        | Amit Kumar        | Sales")
    print("   suresh@magari.com      | Suresh Patil      | Operations")
    print("")


if __name__ == "__main__":
    asyncio.run(main())
