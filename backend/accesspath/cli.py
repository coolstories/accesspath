"""Command-line interface.

  accesspath serve                      # API + UI + benchmark sites
  accesspath run <scenario> [--variant broken]
  accesspath bench [--repeat 3] [--split all|dev|heldout] [--out reports/benchmark]
  accesspath explore-bench [--split dev|heldout|all] [--repeat 1] [--cache]   # AI exploration benchmark
  accesspath list
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

from accesspath.config import ROOT_DIR, get_settings


def _print_report(report) -> None:  # type: ignore[no-untyped-def]
    print(f"\nRun {report.run_id}  task={report.task.id}  variant={report.variant}  mode={report.execution_mode}")
    print(f"  standard: {report.standard.status.value:13s} {report.standard.duration_s:6.2f}s  {report.standard.status_reason}")
    print(f"  keyboard: {report.keyboard.status.value:13s} {report.keyboard.duration_s:6.2f}s  {report.keyboard.status_reason}")
    print(f"  VERDICT : {report.verdict} — {report.verdict_reason}")
    for row in report.milestones:
        print(f"    [{row.index + 1}] {row.label[:60]:60s} std={row.standard:7s} kb={row.keyboard}")
    for f in report.findings:
        wc = ",".join(w.sc for w in f.wcag)
        print(f"  - {f.severity:8s} {f.confidence:6s} {'BLOCKING ' if f.blocking else ''}{f.title} [{wc}]")


async def _run(args: argparse.Namespace) -> int:
    from accesspath.bench.scenarios import load_scenarios
    from accesspath.bench.server import BenchServer
    from accesspath.browser.session import get_browser_manager
    from accesspath.orchestrator import run_differential

    settings = get_settings()
    server = BenchServer(settings.bench_host, settings.bench_port).start()
    try:
        sc = load_scenarios()[args.scenario]
        task = sc.task(args.variant)
        report = await run_differential(task, variant=args.variant, scenario_id=sc.id,
                                        screenshots=args.screenshots, axe=not args.no_axe)
        _print_report(report)
        if args.json:
            Path(args.json).write_text(report.model_dump_json(indent=2))
            print(f"  report written to {args.json}")
        if args.verbose:
            for trace in (report.standard, report.keyboard):
                print(f"\n  == {trace.mode.value} steps ==")
                for s in trace.steps:
                    print(f"    {s.index + 1}. {s.status} {s.failure_kind or ''} {s.message[:200]} notes={s.notes} presses={s.key_presses}")
                    for sw in s.sweeps:
                        print(f"        sweep {sw.direction} {sw.outcome} presses={sw.presses} body={sw.includes_body} stops={sw.stop_labels[:12]}")
                if trace.denials:
                    print(f"    denials: {[d.denied_reason for d in trace.denials]}")
                if trace.page_errors:
                    print(f"    page errors: {trace.page_errors}")
                print(f"    verification: {trace.verification}")
    finally:
        await get_browser_manager().close()
        server.stop()
    return 0


def _list() -> int:
    from accesspath.bench.scenarios import load_scenarios

    for sid, sc in load_scenarios().items():
        print(f"{sid:48s} {sc.workflow:24s} variants={','.join(sc.variants)}")
    return 0


def _serve(args: argparse.Namespace) -> int:
    import uvicorn

    from accesspath.api.app import create_app

    settings = get_settings()
    if settings.cloud:
        # Public deployment: no synthetic benchmark sites (a cloud browser could not reach them anyway); behind the
        # host's TLS proxy; long-lived live-view streams need no request timeout.
        uvicorn.run(create_app(start_bench=False), host=settings.api_host, port=settings.api_port, log_level="info",
                    proxy_headers=True, forwarded_allow_ips="*", timeout_keep_alive=30)
        return 0
    uvicorn.run(create_app(start_bench=True), host=settings.api_host, port=settings.api_port, log_level="info")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="accesspath", description="Differential accessibility testing")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_run = sub.add_parser("run", help="run one benchmark scenario")
    p_run.add_argument("scenario")
    p_run.add_argument("--variant", default="broken")
    p_run.add_argument("--screenshots", default="steps", choices=["steps", "failures", "none"])
    p_run.add_argument("--no-axe", action="store_true")
    p_run.add_argument("--json")
    p_run.add_argument("-v", "--verbose", action="store_true")

    sub.add_parser("list", help="list benchmark scenarios")
    sub.add_parser("serve", help="start API, UI and benchmark sites")

    p_bench = sub.add_parser("bench", help="run the benchmark and write reports")
    p_bench.add_argument("--repeat", type=int, default=3)
    p_bench.add_argument("--split", default="all", choices=["all", "dev", "heldout"])
    p_bench.add_argument("--only", nargs="*", help="restrict to these scenario ids")
    p_bench.add_argument("--concurrency", type=int, default=3)
    p_bench.add_argument("--out", default=str(ROOT_DIR / "reports" / "benchmark"))

    p_explore = sub.add_parser("explore-bench", help="run the AI exploration benchmark on the synthetic portals (paid LLM calls)")
    p_explore.add_argument("--split", default="all", help="all, or comma-separated splits from explore_truth.yaml (dev, dev2, dev3, heldout3)")
    p_explore.add_argument("--ablation", default="full", choices=["semantic", "events", "dynamic", "multimodal", "full-no-operator", "full-phase4", "full"])
    p_explore.add_argument("--truth", default=None, help="alternative truth file (independently authored held-out sets)")
    p_explore.add_argument("--repeat", type=int, default=1)
    p_explore.add_argument("--only", nargs="*", help="restrict to these portal ids")
    p_explore.add_argument("--cache", action="store_true", help="reuse cached LLM responses (default: fresh calls)")
    p_explore.add_argument("--out", default=str(ROOT_DIR / "reports" / "explore"))

    p_axe = sub.add_parser("axe-portals", help="axe-core baseline on the labelled exploration portal pages (no AI)")
    p_axe.add_argument("--split", default="all")
    p_axe.add_argument("--truth", default=None)
    p_axe.add_argument("--out", default=str(ROOT_DIR / "reports" / "explore"))

    p_live = sub.add_parser("live", help="explore real websites in live-site mode: nothing is ever submitted (paid LLM calls)")
    p_live.add_argument("--sites", required=True, help="YAML list of sites (name, start, prefix, why)")
    p_live.add_argument("--only", nargs="*", help="restrict to these site names")
    p_live.add_argument("--ceiling", type=float, default=0.75, help="AI spend ceiling per site (USD)")
    p_live.add_argument("--out", default=str(ROOT_DIR / "reports" / "live"))
    p_crawl = sub.add_parser("live-crawl", help="crawl one real website in live-site mode, no AI (loads, scope, guard)")
    p_crawl.add_argument("start")
    p_crawl.add_argument("--prefix", default=None)

    args = parser.parse_args(argv)
    if args.cmd == "live":
        from pathlib import Path

        from accesspath.bench.live_harness import run_live

        async def _live() -> None:
            await run_live(Path(args.sites), Path(args.out), args.only, args.ceiling)
            from accesspath.deadline import abandoned

            if abandoned():
                # A stalled site's work never finished stopping; the reports are written. asyncio.run's shutdown would
                # wait for that work forever, so the process ends here.
                import os
                import sys

                print(f"{abandoned()} stalled task(s) left behind; exiting", flush=True)
                sys.stdout.flush()
                os._exit(0)

        asyncio.run(_live())
        return 0
    if args.cmd == "live-crawl":
        import json as _json

        from accesspath.bench.live_harness import crawl_only

        print(_json.dumps(asyncio.run(crawl_only(args.start, args.prefix)), indent=1, default=str))
        return 0
    if args.cmd == "run":
        return asyncio.run(_run(args))
    if args.cmd == "list":
        return _list()
    if args.cmd == "serve":
        return _serve(args)
    if args.cmd == "bench":
        from accesspath.bench.harness import main as bench_main

        return asyncio.run(bench_main(args))
    if args.cmd == "axe-portals":
        from accesspath.bench.axe_portals import main as axe_main

        return asyncio.run(axe_main(args))
    if args.cmd == "explore-bench":
        from accesspath.bench.explore_harness import main as explore_main

        return asyncio.run(explore_main(args))
    return 1


if __name__ == "__main__":
    sys.exit(main())
