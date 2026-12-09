"""Recent Windows (Alt-Tab switcher) settings page — niri ≥ 25.11."""

from __future__ import annotations

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gtk

from nirimod.kdl_parser import KdlNode, find_or_create
from nirimod.pages.base import BasePage

PATH = ("recent-windows",)
BINDS_PATH = ("recent-windows", "binds")

SWITCHER_ACTIONS = ["next-window", "previous-window"]
SCOPES = ["all", "output", "workspace"]

# Defaults niri applies when no binds {} section is present.
DEFAULT_BINDS = [
    ("Alt+Tab", "next-window", {}),
    ("Alt+Shift+Tab", "previous-window", {}),
    ("Alt+grave", "next-window", {"filter": "app-id"}),
    ("Alt+Shift+grave", "previous-window", {"filter": "app-id"}),
    ("Mod+Tab", "next-window", {}),
    ("Mod+Shift+Tab", "previous-window", {}),
    ("Mod+grave", "next-window", {"filter": "app-id"}),
    ("Mod+Shift+grave", "previous-window", {"filter": "app-id"}),
]


def make_switcher_bind(key: str, action: str, props: dict) -> KdlNode:
    node = KdlNode(name=key)
    node.leading_trivia = "\n"
    child = KdlNode(name=action)
    child.props = dict(props)
    child.leading_trivia = " "
    node.children.append(child)
    return node


def describe_bind(node: KdlNode) -> str:
    if not node.children:
        return "no action"
    action = node.children[0]
    parts = [action.name]
    for k, v in action.props.items():
        parts.append(f"{k}={v}")
    return " ".join(parts)


class RecentWindowsPage(BasePage):
    def build(self) -> Gtk.Widget:
        tb, _, _, content = self._make_toolbar_page("Recent Windows")
        self._content = content
        self._build_content()
        return tb

    def _build_content(self):
        content = self._content

        main = Adw.PreferencesGroup(
            title="Window Switcher",
            description="The Alt-Tab style recent windows switcher (niri ≥ 25.11)",
        )
        self._flag_row(
            main,
            "Enable Switcher",
            PATH,
            "off",
            subtitle="Turn the recent windows switcher on or off",
            invert=True,
        )
        self._spin_row(
            main,
            "Debounce (ms)",
            PATH,
            "debounce-ms",
            750,
            0,
            10000,
            step=50,
            subtitle="Delay before a focused window is added to the recent list",
        )
        self._spin_row(
            main,
            "Open Delay (ms)",
            PATH,
            "open-delay-ms",
            150,
            0,
            5000,
            step=10,
            subtitle="Delay before the switcher appears on screen",
        )
        content.append(main)

        hl = Adw.PreferencesGroup(title="Highlight")
        hl_path = PATH + ("highlight",)
        self._color_row(hl, "Active Color", hl_path, "active-color", "#999999ff")
        self._color_row(hl, "Urgent Color", hl_path, "urgent-color", "#ff9999ff")
        self._spin_row(hl, "Padding (px)", hl_path, "padding", 30, 0, 200)
        self._spin_row(hl, "Corner Radius (px)", hl_path, "corner-radius", 0, 0, 100)
        content.append(hl)

        pv = Adw.PreferencesGroup(title="Previews")
        pv_path = PATH + ("previews",)
        self._spin_row(pv, "Max Height (px)", pv_path, "max-height", 480, 50, 4000, 10)
        self._spin_row(
            pv, "Max Scale", pv_path, "max-scale", 0.5, 0.05, 1.0, 0.05, digits=2
        )
        content.append(pv)

        self._binds_grp = Adw.PreferencesGroup(title="Switcher Binds")
        content.append(self._binds_grp)
        self._rebuild_binds()

    # Binds editor

    def _binds_node(self) -> KdlNode | None:
        return self._lookup(BINDS_PATH)

    def _rebuild_binds(self):
        grp = self._binds_grp
        # PreferencesGroup has no clear(); rebuild by swapping contents.
        for row in getattr(self, "_bind_rows", []):
            grp.remove(row)
        self._bind_rows: list = []

        node = self._binds_node()
        if node is None:
            grp.set_description(
                "Using niri's default binds (Alt+Tab, Alt+grave, Mod+Tab, Mod+grave). "
                "Customizing replaces all defaults."
            )
            grp.set_header_suffix(None)
            row = Adw.ActionRow(
                title="Customize Binds",
                subtitle="Copy the default binds into your config so you can edit them",
            )
            btn = Gtk.Button(label="Customize")
            btn.set_valign(Gtk.Align.CENTER)
            btn.connect("clicked", lambda *_: self._customize())
            row.add_suffix(btn)
            grp.add(row)
            self._bind_rows.append(row)
            return

        grp.set_description(
            "Every bind needs a modifier. An empty list removes all default binds."
        )
        add_btn = Gtk.Button(icon_name="list-add-symbolic")
        add_btn.add_css_class("flat")
        add_btn.set_tooltip_text("Add bind")
        add_btn.connect("clicked", lambda *_: self._show_bind_dialog())
        grp.set_header_suffix(add_btn)

        for child in list(node.children):
            row = Adw.ActionRow(title=child.name, subtitle=describe_bind(child))
            row.set_activatable(True)
            row.connect("activated", lambda *_, c=child: self._show_bind_dialog(c))
            del_btn = Gtk.Button(icon_name="user-trash-symbolic")
            del_btn.set_valign(Gtk.Align.CENTER)
            del_btn.add_css_class("flat")
            del_btn.add_css_class("error")
            del_btn.connect("clicked", lambda *_, c=child: self._delete_bind(c))
            row.add_suffix(del_btn)
            grp.add(row)
            self._bind_rows.append(row)

    def _customize(self):
        node = find_or_create(self._nodes, *BINDS_PATH)
        node.children = [make_switcher_bind(k, a, p) for k, a, p in DEFAULT_BINDS]
        self._commit("recent-windows binds")
        self._rebuild_binds()

    def _delete_bind(self, child: KdlNode):
        node = self._binds_node()
        if node is not None and child in node.children:
            node.children.remove(child)
            self._commit("recent-windows delete bind")
            self._rebuild_binds()

    def _show_add_dialog(self):
        self._show_bind_dialog(None)

    def _show_bind_dialog(self, existing: KdlNode | None = None):
        is_edit = existing is not None
        dialog = Adw.Dialog(
            title="Edit Switcher Bind" if is_edit else "Add Switcher Bind"
        )
        dialog.set_content_width(420)

        toolbar_view = Adw.ToolbarView()
        hdr = Adw.HeaderBar()
        hdr.set_title_widget(
            Adw.WindowTitle(
                title="Edit Switcher Bind" if is_edit else "Add Switcher Bind"
            )
        )
        toolbar_view.add_top_bar(hdr)

        body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        banner = Adw.Banner(title="")
        banner.set_revealed(False)
        body.append(banner)

        prefs = Adw.PreferencesPage()
        prefs.set_vexpand(True)
        grp = Adw.PreferencesGroup()
        key_row = Adw.EntryRow(title="Key combo (e.g. Alt+Tab, needs a modifier)")
        if existing is not None:
            key_row.set_text(existing.name)
        grp.add(key_row)

        action_node = existing.children[0] if existing and existing.children else None
        action_row = Adw.ComboRow(
            title="Action", model=Gtk.StringList.new(SWITCHER_ACTIONS)
        )
        if action_node is not None and action_node.name in SWITCHER_ACTIONS:
            action_row.set_selected(SWITCHER_ACTIONS.index(action_node.name))
        grp.add(action_row)

        filter_row = Adw.SwitchRow(
            title="Same Application Only", subtitle='filter="app-id"'
        )
        filter_row.set_active(
            action_node is not None and action_node.props.get("filter") == "app-id"
        )
        grp.add(filter_row)

        scope_row = Adw.ComboRow(
            title="Pre-selected Scope",
            model=Gtk.StringList.new(["default"] + SCOPES),
        )
        cur_scope = action_node.props.get("scope") if action_node is not None else None
        if cur_scope in SCOPES:
            scope_row.set_selected(SCOPES.index(cur_scope) + 1)
        grp.add(scope_row)
        prefs.add(grp)
        body.append(prefs)
        toolbar_view.set_content(body)

        btn_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        btn_box.set_halign(Gtk.Align.END)
        btn_box.set_margin_start(16)
        btn_box.set_margin_end(16)
        btn_box.set_margin_top(8)
        btn_box.set_margin_bottom(16)

        cancel_btn = Gtk.Button(label="Cancel")
        cancel_btn.add_css_class("pill")
        cancel_btn.connect("clicked", lambda *_: dialog.close())
        btn_box.append(cancel_btn)

        save = Gtk.Button(label="Save" if is_edit else "Add")
        save.add_css_class("suggested-action")
        save.add_css_class("pill")
        btn_box.append(save)
        toolbar_view.add_bottom_bar(btn_box)

        def _do_save(*_):
            key = key_row.get_text().strip()
            if not key:
                return
            parts = [p.strip() for p in key.split("+")]
            if len(parts) < 2 or not all(parts):
                banner.set_title("Switcher binds require a modifier (e.g. Alt+Tab).")
                banner.set_revealed(True)
                return
            node = self._binds_node()
            if node is not None and any(
                c is not existing and c.name == key for c in node.children
            ):
                banner.set_title(f"Duplicate switcher bind: '{key}' already exists.")
                banner.set_revealed(True)
                return
            props = {}
            if filter_row.get_active():
                props["filter"] = "app-id"
            if scope_row.get_selected() > 0:
                props["scope"] = SCOPES[scope_row.get_selected() - 1]
            new_bind = make_switcher_bind(
                key, SWITCHER_ACTIONS[action_row.get_selected()], props
            )
            node = find_or_create(self._nodes, *BINDS_PATH)
            if existing is not None and existing in node.children:
                idx = node.children.index(existing)
                new_bind.leading_trivia = existing.leading_trivia
                node.children[idx] = new_bind
                self._commit("recent-windows edit bind")
            else:
                node.children.append(new_bind)
                self._commit("recent-windows add bind")
            self._rebuild_binds()
            dialog.close()

        save.connect("clicked", _do_save)
        dialog.set_child(toolbar_view)
        dialog.present(self._win)

    def refresh(self):
        for child in list(self._content):
            self._content.remove(child)
        self._build_content()
