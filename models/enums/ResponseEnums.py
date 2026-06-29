from enum import Enum

class ResponseSignal (Enum):



    FILE_VALIDATED_SUCCESS = "file_validated_successfully"
    FILE_TYPE_NOT_SUPPORTED = "File type is not allowed"
    FILE_SIZE_EXCEEDED = "File size exceeds the maximum limit."
    FILE_UPLOAD_SUCCESS = "File_uploaded_success."
    FILE_UPLOAD_FAILED = "File_uploaded_failed"
    PROCESSING_FAILED = "File_processing_failed"
    PROCESSING_SUCCESS = "File_processing_success"

    