"""End-to-end mock KDL tests for niri 26.04 coverage and UI pages."""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import MagicMock, patch

import pytest

gi = pytest.importorskip("gi")
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gtk

from nirimod.kdl_parser import (
    KdlNode,
    load_niri_config_multi,
    parse_kdl,
    save_niri_config_multi,
    set_paths,
    write_kdl,
)
from nirimod.pages import (
    animations,
    appearance,
    bindings,
    environment,
    gestures,
    input_page,
    layout,
    outputs,
    raw_config,
    recent_windows,
    startup,
    switch_events,
    window_rules,
    workspaces,
)


def _niri_validate(kdl_text: str) -> None:
    niri_bin = shutil.which("niri")
    if not niri_bin:
        pytest.skip("niri binary not available")
    with tempfile.NamedTemporaryFile("w", suffix=".kdl", delete=False) as f:
        f.write(kdl_text)
        path = f.name
    try:
        res = subprocess.run(
            [niri_bin, "validate", "-c", path],
            capture_output=True,
            text=True,
            check=False,
        )
        if res.returncode != 0:
            raise AssertionError(
                f"niri validate failed (rc={res.returncode}):\n{res.stderr}\n--- KDL ---\n{kdl_text}"
            )
    finally:
        os.unlink(path)


class _DummyToastOverlay:
    def add_toast(self, toast):
        pass


class _DummyWindow:
    def __init__(self, nodes: list[KdlNode]):
        self._nodes = nodes
        self._toast_overlay = _DummyToastOverlay()
        self.commits: list[str] = []
        self.app_state = MagicMock()
        self.app_state.saved_kdl = write_kdl(nodes)
        self.app_state.undo = MagicMock()
        self.app_state.undo.last_snapshot = None
        self.app_state.write_current_kdl.side_effect = lambda: write_kdl(self._nodes)

    def get_nodes(self) -> list[KdlNode]:
        return self._nodes

    def push_undo(self, description: str, before: str, after: str):
        self.commits.append(description)

    def mark_clean(self):
        pass

    def mark_dirty(self):
        pass

    def show_toast(self, msg: str, timeout: int = 3):
        pass

    def _do_undo(self):
        pass


MOCK_FULL_KDL = r"""
input {
    mod-key "Alt"
    mod-key-nested "Super"
    disable-power-key-handling
    warp-mouse-to-focus mode="center-xy"
    focus-follows-mouse max-scroll-amount="10%"
    workspace-auto-back-and-forth

    keyboard {
        xkb {
            layout "us,ru"
            options "grp:win_space_toggle"
        }
        repeat-delay 400
        repeat-rate 30
        track-layout "window"
        numlock
    }

    touchpad {
        tap
        dwt
        dwtp
        drag false
        drag-lock
        natural-scroll
        accel-speed 0.25
        accel-profile "flat"
        scroll-method "two-finger"
        click-method "clickfinger"
        tap-button-map "left-middle-right"
        scroll-factor 1.5
        scroll-button-lock
        left-handed
        middle-emulation
        disabled-on-external-mouse
    }

    mouse {
        natural-scroll
        accel-speed -0.2
        accel-profile "adaptive"
        scroll-method "on-button-down"
        scroll-button 274
        scroll-button-lock
        scroll-factor 0.8
        left-handed
        middle-emulation
    }

    trackpoint {
        natural-scroll
        accel-speed 0.1
        accel-profile "flat"
        scroll-method "on-button-down"
        left-handed
        middle-emulation
    }

    trackball {
        off
        natural-scroll
        left-handed
        middle-emulation
        accel-speed 0.15
        accel-profile "flat"
        scroll-method "on-button-down"
        scroll-button 275
        scroll-button-lock
    }

    tablet {
        left-handed
        map-to-output "eDP-1"
        map-to-focused-output
    }

    touch {
        off
        map-to-output "eDP-1"
    }
}

cursor {
    xcursor-theme "Adwaita"
    xcursor-size 32
    hide-after-inactive-ms 2000
    hide-when-typing
}

output "eDP-1" {
    mode "1920x1080@60.000"
    scale 1.5
    transform "90"
    position x=0 y=0
    variable-refresh-rate on-demand=true
    focus-at-startup
    backdrop-color "#001100"
}

layout {
    gaps 12
    center-focused-column "on-overflow"
    always-center-single-column
    empty-workspace-above-first
    default-column-display "tabbed"
    background-color "#111111"

    default-column-width { proportion 0.5; }

    preset-column-widths {
        proportion 0.33333
        proportion 0.5
        proportion 0.66667
    }

    preset-window-heights {
        proportion 0.33333
        proportion 0.5
        fixed 720
    }

    struts {
        left 8
        right 8
        top 4
        bottom 4
    }

    focus-ring {
        width 4
        active-color "#7fc8ff"
        inactive-color "#505050"
        urgent-color "#9b0000"
    }

    border {
        off
        width 2
        active-color "#ffc87f"
        inactive-color "#505050"
        urgent-color "#aa0000"
    }

    tab-indicator {
        hide-when-single-tab
        place-within-column
        gap 6
        width 5
        length total-proportion=0.75
        position "right"
        gaps-between-tabs 4
        corner-radius 6
        active-color "#7fc8ff"
        inactive-color "#505050"
        urgent-color "#ff5555"
    }

    insert-hint {
        color "#ffc87f80"
    }
}

gestures {
    dnd-edge-view-scroll {
        trigger-width 40
        delay-ms 120
        max-speed 2000
    }
    dnd-edge-workspace-switch {
        trigger-height 60
        delay-ms 150
        max-speed 1800
    }
    hot-corners {
        top-left
        bottom-right
    }
}

hotkey-overlay {
    skip-at-startup
    hide-not-bound
}

overview {
    zoom 0.45
    backdrop-color "#262626"
    workspace-shadow {
        off
    }
}

clipboard {
    disable-primary
}

config-notification {
    disable-failed
}

xwayland-satellite {
    path "xwayland-satellite"
}

recent-windows {
    debounce-ms 500
    open-delay-ms 100
    highlight {
        active-color "#999999ff"
        urgent-color "#ff9999ff"
        padding 24
        corner-radius 8
    }
    previews {
        max-height 400
        max-scale 0.6
    }
    binds {
        Alt+Tab { next-window scope="output"; }
        Alt+Shift+Tab { previous-window scope="output"; }
        Mod+grave { next-window filter="app-id"; }
    }
}

switch-events {
    lid-close { spawn "notify-send" "Lid closed"; }
    lid-open { spawn "notify-send" "Lid open"; }
    tablet-mode-on { spawn "bash" "-c" "echo tablet on"; }
    tablet-mode-off { spawn "bash" "-c" "echo tablet off"; }
}

window-rule {
    match app-id=r#"^firefox$"# is-active-in-column=true is-urgent=false is-window-cast-target=true
    match title="Picture-in-Picture"
    exclude app-id="kitty" is-floating=true
    open-maximized-to-edges false
    variable-refresh-rate true
    baba-is-float false
    tiled-state true
    scroll-factor 0.75
    opacity 0.9
    shadow {
        on
        softness 20
    }
    popups {
        opacity 0.85
    }
    background-effect {
        xray true
        blur true
        noise 0.05
        saturation 1.2
    }
}

layer-rule {
    match namespace=r#"^waybar$"# layer="top"
    place-within-backdrop false
    block-out-from "screencast"
    baba-is-float true
    opacity 0.95
    background-effect {
        xray true
        blur true
        noise 0.02
    }
    popups {
        opacity 0.9
    }
}

layer-rule {
    match at-startup=true
    opacity 0.8
}

binds {
    Mod+T allow-inhibiting=false hotkey-overlay-title="<b>Terminal</b>" { spawn "alacritty"; }
    Mod+Q repeat=false hotkey-overlay-title=null { close-window; }
    Mod+WheelScrollDown cooldown-ms=150 { focus-workspace-down; }
    Print { screenshot show-pointer=false; }
    Ctrl+Print { screenshot-screen write-to-disk=false; }
    Alt+Print { screenshot-window show-pointer=true; }
    Mod+Shift+E { quit skip-confirmation=true; }
    Mod+Return { do-screen-transition delay-ms=100; }
    Mod+1 { focus-workspace 1; }
    Mod+2 { focus-workspace "named"; }
    Mod+3 { move-column-to-index 3; }
    Mod+S { spawn "sh" "-c" "echo \"hi\""; }
    Mod+X { spawn-sh "echo hello | cat"; }
}
"""


def _walk_widgets(root: Gtk.Widget):
    yield root
    if isinstance(root, Adw.PreferencesGroup):
        # AdwPreferencesGroup does not expose rows via get_first_child directly;
        # walk its internal widget tree.
        pass
    child = root.get_first_child()
    while child is not None:
        yield from _walk_widgets(child)
        child = child.get_next_sibling()


def _has_display() -> bool:
    Gtk.init_check()
    return Gdk.Display.get_default() is not None


class TestMockKdlValidation(unittest.TestCase):
    def test_mock_full_kdl_validates_with_niri(self):
        _niri_validate(MOCK_FULL_KDL)

    def test_mock_full_kdl_roundtrips_through_kdl_parser(self):
        nodes = parse_kdl(MOCK_FULL_KDL)
        out = write_kdl(nodes)
        _niri_validate(out)

    def test_all_135_bind_actions_validate_with_niri(self):
        # Verify every action in NIRI_ACTIONS is accepted by niri validate.
        # Actions that require an argument get a valid dummy argument.
        dummy_args = {
            "focus-column": "1",
            "focus-window-in-column": "1",
            "move-column-to-index": "1",
            "set-column-display": '"tabbed"',
            "focus-workspace": "1",
            "move-column-to-workspace": "1",
            "move-window-to-workspace": "1",
            "move-workspace-to-index": "1",
            "set-workspace-name": '"work"',
            "focus-monitor": '"eDP-1"',
            "move-column-to-monitor": '"eDP-1"',
            "move-window-to-monitor": '"eDP-1"',
            "move-workspace-to-monitor": '"eDP-1"',
            "set-column-width": '"50%"',
            "set-window-width": '"50%"',
            "set-window-height": '"50%"',
            "switch-layout": '"next"',
            "spawn": '"true"',
            "spawn-sh": '"true"',
        }
        key_letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
        mod_names = ("Ctrl", "Shift", "Alt", "Mod5")
        lines = ["binds {"]
        for idx, action in enumerate(bindings.NIRI_ACTIONS):
            arg = dummy_args.get(action, "")
            m_parts = ["Mod"] + [
                name for bit, name in enumerate(mod_names) if idx & (1 << bit)
            ]
            keysym = "+".join(m_parts + [key_letters[idx // 16]])
            body = f"{action} {arg}".strip()
            lines.append(f"    {keysym} {{ {body}; }}")
        lines.append("}")
        _niri_validate("\n".join(lines) + "\n")


class TestMockKdlEndToEnd(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not _has_display():
            raise unittest.SkipTest("GTK display not available")
        Adw.init()

    def test_build_all_pages_on_mock_full_kdl(self):
        nodes = parse_kdl(MOCK_FULL_KDL)
        win = _DummyWindow(nodes)
        win.app_state.is_multi_file = False
        win.app_state.source_files = set()

        with (
            patch("nirimod.niri_ipc.has_touchpad", return_value=True),
            patch(
                "nirimod.niri_ipc.get_outputs",
                side_effect=lambda cb: cb(
                    [
                        {
                            "name": "eDP-1",
                            "modes": [
                                {"width": 1920, "height": 1080, "refresh_rate": 60000}
                            ],
                            "current_mode": 0,
                            "logical": {
                                "x": 0,
                                "y": 0,
                                "width": 1280,
                                "height": 720,
                                "scale": 1.5,
                                "transform": "normal",
                            },
                        }
                    ]
                ),
            ),
        ):
            pages = [
                animations.AnimationsPage(win),
                appearance.AppearancePage(win),
                bindings.BindingsPage(win),
                environment.EnvironmentPage(win),
                gestures.GesturesPage(win),
                input_page.InputPage(win),
                layout.LayoutPage(win),
                outputs.OutputsPage(win),
                raw_config.RawConfigPage(win),
                recent_windows.RecentWindowsPage(win),
                startup.StartupPage(win),
                switch_events.SwitchEventsPage(win),
                window_rules.WindowRulesPage(win),
                workspaces.WorkspacesPage(win),
            ]
            for page in pages:
                widget = page.build()
                self.assertIsNotNone(widget)
                page.refresh()

        # Verify building & refreshing didn't break KDL validity
        _niri_validate(write_kdl(nodes))

    def test_animations_covers_26_04_and_omits_invalid_overview_screenshot(self):
        anim_keys = [k for _, grp in animations.ANIM_GROUPS for k, _, _ in grp]
        self.assertNotIn("overview-screenshot", anim_keys)
        self.assertIn("recent-windows-close", anim_keys)
        self.assertIn("exit-confirmation-open-close", anim_keys)

        src = (
            "animations {\n"
            '    window-open {\n        duration-ms 150\n        curve "ease-out-expo"\n    }\n'
            "    recent-windows-close {\n        off\n    }\n"
            "}\n"
        )
        nodes = parse_kdl(src)
        win = _DummyWindow(nodes)
        page = animations.AnimationsPage(win)
        w = page.build()
        labels = [
            lbl.get_label() for lbl in _walk_widgets(w) if isinstance(lbl, Gtk.Label)
        ]
        self.assertIn("ease-out-expo", labels)

        page._set_anim_enabled("recent-windows-close", True)
        page._set_anim_enabled("exit-confirmation-open-close", False)
        page._apply_bezier_to_anim("window-close")
        out = write_kdl(nodes)
        _niri_validate(out)
        self.assertIn("exit-confirmation-open-close", out)
        self.assertIn("cubic-bezier", out)

    def test_gestures_screenshot_path_null_and_layout_neg_struts_and_bg_clear(self):
        nodes = parse_kdl(
            'screenshot-path null\nlayout {\n    background-color "#123456"\n}\n'
        )
        win = _DummyWindow(nodes)

        gp = gestures.GesturesPage(win)
        gw = gp.build()
        ss_switch = next(
            w
            for w in _walk_widgets(gw)
            if isinstance(w, Adw.SwitchRow)
            and w.get_title() == "Save Screenshots to Disk"
        )
        ss_entry = next(
            w
            for w in _walk_widgets(gw)
            if isinstance(w, Adw.EntryRow)
            and w.get_title() == "Save Path (strftime format)"
        )
        self.assertFalse(ss_switch.get_active())
        self.assertFalse(ss_entry.get_sensitive())
        self.assertNotEqual(ss_entry.get_text(), "None")

        # Toggle screenshot saving back on and off
        ss_switch.set_active(True)
        self.assertTrue(ss_entry.get_sensitive())
        _niri_validate(write_kdl(nodes))
        ss_switch.set_active(False)
        self.assertIn("screenshot-path null", write_kdl(nodes))
        _niri_validate(write_kdl(nodes))

        lp = layout.LayoutPage(win)
        lp.build()
        lp._set_or_clear_layout_bg("")
        lp._set_strut("left", -16)
        out = write_kdl(nodes)
        self.assertNotIn("background-color", out)
        self.assertIn("left -16", out)
        _niri_validate(out)

    def test_input_xkb_file_and_trackpoint_scroll_button(self):
        nodes = parse_kdl("input {\n}\n")
        win = _DummyWindow(nodes)
        ip = input_page.InputPage(win)
        with patch("nirimod.niri_ipc.has_touchpad", return_value=True):
            ip.build()
        ip._set_xkb("file", "~/.config/keymap.xkb")
        ip._set_tr("scroll-button", 273)
        ip._set_tr_flag("scroll-button-lock", True)
        out = write_kdl(nodes)
        _niri_validate(out)
        self.assertIn('file "~/.config/keymap.xkb"', out)
        self.assertIn("scroll-button 273", out)
        self.assertIn("scroll-button-lock", out)

    def test_recent_windows_rejects_no_modifier_and_duplicate_binds(self):
        nodes = parse_kdl(
            "recent-windows {\n    binds {\n        Alt+Tab { next-window; }\n    }\n}\n"
        )
        win = _DummyWindow(nodes)
        page = recent_windows.RecentWindowsPage(win)
        page.build()

        for bad_key in ("Tab", "Alt+Tab"):
            presented: list[Adw.Dialog] = []
            with patch.object(
                Adw.Dialog, "present", lambda self, *_, p=presented: p.append(self)
            ):
                page._show_add_dialog()
            widgets = list(_walk_widgets(presented[0].get_child()))
            key_row = next(w for w in widgets if isinstance(w, Adw.EntryRow))
            banner = next(w for w in widgets if isinstance(w, Adw.Banner))
            add_btn = next(
                w
                for w in widgets
                if isinstance(w, Gtk.Button) and w.get_label() == "Add"
            )
            key_row.set_text(bad_key)
            add_btn.emit("clicked")
            self.assertTrue(banner.get_revealed())

        self.assertEqual(len(page._binds_node().children), 1)
        _niri_validate(write_kdl(nodes))

    def test_multifile_includes_optional_comments_and_unmanaged_blocks_validate(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg_dir = os.path.join(tmp, "niri")
            os.makedirs(cfg_dir)
            main_path = os.path.join(cfg_dir, "config.kdl")
            rules_path = os.path.join(cfg_dir, "rules.kdl")

            with open(rules_path, "w") as f:
                f.write(
                    "// Included rules\n"
                    "window-rule {\n"
                    '    match app-id="firefox"\n'
                    "    open-maximized-to-edges true\n"
                    "}\n"
                )
            with open(main_path, "w") as f:
                f.write(
                    "// Main config\n"
                    'include optional=true "missing-optional.kdl"\n'
                    'include "rules.kdl"\n'
                    '/-output "NOPE-1" {\n    off\n}\n'
                    'output "eDP-1" {\n'
                    '    mode custom=true "1920x1080@60"\n'
                    "    hot-corners {\n        top-right\n    }\n"
                    "    layout {\n        gaps 8\n    }\n"
                    "}\n"
                    'workspace "dev" {\n'
                    '    open-on-output "eDP-1"\n'
                    "    layout {\n        gaps 24\n    }\n"
                    "}\n"
                    'spawn-at-startup "waybar"\n'
                    'environment {\n    WAYLAND_DISPLAY "wayland-1"\n}\n'
                )

            set_paths(main_path, os.path.join(tmp, "backups"))
            try:
                nodes, slots = load_niri_config_multi()
                win = _DummyWindow(nodes)

                op = outputs.OutputsPage(win)
                op._outputs = []
                op._set_output_flag("eDP-1", "focus-at-startup", True)

                wp = workspaces.WorkspacesPage(win)
                with patch(
                    "nirimod.niri_ipc.get_outputs",
                    side_effect=lambda cb: cb([{"name": "eDP-1"}]),
                ):
                    wp.build()
                wp._rename_ws(0, "coding")

                ep = environment.EnvironmentPage(win)
                ep.build()
                ep._get_env_node().children.append(KdlNode("EDITOR", args=["nvim"]))

                sp = startup.StartupPage(win)
                sp.build()
                sp._nodes.append(KdlNode("spawn-sh-at-startup", args=["echo ready"]))

                save_niri_config_multi(nodes, slots)

                # Validate the multi-file config on disk with real niri validate
                res = subprocess.run(
                    [shutil.which("niri"), "validate", "-c", main_path],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(
                    res.returncode, 0, msg=f"niri validate failed:\n{res.stderr}"
                )

                with open(main_path) as mf:
                    main_text = mf.read()
                self.assertIn('include "missing-optional.kdl" optional=true', main_text)
                self.assertIn('mode "1920x1080@60" custom=true', main_text)
                self.assertIn("hot-corners", main_text)
                self.assertIn("focus-at-startup", main_text)
                self.assertIn('workspace "coding"', main_text)
                self.assertIn("gaps 24", main_text)
            finally:
                set_paths(None, None)

    def test_layout_gestures_and_appearance_mutations_validate(self):
        nodes = parse_kdl("")
        win = _DummyWindow(nodes)

        lp = layout.LayoutPage(win)
        lw = lp.build()
        switches = {
            w.get_title(): w for w in _walk_widgets(lw) if isinstance(w, Adw.SwitchRow)
        }
        switches["Always Center Single Column"].set_active(True)
        switches["Empty Workspace Above First"].set_active(True)
        switches["Hide When Single Tab"].set_active(True)
        switches["Place Within Column"].set_active(True)
        lp._add_height_row(
            next(w for w in _walk_widgets(lw) if isinstance(w, Adw.PreferencesGroup)),
            "fixed",
            900,
            save=True,
        )
        lp._set_at(("layout", "tab-indicator"), "active-color", "#ff00ff")
        lp._set_at(("layout", "insert-hint"), "color", "#ffc87f80")

        gp = gestures.GesturesPage(win)
        gw = gp.build()
        g_switches = {
            w.get_title(): w for w in _walk_widgets(gw) if isinstance(w, Adw.SwitchRow)
        }
        g_switches["Hide Unbound Actions"].set_active(True)
        g_switches["Disable Primary Selection"].set_active(True)
        g_switches["Hide Config Error Notification"].set_active(True)
        g_switches["Xwayland Satellite"].set_active(False)
        gp._set_at(("overview",), "zoom", 0.35)
        gp._set_at(("overview",), "backdrop-color", "#1a1a1a")
        gp._set_at(("gestures", "dnd-edge-view-scroll"), "trigger-width", 45)
        gp._set_at(("gestures", "dnd-edge-workspace-switch"), "trigger-height", 60)

        ap = appearance.AppearancePage(win)
        ap.build()
        ap._set_layout_border("focus-ring", "urgent-color", "#cc0000")
        ap._set_layout_border("border", "urgent-color", "#990000")

        out = write_kdl(nodes)
        _niri_validate(out)
        self.assertIn("always-center-single-column", out)
        self.assertIn("empty-workspace-above-first", out)
        self.assertIn("preset-window-heights", out)
        self.assertIn("fixed 900", out)
        self.assertIn("hide-not-bound", out)
        self.assertIn("disable-primary", out)
        self.assertIn("disable-failed", out)
        self.assertIn('urgent-color "#cc0000"', out)

    def test_window_rules_preserves_float_scroll_factor_and_unmanaged_children(self):
        src = (
            "window-rule {\n"
            '    match app-id="firefox" is-urgent=true\n'
            '    match title="Popup"\n'
            '    exclude title="Private"\n'
            "    exclude is-floating=true\n"
            "    scroll-factor 0.75\n"
            "    shadow { on; }\n"
            "    popups { opacity 0.5; }\n"
            "    background-effect { xray true; blur true; noise 0.05; }\n"
            "}\n"
        )
        nodes = parse_kdl(src)
        win = _DummyWindow(nodes)
        page = window_rules.WindowRulesPage(win)
        page.build()

        presented: list[Adw.Dialog] = []
        with patch.object(
            Adw.Dialog, "present", lambda self, *_: presented.append(self)
        ):
            page._on_edit(0)
        self.assertEqual(len(presented), 1)
        dialog = presented[0]
        save_btn = next(
            w
            for w in _walk_widgets(dialog.get_child())
            if isinstance(w, Gtk.Button) and w.get_label() == "Save Rule"
        )
        save_btn.emit("clicked")

        out = write_kdl(nodes)
        _niri_validate(out)
        reparsed = parse_kdl(out)[0]
        self.assertAlmostEqual(reparsed.child_arg("scroll-factor"), 0.75)
        matches = reparsed.get_children("match")
        self.assertEqual(len(matches), 2)
        self.assertTrue(any(m.props.get("is-urgent") is True for m in matches))
        self.assertTrue(any(m.props.get("title") == "Popup" for m in matches))
        excludes = reparsed.get_children("exclude")
        self.assertEqual(len(excludes), 2)
        self.assertTrue(any(e.props.get("title") == "Private" for e in excludes))
        self.assertTrue(any(e.props.get("is-floating") is True for e in excludes))
        self.assertIsNotNone(reparsed.get_child("shadow"))
        self.assertIsNotNone(reparsed.get_child("popups"))
        be = reparsed.get_child("background-effect")
        self.assertEqual([c.name for c in be.children], ["blur", "xray", "noise"])

    def test_window_rules_preserves_unknown_match_and_exclude_props(self):
        src = (
            "window-rule {\n"
            '    match app-id="firefox" custom-prop="keep"\n'
            '    exclude title="Private" custom-exc="keep2"\n'
            "}\n"
        )
        nodes = parse_kdl(src)
        win = _DummyWindow(nodes)
        page = window_rules.WindowRulesPage(win)
        page.build()

        presented: list[Adw.Dialog] = []
        with patch.object(
            Adw.Dialog, "present", lambda self, *_: presented.append(self)
        ):
            page._on_edit(0)
        save_btn = next(
            w
            for w in _walk_widgets(presented[0].get_child())
            if isinstance(w, Gtk.Button) and w.get_label() == "Save Rule"
        )
        save_btn.emit("clicked")

        reparsed = parse_kdl(write_kdl(nodes))[0]
        self.assertEqual(reparsed.get_child("match").props.get("custom-prop"), "keep")
        self.assertEqual(reparsed.get_child("exclude").props.get("custom-exc"), "keep2")

    def test_layer_rule_preserves_at_startup_only_match_and_layer_summary(self):
        src = (
            "layer-rule {\n"
            "    match at-startup=true\n"
            "    baba-is-float true\n"
            "    background-effect { xray true; }\n"
            "    popups { opacity 0.8; }\n"
            "}\n"
            "layer-rule {\n"
            '    match layer="overlay"\n'
            "    baba-is-float true\n"
            "}\n"
        )
        nodes = parse_kdl(src)
        title0, _ = window_rules._layer_rule_summary(nodes[0])
        title1, _ = window_rules._layer_rule_summary(nodes[1])
        self.assertIn("at-startup", title0)
        self.assertIn("layer: overlay", title1)

        win = _DummyWindow(nodes)
        page = window_rules.WindowRulesPage(win)
        page.build()

        presented: list[Adw.Dialog] = []
        with patch.object(
            Adw.Dialog, "present", lambda self, *_: presented.append(self)
        ):
            page._on_edit_layer(0)
        dialog = presented[0]
        save_btn = next(
            w
            for w in _walk_widgets(dialog.get_child())
            if isinstance(w, Gtk.Button) and w.get_label() == "Save Rule"
        )
        save_btn.emit("clicked")

        out = write_kdl(nodes)
        _niri_validate(out)
        reparsed = parse_kdl(out)[0]
        m = reparsed.get_child("match")
        self.assertIsNotNone(m)
        self.assertIs(m.props.get("at-startup"), True)
        self.assertIsNotNone(reparsed.get_child("popups"))
        self.assertIsNotNone(reparsed.get_child("background-effect"))

    def test_bindings_tokenization_and_dialog_roundtrip(self):
        # Quoted spaces in prop values and escaped quotes in spawn args
        args, props = bindings.parse_action_args_and_props(
            "screenshot", 'show-pointer=false label="hello world"'
        )
        self.assertEqual(args, [])
        self.assertEqual(props, {"show-pointer": False, "label": "hello world"})

        args, props = bindings.parse_action_args_and_props(
            "spawn", 'sh -c "echo \\"hi\\""'
        )
        self.assertEqual(args, ["sh", "-c", 'echo "hi"'])
        self.assertEqual(props, {})

        # Quoted vs unquoted workspace index
        args_num, _ = bindings.parse_action_args_and_props("focus-workspace", "2")
        args_str, _ = bindings.parse_action_args_and_props("focus-workspace", '"2"')
        self.assertEqual(args_num, [2])
        self.assertEqual(args_str, ["2"])

        # Unknown future action, non-numeric cooldown-ms, hide-overlay sensitivity,
        # and card display of action_props
        src = (
            "binds {\n"
            '    Mod+K cooldown-ms=200 allow-inhibiting=false hotkey-overlay-title=null { future-niri-action "arg1" flag=true; }\n'
            '    Mod+S cooldown-ms="bad" { screenshot show-pointer=false; }\n'
            "}\n"
        )
        nodes = parse_kdl(src)
        win = _DummyWindow(nodes)
        page = bindings.BindingsPage(win)
        page.build()

        card = page._make_bind_card(page._binds[1], 1)
        card_labels = [
            w.get_label() for w in _walk_widgets(card) if isinstance(w, Gtk.Label)
        ]
        self.assertIn("screenshot show-pointer=false", card_labels)

        presented: list[Adw.Dialog] = []
        with patch.object(
            Adw.Dialog, "present", lambda self, *_: presented.append(self)
        ):
            page._on_edit_clicked(0)
        dialog = presented[0]
        widgets = list(_walk_widgets(dialog.get_child()))
        overlay_row = next(
            w
            for w in widgets
            if isinstance(w, Adw.EntryRow) and "Hotkey Overlay Title" in w.get_title()
        )
        hide_row = next(
            w
            for w in widgets
            if isinstance(w, Adw.SwitchRow)
            and w.get_title() == "Hide from Hotkey Overlay"
        )
        self.assertFalse(overlay_row.get_sensitive())
        hide_row.set_active(False)
        self.assertTrue(overlay_row.get_sensitive())
        hide_row.set_active(True)
        self.assertFalse(overlay_row.get_sensitive())

        save_btn = next(
            w for w in widgets if isinstance(w, Gtk.Button) and w.get_label() == "Save"
        )
        save_btn.emit("clicked")

        # Opening bind with non-numeric cooldown-ms shouldn't crash
        presented.clear()
        with patch.object(
            Adw.Dialog, "present", lambda self, *_: presented.append(self)
        ):
            page._on_edit_clicked(1)
        self.assertEqual(len(presented), 1)
        save_btn2 = next(
            w
            for w in _walk_widgets(presented[0].get_child())
            if isinstance(w, Gtk.Button) and w.get_label() == "Save"
        )
        save_btn2.emit("clicked")

        out = write_kdl(nodes)
        self.assertIn("future-niri-action", out)
        self.assertIn("cooldown-ms=200", out)
        self.assertIn("allow-inhibiting=false", out)
        self.assertIn("hotkey-overlay-title=null", out)
        self.assertIn("flag=true", out)
        self.assertIn("screenshot show-pointer=false", out)

    def test_input_warp_mode_sensitivity_and_no_duplicate_mouse_lock(self):
        nodes = parse_kdl("input {\n}\n")
        win = _DummyWindow(nodes)
        page = input_page.InputPage(win)
        with patch("nirimod.niri_ipc.has_touchpad", return_value=True):
            widget = page.build()

        self.assertFalse(page._wmode_row.get_sensitive())
        page._toggle_warp_mouse(True)
        self.assertTrue(page._wmode_row.get_sensitive())
        page._wmode_row.set_selected(1)
        out = write_kdl(nodes)
        _niri_validate(out)
        self.assertIn('mode="center-xy"', out)

        page._toggle_warp_mouse(False)
        self.assertFalse(page._wmode_row.get_sensitive())
        # Should not have recreated warp-mouse-to-focus
        self.assertIsNone(nodes[0].get_child("warp-mouse-to-focus"))

        # Ensure Mouse Scroll Button Lock appears only once (under Mouse, not Extras)
        titles = [
            w.get_title() for w in _walk_widgets(widget) if isinstance(w, Adw.SwitchRow)
        ]
        self.assertNotIn("Mouse Scroll Button Lock", titles)

    def test_outputs_vrr_on_demand_sensitivity_and_mutations(self):
        nodes = parse_kdl('output "eDP-1" {\n    scale 1.0\n}\n')
        win = _DummyWindow(nodes)
        fake_outputs = [
            {
                "name": "eDP-1",
                "modes": [{"width": 1920, "height": 1080, "refresh_rate": 60000}],
                "current_mode": 0,
                "logical": {
                    "x": 0,
                    "y": 0,
                    "width": 1920,
                    "height": 1080,
                    "scale": 1.0,
                    "transform": "normal",
                },
            }
        ]
        with patch(
            "nirimod.niri_ipc.get_outputs", side_effect=lambda cb: cb(fake_outputs)
        ):
            page = outputs.OutputsPage(win)
            widget = page.build()

        switches = {
            w.get_title(): w
            for w in _walk_widgets(widget)
            if isinstance(w, Adw.SwitchRow)
        }
        vrr_row = switches["Variable Refresh Rate (VRR)"]
        demand_row = switches["VRR Only On Demand"]
        focus_row = switches["Focus at Startup"]

        self.assertFalse(demand_row.get_sensitive())
        vrr_row.set_active(True)
        self.assertTrue(demand_row.get_sensitive())
        demand_row.set_active(True)
        focus_row.set_active(True)
        page._set_output_backdrop("eDP-1", "#002200")

        out = write_kdl(nodes)
        _niri_validate(out)
        self.assertIn("variable-refresh-rate on-demand=true", out)
        self.assertIn("focus-at-startup", out)
        self.assertIn('backdrop-color "#002200"', out)

        vrr_row.set_active(False)
        self.assertFalse(demand_row.get_sensitive())
        self.assertFalse(demand_row.get_active())

    def test_switch_events_apply_and_clear_without_empty_block(self):
        nodes = parse_kdl("")
        win = _DummyWindow(nodes)
        page = switch_events.SwitchEventsPage(win)
        page.build()

        # Clearing an unset event should not create an empty switch-events {} block
        page._apply("lid-close", "")
        self.assertEqual(nodes, [])

        page._apply("lid-close", 'notify-send "Lid closed"')
        page._apply("tablet-mode-on", 'bash -c "echo tablet on"')
        out = write_kdl(nodes)
        _niri_validate(out)
        self.assertIn('lid-close { spawn "notify-send" "Lid closed"; }', out)
        self.assertIn('tablet-mode-on { spawn "bash" "-c" "echo tablet on"; }', out)

    def test_recent_windows_customize_add_delete_and_validate(self):
        nodes = parse_kdl("")
        win = _DummyWindow(nodes)
        page = recent_windows.RecentWindowsPage(win)
        page.build()

        page._customize()
        out = write_kdl(nodes)
        _niri_validate(out)
        self.assertIn("Alt+Tab { next-window; }", out)
        self.assertIn('Alt+grave { next-window filter="app-id"; }', out)

        # Delete one bind and add a custom one via dialog
        binds_node = page._binds_node()
        page._delete_bind(binds_node.children[0])

        presented: list[Adw.Dialog] = []
        with patch.object(
            Adw.Dialog, "present", lambda self, *_: presented.append(self)
        ):
            page._show_add_dialog()
        dialog = presented[0]
        widgets = list(_walk_widgets(dialog.get_child()))
        key_row = next(w for w in widgets if isinstance(w, Adw.EntryRow))
        key_row.set_text("Mod+A")
        filter_row = next(w for w in widgets if isinstance(w, Adw.SwitchRow))
        filter_row.set_active(True)
        scope_row = next(
            w
            for w in widgets
            if isinstance(w, Adw.ComboRow) and w.get_title() == "Pre-selected Scope"
        )
        scope_row.set_selected(2)  # "output"
        add_btn = next(
            w for w in widgets if isinstance(w, Gtk.Button) and w.get_label() == "Add"
        )
        add_btn.emit("clicked")

        out = write_kdl(nodes)
        _niri_validate(out)
        self.assertIn('Mod+A { next-window filter="app-id" scope="output"; }', out)

    def test_niri_bundled_default_config_loads_and_validates(self):
        default_cfg = "/nix/store/9fkk8bdvzkvvw50kl1ag3rhazmpb2d8s-niri-26.04-doc/share/doc/niri/default-config.kdl"
        if not os.path.exists(default_cfg):
            pytest.skip("bundled default-config.kdl not present")
        with open(default_cfg) as f:
            src = f.read()
        nodes = parse_kdl(src)
        win = _DummyWindow(nodes)
        with (
            patch("nirimod.niri_ipc.has_touchpad", return_value=True),
            patch("nirimod.niri_ipc.get_outputs", return_value=[]),
        ):
            for cls in (
                appearance.AppearancePage,
                bindings.BindingsPage,
                gestures.GesturesPage,
                input_page.InputPage,
                layout.LayoutPage,
                outputs.OutputsPage,
                recent_windows.RecentWindowsPage,
                switch_events.SwitchEventsPage,
                window_rules.WindowRulesPage,
            ):
                cls(win).build()
        _niri_validate(write_kdl(nodes))
