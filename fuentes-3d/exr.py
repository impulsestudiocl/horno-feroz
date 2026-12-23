import sys,OpenEXR,numpy as np;from PIL import Image
def layers(p):
    d={}
    with OpenEXR.File(p) as f:
        for part in f.parts:
            for k,c in part.channels.items(): d[(part.header.get('name',''),k)]=c.pixels
    return d
if __name__=='__main__':
    d=layers(sys.argv[1])
    for k,v in d.items(): print(k,v.shape,v.dtype,float(np.nanmean(v[...,:3] if v.ndim==3 else v)))
