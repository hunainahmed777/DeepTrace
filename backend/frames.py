"""Sixteen presentation-time samples. OpenCV decoding remains local to each worker."""
from functools import lru_cache
from pathlib import Path
from time import perf_counter
import cv2
import numpy as np
from PIL import Image
from .settings import MODEL

cv2.setNumThreads(1)

@lru_cache(maxsize=1)
def detector():
    import importlib.util
    source = MODEL.parent / "retinaface.py"
    if not source.is_file() or not (MODEL.parent / "face.onnx").is_file():
        raise ValueError("Face detector unavailable. Run scripts/model_setup.sh")
    spec = importlib.util.spec_from_file_location("gend_face", source)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    engine = module.RetinaFace(str(MODEL.parent / "face.onnx"))
    engine.prepare(ctx_id=-1, input_size=(640, 640), nms_thresh=.4, det_thresh=.1)
    return engine

def preprocess(frame):
    boxes, landmarks = detector().detect(frame)
    if not len(boxes):
        raise ValueError("A sampled frame has no detectable face")
    points = landmarks[boxes[:, 4].argmax()].astype(np.float32)
    template = np.float32([[.34,.46],[.66,.46],[.5,.64],[.37,.82],[.63,.82]])
    def distances(p):
        return np.linalg.norm(p[:,None] - p[None,:], axis=-1)[np.triu_indices(5,1)]
    size = int(round(np.mean(distances(points) / distances(template)) * 1.3))
    if not 1 < size <= 8192: raise ValueError("Invalid face alignment")
    target = (template + .15) * size / 1.3
    matrix, _ = cv2.estimateAffinePartial2D(points, target, method=cv2.LMEDS)
    if matrix is None: raise ValueError("Could not align a sampled face")
    face = cv2.warpAffine(frame, matrix, (size,size))
    rgb = cv2.cvtColor(face, cv2.COLOR_BGR2RGB)
    return np.asarray(Image.fromarray(rgb).resize((224,224), Image.Resampling.BICUBIC))

def inspect_video(path):
    cap = cv2.VideoCapture(str(path))
    try:
        n, fps = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)), cap.get(cv2.CAP_PROP_FPS)
        if not cap.isOpened() or n < 1 or not np.isfinite(fps) or fps <= 0:
            raise ValueError("Unsupported or corrupt video")
        return n, fps
    finally: cap.release()

def sample(path, transform=True):
    n, fps = inspect_video(path)
    indices = np.rint(np.linspace(0, n - 1, 16)).astype(int)
    cap = cv2.VideoCapture(str(path))
    images, times = [], []
    extract = prep = 0.
    last = -1
    try:
        for index in indices:
            if index != last:
                start = perf_counter()
                if index != last + 1 and not cap.set(cv2.CAP_PROP_POS_FRAMES, int(index)):
                    raise ValueError("Video is not seekable")
                ok, frame = cap.read()
                if not ok: raise ValueError("Cannot decode a sampled frame")
                timestamp = cap.get(cv2.CAP_PROP_POS_MSEC) / 1000
                extract += perf_counter() - start
                start = perf_counter()
                img = preprocess(frame) if transform else np.empty(0, np.uint8)
                prep += perf_counter() - start
                last = index
            images.append(img)
            times.append(timestamp)
    finally: cap.release()
    return dict(images=np.stack(images), timestamps=times, indices=indices.tolist(),
                duration=n/fps, extraction=extract, preprocessing=prep)
