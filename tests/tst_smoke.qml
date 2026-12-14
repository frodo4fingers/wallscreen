// Smoke test: loads the Plasma wallpaper scene components so QML syntax and type
// errors show up without Plasma.
// Run with: QT_QPA_PLATFORM=offscreen qmltestrunner -input tests/tst_smoke.qml
import QtQuick
import QtTest
import "../package/contents/ui"
import "../package/contents/ui/styles/woodblock"
import "../package/contents/ui/styles/woodblock/palette.js" as Palette
import "../package/contents/ui/styles/woodblock/precip.js" as WoodPrecip
import "../package/contents/ui/styles/lofi" as Lofi
import "../package/contents/ui/styles/lofi/geometry.js" as LofiGeo
import "../package/contents/ui/styles/lofi/palette.js" as LofiPal
import "../package/contents/ui/styles/ocean" as Ocean
import "../package/contents/ui/styles/forest" as Forest
import "../package/contents/ui/styles/lantern" as Lantern
import "../package/contents/ui/styles/sideb" as SideB
import "../package/contents/ui/styles/pixel" as Pixel

Item {
    id: scene
    width: 1920
    height: 1080

    Component { id: skyComp; Sky {} }
    Component { id: cloudsComp; Clouds {} }
    Component { id: landscapeComp; Landscape {} }
    Component { id: precipComp; Precipitation {} }
    Component { id: lifeComp; Life {} }
    Component { id: paperComp; Paper {} }
    Component { id: sceneComp; Scene {} }
    Component { id: weatherComp; Weather {} }
    Component { id: lofiComp; Lofi.Scene {} }
    Component { id: oceanComp; Ocean.Scene {} }
    Component { id: forestComp; Forest.Scene {} }
    Component { id: lanternComp; Lantern.Scene {} }
    Component { id: sidebComp; SideB.Scene {} }
    Component { id: pixelComp; Pixel.Scene {} }

    QtObject {
        id: stubWorld
        property date now: new Date()
        property real latitude: 52.52
        property int month: 5
        property real elevation: 0.5
        property real light: 1
        property real sunX: 0.5
        property real sunY: 0.2
        property real moonX: 0.5
        property real moonY: 0.5
        property bool sunVisible: true
        property bool moonVisible: false
        property real moonPhase: 0.5
        property real starOpacity: 0
        property real clouds: 0.5
        property real rain: 1
        property real snow: 1
        property real fog: 0.5
        property real storm: 1
        property real windX: 0.2
        property bool running: true
        property bool instant: false
    }

    TestCase {
        name: "Smoke"
        when: windowShown

        // Portrait, then ultrawide. Let bindings settle after each resize.
        function resizeAll(obj) {
            obj.width = 1080
            obj.height = 1920
            wait(50)
            obj.width = 3440
            obj.height = 1440
            wait(50)
        }

        function test_sky() {
            var c = Palette.skyColors(0.5, 0.3)
            var obj = createTemporaryObject(skyComp, scene, {
                width: 1920, height: 1080,
                topColor: c.top,
                bottomColor: c.bottom,
                bandColor: c.band,
                horizonColor: c.horizon,
                horizonAlpha: c.horizonAlpha,
                sunX: 0.5, sunY: 0.2,
                sunVisible: true
            })
            verify(obj !== null, "Sky failed to create")
            resizeAll(obj)
        }

        function test_clouds() {
            var obj = createTemporaryObject(cloudsComp, scene, {
                width: 1920, height: 1080,
                cover: 0.7,
                windX: 0.3
            })
            verify(obj !== null, "Clouds failed to create")
            resizeAll(obj)
        }

        function test_landscape() {
            var obj = createTemporaryObject(landscapeComp, scene, {
                width: 1920, height: 1080,
                colors: Palette.season(new Date(), 50),
                snowCap: 0.4,
                ink: Palette.INK
            })
            verify(obj !== null, "Landscape failed to create")
            resizeAll(obj)
        }

        function test_precipitation() {
            var obj = createTemporaryObject(precipComp, scene, {
                width: 1920, height: 1080,
                rain: 1,
                snow: 1,
                windX: 0.2
            })
            verify(obj !== null, "Precipitation failed to create")
            resizeAll(obj)
        }

        // Precipitation on the shared clock: the clock moves, nothing breaks.
        function test_precipitation_clock() {
            var obj = createTemporaryObject(precipComp, scene, {
                width: 1920, height: 1080,
                clock: 0.1,
                rain: 1,
                snow: 1,
                windX: 0.2
            })
            verify(obj !== null, "Precipitation (clock) failed to create")
            var cs = [0.25, 0.5, 0.999, 0]
            for (var i = 0; i < cs.length; i++) {
                obj.clock = cs[i]
                wait(10)
                compare(obj.clock, cs[i])
            }
            obj.rain = 0
            obj.snow = 0
            obj.clock = 0.3
            wait(10)
            resizeAll(obj)
        }

        // Sheet geometry is finite, non-empty and loops a whole number of times per clock cycle.
        function test_woodblock_precip_geometry() {
            var sizes = [[1920, 1080], [3440, 1440], [1080, 1920], [1280, 800], [640, 360]]
            var slants = [-0.35, 0, 0.35]
            for (var i = 0; i < sizes.length; i++) {
                var at = " at " + sizes[i]
                for (var s = 0; s < slants.length; s++) {
                    for (var a = 0; a < 6; a++) {   // 3 rain sheets, then 3 snow sheets
                        var sh = a < 3 ? WoodPrecip.rainSheet(sizes[i][0], sizes[i][1], a, slants[s])
                                       : WoodPrecip.snowSheet(sizes[i][0], sizes[i][1], a - 3, slants[s])
                        verify(sh.d.length > 0, "sheet path" + at)
                        verify(!/NaN|undefined/.test(sh.d), "finite sheet path" + at)
                        verify(isFinite(sh.period) && sh.period > 0, "period" + at)
                        verify(sh.k >= 1 && sh.k === Math.round(sh.k), "whole periods per cycle" + at)
                    }
                }
            }
        }

        // Life gets the clock and the integer ticks from Scene.
        function test_life() {
            var sizes = [[1920, 1080], [3440, 1440]]
            for (var i = 0; i < sizes.length; i++) {
                var obj = createTemporaryObject(lifeComp, scene, {
                    width: sizes[i][0], height: sizes[i][1],
                    month: 3, light: 0.2, windX: 0.2, precip: 0,
                    clock: 0.5, ticks: 15000
                })
                verify(obj !== null, "Life failed to create at " + sizes[i])
            }
        }

        function test_paper() {
            var obj = createTemporaryObject(paperComp, scene, {
                width: 1920, height: 1080,
                strength: 0.55
            })
            verify(obj !== null, "Paper failed to create")
            resizeAll(obj)
        }

        function test_scene() {
            var obj = createTemporaryObject(sceneComp, scene, {
                width: 1920, height: 1080,
                world: stubWorld
            })
            verify(obj !== null, "Scene failed to create")
            resizeAll(obj)
        }

        function test_scene_null_world() {
            var obj = createTemporaryObject(sceneComp, scene, { width: 1920, height: 1080 })
            verify(obj !== null, "Scene (null world) failed to create")
        }

        function test_lofi_scene() {
            var obj = createTemporaryObject(lofiComp, scene, {
                width: 1920, height: 1080,
                world: stubWorld
            })
            verify(obj !== null, "Lofi scene failed to create")
            resizeAll(obj)
        }

        function test_lofi_scene_null_world() {
            var obj = createTemporaryObject(lofiComp, scene, { width: 1920, height: 1080 })
            verify(obj !== null, "Lofi scene (null world) failed to create")
        }

        // One pane per ~0.9 window height; the cat sits inside the window on every screen.
        function test_lofi_layout() {
            var cases = [[3440, 1440, 3], [1920, 1080, 2], [1080, 1920, 1], [5120, 1440, 3]]
            for (var i = 0; i < cases.length; i++) {
                var L = LofiGeo.layout(cases[i][0], cases[i][1])
                compare(L.n, cases[i][2], "panes for " + cases[i][0] + "x" + cases[i][1])
                compare(L.panes.length, 2 * L.n)
                var cat = LofiGeo.cat(L)
                verify(cat.cx > L.win.x && cat.cx < L.win.x + L.win.w, "cat inside the window")
            }
        }

        // Every draw op names a palette key and holds a finite path, on every screen shape.
        function test_lofi_draw_lists() {
            var c = LofiPal.room(0.3, 0.2)
            var sizes = [[3440, 1440], [1920, 1080], [1080, 1920], [5120, 1440], [1600, 1200]]
            for (var i = 0; i < sizes.length; i++) {
                var L = LofiGeo.layout(sizes[i][0], sizes[i][1]), d = LofiGeo.desk(L)
                var lists = [LofiGeo.plant(L).ops, LofiGeo.stack(L), LofiGeo.curtains(L), LofiGeo.garland(L).ops,
                             LofiGeo.shelves(L), LofiGeo.clock(L).ops, LofiGeo.photos(L).ops, LofiGeo.radiator(L),
                             LofiGeo.hanger(L).ops, d.surface, d.items]
                for (var j = 0; j < lists.length; j++) {
                    for (var k = 0; k < lists[j].length; k++) {
                        var o = lists[j][k]
                        verify(c[o.c] !== undefined, "palette key " + o.c)
                        verify(!/NaN|undefined/.test(o.d), "finite path for " + o.c + " at " + sizes[i])
                    }
                }
            }
        }

        // The rain, snow and raindrop geometry is finite and its loop counts are whole numbers.
        function test_lofi_weather_geometry() {
            var sizes = [[3440, 1440], [1920, 1080], [1080, 1920], [5120, 1440], [1600, 1200]]
            var slants = [-0.35, 0, 0.35]
            for (var i = 0; i < sizes.length; i++) {
                var L = LofiGeo.layout(sizes[i][0], sizes[i][1]), at = " at " + sizes[i]
                for (var s = 0; s < slants.length; s++) {
                    for (var a = 0; a < 9; a++) {   // 3 rain sheets, then 6 snow sheets
                        var sh = a < 3 ? LofiGeo.rainSheet(L, a, slants[s]) : LofiGeo.snowSheet(L, a - 3, slants[s])
                        verify(sh.d.length > 0, "sheet path" + at)
                        verify(!/NaN|undefined/.test(sh.d), "finite sheet path" + at)
                        verify(sh.period > 0, "period" + at)
                        verify(sh.k >= 1 && sh.k === Math.round(sh.k), "whole periods per cycle" + at)
                        if (a >= 3) {
                            verify(sh.m >= 1 && sh.m === Math.round(sh.m), "whole sway cycles" + at)
                            verify(isFinite(sh.amp), "sway amplitude" + at)
                        }
                    }
                }
                var b = LofiGeo.beads(L, 42, 50)
                compare(b.length, 50)
                for (var j = 0; j < b.length; j++) {
                    verify(b[j].x >= L.glass.x && b[j].x <= L.glass.x + L.glass.w, "bead x" + at)
                    verify(b[j].y >= L.glass.y && b[j].y <= L.glass.y + L.glass.h, "bead y" + at)
                    verify(b[j].s > 0, "bead size" + at)
                }
                var t = LofiGeo.trail(L, 7)
                verify(t.v > 0 && t.d > 0, "trail speed" + at)
                verify(isFinite(t.x0) && isFinite(t.y0) && isFinite(t.amp) && isFinite(t.size), "trail fields" + at)
                verify(t.dots.length > 0 && !/NaN|undefined/.test(t.dots), "finite trail dots" + at)
                verify(Math.abs(LofiGeo.trailX(t, 0) - t.x0) < 1e-6, "trail starts at x0" + at)
            }
        }

        function test_lofi_palette() {
            var hex = /^#[0-9a-f]{6}$/
            var es = [-1, -0.1, 0, 0.1, 1]
            for (var i = 0; i < es.length; i++) {
                var s = LofiPal.sky(es[i], 0.6), r = LofiPal.room(es[i], 0.6)
                for (var k in s) verify(hex.test(s[k]), "sky." + k + " " + s[k])
                for (var j in r) verify(hex.test(r[j]), "room." + j + " " + r[j])
            }
            compare(LofiPal.lights(-1, 0), 1)
            compare(LofiPal.lights(1, 0), 0)
            compare(LofiGeo.season(0), 3)   // January: winter
            compare(LofiGeo.season(3), 0)   // April: spring
            compare(LofiGeo.season(9), 2)   // October: autumn
        }

        function test_ocean_scene() {
            var obj = createTemporaryObject(oceanComp, scene, {
                width: 1920, height: 1080,
                world: stubWorld
            })
            verify(obj !== null, "Ocean scene failed to create")
            resizeAll(obj)
            verify(obj.k > 0, "art scale")
        }

        function test_ocean_scene_null_world() {
            var obj = createTemporaryObject(oceanComp, scene, { width: 1920, height: 1080 })
            verify(obj !== null, "Ocean scene (null world) failed to create")
            compare(obj.running, false)
        }

        function test_forest_scene() {
            var obj = createTemporaryObject(forestComp, scene, {
                width: 1920, height: 1080,
                world: stubWorld
            })
            verify(obj !== null, "Forest scene failed to create")
            resizeAll(obj)
            verify(obj.k > 0, "art scale")
            compare(obj.tint(0.8).a, 0)
            verify(obj.tint(-0.5).a > 0.3, "night tint")
        }

        function test_forest_scene_null_world() {
            var obj = createTemporaryObject(forestComp, scene, { width: 1920, height: 1080 })
            verify(obj !== null, "Forest scene (null world) failed to create")
            compare(obj.running, false)
        }

        function test_lantern_scene() {
            var obj = createTemporaryObject(lanternComp, scene, {
                width: 1920, height: 1080,
                world: stubWorld
            })
            verify(obj !== null, "Lantern scene failed to create")
            resizeAll(obj)
            compare(obj.k, 1)   // 3440x1440 is the painting's own size
            obj.width = 1080
            obj.height = 1920
            verify(obj.k > 1.3, "art scale in portrait")
        }

        function test_lantern_scene_null_world() {
            var obj = createTemporaryObject(lanternComp, scene, { width: 3440, height: 1440 })
            verify(obj !== null, "Lantern scene (null world) failed to create")
            compare(obj.running, false)
            wait(250)
            compare(obj.ticks, 0)
        }

        // The clock stands still while paused and wraps after 30000 steps while running.
        function test_lantern_clock() {
            var obj = createTemporaryObject(lanternComp, scene, {
                width: 3440, height: 1440,
                world: { running: true }
            })
            tryVerify(function () { return obj.ticks > 0 })
            obj.ticks = 29998
            tryVerify(function () { return obj.ticks < 100 })
            obj.world = { running: false }
            wait(100)
            var frozen = obj.ticks
            wait(300)
            compare(obj.ticks, frozen)
        }

        function test_sideb_scene() {
            var obj = createTemporaryObject(sidebComp, scene, {
                width: 1920, height: 1080,
                world: stubWorld
            })
            verify(obj !== null, "Side B scene failed to create")
            resizeAll(obj)
            compare(obj.k, 1)   // 3440x1440 is the painting's own size
            obj.width = 1080
            obj.height = 1920
            verify(obj.k > 1.3, "art scale in portrait")
        }

        function test_sideb_scene_null_world() {
            var obj = createTemporaryObject(sidebComp, scene, { width: 3440, height: 1440 })
            verify(obj !== null, "Side B scene (null world) failed to create")
            compare(obj.running, false)
            wait(250)
            compare(obj.ticks, 0)
        }

        // The clock stands still while paused and wraps after 30000 steps while running; the
        // record turns once per 100 steps and the cat's breath returns to rest on each wrap.
        function test_sideb_clock() {
            var obj = createTemporaryObject(sidebComp, scene, {
                width: 3440, height: 1440,
                world: { running: true }
            })
            tryVerify(function () { return obj.ticks > 0 })
            obj.ticks = 29998
            tryVerify(function () { return obj.ticks < 100 })
            obj.world = { running: false }
            wait(100)
            var frozen = obj.ticks
            wait(300)
            compare(obj.ticks, frozen)
            obj.ticks = 0
            compare(obj.spin, 0)
            compare(obj.breath, 0)
            obj.ticks = 50
            compare(obj.spin, 180)
            fuzzyCompare(obj.breath, 0.5 - 0.5 * Math.cos(2 * Math.PI * 0.4), 1e-9)
        }

        function test_pixel_scene() {
            var obj = createTemporaryObject(pixelComp, scene, {
                width: 1920, height: 1080,
                world: stubWorld
            })
            verify(obj !== null, "Pixel scene failed to create")
            compare(obj.k, 5)
            resizeAll(obj)
            compare(obj.k, 6)
        }

        function test_pixel_scene_null_world() {
            var obj = createTemporaryObject(pixelComp, scene, { width: 3440, height: 1440 })
            verify(obj !== null, "Pixel scene (null world) failed to create")
            compare(obj.running, false)
            compare(obj.k, 6)
            verify(obj.cat.sleep === false || obj.cat.sleep === true)
        }

        // Weather only checked for creation. valid stays false until the network
        // answers, and the test does not wait for it.
        function test_weather() {
            var stub = {
                City: "Berlin",
                ResolvedCity: "Berlin",
                Latitude: 52.52,
                Longitude: 13.405,
                CachedWeather: "",
                writeConfig: function () {}
            }
            var obj = createTemporaryObject(weatherComp, scene, {
                cfg: stub,
                city: "Berlin"
            })
            verify(obj !== null, "Weather failed to create")
            compare(obj.valid, false)
        }
    }
}
