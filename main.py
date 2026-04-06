from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import subprocess
import json
import re
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="yt-dlp Microservice", version="1.0.0")

# Allow CORS from your Vercel app
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class VideoRequest(BaseModel):
    url: str
    format: str = "best[ext=mp4]/best"


class VideoResponse(BaseModel):
    streamUrl: str
    title: str
    author: str
    duration: float
    thumbnail: str


def sanitize_url(url: str) -> str:
    """Basic URL validation"""
    if not re.match(r"https?://", url):
        raise ValueError("Invalid URL")
    return url


@app.get("/health")
def health_check():
    """Check if the service is running"""
    try:
        result = subprocess.run(
            ["yt-dlp", "--version"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        return {
            "status": "healthy",
            "yt-dlp": result.stdout.strip(),
        }
    except Exception as e:
        return {"status": "unhealthy", "error": str(e)}


@app.post("/video", response_model=VideoResponse)
def get_video_info(req: VideoRequest):
    """Get video stream URL and metadata"""
    try:
        url = sanitize_url(req.url)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    try:
        # Get video metadata as JSON
        logger.info(f"Fetching metadata for: {url}")
        meta_result = subprocess.run(
            [
                "yt-dlp",
                "--dump-json",
                "--no-warnings",
                "--no-playlist",
                url,
            ],
            capture_output=True,
            text=True,
            timeout=60,
        )

        if meta_result.returncode != 0:
            logger.error(f"yt-dlp metadata failed: {meta_result.stderr}")
            raise HTTPException(
                status_code=400,
                detail=f"Failed to fetch video info: {meta_result.stderr[:500]}",
            )

        meta = json.loads(meta_result.stdout)

        # Get direct stream URL
        logger.info(f"Fetching stream URL for: {url}")
        url_result = subprocess.run(
            [
                "yt-dlp",
                "-f",
                req.format,
                "-g",
                "--no-warnings",
                "--no-playlist",
                url,
            ],
            capture_output=True,
            text=True,
            timeout=60,
        )

        if url_result.returncode != 0:
            logger.error(f"yt-dlp URL failed: {url_result.stderr}")
            raise HTTPException(
                status_code=400,
                detail=f"Failed to get stream URL: {url_result.stderr[:500]}",
            )

        stream_url = url_result.stdout.strip().split("\n")[0]

        # Check if we got an HLS manifest (less ideal for direct use)
        if "manifest/hls" in stream_url:
            logger.info("Got HLS manifest, falling back to itag 18...")
            fallback_result = subprocess.run(
                [
                    "yt-dlp",
                    "-f",
                    "18",
                    "-g",
                    "--no-warnings",
                    "--no-playlist",
                    url,
                ],
                capture_output=True,
                text=True,
                timeout=60,
            )
            if fallback_result.returncode == 0:
                stream_url = fallback_result.stdout.strip().split("\n")[0]

        if not stream_url:
            raise HTTPException(status_code=500, detail="No stream URL available")

        return VideoResponse(
            streamUrl=stream_url,
            title=meta.get("title", "Unknown"),
            author=meta.get("uploader", "Unknown"),
            duration=meta.get("duration", 0),
            thumbnail=meta.get("thumbnail", ""),
        )

    except HTTPException:
        raise
    except subprocess.TimeoutExpired:
        raise HTTPException(status_code=504, detail="Request timed out")
    except json.JSONDecodeError:
        raise HTTPException(status_code=500, detail="Failed to parse video metadata")
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
