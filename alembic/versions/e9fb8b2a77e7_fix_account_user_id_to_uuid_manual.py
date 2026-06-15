"""fix_account_user_id_to_uuid_manual

Revision ID: e9fb8b2a77e7
Revises: cebeafb555fc
Create Date: 2026-01-05 19:30:00.000000

"""

from alembic import op

# revision identifiers, used by Alembic.
revision = "e9fb8b2a77e7"
down_revision = "cebeafb555fc"
branch_labels = None
depends_on = None


def upgrade():
    # Drop foreign key if it exists
    op.execute("ALTER TABLE accounts DROP CONSTRAINT IF EXISTS accounts_user_id_fkey")

    # First, check what kind of data we have
    op.execute(
        """
        DO $$
        DECLARE
            column_type text;
        BEGIN
            SELECT data_type INTO column_type
            FROM information_schema.columns
            WHERE table_name = 'accounts' AND column_name = 'user_id';
            
            RAISE NOTICE 'Current user_id column type: %', column_type;
        END $$;
    """
    )

    # Convert to text first, then to UUID
    # This handles both integer IDs and existing UUID strings
    op.execute(
        """
        ALTER TABLE accounts 
        ALTER COLUMN user_id TYPE UUID 
        USING (
            CASE 
                -- If it's already a valid UUID format, cast directly
                WHEN user_id::TEXT ~ '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$' 
                    THEN user_id::TEXT::UUID
                -- If it's a number, pad to create a UUID (legacy data)
                WHEN user_id::TEXT ~ '^[0-9]+$' 
                    THEN (LPAD(user_id::TEXT, 32, '0'))::UUID
                -- Otherwise, treat as string and try to convert
                ELSE 
                    (LPAD(REGEXP_REPLACE(user_id::TEXT, '[^0-9]', '', 'g'), 32, '0'))::UUID
            END
        )
    """
    )

    # Re-add the foreign key constraint
    op.execute(
        """
        ALTER TABLE accounts 
        ADD CONSTRAINT accounts_user_id_fkey 
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
    """
    )


def downgrade():
    op.execute("ALTER TABLE accounts DROP CONSTRAINT IF EXISTS accounts_user_id_fkey")
    op.execute(
        """
        ALTER TABLE accounts 
        ALTER COLUMN user_id TYPE INTEGER 
        USING (user_id::TEXT)::INTEGER
    """
    )
    op.execute(
        """
        ALTER TABLE accounts 
        ADD CONSTRAINT accounts_user_id_fkey 
        FOREIGN KEY (user_id) REFERENCES users(id)
    """
    )
