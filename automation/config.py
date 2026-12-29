"""Config for Hindi Stories automation pipeline."""
import os

# Hindi TTS voice (edge-tts free voices)
HINDI_VOICE = os.getenv("HINDI_VOICE", "hi-IN-SwaraNeural")  # Female, natural Hindi
HINDI_VOICE_MALE = os.getenv("HINDI_VOICE_MALE", "hi-IN-MadhurNeural")  # Male alternative
TTS_RATE = os.getenv("TTS_RATE", "-10%")  # Slightly slower for storytelling

# Video settings
VIDEO_WIDTH = 1280
VIDEO_HEIGHT = 720
THUMBNAIL_WIDTH = 1280
THUMBNAIL_HEIGHT = 720
FPS = 30

# Channel defaults (edit after channel name final)
CHANNEL_NAME = os.getenv("CHANNEL_NAME", "Kahani Ka Pitara")
CHANNEL_HANDLE = os.getenv("CHANNEL_HANDLE", "@kahanikapitara-bytejas")
CHANNEL_URL = os.getenv("CHANNEL_URL", "https://www.youtube.com/@kahanikapitara-bytejas")
UPLOAD_TIME = "20:00"  # 8 PM IST

# Categories
CATEGORIES = {
    "horror": "Horror Kahaniya",
    "moral": "Moral Kahaniya",
    "mythology": "Mythology Kahaniya",
    "panchtantra": "Panchtantra Kahaniya",
}

# Colors for thumbnails (high contrast, horror-friendly)
THUMBNAIL_COLORS = {
    "horror": {"bg": (20, 10, 30), "text": (255, 220, 100), "accent": (200, 50, 50)},
    "moral": {"bg": (30, 50, 20), "text": (255, 240, 180), "accent": (100, 200, 100)},
    "mythology": {"bg": (40, 25, 10), "text": (255, 200, 80), "accent": (255, 140, 0)},
    "panchtantra": {"bg": (20, 40, 60), "text": (255, 255, 200), "accent": (80, 180, 255)},
}
