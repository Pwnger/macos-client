set -u
sudo mv /opt/homebrew /opt/homebrew.away
mkdir -p m shots; hdiutil attach -quiet -mountpoint "$PWD/m" dist/new/*.dmg
P=/usr/libexec/PlistBuddy
make() { # <number> [PlistBuddy command]…
  A="/Applications/V$1.app"; cp -R m/Pwnger.app "$A"; xattr -cr "$A"; I="$A/Contents/Info.plist"; n=$1; shift
  $P -c "Set :CFBundleIdentifier org.example.v$n" -c "Set :CFBundleName V$n" "$I"
  for c in "$@"; do $P -c "$c" "$I"; done
}
sign() { codesign --force -s - --identifier "org.example.v$1" "/Applications/V$1.app" 2>&1; }
make 0; sign 0
make 1 "Delete :LSFileQuarantineEnabled"; sign 1
make 2 "Delete :LSMinimumSystemVersion"; sign 2
make 3 "Add :CFBundleInfoDictionaryVersion string 6.0" "Add :CFBundleSupportedPlatforms array" "Add :CFBundleSupportedPlatforms:0 string MacOSX"; sign 3
make 4; X=/Applications/V4.app/Contents/MacOS/pwnger; vtool -set-build-version macos 15.0 27.0 -replace -output x "$X" && mv x "$X"; chmod +x "$X"; sign 4
make 5 "Add :LSRequiresNativeExecution bool true" "Add :LSArchitecturePriority array" "Add :LSArchitecturePriority:0 string arm64"; sign 5
cat > hello.swift <<'H'
import Cocoa
let app = NSApplication.shared
app.setActivationPolicy(.regular)
app.run()
H
swiftc hello.swift -o hello
make 6; cp hello /Applications/V6.app/Contents/MacOS/pwnger; sign 6
make 7 "Delete :LSFileQuarantineEnabled" "Delete :CFBundleIconFile"; rm -rf /Applications/V7.app/Contents/{Frameworks,Resources,MacOS/lyrebird}; cp hello /Applications/V7.app/Contents/MacOS/pwnger; sign 7
for n in 0 1 2 3 4 5 6 7; do open "/Applications/V$n.app" & sleep 4; done
sleep 6; screencapture -x shots/ours.png
ls /Applications > shots/apps.txt
for a in "Google Chrome" Firefox "Microsoft Edge"; do open -a "$a" & sleep 5; done
sleep 8; screencapture -x shots/all.png
pgrep -lf 'V[0-7].app' > shots/running.txt
for n in 0 4 6; do vtool -show-build "/Applications/V$n.app/Contents/MacOS/pwnger"; done > shots/builds.txt 2>&1
log show --last 3m --style compact --predicate '(process == "Dock" OR process == "lsd" OR process == "iconservicesagent" OR process == "syspolicyd" OR process == "CoreServicesUIAgent") AND (eventMessage CONTAINS[c] "org.example.v" OR eventMessage CONTAINS[c] "unsupported" OR eventMessage CONTAINS[c] "prohibit" OR eventMessage CONTAINS[c] "/V0.app")' | head -300 > shots/log.txt
sudo mv /opt/homebrew.away /opt/homebrew
exit 0
