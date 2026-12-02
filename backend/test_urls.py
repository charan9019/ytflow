import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from app.services.youtube import validate_youtube_url, PublicError

def test_watch_url_normalized():
    assert validate_youtube_url('https://www.youtube.com/watch?v=BaW_utikgxk') == 'https://www.youtube.com/watch?v=BaW_utikgxk'

def test_short_url_normalized():
    assert validate_youtube_url('https://youtu.be/BaW_utikgxk?t=20') == 'https://www.youtube.com/watch?v=BaW_utikgxk'

def test_shorts_url_supported():
    assert validate_youtube_url('https://www.youtube.com/shorts/BaW_utikgxk') == 'https://www.youtube.com/watch?v=BaW_utikgxk'

def test_playlist_rejected():
    try:
        validate_youtube_url('https://www.youtube.com/playlist?list=PL123456')
        assert False, 'playlist should be rejected'
    except PublicError:
        pass

def test_non_youtube_host_rejected():
    try:
        validate_youtube_url('https://example.com/watch?v=BaW_utikgxk')
        assert False, 'non-YouTube host should be rejected'
    except PublicError:
        pass

def test_credentials_rejected():
    try:
        validate_youtube_url('https://user:pass@youtube.com/watch?v=BaW_utikgxk')
        assert False, 'credentials should be rejected'
    except PublicError:
        pass
