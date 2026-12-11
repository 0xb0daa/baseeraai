"""Remove expired uploads and authentication records."""

from sqlalchemy import delete, update

from backend.database import Document, Refresh, Settings, database, now


def main():
    engine, sessions = database(Settings().database_url)
    try:
        with sessions.begin() as db:
            expired = db.execute(
                update(Document)
                .where(Document.expires_at <= now())
                .values(
                    original=None,
                    expires_at=None,
                )
            ).rowcount
            sessions_removed = db.execute(delete(Refresh).where(Refresh.expires <= now())).rowcount
        print(f"Purged {expired} originals and {sessions_removed} expired authentication records.")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
