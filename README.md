# Real-Time Vehicle Analytics Pipeline

```
MP4/camera -> FFmpeg -> MediaMTX (/traffic) -> DeepStream -> PostgreSQL -> FastAPI -> React
                              ^                     |
                              +---- /annotated <----+  (video with boxes, played as HLS)
```

## Prerequisites (Windows 11 + WSL2)
| Need | Notes |
|---|---|
| Windows 11 with a GeForce/RTX GPU and a current NVIDIA driver | install the driver on Windows only |
| WSL2 with Ubuntu 24.04 | all commands below run inside Ubuntu |
| Docker Engine + Compose | inside Ubuntu |
| NVIDIA Container Toolkit **1.18.0-1** | 1.19.1-1 crashes the video codecs on WSL2 |
| Node.js 22 | for the dashboard |

DeepStream and PostgreSQL run in containers, so they need no manual install.

## Run
```bash
./tools/get_color_model.sh             # once: colour model + sample video
docker compose up -d mediamtx publisher   # check http://localhost:8888/traffic
docker compose up -d --build
docker compose logs -f pipeline        # prints COUNT lines
docker compose exec postgres psql -U traffic -c "SELECT * FROM vehicle_events ORDER BY id DESC LIMIT 5;"
cd web && npm install && npm run dev   # http://localhost:5173
```

## Pipeline configuration
| Setting | Where |
|---|---|
| Counting line (`x1,y1,x2,y2` on a 1280x720 frame) | `LINE` in `docker-compose.yml` |
| Detector threshold | `pipeline/configs/detector.txt` |
| Colour model, minimum crop size | `pipeline/configs/color.txt` |
| Tracker | NvDCF, DeepStream's `config_tracker_NvDCF_perf.yml` |

Pipeline order: `nvurisrcbin > nvstreammux > nvinfer (detect) > nvtracker > nvinfer (colour) >
nvdsanalytics (draws line) > nvdsosd > encoder > rtspclientsink`.

Counting happens in `pipeline/line_counter.py`: the bottom-middle of each tracked box must cross the
line. Each tracker ID is counted once, and its colour is the most frequent answer seen.

## Test the counting logic (no GPU needed)
```bash
cd pipeline && python3 -m pytest
```

## Known limits
- Only the `car` class is counted (the colour model is trained on cars).
- If the tracker loses a vehicle and gives it a new ID before it reaches the line, colour votes restart;
  if this happens on the line itself, a crossing can be missed or repeated.
- Demo passwords are for local use only.

The colour model is NVIDIA's DeepStream 6.3 CarColor network converted to ONNX; DeepStream 9 does not ship one.
