from io import BytesIO

def sizes(raw):
    import numpy as np
    from scipy.ndimage import label
    from PIL import Image
    r,g,b=np.asarray(Image.open(BytesIO(raw)).convert('RGB'),dtype='int16').transpose(2,0,1)
    m=np.minimum(r,b)
    mask=(m>=120)&(m-g>=60)&(np.abs(r-b)<=90)
    labels,_=label(mask,np.ones((3,3)))
    return sorted(np.bincount(labels.ravel())[1:].tolist(),reverse=True)
