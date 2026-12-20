"""Transport-only fixture. No scientific predictions are made."""
import sys
import numpy as np
from mpi4py import MPI
from backend import mpi

def fixture(item):
    index,_=item
    return index,np.full((16,224,224,3),index,np.uint8)
mpi.prepare=fixture
if MPI.COMM_WORLD.rank:mpi.serve()
else:
    activity=[]
    out=list(mpi.distributed(["fixture"]*5,sys.argv[1],activity))
    assert sorted(i for i,_ in out)==list(range(5))
    assert all(int(image[-1,-1,-1,-1])==i for i,image in out)
    assert len(activity)==5
