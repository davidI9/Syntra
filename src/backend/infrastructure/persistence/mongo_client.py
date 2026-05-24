from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase


async def get_mongo_client(mongo_uri: str) -> AsyncIOMotorClient:
    """Crear y retornar cliente de MongoDB"""
    client = AsyncIOMotorClient(mongo_uri)
    return client


async def get_mongo_db(mongo_uri: str, db_name: str) -> AsyncIOMotorDatabase:
    """Obtener base de datos de MongoDB"""
    client = AsyncIOMotorClient(mongo_uri)
    db = client[db_name]
    return db


async def close_mongo_client(client: AsyncIOMotorClient) -> None:
    """Cerrar conexión con MongoDB"""
    client.close()
