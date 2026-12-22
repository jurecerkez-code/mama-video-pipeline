"""python -m mama_uploader          start hidden and wait for the camera
python -m mama_uploader --demo   open the window at once with 8 fake clips
python -m mama_uploader --videos open "Moji videi" (her desktop shortcut; tells a running app to show it)
python -m mama_uploader --check  print which drives it sees and whether one is the camera, then exit"""
import argparse


def check() -> None:
    from . import config, detect
    cfg = config.load()
    roots = detect.drive_roots()
    print(f"dev_mode={cfg.dev_mode}; drives other than the system drive: {[str(r) for r in roots] or 'none'}")
    for r in roots:
        cam = detect.find_camera(r, cfg.dev_mode)
        if cam:
            print(f"  {r}: CAMERA ({cam.kind}), {len(cam.clips)} clips")
            for c in cam.clips:
                print(f"     {c.name}  {c.recorded_at:%H:%M}  {c.duration_s:.0f} s  sidecars: {[s.name for s in c.sidecars]}")
        else:
            print(f"  {r}: not the camera (no DCIM\\DJI_xxx\\DJI_..._D.MP4)")


def main() -> None:
    ap = argparse.ArgumentParser(prog="mama_uploader")
    ap.add_argument("--demo", action="store_true", help="fake clips, window opens at once")
    ap.add_argument("--check", action="store_true", help="print the drives and the camera, then exit")
    ap.add_argument("--debug", action="store_true", help="open the WebView2 developer tools")
    ap.add_argument("--videos", action="store_true", help='open "Moji videi" (the desktop shortcut)')
    ap.add_argument("--after-update", default="", help=argparse.SUPPRESS)  # set by the previous version (update.py)
    args = ap.parse_args()
    if args.check:
        check()
        return
    if not args.demo:
        from .single import first_instance, wait_first_instance
        if not (wait_first_instance() if args.after_update else first_instance()):
            if args.videos:   # the app already runs hidden: it shows "Moji videi" within 2 s (ui.VideosWatcher)
                from . import config, videos
                videos.leave_signal(config.app_dir())
                return
            print("Mama Uploader is already running and waiting for the camera.")
            return
        if args.videos:
            from . import config, videos
            videos.leave_signal(config.app_dir())   # the watcher it is about to start opens the window
    from .ui import run
    run(demo_mode=args.demo, debug=args.debug, after_update=args.after_update)


if __name__ == "__main__":
    main()
