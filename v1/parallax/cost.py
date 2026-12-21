"""Observed work and transparent projections. Never infer power from time."""
from .io import RUNS, REPORTS, read, dump, space
from .jobs import verified


def profile():
    here=RUNS/"profile"
    sender=read(here/"sender"/"complete.json")
    screen=read(here/"screen"/"complete.json")
    calls=steps=probes=hits=0
    for r in verified(here/"screen"):
        calls+=r["calls"]
        steps+=r["steps"]
        probes+=r["probes"]
        hits+=r["hits"]
    seconds=sender["last_wall_s"]+screen["last_wall_s"]
    average=screen["last_wall_s"]/screen["count"]
    bytes_per=screen["bytes"]/screen["count"]
    # 2048 ordinary sources serve three primary and one stale challenge.
    # 512 of them also serve five model-mismatch diagnostics.
    plan={"ordinary":2048,"row":256,"column":512,"repeats":4,"healthy":2048}
    n=2048*2+768*4
    cases=2048*4+512*5+2048+768*4
    projected=cases*12
    result=dict(groups=128,episodes=screen["count"],workers=1,
        wall_s=seconds,worker_cpu_s=sender["cpu_s"]+screen["cpu_s"],calls=calls,steps=steps,
        probes=probes,collisions=hits,compressed_bytes=screen["bytes"]+sender["bytes"],
        projection=dict(plan=plan,methods=12,groups=n,episodes=projected,
            seconds_single_worker=round(average*projected+n*sender["last_wall_s"]/128),
            compressed_rows_bytes=round(projected*bytes_per),allowance_bytes=100_000_000,
            caveat="Timing model scales observed episodes, excludes bootstrap, audit, native work, and packaging."),
        storage=space(True))
    dump(REPORTS/"cost.json",result)
    print(result)


if __name__=="__main__":
    profile()
