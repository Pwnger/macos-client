#!/bin/sh
# Starts the program from Pwnger.app, takes a picture of the screen and checks that its window is there after 20 seconds:
#     tools/try.sh <Pwnger.app> <picture.png>
set -eu
log=$(mktemp)
# Nothing of Homebrew may be found: a library missing from the bundle has to show here.
sudo mv /opt/homebrew /opt/homebrew.away
trap 'sudo mv /opt/homebrew.away /opt/homebrew' EXIT
# Beside the database lie its settings, and with them the window lets itself be photographed.
echo '[window]
concealed=false' > "$log.db.ini"
"$1/Contents/MacOS/pwnger" "$log.db" > "$log" 2>&1 &
run=$!
sleep 20
screencapture -x "$2" || true
cat "$log"
kill -0 "$run" || { echo "it closed"; exit 1; }
cat > "$log.swift" <<'EOF'
import CoreGraphics
import Foundation
let all = CGWindowListCopyWindowInfo(.optionOnScreenOnly, kCGNullWindowID) as? [[String: Any]] ?? []
let ours = all.filter { ($0["kCGWindowOwnerPID"] as? NSNumber)?.stringValue == CommandLine.arguments[1] }
print("windows on the screen: \(all.count), ours: \(ours.count)")
exit(ours.isEmpty ? 1 : 0)
EOF
swift "$log.swift" "$run" || { echo "no window"; exit 1; }
ps -o rss= -p "$run"
kill "$run"
