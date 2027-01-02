//! Calls of macOS. The only place with `unsafe`.
#![allow(unsafe_code)]

use std::cell::OnceCell;
use std::ptr::NonNull;
use std::sync::atomic::{AtomicBool, AtomicI64, Ordering};
use std::sync::{LazyLock, Mutex};
use std::time::Instant;

use block2::RcBlock;
use gtk::gio;
use gtk::prelude::*;
use msgr_gtk::finger::{Answer, Finger};
use objc2::MainThreadMarker;
use objc2::rc::Retained;
use objc2::runtime::{Bool, NSObjectProtocol, ProtocolObject};
use objc2_app_kit::{
    NSApplication, NSWindowSharingType, NSWorkspace, NSWorkspaceWillPowerOffNotification,
};
use objc2_core_foundation::{CFBoolean, CFLocale, CFString, CFType};
use objc2_core_graphics::CGSessionCopyCurrentDictionary;
use objc2_foundation::{NSActivityOptions, NSError, NSNotification, NSProcessInfo, NSString};
use objc2_local_authentication::{LAContext, LAPolicy};
use rustix::time::{ClockId, clock_gettime};
use tokio::sync::oneshot;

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
    let said = |key| {
        let value = session.get(&CFString::from_static_str(key))?;
        Some(value.downcast_ref::<CFBoolean>().is_none_or(CFBoolean::as_bool))
    };
    // Somebody else sits down at the computer. Only the change counts: a session seen from afar never has the screen.
    static AWAY: AtomicBool = AtomicBool::new(true);
    let away = said("kCGSSessionOnConsoleKey") == Some(false);
    let left = !AWAY.swap(away, Ordering::Relaxed) && away;
    // While the screen is open, the system leaves this key out.
    left || said("CGSSessionScreenIsLocked") == Some(true)
}

/// Letters have to come while the window is closed or covered: the system would slow such a program down. The computer may
/// still fall asleep.
pub fn stay_awake() {
    thread_local!(static WORK: OnceCell<Retained<ProtocolObject<dyn NSObjectProtocol>>> = const { OnceCell::new() });
    WORK.with(|work| {
        work.get_or_init(|| {
            NSProcessInfo::processInfo().beginActivityWithOptions_reason(
                NSActivityOptions::UserInitiatedAllowingIdleSystemSleep,
                &NSString::from_str("Messages arrive"),
            )
        });
    });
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

/// GTK answers "not now" to the end of the session while there is the action `quit`, and that would stop the whole computer
/// from being shut down. So the program ends before it is asked.
pub fn before_power_off() {
    let told = RcBlock::new(|_: NonNull<NSNotification>| {
        // The system tells it in the main thread, where the window lives.
        let Some(program) =
            gio::Application::default().filter(|_| MainThreadMarker::new().is_some())
        else {
            return;
        };
        program.activate_action("quit", None);
        program.remove_action("quit");
    });
    let center = NSWorkspace::sharedWorkspace().notificationCenter();
    // SAFETY: the block holds nothing of ours. It stays for as long as the program runs.
    unsafe {
        center.addObserverForName_object_queue_usingBlock(
            Some(NSWorkspaceWillPowerOffNotification),
            None,
            None,
            &told,
        );
    }
}

/// Without the password of the computer in its place: whoever knows that one need not be the owner of the messages.
const FINGERS: LAPolicy = LAPolicy::DeviceOwnerAuthenticationWithBiometrics;

pub const TOUCH_ID: Finger = Finger {
    ready: || {
        Box::pin(async {
            // SAFETY: a question without arguments of ours.
            unsafe { LAContext::new().canEvaluatePolicy_error(FINGERS) }.is_ok()
        })
    },
    ask: touch,
    window: true,
};

/// The question of the system. It leaves the screen when nobody waits for the answer any more.
struct Question(Retained<LAContext>);

impl Drop for Question {
    fn drop(&mut self) {
        // SAFETY: allowed at any time, also after the answer.
        unsafe { self.0.invalidate() };
    }
}

fn touch(why: &str) -> Answer {
    // SAFETY: an object without arguments.
    let question = Question(unsafe { LAContext::new() });
    let (tell, told) = oneshot::channel();
    let tell = Mutex::new(Some(tell));
    // The system calls it from a thread of its own.
    let reply = RcBlock::new(move |yes: Bool, _: *mut NSError| {
        if let Some(tell) = tell.lock().ok().and_then(|mut tell| tell.take()) {
            let _ = tell.send(yes.as_bool());
        }
    });
    // SAFETY: the block may go to another thread: it holds only the sender under its lock. The reason is not empty.
    unsafe {
        // An empty title takes away the button "Enter password".
        question.0.setLocalizedFallbackTitle(Some(&NSString::new()));
        let why = NSString::from_str(why);
        question.0.evaluatePolicy_localizedReason_reply(FINGERS, &why, &reply);
    }
    Box::pin(async move {
        let _question = question;
        told.await.unwrap_or(false)
    })
}
