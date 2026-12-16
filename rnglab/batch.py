"""Batch entry point for repeatable verification and scripted use."""

import argparse
from pathlib import Path

from .catalog import STANDARDS, TESTS
from .engine import DB, Run
from .inputs import FORMATS
from .report import LANGUAGES, REPORT_FORMATS, export_report


def main(arguments):
    parser = argparse.ArgumentParser(prog="RandomnessLab --batch")
    parser.add_argument("files", nargs="+", type=Path)
    parser.add_argument("--output", required=True, type=Path, help="Report path (.html, .pdf or .docx)")
    parser.add_argument("--format", choices=FORMATS, default="auto")
    parser.add_argument("--report-format", choices=REPORT_FORMATS)
    parser.add_argument("--standard", choices=(*STANDARDS, "all", "t0"), default="nist")
    parser.add_argument("--t0", action="store_true", help="Also screen each source with AIS 31 T0 (2011)")
    parser.add_argument("--language", choices=LANGUAGES, default="zh")
    parser.add_argument("--languages", help="Comma-separated report languages, e.g. zh,en,fr")
    parser.add_argument("--bits", type=int, default=1_000_000)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--keep-tail", action="store_true")
    args = parser.parse_args(arguments)
    if not 1 <= args.bits <= 20_000_000 or not 1 <= args.workers <= 16:
        parser.error("--bits must be 1–20,000,000 and --workers must be 1–16")
    output_format = args.report_format
    if not output_format:
        output_format = {
            ".html": "html", ".pdf": "pdf", ".docx": "docx", ".csv": "csv",
        }.get(args.output.suffix.lower())
    if not output_format:
        parser.error("--output must end in .html, .pdf or .docx, or use --report-format")
    if args.languages:
        report_languages = [item.strip() for item in args.languages.split(",") if item.strip()]
        if not report_languages or any(item not in LANGUAGES for item in report_languages):
            parser.error("--languages must be a comma-separated subset of zh,en,fr")
        language_indices = [LANGUAGES.index(item) for item in report_languages]
    else:
        language_indices = [LANGUAGES.index(args.language)]
    tests = [key for key in TESTS if args.standard == "all" or key.startswith(args.standard + ".")]
    run = Run([(str(path.resolve()), args.format) for path in args.files],
              tests, args.bits, args.keep_tail, 0.01, args.workers, False, t0=args.t0 or args.standard == "t0")

    def emit(event, value):
        if event == "finish":
            status, metadata = value
            if status != "finished":
                raise RuntimeError(metadata.get("error", status))
            export_report(
                args.output, DB, run.id, status, metadata,
                languages=language_indices, output_format=output_format)

    run.execute(emit)
