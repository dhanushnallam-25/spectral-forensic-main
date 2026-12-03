import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Wedge
plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "DejaVu Serif"], "figure.dpi": 200})
SP="C:/Users/DHANUSH/AppData/Local/Temp/claude/cfa1960a69528119/f56de2f7-5fde-4fbd-9162-fe9b3dba58fb/scratchpad/fig/"
rows=["Differencing, thresholds","SAM, spectral divergence","CVA, polar CVA","Hierarchical, binary vectors","Wavelet, morphology","Markov random fields","Deep networks","Spectral Forensics"]
cols=["Spectral\nevidence","Multi-scale","Spatial\ncontext","Noise as\nhypothesis","Pixel-level\nexplanation","No labels\nneeded","Cause\nattribution"]
M=[[1,0,0,0,0,2,0],[2,0,0,0,1,2,0],[2,0,0,0,1,2,1],[2,0,0,0,1,2,1],[0,2,1,1,0,2,0],[0,0,2,1,0,2,0],[2,1,2,1,0,0,0],[2,2,2,2,2,2,1]]
fig,ax=plt.subplots(figsize=(7.0,3.6)); ax.set_xlim(-0.8,(len(cols)-1)*1.7+0.8); ax.set_ylim(len(rows)-0.5,-0.5); ax.set_aspect("equal"); ax.axis("off")
INK="#1F3A5F"
for i,r in enumerate(rows):
    if i==len(rows)-1: ax.add_patch(plt.Rectangle((-4.6,i-0.5),(len(cols)-1)*1.7+5.3,1,fc="#FFF4DD",ec="none",zorder=0))
    ax.text(-0.9,i,r,ha="right",va="center",fontsize=8.5,fontweight="bold" if i==len(rows)-1 else "normal")
    for j,v in enumerate(M[i]):
        ax.add_patch(Circle((j*1.7,i),0.28,fc="white",ec=INK,lw=1))
        if v==2: ax.add_patch(Circle((j*1.7,i),0.28,fc=INK,ec=INK))
        if v==1: ax.add_patch(Wedge((j*1.7,i),0.28,90,270,fc=INK,ec=INK))
for j,c in enumerate(cols): ax.text(j*1.7,-0.75,c,ha="center",va="bottom",fontsize=8)
fig.savefig(SP+"f_gapmap.png",bbox_inches="tight",facecolor="white")
