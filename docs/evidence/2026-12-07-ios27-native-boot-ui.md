# BackBoard's Apple-logo request and SpringBoard's shell connection on 24B119

On the Galaxy S10+ DVFS boot, `backboardd` asked its renderer to present the
Apple logo before the first physical copy. SpringBoard connected as the
system shell afterward. The last saved `BootUI` message said the overlay
was **pending or already in place**. The immediately preceding software-render
boot recorded the same sequence.

This is a read-only follow-up to Fase 0a using existing [matched handset
captures](2026-12-06-ios27-dvfs-runtime.md). Neither boot ran the Fase 0a
variant. Native BackBoard messages establish that its display code ran;
they cannot establish that an added library ran in that process.

## From the Apple logo to the SpringBoard connection

| Seconds from kernel start | Software render | DVFS |
|---|---:|---:|
| `backboardd` logs its own startup | 326.026 | 237.986 |
| SpringBoard activates its system-shell connection | 371.347 | 268.661 |
| BackBoard renderer: presenting Apple logo, level −1 | 414.452 | 295.773 |
| BackBoard renderer: presenting Apple logo, level 2999 | 418.071 | 298.375 |
| Kernel: first IOSurface copy to the panel | 420.434 | 300.118 |
| BackBoard: system shell connected, client `com.apple.springboard` | 425.088 | 304.874 |
| BootUI: no explicit screen owner after the shell change | 425.189 | 304.921 |
| BootUI: overlay pending or already in place | 425.199 | 304.929 |

The connection record reports `pendingCheckIn: YES` at that instant. There
is no later BootUI or RenderOverlay record of a handoff or removal in either
selected trace. Both traces contain a loss record. The saved events do not
give the duration of the overlay or identify the pixels in the physical copy.
FrontBoard's later `Bootstrap success!` names `com.apple.SpringBoard`, not
the Setup app.

For each boot, the `Persist` decode was rehashed, every row's boot UUID
checked, and times recovered with that boot's own `timesync` anchors.
Each trace has **12 BootUI, 3 RenderOverlay and 3 SystemShell** messages
from `/usr/libexec/backboardd` in `com.apple.BackBoard`: both the executable
and emitting-library UUID match the known BackBoard binary. SpringBoard's
`activate` message has a different emitter (`BackBoardServices` in SpringBoard).

## Which transition was deferred

The message reads **“Home click controller transition deferred, setup is
not complete yet.”** It comes from `BackBoard.axbundle/BackBoard`,
subsystem `com.apple.Accessibility`, category `VOTLifeCycle`, inside
`backboardd`. It appears **13 times in the control, twice with DVFS**.
The accompanying `_appTransition` records report `voEnabled=NO`.
The separate “Buddy running: NO” samples appear **13 and 3** times.
Those are observations of incomplete setup by the accessibility component.
They do not record a SpringBoard decision to refuse a foreground Setup launch.

## What the project's own diagnostic proves

The saved output of the [standalone diagnostic](../../scripts/ios27-runtime-diagnostic.m)
is one complete 225-byte JSON record: `iPhone12,1`, `27.2`, `24B119`, with
`identityGatePassed: true`. It has no boot UUID, timestamp or PID; its log
path is reused. It cannot be assigned to either boot from its contents.

The two `launchd` rotations can be distinguished independently by their
SpringBoard and BackBoard `running` timestamps. For the diagnostic job they
record the launch proxy being spawned at **288.634 / 212.227 s** and
`SOURCE_ATTACH` at **291.185 / 214.047 s**. Neither rotation contains an exit
record labelled with that job. The helper's output and the native BackBoard
messages are evidence from different processes.
