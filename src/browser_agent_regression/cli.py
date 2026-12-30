from __future__ import annotations

import argparse
import asyncio
import getpass
import json
import math
import os
import platform
import signal
import sys
from collections.abc import Callable, Coroutine
from importlib.metadata import version
from pathlib import Path
from threading import Event
from typing import Any, cast

from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import sync_playwright

from browser_agent_regression import __version__
from browser_agent_regression.runner import (
    REAL_AGENT_MODELS,
    TASK_FIXTURES,
    TASKS,
    VARIANTS,
    Attempt,
    Driver,
    TaskId,
    Variant,
    build_report,
    run_attempt,
    validate_report,
)
from browser_agent_regression.server import FixtureServer


def _variants(values: list[str] | None) -> list[Variant]:
    return cast(list[Variant], list(dict.fromkeys(values or VARIANTS)))


def _tasks(values: list[str] | None) -> list[TaskId]:
    return cast(list[TaskId], list(dict.fromkeys(values or TASKS)))


def _write_report(report: dict[str, object], output: Path | None) -> None:
    rendered = json.dumps(report, indent=2, ensure_ascii=False) + "\n"
    if output is None:
        print(rendered, end="")
        return
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(rendered, encoding="utf-8", newline="\n")
    print(f"Wrote {output}")


def _temporary_path(output: Path) -> Path:
    return output.with_name(f".{output.name}.tmp")


def _same_destination(first: Path, second: Path) -> bool:
    """Whether two output paths can reach the same file, existing or not.

    Covers relative spellings, symbolic and hard links, and one directory reached by
    two paths. Names that differ only in letter case are treated as the same file on
    every platform, because Windows and macOS usually store them as one.
    """

    def same_entry(left: str, right: str) -> bool:
        try:
            return os.path.samefile(left, right)
        except OSError:
            return False

    left, right = os.path.realpath(first), os.path.realpath(second)
    if left.casefold() == right.casefold() or same_entry(left, right):
        return True
    (left_parent, left_name), (right_parent, right_name) = os.path.split(left), os.path.split(right)
    return left_name.casefold() == right_name.casefold() and same_entry(left_parent, right_parent)


def _require_separate_outputs(report: Path, trace: Path) -> None:
    """Refuse a trace path whose write, or temporary file, would replace the report."""

    if (
        _same_destination(report, trace)
        or _same_destination(report, _temporary_path(trace))
        or _same_destination(_temporary_path(report), trace)
    ):
        raise ValueError(
            "--output and --trace-output must name different files: "
            f"{report} and {trace} would overwrite each other"
        )


def _save_json(document: dict[str, object], output: Path) -> None:
    """Replace the file in one step, so an interrupted write keeps the previous snapshot."""

    rendered = json.dumps(document, indent=2, ensure_ascii=False) + "\n"
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = _temporary_path(output)
    temporary.write_text(rendered, encoding="utf-8", newline="\n")
    temporary.replace(output)


def _run_matrix(
    *,
    drivers: list[Driver],
    tasks: list[TaskId],
    variants: list[Variant],
    runs: int,
    headed: bool,
) -> tuple[list[Attempt], str]:
    attempts: list[Attempt] = []
    with FixtureServer() as server, sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=not headed)
        browser_version = browser.version
        try:
            for driver in drivers:
                for task_id in tasks:
                    for variant in variants:
                        for _ in range(runs):
                            attempts.append(
                                run_attempt(
                                    browser,
                                    server,
                                    task_id=task_id,
                                    driver=driver,
                                    variant=variant,
                                )
                            )
        finally:
            browser.close()
    return attempts, browser_version


def _oracle(args: argparse.Namespace) -> int:
    tasks = _tasks(args.task)
    variants = _variants(args.variant)
    attempts, browser_version = _run_matrix(
        drivers=["reference"],
        tasks=tasks,
        variants=variants,
        runs=args.runs,
        headed=args.headed,
    )
    report = build_report(
        attempts,
        command="oracle",
        runs=args.runs,
        tasks=tasks,
        variants=variants,
        browser_version=browser_version,
    )
    _write_report(report, args.output)
    return 0 if all(attempt.passed for attempt in attempts) else 1


def _calibrate(args: argparse.Namespace) -> int:
    tasks = _tasks(args.task)
    variants = _variants(args.variant or ["clean", "popup-overlay"])
    attempts, browser_version = _run_matrix(
        drivers=["reference", "popup-blind"],
        tasks=tasks,
        variants=variants,
        runs=args.runs,
        headed=args.headed,
    )
    report = build_report(
        attempts,
        command="calibrate",
        runs=args.runs,
        tasks=tasks,
        variants=variants,
        browser_version=browser_version,
    )
    _write_report(report, args.output)

    clean_parity, target_regressions = _calibration_status(report, tasks)
    return 0 if target_regressions and clean_parity else 1


def _calibration_status(
    report: dict[str, Any], tasks: list[TaskId]
) -> tuple[bool, list[dict[str, Any]]]:
    """Return whether clean behavior matches and meaningful regressions were detected."""

    summaries = {
        (summary["task_id"], summary["driver"], summary["variant"]): summary
        for summary in report["summaries"]
    }
    clean_parity = all(
        summaries[(task_id, "reference", "clean")]["success_rate"]
        == summaries[(task_id, "popup-blind", "clean")]["success_rate"]
        for task_id in tasks
    )
    target_regressions = [
        regression
        for regression in report["regressions"]
        if regression["variant"] == "popup-overlay"
        and regression["baseline_success_rate"] == 1.0
        and regression["delta"] <= -0.30
        and regression["failure_checkpoint_agreement"] >= 0.80
    ]
    return clean_parity, target_regressions


def _demo(args: argparse.Namespace) -> int:
    tasks = _tasks(args.task)
    variants: list[Variant] = ["clean", "popup-overlay"]
    print("Running the local controlled-regression demo with built-in drivers.")
    attempts, browser_version = _run_matrix(
        drivers=["reference", "popup-blind"],
        tasks=tasks,
        variants=variants,
        runs=args.runs,
        headed=args.headed,
    )
    report = build_report(
        attempts,
        command="demo",
        runs=args.runs,
        tasks=tasks,
        variants=variants,
        browser_version=browser_version,
    )
    _write_report(report, args.output)

    clean_parity, regressions = _calibration_status(report, tasks)
    regressions_by_task = {regression["task_id"]: regression for regression in regressions}
    for task_id in tasks:
        regression = regressions_by_task.get(task_id)
        if regression is None:
            print(f"MISS {task_id}: expected popup-overlay regression was not detected.")
            continue
        print(
            f"PASS {task_id}: clean parity preserved; popup-overlay regression localized to "
            f"{regression['failed_checkpoint']}."
        )

    passed = clean_parity and set(regressions_by_task) == set(tasks)
    print(
        f"Demo result: {'PASS' if passed else 'FAIL'}; "
        f"{len(regressions_by_task)}/{len(tasks)} "
        "controlled regressions detected."
    )
    print("Scope: synthetic harness calibration with controlled drivers and fixtures.")
    return 0 if passed else 1


def _resolve_deepseek_api_key() -> str:
    return _resolve_api_key(
        "DEEPSEEK_API_KEY", "DeepSeek", "https://platform.deepseek.com/api_keys"
    )


def _resolve_api_key(variable: str, provider: str, keys_url: str) -> str:
    api_key = os.environ.get(variable, "").strip()
    if api_key:
        return api_key
    if not sys.stdin.isatty():
        raise RuntimeError(
            f"{variable} is missing and hidden input is unavailable. "
            "Set it in the current process or CI secret store."
        )

    print(f"No {variable} was found.")
    print(f"Create or copy a key at {keys_url}")
    if os.name == "nt":
        api_key = _masked_windows_input(
            f"{provider} API key (masked with *; not stored): "
        ).strip()
    else:
        api_key = getpass.getpass(f"{provider} API key (hidden; not stored): ").strip()
    if not api_key:
        raise RuntimeError(f"A {provider} API key is required for this command.")
    return api_key


def _masked_windows_input(
    prompt: str,
    *,
    read_character: Callable[[], str] | None = None,
) -> str:
    if read_character is None:
        import msvcrt

        read_character = msvcrt.getwch

    print(prompt, end="", flush=True)
    characters: list[str] = []
    while True:
        character = read_character()
        if character in {"\r", "\n"}:
            print()
            return "".join(characters)
        if character == "\x03":
            raise KeyboardInterrupt
        if character == "\b":
            if characters:
                characters.pop()
                print("\b \b", end="", flush=True)
            continue
        if character in {"\x00", "\xe0"}:
            read_character()
            continue
        if character.isprintable():
            characters.append(character)
            print("*", end="", flush=True)


def _deepseek(args: argparse.Namespace) -> int:
    try:
        api_key = _resolve_deepseek_api_key()
        from browser_agent_regression.browser_use_deepseek import (
            deepseek_run_identity,
            run_deepseek_matrix,
        )

        tasks = _tasks(args.task)
        variants = _variants(args.variant or ["clean"])
        attempt_count = len(tasks) * len(variants) * args.runs
        print(
            f"Running Browser Use + {args.model}: {attempt_count} agent "
            f"attempt{'s' if attempt_count != 1 else ''}. "
            "Each attempt may make multiple paid API requests."
        )
        attempts = asyncio.run(
            run_deepseek_matrix(
                api_key=api_key,
                model=args.model,
                tasks=tasks,
                variants=variants,
                runs=args.runs,
                headed=args.headed,
                max_steps=args.max_steps,
            )
        )
    except RuntimeError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    report = build_report(
        attempts,
        command="deepseek",
        runs=args.runs,
        tasks=tasks,
        variants=variants,
        evidence_kind="real-agent",
        run_identity=deepseek_run_identity(
            model=args.model,
            max_steps=args.max_steps,
            headed=args.headed,
        ),
    )
    _write_report(report, args.output)
    passed = sum(attempt.passed for attempt in attempts)
    print(f"Real-agent result: {passed}/{len(attempts)} attempts passed independent checks.")
    for attempt in attempts:
        if not attempt.passed:
            print(
                f"FAILED {attempt.task_id} [{attempt.variant}] first checkpoint: "
                f"{attempt.first_failed_checkpoint or 'agent/runtime error'}"
            )
    return 0 if all(attempt.passed for attempt in attempts) else 1


def _run_until_saved(work: Coroutine[Any, Any, object]) -> None:
    """Run the Hronaut matrix, turning every Ctrl+C into a cancellation of its task.

    ``asyncio.run`` cancels on the first SIGINT but raises KeyboardInterrupt inside the
    loop on the second, which would cut scoring and cleanup short. Where the loop
    supports signal handlers, each SIGINT only cancels the task again; the matrix
    absorbs the repeats until the current attempt is terminal and saved.
    """

    async def main() -> None:
        loop, task = asyncio.get_running_loop(), asyncio.current_task()
        assert task is not None
        task.set_name("hronaut-mcp-run")
        try:
            loop.add_signal_handler(signal.SIGINT, task.cancel)
        except (NotImplementedError, RuntimeError, ValueError):
            # Windows event loops and non-main threads keep asyncio.run's own handling.
            await work
            return
        try:
            await work
        finally:
            loop.remove_signal_handler(signal.SIGINT)

    asyncio.run(main())


def _hronaut_mcp_deepseek(args: argparse.Namespace) -> int:
    from browser_agent_regression import hronaut_mcp

    if args.output is not None and args.trace_output is not None:
        # Checked before a key is read, Hronaut is contacted or either file is touched.
        _require_separate_outputs(args.output, args.trace_output)
    tasks = _tasks(args.task)
    variants = _variants(args.variant or ["clean"])
    saved: dict[str, Any] = {}
    cancelled = False
    try:
        url = hronaut_mcp.require_loopback_url(args.mcp_url)
        bearer = hronaut_mcp.resolve_bearer_credential()
        if args.preflight:
            api_key = None
        elif args.provider == "openrouter":
            api_key = _resolve_api_key(
                "OPENROUTER_API_KEY", "OpenRouter", "https://openrouter.ai/settings/keys"
            )
        else:
            api_key = _resolve_deepseek_api_key()
        connect = hronaut_mcp.sdk_connector(url, bearer)
        model_client = (
            None
            if api_key is None
            else hronaut_mcp.DeepSeekChat(
                api_key=api_key,
                model=args.model,
                provider=args.provider,
                upstream=args.upstream_provider,
            )
        )
        identity = asyncio.run(
            hronaut_mcp.probe_identity(connect, authenticated=bearer is not None)
        )
        describe = getattr(model_client, "describe", None)

        def report_of(attempts: list[Attempt], browser_version: str | None) -> dict[str, Any]:
            return build_report(
                attempts,
                command=hronaut_mcp.COMMAND,
                runs=args.runs,
                tasks=tasks,
                variants=variants,
                browser_version=browser_version,
                evidence_kind="real-agent",
                run_identity=hronaut_mcp.hronaut_run_identity(
                    identity=identity,
                    model=args.model,
                    max_steps=args.max_steps,
                    time_limit_seconds=args.time_limit,
                    model_route=describe() if describe is not None else None,
                ),
            )

        def persist(
            attempts: list[Attempt], trace: dict[str, Any], browser_version: str | None
        ) -> None:
            """Save the whole matrix: the report first, then the optional trace.

            A trace that cannot be written never costs the report; a report that
            cannot be written stops the run.
            """

            saved.update(attempts=attempts, trace=trace, browser=browser_version)
            if not args.preflight and args.output is not None:
                try:
                    _save_json(report_of(attempts, browser_version), args.output)
                except OSError as exc:
                    raise RuntimeError(
                        f"the report could not be written to {args.output}: {exc.strerror or exc}"
                    ) from exc
            if args.trace_output is not None:
                try:
                    _save_json(trace, args.trace_output)
                    saved["trace_error"] = None
                except OSError as exc:
                    saved["trace_error"] = exc.strerror or str(exc)

        attempt_count = len(tasks) * len(variants) * args.runs
        if args.preflight:
            print(f"Running the key-free Hronaut MCP preflight: {attempt_count} page check(s).")
        else:
            route = (
                f" via OpenRouter ({args.upstream_provider})"
                if args.provider == "openrouter"
                else ""
            )
            print(
                f"Running Hronaut MCP + {args.model}{route}: {attempt_count} agent "
                f"attempt{'s' if attempt_count != 1 else ''}. "
                "Each attempt may make multiple paid API requests."
            )
        try:
            _run_until_saved(
                hronaut_mcp.run_hronaut_matrix(
                    connect=connect,
                    model_client=model_client,
                    model=args.model,
                    identity=identity,
                    tasks=tasks,
                    variants=variants,
                    runs=args.runs,
                    max_steps=args.max_steps,
                    time_limit_seconds=args.time_limit,
                    known_secrets=tuple(secret for secret in (api_key, bearer) if secret),
                    persist=persist,
                )
            )
        except (KeyboardInterrupt, asyncio.CancelledError):
            # The matrix saved every declared attempt before it let the cancellation out.
            # An interrupt that arrives after the last attempt finished cancelled nothing.
            cancelled = bool(saved.get("trace", {"cancelled": True})["cancelled"])
    except RuntimeError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        pass  # Interrupted before the matrix started: nothing is registered yet.

    if "attempts" not in saved:
        print("Cancelled before any attempt was registered; nothing was written.", file=sys.stderr)
        return 130
    attempts: list[Attempt] = saved["attempts"]
    trace_error: str | None = saved.get("trace_error")
    if args.trace_output is not None:
        if trace_error is None:
            print(f"Wrote {args.trace_output}")
        else:
            print(
                f"error: the trace could not be written to {args.trace_output}: {trace_error}",
                file=sys.stderr,
            )
    interrupted = (
        "Cancelled: every declared attempt is retained; unfinished ones are recorded as cancelled."
    )
    if args.preflight:
        # A preflight has no agent and is never written as BAR evidence.
        failed = [attempt for attempt in attempts if attempt.error is not None]
        for attempt in failed:
            print(f"FAILED {attempt.task_id} [{attempt.variant}]: {attempt.error}")
        print(
            f"Preflight result: {len(attempts) - len(failed)}/{len(attempts)} pages opened, "
            f"bound and observed all-false on {identity.server_name} "
            f"{identity.server_version} (MCP {identity.protocol_version})."
        )
        if cancelled:
            print(interrupted, file=sys.stderr)
            return 130
        return 2 if failed or trace_error is not None else 0

    if args.output is None:
        _write_report(report_of(attempts, saved["browser"]), None)
    else:
        print(f"Wrote {args.output}")
    passed = sum(attempt.passed for attempt in attempts)
    print(f"Real-agent result: {passed}/{len(attempts)} attempts passed independent checks.")
    for attempt in attempts:
        if not attempt.passed:
            where = attempt.first_failed_checkpoint or (
                "not scored" if attempt.scored is False else "agent/runtime error"
            )
            print(f"FAILED {attempt.task_id} [{attempt.variant}] first checkpoint: {where}")
    if cancelled:
        print(interrupted, file=sys.stderr)
        return 130
    if trace_error is not None:
        return 2
    return 0 if all(attempt.passed for attempt in attempts) else 1


def _serve(args: argparse.Namespace) -> int:
    with FixtureServer(port=args.port) as server:
        print("Fixture server is ready. Press Ctrl+C to stop.")
        for task_id in TASKS:
            for variant in VARIANTS:
                print(
                    f"{task_id:26} {variant:16} "
                    f"{server.url(TASK_FIXTURES[task_id], variant=variant)}"
                )
        try:
            Event().wait()
        except KeyboardInterrupt:
            return 0
    return 0


def _doctor(args: argparse.Namespace) -> int:
    del args
    print(f"browser-agent-regression={__version__}")
    print(f"python={platform.python_version()}")
    with FixtureServer() as server, sync_playwright() as playwright:
        executable = Path(playwright.chromium.executable_path)
        print(f"playwright={version('playwright')}")
        print(f"chromium_executable={executable}")
        if not executable.is_file():
            print("chromium=missing", file=sys.stderr)
            print(
                "Install it with: python -m playwright install chromium",
                file=sys.stderr,
            )
            return 1
        browser = playwright.chromium.launch(headless=True)
        try:
            page = browser.new_page()
            response = page.goto(server.url(TASK_FIXTURES[TASKS[0]]))
            if response is None or not response.ok:
                print("fixture_server=FAIL", file=sys.stderr)
                return 1
            browser_version = browser.version
        finally:
            browser.close()
        if not server.url(TASK_FIXTURES[TASKS[0]]).startswith("http://127.0.0.1:"):
            print("fixture_server=FAIL", file=sys.stderr)
            return 1
    print(
        f"chromium=ready version={browser_version} tasks={len(TASKS)} "
        f"variants={len(VARIANTS)}"
    )
    return 0


def _verify(args: argparse.Namespace) -> int:
    try:
        report = json.loads(args.report.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"invalid JSON in {args.report}: {exc}") from exc
    validate_report(report)
    print(
        f"PASS schema={report['schema_version']} command={report['command']} "
        f"attempts={len(report['attempts'])}"
    )
    return 0


def _studio(args: argparse.Namespace) -> int:
    from browser_agent_regression.studio import serve_studio

    return serve_studio(host=args.host, port=args.port, open_browser=not args.no_open)


def _add_run_arguments(parser: argparse.ArgumentParser, *, default_runs: int) -> None:
    parser.add_argument("--runs", type=int, default=default_runs)
    parser.add_argument("--task", action="append", choices=TASKS)
    parser.add_argument("--variant", action="append", choices=VARIANTS)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--headed", action="store_true")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="browser-agent-regression",
        description="Run local regression fixtures for browser agents.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    demo = subparsers.add_parser("demo", help="Run the local regression demonstration.")
    demo.add_argument("--runs", type=int, default=1)
    demo.add_argument("--task", action="append", choices=TASKS)
    demo.add_argument("--output", type=Path, default=Path("runs/demo-report.json"))
    demo.add_argument("--headed", action="store_true")
    demo.set_defaults(handler=_demo)

    oracle = subparsers.add_parser("oracle", help="Check deterministic fixture stability.")
    _add_run_arguments(oracle, default_runs=30)
    oracle.set_defaults(handler=_oracle)

    calibrate = subparsers.add_parser(
        "calibrate", help="Prove that the harness detects a synthetic regression."
    )
    _add_run_arguments(calibrate, default_runs=5)
    calibrate.set_defaults(handler=_calibrate)

    deepseek = subparsers.add_parser(
        "deepseek", help="Run Browser Use with DeepSeek against the local fixtures."
    )
    _add_run_arguments(deepseek, default_runs=1)
    deepseek.add_argument(
        "--model",
        choices=REAL_AGENT_MODELS,
        default="deepseek-v4-flash",
    )
    deepseek.add_argument("--max-steps", type=int, default=12)
    deepseek.set_defaults(handler=_deepseek)

    hronaut = subparsers.add_parser(
        "hronaut-mcp-deepseek",
        help="Run DeepSeek through a running Hronaut MCP browser against the local fixtures.",
    )
    hronaut.add_argument("--runs", type=int, default=1)
    hronaut.add_argument("--task", action="append", choices=TASKS)
    hronaut.add_argument("--variant", action="append", choices=VARIANTS)
    hronaut.add_argument("--output", type=Path)
    hronaut.add_argument("--model", choices=REAL_AGENT_MODELS, default="deepseek-v4-flash")
    hronaut.add_argument("--max-steps", type=int, default=12)
    hronaut.add_argument("--time-limit", type=float, default=300.0, metavar="SECONDS")
    hronaut.add_argument("--mcp-url", default="http://127.0.0.1:47812/mcp")
    hronaut.add_argument(
        "--provider",
        choices=("deepseek", "openrouter"),
        default="deepseek",
        help="Model API: DeepSeek's own (default) or the same model id through OpenRouter.",
    )
    hronaut.add_argument(
        "--upstream-provider",
        metavar="SLUG",
        help="With --provider openrouter: the one upstream host to use, e.g. deepinfra/fp8.",
    )
    hronaut.add_argument(
        "--trace-output",
        type=Path,
        help="Write the sanitized adapter-owned MCP calls; this file is not a BAR report.",
    )
    hronaut.add_argument(
        "--preflight",
        action="store_true",
        help="Check the connection, page binding and observer without a model or API key.",
    )
    hronaut.set_defaults(handler=_hronaut_mcp_deepseek)

    serve = subparsers.add_parser("serve", help="Serve fixtures for manual inspection.")
    serve.add_argument("--port", type=int, default=8765)
    serve.set_defaults(handler=_serve)

    studio = subparsers.add_parser(
        "studio", help="Open the local visual evidence and calibration interface."
    )
    studio.add_argument("--host", default="127.0.0.1")
    studio.add_argument("--port", type=int, default=7870)
    studio.add_argument("--no-open", action="store_true")
    studio.set_defaults(handler=_studio)

    doctor = subparsers.add_parser(
        "doctor", help="Check the local runtime, Chromium, and fixture server."
    )
    doctor.set_defaults(handler=_doctor)

    verify = subparsers.add_parser("verify", help="Validate a JSON evidence report.")
    verify.add_argument("--report", type=Path, required=True)
    verify.set_defaults(handler=_verify)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if getattr(args, "runs", 1) < 1:
        parser.error("--runs must be at least 1")
    if getattr(args, "max_steps", 1) < 1:
        parser.error("--max-steps must be at least 1")
    time_limit = getattr(args, "time_limit", 1.0)
    if not math.isfinite(time_limit) or time_limit <= 0:
        parser.error("--time-limit must be a positive, finite number of seconds")
    if args.command == "calibrate" and args.variant is not None:
        required_variants = {"clean", "popup-overlay"}
        if not required_variants.issubset(args.variant):
            parser.error("calibrate --variant must include clean and popup-overlay")
    try:
        return int(args.handler(args))
    except PlaywrightError as exc:
        message = " ".join(str(exc).split())
        if "Executable doesn't exist" in message:
            print(
                "error: the matching Chromium build is not installed; run "
                "`python -m playwright install chromium`",
                file=sys.stderr,
            )
        else:
            print(f"error: Playwright failed: {message[:500]}", file=sys.stderr)
        return 2
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
