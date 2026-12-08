from dataclasses import dataclass

from django.conf import settings


@dataclass(frozen=True)
class FileStorageOptions:
    upload_path: str
    max_file_size_mb: int

    @classmethod
    def from_settings(cls):
        return cls(
            upload_path=settings.MEDIA_ROOT,
            max_file_size_mb=settings.FILE_UPLOAD_MAX_SIZE_MB,
        )


@dataclass(frozen=True)
class DatabaseOptions:
    connection_string: str

    @classmethod
    def from_settings(cls):
        db = settings.DATABASES["default"]
        return cls(
            connection_string=(
                f"mysql://{db['USER']}:{db['PASSWORD']}@"
                f"{db['HOST']}:{db['PORT']}/{db['NAME']}"
            )
        )
