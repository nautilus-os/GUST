CREATE TABLE IF NOT EXISTS chat_messages (
    id TEXT PRIMARY KEY,
    channel TEXT NOT NULL CHECK (channel IN ('general', 'help', 'ideas')),
    user_id TEXT NOT NULL,
    username TEXT NOT NULL,
    body TEXT NOT NULL,
    created_at INTEGER NOT NULL,
    deleted_at INTEGER
);

CREATE INDEX IF NOT EXISTS chat_messages_channel_time
    ON chat_messages(channel, created_at, id);

CREATE TABLE IF NOT EXISTS chat_reports (
    id TEXT PRIMARY KEY,
    message_id TEXT NOT NULL,
    reporter_id TEXT NOT NULL,
    reason TEXT NOT NULL,
    created_at INTEGER NOT NULL,
    resolved_at INTEGER,
    UNIQUE(message_id, reporter_id)
);

CREATE INDEX IF NOT EXISTS chat_reports_status_time
    ON chat_reports(resolved_at, created_at);

CREATE TABLE IF NOT EXISTS error_reports (
    id TEXT PRIMARY KEY,
    category TEXT NOT NULL,
    message TEXT NOT NULL,
    stack TEXT NOT NULL DEFAULT '',
    app_version TEXT NOT NULL DEFAULT '',
    created_at INTEGER NOT NULL,
    resolved_at INTEGER
);

CREATE INDEX IF NOT EXISTS error_reports_status_time
    ON error_reports(resolved_at, created_at);

CREATE TABLE IF NOT EXISTS chat_bans (
    user_id TEXT PRIMARY KEY,
    reason TEXT NOT NULL DEFAULT '',
    created_at INTEGER NOT NULL,
    expires_at INTEGER
);

CREATE TABLE IF NOT EXISTS chat_rate_limits (
    user_id TEXT PRIMARY KEY,
    window_started_at INTEGER NOT NULL,
    message_count INTEGER NOT NULL
);
