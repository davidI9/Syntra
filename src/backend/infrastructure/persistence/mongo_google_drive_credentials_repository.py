from datetime import datetime

from motor.motor_asyncio import AsyncIOMotorDatabase

from domain.models.google_drive_credentials import GoogleDriveCredentials


class MongoGoogleDriveCredentialsRepository:
    """Persistencia de credenciales de Google Drive por usuario"""

    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db
        self.collection = db["google_drive_credentials"]

    async def upsert_for_api_key(self, api_key_hash: str, client_id: str, client_secret: str) -> None:
        await self.collection.update_one(
            {"api_key_used": api_key_hash},
            {
                "$set": {
                    "client_id": client_id,
                    "client_secret": client_secret,
                    "updated_at": datetime.utcnow(),
                },
                "$setOnInsert": {
                    "created_at": datetime.utcnow(),
                },
            },
            upsert=True,
        )

    async def get_by_api_key(self, api_key_hash: str) -> GoogleDriveCredentials | None:
        doc = await self.collection.find_one({"api_key_used": api_key_hash})
        if not doc:
            return None

        return GoogleDriveCredentials(
            api_key_used=doc.get("api_key_used", api_key_hash),
            client_id=doc.get("client_id", ""),
            client_secret=doc.get("client_secret", ""),
            created_at=doc.get("created_at", datetime.utcnow()),
            updated_at=doc.get("updated_at", datetime.utcnow()),
        )