from collections import deque
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from time import perf_counter
import os
import numpy as np
from .frames import sample
from .model import score
from .settings import MODES

def prepare(item):
    i, path = item
    try:
        return i, sample(path)
    except (ValueError, OSError) as exc:
        return i, {"error": str(exc)}

def stream_cpu(paths, workers):
    if not workers:
        yield from map(prepare, enumerate(paths))
        return
    # At most one pending video per process. The model is owned by the consumer.
    with ProcessPoolExecutor(workers, mp_context=get_context("spawn")) as pool:
        items = iter(enumerate(paths))
        queue = deque(pool.submit(prepare, item) for _,item in zip(range(workers),items))
        while queue:
            yield queue.popleft().result()
            item = next(items, None)
            if item is not None: queue.append(pool.submit(prepare, item))

def consume(stream, paths, batch, device, progress):
    import torch
    from .model import load
    load(device)
    rows, pending = {}, []
    done = 0
    def flush():
        nonlocal done
        if not pending: return
        pixels = np.stack([p[1] for p in pending])
        if device == "cuda": torch.cuda.synchronize()
        start = perf_counter()
        try:
            scores = score(pixels, device)
        except torch.cuda.OutOfMemoryError as exc:
            torch.cuda.empty_cache()
            raise ValueError("GPU memory exhausted. Reduce batch size or select Sequential for CPU.") from exc
        if device == "cuda": torch.cuda.synchronize()
        duration = perf_counter() - start
        for (i,_), s in zip(pending,scores):
            rows[i]["scores"].append(s)
            rows[i]["inference"] += duration / len(scores)
        done += len(scores)
        pending.clear()
        progress("Scoring sampled faces", done, 16 * len(paths))
    for i, data in stream:
        pixels = data.pop("images", None)
        rows[i] = dict(data, index=i, scores=[], inference=0.)
        if pixels is None: continue
        for image in pixels:
            pending.append((i,image))
            if len(pending) == batch: flush()
    flush()
    for row in rows.values():
        if row["scores"]:
            row["score"] = float(np.mean(row["scores"]))
            row["runtime"] = row["extraction"] + row["preprocessing"] + row["inference"]
    return [rows[i] for i in sorted(rows)]

def execute(paths, mode, workers=1, batch=1, progress=lambda *args: None):
    import torch
    from .model import load
    if mode not in MODES or not paths: raise ValueError("Choose a mode and at least one video")
    if workers not in [1,2,4,6,12] or batch not in [1,8,16,32]: raise ValueError("Unsupported configuration")
    device = "cuda" if mode == "CUDA GPU" else "cpu"
    if device == "cuda" and not torch.cuda.is_available(): raise ValueError("CUDA is unavailable")
    torch.set_num_threads(int(os.environ.get("DEEPTRACE_THREADS","3")))
    if device == "cuda": torch.cuda.reset_peak_memory_stats()
    progress("Loading GenD",0,16*len(paths))
    load(device)
    activity = []
    if mode.startswith("MPI"):
        from .mpi import distributed
        stream = distributed(paths, mode, activity)
    else:
        stream = stream_cpu(paths, workers if mode == "Multiprocessing" else 0)
    start = perf_counter()
    rows = consume(stream,paths,batch if device == "cuda" else 1,device,progress)
    return dict(mode=mode,workers=workers if mode.startswith("MPI") or mode=="Multiprocessing" else 1,
                batch=batch if device=="cuda" else 1, ranks=workers+1 if mode.startswith("MPI") else None,
                seconds=perf_counter()-start,rows=rows,activity=activity,
                gpu_bytes=torch.cuda.max_memory_allocated() if device=="cuda" else None)
