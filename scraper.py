from curl_cffi import requests
from bs4 import BeautifulSoup
import json
import re
import html as html_module
from urllib.parse import urlencode, quote

BASE_URL = "https://comix.li"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
    "Referer": f"{BASE_URL}/",
}

def fetch_page(path="/home", return_resp=False):
    resp = requests.get(
        f"{BASE_URL}{path}",
        headers=HEADERS,
        impersonate="chrome124",
        timeout=30,
    )
    resp.raise_for_status()
    return resp if return_resp else resp.text

def parse_item(item_el):
    data = {}

    rank_div = item_el.find("div", class_="num")
    if rank_div:
        data["rank"] = int(rank_div.get_text(strip=True))

    poster_link = item_el.find("a", class_="poster")
    if not poster_link:
        poster_link = item_el.find("a", href=lambda h: h and "/title/" in h)
    if poster_link:
        href = poster_link.get("href", "")
        data["url"] = BASE_URL + href if href.startswith("/") else href
        slug = href.split("/title/")[-1] if "/title/" in href else ""
        data["id"] = slug.split("-")[0] if slug else ""

    img = item_el.find("img")
    if img:
        data["cover"] = img.get("src", "")
        data["title"] = html_module.unescape(img.get("alt", ""))

    title_link = item_el.find("a", class_="title")
    if title_link:
        data["title"] = html_module.unescape(title_link.get_text(strip=True))
    title_div = item_el.find("div", class_="title")
    if title_div and "title" not in data:
        data["title"] = html_module.unescape(title_div.get_text(strip=True))

    metadata_div = item_el.find("div", class_="metadata")
    if metadata_div:
        spans = metadata_div.find_all("span")
        if len(spans) >= 1:
            data["latest_chapter"] = spans[0].get_text(strip=True)
        if len(spans) >= 2:
            data["updated_at"] = spans[1].get_text(strip=True)

    type_span = item_el.find("span", class_="news")
    if type_span:
        data["type"] = type_span.get_text(strip=True)

    return data

def parse_main_section(section_el):
    items = []
    for item_div in section_el.find_all("div", class_="item"):
        parsed = parse_item(item_div)
        if parsed.get("title"):
            items.append(parsed)
    return items

def parse_sidebar_section(section_el):
    items = []
    for item_a in section_el.find_all("a", class_="item"):
        parsed = parse_item(item_a)
        if parsed.get("title"):
            items.append(parsed)
    return items

def parse_comments(section_el):
    comments = []
    for item_a in section_el.find_all("a", class_="item"):
        comment = {}
        head = item_a.find("div", class_="comment-head")
        if head:
            span = head.find("span")
            if span:
                comment["context"] = html_module.unescape(span.get_text(strip=True))
            img = head.find("img")
            if img:
                comment["poster"] = img.get("src", "")
        body = item_a.find("div", class_="comment-body")
        if body:
            comment["text"] = html_module.unescape(body.get_text(strip=True))
        foot = item_a.find("div", class_="comment-foot")
        if foot:
            spans = foot.find_all("span")
            if len(spans) >= 1:
                comment["user"] = spans[0].get_text(strip=True)
            if len(spans) >= 2:
                comment["time"] = spans[1].get_text(strip=True)
        href = item_a.get("href", "")
        if href:
            comment["url"] = BASE_URL + href if href.startswith("/") else href
        if comment:
            comments.append(comment)
    return comments

def _extract_initial_data(html_text):
    soup = BeautifulSoup(html_text, "html.parser")
    script = soup.find("script", id="initial-data")
    if not script or not script.string:
        return None
    try:
        return json.loads(script.string)
    except json.JSONDecodeError:
        return None

def _format_poster(poster):
    if isinstance(poster, dict):
        src = poster.get("large") or poster.get("medium") or poster.get("small") or ""
    elif isinstance(poster, str):
        src = poster
    else:
        src = ""
    if src and src.startswith("/"):
        return BASE_URL + src
    return src

def _format_v2_item(item, rank=None):
    hid = item.get("hid") or str(item.get("id", ""))
    data = {
        "id": hid,
        "title": html_module.unescape(item.get("title", "")),
        "cover": _format_poster(item.get("poster")),
        "type": item.get("type", ""),
        "status": item.get("status", ""),
        "latest_chapter": item.get("latestChapter"),
        "updated_at": item.get("chapterUpdatedAtFormatted", ""),
        "url": f"/comix/manga/{hid}/details",
    }
    if rank is not None:
        data["rank"] = rank
    return data

def parse_home(html_text):
    init = _extract_initial_data(html_text)
    if init and isinstance(init.get("queries"), dict):
        result = {}
        for key, value in init["queries"].items():
            if '"top"' in key and '"trending"' in key and isinstance(value, list):
                result["trending"] = {
                    "title": "Trending",
                    "items": [_format_v2_item(it, rank=i + 1) for i, it in enumerate(value)],
                }
            elif '"top"' in key and '"follows"' in key and isinstance(value, list):
                result["popular"] = {
                    "title": "Popular",
                    "items": [_format_v2_item(it, rank=i + 1) for i, it in enumerate(value)],
                }
            elif '"scope":"hot"' in key and isinstance(value, dict) and isinstance(value.get("items"), list):
                result["latest_updates"] = {
                    "title": "Latest Updates",
                    "items": [_format_v2_item(it) for it in value["items"]],
                }
            elif '"created_at":"desc"' in key and isinstance(value, dict) and isinstance(value.get("items"), list):
                result["recently_added"] = {
                    "title": "Recently Added",
                    "items": [_format_v2_item(it) for it in value["items"]],
                }
            elif key.startswith('["comments"') and isinstance(value, list):
                comments = []
                for c in value:
                    comments.append({
                        "user": (c.get("user") or {}).get("displayName", ""),
                        "text": html_module.unescape(c.get("content", "")),
                        "time": c.get("createdAtFormatted", ""),
                        "url": BASE_URL + c["url"] if isinstance(c.get("url"), str) and c["url"].startswith("/") else c.get("url", ""),
                    })
                if comments:
                    result["latest_comments"] = {"title": "Latest Comments", "items": comments}
        if result:
            return result

    soup = BeautifulSoup(html_text, "html.parser")
    result = {}

    main_aside = soup.find("aside", class_="main")
    if main_aside:
        for sec in main_aside.find_all("section"):
            title_span = sec.find("span", class_="section-title")
            if title_span:
                section_name = title_span.get_text(strip=True)
                key = section_name.lower().replace(" ", "_")
                items = parse_main_section(sec)
                if items:
                    result[key] = {"title": section_name, "items": items}

    sidebar = soup.find("aside", class_="sidebar")
    if sidebar:
        added_box = sidebar.find("section", class_="added-box")
        if added_box:
            tab_div = added_box.find("div", class_="section-tab")
            tab_names = []
            if tab_div:
                tab_names = [s.get_text(strip=True) for s in tab_div.find_all("span")]
            items = parse_sidebar_section(added_box)
            key = tab_names[0].lower().replace(" ", "_") if tab_names else "recently_added"
            if items:
                result[key] = {"title": tab_names[0] if tab_names else "Recently Added", "items": items}

        comments_box = sidebar.find("section", class_="comments-box")
        if comments_box:
            comments = parse_comments(comments_box)
            if comments:
                result["latest_comments"] = {"title": "Latest Comments", "items": comments}

    return result

def find_json_object(html, key):
    for pattern in [fr'\\"{key}\\":\s*([{{\[].*)', fr'"{key}":\s*([{{\[].*)']:
        match = re.search(pattern, html)
        if not match:
            continue
        raw_chunk = match.group(1)
        is_escaped = '\\"' in raw_chunk[:200]
        if is_escaped:
            candidate = raw_chunk.replace('\\"', '"').replace('\\\\', '\\')
        else:
            candidate = raw_chunk

        start_char = candidate[0]
        if start_char not in ("{", "["):
            continue
        end_char = "}" if start_char == "{" else "]"

        count = 0
        in_string = False
        escaped = False
        end_idx = -1
        for i, char in enumerate(candidate):
            if in_string:
                if escaped:
                    escaped = False
                elif char == "\\":
                    escaped = True
                elif char == '"':
                    in_string = False
            else:
                if char == '"':
                    in_string = True
                elif char == start_char:
                    count += 1
                elif char == end_char:
                    count -= 1
                    if count == 0:
                        end_idx = i + 1
                        break

        if end_idx != -1:
            try:
                return json.loads(candidate[:end_idx])
            except json.JSONDecodeError:
                continue
    return None

MANGADEX_API = "https://api.mangadex.org"
MANGADEX_UPLOADS = "https://uploads.mangadex.org"
_UUID_RE = re.compile(r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$")

def _is_uuid(value):
    return bool(value and _UUID_RE.match(str(value).strip()))

def _md_get(path, params=None):
    resp = requests.get(
        f"{MANGADEX_API}{path}",
        params=params,
        headers={"User-Agent": "MangaAPI/1.0", "Accept": "application/json"},
        timeout=20,
    )
    resp.raise_for_status()
    return resp.json()

def _md_title(attrs):
    titles = attrs.get("title") or {}
    return titles.get("en") or next(iter(titles.values()), "") if isinstance(titles, dict) else ""

def _md_cover(manga_obj):
    manga_id = manga_obj.get("id", "")
    for rel in manga_obj.get("relationships", []):
        if rel.get("type") == "cover_art":
            filename = (rel.get("attributes") or {}).get("fileName")
            if filename:
                return f"{MANGADEX_UPLOADS}/covers/{manga_id}/{filename}.512.jpg"
    return ""

def _md_search(keyword, limit=20, page=1, order="relevance"):
    order_map = {
        "relevance": {"relevance": "desc"},
        "latest": {"latestUploadedChapter": "desc"},
        "updated": {"updatedAt": "desc"},
        "follows": {"followedCount": "desc"},
        "rating": {"rating": "desc"},
    }
    md_order = order_map.get(order, {"relevance": "desc"})
    safe_limit = max(1, min(int(limit), 100))
    offset = max(0, (max(1, int(page)) - 1) * safe_limit)
    params = [
        ("title", keyword),
        ("limit", safe_limit),
        ("offset", offset),
        ("includes[]", "cover_art"),
    ]
    for k, v in md_order.items():
        params.append((f"order[{k}]", v))
    data = _md_get("/manga", params=params)
    items = []
    for m in data.get("data", []):
        attrs = m.get("attributes") or {}
        mid = m.get("id", "")
        items.append({
            "id": mid,
            "hid": mid,
            "title": _md_title(attrs),
            "cover": _md_cover(m),
            "type": attrs.get("originalLanguage", ""),
            "status": attrs.get("status", ""),
            "year": attrs.get("year"),
            "latest_chapter": attrs.get("lastChapter"),
            "source": "mangadex",
            "url": f"/comix/manga/{mid}/details",
        })
    return {
        "source": "mangadex",
        "result": {
            "items": items,
            "total": data.get("total", len(items)),
            "page": page,
            "limit": safe_limit,
        },
    }

def _md_resolve_id(hash_id):
    if _is_uuid(hash_id):
        return hash_id
    details = fetch_manga_details(hash_id)
    if isinstance(details, dict) and "error" not in details:
        md_link = (details.get("links") or {}).get("md") or ""
        m = re.search(r"([0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12})", md_link)
        if m:
            return m.group(1)
        title = details.get("title") or ""
        if title:
            found = _md_search(title, limit=1, page=1)
            items = (found.get("result") or {}).get("items") or []
            if items:
                return items[0]["id"]
    return None

def _md_chapters(md_id, hash_id, page=1, limit=20, order="desc"):
    safe_limit = max(1, min(int(limit), 100))
    offset = max(0, (max(1, int(page)) - 1) * safe_limit)
    md_order = "asc" if str(order).lower() == "asc" else "desc"
    params = [
        ("limit", safe_limit),
        ("offset", offset),
        ("translatedLanguage[]", "en"),
        ("order[chapter]", md_order),
    ]
    data = _md_get(f"/manga/{quote(md_id, safe='')}/feed", params=params)
    if data.get("total", 0) == 0:
        params_all = [
            ("limit", safe_limit),
            ("offset", offset),
            ("order[chapter]", md_order),
        ]
        data = _md_get(f"/manga/{quote(md_id, safe='')}/feed", params=params_all)
    items = []
    for ch in data.get("data", []):
        attrs = ch.get("attributes") or {}
        cid = ch.get("id", "")
        num = attrs.get("chapter") or "0"
        items.append({
            "chapter_id": cid,
            "id": cid,
            "number": num,
            "title": attrs.get("title") or f"Chapter {num}",
            "volume": attrs.get("volume"),
            "pages": attrs.get("pages", 0),
            "language": attrs.get("translatedLanguage", "en"),
            "updated_at": attrs.get("updatedAt", ""),
            "url": f"/comix/manga/{hash_id}/{cid}/{num}/images",
        })
    return {
        "source": "mangadex",
        "mangadex_id": md_id,
        "result": {
            "items": items,
            "total": data.get("total", len(items)),
            "page": page,
            "limit": safe_limit,
        },
    }

def _md_chapter_images(chapter_id):
    data = _md_get(f"/at-home/server/{quote(chapter_id, safe='')}")
    base_url = (data.get("baseUrl") or "").rstrip("/")
    ch = data.get("chapter") or {}
    ch_hash = ch.get("hash") or ""
    files = ch.get("data") or ch.get("dataSaver") or []
    folder = "data" if ch.get("data") else "data-saver"
    if not base_url or not ch_hash or not files:
        return {"error": "No images returned for chapter", "chapter_id": chapter_id}
    return [f"{base_url}/{folder}/{ch_hash}/{fname}" for fname in files]

def fetch_manga_details(id_or_slug):
    if _is_uuid(id_or_slug):
        data = _md_get(
            f"/manga/{quote(id_or_slug, safe='')}",
            params=[("includes[]", "cover_art"), ("includes[]", "author"), ("includes[]", "artist")],
        )
        m = data.get("data") or {}
        attrs = m.get("attributes") or {}
        desc = attrs.get("description") or {}
        authors = [
            (rel.get("attributes") or {}).get("name", "")
            for rel in m.get("relationships", [])
            if rel.get("type") == "author"
        ]
        artists = [
            (rel.get("attributes") or {}).get("name", "")
            for rel in m.get("relationships", [])
            if rel.get("type") == "artist"
        ]
        return {
            "id": m.get("id", id_or_slug),
            "hid": m.get("id", id_or_slug),
            "title": _md_title(attrs),
            "synopsis": desc.get("en") or next(iter(desc.values()), "") if isinstance(desc, dict) else "",
            "cover": _md_cover(m),
            "status": attrs.get("status", ""),
            "year": attrs.get("year"),
            "language": attrs.get("originalLanguage", ""),
            "authors": [a for a in authors if a],
            "artists": [a for a in artists if a],
            "genres": [
                _md_title({"title": (t.get("attributes") or {}).get("name", {})})
                for t in attrs.get("tags", [])
            ],
            "source": "mangadex",
        }
    path = f"/title/{quote(id_or_slug, safe='')}"
    html_text = fetch_page(path)
    init = _extract_initial_data(html_text)
    if init and isinstance(init.get("queries"), dict):
        for key, value in init["queries"].items():
            if '"detail"' in key and isinstance(value, dict):
                return value
    data = find_json_object(html_text, "manga")
    if data:
        return data
    return {"error": "Could not extract manga details", "id": id_or_slug}

def fetch_chapters(hash_id, page=1, limit=20, order="desc"):
    if not _is_uuid(hash_id):
        safe_id = quote(hash_id, safe="")
        params = urlencode({"limit": limit, "page": page, "order[number]": order})
        api_url = f"{BASE_URL}/api/v1/manga/{safe_id}/chapters?{params}"
        resp = requests.get(api_url, headers=HEADERS, impersonate="chrome124", timeout=20)
        if resp.status_code == 200:
            return resp.json()
    md_id = _md_resolve_id(hash_id)
    if md_id:
        return _md_chapters(md_id, hash_id, page=page, limit=limit, order=order)
    return {"error": f"No chapters found for {hash_id}", "id": hash_id}

def fetch_chapter_images(manga_slug, chapter_slug):
    path = f"/title/{quote(manga_slug, safe='')}/{quote(chapter_slug, safe='')}"
    html_text = fetch_page(path)
    data = find_json_object(html_text, "images")
    if data:
        return data
    return {"error": "Could not extract images from chapter page", "manga": manga_slug, "chapter": chapter_slug}

def fetch_chapter_images_by_id(hash_id, chapter_id, chapter_number):
    if _is_uuid(chapter_id):
        return _md_chapter_images(chapter_id)
    try:
        resp = fetch_page(f"/title/{quote(hash_id, safe='')}", return_resp=True)
        manga_slug = hash_id
        init = _extract_initial_data(resp.text)
        if init and isinstance(init.get("queries"), dict):
            for key, value in init["queries"].items():
                if '"detail"' in key and isinstance(value, dict) and isinstance(value.get("url"), str):
                    manga_slug = value["url"].split("/title/")[-1].split("?")[0].split("/")[0]
                    break
        elif "/title/" in resp.url:
            manga_slug = resp.url.split("/title/")[-1].split("?")[0].split("/")[0]
        chapter_slug = f"{chapter_id}-chapter-{chapter_number}"
        res = fetch_chapter_images(manga_slug, chapter_slug)
        if not (isinstance(res, dict) and "error" in res):
            return res
    except Exception:
        pass
    md_id = _md_resolve_id(hash_id)
    if md_id:
        feed = _md_chapters(md_id, hash_id, page=1, limit=100, order="asc")
        items = (feed.get("result") or {}).get("items") or []
        match = next((it for it in items if str(it.get("number")) == str(chapter_number)), None)
        target = match or (items[0] if items else None)
        if target:
            return _md_chapter_images(target["chapter_id"])
    return {"error": "Could not resolve chapter images", "hash_id": hash_id, "chapter_id": chapter_id}

def search_manga(keyword, limit=20, page=1, order="relevance", genres=None):
    params = [
        (f"order[{order}]", "desc"),
        ("keyword", keyword),
        ("limit", limit),
        ("page", page),
    ]
    if genres:
        for g in genres:
            params.append(("genres[]", g))
    api_url = f"{BASE_URL}/api/v1/manga?{urlencode(params)}"
    resp = requests.get(api_url, headers=HEADERS, impersonate="chrome124", timeout=20)
    if resp.status_code == 200:
        return resp.json()
    return _md_search(keyword, limit=limit, page=page, order=order)
