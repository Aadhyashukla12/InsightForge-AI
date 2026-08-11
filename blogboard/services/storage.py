import json
from pathlib import Path
from typing import Optional, List, Dict, Any

import boto3
from botocore.exceptions import ClientError

from blogboard.config.settings import app_settings


class R2StorageService:
    """
    Storage service supporting local development and Cloudflare R2.

    local -> stores files inside local storage/
    r2    -> uses Cloudflare R2
    """

    def __init__(self):
        self.mode = app_settings.storage.MODE

        if self.mode == "r2":
            self.bucket_name = app_settings.r2.BUCKET_NAME.strip(' ="\'')
            self.client = boto3.client(
                service_name="s3",
                endpoint_url=(
                    f"https://{app_settings.r2.ACCOUNT_ID}"
                    ".r2.cloudflarestorage.com"
                ),
                aws_access_key_id=app_settings.r2.ACCESS_KEY_ID,
                aws_secret_access_key=app_settings.r2.SECRET_ACCESS_KEY,
                region_name="auto"
            )
        else:
            self.local_root = Path("storage")
            self.local_root.mkdir(
                parents=True,
                exist_ok=True
            )

    def _local_path(self, key: str) -> Path:
        path = self.local_root / key
        path.parent.mkdir(
            parents=True,
            exist_ok=True
        )
        return path

    def get_object(self, key: str) -> Optional[str]:

        if self.mode == "local":
            path = self._local_path(key)

            if not path.exists():
                return None

            return path.read_text(
                encoding="utf-8"
            )

        try:
            response = self.client.get_object(
                Bucket=self.bucket_name,
                Key=key
            )

            return response["Body"].read().decode("utf-8")

        except ClientError as e:
            if e.response["Error"]["Code"] == "NoSuchKey":
                return None

            print(
                f"[ERROR] R2 error in get_object "
                f"({key}): {e}"
            )
            return None

    def put_object(
        self,
        key: str,
        data: str,
        content_type: str = "text/plain"
    ) -> bool:

        if self.mode == "local":
            path = self._local_path(key)

            path.write_text(
                data,
                encoding="utf-8"
            )

            print(f"  [LOCAL] Saved: {path}")
            return True

        try:
            self.client.put_object(
                Bucket=self.bucket_name,
                Key=key,
                Body=data.encode("utf-8"),
                ContentType=content_type
            )

            print(
                f"  [R2] Uploaded: "
                f"{self.bucket_name}/{key}"
            )

            return True

        except ClientError as e:
            print(
                f"[ERROR] Failed to upload "
                f"{key} to R2: {e}"
            )
            return False

    def get_json(
        self,
        key: str
    ) -> Optional[List[Dict[str, Any]]]:

        data = self.get_object(key)

        if data:
            try:
                return json.loads(data)

            except json.JSONDecodeError:
                print(
                    f"[WARN] Invalid JSON in {key}. "
                    "Starting fresh."
                )

        return []

    def get_articles_json(
        self,
        domain: str
    ) -> List[Dict[str, Any]]:

        return (
            self.get_json(
                f"blogs/{domain}/articles.json"
            )
            or []
        )

    def save_articles_json(
        self,
        domain: str,
        articles: List[Dict[str, Any]]
    ) -> bool:

        json_str = json.dumps(
            articles,
            indent=2,
            ensure_ascii=False
        )

        return self.put_object(
            f"blogs/{domain}/articles.json",
            json_str,
            content_type="application/json"
        )

    def get_recent_history(
        self,
        domain: str,
        limit: int = 3
    ) -> List[Dict[str, Any]]:

        articles = self.get_articles_json(domain)

        sorted_articles = sorted(
            articles,
            key=lambda x: x.get("date", ""),
            reverse=True
        )

        recent = sorted_articles[:limit]

        return [
            {
                "title": article.get("title"),
                "topic": article.get("topic"),
                "subtopics": article.get(
                    "subtopics",
                    ""
                )
            }
            for article in recent
        ]

    def get_all_domains_last_updated(
        self
    ) -> Dict[str, str]:

        latest_dates = {}

        for domain_slug in (
            app_settings.tags.model_dump().keys()
        ):
            articles = self.get_articles_json(
                domain_slug
            )

            if not articles:
                latest_dates[domain_slug] = "Never"
            else:
                sorted_articles = sorted(
                    articles,
                    key=lambda x: x.get(
                        "date",
                        ""
                    ),
                    reverse=True
                )

                latest_dates[domain_slug] = (
                    sorted_articles[0].get(
                        "date",
                        "Unknown"
                    )
                )

        return latest_dates