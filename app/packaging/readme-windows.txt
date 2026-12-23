Wishes @VERSION@ for Windows (64-bit): the Digitone II on your PC, as an app and as a plugin.

NOT TESTED WITH A REAL DIGITONE II ON WINDOWS YET. It was tested there with a simulated one.

App:      keep Wishes.exe and dn2d.exe in one folder, start Wishes.exe. It is not signed: Windows asks before it starts it.
Plugin:   copy what your host uses, then restart the host.
            VST3\Wishes.vst3 (the whole folder)  to  %LOCALAPPDATA%\Programs\Common\VST3
            CLAP\Wishes.clap and CLAP\dn2d.exe   to  %LOCALAPPDATA%\Programs\Common\CLAP

Digitone II: SETTINGS > SYSTEM > USB CONFIG: Overbridge. Windows needs its own USB driver (WinUSB) on the Digitone II's first
interface (USB ID 1935 0B34, interface 0), set with the free tool Zadig. Elektron's Overbridge does not find the Digitone II then,
until its driver is put back in the Device Manager.

Not made or supported by Elektron. Source and licence: https://github.com/w0ts/dn2-wishes (folder app).
