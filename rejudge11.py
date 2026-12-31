"""Re-evaluate the complete frozen set after the engine changed. Never regenerate."""
import os
from art_confirm import *

def check():
    props=requests.get(HOST+'/props',timeout=30).json()
    assert props['build_info']=='basalt 0.12.0' and props['total_slots']==4
    assert 'Swift-Qwen4-35B-A3B-NVFP4' in props['model_path'] and 'qwen4' in props['chat_template']
    assert requests.get(HOST+'/v1/models',timeout=30).json()['data'][0]['id']=='default'

if __name__=='__main__':
    import art_screen
    art_screen.backend=check
    prepare(Path('art11'),keys,[0,4,4,4])
    assert len(list(Path('second').glob('*/image.png')))==52
    old=Path('legacy011')
    if not old.exists():
        assert len(list(Path('duels').glob('*/*.json')))==78
        Path('duels').rename(old)
    slots=requests.get(HOST+'/slots',timeout=30).json()
    with ThreadPoolExecutor(max(1,sum(not s['is_processing'] for s in slots))) as ex:
        list(ex.map(score,comparisons))
    check()
