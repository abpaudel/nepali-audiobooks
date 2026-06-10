import requests
from datetime import datetime, timezone
from bs4 import BeautifulSoup


def get_audiobooks_from_archive_org(archive_identifier):
    """
    Fetch a single audiobook item from archive.org and return it in the same
    format as get_all_audiobooks(), i.e. a list with one audiobook dict.

    Args:
        archive_identifier: The archive.org item identifier string, e.g.
            'episode-03-ek-sarko-maya-js-poudel-nischal-premwww.nischalprem.com'

    Returns:
        A list containing one audiobook dict (or an empty list on failure):
        [{
            'title':        str,
            'link':         str,   # archive.org details URL
            'description':  str,
            'cover_image_link': str,
            'timestamp':    str,   # RFC-2822 formatted date
            'episodes': [
                {
                    'link':           str,   # direct MP3 URL
                    'episode_name':   str,
                    'episode_number': int,
                },
                ...
            ]
        }]
    """
    metadata_url = f"https://archive.org/metadata/{archive_identifier}"
    print(f"Fetching metadata from {metadata_url}")

    response = requests.get(metadata_url)
    if not response.ok:
        print(f"\tFailed to fetch metadata: HTTP {response.status_code}")
        return []

    data = response.json()
    if not data:
        print("\tEmpty metadata response.")
        return []

    # --- Title ---
    meta = data.get("metadata", {})
    title = meta.get("title", archive_identifier)
    # Strip redundant bracketed English transliteration if present, e.g.
    # "Ek Sarko Maya एक सर्को माया [Ek Sarko Maya]" → keep as-is (user can
    # clean_title() if desired), but strip trailing " by Author" boilerplate.
    if " by " in title:
        title = title[: title.index(" by ")].strip()

    # --- Detail page link ---
    link = f"https://archive.org/details/{archive_identifier}"

    # --- Description ---
    description = meta.get("description", "")
    description = BeautifulSoup(description, "html.parser").get_text().strip()

    # --- Cover image ---
    # archive.org exposes a thumbnail service for every item
    cover_image_link = (
        f"https://archive.org/services/img/{archive_identifier}"
        "/full/pct:500/0/default.jpg"
    )

    # --- Timestamp ---
    added_date = meta.get("addeddate") or data.get("created")
    if added_date:
        try:
            # addeddate is typically "YYYY-MM-DD HH:MM:SS"
            dt = datetime.strptime(str(added_date), "%Y-%m-%d %H:%M:%S")
            dt = dt.replace(tzinfo=timezone.utc)
        except ValueError:
            dt = datetime.now(tz=timezone.utc)
    else:
        dt = datetime.now(tz=timezone.utc)
    timestamp = dt.strftime("%a, %d %b %Y %H:%M:%S %z")

    # --- Episodes (MP3 files only, sorted by name) ---
    files = data.get("files", [])
    mp3_files = sorted(
        [f for f in files if f.get("name", "").lower().endswith(".mp3")],
        key=lambda f: f["name"],
    )

    base_url = f"https://archive.org/download/{archive_identifier}"
    episodes = []
    for i, f in enumerate(mp3_files, start=1):
        filename = f["name"]
        mp3_url = f"{base_url}/{requests.utils.quote(filename)}"
        # Derive a human-readable episode name from the filename:
        #   "Episode01-Ek-Sarko-Maya-JS-Poudel-Nischal-Prem(www…).mp3"
        #   → "Episode01-Ek-Sarko-Maya-JS-Poudel-Nischal-Prem"
        episode_name = filename.rsplit(".", 1)[0]          # drop .mp3
        episode_name = episode_name.split("(")[0].strip()  # drop (www…) suffix
        episode_name = episode_name.replace("-", " ").replace("_", " ").strip()
        episode_name = episode_name[:70]                   # match existing cap
        episodes.append(
            {
                "link": mp3_url,
                "episode_name": episode_name,
                "episode_number": i,
            }
        )

    if not episodes:
        print(f"\tNo MP3 episodes found for '{title}'.")
        return []

    audiobook = {
        "title": title,
        "link": link,
        "description": description,
        "cover_image_link": cover_image_link,
        "timestamp": timestamp,
        "episodes": episodes,
    }

    print(f"\tTitle:       {title}")
    print(f"\tDescription: {description[:150]}")
    print(f"\tImage:       {cover_image_link}")
    print(f"\tPublished:   {timestamp}")
    print(f"\tFound {len(episodes)} episodes for '{title}'.")
    return [audiobook]
