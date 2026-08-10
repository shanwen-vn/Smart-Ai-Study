import io
import os

from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload, MediaIoBaseDownload

from app.core.config import settings

SCOPES = ["https://www.googleapis.com/auth/drive"]


def get_drive_service():
    """Create a Google Drive API client."""
    credentials_path = (
        os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
        or settings.GOOGLE_APPLICATION_CREDENTIALS
    )

    if not os.path.exists(credentials_path):
        raise FileNotFoundError(
            f"Không tìm thấy Google credentials tại: {credentials_path}"
        )

    credentials = service_account.Credentials.from_service_account_file(
        credentials_path,
        scopes=SCOPES,
    )

    return build("drive", "v3", credentials=credentials)


def upload_file_to_drive(
    file_path: str,
    mime_type: str | None,
    custom_filename: str | None = None,
) -> dict:
    """Upload a local file to the configured Google Drive folder."""
    if not settings.GOOGLE_DRIVE_FOLDER_ID:
        raise RuntimeError("Chưa cấu hình GOOGLE_DRIVE_FOLDER_ID.")

    service = get_drive_service()
    filename = custom_filename or os.path.basename(file_path)

    file_metadata = {
        "name": filename,
        "parents": [settings.GOOGLE_DRIVE_FOLDER_ID],
    }

    media = MediaFileUpload(
        file_path,
        mimetype=mime_type or "application/octet-stream",
        resumable=True,
    )

    uploaded = (
        service.files()
        .create(
            body=file_metadata,
            media_body=media,
            fields="id, webViewLink, webContentLink",
        )
        .execute()
    )

    return {
        "file_id": uploaded.get("id"),
        "view_link": uploaded.get("webViewLink"),
        "download_link": uploaded.get("webContentLink"),
    }


def download_file_from_drive(file_id: str) -> tuple[bytes, str]:
    """Download a Drive file and return its bytes and MIME type."""
    service = get_drive_service()

    metadata = (
        service.files()
        .get(fileId=file_id, fields="id,mimeType,name")
        .execute()
    )

    buffer = io.BytesIO()
    request = service.files().get_media(fileId=file_id)
    downloader = MediaIoBaseDownload(buffer, request)

    done = False
    while not done:
        _, done = downloader.next_chunk()

    return buffer.getvalue(), metadata.get(
        "mimeType",
        "application/octet-stream",
    )
