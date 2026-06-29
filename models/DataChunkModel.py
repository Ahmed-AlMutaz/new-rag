from models.db_schemes.project import Project
from .BaseDataModel import BaseDataModel
from .db_schemes import DataChunk
from .enums.DataBaseEnum import DataBaseEnum
from bson.objectid import ObjectId
from pymongo import InsertOne, UpdateOne

class DataChunkModel(BaseDataModel):
    def __init__(self, db_client: object):
        super().__init__(db_client)
        self.collection = self.db_client[DataBaseEnum.COLLECTION_CHUNKS_NAME.value]


    
    @classmethod
    async def create_instance(cls, db_client: object):
        instance = cls(db_client)
        await instance.init_collection()
        return instance



    async def init_collection(self):
        self.collection = self.db_client[DataBaseEnum.COLLECTION_CHUNKS_NAME.value]
        indexes = DataChunk.get_indexes()
        for index in indexes:
            await self.collection.create_index(
                index["keys"],
                name=index["name"],
                unique=index["unique"]
                )


    async def insert_chunk(self, chunk: DataChunk) :
        result = await self.collection.insert_one(chunk.dict(by_alias=True, exclude_none=True))
        chunk.id = result.inserted_id
        return chunk
    
    async def get_chunk(self, chunk_id: str):
        result = await self.collection.find_one({"_id": ObjectId(chunk_id)})
        if result:
            return DataChunk(**result)
        return None
    
    async def insert_many_chunks(self, chunks: list, batch_size: int = 100):
        for i in range(0, len(chunks), batch_size):
            batch = chunks[i:i + batch_size]
            operations = [InsertOne(chunk.dict(by_alias=True, exclude_none=True)) for chunk in batch]
            await self.collection.bulk_write(operations)

        return len(chunks)

    async def delete_chunks_by_project_id(self, project_id: str) -> int:
        proj_id = project_id
        if ObjectId.is_valid(proj_id):
            proj_id = ObjectId(proj_id)
            
        result = await self.collection.delete_many({"chunk_project_id": proj_id})
        return result.deleted_count
    




