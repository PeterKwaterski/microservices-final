ALTER TABLE workflows DROP CONSTRAINT IF EXISTS workflows_trigger_type_chk;
ALTER TABLE workflows ADD CONSTRAINT workflows_trigger_type_chk
    CHECK (trigger_type IN ('email_ingest', 'teams_ingest', 'github_ingest', 'schedule', 'manual'));