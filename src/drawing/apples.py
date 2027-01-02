"""Post-hoc round 19 sensitivity: connected red patches across multiple area cutoffs."""
from language_scores import counts
from color_probe import ROOT
import io,json,zipfile
import numpy as np
from PIL import Image
from scipy.ndimage import label

with zipfile.ZipFile(ROOT/'galleries/language.zip') as z:
    for row in json.loads(z.read('rows.json')):
        if row['n']!=4:continue
        r,g,b=np.asarray(Image.open(io.BytesIO(z.read(row['image']))).convert('RGB'),dtype='int16').transpose(2,0,1)
        mask=(r>120)&(r-g>55)&(r-b>55)
        labels,_=label(mask,np.ones((3,3)))
        sizes=np.bincount(labels.ravel())[1:]
        print(row['key'],counts(row),[int((sizes>=t).sum()) for t in (50,100,200)], sorted(sizes.tolist(),reverse=True)[:10])
