import argparse
from datetime import date

from gem_ig.paths import ROOT
from gem_ig.pipeline import demo, doctor, dry_run, print_result, run_daily


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="gem_ig", description="GEM AGENCY Instagram otomasyonu")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("demo", help="Anahtarsız örnek carousel, Reels ve görsel üretir")
    commands.add_parser("doctor", help="Kurulum kontrolü")
    run = commands.add_parser("run", help="Günün planını çalıştırır")
    run.add_argument("--date", help="YYYY-MM-DD")
    run.add_argument("--dry-run", action="store_true", help="Üretir, yayınlamaz, konu harcamaz")
    run.add_argument("--publish", action="store_true", help="Canlı yayın kapıları da açıksa gönderir")
    args = parser.parse_args(argv)

    if args.command == "demo":
        print_result(demo(ROOT))
        return 0
    if args.command == "doctor":
        print_result(doctor(ROOT))
        return 0

    chosen = date.fromisoformat(args.date) if args.date else None
    if args.dry_run:
        print_result(dry_run(ROOT, chosen))
        return 0
    result = run_daily(ROOT, chosen, args.publish)
    print_result(result)
    return int(result.get("exit_code", 0))
