from pydantic import BaseModel, Field , validator
from typing import List, Optional
from bson.objectid import ObjectId
from .data_chunk import PyObjectId

class Project(BaseModel):
    id: Optional[PyObjectId] = Field(default=None, alias="_id")
    project_id: str = Field(..., min_length=1)

    @validator('project_id')
    def validate_project_id(cls, value):
        if not value.isalnum():
            raise ValueError('project_id must be Alphanumeric')
        
        return value
    
    model_config = {
        "arbitrary_types_allowed": True,
        "populate_by_name": True,
    }


    @classmethod 
    def get_indexes(cls):
        return [
            
            {
                "keys": [("project_id", 1)],
                "name": "project_id_index_1",
                "unique": True
            }
            
            ]




