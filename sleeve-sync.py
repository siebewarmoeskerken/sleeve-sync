import asyncio
import ctypes
import os
import re
import urllib.parse
import requests
from winsdk.windows.media.control import (
    GlobalSystemMediaTransportControlsSessionManager as MediaManager,
    GlobalSystemMediaTransportControlsSessionPlaybackStatus as PlaybackStatus,
)
from winsdk.windows.storage import StorageFile
from winsdk.windows.system.userprofile import LockScreen

WALLPAPER_PATH = os.path.join(os.environ["TEMP"], "sleevesync_current_cover.jpg")
SPI_SETDESKWALLPAPER = 20

# Supported streaming services (desktop apps & PWAs)
SUPPORTED_APPS = (
    "tidal",
    "qobuz",
    "spotify",
    "deezer",
    "youtube music",
    "youtubemusic",
    "music.youtube.com",
)


async def set_wallpapers(image_path: str) -> None:
    """Sets both the Windows desktop wallpaper and lockscreen image."""
    ctypes.windll.user32.SystemParametersInfoW(SPI_SETDESKWALLPAPER, 0, image_path, 3)

    try:
        storage_file = await StorageFile.get_file_from_path_async(image_path)
        await LockScreen.set_image_file_async(storage_file)
    except Exception as e:
        print(f"Lockscreen update failed: {e}")


def clean_search_term(text: str) -> str:
    """Removes tags like (Deluxe), (Remastered), [Explicit], or (feat. ...) for cleaner API matching."""
    if not text:
        return ""
    cleaned = re.sub(r"[\(\[].*?[\)\]]", "", text)
    cleaned = re.sub(r"\s*-\s*(Single|EP|Deluxe|Remastered|Radio Edit|Live).*$", "", cleaned, flags=re.IGNORECASE)
    return cleaned.strip()


def normalize(text: str) -> str:
    """Lowercases and strips punctuation for reliable string comparison."""
    if not text:
        return ""
    return re.sub(r"[^a-z0-9\s]", "", text.lower()).strip()


def download_cover(art_url: str) -> bool:
    """Downloads the highest available resolution (up to 3000x3000)."""
    resolutions = ["3000x3000bb-100", "3000x3000bb", "1400x1400bb"]
    for res in resolutions:
        high_res_url = art_url.replace("100x100bb", res)
        img_resp = requests.get(high_res_url, timeout=10)
        if img_resp.status_code == 200 and len(img_resp.content) > 10000:
            with open(WALLPAPER_PATH, "wb") as f:
                f.write(img_resp.content)
            print(f"Downloaded cover ({res}, {len(img_resp.content) // 1024} KB)")
            return True
    return False


def fetch_high_res_art(artist: str, title: str, album: str = "") -> bool:
    """Fetches exact cover art by matching artist, track title, and optional album name."""
    clean_title = clean_search_term(title)
    clean_album = clean_search_term(album)
    primary_artist = artist.split(",")[0].split("&")[0].strip()

    target_artist = normalize(primary_artist)
    target_title = normalize(clean_title)
    target_album = normalize(clean_album)

    # Search by song first (every song entry carries its exact album/single cover)
    query = urllib.parse.quote(f"{primary_artist} {clean_title}")
    url = f"https://itunes.apple.com/search?term={query}&entity=song&limit=10"

    try:
        resp = requests.get(url, timeout=8).json()
        results = resp.get("results", [])

        best_match = None
        fallback_match = None

        for item in results:
            res_artist = normalize(item.get("artistName", ""))
            res_title = normalize(clean_search_term(item.get("trackName", "")))
            res_album = normalize(clean_search_term(item.get("collectionName", "")))

            artist_ok = target_artist in res_artist or res_artist in target_artist
            title_ok = target_title == res_title or (len(target_title) > 3 and target_title in res_title)

            if artist_ok and title_ok:
                # Best case: artist, track, AND album all match
                if target_album and (target_album in res_album or res_album in target_album):
                    best_match = item
                    break
                # Second best: artist and exact track match (e.g., single vs album version)
                if not fallback_match:
                    fallback_match = item

        chosen = best_match or fallback_match
        if chosen and "artworkUrl100" in chosen:
            return download_cover(chosen["artworkUrl100"])

        # Secondary attempt: search directly by album if song search yielded nothing
        if clean_album:
            album_query = urllib.parse.quote(f"{primary_artist} {clean_album}")
            album_url = f"https://itunes.apple.com/search?term={album_query}&entity=album&limit=5"
            album_resp = requests.get(album_url, timeout=8).json()

            for item in album_resp.get("results", []):
                res_artist = normalize(item.get("artistName", ""))
                res_album = normalize(clean_search_term(item.get("collectionName", "")))
                if (target_artist in res_artist or res_artist in target_artist) and (
                    target_album in res_album or res_album in target_album
                ):
                    return download_cover(item["artworkUrl100"])

    except Exception as e:
        print(f"Error fetching artwork: {e}")

    return False


async def get_playing_media(manager: MediaManager):
    """Checks active Windows media sessions for supported music streaming services."""
    sessions = manager.get_sessions()

    for session in sessions:
        try:
            app_id = session.source_app_user_model_id.lower()
            if not any(service in app_id for service in SUPPORTED_APPS):
                continue

            playback = session.get_playback_info()
            if playback.playback_status == PlaybackStatus.PLAYING:
                info = await session.try_get_media_properties_async()
                if info.artist and (info.title or info.album_title):
                    return app_id, info.artist, info.title, info.album_title
        except Exception:
            continue

    return None, None, None, None


async def main() -> None:
    last_track = ""
    print("Sleeve Sync is listening for TIDAL, Qobuz, Spotify, YouTube Music, and Deezer...")
    manager = await MediaManager.request_async()

    while True:
        try:
            app_id, artist, title, album = await get_playing_media(manager)
            current_id = f"{artist}-{title}-{album}"

            if artist and current_id != last_track:
                print(f"[{app_id}] Now playing: {artist} - {title} ({album or 'No album'})")
                success = fetch_high_res_art(artist, title or album, album or "")

                if success:
                    await set_wallpapers(WALLPAPER_PATH)
                    last_track = current_id
                    print("Desktop and lockscreen updated!")
                else:
                    last_track = current_id
                    print("No exact matching cover found, skipped.")
        except Exception as e:
            print(f"Session error, reconnecting: {e}")
            try:
                manager = await MediaManager.request_async()
            except Exception:
                pass

        await asyncio.sleep(2)


if __name__ == "__main__":
    asyncio.run(main())
