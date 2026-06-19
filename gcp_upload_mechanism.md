# Google Drive Uploader: Architecture & Auth Mechanism

This document details the complete technical mechanism of how the Python Drive Uploader interacts with Google Cloud Platform (GCP) and the Google Drive API to authenticate and securely upload files.

---

## 1. High-Level Architecture Overview

The uploader operates as a Python client utilizing the official Google API client libraries. Below is the sequence of components involved in uploading a file:

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant Python Uploader
    participant Local OS / ADC
    participant GCP Identity (OAuth)
    participant Google Drive API

    User->>Python Uploader: Run run_upload.ps1
    Python Uploader->>Local OS / ADC: Check token.json
    alt token.json exists
        Local OS / ADC-->>Python Uploader: Return OAuth Credentials
    else token.json missing
        Python Uploader->>Local OS / ADC: Check Application Default Credentials (ADC)
        alt ADC exists & valid for Drive
            Local OS / ADC-->>Python Uploader: Return ADC Credentials
        else ADC invalid / missing Drive scope
            Python Uploader->>GCP Identity (OAuth): Init Desktop Flow (using credentials.json)
            GCP Identity (OAuth)-->>User: Open Browser Console for Consent
            User->>GCP Identity (OAuth): Grant Access
            GCP Identity (OAuth)-->>Python Uploader: Return OAuth Token
            Python Uploader->>Local OS / ADC: Write token.json
        end
    end
    Python Uploader->>Google Drive API: Initialize drive (v3) client
    Python Uploader->>Google Drive API: Initiate Resumable Upload (files.create)
    loop Uploading Chunks
        Python Uploader->>Google Drive API: Stream next chunk of PDF
        Google Drive API-->>Python Uploader: Return Progress (e.g. 25%, 50%...)
    end
    Google Drive API-->>Python Uploader: Complete (File ID & webViewLink)
    Python Uploader-->>User: Display link to Drive file
```

---

## 2. The Authentication Engine

Authentication is divided into two primary methods in the uploader: **Application Default Credentials (ADC)** and **OAuth 2.0 Installed App Flow**.

### A. Application Default Credentials (ADC)
ADC is the standard way Google libraries automatically locate and load credentials without hardcoding secrets.
1. **Source Discovery**: The library checks locations in the following order:
   - The environment variable `GOOGLE_APPLICATION_CREDENTIALS` (pointing to a service account json file).
   - User credentials established via the `gcloud` CLI (stored in `%APPDATA%\gcloud\application_default_credentials.json` on Windows).
   - Metadata Server credentials (when running inside Google Cloud resources like GCE VMs, Cloud Functions, or Cloud Run).
2. **Quota Project**: Google Drive API requests are charged against a project quota. By configuring a **quota project** via `gcloud auth application-default set-quota-project <PROJECT_ID>`, client libraries automatically attach the billing header (`X-Goog-User-Project`) to incoming API calls.
3. **Scopes**: Standard ADC only requests access to Google Cloud APIs (`https://www.googleapis.com/auth/cloud-platform`). To interact with Google Drive, we explicitly request the `drive.file` scope when logging in:
   ```bash
   gcloud auth application-default login --scopes=https://www.googleapis.com/auth/drive.file,https://www.googleapis.com/auth/cloud-platform
   ```

### B. OAuth 2.0 Installed App Flow (Fallback)
If ADC is not available, the script falls back to user-interactive OAuth 2.0:
1. **Client ID Configuration (`credentials.json`)**: Contains the Client ID and Client Secret generated in the GCP Console.
2. **Local Loopback Server**: The `google-auth-oauthlib` library spins up a temporary web server on a random local port (e.g. `http://localhost:55015/`).
3. **Redirection & Authorization**: The default browser opens to Google's authentication page. Once authenticated, Google redirects the browser back to `http://localhost:<port>/`, delivering the temporary authorization code to the python script.
4. **Token Generation (`token.json`)**: The script exchanges the authorization code for an **Access Token** and a **Refresh Token**. It saves these locally to [token.json](file:///C:/Users/joydi/.gemini/antigravity/scratch/drive_uploader/token.json) so future executions bypass browser logins.

---

## 3. Scopes & API Enablement

GCP secures every service using a combination of **API enablement** and **OAuth scopes**.

* **API Enablement**: Even with valid credentials, GCP blocks traffic if the API itself is not activated in the target project. Running `gcloud services enable drive.googleapis.com` ensures that the project's API gateway accepts requests targeting Google Drive.
* **OAuth Scopes**: Scopes define the application's boundary of permission.
  
| Scope URI | Name | Access Level |
| :--- | :--- | :--- |
| `.../auth/drive` | Full Access | View, edit, create, and delete all Drive files. |
| `.../auth/drive.file` | Per-File Access | View, edit, and modify **only** files created or opened by this application. (Used in our uploader for security hygiene). |
| `.../auth/cloud-platform` | GCP Admin | Administer GCP resources (required by default for ADC calls). |

---

## 4. The Upload Process (Resumable Upload)

The actual file transfer utilizes the Google Drive API `v3` `files().create()` endpoint with a **resumable upload protocol**:

1. **MIME-Type Discovery**: The script uses Python's native `mimetypes` library to resolve file type (`application/pdf` for your resume).
2. **Metadata Setup**: Prepares a payload defining target attributes, such as name and destination folder parents.
3. **Resumable Chunks**: 
   ```python
   media = MediaFileUpload(file_path, mimetype=mimetype, resumable=True)
   ```
   Setting `resumable=True` instructs the Google client library to initiate an upload session. If the connection drops mid-way, the script can resume from the last successfully written byte rather than restarting from scratch.
4. **Progress Loop**:
   ```python
   while response is None:
       status, response = request.next_chunk()
   ```
   `next_chunk()` uploads a block of data, calculates progress, and reports the completion state.
