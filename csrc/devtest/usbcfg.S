| REMOTE CONTROL in USB CONFIG (csrc/devtest/usbcfg.c): the jmp in UsbConfigMenuView::rebuild and the label's
| invoker (a std::string returned through %a0, which C cannot say).

        .text
| rebuild 0x40104f42 at 0x40105220, its three choices added (was: movea.l (%a2),%a0 ; clr.l -(%sp) ;
| move.l %d6,-(%sp), then the cursor put back through the view's vtable slot 0x1c). %a2 the view, %d6 the cursor;
| d0, d1, a0, a1 are dead here (a0 is written next).
        .globl  dt_usb_rebuild
dt_usb_rebuild:
        move.l  %a2, -(%sp)
        jsr     dt_usb_item
        addq.l  #4, %sp
        movea.l (%a2), %a0
        clr.l   -(%sp)
        move.l  %d6, -(%sp)
        jmp     0x40105226

| the label: std::string("REMOTE CONTROL") into %a0, as stock's 0x40104782 builds "OVERBRIDGE"
        .globl  dt_usb_label
dt_usb_label:
        link.w  %fp, #-4
        move.l  %d2, -(%sp)
        pea     -1(%fp)                         | the allocator
        pea     dt_usb_name
        move.l  %a0, %d2
        move.l  %a0, -(%sp)
        jsr     0x401CEAB8                      | std::string(s, alloc)
        lea     12(%sp), %sp
        move.l  %d2, %d0
        move.l  -8(%fp), %d2
        unlk    %fp
        rts

dt_usb_name:
        .asciz  "REMOTE CONTROL"
        .align  2

| 2026-12-02 (the User: USB CONFIG shows the automatic switch while it is on): USB AUDIO/MIDI's label invoker, put
| in rebuild's third choice instead of stock's 0x401047d2 (coldfire.py). The switch on (usbfs.c usbfs_saved != 0:
| a full-speed host made mode 5 out of the saved 6 or 2): "AUDIO+MIDI (JANK)"; the box stays the saved setting's
| (stock's draw, never written). Off: stock's own invoker, its arguments and %a0 untouched ("USB AUDIO/MIDI").
| The row's room (measured): the label from x 42, the box from x 112; "AUDIO+MIDI (JANK)" covers x 42..105.
        .globl  dt_usb_audio_label
dt_usb_audio_label:
        tst.l   usbfs_saved
        bne.s   1f
        jmp     0x401047D2
1:      link.w  %fp, #-4
        move.l  %d2, -(%sp)
        pea     -1(%fp)                         | the allocator
        pea     dt_usb_jank_name
        move.l  %a0, %d2
        move.l  %a0, -(%sp)
        jsr     0x401CEAB8                      | std::string(s, alloc), as dt_usb_label
        lea     12(%sp), %sp
        move.l  %d2, %d0
        move.l  -8(%fp), %d2
        unlk    %fp
        rts

dt_usb_jank_name:
        .asciz  "AUDIO+MIDI (JANK)"
        .align  2
