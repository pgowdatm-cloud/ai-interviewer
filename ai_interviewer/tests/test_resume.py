from app.core.security import validate_pdf_upload


def test_rejects_non_pdf_extension():
    try:
        validate_pdf_upload("resume.txt", b"%PDF-1.4", 5)
    except ValueError as exc:
        assert "PDF" in str(exc)
    else:
        raise AssertionError("Expected invalid extension to fail")


def test_rejects_fake_pdf_content():
    try:
        validate_pdf_upload("resume.pdf", b"not-a-pdf", 5)
    except ValueError as exc:
        assert "valid PDF" in str(exc)
    else:
        raise AssertionError("Expected fake PDF content to fail")
