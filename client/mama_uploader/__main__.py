"""python -m mama_uploader          start hidden and wait for the camera (needs client.toml for dev_mode)
python -m mama_uploader --demo   open the window at once with 8 fake clips"""
import argparse

from .ui import run


def main() -> None:
    ap = argparse.ArgumentParser(prog="mama_uploader")
    ap.add_argument("--demo", action="store_true", help="fake clips, window opens at once")
    ap.add_argument("--debug", action="store_true", help="open the WebView2 developer tools")
    args = ap.parse_args()
    run(demo_mode=args.demo, debug=args.debug)


if __name__ == "__main__":
    main()
