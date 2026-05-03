"""Meta Marketing API 呼び出し"""

from __future__ import annotations

import base64
import os
import tempfile
import time
from pathlib import Path
from typing import Literal

from facebook_business.adobjects.ad import Ad
from facebook_business.adobjects.adaccount import AdAccount
from facebook_business.adobjects.adcreative import AdCreative
from facebook_business.adobjects.adimage import AdImage
from facebook_business.adobjects.adset import AdSet
from facebook_business.adobjects.advideo import AdVideo
from facebook_business.adobjects.campaign import Campaign
from facebook_business.api import FacebookAdsApi

import config

# 1x1 透明 PNG（動画サムネイル用ダミー）
_PNG_1x1 = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwADhQGAWjR9awAAAABJRU5ErkJggg=="
)

_IMAGE_EXTS = {".jpg", ".jpeg", ".png"}
_VIDEO_EXTS = {".mp4", ".mov"}

# campaign_objective → optimization_goal のマッピング
_OPT_GOAL: dict[str, str] = {
    "OUTCOME_TRAFFIC": "LINK_CLICKS",
    "OUTCOME_SALES": "OFFSITE_CONVERSIONS",
    "OUTCOME_AWARENESS": "REACH",
    "OUTCOME_ENGAGEMENT": "POST_ENGAGEMENT",
    "OUTCOME_LEADS": "LEAD_GENERATION",
    "OUTCOME_APP_PROMOTION": "APP_INSTALLS",
}

_GENDER_MAP: dict[str, list[int]] = {
    "all": [1, 2],
    "male": [1],
    "female": [2],
}


def init_api() -> None:
    """FacebookAdsApi を初期化する"""
    FacebookAdsApi.init(
        app_id=config.META_APP_ID,
        app_secret=config.META_APP_SECRET,
        access_token=config.META_ACCESS_TOKEN,
    )


# ---------------------------------------------------------------------------
# クリエイティブ アップロード
# ---------------------------------------------------------------------------

def upload_creative(
    file_path: str,
    account_id: str,
) -> tuple[str, Literal["image", "video"], str | None]:
    """
    画像または動画をアップロードする。

    Returns:
        (object_id, type, thumbnail_hash)
        - 画像: (image_hash, "image", None)
        - 動画: (video_id, "video", thumbnail_hash)
    """
    ext = Path(file_path).suffix.lower()
    if ext in _IMAGE_EXTS:
        return _upload_image(file_path, account_id)
    elif ext in _VIDEO_EXTS:
        return _upload_video(file_path, account_id)
    else:
        supported = _IMAGE_EXTS | _VIDEO_EXTS
        raise ValueError(f"対応していないファイル形式: {ext}（対応: {supported}）")


def _upload_image(
    file_path: str, account_id: str
) -> tuple[str, Literal["image"], None]:
    image = AdImage(parent_id=account_id)
    image[AdImage.Field.filename] = file_path
    image.remote_create()
    image_hash: str = image[AdImage.Field.hash]
    print(f"  画像アップロード完了 (hash={image_hash})")
    return image_hash, "image", None


def _upload_video(
    file_path: str, account_id: str
) -> tuple[str, Literal["video"], str]:
    video = AdVideo(parent_id=account_id)
    video[AdVideo.Field.filepath] = file_path
    video.remote_create()
    video_id: str = video[AdVideo.Field.id]
    print(f"  動画アップロード完了 (id={video_id})。エンコード完了を待機中...")

    _wait_for_video_ready(video_id)

    thumbnail_hash = _upload_thumbnail(account_id)
    return video_id, "video", thumbnail_hash


def _wait_for_video_ready(video_id: str, max_wait_sec: int = 300) -> None:
    """動画エンコードが完了するまでポーリングで待機する"""
    waited = 0
    interval = 10
    while waited < max_wait_sec:
        video = AdVideo(video_id).api_get(fields=["status"])
        status = video.get("status", {})
        video_status = status.get("video_status", "ready") if isinstance(status, dict) else str(status)
        if video_status == "ready":
            return
        progress = status.get("processing_progress", 0) if isinstance(status, dict) else 0
        print(f"  エンコード中... {progress}% ({waited}s 経過)")
        time.sleep(interval)
        waited += interval
    raise TimeoutError(f"動画 {video_id} のエンコードがタイムアウトしました（{max_wait_sec}s）")


def _upload_thumbnail(account_id: str) -> str:
    """1x1 ダミー PNG をサムネイルとしてアップロードし、ハッシュを返す"""
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
        f.write(_PNG_1x1)
        tmp_path = f.name
    try:
        image = AdImage(parent_id=account_id)
        image[AdImage.Field.filename] = tmp_path
        image.remote_create()
        thumbnail_hash: str = image[AdImage.Field.hash]
    finally:
        os.unlink(tmp_path)
    print(f"  サムネイルアップロード完了 (hash={thumbnail_hash})")
    return thumbnail_hash


# ---------------------------------------------------------------------------
# Campaign / AdSet / AdCreative / Ad 作成
# ---------------------------------------------------------------------------

def create_campaign(
    name: str,
    objective: str,
    account_id: str,
) -> str:
    """キャンペーンを PAUSED 状態で作成する。Campaign ID を返す。"""
    account = AdAccount(account_id)
    campaign = account.create_campaign(
        params={
            Campaign.Field.name: name,
            Campaign.Field.objective: objective,
            Campaign.Field.status: Campaign.Status.paused,
            Campaign.Field.special_ad_categories: [],
        },
    )
    return campaign[Campaign.Field.id]


def create_adset(
    name: str,
    campaign_id: str,
    daily_budget_jpy: int,
    start_time: str,
    age_min: int,
    age_max: int,
    gender: str,
    country: str,
    account_id: str,
    objective: str,
) -> str:
    """広告セットを PAUSED 状態で作成する。AdSet ID を返す。"""
    genders = _GENDER_MAP.get(gender, [1, 2])
    optimization_goal = _OPT_GOAL.get(objective, "LINK_CLICKS")

    account = AdAccount(account_id)
    adset = account.create_ad_set(
        params={
            AdSet.Field.name: name,
            AdSet.Field.campaign_id: campaign_id,
            AdSet.Field.daily_budget: daily_budget_jpy,  # JPY: 円単位の整数のまま渡す
            AdSet.Field.start_time: start_time,
            AdSet.Field.billing_event: AdSet.BillingEvent.impressions,
            AdSet.Field.optimization_goal: optimization_goal,
            AdSet.Field.targeting: {
                "age_min": age_min,
                "age_max": age_max,
                "genders": genders,
                "geo_locations": {"countries": [country]},
            },
            AdSet.Field.status: AdSet.Status.paused,
        },
    )
    return adset[AdSet.Field.id]


def create_ad_creative(
    name: str,
    page_id: str,
    object_id: str,
    object_type: Literal["image", "video"],
    primary_text: str,
    headline: str,
    link_url: str,
    thumbnail_hash: str | None,
    account_id: str,
) -> str:
    """AdCreative を作成する。AdCreative ID を返す。"""
    if object_type == "image":
        story_spec = {
            "page_id": page_id,
            "link_data": {
                "image_hash": object_id,
                "link": link_url,
                "message": primary_text,
                "name": headline,
            },
        }
    else:  # video
        story_spec = {
            "page_id": page_id,
            "video_data": {
                "video_id": object_id,
                "image_hash": thumbnail_hash,
                "message": primary_text,
                "title": headline,
                "call_to_action": {
                    "type": "LEARN_MORE",
                    "value": {"link": link_url},
                },
            },
        }

    account = AdAccount(account_id)
    creative = account.create_ad_creative(
        params={
            AdCreative.Field.name: name,
            AdCreative.Field.object_story_spec: story_spec,
        },
    )
    return creative[AdCreative.Field.id]


def create_ad(
    name: str,
    adset_id: str,
    creative_id: str,
    account_id: str,
) -> str:
    """広告を PAUSED 状態で作成する。Ad ID を返す。"""
    account = AdAccount(account_id)
    ad = account.create_ad(
        params={
            Ad.Field.name: name,
            Ad.Field.adset_id: adset_id,
            Ad.Field.creative: {"creative_id": creative_id},
            Ad.Field.status: Ad.Status.paused,
        },
    )
    return ad[Ad.Field.id]
