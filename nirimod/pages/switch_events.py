"""Switch Events page — run commands on lid and tablet-mode changes."""

from __future__ import annotations

import shlex

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gtk

from nirimod.kdl_parser import KdlNode, find_or_create
from nirimod.pages.base import BasePage

EVENTS = [
    ("lid-close", "Lid Closed", "Runs when the laptop lid is closed"),
    ("lid-open", "Lid Opened", "Runs when the laptop lid is opened"),
    ("tablet-mode-on", "Tablet Mode On", "Runs when a convertible enters tablet mode"),
    (
        "tablet-mode-off",
        "Tablet Mode Off",
        "Runs when a convertible leaves tablet mode",
    ),
]


def command_to_args(text: str) -> list[str]:
    """Split a shell-style command line into spawn arguments."""
    try:
        return shlex.split(text)
    except ValueError:
        return text.split()


def args_to_command(args: list) -> str:
    return " ".join(shlex.quote(str(a)) for a in args)


class SwitchEventsPage(BasePage):
    def build(self) -> Gtk.Widget:
        tb, _, _, content = self._make_toolbar_page("Switch Events")
        self._content = content
        self._build_content()
        return tb

    def _build_content(self):
        grp = Adw.PreferencesGroup(
            title="Switch Events",
            description=(
                "Commands to run when a hardware switch changes. They run even "
                "while the session is locked. Leave empty for no action."
            ),
        )
        node = self._lookup(("switch-events",))
        for name, title, subtitle in EVENTS:
            event = node.get_child(name) if node else None
            action = event.children[0] if event and event.children else None
            row = Adw.EntryRow(title=f"{title} — command")
            row.set_tooltip_text(subtitle)
            row.set_show_apply_button(True)

            if action is not None and action.name != "spawn":
                # Only `spawn` is supported by niri here; show but don't clobber.
                row.set_text(f"{action.name} (unsupported, edit in Raw Config)")
                row.set_editable(False)
            elif action is not None:
                row.set_text(args_to_command(action.args))
            row.connect("apply", lambda r, n=name: self._apply(n, r.get_text()))
            grp.add(row)
        self._content.append(grp)

    def _apply(self, event_name: str, text: str):
        text = text.strip()
        if not text:
            root = self._lookup(("switch-events",))
            existing = root.get_child(event_name) if root else None
            if root is not None and existing is not None:
                root.children.remove(existing)
                self._commit(f"switch-events {event_name}")
            return

        root = find_or_create(self._nodes, "switch-events")
        existing = root.get_child(event_name)

        args = command_to_args(text)
        if existing is None:
            existing = KdlNode(name=event_name)
            existing.leading_trivia = "\n    "
            root.children.append(existing)
        spawn = existing.children[0] if existing.children else None
        if spawn is None or spawn.name != "spawn":
            spawn = KdlNode(name="spawn")
            spawn.leading_trivia = " "
            existing.children = [spawn]
        spawn.args = args
        self._commit(f"switch-events {event_name}")

    def refresh(self):
        for child in list(self._content):
            self._content.remove(child)
        self._build_content()
