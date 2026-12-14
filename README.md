# Wallscreen

Wallscreen is an animated wallpaper for KDE Plasma 6. Choose from [seven styles](#styles):
follow the weather outside, watch the light change through the day, or stay in a favourite
moment, from a sunny afternoon at sea to a rainy evening by the window.

The motion is slow and quiet on purpose, so it stays easy on the eyes all day. Animation stops
on battery and while a maximized or fullscreen window covers the screen.

![Pixel Loft at dusk](docs/screenshots/pixel-dusk.png)

## Styles

| Style | Time of day | Weather |
| --- | --- | --- |
| [Woodblock (ukiyo-e)](#woodblock-ukiyo-e) | Local time and seasons | Live |
| [Lofi Window](#lofi-window) | Local time | Live |
| [Sunlit Ocean](#sunlit-ocean-painting) | Day | Sunny |
| [Misty Forest](#misty-forest-painting) | Local time | Foggy |
| [Lantern Tide](#lantern-tide-painting) | Dusk | Clear |
| [Side B](#side-b-painting) | Dusk | Rainy |
| [Pixel Loft](#pixel-loft) | Local time | Live |

The weather and time previews in [Settings](#settings) only affect styles that follow them.
See the [changelog](#changelog) for recent additions.

### Pixel Loft

A modern loft in pixel art, with a large window onto a city skyline where the sky and the
weather show. When it gets dark, the lights come on in the city and in the room. The cat
sleeps on the window bench, and every ten minutes or so it gets up and walks along it.

<img src="docs/screenshots/pixel-day.png" width="32%" alt="Pixel Loft by day"> <img src="docs/screenshots/pixel-rain.png" width="32%" alt="Pixel Loft in the rain"> <img src="docs/screenshots/pixel-night.png" width="32%" alt="Pixel Loft on a snowy night">

### Woodblock (ukiyo-e)

A landscape in the style of a Japanese woodblock print on washi paper, with a snow-capped
volcano, layered hills with pines and a small pagoda. The hills change colour with the
seasons, and so do the petals or leaves that drift past. Fireflies come out on summer nights,
and by day a flock of birds crosses the sky now and then.

![Woodblock at dusk](docs/screenshots/woodblock-dusk.jpg)

<img src="docs/screenshots/woodblock-day.jpg" width="32%" alt="Woodblock by day"> <img src="docs/screenshots/woodblock-rain.jpg" width="32%" alt="Woodblock in the rain"> <img src="docs/screenshots/woodblock-night.jpg" width="32%" alt="Woodblock on a snowy night">

### Lofi Window

A cosy room window looking out over a city, with a cat on the sill, plants, books, a mug of
coffee and fairy lights. When it rains, drops bead and run down the glass. Snow leaves frost
and a small drift on the ledge, and in a thunderstorm the lightning lights up the room.

![Lofi Window at night](docs/screenshots/lofi-night.jpg)

<img src="docs/screenshots/lofi-day.jpg" width="32%" alt="Lofi Window by day"> <img src="docs/screenshots/lofi-dusk.jpg" width="32%" alt="Lofi Window at dusk"> <img src="docs/screenshots/lofi-snow.jpg" width="32%" alt="Lofi Window on a snowy day">

### Sunlit Ocean (painting)

A painting of the open sea between banks of cloud. Small clouds drift over the water with
their shadows moving below them, while glints flash along the sun's path and the rays sway.
This style always shows the same sunny day, whatever the time or the weather.

![Sunlit Ocean](docs/screenshots/ocean-day.jpg)

### Misty Forest (painting)

A watercolour of a spruce forest in thick fog. Banks of mist drift slowly behind the dark
trees in front, the valley fog thickens and thins about once a minute, and a pale light
wanders behind the haze by day. The weather never changes here, but the time of day does:
the scene turns warm at sunset and dark blue at night. The painting was made with Midjourney.

![Misty Forest by day](docs/screenshots/forest-day.jpg)

<img src="docs/screenshots/forest-dusk.jpg" width="49%" alt="Misty Forest at dusk"> <img src="docs/screenshots/forest-night.jpg" width="49%" alt="Misty Forest at night">

### Lantern Tide (painting)

Glowing paper lanterns rise over a Japanese fishing village at dusk. The houses and boats
stay still while the reflections of the window lights shimmer on the bay.

![Lantern Tide at dusk](docs/screenshots/lantern-dusk.jpg)

### Side B (painting)

A rainy evening in a cosy listening nook. Drops slide down the window, steam curls up from
a mug and a record turns under the lamp. On the window seat, a sleeping ginger cat's back
rises and falls with each breath.

![Side B at dusk](docs/screenshots/sideb-dusk.jpg)

## Requirements

- KDE Plasma 6 (developed on Plasma 6.6 with Qt 6.10, on Wayland)
- An internet connection for the weather. Without one, the wallpaper uses the last forecast
  it received, or clear skies.

Weather comes from [Open-Meteo](https://open-meteo.com/), which needs no account or API key.
The wallpaper looks up the city when you enter it, then fetches the forecast every 15 minutes.

The wallpaper runs only on Plasma, so it does not work on GNOME, macOS or Windows.

## Resource use

Measured with `tools/bench.sh` on a Ryzen 7 PRO 5850U with its integrated Radeon graphics, on one 3440x1440 screen
at 100 Hz, Plasma 6.6 on Wayland, during light rain. Each value is a 20-second average taken
after the style had settled for 35 seconds.

```
+--------------+-----------------+----------+----------+-----------------+
| Style        | plasmashell CPU | KWin CPU | GPU busy | plasmashell RAM |
+--------------+-----------------+----------+----------+-----------------+
| Paused       |           0-6 % |   0-13 % |   0-23 % |        ~450 MiB |
| Woodblock    |             9 % |      5 % |     21 % |         473 MiB |
| Lofi Window  |            19 % |      6 % |     22 % |         494 MiB |
| Sunlit Ocean |             4 % |      6 % |     19 % |         522 MiB |
| Misty Forest |             4 % |      4 % |      8 % |         429 MiB |
| Pixel Loft   |            10 % |     11 % |     28 % |         483 MiB |
+--------------+-----------------+----------+----------+-----------------+
```

CPU is the share of one core. GPU busy covers the whole GPU, including everything else on
screen, so it varies by several points between runs; the paused row shows that range. RAM is the whole plasmashell process with its panels and widgets,
and the styles differ from each other by about 50 MiB. Every style draws on its own slow clock
(25 frames a second for Woodblock and Lofi Window, 12.5 for the other five)
instead of at the display's refresh rate, and stops drawing while paused.

Lantern Tide and Side B were measured separately on a **virtual 3440x1440 display at 60 Hz**
in an isolated Plasma session. These results are not directly comparable with the 100 Hz
desktop measurements above.

| Style | plasmashell CPU | KWin CPU | GPU busy | plasmashell RAM |
| --- | ---: | ---: | ---: | ---: |
| Lantern Tide | 2.6% | 1.1% | 10% | 379 MiB |
| Side B | 3.5% | 1.1% | 9% | 381 MiB |

## Installation

```sh
git clone https://github.com/frodo4fingers/wallscreen.git
cd wallscreen
kpackagetool6 -t Plasma/Wallpaper -i package
```

Then right-click the desktop, choose **Desktop and Wallpaper…**, set **Wallpaper type** to
**Wallscreen**, and pick a style.

To update after a `git pull`:

```sh
kpackagetool6 -t Plasma/Wallpaper -u package
systemctl --user restart plasma-plasmashell
```

Plasma caches the QML files, so the restart is needed before changes show up.

To uninstall:

```sh
kpackagetool6 -t Plasma/Wallpaper -r de.wallscreen.weather
```

## Settings

| Setting | What it does |
| --- | --- |
| Style | Choose one of the [seven styles](#styles). |
| City | Where the weather comes from. The resolved place is shown below the field. |
| Pause animation on battery | On by default |
| Pause when a maximized or fullscreen window covers the screen | On by default |
| Preview weather | Shows clear, cloudy, rain, snow, storm or fog instead of the live weather |
| Override time of day | Shows a fixed hour instead of the current time |

The `ws` script in the repository root sets the preview on every screen from the command
line, which is handy while working on a style:

```sh
./ws 3 22   # rain at 22:00
./ws 4 12   # snow at noon
./ws 0      # back to live weather and time
```

Weather: 0 live, 1 clear, 2 cloudy, 3 rain, 4 snow, 5 storm, 6 fog. Hour: 0 to 23, or -1 for
the current time.

## Development

```
package/                     the Plasma wallpaper package
  metadata.json
  contents/config/main.xml   settings schema
  contents/ui/
    main.qml                 weather, sun and moon, pause logic; builds `world` for the styles
    Weather.qml              Open-Meteo lookup, polling and offline cache
    logic.js                 pure functions: weather codes, sun and moon position, light
    config.qml               settings page
    styles.js                list of styles shown in the settings
    styles/<id>/Scene.qml    one folder per style
tests/                       Qt Quick Test suites
tools/
  pixel_loft.py              generates the Pixel Loft room and cat sprites (Pillow, NumPy)
  misty_forest.py            cuts the Misty Forest front trees and makes the mist (Pillow, NumPy)
  lantern_tide.py            makes the Lantern Tide lantern sprite and water glints (Pillow, NumPy)
  side_b.py                  makes the Side B rain, steam, record and cat overlays (Pillow, NumPy)
  pixel_preview.js           renders the Pixel Loft window view with Node, for quick checks
  screenshots.qml            renders the README screenshots offscreen
  bench.sh                   measures CPU, GPU and memory per style on the live desktop
```

[AGENTS.md](AGENTS.md) collects the rules for contributors, whether people or coding agents.
The main one is that every style moves on a slow clock, and it lists the checks to run before
committing.

Lantern Tide and Side B use AI-generated 3440x1440 paintings. To rebuild their animated
layers from `harbour.jpg` and `room.jpg`, run the following with Pillow and NumPy installed.
The scripts write the overlays and `art.js` beside each painting without changing it.

```sh
python3 tools/lantern_tide.py
python3 tools/side_b.py
```

Run the tests from the repository root:

```sh
for t in tst_logic tst_woodblock tst_smoke; do
    QT_QPA_PLATFORM=offscreen /usr/lib/qt6/bin/qmltestrunner -input tests/$t.qml
done
```

Render the screenshots again after changing a style:

```sh
QT_QPA_PLATFORM=offscreen /usr/lib/qt6/bin/qmltestrunner -input tools/screenshots.qml
```

The offscreen renderer has no shader support, so effects such as the blur behind the Lofi
Window's wet glass are missing from these pictures, although they work on the desktop.

### Writing a style

A style is a folder under `package/contents/ui/styles/` with a `Scene.qml`, registered in
`styles.js`. The scene's root Item has one input, `property var world`, which `main.qml`
sets to an object with these properties:

| Property | Meaning |
| --- | --- |
| `now`, `latitude`, `month` | Current time, the city's latitude, and the month (0 to 11, shifted by six on the southern hemisphere) |
| `elevation` | Sun height from -1 (midnight) through 0 (sunrise and sunset) to 1 (noon) |
| `light` | Overall daylight from 0.15 to 1, lower when overcast |
| `sunX`, `sunY`, `moonX`, `moonY` | Positions as fractions of the screen; the horizon is at y = 0.62 |
| `sunVisible`, `moonVisible`, `moonPhase`, `starOpacity` | Moon phase is 0 for new moon and 0.5 for full moon |
| `clouds`, `rain`, `snow`, `fog`, `storm` | 0 to 1, already smoothed so changes fade in |
| `windX` | -1 to 1, positive blows to the right |
| `running` | False while the wallpaper is paused; stop all timers and animations then |
| `instant` | True for a moment after a preview change, so a style can skip its colour fades |

`world` is null while the scene loads, so read it with defaults (`world?.rain ?? 0`). A
wallpaper runs all day and every frame costs power, so keep animation on a slow timer instead
of the display's frame rate, and repaint canvases only when what they show has changed.

## Changelog

| Date | Changes |
| --- | --- |
| 2026-12-14 | Added [Lantern Tide](#lantern-tide-painting) and [Side B](#side-b-painting), two animated dusk scenes for ultrawide displays. |
| 2026-11-20 | Added [Misty Forest](#misty-forest-painting) with drifting fog and light that follows the time of day. |
| 2026-11-19 | Added [Pixel Loft](#pixel-loft) and switched Woodblock to a 25 Hz animation clock. |
| 2026-11-18 | Added [Sunlit Ocean](#sunlit-ocean-painting) and switched Lofi Window to a 25 Hz animation clock. |
| 2026-11-17 | Introduced [Woodblock](#woodblock-ukiyo-e), [Lofi Window](#lofi-window) and the style selector. |

## License

[MIT](LICENSE)
