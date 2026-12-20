"""Render the architecture figure used in the submitted report."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

def render():
    fig,ax=plt.subplots(figsize=(10,5.5))
    ax.set(xlim=(0,10),ylim=(0,6));ax.axis("off")
    nodes={
        "ui":(1.6,5.2,"React workstation"),"api":(5,5.2,"FastAPI job manager"),
        "db":(8.4,5.2,"SQLite history"),"input":(1.6,3.5,"Uploads / DF26"),
        "mode":(5,3.5,"Execution configuration"),"frame":(5,1.9,"Decode 16 samples\nAlign and resize faces"),
        "model":(8.4,1.9,"GenD CPU / CUDA\nFrame and video scores"),"report":(8.4,3.5,"Evaluation and export")}
    for a,b in [('ui','api'),('api','db'),('api','mode'),('input','frame'),('mode','frame'),('frame','model'),('model','report'),('report','db')]:
        x,y,_=nodes[a];u,v,_=nodes[b]
        ax.annotate("",(u,v),(x,y),arrowprops=dict(arrowstyle="-|>",color="#517567",lw=1.4,shrinkA=30,shrinkB=31),zorder=1)
    for x,y,label in nodes.values():
        ax.add_patch(FancyBboxPatch((x-1.4,y-.41),2.8,.82,boxstyle="round,pad=.03,rounding_size=.1",facecolor="#e9f3ed",edgecolor="#68917f",zorder=2))
        ax.text(x,y,label,ha="center",va="center",fontsize=10,zorder=3)
    ax.text(5,.55,"Sequential, process pool and MPI share the same input preparation and GenD scoring protocol.",ha="center",fontsize=10)
    fig.savefig(Path(__file__).resolve().parents[1]/"docs/architecture.png",bbox_inches="tight",dpi=170);plt.close(fig)
if __name__=="__main__":render()
