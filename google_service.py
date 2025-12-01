from google.oauth2 import service_account
from googleapiclient.discovery import build

def create_service_account_service(json_key_file, api_name, api_version, scopes):
    credentials = service_account.Credentials.from_service_account_file(
        json_key_file,
        scopes=scopes,
    )
    return build(api_name, api_version, credentials=credentials)
