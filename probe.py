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
WORDS = dict(hindi="हिन्दी", bengali="বাংলা", punjabi="ਪੰਜਾਬੀ", gujarati="ગુજરાતી", oriya="ଓଡ଼ିଆ", tamil="தமிழ்", telugu="తెలుగు", kannada="ಕನ್ನಡ", malayalam="മലയാളം", sinhala="සිංහල", thai="ภาษาไทย", lao="ພາສາລາວ", khmer="ភាសាខ្មែរ", burmese="မြန်မာ", tibetan="བོད", georgian="ქართული", armenian="Հայերեն", hebrew="עברית", arabic="العربية", urdu="اُردُو پښتو", amharic="አማርኛ", korean="한국어", chinese="中文 臺灣", japanese="日本語 かな", mongolian="ᠮᠣᠩᠭᠣᠯ", greek="Ελληνικά", emoji="😀❤️", signs="⇄ ▒ → ✓ № ₽ ₴ ₹")
def fonts(widget, how):
    bad = []
    for name, text in WORDS.items():
        n = widget.create_pango_layout(text).get_unknown_glyphs_count()
        if n: bad.append("%s %d" % (name, n))
    print("families", how, "unknown:", ", ".join(bad) or "none", flush=True)
def start(app):
    if "fonts" in sys.argv:
        screen = Gtk.Settings.get_default(); font = Pango.FontDescription.from_string(screen.get_property("gtk-font-name"))
        font.set_family(font.get_family() + ",Kohinoor Devanagari,Mukta Mahee,Kohinoor Gujarati,Noto Sans Oriya,Tamil Sangam MN,Kohinoor Telugu,Noto Sans Kannada,Malayalam Sangam MN")
        print("now", font.to_string()); screen.set_property("gtk-font-name", font.to_string())
    win = Adw.ApplicationWindow(application=app, default_width=700, default_height=620)
    view = Adw.ToolbarView(); head = Adw.HeaderBar(show_title=False)
    keep = lambda bar: (bar.set_show_start_title_buttons(False), (c := Gtk.WindowControls.new(Gtk.PackType.START)).set_property("use-native-controls", True), bar.pack_end(c), c)[3]
    if "own" in sys.argv: keep(head)
    drop = Gtk.DropDown.new_from_strings(NAMES); head.pack_end(drop); head.pack_start(Gtk.Button(label="start"))
    view.add_top_bar(head)
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
    css = Gtk.CssProvider(); css.load_from_string(".k { font-family: 'Kohinoor Devanagari'; } .s { font-family: 'Devanagari Sangam MN'; } .m { font-family: 'Devanagari MT'; } .i { font-family: 'ITF Devanagari'; } .t { font-family: Sans; } .a { font-family: '.AppleSystemUIFont', Sans; } .b { font-family: '.AppleSystemUIFont', 'Kohinoor Devanagari'; } .c { font-family: '.AppleSystemUIFont', 'Helvetica Neue'; } .d { font-family: 'Helvetica Neue'; } .e { font-family: system-ui; } .f { font-family: 'SF Pro Text', 'SF Pro'; }")
    Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), css, 800)
    for c in ["", "k", "t", "a", "b", "c", "d", "e", "f"]:
        l = Gtk.Label(label="हिन्दी नमस्ते " + (c or "default"), css_classes=["title-1"] + ([c] if c else [])); box.append(l)
    for n in NAMES: box.append(Gtk.Label(label=n))
    view.set_content(Gtk.ScrolledWindow(child=box))
    if "split" in sys.argv:
        side = Adw.ToolbarView(); top = Adw.HeaderBar(show_title=False)
        if "own" in sys.argv: keep(top).set_visible("narrow" in sys.argv)
        top.pack_start(Gtk.Button(label="fold")); top.pack_end(Gtk.Button(label="find")); side.add_top_bar(top); side.set_content(Gtk.Label(label="side"))
        split = Adw.NavigationSplitView(sidebar=Adw.NavigationPage.new(side, "side"), content=Adw.NavigationPage.new(view, "chat")); win.set_content(split)
        if "narrow" in sys.argv: split.set_collapsed(True)
    else: win.set_content(view)
    win.present()
    def later():
        print("font:", Gtk.Settings.get_default().get_property("gtk-font-name"), "renderer:", type(win.get_renderer()).__name__, flush=True)
        for w in walk(box):
            if isinstance(w, Gtk.Label) and "title-1" in w.get_css_classes(): fonts(w, w.get_label().split()[-1])
        sides = [w for w in walk(win) if isinstance(w, Gtk.WindowControls)]
        for w in sides:
            print("controls", w.get_side(), w.get_empty(), w.get_property("use-native-controls"), flush=True)
            if swap:
                # The place that has been kept goes only together with the buttons of the system.
                w.set_property("use-native-controls", False)
                w.set_side(Gtk.PackType.END if w.get_side() == Gtk.PackType.START else Gtk.PackType.START)
                w.set_property("use-native-controls", True)
        if "list" in sys.argv: drop.activate()
    GLib.timeout_add(4000, lambda: later())
print("GTK", Gtk.get_major_version(), Gtk.get_minor_version(), Gtk.get_micro_version(), "Pango", Pango.version_string(), flush=True)
a = Adw.Application(application_id="org.example.Probe%d" % len(sys.argv)); a.connect("activate", start); a.run([])
