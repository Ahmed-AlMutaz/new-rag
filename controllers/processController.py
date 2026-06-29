from .BaseController import BaseController
from .ProjectController import ProjectController
import os
from langchain_unstructured import UnstructuredLoader
from models import ProcessingEnum, DataChunk
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_classic.retrievers import ParentDocumentRetriever
import uuid
from bson.objectid import ObjectId


class ProcessController (BaseController):
    def __init__(self , project_id:str):
        super().__init__()

        self.project_id = project_id
        self.project_path = ProjectController().get_project_path(project_id=project_id)

    def get_file_extension(self,file_id:str):
        return os.path.splitext(file_id)[1]
    
    def get_file_loader(self,file_id:str):
        file_extension = self.get_file_extension(file_id=file_id)
        file_path = os.path.join(
            self.project_path ,
            file_id
            )
        
        unstructured_kwargs = {
            "file_path": file_path,
            "strategy": "auto",
            "chunking_strategy": "by_title",  
            "max_characters": 1500,           
            "combine_under_n_chars": 500      
        }

        if file_extension == ".txt":
            return UnstructuredLoader(encoding="utf-8", **unstructured_kwargs)

        elif file_extension == ".pdf":
            return UnstructuredLoader(**unstructured_kwargs)

        elif file_extension == ".docx":
            return UnstructuredLoader(encoding="utf-8", **unstructured_kwargs)


        raise ValueError(f"Unsupported file type: {file_extension}")
    

    
    def get_file_content(self,file_id:str):
        loader = self.get_file_loader(file_id=file_id)
        return loader.load()
    

    def process_file_content(
            self, 
            file_content: list, 
            vectorstore, 
            docstore, 
            chunk_size: int = 100,       
            overlap_size: int = 20      
        ):

            text_splitter = RecursiveCharacterTextSplitter(
                chunk_size=chunk_size, 
                chunk_overlap=overlap_size,
                length_function=len
            )
            
            chunks = ParentDocumentRetriever(
                vectorstore=vectorstore,
                docstore=docstore,
                child_splitter=text_splitter, 
            )
            parent_ids = [str(uuid.uuid4()) for _ in range(len(file_content))]

            chunks.add_documents(file_content, ids=parent_ids)
            
            return chunks , {"total_parents_stored": len(parent_ids)}, parent_ids

    def process_file_content_to_chunks(
        self, 
        file_content: list, 
        chunk_size: int = 100,       
        overlap_size: int = 20      
    ):
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size, 
            chunk_overlap=overlap_size,
            length_function=len
        )
        
        data_chunks = []
        parent_stats = []

        # Convert to ObjectId only if it is a valid 24-character hex string
        proj_id = self.project_id
        if ObjectId.is_valid(proj_id):
            proj_id = ObjectId(proj_id)

        for parent_doc in file_content:
            parent_id = str(uuid.uuid4())
            parent_text = parent_doc.page_content
            parent_metadata = parent_doc.metadata or {}
            
            split_texts = text_splitter.split_text(parent_text)
            
            for order, text in enumerate(split_texts):
                chunk = DataChunk(
                    chunk_text=text,
                    chunk_metadata={**parent_metadata, "original_chunk_order": order},
                    chunk_order=order,
                    chunk_project_id=proj_id,
                    parent_id=parent_id,
                    parent_text=parent_text
                )
                data_chunks.append(chunk)
                
            parent_stats.append({
                "parent_id": parent_id,
                "chunks_count": len(split_texts)
            })
            
        summary = {
            "total_parents_processed": len(file_content),
            "total_chunks_generated": len(data_chunks),
            "parent_stats": parent_stats
        }
        
        return data_chunks, summary

    def get_file_chunks(self, file_content: list, chunk_size: int = 100, overlap_size: int = 20):
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size, 
            chunk_overlap=overlap_size,
            length_function=len
        )
        
        file_chunks = []
        for parent_doc in file_content:
            parent_id = str(uuid.uuid4())
            parent_text = parent_doc.page_content
            parent_metadata = parent_doc.metadata or {}
            
            split_texts = text_splitter.split_text(parent_text)
            for text in split_texts:
                class Chunk:
                    pass
                chunk = Chunk()
                chunk.page_content = text
                chunk.chunk_metadata = parent_metadata
                chunk.parent_id = parent_id
                chunk.parent_text = parent_text
                file_chunks.append(chunk)
                
        return file_chunks