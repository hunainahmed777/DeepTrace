"""Rank zero owns GenD. Each satellite holds at most one decoded video in flight."""
from time import perf_counter
from collections import deque
from mpi4py import MPI
from .pipeline import prepare

def serve():
    comm = MPI.COMM_WORLD
    while True:
        item = comm.recv(source=0,tag=1)
        if item is None: break
        start = perf_counter()
        result = prepare(item)
        comm.send((result,perf_counter()-start),dest=0,tag=2)

def distributed(paths, mode, activity):
    comm = MPI.COMM_WORLD
    workers = comm.size - 1
    if workers < 1: raise ValueError("Start MPI with at least two ranks")
    jobs = list(enumerate(paths))
    common = deque(jobs)
    queues = {r:deque(jobs[r-1::workers]) if mode=="MPI Static" else common
              for r in range(1,comm.size)}
    active = set()
    def assign(r):
        task = queues[r].popleft() if queues[r] else None
        comm.send(task,dest=r,tag=1)
        if task is not None: active.add(r)
    for rank in queues: assign(rank)
    while active:
        status = MPI.Status()
        comm.Probe(source=MPI.ANY_SOURCE,tag=2,status=status)
        rank = status.Get_source()
        start = perf_counter()
        result, busy = comm.recv(source=rank,tag=2,buf=status.Get_count(MPI.BYTE))
        transfer = perf_counter()-start
        active.remove(rank)
        assign(rank)
        activity.append(dict(worker=rank,index=result[0],busy=busy,receive_seconds=transfer))
        yield result
