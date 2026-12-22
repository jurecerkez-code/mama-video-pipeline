# Mama Uploader: look and layout

Decision D13. Texts come only from [UX_COPY_HR.md](../../docs/UX_COPY_HR.md). The approved screens live on Jure's design canvas "Mama Uploader: ekrani za mamu" (claude.ai artifact, private to Jure); this file is what an agent needs to build them without it.

## Source of the look

nutricentarzg.com, mom's own site. Its `:root` variables and font were read from the live site on 1 Dec 2026, so the app and the site are one brand.

| Token | Value | Use |
|---|---|---|
| `--paper` | `#f5f1e8` | window background |
| `--paper-2` | `#ece6d8` | progress track, stepper buttons |
| `--paper-3` | `#dfe8d6` | attached file chip |
| `--surface` | `#fffdf8` | cards and fields |
| `--rule` | `rgba(20, 35, 26, 0.12)` | 1 px ring around cards and fields (as `box-shadow: 0 0 0 1px`) |
| `--rule-strong` | `rgba(20, 35, 26, 0.24)` | hover ring, arrow circle, dashed drop line |
| `--ink` | `#14231a` | text |
| `--ink-2` | `#5a675e` | secondary text (5.3:1 on paper, 4.8:1 on paper-2; was `#5f6c63`, under AA on paper-2) |
| `--accent` | `#173a28` | primary button, icon circles |
| `--accent-hover` | `#22503a` | primary button hover |
| `--accent-ink` | `#f5f1e8` | text and icons on accent |
| `--leaf` | `#4f9a3a` | the one italic word ("mama"), progress fill, done check, focus ring |
| radius | 22 px fields and cards, 999 px pills and circles | |
| font | Google Sans 400 and 600 (italic for the accent word), bundled in `fonts/` (OFL), fallback Segoe UI (FACTS W5) | |
| headings | 600, letter spacing -0.035em | |

Logo: `https://nutricentarzg.com/img/logo.png` (apple, "Nutricentar" black, "Zg" green), 26 px high, top left. Bundle it in `client/ui/`.

No stock UI patterns: no gradients, no shadows other than the 1 px ring, no emoji, no small uppercase labels above headings.

## Window

960 x 640, not resizable, centred, normal Windows title bar with only close. Padding 48 to 64 px. One screen at a time.

## Screens

- **E2 Što šalješ:** logo left, camera chip right ("8 snimaka · 11 min": dark green circle with a camera line icon, white pill with ring). Title 56 px "{pozdrav}, *mama*", question 24 px in `--ink-2`. Three cards in a row at the bottom, 200 px high: dark green 52 px circle with a cream line icon (camera, three frames, pot), a 40 px ring circle with a ↗ arrow top right, title 24 px 600 and one line of description at the bottom. Hover: ring turns strong, arrow circle fills dark green.
- **Text field (E2a to E2d):** white field with ring, textarea on top; under it, inside the same field, a dashed line and "Povuci Word datoteku ovdje ili [Odaberi datoteku]" (the button is a small white pill with a strong ring). The whole field accepts a drop. An added file shows as a pale green pill: document icon in a dark green circle, file name, ×.
- **E2b Serijal:** name field and a − 4 + stepper on one row, the text field under them, bottom row: Natrag left; "Želim sama povezati" and Pošalji right.
- **E2d Poveži sama:** title, one line, then one row per part: "Dio n" and "snimljeno 14:32 · 2:10" on the left, a field on the right.
- **E3 Rad:** chip faded, title "Ne vadi kameru i ne zatvaraj laptop.", line under it, at the bottom: "Šaljem 5. od 8 snimaka · još oko 6 min" left, "62 %" right (32 px), bar 10 px: track `--paper-2`, fill `--leaf` with a light sweep moving along it every 1.8 s (off with reduced motion).
- **E4 Gotovo:** chip with a green check instead of the camera, "Hvala ti, *mama*!", line under it, "U redu". Plays a soft two tone sound once (a short WAV bundled with the app, `winsound` or the page's audio).

Buttons: primary is a dark green pill, 60 px high; secondary text buttons are quiet `--ink-2` text. Focus ring 3 px `--leaf`. Every control is a real button or link with a label.

## Soft dark (D23)

`:root[data-theme="dark"]`. It follows Windows (`prefers-color-scheme`) until she presses the moon or sun button once; the choice is kept in `settings.json` next to the exe. Green tinted charcoal, never pure black, off white text, the same green family as the light look. `tests/unit/test_client_videos.py` checks every text pair at 4.5:1 and the timeline zones at 3:1 in both themes.

| Token | Dark | Use |
|---|---|---|
| `--paper` | `#161b18` | window background |
| `--paper-2` | `#232a25` | track, quote, pills |
| `--paper-3` | `#243829` | change chips, Gotov pill |
| `--surface` | `#1d231f` | cards, fields, buttons |
| `--ink` / `--ink-2` | `#ece7db` / `#aab4ac` | text / secondary text |
| `--accent` / `--accent-ink` | `#9fcf8f` / `#13211a` | primary button and its text |
| `--leaf` | `#8fcd7c` | focus ring, done check |
| `--danger` | `#f0a08f` | error text |

The logo is a PNG with dark letters, so in dark mode it sits on a small light pill (`#f4efe4`).

## Video je gotov (E9)

The first frame (148 x 263), the heading, the title, one green button "Pogledaj" and a quiet "Kasnije". The window comes to the front with `ready.wav` (three rising notes, `tools/make_ready_sound.py`), played by Windows (`sound.py`) because a page hidden for an hour may not play sound. What she hears she also sees: the window itself is the signal for someone who has the sound off.

One main button per screen, always: on E8 it is "Preuzmi video", and becomes "Pošalji promjene" once she changed something.

## Moji videi (E7, E8)

- **E7:** two columns of rows: a 60 x 106 cover, the title (two lines at most), date and length, a pill with Gotov, Radim novu verziju or Jure ga gleda.
- **E8:** the video on the left at full height (9:16, play button bottom left), the panel on the right, the timeline across the bottom. The track shows coloured zones for the title (amber), graphics (green), the product image (blue) and the booking card (terracotta), always with a legend in words; her changes are dark ticks. The panel shows only the buttons for what is on screen at the paused second, each with a dot in its zone colour. Targets are at least 48 px; Space plays and pauses, left and right move 5 s.
