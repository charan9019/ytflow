import time
from pathlib import Path
from fastapi.testclient import TestClient
from app import main

client = TestClient(main.app)
VIDEO_URL = 'https://www.youtube.com/watch?v=BaW_utikgxk'

def test_health():
    response = client.get('/health')
    assert response.status_code == 200
    assert response.json()['status'] == 'ok'

def test_analyze_rejects_non_youtube_url():
    response = client.post('/api/analyze', json={'url': 'https://example.com/video'})
    assert response.status_code == 400

def test_analyze_returns_metadata(monkeypatch):
    monkeypatch.setattr(main, 'analyze', lambda url: {
        'id': 'BaW_utikgxk', 'title': 'Sample', 'thumbnail': None,
        'uploader': 'Channel', 'duration': 60,
        'resolutions': [{'height': 360, 'label': '360p'}],
        'audio_formats': ['mp3', 'm4a']})
    response = client.post('/api/analyze', json={'url': VIDEO_URL})
    assert response.status_code == 200
    assert response.json()['title'] == 'Sample'

def test_download_job_and_file_delivery(monkeypatch, tmp_path):
    monkeypatch.setattr(main, 'DOWNLOAD_DIR', tmp_path)
    def fake_download(url, media_type, quality, audio_format, output_template, progress_hook):
        target = Path(output_template.replace('%(title).150B-%(id)s', 'sample-video').replace('%(ext)s', 'mp4'))
        target.write_bytes(b'fake-media-for-endpoint-test')
        progress_hook({'status': 'finished'})
    monkeypatch.setattr(main, 'download_media', fake_download)
    response = client.post('/api/download', json={
        'url': VIDEO_URL, 'media_type': 'video', 'quality': '360'})
    assert response.status_code == 202
    job_id = response.json()['job_id']
    deadline = time.time() + 5
    status = None
    while time.time() < deadline:
        status = client.get(f'/api/status/{job_id}')
        if status.status_code == 200 and status.json()['status'] in ('ready', 'error'):
            break
        time.sleep(.05)
    assert status is not None and status.json()['status'] == 'ready'
    file_response = client.get(f'/api/file/{job_id}')
    assert file_response.status_code == 200
    assert file_response.content == b'fake-media-for-endpoint-test'
