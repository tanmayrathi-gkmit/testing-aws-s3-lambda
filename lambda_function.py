import json
import boto3
import io
from PIL import Image

s3_client = boto3.client("s3")


def lambda_handler(event, context):
    """
    Lambda function triggered by S3 ObjectCreated event.
    Resizes and compresses the image.
    """
    print(f"🚀 Lambda started. Event: {json.dumps(event)}")

    for record in event["Records"]:
        bucket = record["s3"]["bucket"]["name"]
        key = record["s3"]["object"]["key"]
        print(f"📄 Processing file from bucket: {bucket}, key: {key}")

        # 1. Skip if already processed
        if "processed/" in key:
            print(f"⏭️ Skipping already processed file: {key}")
            continue

        # 2. Skip if format is not supported (like SVG)
        if key.lower().endswith(".svg"):
            print(f"⏭️ Skipping SVG file: {key} (Pillow does not support SVG)")
            continue

        try:
            # 1. Download the image from S3
            print(f"⏳ Downloading {key} from S3...")
            response = s3_client.get_object(Bucket=bucket, Key=key)
            image_content = response["Body"].read()
            print(f"✅ Downloaded {len(image_content)} bytes.")

            # 2. Process the image (Resize/Compress)
            print("⏳ Opening image with Pillow...")
            img = Image.open(io.BytesIO(image_content))
            print(f"✅ Image opened. Original size: {img.size}, Format: {img.format}")

            # Example: Resize to max 800px width while maintaining ratio
            print("⏳ Resizing image...")
            max_size = (800, 800)
            img.thumbnail(max_size, Image.Resampling.LANCZOS)
            print(f"✅ New size: {img.size}")

            # Save to buffer
            print("⏳ Saving compressed image to buffer...")
            buffer = io.BytesIO()
            img.save(buffer, format=img.format, quality=85)
            buffer.seek(0)
            print(f"✅ Final buffer size: {buffer.getbuffer().nbytes} bytes.")

            # 3. Upload back to S3 in a 'processed/' subfolder
            new_key = key.replace("uploads/", "processed/")
            print(f"⏳ Uploading processed image to: {new_key}...")

            s3_client.put_object(
                Bucket=bucket,
                Key=new_key,
                Body=buffer,
                ContentType=response["ContentType"],
            )
            print(f"🎉 Successfully completed processing for {key}")

        except Exception as e:
            print(f"❌ ERROR processing {key}: {str(e)}")
            import traceback

            print(traceback.format_exc())
            raise e

    return {"statusCode": 200, "body": json.dumps("Processing complete")}
