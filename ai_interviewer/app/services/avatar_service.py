from app.core.config import get_settings


class AvatarService:
    def __init__(self) -> None:
        self.settings = get_settings()

    def availability(self) -> dict:
        if not self.settings.beyond_presence_api_key:
            return {
                "available": False,
                "message": "Beyond Presence is not configured. Text mode remains available.",
            }
        return {
            "available": True,
            "message": "Beyond Presence integration requires provider-approved SDK configuration.",
        }

    def create_session(self) -> dict:
        availability = self.availability()
        if not availability["available"]:
            raise RuntimeError("Video avatar provider is unavailable")
        return {
            "provider": "Beyond Presence",
            "status": "credentials-configured",
            "message": "Configure the provider-approved browser SDK before production use.",
        }
