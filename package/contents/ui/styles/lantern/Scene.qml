pragma ComponentBehavior: Bound
import QtQuick
import "art.js" as Art

// Lantern Tide: a baked blue-hour painting of a fishing village, brought to life with slow,
// quiet motion. A loose flock of paper sky lanterns rises over the bay, from tiny distant
// lights to detailed ones nearby, and the warm reflections of the house lights shimmer on the
// water. The painting itself never moves (resampling a detailed picture every frame makes it
// shimmer). The reflections are small tiles cut from the painting (tools/lantern_tide.py)
// that pulse a little brighter and drift a pixel or two over the original. Fixed blue hour:
// weather and time are ignored on purpose; only world.running is read.
Item {
    id: scene

    property var world: null
    readonly property bool running: world?.running ?? false

    // the painting's own size; the art is scaled and centred like PreserveAspectCrop, and every
    // overlay is placed in painting pixels
    readonly property real iw: 3440
    readonly property real ih: 1440
    readonly property real k: Math.max(width / iw, height / ih)

    // One slow clock, 0..1 every 20 min. Everything here moves slowly, so it ticks 12.5 times a
    // second, two steps at a time; 30000 steps make the 20 min, and anything that repeats a whole
    // number of times per cycle wraps without a jump.
    property int ticks: 0
    readonly property real clock: ticks / 30000
    Timer {
        interval: 80
        repeat: true
        running: scene.running
        onTriggered: scene.ticks = (scene.ticks + 2) % 30000
    }

    // x and y are where the path is at its middle; dx drifts sideways over the climb from y0 up
    // to y1; s scales the 256 px sprite (0.5 gives a 44x58 paper body); n climbs per cycle,
    // ph is the start phase, sway/m a sideways swing of m periods per cycle, ph2 its phase and
    // tilt the swing's rocking in degrees. Nothing crosses the crescent at (1280, 217), and
    // the paths keep clear of the tree on the left and the hillside on the right.
    readonly property var lanterns: [
        { x: 960, dx: 90, y0: 900, y1: -60, s: 0.50, n: 8, ph: 0.46, sway: 16, m: 28, ph2: 0.10, tilt: 4 },
        { x: 1560, dx: -70, y0: 920, y1: -40, s: 0.42, n: 10, ph: 0.24, sway: 13, m: 31, ph2: 0.60, tilt: 4 },
        { x: 1120, dx: -50, y0: 860, y1: 20, s: 0.30, n: 8, ph: 0.72, sway: 9, m: 34, ph2: 0.35, tilt: 3 },
        { x: 1440, dx: 50, y0: 800, y1: -20, s: 0.27, n: 10, ph: 0.63, sway: 8, m: 37, ph2: 0.85, tilt: 3 },
        { x: 1730, dx: 60, y0: 760, y1: 0, s: 0.30, n: 5, ph: 0.35, sway: 9, m: 26, ph2: 0.20, tilt: 3 },
        { x: 880, dx: -40, y0: 720, y1: 60, s: 0.18, n: 6, ph: 0.55, sway: 6, m: 30, ph2: 0.70, tilt: 2 },
        { x: 1390, dx: 30, y0: 680, y1: 40, s: 0.15, n: 5, ph: 0.80, sway: 5, m: 33, ph2: 0.45, tilt: 2 },
        { x: 1500, dx: -40, y0: 740, y1: 80, s: 0.14, n: 6, ph: 0.62, sway: 5, m: 29, ph2: 0.05, tilt: 2 },
        { x: 1020, dx: 20, y0: 690, y1: 130, s: 0.09, n: 6, ph: 0.30, sway: 3, m: 32, ph2: 0.55, tilt: 1 },
        { x: 1610, dx: 0, y0: 700, y1: 200, s: 0.08, n: 5, ph: 0.50, sway: 3, m: 27, ph2: 0.25, tilt: 1 },
        { x: 1810, dx: -20, y0: 680, y1: 180, s: 0.10, n: 6, ph: 0.15, sway: 3, m: 35, ph2: 0.90, tilt: 1 },
        { x: 830, dx: 10, y0: 700, y1: 100, s: 0.12, n: 5, ph: 0.88, sway: 4, m: 25, ph2: 0.40, tilt: 1 }
    ]

    function ramp(a, b, x) {
        const t = Math.max(0, Math.min(1, (x - a) / (b - a)));
        return t * t * (3 - 2 * t);
    }

    // seeded 0..1 value for tile i and purpose j
    function hash(i, j) {
        const v = Math.sin(i * 127.1 + j * 311.7) * 43758.5453;
        return v - Math.floor(v);
    }

    clip: true

    Item {
        id: art
        width: scene.iw * scene.k
        height: scene.ih * scene.k
        x: (scene.width - width) / 2
        y: (scene.height - height) / 2

        Image {
            anchors.fill: parent
            source: "harbour.jpg"
            sourceSize: Qt.size(Math.round(art.width), Math.round(art.height))
            smooth: true
        }

        // everything below is placed in painting pixels
        Item {
            width: scene.iw
            height: scene.ih
            scale: scene.k
            transformOrigin: Item.TopLeft

            // Glint tiles: each pulses brighter and sways a pixel or two on its own rhythm,
            // between 14 and 40 s per pulse.
            Repeater {
                model: Art.GLINTS.length
                Image {
                    id: glint
                    required property int index
                    readonly property var g: Art.GLINTS[index]
                    readonly property real pulseN: 30 + Math.floor(scene.hash(index, 1) * 55)
                    readonly property real pulseP: scene.hash(index, 2)
                    readonly property real xN: 20 + Math.floor(scene.hash(index, 3) * 25)
                    readonly property real xP: scene.hash(index, 4)
                    readonly property real yN: 20 + Math.floor(scene.hash(index, 5) * 25)
                    readonly property real yP: scene.hash(index, 6)
                    readonly property real pulse: 0.5 + 0.5 * Math.sin(2 * Math.PI * (scene.clock * pulseN + pulseP))
                    source: "glints.png"
                    sourceClipRect: Qt.rect(0, g[4], g[2], g[3])
                    smooth: true
                    x: g[0] + 1.5 * Math.sin(2 * Math.PI * (scene.clock * xN + xP))
                    y: g[1] + 2.2 * Math.sin(2 * Math.PI * (scene.clock * yN + yP))
                    opacity: 0.12 + 0.68 * pulse
                }
            }

            // Paper lanterns, rising slowly and fading in from the distance and out near the top.
            Repeater {
                model: scene.lanterns
                Image {
                    id: lamp
                    required property var modelData
                    readonly property real u: (scene.clock * modelData.n + modelData.ph) % 1
                    readonly property real swing: 2 * Math.PI * (scene.clock * modelData.m + modelData.ph2)
                    readonly property real fadeIn: scene.ramp(0, 0.18, u)
                    source: "lantern.png"
                    width: 256
                    height: 256
                    mipmap: true
                    smooth: true
                    x: modelData.x + modelData.dx * (u - 0.5) + modelData.sway * Math.sin(swing) - width / 2
                    y: modelData.y0 + (modelData.y1 - modelData.y0) * u - height / 2
                    scale: modelData.s * (0.7 + 0.3 * fadeIn)
                    rotation: modelData.tilt * Math.sin(swing + Math.PI / 2)
                    opacity: fadeIn * (1 - scene.ramp(0.78, 1, u))
                    visible: opacity > 0
                }
            }
        }
    }
}
