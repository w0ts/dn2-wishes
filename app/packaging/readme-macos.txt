Wishes @VERSION@ for macOS (Apple silicon): the Digitone II on your Mac, as an app and as a plugin.

App:      drag Wishes to Applications.
Plugin:   drop what your host uses onto its folder in this window (the system Library, for every user):
            Wishes.vst3       to  VST3         (Ableton Live, Bitwig, Cubase, Reaper ...)
            Wishes.component  to  Components   (Logic, GarageBand)
            Wishes.clap       to  CLAP         (Bitwig, Reaper)
          A Mac that never had a CLAP plug-in has no CLAP folder yet: create /Library/Audio/Plug-Ins/CLAP first, then drop.
          "Open Plug-Ins folder" opens the plug-in folder in your own home instead. Restart the host after copying.

Digitone II: SETTINGS > SYSTEM > USB CONFIG: Overbridge. The app and the plugin talk to it directly. Elektron's Overbridge driver
(System Settings, Login Items & Extensions, Driver Extensions) must be off: only one program can hold the Digitone II.

Not made or supported by Elektron. Source and licence: https://github.com/w0ts/dn2-wishes (folder app).
