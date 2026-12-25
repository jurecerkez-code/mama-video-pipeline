"""python -m mama_uploader          open the window (her icon); a copy that already runs hidden shows its own
python -m mama_uploader --background   start hidden and wait for the camera (how Windows starts it)
python -m mama_uploader --demo   open the window at once with 8 fake clips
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
    ap.add_argument("--background", action="store_true", help="start hidden and wait for the camera (the Startup shortcut)")
    ap.add_argument("--videos", action="store_true", help=argparse.SUPPRESS)  # shortcuts made before 22 Dec: opens the window
    ap.add_argument("--after-update", default="", help=argparse.SUPPRESS)  # set by the previous version (update.py)
    args = ap.parse_args()
    if args.check:
        check()
        return
    if not args.demo:
        from .single import end_the_others, first_instance, wait_first_instance
        from . import config, videos
        # Her click opens the window, whether the app already runs hidden or starts only now. Windows' own start and
        # the start after an update stay hidden.
        by_her = not (args.background or args.after_update)
        first = wait_first_instance() if args.after_update else first_instance()
        if by_her:
            videos.leave_signal(config.app_dir())   # ui.VideosWatcher looks every second
        if not first and by_her and videos.nobody_takes_it(config.app_dir()):
            end_the_others()        # her click is the moment to put it right: nobody else is there to restart it
            first = wait_first_instance()
            from .log import log, setup
            setup()
            log.warning("the copy that was running stood still: %s", "ended, this one takes over" if first else "it could not be ended")
        if not first:
            return
    from .ui import run
    run(demo_mode=args.demo, debug=args.debug, after_update=args.after_update)


if __name__ == "__main__":
    main()
