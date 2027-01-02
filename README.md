<div align="center">

<img src="docs/img/icon.svg" width="88" alt="">

# Pwnger for macOS

**A private messenger over Tor.**

[![CI](https://github.com/Pwnger/macos-client/actions/workflows/ci.yml/badge.svg)](https://github.com/Pwnger/macos-client/actions/workflows/ci.yml)
[![GTK 4](https://img.shields.io/badge/GTK-4-3584e4)](https://www.gtk.org)
[![Rust](https://img.shields.io/badge/dynamic/toml?url=https%3A%2F%2Fraw.githubusercontent.com%2FPwnger%2Fmacos-client%2Fmain%2Frust-toolchain.toml&query=%24.toolchain.channel&label=rust&color=b7410e)](rust-toolchain.toml)
[![AGPL-3.0](https://img.shields.io/badge/licence-AGPL--3.0-0e5a52)](LICENSE)

**English** | [Русский](README.ru.md)

[Install](#install) · [What differs](#what-differs-from-linux) · [Window](https://github.com/Pwnger/linux-client/blob/main/docs/window.md) · [Core](https://github.com/Pwnger/core) · [Privacy policy](https://github.com/Pwnger/core/blob/main/PRIVACY.md)

<img src="docs/img/window.png" width="720" alt="The first page on macOS">
<br>
<img src="https://raw.githubusercontent.com/Pwnger/linux-client/main/docs/img/window.png" width="720" alt="A conversation in the window">
<br>
<img src="https://raw.githubusercontent.com/Pwnger/linux-client/main/docs/img/chat.png" width="236" alt="A photo and a location"> <img src="https://raw.githubusercontent.com/Pwnger/linux-client/main/docs/img/plus.png" width="236" alt="What + offers"> <img src="https://raw.githubusercontent.com/Pwnger/linux-client/main/docs/img/settings.png" width="236" alt="Settings">
<br>
<sub>The conversation is shown on Linux: the window is the same.</sub>

</div>

---

> [!IMPORTANT]
> There has been no external security audit. Do not rely on Pwnger where a mistake can cost somebody their safety.

## What it is

The window of [linux-client](https://github.com/Pwnger/linux-client) as a macOS program: Rust and GTK 4, no browser inside. No phone number, no email, no servers of the project. This repository holds what only macOS needs: the start, the lock together with the screen, the image.

## Install

Take `pwnger-<version>-arm64.dmg` from the [releases](https://github.com/Pwnger/macos-client/releases) and drag Pwnger into Applications. It needs Apple silicon and macOS 15 or newer. The sums are in `SHA256SUMS`.

The program is signed, and Apple has checked it for malware.

The database lies encrypted in `~/Library/Application Support/Pwnger` and stays there when the program is removed. Time Machine copies it with everything else.

## What differs from Linux

| | macOS |
|---|---|
| Bluetooth | no; nearby exchange goes over the local network and through files |
| Camera | no; a QR code is read from a picture or the clipboard |
| Screen readers | no: GTK for macOS is built without them |
| Screenshots and recordings | the window asks macOS to leave it out, but since 15.4 programs that record the screen may see it all the same; a switch in the settings lets it be seen |
| Siri | a program cannot forbid it to read the screen: add Pwnger in System Settings → Siri → Excluded Apps |
| Texts of GTK itself | in English, for example the menu of a text field |

## Build

Needs [Homebrew](https://brew.sh), [rustup](https://rustup.rs) and Go.

```sh
brew install adwaita-icon-theme cmake gtk4 libadwaita pkgconf python
git clone --recurse-submodules https://github.com/Pwnger/macos-client && cd macos-client
cargo run --release
```

A program that works without Homebrew, and the image with it:

```sh
tools/lyrebird.sh target/lyrebird
python3 tools/bundle.py target/aarch64-apple-darwin/release/pwnger target/lyrebird dist/Pwnger.app
tools/dmg.sh dist/Pwnger.app dist/pwnger.dmg
```

## Security

Report a vulnerability in private: [SECURITY.md](https://github.com/Pwnger/core/blob/main/SECURITY.md).

## Licence

[GNU AGPL 3.0](LICENSE).
