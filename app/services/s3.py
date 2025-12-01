import boto3
from botocore.exceptions import ClientError
from fastapi import HTTPException, status, UploadFile
from typing import Optional
import uuid
from datetime import datetime
from app.config import settings


class S3Service:
    def __init__(self):
        self.s3_client = boto3.client(
            's3',
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            region_name=settings.AWS_REGION
        )
        self.bucket_name = settings.S3_BUCKET_NAME
        self.bucket_url = settings.S3_BUCKET_URL

    def generate_unique_filename(self, original_filename: str, user_id: int) -> str:
        """Generate unique filename for S3 upload"""
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        unique_id = str(uuid.uuid4())[:8]
        file_extension = original_filename.split('.')[-1] if '.' in original_filename else 'jpg'
        return f"posts/{user_id}/{timestamp}_{unique_id}.{file_extension}"

    async def upload_image(self, file: UploadFile, user_id: int, content: bytes = None) -> str:
        """Upload image to S3 and return the URL"""
        try:
            # Generate unique filename
            filename = self.generate_unique_filename(file.filename, user_id)

            # Read file content if not provided
            if content is None:
                await file.seek(0)  # Reset file pointer
                content = await file.read()

            # Upload to S3
            self.s3_client.put_object(
                Bucket=self.bucket_name,
                Key=filename,
                Body=content,
                ContentType=file.content_type
            )

            # Return the public URL
            image_url = f"{self.bucket_url}/{filename}"
            return image_url

        except ClientError as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to upload image to S3: {str(e)}"
            )
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to upload image: {str(e)}"
            )

    def delete_image(self, image_url: str) -> bool:
        """Delete image from S3"""
        try:
            # Extract the key from the URL
            key = image_url.replace(f"{self.bucket_url}/", "")

            # Delete from S3
            self.s3_client.delete_object(
                Bucket=self.bucket_name,
                Key=key
            )
            return True

        except ClientError as e:
            print(f"Failed to delete image from S3: {str(e)}")
            return False
        except Exception as e:
            print(f"Failed to delete image: {str(e)}")
            return False

    def get_presigned_url(self, image_url: str, expiration: int = 3600) -> Optional[str]:
        """Generate presigned URL for private images (if needed in future)"""
        try:
            key = image_url.replace(f"{self.bucket_url}/", "")

            presigned_url = self.s3_client.generate_presigned_url(
                'get_object',
                Params={
                    'Bucket': self.bucket_name,
                    'Key': key
                },
                ExpiresIn=expiration
            )
            return presigned_url

        except ClientError:
            return None


# Global S3 service instance
s3_service = S3Service()
