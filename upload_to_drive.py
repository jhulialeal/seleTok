# upload_to_drive.py
import os
import pickle
import io
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseUpload
from google.auth.transport.requests import Request

SCOPES = ['https://www.googleapis.com/auth/drive.file']

def authenticate_google_drive():
    creds = None
    if os.path.exists('token.pickle'):
        with open('token.pickle', 'rb') as token:
            creds = pickle.load(token)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                'credentials.json', SCOPES)
            creds = flow.run_local_server(port=0)

        with open('token.pickle', 'wb') as token:
            pickle.dump(creds, token)

    service = build('drive', 'v3', credentials=creds)
    return service

def upload_csv_to_drive(service, rows, file_name, folder_id):
    
    import csv
    csv_buffer = io.StringIO()
    writer = csv.DictWriter(csv_buffer, fieldnames=["comment_id", "author_username", "text", "publication_date"])
    writer.writeheader()
    writer.writerows(rows)
    csv_buffer.seek(0)

    media = MediaIoBaseUpload(csv_buffer, mimetype='text/csv', resumable=True)
    file_metadata = {
        'name': file_name,
        'parents': [folder_id]
    }

    file = service.files().create(body=file_metadata, media_body=media, fields='id').execute()
    print(f"✅ Arquivo enviado para o Drive: {file_name} (ID: {file.get('id')})")
    return file
