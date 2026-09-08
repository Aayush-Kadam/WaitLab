import matplotlib.pyplot as plt
import numpy as np


def save_benchmark_figure(model,path):
    x=np.linspace(0,1,501); fig,ax=plt.subplots(1,2,figsize=(10,4))
    ax[0].plot(x,model.best_response(x),label="Best response"); ax[0].plot(x,x,"k--",label="45-degree line"); ax[0].set(xlabel="Waiting share x",ylabel="BR(x)"); ax[0].legend()
    ax[1].plot(x,model.adjustment(x)); ax[1].axhline(0,color="k",lw=.8); ax[1].set(xlabel="Waiting share x",ylabel="dx/dt")
    fig.suptitle("Computational illustration - closed-form benchmark"); fig.tight_layout(); fig.savefig(path,dpi=200); plt.close(fig)


def save_heatmap(J,path,title):
    fig,ax=plt.subplots(figsize=(6,5)); im=ax.imshow(J,cmap="coolwarm",aspect="auto"); fig.colorbar(im,ax=ax); ax.set(xlabel="retained type j",ylabel="responding type i",title=title+" (synthetic)"); fig.tight_layout(); fig.savefig(path,dpi=200); plt.close(fig)

