#!/bin/sh
# Starts the program from Pwnger.app, takes a picture of the screen and checks that its window is there after 20 seconds
# and is not empty:
#     tools/try.sh <Pwnger.app> <picture.png>
set -eu
log=$(mktemp)
# Nothing of Homebrew may be found: a library missing from the bundle has to show here.
sudo mv /opt/homebrew /opt/homebrew.away
trap 'sudo mv /opt/homebrew.away /opt/homebrew' EXIT
# Beside the database lie its settings, and with them the window lets itself be photographed.
echo '[window]
concealed=false' > "$log.db.ini"
# This Mac has no graphics card: with OpenGL the first window takes a quarter of a minute.
GSK_RENDERER=cairo "$1/Contents/MacOS/pwnger" "$log.db" > "$log" 2>&1 &
run=$!
sleep 20
screencapture -x "$2"
cat "$log"
kill -0 "$run" || { echo "it closed"; exit 1; }
cat > "$log.swift" <<'EOF'
import AppKit
let all = CGWindowListCopyWindowInfo(.optionOnScreenOnly, kCGNullWindowID) as? [[String: Any]] ?? []
let ours = all.filter { ($0["kCGWindowOwnerPID"] as? NSNumber)?.stringValue == CommandLine.arguments[1] }
print("windows on the screen: \(all.count), ours: \(ours.count)")
guard let place = ours.first?[kCGWindowBounds as String] as? NSDictionary, let frame = CGRect(dictionaryRepresentation: place),
    let data = FileManager.default.contents(atPath: CommandLine.arguments[2]), let picture = NSBitmapImageRep(data: data)
else { exit(1) }
// The window is light, and through an empty one the black screen behind it is seen.
let scale = Double(picture.pixelsWide) / Double(CGDisplayBounds(CGMainDisplayID()).width)
var light = 0
for x in 1...9 {
    for y in 1...9 {
        let (left, top) = (frame.minX + frame.width * Double(x) / 10, frame.minY + frame.height * Double(y) / 10)
        let color = picture.colorAt(x: Int(left * scale), y: Int(top * scale))?.usingColorSpace(.deviceRGB)
        light += (color?.brightnessComponent ?? 0) > 0.8 ? 1 : 0
    }
}
print("light points of 81: \(light)")
exit(light > 40 ? 0 : 1)
EOF
swift "$log.swift" "$run" "$2" || { echo "no window, or it is empty"; exit 1; }
ps -o rss= -p "$run"
kill "$run"
