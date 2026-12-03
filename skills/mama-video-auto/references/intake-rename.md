# Renaming raw clips for the program (intake prep)

When Jure asks in chat to "rename the clips for the program" / "in DJI", the clips are phone or camera files sitting in a drop folder (`~/Downloads`) and he wants them in the order mom gave, under names the client accepts as a camera drive.

## What the name must look like
`client/mama_uploader/detect.py` is the only source of truth, and it is stricter than the Pocket 3 style most guides show:

```
<drive>/DCIM/<DJI_###>/*.MP4      folder must match ^DJI_\d{3}$
<clipname>  must match  ^DJI_(\d{14})_\d{4}_D\.MP4$
```

`DJI_0001.MP4` does NOT match and the drive is ignored without a message. The 14 digits are the sort key (`clips.sort(key=lambda c: (c.recorded_at, c.name))`), so they must increase strictly in mom's order even when that order is not chronological.

## Rules
- Mom's numbered list is the order, the clock time inside the file name is not. Her list may put the latest-recorded clip first (a retake, or the clip she wants as the intro). Never re-sort by timestamp, and never trust `ffprobe creation_time` (it is UTC while the phone name is local).
- Write the mapping before renaming, so it is reversible without guessing: `novo ime;staro ime;snimljeno;trajanje_s`, header line with the recipe or series name.
- Verify after the rename with the client's own code, not by eye:

```
cd C:/Users/jurec/mama-video-pipeline/client
.venv/Scripts/python.exe -c "import sys; sys.path.insert(0,'.'); from mama_uploader import detect, config; cfg=config.load(); cam=detect.find_camera(r'<folder>', cfg.dev_mode); print(bool(cam), cam.kind if cam else None, [c.name for c in cam.clips] if cam else [])"
```

  It must print `True pocket3` and the clips in her order. This also catches a renamed file whose duration does not match the map.
- Report the mapping as a table plus where the map file is, and mention any clip long enough to need a speedup during the edit and any clip she asked to have trimmed.

## Working loop that survives a long order string
```bash
cd ~/Downloads
order="114351 094410 094743 095343 095731 100921 101346 103654 105803 112316 114949"
i=0
for n in $order; do i=$((i+1)); printf -v new 'DJI_202612020900%02d_%04d_D.MP4' "$i" "$i"; mv -n "VID_20261202_$n.mp4" "$new"; done
```
- `printf -v new '...%02d...%04d...'` is the only padding form that gives `..._0011_D.MP4` and not `..._00011_D.MP4`; check the last file explicitly rather than in a `for i in 1 2 8 9 11` loop that concatenates `000$i`.
- Do not put the verification and the listing in one `set -e` script: a non-matching glob (`ls VID_*.mp4` after the rename) returns 2 and kills the rest, so the final check never runs. Verify in its own call.
- `mv -n` never overwrites an existing clip.

## Into the card
Laying the clips out on a stick, moving a foreign clip out of `DCIM`, and the copy/verify/re-plug procedure are in the `mama-pipeline-camera-card` skill; follow it rather than copying a second version of those rules here.
