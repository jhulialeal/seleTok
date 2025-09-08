import io
import pandas as pd
from googleapiclient.http import MediaIoBaseUpload
from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
import os
import pickle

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
                'client_secret_2_422248319275-kmk8t1f6so9ul1brkpp674c6fmr7i3me.apps.googleusercontent.com.json', SCOPES)
            creds = flow.run_local_server(port=0)

        with open('token.pickle', 'wb') as token:
            pickle.dump(creds, token)

    service = build('drive', 'v3', credentials=creds)
    return service

def upload_csv_to_drive(service, rows, file_name, folder_id):
    
    if isinstance(rows, list):
        df = pd.DataFrame(rows)
    else:
        df = rows

    # Cria CSV em memória
    csv_buffer = io.StringIO()
    df.to_csv(csv_buffer, index=False)
    csv_buffer.seek(0)

    media = MediaIoBaseUpload(io.BytesIO(csv_buffer.getvalue().encode('utf-8')),
                              mimetype='text/csv',
                              resumable=True)

    file_metadata = {
        'name': file_name,
        'parents': [folder_id]
    }

    file = service.files().create(
        body=file_metadata,
        media_body=media,
        fields='id'
    ).execute()

    print(f"Arquivo enviado para o Drive: {file_name}, id: {file.get('id')}")