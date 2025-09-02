import os
import hashlib
from fastapi import FastAPI, Request, status, UploadFile, File, Form
from fastapi.templating import Jinja2Templates
from fastapi.responses import StreamingResponse


VIDEO_FILE = "video.mp4"
CHUNK_SIZE = 1024 * 1024

app = FastAPI(title="video-streaming")
templates = Jinja2Templates(directory="templates")

def generate_video_chunks():
    with open(VIDEO_FILE, "rb") as video_file:
        counter = 0
        while True:
            data = video_file.read(CHUNK_SIZE)
            if not data:
                print("No more data to send")
                break
            counter += 1
            print(f"Sending chunk {counter}")
            yield data

@app.get("/")
async def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request, "title":"Video-streaming"})

@app.get("/stream-video")
async def stream_video(request: Request):
    headers = {
        "content-type":"video/mp4",
        "accept-ranges":"bytes",
        "content-encoding":"identity",
        "content-length":str(os.path.getsize(VIDEO_FILE)),
        "content-range":f"bytes 0-{os.path.getsize(VIDEO_FILE)-1}/{os.path.getsize(VIDEO_FILE)}"
    }
    return StreamingResponse(content=generate_video_chunks(), headers=headers,
                             status_code=status.HTTP_206_PARTIAL_CONTENT,
                             media_type="video/mp4")

@app.post("/upload-video")
async def upload_video(request: Request, video: UploadFile = File(...)):
    # Get client MD5 from headers
    client_md5 = request.headers.get("X-Client-MD5")
    content = await video.read()
    print(f"Client MD5: {client_md5}")
    server_md5 = hashlib.md5(content).hexdigest()
    print(f"Server MD5: {server_md5}")
    with open(VIDEO_FILE, "wb") as f:
        f.write(content)
    

    is_corrupted = False
    if client_md5:
        is_corrupted = client_md5.lower() != server_md5.lower()
        print(f"Is corrupted: {is_corrupted}")
    print(f"is not corrupted: {not is_corrupted}")
    return {
        "message": "Video uploaded successfully", 
        "filename": video.filename,
        "server_md5": server_md5,
        "client_md5": client_md5,
        "is_corrupted": is_corrupted
    }

