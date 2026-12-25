from fastapi import UploadFile


def validate_pdf_upload(filename: str, content: bytes, max_size_mb: int) -> None:
    if not filename.lower().endswith(".pdf"):
        raise ValueError("Only PDF files are accepted.")
    if len(content) > max_size_mb * 1024 * 1024:
        raise ValueError(f"PDF exceeds the {max_size_mb} MB file-size limit.")
    if not content.startswith(b"%PDF-"):
        raise ValueError("The uploaded file is not a valid PDF.")
