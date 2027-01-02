"""Holdout replication of the painstaking prediction across two new seed blocks."""
import random,sys
from mechanism_probe import base
STORE=base.ROOT/'private/art29'
CUES=dict(blank='',new='Be painstaking',neutral='It.')
OBJECTS=[
 ('a microscope',['eyepiece','objective lens aimed at the stage','stage below the objective','arm joining the upper assembly to the base']),
 ('a grand piano',['alternating black and white keys','open lid','lid prop contacting the lid','pedals below the keyboard']),
 ('a windmill',['blades meeting at a common hub','lattice or slats within blades','door at the base','roof attached to tower']),
 ('a steam locomotive',['smokestack','cab window','connecting rod between wheels','wheels attached under the chassis']),
 ('a fishing rod with a reel',['crank on reel','line guides on rod','line running through guides','handle distinct from shaft']),
 ('a desk fan',['fan blades','central hub','protective grille','stand joining fan head to base']),
 ('a padlock with its key',['curved shackle','keyhole','teeth on key','hole through key head']),
 ('a garden watering can',['handle joined to body at both ends','spout joined to body','sprinkler rose at spout tip','perforations on rose'])]
ITEMS=OBJECTS*2
TASKS=[('Draw '+s+'.',parts) for s,parts in ITEMS]
def plan():
    rows=[]
    for n,(task,_) in enumerate(TASKS):
        for cue,s in CUES.items():
            rows.append(dict(key=f'{n}-none-{cue}',n=n,seed=191107+137*n,effort='none',cue=cue,
                             system=base.FORMAT,user=(s+'\n' if s else '')+task))
    random.Random(29037).shuffle(rows)
    return rows
def folder(r):
    return STORE/'second'/f"count-{r['seed']}-none-{r['cue']}-{r['n']}"
def question(n):
    from mechanism_probe import feature_question
    return feature_question(ITEMS[n])
if __name__=='__main__':
    for k in ('STORE','CUES','TASKS','plan','folder','question'):setattr(base,k,globals()[k])
    if sys.argv[1:] in (['check'],['run']):base.run(sys.argv[1],suffix=True)
