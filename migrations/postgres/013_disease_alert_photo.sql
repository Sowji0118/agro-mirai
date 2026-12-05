-- Scan photo persistence -- stored server-side so a farmer's scan history
-- survives a reinstall/new device/re-login. Same base64-data-URI pattern
-- as the farmer profile photo column.

ALTER TABLE disease_risk_alerts ADD COLUMN IF NOT EXISTS photo_url TEXT;
