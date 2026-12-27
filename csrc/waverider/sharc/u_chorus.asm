// u_chorus.asm -- RIFT's CHORUS (machine type 44) as a genie unit. RIFT by De-Pattern (DN2-Rift),
// AGPL-3.0 (src/dnfw/rift/NOTICE.md). GENERATED from dnfw.rift.genie (unit); do not edit.

.SECTION/PM seg_pmco;

.GLOBAL wr_rift_u_chorus.;
wr_rift_u_chorus.:
      R0 = -0x6effff00;
      I5 = R0;                          // the hot scratch's base + WIN words (area 1)
      R0 = DM(0x26fc0c);
      R0 = PASS R0;
      IF EQ JUMP 0x822020;                   // -> wr_uchr_else_1.
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 5;
      R11 = -0x70000000;
      R12 = R11 + R12;
      I2 = R12;                         // this slot's CHORUS voice (area 0)
      DM(-49, I5) = R12;
      R0 = R0 - R0;                     // 0
      DM(3, I2) = R0;
      DM(7, I2) = R0;
.GLOBAL wr_uchr_else_1.;
wr_uchr_else_1.:
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 5;
      R11 = -0x70000000;
      R12 = R11 + R12;
      I2 = R12;                         // this slot's CHORUS voice (area 0)
      DM(-49, I5) = R12;
      R0 = DM(0x25c4ac);
      R0 = LSHIFT R0 BY -16;
      R1 = 0x1;
      R9 = DM(0x26fc04);
      R1 = LSHIFT R1 BY R9;
      R0 = R0 AND R1;
      DM(-50, I5) = R0;
      R9 = DM(0x26fc04);
      R10 = R9 + R9;
      R12 = 0x25c48e;
      R0 = R12 + R10;
      I12 = 0x82204e;                        // return address - 1: wr_uchr_ret_2. - 1
      JUMP 0x8226db;                         // -> wr_uchr_sub_half.
.GLOBAL wr_uchr_ret_2.;
wr_uchr_ret_2.:
      R8 = PASS R0;
      R12 = -0x8;
      F8 = FLOAT R8 BY R12;
      DM(-55, I5) = R8;
      R0 = DM(3, I2);
      R1 = 0x43485221;
      COMP(R0, R1);
      IF EQ JUMP 0x822070;                   // -> wr_uchr_else_3.
      R12 = DM(-49, I5);
      I4 = R12;
      R5 = R5 - R5;                     // 0.0
      R10 = 0x4;
.GLOBAL wr_uchr_loop_4.;
wr_uchr_loop_4.:
      DM(I4, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP 0x822066;                   // -> wr_uchr_loop_4.
      R0 = 0x43485221;
      DM(3, I2) = R0;
.GLOBAL wr_uchr_else_3.;
wr_uchr_else_3.:
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x26fcd0;
      R12 = R11 + R12;
      I1 = R12;
      R0 = R0 - R0;                     // 0
      DM(0, I1) = R0;
      R0 = DM(-50, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x82208c;                   // -> wr_uchr_else_5.
      R0 = R0 - R0;                     // 0
      DM(7, I2) = R0;
      JUMP 0x822109;                         // -> wr_uchr_fi_6.
.GLOBAL wr_uchr_else_5.;
wr_uchr_else_5.:
      R0 = DM(0, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x822109;                   // -> wr_uchr_else_7.
      R0 = DM(7, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x8220f7;                   // -> wr_uchr_else_8.
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x254a60;
      R12 = R11 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      I1 = R0;
      R7 = R7 - R7;                     // 0.0
      R13 = PASS R7;
      R10 = 0x20;
.GLOBAL wr_uchr_loop_9.;
wr_uchr_loop_9.:
      R6 = DM(I1, M6);
      F7 = MAX(F7, F6);
      F6 = F13 - F6;
      F7 = MAX(F7, F6);
      R10 = R10 - 1;
      IF NE JUMP 0x8220ad;                   // -> wr_uchr_loop_9.
      R0 = DM(7, I2);
      R12 = 0x37800000;                 // 1.52587890625e-05
      COMP(F7, F12);
      IF GE JUMP 0x8220e7;                   // -> wr_uchr_else_10.
      R13 = DM(0x26fc04);
      R11 = LSHIFT R13 BY 5;
      R13 = LSHIFT R13 BY 2;
      R11 = R11 + R13;
      R13 = LSHIFT R13 BY 1;
      R11 = R11 + R13;
      R13 = 0x2547c8;
      R11 = R11 + R13;
      I1 = R11;
      R7 = DM(0, I1);
      F7 = F7 + F12;
      R11 = R11 - R11;                  // 0.0
      COMP(F7, F11);
      IF GT JUMP 0x8220e0;                   // -> wr_uchr_else_11.
      JUMP 0x8220e4;                         // -> wr_uchr_fi_12.
.GLOBAL wr_uchr_else_11.;
wr_uchr_else_11.:
      R11 = 0x1;
      R0 = R11 + R0;
.GLOBAL wr_uchr_fi_12.;
wr_uchr_fi_12.:
      JUMP 0x8220e9;                         // -> wr_uchr_fi_13.
.GLOBAL wr_uchr_else_10.;
wr_uchr_else_10.:
      R0 = 0x1;
.GLOBAL wr_uchr_fi_13.;
wr_uchr_fi_13.:
      DM(7, I2) = R0;
      R12 = 0x40;
      COMP(R0, R12);
      IF LE JUMP 0x8220f4;                   // -> wr_uchr_else_14.
      R0 = R0 - R0;                     // 0
      DM(0, I2) = R0;
.GLOBAL wr_uchr_else_14.;
wr_uchr_else_14.:
      JUMP 0x822109;                         // -> wr_uchr_fi_15.
.GLOBAL wr_uchr_else_8.;
wr_uchr_else_8.:
      R10 = DM(0x26fc04);
      R0 = 0x1;
      R0 = LSHIFT R0 BY R10;
      R11 = DM(0x25c4b0);
      R0 = R0 AND R11;
      IF EQ JUMP 0x822109;                   // -> wr_uchr_else_16.
      R0 = 0x1;
      DM(7, I2) = R0;
.GLOBAL wr_uchr_else_16.;
wr_uchr_else_16.:
.GLOBAL wr_uchr_fi_15.;
wr_uchr_fi_15.:
.GLOBAL wr_uchr_else_7.;
wr_uchr_else_7.:
.GLOBAL wr_uchr_fi_6.;
wr_uchr_fi_6.:
      R0 = DM(0, I2);
      R1 = DM(-50, I5);
      R0 = R0 OR R1;
      IF EQ JUMP 0x822198;                   // -> wr_uchr_else_17.
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 7;
      R13 = LSHIFT R9 BY 4;
      R12 = R12 + R13;
      R13 = LSHIFT R9 BY 1;
      R10 = R12 + R13;
      DM(-60, I5) = R10;
      R0 = 0x10;
      DM(-63, I5) = R0;
      R0 = -0x6e000000;
      DM(-58, I5) = R0;
      R0 = -0x6effffbc;
      DM(-59, I5) = R0;
.GLOBAL wr_uchr_vloop_18.;
wr_uchr_vloop_18.:
      R12 = DM(-58, I5);
      I3 = R12;
      R10 = DM(0, I3);
      R12 = DM(-60, I5);
      R10 = R12 + R10;
      R12 = 0x25c48c;
      R0 = R12 + R10;
      I12 = 0x822144;                        // return address - 1: wr_uchr_ret_19. - 1
      JUMP 0x8226db;                         // -> wr_uchr_sub_half.
.GLOBAL wr_uchr_ret_19.;
wr_uchr_ret_19.:
      R4 = PASS R0;
      R4 = LSHIFT R4 BY -8;
      R12 = DM(-58, I5);
      I3 = R12;
      R12 = DM(1, I3);
      R4 = MIN(R4, R12);
      R5 = DM(3, I3);
      R5 = PASS R5;
      IF EQ JUMP 0x822161;                   // -> wr_uchr_else_20.
      R12 = R12 - R12;                  // 0
      F4 = FLOAT R4 BY R12;
      F4 = F4 * F5;
      R6 = 0x3f008312;                  // 0.5019999742507935
      F4 = F4 + F6;
      R4 = TRUNC F4;
.GLOBAL wr_uchr_else_20.;
wr_uchr_else_20.:
      R12 = DM(-58, I5);
      I3 = R12;
      R12 = DM(2, I3);
      R12 = PASS R12;
      IF EQ JUMP 0x822175;                   // -> wr_uchr_else_21.
      R4 = R4 * R12 (SSI);
      R4 = LSHIFT R4 BY -7;
      R13 = 0x1;
      R12 = R12 - R13;
      R4 = MIN(R4, R12);
.GLOBAL wr_uchr_else_21.;
wr_uchr_else_21.:
      R12 = R12 - R12;                  // 0
      F4 = FLOAT R4 BY R12;
      R12 = DM(-59, I5);
      I3 = R12;
      DM(0, I3) = R4;
      R13 = DM(-58, I5);
      R12 = 0x10;
      R13 = R12 + R13;
      DM(-58, I5) = R13;
      R13 = DM(-59, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(-59, I5) = R13;
      R0 = DM(-63, I5);
      R12 = 0x1;
      R0 = R0 - R12;
      DM(-63, I5) = R0;
      IF NE JUMP 0x822130;                   // -> wr_uchr_vloop_18.
.GLOBAL wr_uchr_else_17.;
wr_uchr_else_17.:
      R9 = DM(0x26fc04);
      R10 = R9 + R9;
      R12 = 0x25cee6;
      R0 = R12 + R10;
      I12 = 0x8221a7;                        // return address - 1: wr_uchr_ret_22. - 1
      JUMP 0x8226db;                         // -> wr_uchr_sub_half.
.GLOBAL wr_uchr_ret_22.;
wr_uchr_ret_22.:
      R4 = PASS R0;
      R12 = 0xf;
      R4 = R4 AND R12;
      DM(-56, I5) = R4;
      R0 = DM(-50, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x8221d9;                   // -> wr_uchr_else_23.
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x26fc90;
      R12 = R11 + R12;
      I1 = R12;
      R0 = R0 - R0;                     // 0
      DM(0, I1) = R0;
      R0 = 0x1;
      DM(0, I2) = R0;
      R9 = DM(-56, I5);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x26fd50;
      R12 = R11 + R12;
      I1 = R12;
      R9 = DM(0x26fc04);
      DM(0, I1) = R9;
.GLOBAL wr_uchr_else_23.;
wr_uchr_else_23.:
      R0 = DM(0, I2);
      R0 = PASS R0;
      IF NE JUMP 0x8221fb;                   // -> wr_uchr_else_24.
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x254a60;
      R12 = R11 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      I4 = R0;                          // the slot's buffer
      R5 = R5 - R5;                     // 0.0
      R10 = 0x20;
.GLOBAL wr_uchr_loop_25.;
wr_uchr_loop_25.:
      DM(I4, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP 0x8221f3;                   // -> wr_uchr_loop_25.
      JUMP 0x8222c5;                         // -> wr_uchr_fi_26.
.GLOBAL wr_uchr_else_24.;
wr_uchr_else_24.:
      R9 = DM(-56, I5);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x26fd50;
      R12 = R11 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      R9 = DM(0x26fc04);
      COMP(R0, R9);
      IF NE JUMP 0x8222a9;                   // -> wr_uchr_else_27.
      R9 = DM(-56, I5);
      R12 = 0x4400;
      R10 = R9 * R12 (SSI);
      R12 = -0x6cffffc8;
      R10 = R12 + R10;
      I4 = R10;                         // the track's last rendered block
      R0 = DM(0, I4);
      R8 = DM(0x2de118);
      COMP(R0, R8);
      IF NE JUMP 0x82224c;                   // -> wr_uchr_else_28.
      R1 = DM(-50, I5);
      R1 = PASS R1;
      IF EQ JUMP 0x822230;                   // -> wr_uchr_else_29.
      R1 = 0x1;
      DM(1, I4) = R1;
.GLOBAL wr_uchr_else_29.;
wr_uchr_else_29.:
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x254a60;
      R12 = R11 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      I4 = R0;                          // the slot's buffer
      R5 = R5 - R5;                     // 0.0
      R10 = 0x20;
.GLOBAL wr_uchr_loop_30.;
wr_uchr_loop_30.:
      DM(I4, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP 0x822244;                   // -> wr_uchr_loop_30.
      JUMP 0x8222a6;                         // -> wr_uchr_fi_31.
.GLOBAL wr_uchr_else_28.;
wr_uchr_else_28.:
      R12 = 0x2;
      R11 = R12 + R0;
      R1 = DM(-50, I5);
      R1 = PASS R1;
      IF EQ JUMP 0x82228e;                   // -> wr_uchr_else_32.
      COMP(R11, R8);
      IF GE JUMP 0x82228e;                   // -> wr_uchr_else_33.
      R0 = DM(-14, I4);
      R1 = 0x43485254;
      COMP(R0, R1);
      IF NE JUMP 0x82228e;                   // -> wr_uchr_else_34.
      R0 = DM(-3, I4);
      R0 = LSHIFT R0 BY -23;
      R12 = 0xff;
      R0 = R0 AND R12;
      R12 = 0x80;
      COMP(R0, R12);
      IF GE JUMP 0x82228e;                   // -> wr_uchr_else_35.
      R12 = I4;
      R11 = 0x8;
      R12 = R12 + R11;
      I3 = R12;
      R10 = 0x401;
      S10 = R10;
      BIT SET MODE1 0xA00000;
      NOP;
      R0 = R0 XOR R0;
      LCNTR = R10, DO wr_uchr_hwend_36. UNTIL LCE;
      R1 = PASS R1, DM(I3, 2) = F0;
.GLOBAL wr_uchr_hwend_36.;
wr_uchr_hwend_36.:
      R1 = PASS R1, DM(I3, 2) = F0;
      BIT CLR MODE1 0xA00000;
      NOP;
.GLOBAL wr_uchr_else_35.;
wr_uchr_else_35.:
.GLOBAL wr_uchr_else_34.;
wr_uchr_else_34.:
.GLOBAL wr_uchr_else_33.;
wr_uchr_else_33.:
.GLOBAL wr_uchr_else_32.;
wr_uchr_else_32.:
      I12 = 0x822293;                        // return address - 1: wr_uchr_rret_37. - 1
      JUMP 0x8222cc;                         // -> wr_uchr_rt_ch_render.
.GLOBAL wr_uchr_rret_37.;
wr_uchr_rret_37.:
      R9 = DM(-56, I5);
      R12 = 0x4400;
      R10 = R9 * R12 (SSI);
      R12 = -0x6cffffc8;
      R10 = R12 + R10;
      I4 = R10;
      R8 = DM(0x2de118);
      DM(0, I4) = R8;
.GLOBAL wr_uchr_fi_31.;
wr_uchr_fi_31.:
      JUMP 0x8222c5;                         // -> wr_uchr_fi_38.
.GLOBAL wr_uchr_else_27.;
wr_uchr_else_27.:
      R0 = R0 - R0;                     // 0
      DM(0, I2) = R0;
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x254a60;
      R12 = R11 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      I4 = R0;                          // the slot's buffer
      R5 = R5 - R5;                     // 0.0
      R10 = 0x20;
.GLOBAL wr_uchr_loop_39.;
wr_uchr_loop_39.:
      DM(I4, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP 0x8222c0;                   // -> wr_uchr_loop_39.
.GLOBAL wr_uchr_fi_38.;
wr_uchr_fi_38.:
.GLOBAL wr_uchr_fi_26.;
wr_uchr_fi_26.:
      R12 = DM(0x26fc08);
      I12 = R12;
      JUMP (M14, I12);                  // back to the RIFT walk
.GLOBAL wr_uchr_rt_ch_render.;
wr_uchr_rt_ch_render.:
      DM(7, I5) = I12;                  // the return address, in its own word
      R0 = DM(-47, I5);
      R0 = TRUNC F0;
      DM(-52, I5) = R0;
      DM(-53, I5) = R0;
      R8 = DM(0x2de118);
      R8 = LSHIFT R8 BY 5;
      R8 = R8 OR R0;
      R9 = DM(-56, I5);
      R13 = LSHIFT R9 BY 2;
      R12 = 0x26fdd0;
      R13 = R12 + R13;
      I1 = R13;
      DM(0, I1) = R8;
      R0 = DM(-52, I5);
      R12 = 0x3;
      COMP(R0, R12);
      IF LT JUMP 0x822357;                   // -> wr_uchr_else_40.
      R0 = R0 - R0;                     // 0
      DM(-54, I5) = R0;
      R0 = 0x10;
      DM(-63, I5) = R0;
.GLOBAL wr_uchr_vloop_41.;
wr_uchr_vloop_41.:
      R0 = DM(-53, I5);
      R12 = 0x3;
      R9 = R0 - R12;
      R9 = PASS R9;
      IF LT JUMP 0x82233a;                   // -> wr_uchr_else_42.
      R10 = DM(-56, I5);
      COMP(R9, R10);
      IF NE JUMP 0x822314;                   // -> wr_uchr_else_43.
      R12 = 0x1;
      R0 = LSHIFT R12 BY R10;
      DM(-54, I5) = R0;
      R0 = R0 - R0;                     // 0
      JUMP 0x822338;                         // -> wr_uchr_fi_44.
.GLOBAL wr_uchr_else_43.;
wr_uchr_else_43.:
      R13 = LSHIFT R9 BY 2;
      R12 = 0x26fdd0;
      R13 = R12 + R13;
      I1 = R13;
      R1 = DM(0, I1);
      R8 = DM(0x2de118);
      R8 = LSHIFT R8 BY 5;
      R2 = LSHIFT R1 BY -5;
      R2 = LSHIFT R2 BY 5;
      R8 = R8 - R2;
      R12 = 0x1f;
      R0 = R1 AND R12;
      R12 = -0x21;
      R8 = R8 AND R12;
      IF EQ JUMP 0x822338;                   // -> wr_uchr_else_45.
      R0 = R0 - R0;                     // 0
.GLOBAL wr_uchr_else_45.;
wr_uchr_else_45.:
.GLOBAL wr_uchr_fi_44.;
wr_uchr_fi_44.:
      DM(-53, I5) = R0;
.GLOBAL wr_uchr_else_42.;
wr_uchr_else_42.:
      R0 = DM(-63, I5);
      R12 = 0x1;
      R0 = R0 - R12;
      DM(-63, I5) = R0;
      IF NE JUMP 0x8222fa;                   // -> wr_uchr_vloop_41.
      R9 = DM(-52, I5);
      R12 = 0x3;
      R9 = R9 - R12;
      R13 = LSHIFT R9 BY 2;
      R12 = 0x26fe10;
      R13 = R12 + R13;
      I1 = R13;
      R0 = DM(-54, I5);
      DM(0, I1) = R0;
.GLOBAL wr_uchr_else_40.;
wr_uchr_else_40.:
      R0 = DM(-47, I5);
      DM(-51, I5) = R0;
      R0 = TRUNC F0;
      DM(-52, I5) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(-61, I5) = R0;
      R0 = DM(-46, I5);
      R1 = 0x3f000000;                  // 0.5
      COMP(F0, F1);
      IF LE JUMP 0x82237d;                   // -> wr_uchr_else_46.
      R0 = DM(-46, I5);
      R1 = 0x42c00000;                  // 96.0
      F0 = F0 - F1;
      R1 = 0x3d83ad4c;                  // 0.06429538130760193
      F0 = F0 * F1;
      I12 = 0x82237a;                        // return address - 1: wr_uchr_ret_47. - 1
      JUMP 0x8226f3;                         // -> wr_uchr_sub_o_exp2.
.GLOBAL wr_uchr_ret_47.;
wr_uchr_ret_47.:
      DM(-61, I5) = R0;
.GLOBAL wr_uchr_else_46.;
wr_uchr_else_46.:
      R0 = 0x3f000000;                  // 0.5
      DM(-64, I5) = R0;
      DM(-62, I5) = R0;
      R0 = 0x268538;
      DM(-53, I5) = R0;
      R0 = DM(-52, I5);
      R12 = 0x1;
      COMP(R0, R12);
      IF NE JUMP 0x822399;                   // -> wr_uchr_else_48.
      R0 = 0x3f800000;                  // 1.0
      DM(-64, I5) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(-62, I5) = R0;
.GLOBAL wr_uchr_else_48.;
wr_uchr_else_48.:
      R0 = DM(-52, I5);
      R12 = 0x2;
      COMP(R0, R12);
      IF NE JUMP 0x8223a9;                   // -> wr_uchr_else_49.
      R0 = R0 - R0;                     // 0.0
      DM(-64, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      DM(-62, I5) = R0;
.GLOBAL wr_uchr_else_49.;
wr_uchr_else_49.:
      R0 = DM(-52, I5);
      R12 = 0x3;
      COMP(R0, R12);
      IF LT JUMP 0x8223f5;                   // -> wr_uchr_else_50.
      R0 = DM(-52, I5);
      R12 = 0x3;
      R9 = R0 - R12;
      R10 = LSHIFT R9 BY 8;
      R12 = 0x259f68;
      R10 = R12 + R10;
      DM(-53, I5) = R10;
      R10 = DM(-56, I5);
      COMP(R9, R10);
      IF NE JUMP 0x8223ca;                   // -> wr_uchr_else_51.
      R0 = R0 - R0;                     // 0.0
      DM(-61, I5) = R0;
.GLOBAL wr_uchr_else_51.;
wr_uchr_else_51.:
      R10 = DM(-56, I5);
      R13 = LSHIFT R10 BY 2;
      R12 = 0x26fe10;
      R13 = R12 + R13;
      I1 = R13;
      R12 = 0x1;
      R0 = LSHIFT R12 BY R9;
      DM(0, I1) = R0;
      R13 = LSHIFT R9 BY 2;
      R12 = 0x26fe10;
      R13 = R12 + R13;
      I1 = R13;
      R0 = DM(0, I1);
      R12 = R12 - R12;                  // 0
      R12 = R12 - R10;
      R13 = LSHIFT R0 BY R12;
      R12 = 0x1;
      R13 = R13 AND R12;
      IF EQ JUMP 0x8223f5;                   // -> wr_uchr_else_52.
      R0 = R0 - R0;                     // 0.0
      DM(-61, I5) = R0;
.GLOBAL wr_uchr_else_52.;
wr_uchr_else_52.:
.GLOBAL wr_uchr_else_50.;
wr_uchr_else_50.:
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x254a60;
      R12 = R11 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      DM(-54, I5) = R0;
      I4 = R0;                          // the slot's buffer
      R12 = DM(-53, I5);
      I1 = R12;
      R5 = DM(-64, I5);
      R6 = DM(-62, I5);
      R7 = DM(-61, I5);
      R3 = R3 - R3;                     // 0.0
      COMP(F7, F3);
      IF NE JUMP 0x822421;                   // -> wr_uchr_else_53.
      R10 = 0x20;
.GLOBAL wr_uchr_loop_54.;
wr_uchr_loop_54.:
      DM(I4, M6) = F3;
      R10 = R10 - 1;
      IF NE JUMP 0x822419;                   // -> wr_uchr_loop_54.
      JUMP 0x822431;                         // -> wr_uchr_fi_55.
.GLOBAL wr_uchr_else_53.;
wr_uchr_else_53.:
      R10 = 0x20;
.GLOBAL wr_uchr_loop_56.;
wr_uchr_loop_56.:
      R0 = DM(0, I1);
      R1 = DM(32, I1);
      F0 = F0 * F5;
      F1 = F1 * F6;
      F0 = F0 + F1;
      F0 = F0 * F7;
      DM(I4, M6) = F0;
      R2 = DM(I1, M6);
      R10 = R10 - 1;
      IF NE JUMP 0x822423;                   // -> wr_uchr_loop_56.
.GLOBAL wr_uchr_fi_55.;
wr_uchr_fi_55.:
      R0 = DM(-45, I5);
      DM(-31, I5) = R0;
      R0 = DM(-44, I5);
      DM(-30, I5) = R0;
      R0 = DM(-43, I5);
      DM(-29, I5) = R0;
      R0 = DM(-42, I5);
      DM(-28, I5) = R0;
      R0 = DM(-41, I5);
      DM(-27, I5) = R0;
      R0 = 0x42fe0000;                  // 127.0
      DM(-26, I5) = R0;
      R0 = DM(-39, I5);
      DM(-25, I5) = R0;
      R0 = 0x42800000;                  // 64.0
      DM(-24, I5) = R0;
      R9 = DM(-56, I5);
      R12 = 0x4400;
      R10 = R9 * R12 (SSI);
      R12 = -0x6d000000;
      R10 = R12 + R10;
      I2 = R10;                         // the track's chorus state
      R12 = 0x40;
      R11 = R10 + R12;
      DM(1, I5) = R11;
      DM(2, I5) = R11;
      R0 = DM(11, I2);
      R0 = LSHIFT R0 BY -23;
      R12 = 0xff;
      R0 = R0 AND R12;
      R12 = 0x80;
      COMP(R0, R12);
      IF LT JUMP 0x822479;                   // -> wr_uchr_else_57.
      R0 = R0 - R0;                     // 0
      DM(0, I2) = R0;
.GLOBAL wr_uchr_else_57.;
wr_uchr_else_57.:
      R0 = DM(0, I2);
      R1 = 0x43485254;
      COMP(R0, R1);
      IF EQ JUMP 0x8224b0;                   // -> wr_uchr_else_58.
      R12 = I2;
      I3 = R12;
      R10 = 0x405;
      S10 = R10;
      BIT SET MODE1 0xA00000;
      NOP;
      R0 = R0 XOR R0;
      LCNTR = R10, DO wr_uchr_hwend_59. UNTIL LCE;
      R1 = PASS R1, DM(I3, 2) = F0;
.GLOBAL wr_uchr_hwend_59.;
wr_uchr_hwend_59.:
      R1 = PASS R1, DM(I3, 2) = F0;
      BIT CLR MODE1 0xA00000;
      NOP;
      R0 = -0x40800000;                 // -1.0
      DM(2, I2) = R0;
      DM(4, I2) = R0;
      R0 = DM(-31, I5);
      R1 = -0x3ef908b5;                 // -8.43537425994873
      F0 = F0 * F1;
      DM(5, I2) = R0;
      R0 = 0x43485254;
      DM(0, I2) = R0;
.GLOBAL wr_uchr_else_58.;
wr_uchr_else_58.:
      R0 = DM(-38, I5);
      R0 = TRUNC F0;
      R1 = DM(-50, I5);
      R3 = DM(15, I2);
      R1 = R1 OR R3;
      R3 = R3 - R3;                     // 0
      DM(15, I2) = R3;
      R0 = PASS R0;
      IF EQ JUMP 0x8224ce;                   // -> wr_uchr_else_60.
      R1 = PASS R1;
      IF EQ JUMP 0x8224ce;                   // -> wr_uchr_else_61.
      R0 = -0x40800000;                 // -1.0
      DM(2, I2) = R0;
      DM(4, I2) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(3, I2) = R0;
.GLOBAL wr_uchr_else_61.;
wr_uchr_else_61.:
.GLOBAL wr_uchr_else_60.;
wr_uchr_else_60.:
      R8 = DM(-54, I5);
      I0 = R8;                          // the 16 samples
      I12 = 0x8224d7;                        // return address - 1: wr_uchr_rret_62. - 1
      JUMP 0x822514;                         // -> wr_uchr_rt_ch_block.
.GLOBAL wr_uchr_rret_62.;
wr_uchr_rret_62.:
      R8 = DM(-54, I5);
      R12 = 0x40;
      R8 = R8 + R12;
      I0 = R8;                          // the 16 samples
      I12 = 0x8224e4;                        // return address - 1: wr_uchr_rret_63. - 1
      JUMP 0x822514;                         // -> wr_uchr_rt_ch_block.
.GLOBAL wr_uchr_rret_63.;
wr_uchr_rret_63.:
      R0 = DM(-40, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = 0x3fa28f5c;                  // 1.2699999809265137
      F0 = F0 * F1;
      DM(-57, I5) = R0;
      R12 = DM(-54, I5);
      I4 = R12;
      R7 = DM(-57, I5);
      R10 = 0x20;
.GLOBAL wr_uchr_loop_64.;
wr_uchr_loop_64.:
      R0 = DM(0, I4);
      F0 = F0 * F7;
      DM(I4, M6) = F0;
      R10 = R10 - 1;
      IF NE JUMP 0x8224f9;                   // -> wr_uchr_loop_64.
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 5;
      R11 = -0x70000000;
      R12 = R11 + R12;
      I2 = R12;                         // this slot's CHORUS voice (area 0)
      DM(-49, I5) = R12;
      I12 = DM(7, I5);
      JUMP (M14, I12);
.GLOBAL wr_uchr_rt_ch_block.;
wr_uchr_rt_ch_block.:
      DM(8, I5) = I12;                  // the return address, in its own word
      R0 = DM(13, I2);
      R12 = 0x80;
      COMP(R0, R12);
      IF GE JUMP 0x82252b;                   // -> wr_uchr_else_65.
      R12 = 0x1;
      R8 = DM(13, I2);
      R8 = R8 + R12;
      DM(13, I2) = R8;
      R0 = R0 - R0;                     // 0.0
      DM(-9, I5) = R0;
      JUMP 0x822530;                         // -> wr_uchr_fi_66.
.GLOBAL wr_uchr_else_65.;
wr_uchr_else_65.:
      R0 = 0x3eaaaaab;                  // 0.3333333432674408
      DM(-9, I5) = R0;
.GLOBAL wr_uchr_fi_66.;
wr_uchr_fi_66.:
      R0 = DM(-29, I5);
      F0 = F0 * F0;
      R1 = 0x3e156000;                  // 0.1458740234375
      F0 = F0 * F1;
      R1 = TRUNC F0;
      R2 = R2 - R2;                     // 0
      F2 = FLOAT R1 BY R2;
      COMP(F2, F0);
      IF LE JUMP 0x822544;                   // -> wr_uchr_else_67.
      R1 = 0x3f800000;                  // 1.0
      F2 = F2 - F1;
.GLOBAL wr_uchr_else_67.;
wr_uchr_else_67.:
      F0 = PASS F2;
      R1 = 0x33eb3333;                  // 1.095235333536948e-07
      F0 = F0 * F1;
      DM(-23, I5) = R0;                 // the LFO's increment
      R0 = DM(-31, I5);
      R1 = -0x3ef908b5;                 // -8.43537425994873
      F0 = F0 * F1;
      R1 = -0x3e74ae26;                 // -17.414966583251953
      F6 = F0 + F1;                     // the target
      R7 = DM(5, I2);
      R0 = TRUNC F7;
      R1 = R1 - R1;                     // 0
      F1 = FLOAT R0 BY R1;
      COMP(F1, F7);
      IF LE JUMP 0x822566;                   // -> wr_uchr_else_68.
      R0 = 0x3f800000;                  // 1.0
      F1 = F1 - F0;
.GLOBAL wr_uchr_else_68.;
wr_uchr_else_68.:
      F0 = PASS F1;
      F6 = F6 - F0;
      R0 = 0x3c96a6ab;                  // 0.018390020355582237
      F6 = F6 * F0;
      F8 = F7 + F6;                     // the new base
      DM(5, I2) = R8;
      DM(-16, I5) = R7;                 // the read position: the old base
      F0 = F8 - F7;
      R1 = 0x3d800000;                  // 0.0625
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 + F1;
      DM(-15, I5) = R0;                 // a sample: the base's ramp, and the line's advance
      R0 = DM(-30, I5);
      R1 = 0x3c000000;                  // 0.0078125
      F0 = F0 * F1;
      R1 = DM(6, I2);
      F0 = F0 - F1;
      R2 = 0x3c96a6ab;                  // 0.018390020355582237
      F0 = F0 * F2;
      F1 = F1 + F0;
      DM(6, I2) = R1;
      R0 = 0x418b51da;                  // 17.414966583251953
      F0 = F8 + F0;
      F0 = F1 * F0;
      R1 = R1 - R1;                     // 0.0
      F0 = F1 - F0;                     // the new depth
      R1 = DM(7, I2);
      DM(-18, I5) = R1;
      DM(7, I2) = R0;
      F0 = F0 - F1;
      R1 = 0x3d800000;                  // 0.0625
      F0 = F0 * F1;
      DM(-17, I5) = R0;
      R0 = DM(-25, I5);
      R0 = TRUNC F0;
      R0 = LSHIFT R0 BY 2;
      R12 = -0x6dffff00;
      R0 = R12 + R0;
      I1 = R0;
      R0 = DM(0, I1);
      DM(-14, I5) = R0;
      R0 = DM(-27, I5);
      R1 = -0x44000000;                 // -0.0078125
      F0 = F0 * F1;
      R1 = -0x44028f00;                 // -0.007734417915344238
      F0 = F0 + F1;
      DM(-13, I5) = R0;
      R1 = 0x3f800000;                  // 1.0
      F1 = F1 - F0;
      R0 = 0x3f000000;                  // 0.5
      F1 = F1 * F0;
      DM(-12, I5) = R1;
      R0 = DM(-28, I5);
      R1 = 0x3c000000;                  // 0.0078125
      F0 = F0 * F1;
      DM(-11, I5) = R0;
      R1 = 0x3f800000;                  // 1.0
      F1 = F1 - F0;
      DM(-10, I5) = R1;
      R8 = DM(1, I2);
      DM(3, I5) = R8;
      DM(-6, I5) = R8;                  // the block's first write position: the reads' origin
      R13 = DM(2, I2);
      R14 = DM(3, I2);
      R15 = DM(4, I2);
      R8 = I0;
      DM(6, I5) = R8;
      R11 = 0x10;
.GLOBAL wr_uchr_loop_69.;
wr_uchr_loop_69.:
      F6 = PASS F14;                    // s
      F7 = PASS F13;                    // c
      R2 = DM(-23, I5);
      F3 = F15 * F2;
      F14 = F14 - F3;
      F15 = PASS F13;
      F3 = F6 * F2;
      F13 = F13 + F3;
      R2 = 0x3f800000;                  // 1.0
      F13 = MIN(F13, F2);
      F14 = MIN(F14, F2);
      R2 = -0x40800000;                 // -1.0
      F13 = MAX(F13, F2);
      F14 = MAX(F14, F2);
      DM(-5, I5) = R6;
      R2 = -0x41000000;                 // -0.5
      F2 = F6 * F2;
      R3 = 0x3f5db3d7;                  // 0.8660253882408142
      F3 = F7 * F3;
      F4 = F2 + F3;
      DM(-4, I5) = R4;
      F4 = F2 - F3;
      DM(-3, I5) = R4;
      R8 = -0x6effff14;
      I4 = R8;                          // the voices' LFO values
      R0 = DM(-18, I5);
      R1 = DM(-16, I5);
      R8 = DM(-6, I5);
      R9 = DM(1, I5);
      R7 = R7 - R7;                     // 0.0
      R10 = 0x3;
.GLOBAL wr_uchr_loop_70.;
wr_uchr_loop_70.:
      R6 = DM(I4, M6);
      F2 = F6 * F0;
      F2 = F2 + F1;
      R3 = 0x45800000;                  // 4096.0
      F2 = F2 + F3;                     // made positive
      R3 = TRUNC F2;
      R4 = R4 - R4;                     // 0
      F4 = FLOAT R3 BY R4;
      F2 = F2 - F4;                     // the fraction
      R3 = R8 + R3;
      R12 = 0xfff;
      R3 = R3 AND R12;
      R3 = LSHIFT R3 BY 2;
      R3 = R9 + R3;
      I1 = R3;
      R4 = DM(0, I1);
      R5 = DM(1, I1);                   // the next word (word N is word 0 again)
      F5 = F5 - F4;
      F5 = F5 * F2;
      F4 = F4 + F5;
      F7 = F7 + F4;
      R10 = R10 - 1;
      IF NE JUMP 0x82262e;                   // -> wr_uchr_loop_70.
      DM(-8, I5) = R7;
      R8 = DM(3, I5);
      R9 = 0xfff;
      R3 = R8 AND R9;
      R10 = LSHIFT R3 BY 2;             // byte offset
      R0 = DM(-8, I5);
      R1 = DM(-9, I5);
      F0 = F0 * F1;                     // the wet sample
      DM(5, I5) = R0;
      R1 = DM(11, I2);
      DM(4, I5) = R1;
      F0 = F0 - F1;
      R2 = DM(-14, I5);
      F0 = F0 * F2;
      F1 = F1 + F0;
      DM(11, I2) = R1;
      R3 = DM(0, I0);
      R4 = 0x3db025d6;                  // 0.0860096663236618
      F3 = F3 * F4;                     // dry
      R4 = DM(-12, I5);
      F4 = F4 * F3;
      R5 = DM(4, I5);
      R1 = DM(-13, I5);
      F5 = F5 * F1;
      F4 = F4 + F5;
      R5 = 0x3f800000;                  // 1.0
      F4 = MIN(F4, F5);
      R5 = -0x40800000;                 // -1.0
      F4 = MAX(F4, F5);                 // into the line, held to +-1 as the chip's word
      R8 = DM(1, I5);
      R9 = R8 + R10;
      I1 = R9;
      DM(0, I1) = R4;
      R10 = PASS R10;
      IF NE JUMP 0x822699;                   // -> wr_uchr_else_71.
      DM(4096, I1) = R4;                // the guard word
.GLOBAL wr_uchr_else_71.;
wr_uchr_else_71.:
      R4 = DM(-10, I5);
      F4 = F4 * F3;
      R5 = DM(-11, I5);
      R0 = DM(5, I5);
      F5 = F5 * F0;
      F4 = F4 + F5;
      R5 = 0x413a068e;                  // 11.62660026550293
      F4 = F4 * F5;
      DM(0, I0) = R4;
      R8 = DM(3, I5);
      R12 = 0x1;
      R8 = R8 + R12;
      DM(3, I5) = R8;
      R0 = DM(-16, I5);
      R1 = DM(-15, I5);
      F0 = F0 + F1;
      DM(-16, I5) = R0;
      R0 = DM(-18, I5);
      R1 = DM(-17, I5);
      F0 = F0 + F1;
      DM(-18, I5) = R0;
      R8 = DM(6, I5);
      R12 = 0x4;
      R8 = R8 + R12;
      DM(6, I5) = R8;
      I0 = R8;
      R11 = R11 - 1;
      IF NE JUMP 0x8225ee;                   // -> wr_uchr_loop_69.
      DM(2, I2) = R13;
      DM(3, I2) = R14;
      DM(4, I2) = R15;
      R8 = DM(3, I5);
      R9 = 0xfff;
      R8 = R8 AND R9;
      DM(1, I2) = R8;
      I12 = DM(8, I5);
      JUMP (M14, I12);
.GLOBAL wr_uchr_sub_half.;
wr_uchr_sub_half.:
      R12 = 0x2;
      R1 = R0 AND R12;
      R12 = -0x4;
      R0 = R0 AND R12;
      I1 = R0;
      R0 = DM(0, I1);
      R1 = PASS R1;
      IF EQ JUMP 0x8226ed;                   // -> wr_uchr_else_72.
      R0 = LSHIFT R0 BY -16;
.GLOBAL wr_uchr_else_72.;
wr_uchr_else_72.:
      R12 = 0xffff;
      R0 = R0 AND R12;
      JUMP (M14, I12);
.GLOBAL wr_uchr_sub_o_exp2.;
wr_uchr_sub_o_exp2.:
      F15 = PASS F0;
      R12 = -0x3d040000;                // -126.0
      COMP(F15, F12);
      IF GE JUMP 0x822700;                   // -> wr_uchr_else_73.
      R15 = R15 - R15;                  // 0.0
      JUMP 0x82273f;                         // -> wr_uchr_fi_74.
.GLOBAL wr_uchr_else_73.;
wr_uchr_else_73.:
      R12 = 0x42fe0000;                 // 127.0
      F15 = MIN(F15, F12);
      R13 = TRUNC F15;
      R12 = R12 - R12;                  // 0
      F14 = FLOAT R13 BY R12;
      COMP(F15, F14);
      IF GE JUMP 0x822715;                   // -> wr_uchr_else_75.
      R12 = 0x3f800000;                 // 1.0
      F14 = F14 - F12;
      R12 = 0x1;
      R13 = R13 - R12;
.GLOBAL wr_uchr_else_75.;
wr_uchr_else_75.:
      F15 = F15 - F14;
      R14 = 0x396566fb;                 // 0.00021877505059819669
      F14 = F14 * F15;
      R12 = 0x3aa25ea2;                 // 0.0012387821916490793
      F14 = F14 + F12;
      F14 = F14 * F15;
      R12 = 0x3c1eac13;                 // 0.009684580378234386
      F14 = F14 + F12;
      F14 = F14 * F15;
      R12 = 0x3d633f72;                 // 0.05548042804002762
      F14 = F14 + F12;
      F14 = F14 * F15;
      R12 = 0x3e75fefc;                 // 0.2402305006980896
      F14 = F14 + F12;
      F14 = F14 * F15;
      R12 = 0x3f317214;                 // 0.6931469440460205
      F14 = F14 + F12;
      F14 = F14 * F15;
      R12 = 0x3f800000;                 // 1.0
      F14 = F14 + F12;
      R12 = 0x7f;
      R13 = R13 + R12;
      R13 = LSHIFT R13 BY 23;
      F15 = F14 * F13;
.GLOBAL wr_uchr_fi_74.;
wr_uchr_fi_74.:
      F0 = PASS F15;
      JUMP (M14, I12);
