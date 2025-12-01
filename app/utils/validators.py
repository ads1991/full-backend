from fastapi import HTTPException, UploadFile, status
from app.config import settings
from PIL import Image
import io


def validate_image_file(file: UploadFile) -> None:
    """Validate uploaded image file"""
    # Check content type
    if file.content_type not in settings.ALLOWED_IMAGE_TYPES_LIST:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid file type. Allowed types: {', '.join(settings.ALLOWED_IMAGE_TYPES_LIST)}"
        )

    # Check file size (this is approximate, actual check happens during upload)
    if file.size and file.size > settings.MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File too large. Maximum size: {settings.MAX_FILE_SIZE / (1024 * 1024)}MB"
        )


async def validate_and_process_image(file: UploadFile) -> bytes:
    """Validate and process uploaded image"""
    validate_image_file(file)

    # Read file content
    content = await file.read()

    # Check actual file size
    if len(content) > settings.MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File too large. Maximum size: {settings.MAX_FILE_SIZE / (1024 * 1024)}MB"
        )

    # Validate image can be opened
    try:
        image = Image.open(io.BytesIO(content))
        image.verify()
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or corrupted image file"
        )

    # Reset file pointer after verification
    await file.seek(0)
    content = await file.read()

    return content
