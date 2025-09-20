"""
Cloudinary utility functions for Nano Banana web app
"""

import os
import io
import time
import requests
from typing import Optional, Union
from PIL import Image
import cloudinary
import cloudinary.uploader
import cloudinary.api
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class CloudinaryManager:
    """Manages Cloudinary operations for the image studio"""
    
    def __init__(self):
        """Initialize Cloudinary configuration"""
        cloudinary.config(
            cloud_name=os.getenv('CLOUDINARY_CLOUD_NAME'),
            api_key=os.getenv('CLOUDINARY_API_KEY'),
            api_secret=os.getenv('CLOUDINARY_API_SECRET'),
            secure=True
        )
        
        self.client_folder = os.getenv('CLIENT_FOLDER_NAME', 'default_client')
        
        # Validate configuration
        if not all([
            os.getenv('CLOUDINARY_CLOUD_NAME'),
            os.getenv('CLOUDINARY_API_KEY'),
            os.getenv('CLOUDINARY_API_SECRET')
        ]):
            raise ValueError("Missing Cloudinary configuration. Please set environment variables.")
    
    def upload_image(self, image_data: Union[bytes, Image.Image, str], 
                    folder_type: str = "generated",
                    filename: Optional[str] = None) -> dict:
        """
        Upload image to Cloudinary
        
        Args:
            image_data: Image bytes, PIL Image, or file path
            folder_type: 'input', 'generated', or 'edited'
            filename: Optional custom filename
            
        Returns:
            dict: Upload result with URL and public_id
        """
        try:
            timestamp = int(time.time())
            
            if filename is None:
                filename = f"image_{timestamp}"
            else:
                # Remove extension from filename
                filename = os.path.splitext(filename)[0]
            
            # Create folder structure: client_name/folder_type/
            folder_path = f"{self.client_folder}/{folder_type}"
            
            # Handle different input types
            if isinstance(image_data, str) and os.path.exists(image_data):
                # File path
                upload_result = cloudinary.uploader.upload(
                    image_data,
                    folder=folder_path,
                    public_id=f"{filename}_{timestamp}",
                    resource_type="image",
                    overwrite=True
                )
            elif isinstance(image_data, Image.Image):
                # PIL Image
                img_bytes = io.BytesIO()
                image_data.save(img_bytes, format='PNG')
                img_bytes.seek(0)
                
                upload_result = cloudinary.uploader.upload(
                    img_bytes,
                    folder=folder_path,
                    public_id=f"{filename}_{timestamp}",
                    resource_type="image",
                    overwrite=True
                )
            else:
                # Bytes
                upload_result = cloudinary.uploader.upload(
                    image_data,
                    folder=folder_path,
                    public_id=f"{filename}_{timestamp}",
                    resource_type="image",
                    overwrite=True
                )
            
            return {
                'success': True,
                'url': upload_result.get('secure_url'),
                'public_id': upload_result.get('public_id'),
                'width': upload_result.get('width'),
                'height': upload_result.get('height'),
                'bytes': upload_result.get('bytes'),
                'format': upload_result.get('format')
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def download_image_from_url(self, cloudinary_url: str) -> Optional[Image.Image]:
        """
        Download image from Cloudinary URL
        
        Args:
            cloudinary_url: Cloudinary image URL
            
        Returns:
            PIL Image or None if failed
        """
        try:
            response = requests.get(cloudinary_url, timeout=30)
            response.raise_for_status()
            
            image = Image.open(io.BytesIO(response.content))
            return image
            
        except Exception as e:
            print(f"Error downloading image: {e}")
            return None
    
    def validate_cloudinary_url(self, url: str) -> bool:
        """
        Validate if URL is a proper Cloudinary URL
        
        Args:
            url: URL to validate
            
        Returns:
            bool: True if valid Cloudinary URL
        """
        if not url:
            return False
        
        # Basic Cloudinary URL validation
        cloudinary_domains = [
            'res.cloudinary.com',
            'cloudinary.com'
        ]
        
        return any(domain in url for domain in cloudinary_domains)
    
    def get_image_info(self, public_id: str) -> dict:
        """
        Get information about an image in Cloudinary
        
        Args:
            public_id: Cloudinary public ID
            
        Returns:
            dict: Image information or error
        """
        try:
            result = cloudinary.api.resource(public_id)
            return {
                'success': True,
                'width': result.get('width'),
                'height': result.get('height'),
                'format': result.get('format'),
                'bytes': result.get('bytes'),
                'created_at': result.get('created_at'),
                'url': result.get('secure_url')
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def delete_image(self, public_id: str) -> dict:
        """
        Delete image from Cloudinary
        
        Args:
            public_id: Cloudinary public ID
            
        Returns:
            dict: Deletion result
        """
        try:
            result = cloudinary.uploader.destroy(public_id)
            return {
                'success': result.get('result') == 'ok',
                'result': result.get('result')
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def list_images(self, folder_type: str = "generated", max_results: int = 50) -> dict:
        """
        List images in a specific folder
        
        Args:
            folder_type: Folder to search in
            max_results: Maximum number of results
            
        Returns:
            dict: List of images or error
        """
        try:
            folder_path = f"{self.client_folder}/{folder_type}"
            
            result = cloudinary.api.resources(
                type="upload",
                prefix=folder_path,
                max_results=max_results,
                resource_type="image"
            )
            
            return {
                'success': True,
                'images': result.get('resources', []),
                'total_count': result.get('total_count', 0)
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }