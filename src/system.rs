//! Calls of macOS. The only place with `unsafe`.
#![allow(unsafe_code)]

use std::sync::LazyLock;
use std::sync::atomic::{AtomicI64, Ordering};
use std::time::Instant;

use objc2::MainThreadMarker;
use objc2_app_kit::{NSApplication, NSWindowSharingType};
use objc2_core_foundation::{CFBoolean, CFLocale, CFString, CFType};
use objc2_core_graphics::CGSessionCopyCurrentDictionary;
use rustix::time::{ClockId, clock_gettime};

/// GTK looks for its icons and settings inside Pwnger.app and not where it was built.
pub fn own_data() {
    let program = std::env::current_exe().ok();
    let contents = program.as_deref().and_then(|file| file.parent()?.parent());
    if let Some(share) = contents.map(|dir| dir.join("Resources/share")).filter(|dir| dir.is_dir())
    {
        // SAFETY: the first thing in `main`: there are no other threads yet.
        unsafe { std::env::set_var("XDG_DATA_DIRS", share) };
    }
}

/// A program opened from Finder is not told the language of the person.
pub fn own_language() {
    let told = |name| std::env::var_os(name).is_some_and(|value| !value.is_empty());
    if ["LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG"].into_iter().any(told) {
        return;
    }
    let Some(all) = CFLocale::preferred_languages() else { return };
    // SAFETY: the system gives a list of strings.
    let all = unsafe { all.cast_unchecked::<CFString>() };
    let names: Vec<String> = all.iter().map(|name| name.to_string().replace('-', "_")).collect();
    // SAFETY: called at the very start of `main`: nothing of ours reads the environment yet.
    unsafe { std::env::set_var("LANGUAGE", names.join(":")) };
}

/// On a Mac without a graphics card OpenGL draws the first window for a quarter of a minute, and Cairo at once.
/// shortcut: Cairo loads the processor more; go back to OpenGL when it has been seen to work on several real Macs.
pub fn own_drawing() {
    if std::env::var_os("GSK_RENDERER").is_none() {
        // SAFETY: called at the very start of `main`: nothing of ours reads the environment yet.
        unsafe { std::env::set_var("GSK_RENDERER", "cairo") };
    }
}

/// Whether the screen is locked now or the computer has slept since the last question.
pub fn locked() -> bool {
    slept() | screen()
}

/// `Instant` stands in sleep and the other clock goes on: when that one has run ahead, there was sleep.
fn slept() -> bool {
    static START: LazyLock<Instant> = LazyLock::new(Instant::now);
    static BEFORE: AtomicI64 = AtomicI64::new(i64::MAX);
    let awake = START.elapsed().as_secs().cast_signed();
    let asleep = clock_gettime(ClockId::Monotonic).tv_sec - awake;
    // Whole seconds of two clocks may differ by one.
    asleep.saturating_sub(BEFORE.swap(asleep, Ordering::Relaxed)) > 1
}

/// No answer counts as "no": locking by time remains.
fn screen() -> bool {
    let Some(session) = CGSessionCopyCurrentDictionary() else { return false };
    // SAFETY: the keys of this dictionary are strings, the values are objects of Core Foundation.
    let session = unsafe { session.cast_unchecked::<CFString, CFType>() };
    // While the screen is open, the system leaves this key out.
    session
        .get(&CFString::from_static_str("CGSSessionScreenIsLocked"))
        .is_some_and(|value| value.downcast_ref::<CFBoolean>().is_none_or(CFBoolean::as_bool))
}

/// Keeps the windows out of screenshots and recordings, or lets them in again.
pub fn conceal(on: bool) {
    // GTK lives in the main thread, and so do its windows.
    let Some(main) = MainThreadMarker::new() else { return };
    let sharing = if on { NSWindowSharingType::None } else { NSWindowSharingType::ReadOnly };
    let all = NSApplication::sharedApplication(main).windows();
    for i in 0..all.count() {
        all.objectAtIndex(i).setSharingType(sharing);
    }
}
