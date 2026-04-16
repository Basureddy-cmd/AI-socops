-- Migration: Add "Containment" to incident status CHECK constraint
-- PostgreSQL

DO $$
DECLARE
    constraint_name text;
BEGIN
    SELECT con.conname
    INTO constraint_name
    FROM pg_constraint con
    JOIN pg_class rel ON rel.oid = con.conrelid
    JOIN pg_namespace nsp ON nsp.oid = rel.relnamespace
    WHERE rel.relname = 'incidents'
      AND con.contype = 'c'
      AND pg_get_constraintdef(con.oid) ILIKE '%status%';

    IF constraint_name IS NOT NULL THEN
        EXECUTE format('ALTER TABLE incidents DROP CONSTRAINT %I', constraint_name);
    END IF;
END $$;

ALTER TABLE incidents
ADD CONSTRAINT incidents_status_check
CHECK (
    status IN (
        'New',
        'Investigating',
        'Containment',
        'Resolved',
        'FalsePositive',
        'Closed'
    )
);

-- Keep active-index aligned with active workflow states
DROP INDEX IF EXISTS idx_incidents_active;
CREATE INDEX IF NOT EXISTS idx_incidents_active
ON incidents(status, priority, risk_score DESC)
WHERE status IN ('New', 'Investigating', 'Containment');

