from outcomes import *
P.update(match='Q Z Q.\n',neutral='Q Z.\n')
def pair_dirs(phase,seed,effort,left,right):
 a,b=[Path('second')/f'{phase}-{seed}-{effort}-{k}' for k in (left,right)]
 return a,b,Path('duels')/f'{phase}-{seed}-{effort}-{left}-{right}'
def duel(args):
 a,b,path=pair_dirs(*args)
 if not raster(a).exists() or not raster(b).exists():return
 for rev in (0,1):pair_download((path,a,b,rev))
def compare_wide():
 pool(duel,[('wide',seed,'none',k,'blank') for seed in [1201,1297] for k in 'own best pro neg self line noise'.split()])
if __name__=='__main__':
 if sys.argv[1]=='budget':
  pool(run,jobs('budget',[1433,1523],'blank identity neutral','low',8192))
 elif sys.argv[1]=='wide':compare_wide()
