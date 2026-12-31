from PIL import Image,ImageDraw
from pathlib import Path
from random import Random
def sample():
 ds=sorted(d for d in Path("runs").iterdir() if (d/'image.png').exists() and '<text' not in (d/'original.svg').read_text())
 Random(6677).shuffle(ds)
 return ds
if __name__=='__main__':
 for start in [0,12]:
  sheet=Image.new('RGB',(1080,1500),'white')
  for i,d in enumerate(sample()[start:start+12]):
   x,y=i%3*360,i//3*375
   sheet.paste(Image.open(d/'image.png').resize((360,360)),(x,y))
   ImageDraw.Draw(sheet).text((x+8,y+357),str(start+i),fill='black')
  sheet.save('/tmp/pelican-anchors-'+str(start)+'.png')
