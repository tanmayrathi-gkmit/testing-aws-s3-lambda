#!/bin/bash

# Script to package Lambda function with dependencies using uv
# Usage: ./deploy_lambda.sh

echo "📦 Preparing Lambda deployment package..."

# 1. Create a temporary directory for the package (Clean start)
rm -rf dist/package
rm -f dist/lambda_function.zip
mkdir -p dist/package

# 2. Export dependencies from uv to requirements.txt
# We FILTER OUT Pillow because it is provided by the AWS Lambda Layer
# (Using -vi to be case-insensitive and exclude both Pillow and pillow)
uv export --format requirements.txt | grep -vi "pillow" > requirements.txt

# 3. Install dependencies into the package directory
# We use --no-deps to be safe since we already filtered requirements.txt
pip install --target ./dist/package -r requirements.txt

# 4. Copy the lambda function into the package directory
cp lambda_function.py dist/package/

# 5. Create the zip file
cd dist/package
zip -r ../lambda_function.zip .
cd ../..

echo "✅ Deployment package created at: dist/lambda_function.zip"
echo "🚀 You can now upload this zip file to your AWS Lambda function."
