import requests
from bs4 import BeautifulSoup
import re
import json
import threading
import urllib.parse

BASE_URL = "https://www.manganato.gg"
HTML_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/145.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://www.manganato.gg/",
}
JSON_HEADERS = {
    **HTML_HEADERS,
    "Accept": "application/json, text/javascript, */*; q=0.01",
    "X-Requested-With": "XMLHttpRequest",
}

_local = threading.local()

def get_session():
    sess = getattr(_local, "session", None)
    if sess is None:
        sess = requests.Session()
        try:
            sess.get(BASE_URL, headers=HTML_HEADERS, timeout=15)
        except requests.RequestException:
            pass
        _local.session = sess
    return sess

def fetch_url(url, is_json=False):
    sess = get_session()
    headers = JSON_HEADERS if is_json else HTML_HEADERS
    resp = sess.get(
        url,
        headers=headers,
        timeout=15,
        allow_redirects=True,
    )
    resp.raise_for_status()
    return resp.json() if is_json else resp.text

def parse_home(html_text):
    soup = BeautifulSoup(html_text, "html.parser")
    result = {}

    popular = []
    for item in soup.select('.owl-carousel .item'):
        a_tag = item.select_one('h3 a')
        if not a_tag:
            continue
        title = a_tag.get_text(strip=True)
        url = a_tag.get('href', '')
        slug = url.rstrip('/').split('/')[-1] if url else ''
        img_tag = item.select_one('img')
        cover = img_tag.get('src') if img_tag else ''
            
        chap_a = item.select_one('.slide-caption > a')
        latest = chap_a.get_text(strip=True) if chap_a else ''
        if latest and title and latest.lower().startswith(f"read {title.lower()}"):
            latest = latest[len(f"read {title}"):].strip()
        
        popular.append({
            "title": title,
            "slug": slug,
            "cover": cover,
            "url": f"/nato/manga/{slug}/details",
            "latest": latest
        })
        
    if popular:
         result["popular"] = {
             "title": "Popular Manga",
             "items": popular
         }

    latest_items = []
    for item in soup.select('.doreamon .itemupdate'):
        a_title = item.select_one('h3 a')
        if not a_title:
             continue
        title = re.sub(r'\s+', ' ', a_title.get_text(strip=True)).strip()
        
        url = a_title.get('href', '')
        slug = url.rstrip('/').split('/')[-1] if url else ''
        
        img_a = item.select_one('a.tooltip img')
        cover = img_a.get('src') if img_a else ''
            
        first_chap = item.select_one('ul li:nth-of-type(2) span a')
        latest = first_chap.get_text(strip=True) if first_chap else ''
        if latest and title and latest.lower().startswith(f"read {title.lower()}"):
            latest = latest[len(f"read {title}"):].strip()
        
        latest_items.append({
            "title": title,
            "slug": slug,
            "cover": cover,
            "url": f"/nato/manga/{slug}/details",
            "latest": latest
        })
        
    if latest_items:
         result["latest"] = {
             "title": "Latest Manga Releases",
             "items": latest_items
         }
         
    return result

def get_manga_details(slug):
    safe_slug = urllib.parse.quote(slug, safe="")
    url = f"{BASE_URL}/manga/{safe_slug}"
    html = fetch_url(url)
    soup = BeautifulSoup(html, "html.parser")
    
    info_top = soup.select_one('.manga-info-top') or soup.select_one('.comic-info-wrap')
    if not info_top:
        return None
        
    h1 = info_top.select_one('h1')
    title = h1.get_text(strip=True) if h1 else ""
    img = info_top.select_one('img')
    cover = img.get('src') if img else ''
    
    info_list = info_top.select('.manga-info-text li') or info_top.select('.info-wrap > div')
    
    details = {
        "title": title,
        "cover": cover,
        "description": "",
        "authors": "Unknown",
        "status": "Unknown",
        "updated": "Unknown",
        "views": "0",
        "genres": []
    }
    
    desc_node = soup.select_one('#contentBox')
    if desc_node:
        details["description"] = re.sub(r'^.*summary:\s*', '', desc_node.get_text(strip=True), flags=re.IGNORECASE)

    for li in info_list:
        text = li.get_text(strip=True)
        if "Author" in text:
            details["authors"] = text.split(':', 1)[-1].strip()
        elif "Status" in text:
            details["status"] = text.split(':', 1)[-1].strip()
        elif "Last updated" in text:
            details["updated"] = text.split(':', 1)[-1].strip()
        elif "View" in text:
            details["views"] = text.split(':', 1)[-1].strip()
        elif "Genres" in text:
            genres_list = li.select('a')
            details["genres"] = [g.get_text(strip=True) for g in genres_list]

    api_url = f"{BASE_URL}/api/manga/{safe_slug}/chapters"
    try:
        api_data = fetch_url(api_url, is_json=True)
        chapters = []
        if api_data and "data" in api_data and "chapters" in api_data["data"]:
            for c in api_data["data"]["chapters"]:
                chapters.append({
                    "id": c["chapter_slug"],
                    "title": c["chapter_name"],
                    "updated": c["updated_at"]
                })
        details["chapters"] = chapters
    except (requests.RequestException, ValueError, KeyError):
        details["chapters"] = []
        
    return details

def get_chapter_images(manga_slug, chapter_slug):
    safe_manga = urllib.parse.quote(manga_slug, safe="")
    safe_chapter = urllib.parse.quote(chapter_slug, safe="")
    url = f"{BASE_URL}/manga/{safe_manga}/{safe_chapter}"
    html = fetch_url(url)
    
    match = re.search(r'var\s+chapterImages\s*=\s*(.*?);', html)
    if not match:
        return []
        
    try:
        paths = json.loads(match.group(1))
        cdn_match = re.search(r'var\s+cdns\s*=\s*(.*?);', html)
        if cdn_match:
            cdns = json.loads(cdn_match.group(1))
            base_cdn = cdns[0] if cdns else "https://img-r1.2xstorage.com/"
        else:
            base_cdn = "https://img-r1.2xstorage.com/"
        base_cdn = base_cdn.rstrip("/") + "/"
        return [f"{base_cdn}{str(p).lstrip('/')}" for p in paths]
    except (json.JSONDecodeError, TypeError, IndexError):
        return []

if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        with open("nato.html", "r", encoding="utf-8") as f:
            html = f.read()
        print(json.dumps(parse_home(html), indent=2))
    else:
        cmd = sys.argv[1]
        if cmd == "details" and len(sys.argv) > 2:
            print(json.dumps(get_manga_details(sys.argv[2]), indent=2))
        elif cmd == "images" and len(sys.argv) > 3:
            print(json.dumps(get_chapter_images(sys.argv[2], sys.argv[3]), indent=2))
