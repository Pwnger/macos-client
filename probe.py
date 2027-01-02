import sys, gi
gi.require_version("Gtk", "4.0"); gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, GLib, Pango, Gdk
NAMES = ["English", "Čeština", "Deutsch", "Español", "Français", "हिन्दी", "Italiano", "Kiswahili", "Português", "Tiếng Việt", "Русский", "Українська", "العربية", "中文", "日本語"]
rtl, swap = "rtl" in sys.argv, "swap" in sys.argv
if rtl: Gtk.Widget.set_default_direction(Gtk.TextDirection.RTL)
def walk(w):
    yield w
    c = w.get_first_child()
    while c:
        yield from walk(c); c = c.get_next_sibling()
def fonts(widget, text):
    layout = widget.create_pango_layout(text); it = layout.get_iter(); out = []
    while True:
        run = it.get_run_readonly()
        if run:
            f = run.item.analysis.font
            out.append("%s glyphs=%s lang=%s" % (f.describe().to_string() if f else None, [g.glyph for g in run.glyphs.glyphs][:12], run.item.analysis.language.to_string()))
        if not it.next_run(): break
    print(text, "unknown:", layout.get_unknown_glyphs_count(), "|", " ; ".join(out), flush=True)
def start(app):
    win = Adw.ApplicationWindow(application=app, default_width=700, default_height=620)
    view = Adw.ToolbarView(); head = Adw.HeaderBar(show_title=False)
    drop = Gtk.DropDown.new_from_strings(NAMES); head.pack_end(drop); head.pack_start(Gtk.Button(label="start"))
    view.add_top_bar(head)
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
    css = Gtk.CssProvider(); css.load_from_string(".k { font-family: 'Kohinoor Devanagari'; } .s { font-family: 'Devanagari Sangam MN'; } .m { font-family: 'Devanagari MT'; } .i { font-family: 'ITF Devanagari'; } .t { font-family: Sans; }")
    Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), css, 800)
    for c in ["", "k", "s", "m", "i", "t"]:
        l = Gtk.Label(label="हिन्दी नमस्ते " + (c or "default"), css_classes=["title-1"] + ([c] if c else [])); box.append(l)
    for n in NAMES: box.append(Gtk.Label(label=n))
    view.set_content(Gtk.ScrolledWindow(child=box)); win.set_content(view); win.present()
    def later():
        print("font:", Gtk.Settings.get_default().get_property("gtk-font-name"), "renderer:", type(win.get_renderer()).__name__, flush=True)
        for w in walk(box):
            if isinstance(w, Gtk.Label): fonts(w, w.get_label())
        sides = [w for w in walk(head) if isinstance(w, Gtk.WindowControls)]
        for w in sides:
            print("controls", w.get_side(), w.get_empty(), w.get_property("use-native-controls"), flush=True)
            if swap: w.set_side(Gtk.PackType.END if w.get_side() == Gtk.PackType.START else Gtk.PackType.START)
        if "list" in sys.argv: drop.activate()
    GLib.timeout_add(4000, lambda: later())
print("GTK", Gtk.get_major_version(), Gtk.get_minor_version(), Gtk.get_micro_version(), "Pango", Pango.version_string(), flush=True)
a = Adw.Application(application_id="org.example.Probe%d" % len(sys.argv)); a.connect("activate", start); a.run([])
