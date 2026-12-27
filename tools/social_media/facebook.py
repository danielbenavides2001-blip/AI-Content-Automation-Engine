import os
import random
import time
from pathlib import Path
from typing import Optional

import requests
from tools.common.base_model import BaseModelTool
from tools.common.messenger import Messenger


class FacebookTool(BaseModelTool):
    """
    Tool for interacting with Facebook Graph API.
    Handles video uploads (including Reels) and photo posts to a Facebook Page.
    """
    page_id: str
    access_token: str
    api_version: str = "v19.0"

    @property
    def base_url(self) -> str:
        return f"https://graph.facebook.com/{self.api_version}"

    @property
    def video_url(self) -> str:
        return f"https://graph-video.facebook.com/{self.api_version}"

    def upload_reel(
        self,
        file_path: Path,
        title: str = "",
        description: str = "",
        scheduled_publish_time: Optional[int] = None,
    ) -> str:
        """
        Uploads a vertical Reel to Facebook Page using the official Meta Video Reels API:
        POST /{page_id}/video_reels (start -> transfer -> finish).
        If scheduled_publish_time (future Unix timestamp) is supplied, schedules as SCHEDULED.
        """
        if not file_path.exists():
            raise FileNotFoundError(f"Reel video file not found: {file_path}")

        file_size = file_path.stat().st_size
        Messenger.info(f"📤 [Meta API] Starting Reel upload: {file_path.name} ({file_size / (1024*1024):.2f} MB)")

        max_attempts = 4
        base_delay = 5.0

        for attempt in range(1, max_attempts + 1):
            try:
                # 1. Start Phase
                start_res = requests.post(
                    f"{self.base_url}/{self.page_id}/video_reels",
                    json={"upload_phase": "start", "access_token": self.access_token}
                )
                start_res.raise_for_status()
                start_data = start_res.json()
                video_id = start_data["video_id"]
                upload_url = start_data["upload_url"]

                # 2. Transfer Phase
                headers = {
                    "Authorization": f"OAuth {self.access_token}",
                    "offset": "0",
                    "file_size": str(file_size)
                }
                with open(file_path, "rb") as f:
                    video_bytes = f.read()
                upload_res = requests.post(upload_url, headers=headers, data=video_bytes)
                upload_res.raise_for_status()

                # 3. Finish Phase
                finish_payload = {
                    "upload_phase": "finish",
                    "access_token": self.access_token,
                    "video_id": video_id,
                    "video_state": "SCHEDULED" if scheduled_publish_time else "PUBLISHED",
                    "description": description,
                    "title": title,
                }
                if scheduled_publish_time:
                    finish_payload["scheduled_publish_time"] = int(scheduled_publish_time)
                finish_res = requests.post(f"{self.base_url}/{self.page_id}/video_reels", json=finish_payload)
                finish_res.raise_for_status()
                Messenger.success(f"🎉 Reel published successfully! Video ID: {video_id}")
                return str(video_id)

            except Exception as e:
                Messenger.warning(f"⚠️ Attempt {attempt}/{max_attempts} failed to publish Reel: {str(e)}")
                if attempt == max_attempts:
                    raise e
                sleep_time = (base_delay * (2 ** (attempt - 1))) + random.uniform(1.0, 3.0)
                Messenger.warning(f"Sleeping for {sleep_time:.2f}s before retrying...")
                time.sleep(sleep_time)

    def upload_video(
        self,
        file_path: Optional[Path] = None,
        description: str = "",
        title: Optional[str] = None,
        **kwargs
    ) -> str:
        if file_path is None:
            file_path = kwargs.get("video_path")
        if not description and "caption" in kwargs:
            description = kwargs.get("caption")
        """
        Uploads a video to a Facebook Page using the resumable (chunked) upload API.
        Includes robust exponential backoff to handle transient Facebook 500 errors.
        """
        if not file_path.exists():
            raise FileNotFoundError(f"Video file not found: {file_path}")

        file_size = file_path.stat().st_size
        chunk_size = 10 * 1024 * 1024  # 10MB per chunk
        
        Messenger.info(f"🚀 Starting Facebook video upload: {file_path.name} ({file_size / (1024*1024):.2f} MB)")

        max_attempts = 4
        base_delay = 5.0

        for attempt in range(1, max_attempts + 1):
            try:
                # 1. START Phase
                params = {
                    "upload_phase": "start",
                    "file_size": file_size,
                    "access_token": self.access_token
                }
                
                response = requests.post(f"{self.video_url}/{self.page_id}/videos", params=params)
                response.raise_for_status()
                
                data = response.json()
                upload_session_id = data["upload_session_id"]
                video_id = data["video_id"]
                
                Messenger.info(f"   Upload session started: {upload_session_id}")

                # 2. TRANSFER Phase (Chunks)
                with open(file_path, "rb") as f:
                    start_offset = 0
                    while start_offset < file_size:
                        chunk = f.read(chunk_size)
                        end_offset = start_offset + len(chunk)
                        
                        percentage = (start_offset / file_size) * 100
                        Messenger.info(f"   Uploading chunk: {start_offset} - {end_offset} ({percentage:.0f}%)")
                        
                        files = {
                            "video_file_chunk": ("chunk.mp4", chunk, "video/mp4")
                        }
                        data_payload = {
                            "upload_phase": "transfer",
                            "upload_session_id": upload_session_id,
                            "start_offset": start_offset,
                        }
                        
                        resp = requests.post(
                            f"{self.video_url}/{self.page_id}/videos",
                            params={"access_token": self.access_token},
                            data=data_payload,
                            files=files
                        )
                        resp.raise_for_status()
                        
                        start_offset = end_offset

                Messenger.info("   Transfer complete.")

                # 3. FINISH Phase
                finish_params = {
                    "upload_phase": "finish",
                    "upload_session_id": upload_session_id,
                    "description": description,
                    "access_token": self.access_token
                }
                if title:
                    finish_params["title"] = title

                response = requests.post(f"{self.video_url}/{self.page_id}/videos", params=finish_params)
                response.raise_for_status()
                
                if response.json().get("success"):
                    Messenger.success(f"✅ Video published successfully! ID: {video_id}")
                    return video_id
                else:
                    raise RuntimeError(f"Finish phase failed: {response.text}")

            except Exception as e:
                Messenger.warning(f"⚠️ Attempt {attempt}/{max_attempts} failed to upload video: {str(e)}")
                if attempt == max_attempts:
                    raise e

                sleep_time = (base_delay * (2 ** (attempt - 1))) + random.uniform(1.0, 3.0)
                Messenger.warning(f"🔄 Sleeping for {sleep_time:.2f}s before retrying video upload...")
                time.sleep(sleep_time)

    def upload_photo(self, file_path: Path, caption: str = "") -> str:
        """
        Uploads a photo to the Facebook Page and PUBLISHES it immediately.
        Includes robust exponential backoff to handle transient Facebook 500 errors.
        """
        if not file_path.exists():
            raise FileNotFoundError(f"Photo file not found: {file_path}")

        Messenger.info(f"📸 Uploading photo: {file_path.name}")
        
        url = f"{self.base_url}/{self.page_id}/photos"
        
        max_attempts = 4
        base_delay = 5.0
        
        for attempt in range(1, max_attempts + 1):
            try:
                with open(file_path, "rb") as photo_file:
                    files = {"source": photo_file}
                    data = {
                        "caption": caption,
                        "access_token": self.access_token
                    }
                    
                    response = requests.post(url, data=data, files=files)
                    response.raise_for_status()
                    
                    photo_id = response.json().get("id")
                    Messenger.success(f"✅ Photo published! ID: {photo_id}")
                    return photo_id
            except Exception as e:
                Messenger.warning(f"⚠️ Attempt {attempt}/{max_attempts} failed to upload photo: {str(e)}")
                if attempt == max_attempts:
                    raise e
                
                sleep_time = (base_delay * (2 ** (attempt - 1))) + random.uniform(1.0, 3.0)
                Messenger.warning(f"🔄 Sleeping for {sleep_time:.2f}s before retrying photo upload...")
                time.sleep(sleep_time)

    def upload_photo_unpublished(self, file_path: Path) -> str:
        """
        Uploads a photo to Facebook but keeps it UNPUBLISHED.
        Returns the photo ID for use in multi-photo posts.
        Includes robust exponential backoff to handle transient Facebook 500 errors.
        """
        if not file_path.exists():
            raise FileNotFoundError(f"Photo file not found: {file_path}")

        url = f"{self.base_url}/{self.page_id}/photos"
        
        max_attempts = 4
        base_delay = 5.0
        
        for attempt in range(1, max_attempts + 1):
            try:
                with open(file_path, "rb") as photo_file:
                    files = {"source": photo_file}
                    data = {
                        "published": "false",
                        "access_token": self.access_token
                    }
                    
                    response = requests.post(url, data=data, files=files)
                    response.raise_for_status()
                    return response.json().get("id")
            except Exception as e:
                Messenger.warning(f"⚠️ Attempt {attempt}/{max_attempts} failed to upload unpublished photo: {str(e)}")
                if attempt == max_attempts:
                    raise e
                
                sleep_time = (base_delay * (2 ** (attempt - 1))) + random.uniform(1.0, 3.0)
                Messenger.warning(f"🔄 Sleeping for {sleep_time:.2f}s before retrying unpublished photo upload...")
                time.sleep(sleep_time)

    def create_carousel_post(self, description: str, photo_ids: list[str]) -> str:
        """
        Creates a single post with multiple photos (Carousel style).
        Includes robust exponential backoff to handle transient Facebook 500 errors.
        """
        Messenger.info(f"📸 Creating carousel post with {len(photo_ids)} photos...")
        
        url = f"{self.base_url}/{self.page_id}/feed"
        
        attached_media = []
        for pid in photo_ids:
            attached_media.append({"media_fbid": pid})

        import json
        data = {
            "message": description,
            "attached_media": json.dumps(attached_media),
            "access_token": self.access_token
        }
        
        max_attempts = 4
        base_delay = 5.0
        
        for attempt in range(1, max_attempts + 1):
            try:
                response = requests.post(url, data=data)
                response.raise_for_status()
                
                post_id = response.json().get("id")
                Messenger.success(f"✅ Carousel post published! ID: {post_id}")
                return post_id
            except Exception as e:
                Messenger.warning(f"⚠️ Attempt {attempt}/{max_attempts} failed to create carousel post: {str(e)}")
                if attempt == max_attempts:
                    raise e
                
                sleep_time = (base_delay * (2 ** (attempt - 1))) + random.uniform(1.0, 3.0)
                Messenger.warning(f"🔄 Sleeping for {sleep_time:.2f}s before retrying carousel post...")
                time.sleep(sleep_time)

    def create_text_post(self, message: str) -> str:
        """
        Creates a text-only post on the Facebook Page.
        Includes robust exponential backoff to handle transient Facebook 500 errors.
        """
        Messenger.info("📝 Creating text post...")
        
        url = f"{self.base_url}/{self.page_id}/feed"
        data = {
            "message": message,
            "access_token": self.access_token
        }
        
        max_attempts = 4
        base_delay = 5.0
        
        for attempt in range(1, max_attempts + 1):
            try:
                response = requests.post(url, data=data)
                response.raise_for_status()
                
                post_id = response.json().get("id")
                Messenger.success(f"✅ Text post published! ID: {post_id}")
                return post_id
            except Exception as e:
                Messenger.warning(f"⚠️ Attempt {attempt}/{max_attempts} failed to create text post: {str(e)}")
                if attempt == max_attempts:
                    raise e
                
                sleep_time = (base_delay * (2 ** (attempt - 1))) + random.uniform(1.0, 3.0)
                Messenger.warning(f"🔄 Sleeping for {sleep_time:.2f}s before retrying text post...")
                time.sleep(sleep_time)

    def add_comment(self, post_id: str, message: str) -> str:
        """
        Adds a comment to a specific post or video on the Facebook Page.
        Used for Phase 4: Auto-Engagement.
        """
        Messenger.info(f"💬 Adding auto-comment to post {post_id}...")
        url = f"{self.base_url}/{post_id}/comments"
        data = {
            "message": message,
            "access_token": self.access_token
        }
        response = requests.post(url, data=data)
        try:
            response.raise_for_status()
        except requests.exceptions.HTTPError as e:
            Messenger.warning(f"⚠️ Failed to add comment: {e.response.text}")
            return ""
        
        comment_id = response.json().get("id")
        Messenger.success(f"✅ Comment added successfully! ID: {comment_id}")
        return comment_id

    def set_video_thumbnail(self, video_id: str, thumbnail_path: Path) -> bool:
        """
        Sets a custom thumbnail for an already-published video.
        Uses the POST /{video_id}/thumbnails endpoint with is_preferred=true.
        """
        if not thumbnail_path.exists():
            Messenger.warning(f"⚠️ Thumbnail file not found: {thumbnail_path}")
            return False

        Messenger.info(f"🖼️ Setting custom thumbnail for video {video_id}...")
        url = f"{self.base_url}/{video_id}/thumbnails"

        try:
            with open(thumbnail_path, "rb") as f:
                files = {"source": ("thumbnail.jpg", f, "image/jpeg")}
                data = {
                    "is_preferred": "true",
                    "access_token": self.access_token,
                }
                response = requests.post(url, data=data, files=files)
                response.raise_for_status()
                result = response.json()
                if result.get("success") or result.get("id"):
                    Messenger.success(f"✅ Custom thumbnail set successfully!")
                    return True
                else:
                    Messenger.warning(f"⚠️ Thumbnail response: {response.text}")
                    return False
        except Exception as e:
            Messenger.warning(f"⚠️ Failed to set custom thumbnail: {str(e)}")
            return False

    def upload_captions(self, video_id: str, srt_file_path: Path, locale: str = "en_US") -> bool:
        """
        Uploads an SRT caption file to an existing video.
        The file must be named strictly as filename.locale.srt (e.g., subtitles.en_US.srt).
        """
        if not srt_file_path.exists():
            Messenger.warning(f"⚠️ Caption file not found: {srt_file_path}")
            return False

        Messenger.info(f"📝 Uploading {locale} captions to video {video_id}...")
        url = f"{self.video_url}/{video_id}/captions"
        
        try:
            with open(srt_file_path, "rb") as f:
                # Facebook requires the file name to match the locale format exactly
                filename = f"{video_id}.{locale}.srt"
                files = {"captions_file": (filename, f, "text/plain")}
                
                # Para subir archivos a Graph API a veces se envía access_token como data
                data = {
                    "access_token": self.access_token,
                    "default_locale": "none"  # "none" para que no sobreescriba el por defecto si no queremos
                }
                
                response = requests.post(url, data=data, files=files)
                response.raise_for_status()
                
                if response.json().get("success"):
                    Messenger.success(f"✅ Captions ({locale}) attached successfully!")
                    return True
                else:
                    Messenger.error(f"❌ Failed to attach captions: {response.text}")
                    return False
        except Exception as e:
            Messenger.error(f"❌ Exception uploading captions: {str(e)}")
            return False

    def publish_photo_story(self, file_path: Path) -> str:
        """
        Publishes a native, standalone Photo Story to the Facebook Page using Graph API.
        Process:
        1. Upload photo as unpublished (published=false) -> returns photo_id.
        2. POST /{page_id}/photo_stories with photo_id -> publishes the Story.
        Includes robust exponential backoff retry.
        """
        if not file_path.exists():
            raise FileNotFoundError(f"Story photo file not found: {file_path}")

        Messenger.info(f"📱 Uploading native Facebook Story: {file_path.name}")
        
        # Step 1: Upload photo as unpublished
        photo_id = self.upload_photo_unpublished(file_path)
        if not photo_id:
            raise RuntimeError("Failed to upload photo for Story (no photo_id returned).")

        Messenger.info(f"📸 Unpublished photo uploaded (ID: {photo_id}). Publishing to Facebook Stories...")
        
        url = f"{self.base_url}/{self.page_id}/photo_stories"
        
        max_attempts = 4
        base_delay = 5.0
        
        for attempt in range(1, max_attempts + 1):
            try:
                params = {
                    "photo_id": photo_id,
                    "access_token": self.access_token
                }
                
                response = requests.post(url, params=params)
                response.raise_for_status()
                
                res_json = response.json()
                story_id = res_json.get("post_id") or res_json.get("id") or photo_id
                Messenger.success(f"🎉 Native Facebook Story published successfully! ID: {story_id}")
                return str(story_id)
            except Exception as e:
                Messenger.warning(f"⚠️ Attempt {attempt}/{max_attempts} failed to publish photo story: {str(e)}")
                if attempt == max_attempts:
                    raise e
                
                sleep_time = (base_delay * (2 ** (attempt - 1))) + random.uniform(1.0, 3.0)
                Messenger.warning(f"🔄 Sleeping for {sleep_time:.2f}s before retrying story publishing...")
                time.sleep(sleep_time)
