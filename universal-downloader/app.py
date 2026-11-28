import os
import re
import json
import urllib.parse
import urllib.request
import requests
from flask import Flask, request, jsonify, render_template, Response, stream_with_context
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
            title = d.get('title') or 'TikTok Video'
            author = d.get('author', {}).get('nickname') or d.get('author', {}).get('unique_id') or 'TikTok User'
            cover = d.get('cover')
            if cover and cover.startswith('/'):
                cover = 'https://www.tikwm.com' + cover
            
            downloads = []
            
            # HD video
            hd_url = d.get('hdplay')
            if hd_url:
                if hd_url.startswith('/'):
                    hd_url = 'https://www.tikwm.com' + hd_url
                downloads.append({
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
                downloads.append({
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
            
            # Photo slides / images if TikTok carousel
            images = []
            raw_images = d.get('images', [])
            if raw_images:
                for img in raw_images:
                    if isinstance(img, str):
                        img_url = 'https://www.tikwm.com' + img if img.startswith('/') else img
                        images.append(img_url)

            return {
                'success': True,
                'platform': 'tiktok',
                'title': title,
                'author': author,
                'thumbnail': cover,
                'duration': d.get('duration', 0),
                'type': 'multiple_images' if images else 'video',
                'downloads': downloads,
                'images': images
            }
    except Exception as e:
        print('TikWM resolver exception:', e)
    return None

def resolve_with_ytdlp(url, platform):
    """Universal resolver using yt-dlp"""
    ydl_opts = {
        'quiet': True,
        'no_warnings': True,
        'skip_download': True,
        'no_color': True
    }
    if os.path.exists(COOKIES_FILE):
        ydl_opts['cookiefile'] = COOKIES_FILE

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=False)
        if not info:
            raise Exception('Gagal mengekstrak data dari link ini.')
        
        title = info.get('title') or 'Media Download'
        thumbnail = info.get('thumbnail')
        duration = info.get('duration') or 0
        author = info.get('uploader') or info.get('channel') or platform.capitalize()
        
        # Check if photo / image
        if info.get('ext') in ['jpg', 'jpeg', 'png', 'webp'] or info.get('url', '').endswith(('.jpg', '.png', '.webp')):
            return {
                'success': True,
                'platform': platform,
                'title': title,
                'author': author,
                'thumbnail': thumbnail or info.get('url'),
                'duration': 0,
                'type': 'image',
                'downloads': [{
                    'label': 'Download Gambar (HD)',
                    'quality': 'Original',
                    'ext': info.get('ext') or 'jpg',
                    'url': info.get('url')
                }],
                'images': [info.get('url')]
            }

        # Filter formats for video/audio
        formats = info.get('formats', [])
        downloads = []
        seen_qualities = set()

        # Direct MP4 with video+audio (progressive) or single best stream
        for f in formats:
            # Look for progressive mp4 (has both video and audio)
            vcodec = f.get('vcodec', 'none')
            acodec = f.get('acodec', 'none')
            url_stream = f.get('url')
            ext = f.get('ext')
            height = f.get('height')
            
            if not url_stream or url_stream.startswith('m3u8'):
                continue
                
            if vcodec != 'none' and acodec != 'none' and ext == 'mp4':
                quality_label = f"{height}p" if height else "MP4 Video"
                if quality_label not in seen_qualities:
                    seen_qualities.add(quality_label)
                    downloads.append({
                        'label': f"Video MP4 ({quality_label})",
                        'quality': quality_label,
                        'ext': 'mp4',
                        'url': url_stream
                    })

        # If no combined mp4 was found, pick best format with url
        if not downloads and info.get('url'):
            downloads.append({
                'label': 'Download Video (MP4)',
                'quality': 'Best Available',
                'ext': 'mp4',
                'url': info.get('url')
            })

        # Best Audio
        audio_stream = None
        for f in formats:
            if f.get('vcodec') == 'none' and f.get('acodec') != 'none' and f.get('url'):
                audio_stream = f.get('url')
                break
        
        if audio_stream:
            downloads.append({
                'label': 'Audio Saja (MP3/M4A)',
                'quality': 'Audio',
                'ext': 'm4a',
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

    # 1. Specialized TikTok resolver (fastest & no watermark)
    if platform == 'tiktok':
        result = resolve_tiktok_tikwm(url)
        if result:
            return jsonify(result)

    # 2. Universal yt-dlp resolver (YouTube, Instagram, Facebook, Twitter, TikTok fallback)
    try:
        result = resolve_with_ytdlp(url, platform)
        return jsonify(result)
    except Exception as e:
        error_msg = str(e)
        if 'Instagram sent an empty media response' in error_msg:
            error_msg = 'Akun Instagram ini diprivat atau Instagram membutuhkan login. Pastikan postingan bersifat publik.'
        elif 'Video unavailable' in error_msg:
            error_msg = 'Video tidak ditemukan atau bersifat privat.'
        return jsonify({'success': False, 'message': error_msg}), 500

@app.route('/api/download')
def api_download():
    """Proxy streaming endpoint to force browser download with correct filename"""
    media_url = request.args.get('url')
    filename = request.args.get('title', 'download')
    ext = request.args.get('ext', 'mp4')

    if not media_url:
        return 'URL tidak ditemukan', 400

    # Sanitize filename
    clean_name = re.sub(r'[^\w\s\-\.\(\)]', '', filename).strip() or 'media'
    if not clean_name.endswith(f'.{ext}'):
        clean_name = f"{clean_name}.{ext}"

    try:
        req = requests.get(media_url, stream=True, timeout=20, headers={
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        
        headers = dict(req.headers)
        headers['Content-Disposition'] = f'attachment; filename="{clean_name}"'
        
        # Remove headers that could interfere with chunked streaming
        for h in ['content-encoding', 'transfer-encoding']:
            headers.pop(h, None)

        return Response(
            stream_with_context(req.iter_content(chunk_size=1024 * 1024)),
            status=req.status_code,
            headers=headers
        )
    except Exception as e:
        # Fallback to direct redirect
        return Response(f"<script>window.location.href='{media_url}';</script>", mimetype='text/html')

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    print(f"Server Downloader berjalan di http://localhost:{port}")
    app.run(host='0.0.0.0', port=port, debug=False)
