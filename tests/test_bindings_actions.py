"""Bind action coverage and bind/action property round-tripping."""

import unittest

import pytest

pytest.importorskip("gi")

from nirimod.kdl_parser import parse_kdl, write_kdl
from nirimod.pages.bindings import (
    NIRI_ACTIONS,
    _parse_binds_from_nodes,
    _write_binds_to_node,
    parse_action_args_and_props,
)


class TestBindActions(unittest.TestCase):
    def test_no_duplicates(self):
        self.assertEqual(len(NIRI_ACTIONS), len(set(NIRI_ACTIONS)))

    def test_recent_niri_actions_present(self):
        for a in (
            "swap-window-left",
            "focus-workspace-previous",
            "switch-layout",
            "set-window-width",
            "move-window-to-floating",
            "suspend",
            "open-overview",
            "center-window",
            "move-column-to-index",
            "do-screen-transition",
            "toggle-window-rule-opacity",
        ):
            self.assertIn(a, NIRI_ACTIONS)

    def test_ipc_only_actions_not_offered(self):
        # niri's config parser rejects these; offering them would write a
        # config that fails to load.
        for a in (
            "focus-window",
            "move-floating-window",
            "toggle-window-urgent",
            "set-window-urgent",
            "unset-window-urgent",
            "stop-cast",
            "load-config-file",
        ):
            self.assertNotIn(a, NIRI_ACTIONS)


class TestBindProps(unittest.TestCase):
    def test_action_props_split_from_args(self):
        args, props = parse_action_args_and_props(
            "screenshot", "show-pointer=false write-to-disk=true"
        )
        self.assertEqual(args, [])
        self.assertEqual(props, {"show-pointer": False, "write-to-disk": True})

    def test_spawn_keeps_equals_args(self):
        args, props = parse_action_args_and_props("spawn", '"foo" "--a=b"')
        self.assertEqual(args, ["foo", "--a=b"])
        self.assertEqual(props, {})

    def test_index_actions_stay_ints(self):
        args, _ = parse_action_args_and_props("move-column-to-index", "3")
        self.assertEqual(args, [3])

    def test_roundtrip_bind_and_action_props(self):
        src = (
            "binds {\n"
            "    Mod+S cooldown-ms=150 hotkey-overlay-title=null { screenshot show-pointer=false; }\n"
            "    Mod+E allow-inhibiting=false { quit skip-confirmation=true; }\n"
            "}\n"
        )
        nodes = parse_kdl(src)
        binds = _parse_binds_from_nodes(nodes)
        self.assertEqual(binds[0]["extra_props"]["cooldown-ms"], 150)
        self.assertIsNone(binds[0]["extra_props"]["hotkey-overlay-title"])
        self.assertEqual(binds[0]["action_props"], {"show-pointer": False})
        self.assertEqual(binds[1]["extra_props"], {"allow-inhibiting": False})
        _write_binds_to_node(binds, next(n for n in nodes if n.name == "binds"))
        out = write_kdl(nodes)
        self.assertIn("cooldown-ms=150", out)
        self.assertIn("hotkey-overlay-title=null", out)
        self.assertIn("show-pointer=false", out)
        self.assertIn("skip-confirmation=true", out)
        self.assertIn("allow-inhibiting=false", out)


if __name__ == "__main__":
    unittest.main()
