import os
import re
import json
import urllib.parse
import urllib.request
import requests
from flask import Flask, request, jsonify, render_template, redirect, Response
from flask_cors import CORS
import yt_dlp

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = Flask(
    __name__,
    template_folder=os.path.join(BASE_DIR, 'templates'),
    static_folder=os.path.join(BASE_DIR, 'static')
)
CORS(app)

# Path to cookies.txt if provided
COOKIES_FILE = os.path.join(BASE_DIR, 'cookies.txt')

def detect_platform(url):
    u = url.lower()
    if 'tiktok.com' in u:
        return 'tiktok'
    elif 'instagram.com' in u or 'instagr.am' in u:
        return 'instagram'
    elif 'youtube.com' in u or 'youtu.be' in u:
        return 'youtube'
    elif 'facebook.com' in u or 'fb.watch' in u:
        return 'facebook'
    elif 'twitter.com' in u or 'x.com' in u:
        return 'twitter'
    return 'other'

def resolve_tiktok_tikwm(url):
    """Fast extraction for TikTok using TikWM free endpoint"""
    try:
        resp = requests.post(
            'https://www.tikwm.com/api/',
            headers={
                'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8',
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            },
            data={'url': url, 'count': 12, 'cursor': 0, 'web': 1, 'hd': 1},
            timeout=10
        )
        data = resp.json()
        if data.get('code') == 0 and 'data' in data:
            d = data['data']
            title = d.get('title') or 'TikTok Media'
            author = d.get('author', {}).get('nickname') or d.get('author', {}).get('unique_id') or 'TikTok Creator'
            
            # Robust cover resolution
            cover = d.get('cover') or d.get('origin_cover') or d.get('dynamic_cover')
            if cover and cover.startswith('/'):
                cover = 'https://www.tikwm.com' + cover
            
            downloads = []
            images = []

            # Check if photo slides / images (TikTok Carousel)
            raw_images = d.get('images', [])
            if raw_images:
                for idx, img in enumerate(raw_images):
                    if isinstance(img, str):
                        img_url = 'https://www.tikwm.com' + img if img.startswith('/') else img
                        images.append(img_url)
                        downloads.append({
                            'label': f'Download Foto #{idx + 1}',
                            'quality': 'HD Photo',
                            'ext': 'jpg',
                            'url': img_url
                        })

            if not cover and images:
                cover = images[0]

            # HD video (if present)
            hd_url = d.get('hdplay')
            if hd_url:
                if hd_url.startswith('/'):
                    hd_url = 'https://www.tikwm.com' + hd_url
                downloads.insert(0, {
                    'label': 'Video HD (Tanpa Watermark)',
                    'quality': '1080p HD',
                    'ext': 'mp4',
                    'url': hd_url
                })

            # Normal video (no watermark)
            play_url = d.get('play')
            if play_url:
                if play_url.startswith('/'):
                    play_url = 'https://www.tikwm.com' + play_url
                if play_url != hd_url:
                    downloads.insert(1 if hd_url else 0, {
                        'label': 'Video Standar (Tanpa Watermark)',
                        'quality': '720p',
                        'ext': 'mp4',
                        'url': play_url
                    })
            
            # Audio
            music_url = d.get('music')
            if music_url:
                if music_url.startswith('/'):
                    music_url = 'https://www.tikwm.com' + music_url
                downloads.append({
                    'label': 'Audio Musik (MP3)',
                    'quality': 'Audio',
                    'ext': 'mp3',
                    'url': music_url
                })

            return {
                'success': True,
                'platform': 'tiktok',
                'title': title,
                'author': author,
                'thumbnail': cover or (images[0] if images else None),
                'duration': d.get('duration', 0),
                'type': 'multiple_images' if images else 'video',
                'downloads': downloads,
                'images': images
            }
    except Exception as e:
        print('TikWM resolver exception:', e)
    return None

def is_direct_http_format(f):
    """Ensure format is a direct downloadable HTTP/HTTPS file (not HLS/DASH manifest or storyboard)."""
    url_stream = f.get('url') or ''
    if not url_stream or not url_stream.startswith(('http://', 'https://')):
        return False
    protocol = (f.get('protocol') or 'https').lower()
    if protocol not in ('http', 'https'):
        return False
    if '.m3u8' in url_stream or '.mpd' in url_stream:
        return False
    ext = (f.get('ext') or '').lower()
    if ext in ('mhtml', 'vtt', 'srt', 'ttml', 'srv1', 'srv2', 'srv3', 'json3', 'jpg', 'jpeg', 'png', 'webp'):
        return False
    return True

def is_muxed_video_format(f):
    """Returns True ONLY if format is a direct HTTP video that includes audio (not video-only DASH)."""
    if not is_direct_http_format(f):
        return False
    vcodec = f.get('vcodec')   # None means unknown (often progressive muxed!), 'none' means explicitly NO video
    acodec = f.get('acodec')   # None means unknown (often progressive muxed!), 'none' means explicitly NO audio
    video_ext = f.get('video_ext')
    container = (f.get('container') or '').lower()
    format_note = (f.get('format_note') or '').lower()
    format_id = str(f.get('format_id') or '').lower()

    # Explicitly exclude video-only (acodec == 'none') or audio-only (vcodec == 'none' / video_ext == 'none')
    # NOTE: Do NOT check audio_ext == 'none' because yt-dlp ALWAYS sets audio_ext='none' on muxed video containers!
    if vcodec == 'none' or acodec == 'none':
        return False
    if video_ext == 'none':
        return False
    # Exclude DASH containers/formats unless both vcodec and acodec are explicitly present
    has_explicit_both = bool(vcodec and vcodec != 'none' and acodec and acodec != 'none')
    if ('dash' in container or format_id.startswith('dash')) and not has_explicit_both:
        return False
    if 'dash video' in format_note or 'video only' in format_note:
        return False
    return True

def format_sort_key(f):
    """Sort best quality muxed MP4 formats first."""
    ext = (f.get('ext') or 'mp4').lower()
    is_mp4 = 1 if ext == 'mp4' else 0
    height = f.get('height') or 0
    fid = str(f.get('format_id') or '').lower()
    hd_bonus = 2 if fid == 'hd' else (1 if fid == 'sd' else 0)
    tbr = f.get('tbr') or f.get('vbr') or 0
    return (is_mp4, height, hd_bonus, tbr)

def resolve_youtube(url):
    """Dedicated YouTube resolver that guarantees Video & MP3 downloads without bot issues"""
    pattern = r'(?:v=|\/|youtu\.be\/|shorts\/)([a-zA-Z0-9_-]{11})'
    match = re.search(pattern, url)
    video_id = match.group(1) if match else None

    title = 'YouTube Video'
    author = 'YouTube'
    # Always prioritize hqdefault.jpg because maxresdefault.jpg returns a 120x90 3-dots placeholder on videos without 1080p thumbnail!
    thumbnail = f"https://i.ytimg.com/vi/{video_id}/hqdefault.jpg" if video_id else None

    # 1. Fetch accurate metadata via YouTube oEmbed
    if video_id:
        try:
            oembed_url = f"https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v={video_id}&format=json"
            resp = requests.get(oembed_url, timeout=5, headers={'User-Agent': 'Mozilla/5.0'})
            if resp.status_code == 200:
                oe = resp.json()
                title = oe.get('title') or title
                author = oe.get('author_name') or author
                if oe.get('thumbnail_url'):
                    thumbnail = oe.get('thumbnail_url')
        except Exception as e:
            print('oEmbed error:', e)

    # 2. Try yt-dlp to get direct stream formats
    downloads = []
    try:
        ydl_opts = {
            'quiet': True,
            'no_warnings': True,
            'skip_download': True,
            'no_color': True,
            'extractor_args': {
                'youtube': {
                    'player_client': ['android', 'ios', 'web_embedded']
                }
            }
        }
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            if info:
                title = info.get('title') or title
                author = info.get('uploader') or author
                t = info.get('thumbnail')
                if t and 'maxresdefault' not in t:
                    thumbnail = t

                formats = info.get('formats') or []
                seen_q = set()

                # Progressive MP4 formats (strictly BOTH video and audio, sorted highest quality first)
                muxed_formats = [f for f in formats if is_muxed_video_format(f)]
                muxed_formats.sort(key=format_sort_key, reverse=True)

                for f in muxed_formats:
                    u = f.get('url')
                    h = f.get('height')
                    ext = (f.get('ext') or 'mp4').lower()
                    q = f"{h}p HD" if h and h >= 720 else (f"{h}p" if h else "MP4 Video")
                    if q not in seen_q:
                        seen_q.add(q)
                        downloads.append({
                            'label': f"Video {ext.upper()} ({q})",
                            'quality': q,
                            'ext': ext if ext in ('mp4', 'webm') else 'mp4',
                            'url': u
                        })

                # Best Audio
                audio_formats = [
                    f for f in formats
                    if is_direct_http_format(f) and f.get('vcodec') == 'none' and f.get('acodec') and f.get('acodec') != 'none'
                ]
                audio_formats.sort(key=lambda f: f.get('abr') or f.get('tbr') or 0, reverse=True)
                if audio_formats:
                    downloads.append({
                        'label': "Audio Musik (MP3 / M4A)",
                        'quality': 'Audio',
                        'ext': 'mp3',
                        'url': audio_formats[0].get('url')
                    })
    except Exception as e:
        print('yt-dlp youtube extraction error:', e)

    # 3. Ensure HD 1080p and MP3 options are always available
    if video_id:
        has_audio = any(dl.get('ext') == 'mp3' for dl in downloads)
        if not has_audio:
            downloads.append({
                'label': 'Unduh Audio Saja (MP3)',
                'quality': 'MP3 Audio',
                'ext': 'mp3',
                'url': f"https://y2mate.nu/en/watch?v={video_id}"
            })
        
        has_hd = any('720' in dl.get('quality', '') or '1080' in dl.get('quality', '') for dl in downloads)
        if not has_hd:
            downloads.insert(0, {
                'label': 'Unduh Video MP4 (HD 1080p / 720p)',
                'quality': 'Full HD',
                'ext': 'mp4',
                'url': f"https://ssyoutube.com/watch?v={video_id}"
            })

    return {
        'success': True,
        'platform': 'youtube',
        'title': title,
        'author': author,
        'thumbnail': thumbnail or (f"https://i.ytimg.com/vi/{video_id}/hqdefault.jpg" if video_id else None),
        'duration': 0,
        'type': 'video',
        'downloads': downloads,
        'images': []
    }

def resolve_with_ytdlp(url, platform):
    """Universal resolver using yt-dlp with full Carousel, Photo, & Video support"""
    # Delegate YouTube to specialized bulletproof resolver
    if platform == 'youtube':
        return resolve_youtube(url)

    ydl_opts = {
        'quiet': True,
        'no_warnings': True,
        'skip_download': True,
        'no_color': True,
        'extract_flat': 'in_playlist',
        'ignoreerrors': True,
        'ignore_no_formats_error': True,
        'allow_unplayable_formats': True
    }
    if os.path.exists(COOKIES_FILE):
        ydl_opts['cookiefile'] = COOKIES_FILE

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=False)
        if not info:
            raise Exception('Gagal mengekstrak data dari link ini.')
        
        title = info.get('title') or 'Media Download'
        thumbnail = info.get('thumbnail')
        if not thumbnail and info.get('thumbnails'):
            thumbnail = info.get('thumbnails')[-1].get('url')
            
        duration = info.get('duration') or 0
        author = info.get('uploader') or info.get('channel') or platform.capitalize()
        
        # 1. HANDLE CAROUSEL / MULTI-ITEMS (Instagram Carousel / Album)
        entries = list(info.get('entries') or [])
        if entries:
            images = []
            downloads = []
            for idx, entry in enumerate(entries):
                if not entry:
                    continue
                
                entry_url = entry.get('url')
                entry_ext = entry.get('ext') or 'jpg'
                entry_thumb = entry.get('thumbnail')
                if not entry_thumb and entry.get('thumbnails'):
                    entry_thumb = entry.get('thumbnails')[-1].get('url')
                
                # Check formats in entry (strictly prefer muxed video+audio format, never blind formats[-1]!)
                entry_formats = entry.get('formats') or []
                if entry_formats:
                    muxed_entry = [f for f in entry_formats if is_muxed_video_format(f)]
                    if muxed_entry:
                        muxed_entry.sort(key=format_sort_key, reverse=True)
                        best_f = muxed_entry[0]
                        entry_url = best_f.get('url')
                        entry_ext = best_f.get('ext') or 'mp4'
                    elif not entry_url:
                        valid_entry = [f for f in entry_formats if is_direct_http_format(f) and f.get('vcodec') != 'none']
                        if valid_entry:
                            valid_entry.sort(key=format_sort_key, reverse=True)
                            best_f = valid_entry[0]
                            entry_url = best_f.get('url')
                            entry_ext = best_f.get('ext') or entry_ext
                
                if not entry_url:
                    entry_url = entry_thumb

                if entry_url:
                    is_vid = entry_ext in ['mp4', 'webm', 'mov'] and entry.get('vcodec') != 'none'
                    label = f"Item #{idx + 1} ({'Video MP4' if is_vid else 'Foto HD'})"
                    downloads.append({
                        'label': label,
                        'quality': 'HD Video' if is_vid else 'HD Photo',
                        'ext': entry_ext if is_vid else 'jpg',
                        'url': entry_url
                    })
                    if not is_vid:
                        images.append(entry_url)
                    elif entry_thumb:
                        images.append(entry_thumb)

            if downloads:
                return {
                    'success': True,
                    'platform': platform,
                    'title': title,
                    'author': author,
                    'thumbnail': images[0] if images else thumbnail,
                    'duration': duration,
                    'type': 'multiple_images' if len(images) > 0 else 'multiple',
                    'downloads': downloads,
                    'images': images
                }

        # 2. HANDLE SINGLE PHOTO / POST WITHOUT VIDEO (Instagram, TikTok, Twitter only, NEVER YouTube!)
        formats = info.get('formats') or []
        video_formats = [f for f in formats if f.get('vcodec') != 'none' and f.get('url')]

        if not video_formats or info.get('ext') in ['jpg', 'jpeg', 'png', 'webp']:
            best_img = info.get('url')
            if not best_img and info.get('thumbnails'):
                best_img = info.get('thumbnails')[-1].get('url')
            if not best_img:
                best_img = thumbnail
            
            if best_img:
                return {
                    'success': True,
                    'platform': platform,
                    'title': title,
                    'author': author,
                    'thumbnail': best_img,
                    'duration': 0,
                    'type': 'image',
                    'downloads': [{
                        'label': 'Download Foto HD (Kualitas Asli)',
                        'quality': 'Original HD',
                        'ext': 'jpg',
                        'url': best_img
                    }],
                    'images': [best_img]
                }

        # 3. HANDLE REGULAR VIDEO & AUDIO
        downloads = []
        seen_qualities = set()

        # Strictly prioritize muxed (video + audio together) progressive formats, highest quality first
        muxed_formats = [f for f in formats if is_muxed_video_format(f)]
        muxed_formats.sort(key=format_sort_key, reverse=True)

        for f in muxed_formats:
            url_stream = f.get('url')
            ext = (f.get('ext') or 'mp4').lower()
            height = f.get('height')
            fid = str(f.get('format_id') or '').lower()

            if height:
                quality_label = f"{height}p HD" if height >= 720 else f"{height}p"
            elif fid == 'hd':
                quality_label = "HD"
            elif fid == 'sd':
                quality_label = "SD"
            else:
                quality_label = "MP4 Video"

            if quality_label not in seen_qualities:
                seen_qualities.add(quality_label)
                downloads.append({
                    'label': f"Video MP4 ({quality_label})",
                    'quality': quality_label,
                    'ext': ext if ext in ('mp4', 'webm', 'mov') else 'mp4',
                    'url': url_stream
                })

        # Fallback to top-level info URL if yt-dlp provided a direct muxed URL there
        if not downloads and info.get('url') and is_muxed_video_format(info):
            downloads.append({
                'label': "Video MP4 (HD)",
                'quality': "HD",
                'ext': info.get('ext') or 'mp4',
                'url': info.get('url')
            })

        # Last resort: if platform truly only has DASH video-only streams, label it clearly
        if not downloads:
            video_only = [f for f in formats if is_direct_http_format(f) and f.get('vcodec') != 'none']
            video_only.sort(key=format_sort_key, reverse=True)
            for f in video_only:
                url_stream = f.get('url')
                height = f.get('height')
                quality_label = f"{height}p" if height else "Video MP4"
                if quality_label not in seen_qualities:
                    seen_qualities.add(quality_label)
                    downloads.append({
                        'label': f"Video MP4 ({quality_label} - Tanpa Suara)",
                        'quality': f"{quality_label} Video Only",
                        'ext': 'mp4',
                        'url': url_stream
                    })

        # Best Audio
        audio_stream = None
        audio_only = [
            f for f in formats
            if is_direct_http_format(f) and f.get('vcodec') == 'none' and f.get('acodec') and f.get('acodec') != 'none'
        ]
        audio_only.sort(key=lambda f: f.get('abr') or f.get('tbr') or 0, reverse=True)
        if audio_only:
            audio_stream = audio_only[0].get('url')
        elif muxed_formats:
            # Fallback to best muxed stream if no separate audio-only stream exists
            audio_stream = muxed_formats[0].get('url')
        
        if audio_stream:
            downloads.append({
                'label': 'Audio Musik (MP3 / M4A)',
                'quality': 'Audio',
                'ext': 'mp3',
                'url': audio_stream
            })

        return {
            'success': True,
            'platform': platform,
            'title': title,
            'author': author,
            'thumbnail': thumbnail,
            'duration': duration,
            'type': 'video',
            'downloads': downloads,
            'images': []
        }

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/api/resolve', methods=['POST', 'GET'])
def api_resolve():
    if request.method == 'POST':
        data = request.get_json(silent=True) or {}
        url = data.get('url', '').strip()
    else:
        url = request.args.get('url', '').strip()

    if not url:
        return jsonify({'success': False, 'message': 'Masukkan URL video atau gambar terlebih dahulu.'}), 400

    platform = detect_platform(url)

    # 1. Specialized TikTok resolver (fastest, no watermark & photo carousel support)
    if platform == 'tiktok':
        result = resolve_tiktok_tikwm(url)
        if result:
            return jsonify(result)

    # 2. Specialized YouTube resolver (guaranteed video & audio, never mistaken as photo)
    if platform == 'youtube':
        return jsonify(resolve_youtube(url))

    # 3. Universal yt-dlp resolver (Instagram, Facebook, Twitter, TikTok fallback)
    try:
        result = resolve_with_ytdlp(url, platform)
        return jsonify(result)
    except Exception as e:
        error_msg = str(e)
        if 'Instagram sent an empty media response' in error_msg:
            error_msg = 'Akun Instagram ini diprivat atau postingan ini membutuhkan login Instagram. Pastikan akun dan postingan bersifat publik.'
        elif 'Video unavailable' in error_msg:
            error_msg = 'Video tidak ditemukan atau bersifat privat.'
        return jsonify({'success': False, 'message': error_msg}), 500

@app.route('/api/download')
def api_download():
    """Fast direct redirect to bypass Vercel serverless payload limits"""
    media_url = request.args.get('url')
    if not media_url:
        return 'URL tidak ditemukan', 400
    
    return redirect(media_url, code=302)

@app.route('/api/proxy-thumb')
def proxy_thumb():
    """Stream small thumbnail to bypass strict client referrer / CORS policies"""
    img_url = request.args.get('url')
    if not img_url:
        return redirect('/static/logo_red.png', code=302)
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'image/avif,image/webp,image/apng,image/svg+xml,image/*,*/*;q=0.8'
        }
        resp = requests.get(img_url, headers=headers, timeout=6, stream=True)
        if resp.status_code == 200:
            content_type = resp.headers.get('Content-Type', 'image/jpeg')
            return Response(resp.iter_content(chunk_size=16384), content_type=content_type)
    except Exception as e:
        print('Proxy thumb error:', e)
    return redirect(img_url, code=302)

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    print(f"Server Downloader berjalan di http://localhost:{port}")
    app.run(host='0.0.0.0', port=port, debug=False)
