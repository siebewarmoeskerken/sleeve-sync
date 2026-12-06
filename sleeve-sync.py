import asyncio
import ctypes
import os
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
    # 1. Update desktop background
    ctypes.windll.user32.SystemParametersInfoW(SPI_SETDESKWALLPAPER, 0, image_path, 3)

    # 2. Update Windows 11 lockscreen via WinRT API
    try:
        storage_file = await StorageFile.get_file_from_path_async(image_path)
        await LockScreen.set_image_file_async(storage_file)
    except Exception as e:
        print(f"Lockscreen update failed: {e}")


def fetch_high_res_art(artist: str, search_term: str, is_album: bool = True) -> bool:
    """Fetches high-resolution album/track cover art (up to 3000x3000)."""
    query = urllib.parse.quote(f"{artist} {search_term}")
    entity = "album" if is_album else "song"
    url = f"https://itunes.apple.com/search?term={query}&entity={entity}&limit=1"

    try:
        resp = requests.get(url, timeout=8).json()
        if resp.get("resultCount", 0) > 0:
            art_url = resp["results"][0]["artworkUrl100"]
            resolutions = ["3000x3000bb-100", "3000x3000bb", "1400x1400bb"]

            for res in resolutions:
                high_res_url = art_url.replace("100x100bb", res)
                img_resp = requests.get(high_res_url, timeout=10)
                if img_resp.status_code == 200 and len(img_resp.content) > 10000:
                    with open(WALLPAPER_PATH, "wb") as f:
                        f.write(img_resp.content)
                    print(f"Downloaded cover ({res}, {len(img_resp.content) // 1024} KB)")
                    return True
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
                if info.artist and (info.album_title or info.title):
                    return app_id, info.artist, info.album_title, info.title
        except Exception:
            continue

    return None, None, None, None


async def main() -> None:
    last_track = ""
    print("Sleeve Sync is listening for TIDAL, Qobuz, Spotify, YouTube Music, and Deezer...")
    manager = await MediaManager.request_async()

    while True:
        try:
            app_id, artist, album, title = await get_playing_media(manager)
            current_id = f"{artist}-{album or title}"

            if artist and current_id != last_track:
                print(f"[{app_id}] Now playing: {artist} - {album or title}")
                success = False

                if album:
                    success = fetch_high_res_art(artist, album, is_album=True)
                if not success and title:
                    success = fetch_high_res_art(artist, title, is_album=False)

                if success:
                    await set_wallpapers(WALLPAPER_PATH)
                    last_track = current_id
                    print("Desktop and lockscreen updated!")
                else:
                    last_track = current_id
                    print("No high-res cover found, skipped.")
        except Exception as e:
            print(f"Session error, reconnecting: {e}")
            try:
                manager = await MediaManager.request_async()
            except Exception:
                pass

        await asyncio.sleep(2)


if __name__ == "__main__":
    asyncio.run(main())