# Google Drive File Uploader

A simple, robust Python CLI script to upload files to Google Drive using the Google Drive API v3. Features resumable uploads and progress updates.

## Prerequisites

1. **Python 3**: Make sure Python 3 is installed.
2. **Google Cloud Project**:
   - Go to the [Google Cloud Console](https://console.cloud.google.com/).
   - Create a project.
   - Go to **API & Services > Library**, search for **Google Drive API**, and click **Enable**.
3. **OAuth Consent Screen**:
   - Go to **API & Services > OAuth consent screen**.
   - Select **External** and configure the basic app details.
   - In **Scopes**, add the `.../auth/drive.file` scope (or let the app request it at auth time).
   - In **Test Users**, add your Google email address.
4. **Credentials File**:
   - Go to **API & Services > Credentials**.
   - Click **Create Credentials** and select **OAuth client ID**.
   - Select **Desktop app** as the application type.
   - Download the client secrets JSON file.
   - Rename this file to `credentials.json` and place it in this directory.

## Installation

Inside this directory (`drive_uploader`), install the dependencies in the virtual environment:

```powershell
# If not already done:
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
```

## Usage

Run the script from your terminal:

```powershell
.\.venv\Scripts\python upload.py <PATH_TO_LOCAL_FILE> [options]
```

### Options

- `--name <NAME>`: Name to give the file in Google Drive (defaults to local file name).
- `--folder-id <FOLDER_ID>`: Upload the file into a specific Google Drive folder ID.
- `--mimetype <MIME_TYPE>`: Explicit MIME type for the file (guesses MIME type if omitted).

### Examples

**Simple upload:**
```powershell
.\.venv\Scripts\python upload.py my_document.pdf
```

**Upload with a new name to a specific folder:**
```powershell
.\.venv\Scripts\python upload.py image.png --name "vacation_pic.png" --folder-id "1abc123xyzFolderId"
```

## Security Note

- **Never** share or commit `credentials.json` or `token.json` to public version control. They are ignored by the `.gitignore` in this project.
