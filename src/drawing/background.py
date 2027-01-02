"""Post-hoc sensitivity for color masks. Never replaces the primary outcome."""
from color_probe import ROOT,classify
import zipfile,io,json
from PIL import Image
import numpy as np

def trimmed(raw,fraction):
    r,g,b=np.asarray(Image.open(io.BytesIO(raw)).convert('RGB'),dtype='int16').transpose(2,0,1)
    def center(mask):
        mask[mask.mean(axis=1)>fraction,:]=False
        y=np.nonzero(mask)[0]
        return float(np.median(y)*100/len(mask)) if len(y)>=mask.size*.0015 else -1
    return center((r>120)&(r-g>=55)&(r-b>=55)),center((b>120)&(b-g>=40)&(b-r>=55))

if __name__=='__main__':
    with zipfile.ZipFile(ROOT/'galleries/space.zip') as z:
        rows=json.loads(z.read('rows.json'))
        for f in (1,.85,.75,.65,.55):
            changed=[];miss=[];agree=0
            for r in rows:
                pred=classify(*trimmed(z.read(r.get('blind',r['image'])),f))
                if pred!=classify(*r['pixels']):changed.append(r['id'])
                if pred!=r['gold']:miss.append(r['id'])
                agree+=all(classify(*j['coords'])==pred for j in r['ratings'])
            print(f,'changed',changed,'miss',miss,'agreed',agree)
