"""python -m mama_uploader --demo   opens the window with 8 fake clips and a simulated send."""
import argparse

from .ui import run


def main() -> None:
    ap = argparse.ArgumentParser(prog="mama_uploader")
    ap.add_argument("--demo", action="store_true", help="fake camera and simulated sending (until Block 5.1)")
    ap.add_argument("--debug", action="store_true", help="open the WebView2 developer tools")
    args = ap.parse_args()
    if not args.demo:
        raise SystemExit("Only --demo works until Block 5.1 (camera detection and upload).")
    run(demo_mode=True, debug=args.debug)


if __name__ == "__main__":
    main()
