---
title: CapCut Studio Video Maker
emoji: 🎬
colorFrom: blue
colorTo: pink
sdk: docker
app_port: 7860
pinned: false
---

# CapCut Studio — Tạo Video Nhạc Từ Ảnh & Lyric AI

Ứng dụng web tạo video MP4 (`9:16`, `16:9`, `1:1`) có xem trước trực tiếp (Preview), 16 Style Presets, Pro VFX theo nhịp Bass, Sóng nhạc, Đĩa than, Lớp phủ phim và Tự động tách Lyric AI (Gemini / OpenAI Whisper).

## Chạy trên máy cá nhân (Windows)
- **Cách 1**: Nhấp đúp `start_app.bat`
- **Cách 2**: Chạy lệnh:
  ```powershell
  python server.py
  ```
  Mở trình duyệt tại `http://127.0.0.1:8765/`.

## Đưa lên GitHub & Chạy Online (Docker)

> **Lưu ý:** GitHub Pages chỉ hỗ trợ web tĩnh nên không chạy được backend Python + FFmpeg. Để chạy online, hãy đẩy mã nguồn lên GitHub rồi kết nối với **Hugging Face Spaces (Docker)** (khuyến nghị vì bản miễn phí có 16GB RAM), **Railway**, **Render**, hoặc **VPS**.

### Bước 1: Đưa code lên GitHub
1. Thư mục đã có sẵn `.gitignore` (tự động loại `.env`, `data/`, `outputs/`, `lyrics_cache/` để không lộ API Key và file cá nhân).
2. Tạo repo mới trên GitHub và đẩy toàn bộ thư mục `video-maker-app` lên repo đó (có thể để Private hoặc Public).

### Bước 2: Mở online bằng Hugging Face Spaces (Miễn phí, 16GB RAM)
1. Vào [huggingface.co/new-space](https://huggingface.co/new-space) -> chọn **SDK: Docker** -> **Blank**.
2. Kết nối GitHub repo hoặc upload toàn bộ file trong `video-maker-app` (trừ `.env`, `data/`, `outputs/`, `lyrics_cache/`).
3. Vào **Settings -> Variables and secrets**, thêm `GEMINI_API_KEY` (hoặc `OPENAI_API_KEY`) nếu dùng tính năng **Auto Lyric AI**.
4. Chờ Docker build xong (~2–3 phút), Space sẽ mở ra URL online công khai dùng được trên cả máy tính và điện thoại.

### Cách khác: Chạy nhanh bằng Docker trên Railway / Render / VPS
- Repo đã có sẵn `Dockerfile` và `render.yaml`, tự động nhận biến môi trường `PORT` và `HOST=0.0.0.0`, kiểm tra sức khỏe tại `/api/health`.
- Trên VPS Linux có Docker:
  ```bash
  docker build -t video-maker-studio .
  docker run -d -p 7860:7860 -e GEMINI_API_KEY="YOUR_KEY" --name video-studio video-maker-studio
  ```
