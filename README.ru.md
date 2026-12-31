<div align="center">

<img src="docs/img/icon.svg" width="88" alt="">

# Pwnger для macOS

**Приватный мессенджер через Tor.**

[![CI](https://github.com/Pwnger/macos-client/actions/workflows/ci.yml/badge.svg)](https://github.com/Pwnger/macos-client/actions/workflows/ci.yml)
[![GTK 4](https://img.shields.io/badge/GTK-4-3584e4)](https://www.gtk.org)
[![Rust](https://img.shields.io/badge/dynamic/toml?url=https%3A%2F%2Fraw.githubusercontent.com%2FPwnger%2Fmacos-client%2Fmain%2Frust-toolchain.toml&query=%24.toolchain.channel&label=rust&color=b7410e)](rust-toolchain.toml)
[![AGPL-3.0](https://img.shields.io/badge/licence-AGPL--3.0-0e5a52)](LICENSE)

**Русский** | [English](README.md)

[Установка](#установка) · [Отличия](#отличия-от-linux) · [Окно](https://github.com/Pwnger/linux-client/blob/main/docs/window.ru.md) · [Ядро](https://github.com/Pwnger/core) · [Политика приватности](https://github.com/Pwnger/core/blob/main/PRIVACY.ru.md)

</div>

---

> [!IMPORTANT]
> Внешнего аудита безопасности не было. Не полагайтесь на Pwnger там, где ошибка может стоить кому-то безопасности.

## Что это

Окно из [linux-client](https://github.com/Pwnger/linux-client) как программа macOS: Rust и GTK 4, без браузера внутри. Без номера телефона, без почты, без серверов проекта. Здесь лежит только то, что нужно самой macOS: запуск, блокировка вместе с экраном, образ.

## Установка

Возьмите `pwnger-<версия>-arm64.dmg` из [выпусков](https://github.com/Pwnger/macos-client/releases) и перетащите Pwnger в «Программы». Нужны Apple silicon и macOS 15 или новее. Суммы лежат в `SHA256SUMS`.

Программу, которую Apple не проверяла, macOS при первом запуске останавливает. Тогда: Системные настройки → Конфиденциальность и безопасность → Всё равно открыть.

База лежит зашифрованной в `~/Library/Application Support/Pwnger` и остаётся там после удаления программы. Time Machine копирует её вместе со всем остальным.

## Отличия от Linux

| | macOS |
|---|---|
| Bluetooth | Mac находит телефоны и компьютеры с Linux и звонит им; два Mac друг друга не находят |
| Камера | нет; QR-код читается с картинки или из буфера обмена |
| Чтение с экрана | нет: GTK для macOS собран без него |
| Снимки и запись экрана | окно просит macOS его пропускать, но с версии 15.4 программы записи экрана всё равно могут его увидеть; переключатель в настройках разрешает его видеть |
| Siri | программа не может запретить ей читать экран: добавьте Pwnger в «Системные настройки → Siri → Исключённые приложения» |
| Тексты самой GTK | по-английски, например меню текстового поля |

## Сборка

Нужны [Homebrew](https://brew.sh), [rustup](https://rustup.rs) и Go.

```sh
brew install adwaita-icon-theme cmake gtk4 libadwaita pkgconf python
git clone --recurse-submodules https://github.com/Pwnger/macos-client && cd macos-client
cargo run --release
```

Программа, которая работает без Homebrew, и образ с ней:

```sh
tools/lyrebird.sh target/lyrebird
python3 tools/bundle.py target/aarch64-apple-darwin/release/pwnger target/lyrebird dist/Pwnger.app
tools/dmg.sh dist/Pwnger.app dist/pwnger.dmg
```

## Безопасность

Об уязвимости сообщайте закрыто: [SECURITY.md](https://github.com/Pwnger/core/blob/main/SECURITY.md).

## Лицензия

[GNU AGPL 3.0](LICENSE).
