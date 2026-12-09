"""three_portals_complaints_block_assignments

Revision ID: 8f2c3d1e4a50
Revises: 7c4b9e1f2a30
Create Date: 2026-12-09 18:40:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "8f2c3d1e4a50"
down_revision: Union[str, None] = "7c4b9e1f2a30"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS contact_number TEXT;")
    op.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS residential_address TEXT;")

    op.execute("ALTER TABLE fra_claims ADD COLUMN IF NOT EXISTS contact_number TEXT;")
    op.execute("ALTER TABLE fra_claims ADD COLUMN IF NOT EXISTS residential_address TEXT;")
    op.execute("ALTER TABLE fra_claims ADD COLUMN IF NOT EXISTS gram_sabha_name TEXT;")
    op.execute("ALTER TABLE fra_claims ADD COLUMN IF NOT EXISTS area_unit TEXT NOT NULL DEFAULT 'ha';")
    op.execute("ALTER TABLE fra_claims ADD COLUMN IF NOT EXISTS claim_description TEXT;")
    op.execute("ALTER TABLE fra_claims ADD COLUMN IF NOT EXISTS location_description TEXT;")
    op.execute("ALTER TABLE fra_claims ADD COLUMN IF NOT EXISTS requested_documents JSON;")
    op.execute("ALTER TABLE fra_claims ADD COLUMN IF NOT EXISTS field_verification_notes TEXT;")
    op.execute("ALTER TABLE fra_claims ADD COLUMN IF NOT EXISTS field_verified_at TIMESTAMPTZ;")
    op.execute("ALTER TABLE fra_claims ADD COLUMN IF NOT EXISTS field_verified_by_user_id BIGINT REFERENCES users(id);")

    op.execute("""
        CREATE TABLE IF NOT EXISTS officer_block_assignments (
            id BIGSERIAL PRIMARY KEY,
            user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            block_id BIGINT NOT NULL REFERENCES blocks(id) ON DELETE CASCADE,
            assigned_by_user_id BIGINT REFERENCES users(id),
            created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            CONSTRAINT uq_officer_block_assignment UNIQUE (user_id, block_id)
        );
    """)
    op.execute("CREATE INDEX IF NOT EXISTS ix_officer_block_assignments_user_id ON officer_block_assignments(user_id);")
    op.execute("CREATE INDEX IF NOT EXISTS ix_officer_block_assignments_block_id ON officer_block_assignments(block_id);")

    op.execute("""
        CREATE TABLE IF NOT EXISTS complaints (
            id BIGSERIAL PRIMARY KEY,
            complaint_number TEXT UNIQUE NOT NULL,
            user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            claim_id BIGINT REFERENCES fra_claims(id) ON DELETE SET NULL,
            claim_number_ref TEXT,
            applicant_name TEXT NOT NULL,
            contact_number TEXT NOT NULL,
            residential_address TEXT NOT NULL,
            state_id BIGINT REFERENCES states(id),
            district_id BIGINT REFERENCES districts(id),
            block_id BIGINT REFERENCES blocks(id),
            village_id BIGINT REFERENCES villages(id),
            category TEXT NOT NULL DEFAULT 'delay_in_verification',
            description TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'submitted',
            priority TEXT NOT NULL DEFAULT 'Medium',
            assigned_officer_id BIGINT REFERENCES users(id) ON DELETE SET NULL,
            officer_remarks TEXT,
            resolution_notes TEXT,
            supporting_document_ids JSON,
            submission_date DATE NOT NULL DEFAULT CURRENT_DATE,
            created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
        );
    """)
    op.execute("CREATE INDEX IF NOT EXISTS ix_complaints_user_id ON complaints(user_id);")
    op.execute("CREATE INDEX IF NOT EXISTS ix_complaints_block_id ON complaints(block_id);")
    op.execute("CREATE INDEX IF NOT EXISTS ix_complaints_status ON complaints(status);")

    op.execute("""
        CREATE TABLE IF NOT EXISTS complaint_history (
            id BIGSERIAL PRIMARY KEY,
            complaint_id BIGINT NOT NULL REFERENCES complaints(id) ON DELETE CASCADE,
            from_status TEXT,
            to_status TEXT NOT NULL,
            remarks TEXT,
            changed_by_user_id BIGINT REFERENCES users(id),
            changed_at TIMESTAMPTZ NOT NULL DEFAULT now()
        );
    """)
    op.execute("CREATE INDEX IF NOT EXISTS ix_complaint_history_complaint_id ON complaint_history(complaint_id);")


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS complaint_history;")
    op.execute("DROP TABLE IF EXISTS complaints;")
    op.execute("DROP TABLE IF EXISTS officer_block_assignments;")
    for col in [
        "contact_number", "residential_address", "gram_sabha_name", "area_unit",
        "claim_description", "location_description", "requested_documents",
        "field_verification_notes", "field_verified_at", "field_verified_by_user_id"
    ]:
        op.execute(f"ALTER TABLE fra_claims DROP COLUMN IF EXISTS {col};")
    op.execute("ALTER TABLE users DROP COLUMN IF EXISTS contact_number;")
    op.execute("ALTER TABLE users DROP COLUMN IF EXISTS residential_address;")
