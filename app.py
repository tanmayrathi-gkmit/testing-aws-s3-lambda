import os
import time
import boto3
from fastapi import FastAPI, UploadFile, File, HTTPException
from botocore.exceptions import ClientError
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

app = FastAPI(title="AWS Image Upload Service")

# AWS Configuration
# Note: boto3 will automatically look for AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY
# in your environment variables.
S3_BUCKET_NAME = os.getenv("S3_BUCKET_NAME", "tanmay-image-lab-12345")
AWS_REGION = os.getenv("AWS_REGION", "us-east-1")

s3_client = boto3.client("s3", region_name=AWS_REGION)


def generate_presigned_url(s3_key: str, expiration: int = 3600):
    """
    Generate a pre-signed URL to share a private S3 object.
    """
    try:
        response = s3_client.generate_presigned_url(
            "get_object",
            Params={"Bucket": S3_BUCKET_NAME, "Key": s3_key},
            ExpiresIn=expiration,
        )
        return response
    except ClientError as e:
        print(f"Error generating presigned URL: {e}")
        return None


@app.get("/")
async def root():
    return {"message": "Welcome to the AWS S3 Image Upload API"}


@app.post("/upload/{user_id}")
async def upload_image(user_id: str, file: UploadFile = File(...)):
    """
    Upload an image to S3 using a structured path: {user_id}/uploads/{filename}
    """
    # 1. Validate file type (Restrict to common raster formats)
    supported_types = ["image/jpeg", "image/png", "image/webp"]
    if file.content_type not in supported_types:
        raise HTTPException(
            status_code=400, 
            detail=f"Unsupported image format: {file.content_type}. Please upload JPG, PNG, or WebP."
        )

    # 2. Generate a standard, safe filename (e.g., image_1711234567.png)
    file_extension = os.path.splitext(file.filename)[1].lower()
    timestamp = int(time.time())
    safe_filename = f"image_{timestamp}{file_extension}"
    
    # 3. Construct the S3 key: {user_id}/uploads/{safe_filename}
    s3_key = f"{user_id}/uploads/{safe_filename}"

    try:
        # Upload to S3
        s3_client.upload_fileobj(
            file.file,
            S3_BUCKET_NAME,
            s3_key,
            ExtraArgs={"ContentType": file.content_type},
        )

        return {
            "message": "Upload successful",
            "bucket": S3_BUCKET_NAME,
            "key": s3_key,
            "url": generate_presigned_url(s3_key),
        }
    except ClientError as e:
        print(f"S3 Upload Error: {e}")
        raise HTTPException(status_code=500, detail="Failed to upload to S3")
    except Exception as e:
        print(f"General Error: {e}")
        raise HTTPException(status_code=500, detail="Internal Server Error")


@app.get("/thumbnails/{user_id}")
async def list_thumbnails(user_id: str):
    """
    List all processed thumbnails (processed/) for a user.
    """
    return await _list_images_by_type(user_id, "processed")


@app.get("/originals/{user_id}")
async def list_originals(user_id: str):
    """
    List all original uploaded images (uploads/) for a user.
    """
    return await _list_images_by_type(user_id, "uploads")


async def _list_images_by_type(user_id: str, folder: str):
    prefix = f"{user_id}/{folder}/"

    try:
        response = s3_client.list_objects_v2(Bucket=S3_BUCKET_NAME, Prefix=prefix)

        images = []
        if "Contents" in response:
            for obj in response["Contents"]:
                key = obj["Key"]
                url = generate_presigned_url(key)
                images.append(
                    {
                        "filename": os.path.basename(key),
                        "key": key,
                        "url": url,
                        "size": obj["Size"],
                        "last_modified": obj["LastModified"].isoformat(),
                    }
                )

        return {
            "user_id": user_id,
            "type": folder,
            "count": len(images),
            "images": images,
        }
    except Exception as e:
        print(f"List S3 Error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to list {folder} from S3")
