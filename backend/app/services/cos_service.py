"""
Tencent Cloud COS Service

Handles file operations with Tencent Cloud Object Storage Service (COS).
"""
import os
import logging
from typing import Optional
from qcloud_cos import CosConfig, CosS3Client
from datetime import timedelta

from app.database.config import TencentCOSConfig

logger = logging.getLogger(__name__)


class COSService:
    """
    Tencent Cloud COS service wrapper.

    Provides methods for uploading, downloading, and deleting files from COS.
    """

    def __init__(self):
        """Initialize COS client"""
        self.client = None
        self.bucket = TencentCOSConfig.BUCKET
        self.region = TencentCOSConfig.REGION

        if TencentCOSConfig.is_configured():
            try:
                config = CosConfig(
                    Region=self.region,
                    SecretId=TencentCOSConfig.SECRET_ID,
                    SecretKey=TencentCOSConfig.SECRET_KEY,
                )
                self.client = CosS3Client(config)
                logger.info("COS client initialized successfully")
            except Exception as e:
                logger.error(f"Failed to initialize COS client: {e}")
                self.client = None

    def is_available(self) -> bool:
        """Check if COS service is available"""
        return self.client is not None

    async def upload_file(
        self,
        filename: str,
        file_content: bytes,
        content_type: str = "video/mp4"
    ) -> str:
        """
        Upload a file to COS.

        Args:
            filename: Name of the file in COS
            file_content: File content as bytes
            content_type: MIME type of the file

        Returns:
            URL of the uploaded file

        Raises:
            Exception: If upload fails
        """
        if not self.is_available():
            raise Exception("COS service not available")

        try:
            # Upload file
            response = self.client.put_object(
                Bucket=self.bucket,
                Key=filename,
                Body=file_content,
                ContentType=content_type
            )

            # Generate URL
            if TencentCOSConfig.CDN_DOMAIN:
                url = f"https://{TencentCOSConfig.CDN_DOMAIN}/{filename}"
            else:
                url = f"https://{self.bucket}.cos.{self.region}.myqcloud.com/{filename}"

            logger.info(f"File uploaded to COS: {url}")
            return url

        except Exception as e:
            logger.error(f"Failed to upload file to COS: {e}")
            raise

    def download_file(self, filename: str, local_path: str) -> str:
        """
        Download a file from COS.

        Args:
            filename: Name of the file in COS
            local_path: Local path to save the file

        Returns:
            Local path of the downloaded file

        Raises:
            Exception: If download fails
        """
        if not self.is_available():
            raise Exception("COS service not available")

        try:
            response = self.client.get_object(
                Bucket=self.bucket,
                Key=filename
            )

            # Save to local file
            os.makedirs(os.path.dirname(local_path), exist_ok=True)
            with open(local_path, 'wb') as f:
                f.write(response['Body'].get_raw_stream().read())

            logger.info(f"File downloaded from COS: {local_path}")
            return local_path

        except Exception as e:
            logger.error(f"Failed to download file from COS: {e}")
            raise

    def delete_file(self, filename: str) -> bool:
        """
        Delete a file from COS.

        Args:
            filename: Name of the file in COS

        Returns:
            True if successful

        Raises:
            Exception: If deletion fails
        """
        if not self.is_available():
            raise Exception("COS service not available")

        try:
            self.client.delete_object(
                Bucket=self.bucket,
                Key=filename
            )

            logger.info(f"File deleted from COS: {filename}")
            return True

        except Exception as e:
            logger.error(f"Failed to delete file from COS: {e}")
            raise

    def get_presigned_url(
        self,
        filename: str,
        expires: int = 3600
    ) -> Optional[str]:
        """
        Generate a presigned URL for temporary access.

        Args:
            filename: Name of the file in COS
            expires: Expiration time in seconds

        Returns:
            Presigned URL or None if COS is not available
        """
        if not self.is_available():
            return None

        try:
            url = self.client.get_presigned_url(
                Method='GET',
                Bucket=self.bucket,
                Key=filename,
                Expired=expires
            )
            return url

        except Exception as e:
            logger.error(f"Failed to generate presigned URL: {e}")
            return None

    def list_files(
        self,
        prefix: str = "",
        max_keys: int = 100
    ) -> list:
        """
        List files in COS with a given prefix.

        Args:
            prefix: Prefix to filter files
            max_keys: Maximum number of keys to return

        Returns:
            List of file information

        Raises:
            Exception: If listing fails
        """
        if not self.is_available():
            raise Exception("COS service not available")

        try:
            response = self.client.list_objects(
                Bucket=self.bucket,
                Prefix=prefix,
                MaxKeys=max_keys
            )

            files = []
            if 'Contents' in response:
                for obj in response['Contents']:
                    files.append({
                        'key': obj['Key'],
                        'size': obj['Size'],
                        'last_modified': obj['LastModified'],
                        'etag': obj['ETag']
                    })

            return files

        except Exception as e:
            logger.error(f"Failed to list files from COS: {e}")
            raise
