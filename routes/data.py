from fastapi import FastAPI,APIRouter,Depends, HTTPException,UploadFile,status, Request
from fastapi.responses import JSONResponse
from helpers.config import get_settings , settings 
from controllers import DataController, ProjectController , ProcessController
import os 
import aiofiles
from models import ResponseSignal, DataChunkModel, DataChunk
import logging 
from .schemes.data import ProcessRequest
from langchain_huggingface import HuggingFaceEmbeddings
import base64
import zlib
import json  
from models.ProjectModel import ProjectModel
from models.DataChunkModel import DataChunkModel

embeddings = HuggingFaceEmbeddings(model_name="./bge-small-local")

logger = logging.getLogger("uvicorn.error")


data_router = APIRouter(

    prefix = "/api/v1/data",
    tags=["api_v1","data"]
)

@data_router.post("/upload/{project_id}")
async def upload_data(request: Request, project_id:str,file:UploadFile , app_settings:settings = Depends(get_settings)):

    project_model = await ProjectModel.create_instance(db_client=request.app.db_client)
    project = await project_model.get_project_or_create_one(project_id=project_id)

    


    data_controller = DataController()
    is_valid ,result_signal = data_controller.validate_uploaded_file(file=file)


    if not is_valid:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"signal":result_signal}
        )
    
    project_dir_path = ProjectController().get_project_path(project_id=project_id)

    file_path , file_id = data_controller.generate_unique_filepath(
         orig_filename=file.filename ,
         project_id=project_id
         )


    try :
         
        async with aiofiles.open(file_path , "wb") as f :
            while chunk := await file.read(app_settings.FILE_DEFAULT_CHUNK_SIZE):
                await f.write(chunk)

    except Exception as e :

        logger.error(f"Error uploading file: {e}")
        
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={
                "signal":ResponseSignal.FILE_UPLOAD_FAILED.value,
                }
        )

    

    return JSONResponse(
        content={
             "signal":ResponseSignal.FILE_UPLOAD_SUCCESS.value ,
             "file_id":file_id
                }
        )



@data_router.post("/process/{project_id}")
async def process_endpoint(project_id: str, process_request: ProcessRequest, request: Request):
    file_id = process_request.file_id
    chunk_size = process_request.chunk_size
    overlap_size = process_request.overlap_size
    do_reset = process_request.do_reset

    project_model = await ProjectModel.create_instance(db_client=request.app.db_client)
    project = await project_model.get_project_or_create_one(project_id=project_id)

    try:
        db_client = request.app.db_client
        chunk_model = await DataChunkModel.create_instance(db_client=db_client)

        # Clear existing project chunks if do_reset is requested
        if do_reset == 1:
            await chunk_model.delete_chunks_by_project_id(project_id=str(project.id))

        process_controller = ProcessController(project_id=project_id)
        file_content = process_controller.get_file_content(file_id=file_id)

        # Process and split file content into raw chunk structures
        file_chunks = process_controller.get_file_chunks(
            file_content=file_content,
            chunk_size=chunk_size,
            overlap_size=overlap_size
        )
 
        # Map using the exact list comprehension (with project.id)
        file_chuunks_records = [
            DataChunk(
                chunk_text=chunk.page_content,
                chunk_metadata=chunk.chunk_metadata,
                chunk_order=i+1,
                chunk_project_id=project.id,  # project.id holds the database ObjectId/string
                parent_id=chunk.parent_id,
                parent_text=chunk.parent_text
            )
            for i, chunk in enumerate(file_chunks)
        ]

        # Save the chunks to MongoDB
        no_record = await chunk_model.insert_many_chunks(chunks=file_chuunks_records)
        return JSONResponse(
            content={
                "signal": ResponseSignal.PROCESSING_SUCCESS.value,
                "inserted_chunks": no_record
            })
    

    except Exception as e:
        print("🚨 Error during processing:", str(e)) 
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={
                "signal": ResponseSignal.PROCESSING_FAILED.value,
                "error": str(e)
            }
        )
    

