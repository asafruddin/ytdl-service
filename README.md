# yt-dlp Microservice

A minimal FastAPI service that wraps `yt-dlp` to get YouTube video stream URLs and metadata. Designed to be deployed on **Railway** as a companion service for the main Vercel app.

## Endpoints

### `GET /health`
Check if the service is running.

```json
{
  "status": "healthy",
  "yt-dlp": "2025.03.31"
}
```

### `POST /video`
Get video stream URL and metadata.

**Request:**
```json
{
  "url": "https://www.youtube.com/watch?v=VIDEO_ID",
  "format": "best[ext=mp4]/best"
}
```

**Response:**
```json
{
  "streamUrl": "https://rr3---sn-...googlevideo.com/videoplayback?...",
  "title": "Video Title",
  "author": "Channel Name",
  "duration": 3974.188,
  "thumbnail": "https://i.ytimg.com/vi/.../maxresdefault.jpg"
}
```

## Deploy to Railway

### Option 1: One-Click Deploy

[![Deploy on Railway](https://railway.app/button.svg)](https://railway.app/template)

### Option 2: Manual Deploy

1. **Create a GitHub repo** with this `ytdlp-service/` folder as the root (or push the whole monorepo and set Railway build path to `ytdlp-service`)

2. **Go to [Railway](https://railway.app)** → New Project → Deploy from GitHub

3. **Configure build settings:**
   - Builder: **Dockerfile**
   - Dockerfile path: `Dockerfile`

4. **Deploy** — Railway will build and deploy automatically

5. **Copy the service URL** from the Railway dashboard (e.g., `https://ytdlp-service-production-xxxx.up.railway.app`)

## Connect to Vercel App

1. Go to your **Vercel Dashboard** → Project → Settings → Environment Variables

2. Add:
   ```
   Name:  YTDLP_SERVICE_URL
   Value: https://your-ytdlp-service-production-xxxx.up.railway.app
   ```

3. **Redeploy** your Vercel app

4. The download API will now use your yt-dlp service automatically

## Local Development

```bash
cd ytdlp-service

# Install dependencies
pip install -r requirements.txt

# Run
uvicorn main:app --reload --port 8000

# Test
curl http://localhost:8000/health

curl -X POST http://localhost:8000/video \
  -H "Content-Type: application/json" \
  -d '{"url":"https://www.youtube.com/watch?v=eh_iAIUUwAE"}'
```

## Docker

```bash
docker build -t ytdlp-service .
docker run -p 8000:8000 ytdlp-service
curl http://localhost:8000/health
```
