pragma ComponentBehavior: Bound
import QtQuick
import "art.js" as Art

// Side B: a baked, AI-generated painting of a rainy dusk at a window nook (a sleeping cat, a
// mushroom lamp, a mug and a turntable), with four small areas brought to life. Rain trickles
// down the open glass, steam curls up from the mug, the record spins and the cat breathes. The
// painting itself never moves (resampling a detailed picture every frame makes it shimmer); each
// effect is a small sprite made by tools/side_b.py. Always rainy dusk: weather and time are
// ignored on purpose, only world.running is read.
Item {
    id: scene

    property var world: null
    readonly property bool running: world?.running ?? false

    // the painting's own size; the art is scaled and centred like PreserveAspectCrop, and every
    // overlay is placed in painting pixels
    readonly property real iw: 3440
    readonly property real ih: 1440
    readonly property real k: Math.max(width / iw, height / ih)

    // One slow clock, 0..1 every 20 min, ticking 12.5 times a second, two steps at a time. 30000
    // steps make the 20 min, and everything that repeats a whole number of times per cycle wraps
    // without a jump: the record turns once per 100 steps (4 s), the cat breathes once per 125
    // (5 s), the steam rises every 125 to 150 and a raindrop crosses the glass n times a cycle.
    property int ticks: 0
    readonly property real clock: ticks / 30000
    Timer {
        interval: 80
        repeat: true
        running: scene.running
        onTriggered: scene.ticks = (scene.ticks + 2) % 30000
    }

    // the record turns clockwise seen from above, 4 s a turn; this is its angle in degrees
    readonly property real spin: 3.6 * (ticks % 100)
    // 0 breathed out, 1 breathed in
    readonly property real breath: 0.5 - 0.5 * Math.cos(2 * Math.PI * (ticks % 125) / 125)
    // how far the highest point of the cat's back rises, in painting pixels
    readonly property real breathPx: 7

    // Steam wisps: v picks the sprite, n rises per cycle, ph the start phase, drift the sideways
    // travel over the rise and sway the curl, with ph2 its phase. A wisp's foot rises 112 px from
    // the rim, so even stretched its head stays below the lamp (its edge is at y=822) until the
    // wisp has faded out.
    readonly property real steamRise: 112
    readonly property var wisps: [
        { v: 0, n: 200, ph: 0.00, drift: 30, sway: 7, ph2: 0.0 },
        { v: 1, n: 200, ph: 0.33, drift: 34, sway: 6, ph2: 0.4 },
        { v: 2, n: 200, ph: 0.66, drift: 26, sway: 8, ph2: 0.7 },
        { v: 1, n: 240, ph: 0.15, drift: 28, sway: 5, ph2: 0.2 },
        { v: 0, n: 240, ph: 0.57, drift: 32, sway: 6, ph2: 0.85 }
    ]

    function ramp(a, b, x) {
        const t = Math.max(0, Math.min(1, (x - a) / (b - a)));
        return t * t * (3 - 2 * t);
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
            source: "room.jpg"
            sourceSize: Qt.size(Math.round(art.width), Math.round(art.height))
            smooth: true
        }

        // everything below is placed in painting pixels
        Item {
            width: scene.iw
            height: scene.ih
            scale: scene.k
            transformOrigin: Item.TopLeft

            // The painted steam wisp, painted out. The wisps below replace it.
            Image {
                source: "steam_patch.png"
                x: Art.STEAM.patch[0]
                y: Art.STEAM.patch[1]
            }

            // Rain trickling down the open glass: a bead and its wet streak. A drop moves in a few
            // stop-and-go surges during the first part of each crossing, then is gone until the
            // next. Each path stops short of the plants, books, lamp, mug, cat and pillow.
            Repeater {
                model: Art.DROPS
                Item {
                    id: drop
                    required property var modelData
                    readonly property real act: modelData[5]
                    readonly property real a: ((scene.clock * modelData[3] + modelData[4]) % 1) / act
                    readonly property real moved: Math.min(a, 1)
                    readonly property real surges: modelData[8]
                    readonly property real dist: modelData[2] * (moved + modelData[9] * Math.sin(2 * Math.PI * surges * moved) / (2 * Math.PI * surges))
                    readonly property real trailLen: Math.min(dist, modelData[6] * modelData[7])
                    readonly property real fade: scene.ramp(0, 0.1, moved) * (1 - scene.ramp(0.78, 1, moved))
                    visible: a < 1 && fade > 0.01

                    Image {
                        source: "trail.png"
                        x: drop.modelData[0] - width / 2
                        y: drop.modelData[1] + drop.dist - height
                        width: 6
                        height: Math.max(1, drop.trailLen)
                        smooth: true
                        opacity: 0.85 * drop.fade
                    }
                    Image {
                        source: "bead.png"
                        x: drop.modelData[0] - width / 2
                        y: drop.modelData[1] + drop.dist - height / 2
                        scale: drop.modelData[7]
                        smooth: true
                        opacity: drop.fade
                    }
                }
            }

            // Steam: soft wisps rise from the back of the rim, swelling, swaying and fading.
            Repeater {
                model: scene.wisps
                Image {
                    id: wisp
                    required property var modelData
                    readonly property real u: (scene.clock * modelData.n + modelData.ph) % 1
                    readonly property real curl: 2 * Math.PI * (u * 1.4 + modelData.ph2)
                    source: "steam.png"
                    sourceClipRect: Qt.rect(modelData.v * Art.STEAM.w, 0, Art.STEAM.w, Art.STEAM.h)
                    width: Art.STEAM.w
                    height: Art.STEAM.h
                    smooth: true
                    x: Art.STEAM.x - width / 2 + modelData.drift * u + modelData.sway * (0.4 + 0.6 * u) * Math.sin(curl)
                    y: Art.STEAM.y - scene.steamRise * u - height
                    transform: Scale {
                        origin.x: wisp.width / 2
                        origin.y: wisp.height
                        xScale: 0.8 + 0.7 * wisp.u
                        yScale: 0.85 + 0.35 * wisp.u
                    }
                    rotation: 7 * Math.sin(curl + 1)
                    opacity: 0.8 * scene.ramp(0, 0.14, u) * (1 - scene.ramp(0.5, 0.82, u))
                    visible: opacity > 0.01
                }
            }

            // The record: the label without its painted marks, the pressed ink turning on it
            // (one pre-drawn frame per clock step, already in the label's perspective), the still
            // spindle on top, and a few glints orbiting on the black grooves. The tonearm and the
            // disc stay put.
            Image {
                source: "label.png"
                x: Art.VINYL.label[0]
                y: Art.VINYL.label[1]
            }
            Item {
                x: Art.VINYL.ink[0]
                y: Art.VINYL.ink[1]
                width: Art.VINYL.size[0]
                height: Art.VINYL.size[1]
                clip: true
                Image {
                    source: "ink.png"
                    y: -Art.VINYL.size[1] * Math.floor((scene.ticks % 100) / 2)
                }
            }
            Image {
                source: "spindle.png"
                x: Art.VINYL.spindle[0]
                y: Art.VINYL.spindle[1]
            }
            Repeater {
                model: Art.VINYL.glints
                Image {
                    id: glint
                    required property var modelData
                    readonly property real angle: modelData[1] + scene.spin
                    readonly property real rad: angle * Math.PI / 180
                    readonly property real gx: Art.VINYL.disc[0] + modelData[0] * Math.cos(rad)
                    readonly property real gy: Art.VINYL.disc[1] + modelData[0] * Art.VINYL.disc[2] * Math.sin(rad)
                    source: "glint.png"
                    smooth: true
                    x: gx - width / 2
                    y: gy - height / 2
                    scale: modelData[2]
                    // along the groove: the ellipse's tangent
                    rotation: Math.atan2(Art.VINYL.disc[2] * Math.cos(rad), -Math.sin(rad)) * 180 / Math.PI
                    // gone before the tonearm
                    opacity: modelData[3] * (1 - scene.ramp(2985, 3025, gx))
                    visible: opacity > 0.01
                }
            }

            // The cat breathes: vertical slices of its back rise a few pixels together, most in the
            // middle and none at the head or the tail, anchored at their bottom edge.
            Repeater {
                model: Art.CAT.slices
                Image {
                    id: slice
                    required property var modelData
                    source: "cat.png"
                    sourceClipRect: Qt.rect(modelData[0] * Art.CAT.slice, 0, Art.CAT.slice, Art.CAT.h)
                    x: Art.CAT.x + modelData[0] * Art.CAT.slice
                    y: Art.CAT.y
                    width: Art.CAT.slice
                    height: Art.CAT.h
                    smooth: true
                    transform: Scale {
                        origin.y: slice.height
                        yScale: 1 + slice.modelData[1] * scene.breath * scene.breathPx / slice.height
                    }
                }
            }
        }
    }
}
