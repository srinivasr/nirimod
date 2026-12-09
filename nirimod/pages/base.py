from __future__ import annotations

from typing import TYPE_CHECKING

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
gi.require_version("Adw", "1")
gi.require_version("Gio", "2.0")

from gi.repository import Adw, Gdk, Gio, Gtk

from nirimod.kdl_parser import (
    KdlNode,
    find_or_create,
    remove_child,
    safe_switch_connect,
    set_child_arg,
    set_node_flag,
)

if TYPE_CHECKING:
    from nirimod.window import NiriModWindow


def make_toolbar_page(
    title: str,
    window=None,
) -> tuple[Adw.ToolbarView, Adw.HeaderBar, Gtk.ScrolledWindow, Gtk.Box]:
    tb = Adw.ToolbarView()
    header = Adw.HeaderBar()
    tb.add_top_bar(header)

    # Hamburger menu on the content header (appears next to window close button)
    if window is not None:
        menu = Gio.Menu()
        menu.append("Profiles", "win.open_profiles")
        menu.append("Preferences", "win.open_preferences")
        menu.append("Restore Backup...", "win.reset_config")

        kofi_section = Gio.Menu()
        kofi_section.append("Support on Ko-fi", "win.open_kofi")
        menu.append_section(None, kofi_section)

        menu_btn = Gtk.MenuButton(icon_name="open-menu-symbolic")
        menu_btn.set_tooltip_text("Menu")
        menu_btn.add_css_class("flat")
        menu_btn.set_menu_model(menu)
        header.pack_end(menu_btn)

    scroll = Gtk.ScrolledWindow()
    scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
    scroll.set_vexpand(True)

    content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=20)
    content.set_margin_start(32)
    content.set_margin_end(32)
    content.set_margin_top(24)
    content.set_margin_bottom(32)
    scroll.set_child(content)
    tb.set_content(scroll)

    return tb, header, scroll, content


def parse_rgba(color_str: str | None, fallback: str = "#7fc8ff") -> Gdk.RGBA:
    """Parse a KDL color string into ``Gdk.RGBA``, falling back if unset/invalid."""
    rgba = Gdk.RGBA()
    if color_str and rgba.parse(str(color_str)):
        return rgba
    if not rgba.parse(fallback):
        rgba.parse("#7fc8ff")
    return rgba


def rgba_to_hex(rgba: Gdk.RGBA) -> str:
    """Serialize ``Gdk.RGBA`` as ``#rrggbb`` or ``#rrggbbaa`` when translucent."""
    r = round(rgba.red * 255)
    g = round(rgba.green * 255)
    b = round(rgba.blue * 255)
    a = round(rgba.alpha * 255)
    if a == 255:
        return f"#{r:02x}{g:02x}{b:02x}"
    return f"#{r:02x}{g:02x}{b:02x}{a:02x}"


def make_color_row(
    title: str,
    value: object | None,
    on_change,
    *,
    default_hex: str = "#7fc8ff",
    allow_clear: bool = True,
    on_clear=None,
) -> Adw.ActionRow:
    """Build an ``Adw.ActionRow`` with a ``Gtk.ColorDialogButton`` and optional reset."""
    val_str = str(value) if value is not None else None
    row = Adw.ActionRow(title=title, subtitle=val_str or "Default")
    btn = Gtk.ColorDialogButton(dialog=Gtk.ColorDialog(title=title, with_alpha=True))
    btn.set_rgba(parse_rgba(val_str, default_hex))
    btn.set_valign(Gtk.Align.CENTER)

    updating = False
    clear_btn: Gtk.Button | None = None
    if allow_clear and on_clear is not None:
        clear_btn = Gtk.Button(icon_name="edit-clear-symbolic")
        clear_btn.add_css_class("flat")
        clear_btn.set_valign(Gtk.Align.CENTER)
        clear_btn.set_tooltip_text("Reset to default")
        clear_btn.set_visible(val_str is not None)

        def _clear(_b):
            nonlocal updating
            updating = True
            try:
                btn.set_rgba(parse_rgba(None, default_hex))
            finally:
                updating = False
            row.set_subtitle("Default")
            clear_btn.set_visible(False)
            on_clear()

        clear_btn.connect("clicked", _clear)
        row.add_suffix(clear_btn)

    def _changed(b, _pspec):
        if updating:
            return
        hx = rgba_to_hex(b.get_rgba())
        row.set_subtitle(hx)
        if clear_btn is not None:
            clear_btn.set_visible(True)
        on_change(hx)

    btn.connect("notify::rgba", _changed)
    row.add_suffix(btn)
    return row


def _add(container, row) -> None:
    """Add a row to either a PreferencesGroup or an ExpanderRow."""
    if isinstance(container, Adw.ExpanderRow):
        container.add_row(row)
    else:
        container.add(row)


class BasePage:
    def __init__(self, window: "NiriModWindow"):
        self._win = window

    def _make_toolbar_page(
        self, title: str
    ) -> tuple[Adw.ToolbarView, Adw.HeaderBar, Gtk.ScrolledWindow, Gtk.Box]:
        return make_toolbar_page(title, window=self._win)

    @property
    def _nodes(self):
        return self._win.get_nodes()

    def _commit(self, description: str = "change"):
        app_state = self._win.app_state
        after = app_state.write_current_kdl()

        before = app_state.undo.last_snapshot
        if before is None:
            before = app_state.saved_kdl

        if before != after:
            self._win.push_undo(description, before, after)

        if after == app_state.saved_kdl:
            self._win.mark_clean()
        else:
            self._win.mark_dirty()

    # Config-tree helpers shared by pages that edit simple nested options.
    # ``path`` is the chain of node names from the top level, e.g.
    # ("gestures", "dnd-edge-view-scroll").

    def _lookup(self, path: tuple[str, ...]) -> KdlNode | None:
        """Walk ``path`` without creating anything; None if any node is absent."""
        current = self._nodes
        node = None
        for name in path:
            node = next((n for n in reversed(current) if n.name == name), None)
            if node is None:
                return None
            current = node.children
        return node

    def _set_at(self, path: tuple[str, ...], key: str, value, label: str = ""):
        set_child_arg(find_or_create(self._nodes, *path), key, value)
        self._commit(label or f"{' '.join(path)} {key}")

    def _clear_at(self, path: tuple[str, ...], key: str, label: str = ""):
        node = self._lookup(path)
        if node is not None:
            remove_child(node, key)
        self._commit(label or f"{' '.join(path)} {key}")

    def _flag_at(self, path: tuple[str, ...], key: str, enabled: bool, label: str = ""):
        if enabled:
            set_node_flag(find_or_create(self._nodes, *path), key, True)
        else:
            node = self._lookup(path)
            if node is not None:
                set_node_flag(node, key, False)
        self._commit(label or f"{' '.join(path)} {key}")

    def _spin_row(
        self,
        group,
        title: str,
        path: tuple[str, ...],
        key: str,
        default: float,
        lower: float,
        upper: float,
        step: float = 1,
        digits: int = 0,
        subtitle: str = "",
    ) -> Adw.SpinRow:
        node = self._lookup(path)
        raw = node.child_arg(key, default) if node else default
        try:
            value = float(raw)
        except (TypeError, ValueError):
            value = float(default)
        adj = Gtk.Adjustment(value=value, lower=lower, upper=upper, step_increment=step)
        row = Adw.SpinRow(title=title, subtitle=subtitle, adjustment=adj, digits=digits)
        row._last_val = value

        def _changed(r, _):
            v = r.get_value()
            if v != r._last_val:
                r._last_val = v
                self._set_at(path, key, int(v) if digits == 0 else round(v, digits))

        row.connect("notify::value", _changed)
        _add(group, row)
        return row

    def _flag_row(
        self,
        group,
        title: str,
        path: tuple[str, ...],
        key: str,
        subtitle: str = "",
        invert: bool = False,
    ) -> Adw.SwitchRow:
        """Switch bound to a bare flag child. ``invert`` for ``off``-style flags
        where the switch means "enabled" and the flag means "disabled"."""
        node = self._lookup(path)
        present = node is not None and node.get_child(key) is not None
        row = Adw.SwitchRow(title=title, subtitle=subtitle)
        initial = present != invert
        row.set_active(initial)
        safe_switch_connect(
            row, initial, lambda on: self._flag_at(path, key, on != invert)
        )
        _add(group, row)
        return row

    def _entry_row(
        self,
        group,
        title: str,
        path: tuple[str, ...],
        key: str,
    ) -> Adw.EntryRow:
        """Free-text option; applying an empty string removes the option."""
        node = self._lookup(path)
        val = node.child_arg(key) if node else None
        row = Adw.EntryRow(title=title)
        row.set_text("" if val is None else str(val))
        row.set_show_apply_button(True)

        def _apply(r):
            text = r.get_text().strip()
            if text:
                self._set_at(path, key, text)
            else:
                self._clear_at(path, key)

        row.connect("apply", _apply)
        _add(group, row)
        return row

    def _color_row(
        self,
        group,
        title: str,
        path: tuple[str, ...],
        key: str,
        default_hex: str = "#7fc8ff",
        allow_clear: bool = True,
    ) -> Adw.ActionRow:
        """Color picker row bound to a KDL string color child."""
        node = self._lookup(path)
        val = node.child_arg(key) if node else None
        row = make_color_row(
            title,
            val,
            lambda hx: self._set_at(path, key, hx),
            default_hex=default_hex,
            allow_clear=allow_clear,
            on_clear=lambda: self._clear_at(path, key),
        )
        _add(group, row)
        return row

    def _combo_row(
        self,
        group,
        title: str,
        path: tuple[str, ...],
        key: str,
        options: list[str],
        default_label: str = "default",
        subtitle: str = "",
    ) -> Adw.ComboRow:
        """Choice option. The first entry (``default_label``) means "unset" and
        removes the child, so niri falls back to its built-in default."""
        labels = [default_label] + list(options)
        node = self._lookup(path)
        cur = node.child_arg(key) if node else None
        row = Adw.ComboRow(
            title=title, subtitle=subtitle, model=Gtk.StringList.new(labels)
        )
        if cur is not None and str(cur) not in options:
            # Keep a value this build doesn't know about instead of dropping it.
            labels.append(str(cur))
            row.set_model(Gtk.StringList.new(labels))
            options = list(options) + [str(cur)]
        row.set_selected(options.index(str(cur)) + 1 if cur is not None else 0)
        row._last_sel = row.get_selected()

        def _changed(r, _):
            sel = r.get_selected()
            if sel == r._last_sel:
                return
            r._last_sel = sel
            if sel == 0:
                self._clear_at(path, key)
            else:
                self._set_at(path, key, options[sel - 1])

        row.connect("notify::selected", _changed)
        _add(group, row)
        return row

    def build(self) -> Gtk.Widget:
        raise NotImplementedError

    def refresh(self):
        pass

    def on_shown(self):
        pass

    def show_toast(self, msg: str, timeout: int = 3):
        self._win.show_toast(msg, timeout)
