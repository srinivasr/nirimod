"""Tests for window-rule editor serialization helpers."""

from __future__ import annotations

import unittest
import pytest

pytest.importorskip("gi")

from nirimod.column_display import (
    COLUMN_DISPLAY_RULE_LABELS,
    column_display_rule_index,
)
from nirimod.kdl_parser import KdlNode, write_kdl
from nirimod.pages.window_rules import (
    CUSTOM_FLOATING_POSITION_INDEX,
    DEFAULT_FLOATING_POSITION_RELATIVE_TO,
    FLOATING_POSITION_CUSTOM_FIELD_LABELS,
    FLOATING_POSITION_LOCATION_LABELS,
    SCREENCAST_BLOCK_KEY,
    SIZE_PERCENT_PRESETS,
    _bool_action_active,
    _bool_action_node,
    _column_display_setting,
    _floating_position_location_index,
    _floating_position_setting,
    _make_column_display_node,
    _make_floating_position_node,
    _make_size_node,
    _rule_summary,
    _tri_state_node,
    _window_size_setting,
)


class TestWindowRuleActions(unittest.TestCase):
    def test_screencast_block_action_writes_valid_niri_syntax(self):
        node = _bool_action_node(SCREENCAST_BLOCK_KEY)
        out = write_kdl([KdlNode("window-rule", children=[node])])

        self.assertIn('block-out-from "screencast"', out)
        self.assertNotIn("block-out-from-screencast", out)

    def test_screencast_block_action_reads_current_syntax(self):
        rule = KdlNode(
            "window-rule", children=[KdlNode("block-out-from", args=["screencast"])]
        )

        self.assertTrue(_bool_action_active(rule, SCREENCAST_BLOCK_KEY))

    def test_screencast_block_action_reads_legacy_syntax(self):
        rule = KdlNode(
            "window-rule", children=[KdlNode("block-out-from-screencast", args=[True])]
        )

        self.assertTrue(_bool_action_active(rule, SCREENCAST_BLOCK_KEY))

    def test_bool_action_active_respects_false_argument(self):
        rule_false = KdlNode(
            "layer-rule", children=[KdlNode("place-within-backdrop", args=[False])]
        )
        rule_true = KdlNode(
            "layer-rule", children=[KdlNode("place-within-backdrop", args=[True])]
        )
        rule_bare = KdlNode("layer-rule", children=[KdlNode("place-within-backdrop")])
        self.assertFalse(_bool_action_active(rule_false, "place-within-backdrop"))
        self.assertTrue(_bool_action_active(rule_true, "place-within-backdrop"))
        self.assertTrue(_bool_action_active(rule_bare, "place-within-backdrop"))
        self.assertIsNone(_tri_state_node("place-within-backdrop", 0))
        self.assertEqual(_tri_state_node("place-within-backdrop", 1).args, [True])
        self.assertEqual(_tri_state_node("place-within-backdrop", 2).args, [False])

    def test_window_rule_size_default_writes_no_override(self):
        self.assertIsNone(_make_size_node("default-column-width", "default", None))
        self.assertIsNone(_make_size_node("default-window-height", "default", None))

    def test_window_rule_size_presets_include_full_size(self):
        self.assertIn(("100%", 1.0), SIZE_PERCENT_PRESETS)

    def test_window_rule_width_preset_writes_proportion_node(self):
        node = _make_size_node("default-column-width", "proportion", 0.25)
        out = write_kdl([KdlNode("window-rule", children=[node])])

        self.assertIn("default-column-width", out)
        self.assertIn("proportion 0.25", out)
        self.assertNotIn("default-column-width 0.25", out)

    def test_window_rule_height_preset_writes_proportion_node(self):
        node = _make_size_node("default-window-height", "proportion", 1.0)
        out = write_kdl([KdlNode("window-rule", children=[node])])

        self.assertIn("default-window-height", out)
        self.assertIn("proportion 1.0", out)
        self.assertNotIn("default-window-height 1.0", out)

    def test_window_rule_size_reads_nested_fixed_value(self):
        rule = KdlNode(
            "window-rule",
            children=[
                KdlNode(
                    "default-window-height",
                    children=[KdlNode("fixed", args=[270])],
                )
            ],
        )

        self.assertEqual(
            _window_size_setting(rule, "default-window-height"),
            ("fixed", 270),
        )

    def test_window_rule_size_reads_legacy_direct_fixed_value(self):
        rule = KdlNode(
            "window-rule",
            children=[KdlNode("default-window-height", args=[270])],
        )

        self.assertEqual(
            _window_size_setting(rule, "default-window-height"),
            ("fixed", 270),
        )

    def test_floating_position_default_writes_no_override(self):
        self.assertIsNone(
            _make_floating_position_node(
                False, 0, 0, DEFAULT_FLOATING_POSITION_RELATIVE_TO
            )
        )

    def test_column_display_default_writes_no_override(self):
        self.assertIsNone(_make_column_display_node(0))
        self.assertIsNone(_make_column_display_node(99))

    def test_column_display_reads_tabbed_rule(self):
        rule = KdlNode(
            "window-rule",
            children=[KdlNode("default-column-display", args=["tabbed"])],
        )

        self.assertEqual(_column_display_setting(rule), "tabbed")
        self.assertEqual(
            column_display_rule_index(_column_display_setting(rule)),
            COLUMN_DISPLAY_RULE_LABELS.index("Tabbed"),
        )

    def test_column_display_writes_valid_niri_syntax(self):
        node = _make_column_display_node(COLUMN_DISPLAY_RULE_LABELS.index("Tabbed"))
        out = write_kdl([KdlNode("window-rule", children=[node])])

        self.assertIn('default-column-display "tabbed"', out)
        self.assertNotIn("default-column-display tabbed", out)

    def test_rule_summary_shows_column_display_value(self):
        rule = KdlNode(
            "window-rule",
            children=[
                KdlNode("match", props={"app-id": "org.example.App"}),
                KdlNode("default-column-display", args=["tabbed"]),
            ],
        )

        _, subtitle = _rule_summary(rule)

        self.assertIn("column display tabbed", subtitle)

    def test_floating_position_locations_are_edges_plus_custom(self):
        self.assertEqual(
            FLOATING_POSITION_LOCATION_LABELS,
            ["Top", "Bottom", "Left", "Right", "Custom"],
        )

    def test_floating_position_custom_fields_are_offsets_only(self):
        self.assertEqual(
            FLOATING_POSITION_CUSTOM_FIELD_LABELS,
            ["X Offset (px)", "Y Offset (px)"],
        )

    def test_floating_position_edge_locations_use_zero_offsets(self):
        self.assertEqual(
            _floating_position_location_index(0, 0, "right"),
            FLOATING_POSITION_LOCATION_LABELS.index("Right"),
        )

    def test_floating_position_edge_offsets_are_custom(self):
        self.assertEqual(
            _floating_position_location_index(20, 0, "right"),
            CUSTOM_FLOATING_POSITION_INDEX,
        )

    def test_floating_position_custom_location_is_for_non_edge_anchors(self):
        self.assertEqual(
            _floating_position_location_index(12, 34, "bottom-right"),
            CUSTOM_FLOATING_POSITION_INDEX,
        )

    def test_floating_position_writes_anchor_properties(self):
        node = _make_floating_position_node(True, 0, 0, "right")
        out = write_kdl([KdlNode("window-rule", children=[node])])

        self.assertIn(
            'default-floating-position x=0 y=0 relative-to="right"',
            out,
        )

    def test_floating_position_writes_custom_offset(self):
        node = _make_floating_position_node(True, 12, 34, "right")
        out = write_kdl([KdlNode("window-rule", children=[node])])

        self.assertIn(
            'default-floating-position x=12 y=34 relative-to="right"',
            out,
        )

    def test_floating_position_reads_existing_anchor(self):
        rule = KdlNode(
            "window-rule",
            children=[
                KdlNode(
                    "default-floating-position",
                    props={"x": 12, "y": 34, "relative-to": "bottom-right"},
                )
            ],
        )

        self.assertEqual(
            _floating_position_setting(rule),
            (True, 12, 34, "bottom-right"),
        )

    def test_exclude_block_reads_and_writes(self):
        exc = KdlNode("exclude", props={"app-id": "kitty", "is-floating": True})
        rule = KdlNode("window-rule", children=[exc])
        out = write_kdl([rule])
        self.assertIn("exclude ", out)
        self.assertIn('app-id="kitty"', out)
        self.assertIn("is-floating=true", out)


if __name__ == "__main__":
    unittest.main()


class TestRuleEditorPreservation(unittest.TestCase):
    def _rule(self, src: str) -> KdlNode:
        from nirimod.kdl_parser import parse_kdl

        return parse_kdl(src)[0]

    def test_unmanaged_children_survive_edit(self):
        from nirimod.pages.window_rules import (
            _WINDOW_RULE_EDITOR_CHILDREN,
            _carry_over_children,
        )

        rule = self._rule(
            "window-rule {\n"
            '    match app-id="a"\n'
            '    match app-id="b"\n'
            "    opacity 0.9\n"
            "    shadow { on; }\n"
            "    popups { opacity 0.5; }\n"
            "    scroll-factor 2.0\n"
            "}\n"
        )
        kept = [
            c.name for c in _carry_over_children(rule, _WINDOW_RULE_EDITOR_CHILDREN)
        ]
        self.assertEqual(kept, ["match", "shadow", "popups"])

    def test_new_properties_are_editor_managed(self):
        from nirimod.pages.window_rules import (
            BOOL_MATCH_LABELS,
            NUM_ACTION_LABELS,
            TRI_STATE_ACTION_LABELS,
        )

        for key in ("is-urgent", "is-window-cast-target", "is-active-in-column"):
            self.assertIn(key, BOOL_MATCH_LABELS)
        for key in ("baba-is-float", "tiled-state", "variable-refresh-rate"):
            self.assertIn(key, TRI_STATE_ACTION_LABELS)
        self.assertIn("scroll-factor", NUM_ACTION_LABELS)

    def test_merge_blur_keeps_other_effects(self):
        from nirimod.pages.window_rules import _merge_blur

        effect = self._rule("background-effect {\n    xray true\n    noise 0.1\n}\n")
        merged = _merge_blur(effect, True)
        self.assertEqual([c.name for c in merged.children], ["blur", "xray", "noise"])
        merged = _merge_blur(merged, False)
        self.assertEqual([c.name for c in merged.children], ["xray", "noise"])

    def test_merge_blur_drops_empty_effect(self):
        from nirimod.pages.window_rules import _merge_blur

        self.assertIsNone(_merge_blur(None, False))
        effect = self._rule("background-effect {\n    blur true\n}\n")
        self.assertIsNone(_merge_blur(effect, False))
