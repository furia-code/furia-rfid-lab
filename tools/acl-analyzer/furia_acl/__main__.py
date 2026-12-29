"""Command-line interface."""
import argparse
import json
from pathlib import Path

from . import __version__, analyze, compare


def text_report(report):
    lines = ["FURIA ACL Analyzer - offline", "A/B = authentication roles; AB = either; - = not permitted."]
    for result in report["analyses"]:
        lines += ["", f"ACL: {result['acl']} | {'VALID' if result['valid'] else 'INVALID'}",
                  "Bits: " + " ".join(result["bits"]),
                  "Complement checks: " + ", ".join(
                      f"{k}={'OK' if v else 'FAIL'}" for k, v in result["redundancy"].items())]
        for block in result["conditions"]:
            lines.append(f"Block {block['block']} ({block['type']}) | C1C2C3={block['condition']}")
            for op, nominal in block["nominal"].items():
                adjusted = block["authentication_adjusted"][op]
                suffix = f" (auth-adjusted: {adjusted})" if adjusted != nominal else ""
                lines.append(f"  {op}: {nominal}{suffix}")
        lines.extend(f"  Note: {w}" for w in result["warnings"])
    if "comparison" in report:
        c = report["comparison"]
        lines += ["", "Comparison:"]
        if not c["comparable"]:
            lines.append("Unavailable: one or both inputs are invalid.")
        elif not c["changes"]:
            lines.append("No differences.")
        else:
            for item in c["changes"]:
                a, b = item["before"], item["after"]
                lines.append(f"  Block {item['block']}: {a['condition']} -> {b['condition']}")
                for mode in ("nominal", "authentication_adjusted"):
                    for op, old in a[mode].items():
                        new = b[mode][op]
                        if old != new:
                            lines.append(f"    {mode}.{op}: {old} -> {new}")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description="Analyze synthetic three-byte MIFARE ACLs offline.")
    parser.add_argument("acl", nargs="+", help="one or two ACL values")
    parser.add_argument("--format", choices=("text", "json"), default="text")
    parser.add_argument("--output", type=Path, help="save report to a new file (no overwrite)")
    parser.add_argument("--version", action="version", version=__version__)
    args = parser.parse_args()
    if len(args.acl) > 2:
        parser.error("supply one or two ACL values")
    try:
        results = [analyze(a) for a in args.acl]
    except ValueError as exc:
        parser.error(str(exc))
    report = {"version": __version__, "analyses": results}
    if len(results) == 2:
        report["comparison"] = compare(*results)
    rendered = json.dumps(report, indent=2) + "\n" if args.format == "json" else text_report(report)
    if args.output:
        try:
            with args.output.open("x", encoding="utf-8") as out:
                out.write(rendered)
        except OSError as exc:
            parser.error(str(exc))
    else:
        print(rendered, end="")
    return 0 if all(r["valid"] for r in results) else 2


if __name__ == "__main__":
    raise SystemExit(main())
