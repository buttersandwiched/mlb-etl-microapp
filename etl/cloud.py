from azure.storage.blob import BlobServiceClient
from dotenv import load_dotenv
import os
import boto3

def setup_aws_credentials():
    load_dotenv()

import logging
import boto3
from botocore.exceptions import ClientError
import os


def upload_file(file_name, bucket, object_name=None):
    """Upload a file to an S3 bucket

    :param file_name: File to upload
    :param bucket: Bucket to upload to
    :param object_name: S3 object name. If not specified then file_name is used
    :return: True if file was uploaded, else False
    """

    # If S3 object_name was not specified, use file_name
    if object_name is None:
        object_name = os.path.basename(file_name)

    # Upload the file
    s3_client = boto3.client('s3')
    try:
        response = s3_client.upload_file(file_name, bucket, object_name)
    except ClientError as e:
        logging.error(e)
        return Falsecd
    return True

def setup_azure_connection(account_name, account_key):
    load_dotenv()
    con = f"DefaultEndpointsProtocol=https;AccountName={account_name};AccountKey={account_key}"

    return BlobServiceClient.from_connection_string(con)


def write_to_blob(container_name, blob_name, data, overwrite=True):
    blob_service_client = setup_azure_connection(account_name=os.getenv("AZ_ACCOUNT_NAME"),
                                                 account_key=os.getenv("AZ_ACCOUNT_KEY"))

    container_client = blob_service_client.get_container_client(container_name)
    blob_client = container_client.get_blob_client(blob_name)

    return blob_client.upload_blob(data, overwrite=overwrite)

