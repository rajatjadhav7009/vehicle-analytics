"""RTSP -> detect -> track -> colour -> count -> database + annotated stream.
Uses pyservicemaker, the Python library of DeepStream 9."""
import os
import sys
import uuid
from datetime import datetime, timezone

from pyservicemaker import BatchMetadataOperator, Pipeline, Probe

from db_writer import DbWriter
from line_counter import LineCounter

HERE = os.path.dirname(os.path.abspath(__file__))
DS = "/opt/nvidia/deepstream/deepstream"
CAR_CLASS_ID = 0
COLOR_MODEL_ID = 2                       # gie-unique-id in configs/color.txt
UNTRACKED_ID = 0xFFFFFFFFFFFFFFFF


def parse_line(text):
    x1, y1, x2, y2 = map(int, text.split(","))
    return (x1, y1), (x2, y2)


def write_analytics_config(a, b):
    """nvdsanalytics is used only to DRAW the line; counting is in the probe."""
    mx, my = (a[0] + b[0]) // 2, (a[1] + b[1]) // 2
    path = "/tmp/analytics.txt"
    with open(path, "w") as f:
        f.write(f"""[property]
enable=1
config-width=1280
config-height=720
osd-mode=1

[line-crossing-stream-0]
enable=1
line-crossing-Count={mx};{my - 50};{mx};{my + 50};{a[0]};{a[1]};{b[0]};{b[1]}
class-id={CAR_CLASS_ID}
extended=0
mode=loose
""")
    return path


def read_color(obj):
    """Return the colour name the second model gave this car, if any."""
    for result in obj.classifier_items:
        if result.unique_component_id == COLOR_MODEL_ID and result.n_labels > 0:
            return result.get_n_label(0)
    return None


class VehicleCounter(BatchMetadataOperator):
    """The probe: bounding box -> tracker ID -> line test -> database."""

    def __init__(self, counter, db):
        super().__init__()
        self.counter = counter
        self.db = db
        self.run_id = str(uuid.uuid4())

    def handle_metadata(self, batch_meta):
        for frame in batch_meta.frame_items:
            for obj in frame.object_items:
                if obj.class_id != CAR_CLASS_ID or obj.object_id == UNTRACKED_ID:
                    continue
                box = obj.rect_params
                # bottom-middle of the box = roughly where the tyres touch the road
                foot = (box.left + box.width / 2, box.top + box.height)
                event = self.counter.update(obj.object_id, foot, read_color(obj),
                                            frame.frame_number)
                if event:
                    direction, color = event
                    print(f"COUNT id={obj.object_id} color={color} dir={direction}")
                    self.db.put((self.run_id, obj.object_id, "car", color, direction,
                                 datetime.now(timezone.utc)))
            self.counter.cleanup(frame.frame_number)


def build(analytics_config):
    p = Pipeline("vehicle-analytics")
    p.add("nvurisrcbin", "src", {"uri": os.environ["RTSP_IN"], "select-rtp-protocol": 4})
    p.add("nvstreammux", "mux", {"batch-size": 1, "width": 1280, "height": 720, "live-source": 1})
    p.add("nvinfer", "detector", {"config-file-path": f"{HERE}/configs/detector.txt"})
    p.add("nvtracker", "tracker", {
        "tracker-width": 640, "tracker-height": 384,
        "ll-lib-file": f"{DS}/lib/libnvds_nvmultiobjecttracker.so",
        "ll-config-file": f"{DS}/samples/configs/deepstream-app/config_tracker_NvDCF_perf.yml"})
    p.add("nvinfer", "color", {"config-file-path": f"{HERE}/configs/color.txt"})
    p.add("nvdsanalytics", "analytics", {"config-file": analytics_config})
    p.add("nvdsosd", "osd")
    p.add("nvvideoconvert", "convert")
    p.add("capsfilter", "caps", {"caps": "video/x-raw(memory:NVMM),format=I420"})
    p.add("nvv4l2h264enc", "encoder", {"bitrate": 4000000, "iframeinterval": 30})
    p.add("h264parse", "parser", {"config-interval": -1})
    p.add("rtspclientsink", "sink", {"location": os.environ["RTSP_OUT"], "protocols": 4})
    p.link(("src", "mux"), ("", "sink_%u"))
    p.link("mux", "detector", "tracker", "color", "analytics", "osd",
           "convert", "caps", "encoder", "parser", "sink")
    return p


def main():
    a, b = parse_line(os.environ.get("LINE", "100,450,1180,450"))
    db = DbWriter(os.environ["DB_DSN"])
    db.start()
    pipeline = build(write_analytics_config(a, b))
    pipeline.attach("analytics", Probe("counter", VehicleCounter(LineCounter(a, b), db)))
    pipeline.start().wait()
    print("Pipeline stopped; exiting so Docker restarts it", file=sys.stderr)
    sys.exit(1)


if __name__ == "__main__":
    main()
