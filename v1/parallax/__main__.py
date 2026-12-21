import argparse
from pathlib import Path
from .io import PILOT, verify, environment, space


def main():
    cli = argparse.ArgumentParser(prog="python -m parallax")
    sub = cli.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("doctor")
    d.add_argument("--pilot",type=Path,default=PILOT)
    r = sub.add_parser("replay")
    r.add_argument("--panel",choices=("stress","twins"),required=True)
    r.add_argument("--case",type=int,required=True)
    r.add_argument("--both",action="store_true")
    run=sub.add_parser("run")
    run.add_argument("--profile",choices=("smoke","profile","development","confirm","replication"),required=True)
    run.add_argument("--workers",type=int,choices=range(1,5),default=1)
    run.add_argument("--groups",type=int)
    run.add_argument("--through",choices=("local","factorial","rules","external"),default="rules")
    run.add_argument("--resume",action="store_true")
    run.add_argument("--frozen",action="store_true")
    mech=sub.add_parser("mechanism")
    mech.add_argument("--workers",type=int,choices=range(1,5),default=1)
    analysis=sub.add_parser("analyse")
    analysis.add_argument("--profile",choices=("development",),required=True)
    sub.add_parser("headroom")
    sub.add_parser("power")
    export=sub.add_parser("export")
    export.add_argument("--format",choices=("c99",),required=True)
    export.add_argument("--from-measurements",action="store_true")
    sub.add_parser("freeze").add_argument("--config",type=Path,required=True)
    sub.add_parser("audit").add_argument("--profile",choices=("smoke","profile","development","confirm","replication"),required=True)
    sub.add_parser("report").add_argument("--profile",choices=("confirm","replication"),required=True)
    sub.add_parser("train").add_argument("--workers",type=int,choices=range(1,5),default=1)
    profiles=("development","confirm","replication")
    sub.add_parser("studio").add_argument("--profile",choices=profiles,default="confirm")
    trace=sub.add_parser("trace")
    trace.add_argument("--profile",choices=profiles,default="confirm")
    trace.add_argument("--group",type=int,required=True)
    trace.add_argument("--regime",required=True)
    trace.add_argument("--method",default="benefit")
    for label in ("reverse","messages"):
        sub.add_parser(label).add_argument("--workers",type=int,choices=range(1,4),default=2)
    sub.add_parser("exchange")
    parity=sub.add_parser("parity")
    parity.add_argument("--profile",choices=profiles,required=True)
    parity.add_argument("--workers",type=int,choices=range(1,4),default=2)
    args = cli.parse_args()
    if args.cmd=="doctor":
        info=verify(args.pilot)
        info.pop("checksums")
        print(info, environment(), space(True), sep="\n")
    elif args.cmd=="replay":
        from .legacy import replay
        replay(args.panel, args.case, args.both)
    elif args.cmd=="run" and args.profile in ("confirm","replication"):
        if not args.frozen or args.groups is not None:
            cli.error("use --frozen with the committed sample size")
        from .protocol import run_locked
        run_locked(args.profile,args.workers,args.resume)
    elif args.cmd=="freeze":
        from .protocol import freeze
        freeze(args.config)
    elif args.cmd=="audit":
        if args.profile in ("confirm","replication"):
            from .protocol import audit_locked
            audit_locked(args.profile)
        else:
            from .audit import independent
            print(independent(args.profile)["episodes"],"episodes checked")
    elif args.cmd=="report":
        from .scoring import score
        score(args.profile)
    elif args.cmd=="run":
        from .campaign import develop
        develop(args.profile,args.groups,args.workers,args.through)
    elif args.cmd=="mechanism":
        from .suite import mechanism
        mechanism(args.workers)
    elif args.cmd=="analyse":
        from .development import analyse
        analyse()
    elif args.cmd in ("headroom","train"):
        from .training import headroom,train
        headroom() if args.cmd=="headroom" else train(args.workers)
    elif args.cmd=="power":
        from .power import power
        power()
    elif args.cmd=="export":
        from .exporter import export as export_c
        export_c(not args.from_measurements)
    elif args.cmd=="studio":
        from .studio import build
        build(args.profile)
    elif args.cmd=="trace":
        from .traces import replay as trace_case
        trace_case(args.profile,args.group,args.regime,args.method)
    elif args.cmd=="reverse":
        from .reverse import run as run_reverse
        run_reverse(args.workers)
    elif args.cmd=="messages":
        from .messages import run as run_messages
        run_messages(args.workers)
    elif args.cmd=="exchange":
        from .exchange import run as run_exchange
        run_exchange()
    elif args.cmd=="parity":
        from .native_sweep import sweep
        sweep(args.profile,args.workers)


if __name__=="__main__":
    main()
