import os
import sys
import argparse
import mimetypes
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

# Scopes needed for this tool. Using 'drive.file' grants permission to see/edit
# only files uploaded or created by this script, which is a security best practice.
SCOPES = ['https://www.googleapis.com/auth/drive.file']

def authenticate():
    """Authenticates the user and returns the Drive API service."""
    creds = None
    # token.json stores access and refresh tokens, created automatically
    # when the authorization flow completes for the first time.
    if os.path.exists('token.json'):
        creds = Credentials.from_authorized_user_file('token.json', SCOPES)
        
    # If there are no valid credentials, prompt the user to log in.
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
            except Exception:
                creds = None
        
        if not creds or not creds.valid:
            # Try to use Application Default Credentials (ADC) as a fallback
            try:
                import google.auth
                creds, _ = google.auth.default(scopes=SCOPES)
                # Verify credentials work by building a service and testing it
                test_service = build('drive', 'v3', credentials=creds)
                test_service.files().list(pageSize=1).execute()
                print("Authenticated successfully using Application Default Credentials (ADC).")
            except Exception:
                creds = None
                
            if not creds or not creds.valid:
                if not os.path.exists('credentials.json'):
                    print("Error: 'credentials.json' not found and ADC is not configured/authorized for Drive.", file=sys.stderr)
                    print("\nTo setup credentials:", file=sys.stderr)
                    print("1. Go to Google Cloud Console (https://console.cloud.google.com/)", file=sys.stderr)
                    print("2. Enable the Google Drive API for your project.", file=sys.stderr)
                    print("3. Create an OAuth client ID (Application type: Desktop App).", file=sys.stderr)
                    print("4. Download the client secrets JSON file, rename it to 'credentials.json',", file=sys.stderr)
                    print("   and place it in this directory.", file=sys.stderr)
                    print("\nAlternatively, run this command in your terminal to authenticate via gcloud ADC with the Drive scope:", file=sys.stderr)
                    print("gcloud auth application-default login --scopes=https://www.googleapis.com/auth/drive.file,https://www.googleapis.com/auth/cloud-platform", file=sys.stderr)
                    sys.exit(1)
                
                try:
                    flow = InstalledAppFlow.from_client_secrets_file('credentials.json', SCOPES)
                    creds = flow.run_local_server(port=0)
                    # Save the credentials for the next run
                    with open('token.json', 'w') as token:
                        token.write(creds.to_json())
                except Exception as flow_err:
                    print(f"Error during OAuth flow: {flow_err}", file=sys.stderr)
                    print("\nIf this is a web client credential and you hit a redirect_uri_mismatch error, you can instead run this command to authenticate via gcloud ADC:", file=sys.stderr)
                    print("gcloud auth application-default login --scopes=https://www.googleapis.com/auth/drive.file,https://www.googleapis.com/auth/cloud-platform", file=sys.stderr)
                    sys.exit(1)
            
    return build('drive', 'v3', credentials=creds)

def upload_file(file_path, drive_filename=None, folder_id=None, mimetype=None):
    """Uploads a file to Google Drive."""
    if not os.path.exists(file_path):
        print(f"Error: Local file '{file_path}' does not exist.", file=sys.stderr)
        return None

    # Resolve absolute path
    file_path = os.path.abspath(file_path)
    
    # Auto-detect mimetype if not provided
    if not mimetype:
        mimetype, _ = mimetypes.guess_type(file_path)
        if not mimetype:
            mimetype = 'application/octet-stream' # default binary type

    # Determine filename on Drive
    if not drive_filename:
        drive_filename = os.path.basename(file_path)

    # Authenticate and construct Drive service
    try:
        service = authenticate()
    except Exception as e:
        print(f"Authentication failed: {e}", file=sys.stderr)
        sys.exit(1)

    # Define metadata
    file_metadata = {
        'name': drive_filename
    }
    if folder_id:
        file_metadata['parents'] = [folder_id]

    try:
        media = MediaFileUpload(file_path, mimetype=mimetype, resumable=True)
    except Exception as e:
        print(f"Failed to prepare file: {e}", file=sys.stderr)
        return None

    print(f"Uploading '{drive_filename}' ({mimetype})...")

    try:
        request = service.files().create(
            body=file_metadata,
            media_body=media,
            fields='id, name, webViewLink'
        )
        
        response = None
        while response is None:
            status, response = request.next_chunk()
            if status:
                print(f"Upload progress: {int(status.progress() * 100)}%", end='\r')
                sys.stdout.flush()

        print("\nUpload complete!")
        print(f"File Name: {response.get('name')}")
        print(f"File ID:   {response.get('id')}")
        print(f"View Link: {response.get('webViewLink')}")
        return response

    except HttpError as error:
        print(f"\nAn API error occurred: {error}", file=sys.stderr)
        return None
    except Exception as e:
        print(f"\nAn unexpected error occurred: {e}", file=sys.stderr)
        return None

def main():
    parser = argparse.ArgumentParser(description="Upload a local file to Google Drive.")
    parser.add_argument("file_path", help="Path to the local file to upload.")
    parser.add_argument("--name", help="Name to give the file in Google Drive (defaults to local file name).")
    parser.add_argument("--folder-id", help="The Google Drive folder ID to upload the file into.")
    parser.add_argument("--mimetype", help="Explicit MIME type for the file (guesses MIME type if omitted).")

    args = parser.parse_args()
    upload_file(args.file_path, args.name, args.folder_id, args.mimetype)

if __name__ == '__main__':
    main()
