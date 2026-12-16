import time, statistics
import numpy as np
import sys
if "--offline" in sys.argv:
    from offline import prepare
    prepare()
from trackpy.linking.linking import link_iter as reference
from trackpy_rs import link_iter as rust

def canonical(seq):
    labels = {}
    result = []
    for frame, ids in seq:
        assert len(set(ids)) == len(ids)
        result.append((frame, [labels.setdefault(i,len(labels)) for i in ids]))
    return result

def movie(seed,dim,count,steps):
    rng = np.random.default_rng(seed)
    x = rng.uniform(-count**(1/dim)*2,count**(1/dim)*2,(count,dim))
    frames=[]
    for t in range(steps):
        x += rng.normal(0,.16,x.shape)
        frames.append(rng.permutation(x[rng.random(count)>.1]))
    return frames

def trial(frames,radius,mem,strategy,reps):
    def call(fun):
        return list(fun(frames,radius,memory=mem,link_strategy=strategy if fun is reference else "lsa"))
    expected=canonical(call(reference))
    actual=canonical(call(rust))
    assert expected==actual, (mem,strategy)
    if reps:
        times={reference:[],rust:[]}
        for i in range(reps):
            for fun in ((reference,rust) if i%2 else (rust,reference)):
                start=time.perf_counter()
                out=call(fun)
                times[fun].append(time.perf_counter()-start)
                assert canonical(out)==expected
        a,b=[statistics.median(times[fun]) for fun in (reference,rust)]
        print(strategy, sum(map(len,frames)),a,b,a/b,flush=True)

if __name__=="__main__":
    from trackpy.try_numba import NUMBA_AVAILABLE
    offline = "--offline" in sys.argv
    for dim in (2,3):
        for seed in range(50):
            trial(movie(seed,dim,40,20), (1.,.8,1.2)[:dim] if seed%2 else 1.,seed%3,"recursive" if offline else "lsa",0)
        print(f"{dim}D: 50 movies matched",flush=True)
        if offline: continue
        for strategy in (["lsa","hybrid"] if NUMBA_AVAILABLE else ["lsa"]):
            trial(movie(58,dim,1000,50),1.,2,strategy,7)

