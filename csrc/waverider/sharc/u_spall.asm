// u_spall.asm -- RIFT's SPALL (machine type 42) as a genie unit. RIFT by De-Pattern (DN2-Rift),
// AGPL-3.0 (src/dnfw/rift/NOTICE.md). GENERATED from dnfw.rift.genie (unit); do not edit.

.SECTION/PM seg_pmco;

.GLOBAL wr_rift_u_spall.;
wr_rift_u_spall.:
      R0 = -0x6effff00;
      I5 = R0;                          // the hot scratch's base + WIN words (area 1)
      R0 = DM(0x26fc0c);
      R0 = PASS R0;
      IF EQ JUMP 0x81a020;                   // -> wr_uspl_else_1.
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 7;
      R11 = -0x70000000;
      R12 = R11 + R12;
      I2 = R12;                         // this slot's SPALL voice (area 0)
      DM(-21, I5) = R12;
      R0 = R0 - R0;                     // 0
      DM(3, I2) = R0;
      DM(31, I2) = R0;
.GLOBAL wr_uspl_else_1.;
wr_uspl_else_1.:
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 7;
      R11 = -0x70000000;
      R12 = R11 + R12;
      I2 = R12;                         // this slot's SPALL voice (area 0)
      DM(-21, I5) = R12;
      R0 = DM(0x25c4ac);
      R0 = LSHIFT R0 BY -16;
      R1 = 0x1;
      R9 = DM(0x26fc04);
      R1 = LSHIFT R1 BY R9;
      R0 = R0 AND R1;
      DM(-25, I5) = R0;
      R9 = DM(0x26fc04);
      R10 = R9 + R9;
      R12 = 0x25c48e;
      R0 = R12 + R10;
      I12 = 0x81a04e;                        // return address - 1: wr_uspl_ret_2. - 1
      JUMP 0x81a9fa;                         // -> wr_uspl_sub_half.
.GLOBAL wr_uspl_ret_2.;
wr_uspl_ret_2.:
      R8 = PASS R0;
      R12 = -0x8;
      F8 = FLOAT R8 BY R12;
      DM(-42, I5) = R8;
      R0 = DM(3, I2);
      R1 = 0x53504c21;
      COMP(R0, R1);
      IF EQ JUMP 0x81a07c;                   // -> wr_uspl_else_3.
      R12 = DM(-21, I5);
      I4 = R12;
      R5 = R5 - R5;                     // 0.0
      R10 = 0x19;
.GLOBAL wr_uspl_loop_4.;
wr_uspl_loop_4.:
      DM(I4, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP 0x81a066;                   // -> wr_uspl_loop_4.
      R9 = DM(0x26fc04);
      R12 = 0x2545f491;
      R0 = R9 + R12;
      DM(4, I2) = R0;
      DM(5, I2) = R0;
      R0 = 0x53504c21;
      DM(3, I2) = R0;
.GLOBAL wr_uspl_else_3.;
wr_uspl_else_3.:
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x26fcd0;
      R12 = R11 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      R0 = PASS R0;
      IF EQ JUMP 0x81a094;                   // -> wr_uspl_else_5.
      R0 = R0 - R0;                     // 0
      DM(0, I1) = R0;
      DM(0, I2) = R0;
.GLOBAL wr_uspl_else_5.;
wr_uspl_else_5.:
      R0 = DM(-25, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81a0a0;                   // -> wr_uspl_else_6.
      R0 = R0 - R0;                     // 0
      DM(31, I2) = R0;
      JUMP 0x81a12e;                         // -> wr_uspl_fi_7.
.GLOBAL wr_uspl_else_6.;
wr_uspl_else_6.:
      R0 = DM(0, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x81a12e;                   // -> wr_uspl_else_8.
      R0 = DM(31, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x81a11c;                   // -> wr_uspl_else_9.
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
.GLOBAL wr_uspl_loop_10.;
wr_uspl_loop_10.:
      R6 = DM(I1, M6);
      F7 = MAX(F7, F6);
      F6 = F13 - F6;
      F7 = MAX(F7, F6);
      R10 = R10 - 1;
      IF NE JUMP 0x81a0c1;                   // -> wr_uspl_loop_10.
      R0 = DM(31, I2);
      R6 = LSHIFT R0 BY -30;
      R12 = 0x3fffffff;
      R0 = R0 AND R12;
      R12 = 0x37800000;                 // 1.52587890625e-05
      COMP(F7, F12);
      IF GE JUMP 0x81a10c;                   // -> wr_uspl_else_11.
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
      IF GT JUMP 0x81a105;                   // -> wr_uspl_else_12.
      R11 = 0x1;
      R0 = R11 + R0;
      R6 = PASS R6;
      IF EQ JUMP 0x81a102;                   // -> wr_uspl_else_13.
      R0 = 0x1;
.GLOBAL wr_uspl_else_13.;
wr_uspl_else_13.:
      JUMP 0x81a109;                         // -> wr_uspl_fi_14.
.GLOBAL wr_uspl_else_12.;
wr_uspl_else_12.:
      R11 = 0x100;
      R0 = R11 + R0;
.GLOBAL wr_uspl_fi_14.;
wr_uspl_fi_14.:
      JUMP 0x81a10e;                         // -> wr_uspl_fi_15.
.GLOBAL wr_uspl_else_11.;
wr_uspl_else_11.:
      R0 = 0x1;
.GLOBAL wr_uspl_fi_15.;
wr_uspl_fi_15.:
      DM(31, I2) = R0;
      R12 = 0x4000;
      COMP(R0, R12);
      IF LE JUMP 0x81a119;                   // -> wr_uspl_else_16.
      R0 = R0 - R0;                     // 0
      DM(0, I2) = R0;
.GLOBAL wr_uspl_else_16.;
wr_uspl_else_16.:
      JUMP 0x81a12e;                         // -> wr_uspl_fi_17.
.GLOBAL wr_uspl_else_9.;
wr_uspl_else_9.:
      R10 = DM(0x26fc04);
      R0 = 0x1;
      R0 = LSHIFT R0 BY R10;
      R11 = DM(0x25c4b0);
      R0 = R0 AND R11;
      IF EQ JUMP 0x81a12e;                   // -> wr_uspl_else_18.
      R0 = 0x1;
      DM(31, I2) = R0;
.GLOBAL wr_uspl_else_18.;
wr_uspl_else_18.:
.GLOBAL wr_uspl_fi_17.;
wr_uspl_fi_17.:
.GLOBAL wr_uspl_else_8.;
wr_uspl_else_8.:
.GLOBAL wr_uspl_fi_7.;
wr_uspl_fi_7.:
      R1 = DM(0, I2);
      R0 = DM(-25, I5);
      R0 = R0 OR R1;
      IF EQ JUMP 0x81a1bd;                   // -> wr_uspl_else_19.
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 7;
      R13 = LSHIFT R9 BY 4;
      R12 = R12 + R13;
      R13 = LSHIFT R9 BY 1;
      R10 = R12 + R13;
      DM(-49, I5) = R10;
      R0 = 0x10;
      DM(-58, I5) = R0;
      R0 = -0x6e000000;
      DM(-47, I5) = R0;
      R0 = -0x6effff34;
      DM(-48, I5) = R0;
.GLOBAL wr_uspl_vloop_20.;
wr_uspl_vloop_20.:
      R12 = DM(-47, I5);
      I3 = R12;
      R10 = DM(0, I3);
      R12 = DM(-49, I5);
      R10 = R12 + R10;
      R12 = 0x25c48c;
      R0 = R12 + R10;
      I12 = 0x81a169;                        // return address - 1: wr_uspl_ret_21. - 1
      JUMP 0x81a9fa;                         // -> wr_uspl_sub_half.
.GLOBAL wr_uspl_ret_21.;
wr_uspl_ret_21.:
      R4 = PASS R0;
      R4 = LSHIFT R4 BY -8;
      R12 = DM(-47, I5);
      I3 = R12;
      R12 = DM(1, I3);
      R4 = MIN(R4, R12);
      R5 = DM(3, I3);
      R5 = PASS R5;
      IF EQ JUMP 0x81a186;                   // -> wr_uspl_else_22.
      R12 = R12 - R12;                  // 0
      F4 = FLOAT R4 BY R12;
      F4 = F4 * F5;
      R6 = 0x3f008312;                  // 0.5019999742507935
      F4 = F4 + F6;
      R4 = TRUNC F4;
.GLOBAL wr_uspl_else_22.;
wr_uspl_else_22.:
      R12 = DM(-47, I5);
      I3 = R12;
      R12 = DM(2, I3);
      R12 = PASS R12;
      IF EQ JUMP 0x81a19a;                   // -> wr_uspl_else_23.
      R4 = R4 * R12 (SSI);
      R4 = LSHIFT R4 BY -7;
      R13 = 0x1;
      R12 = R12 - R13;
      R4 = MIN(R4, R12);
.GLOBAL wr_uspl_else_23.;
wr_uspl_else_23.:
      R12 = R12 - R12;                  // 0
      F4 = FLOAT R4 BY R12;
      R12 = DM(-48, I5);
      I3 = R12;
      DM(0, I3) = R4;
      R13 = DM(-47, I5);
      R12 = 0x10;
      R13 = R12 + R13;
      DM(-47, I5) = R13;
      R13 = DM(-48, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(-48, I5) = R13;
      R0 = DM(-58, I5);
      R12 = 0x1;
      R0 = R0 - R12;
      DM(-58, I5) = R0;
      IF NE JUMP 0x81a155;                   // -> wr_uspl_vloop_20.
.GLOBAL wr_uspl_else_19.;
wr_uspl_else_19.:
      R0 = DM(-25, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81a1f0;                   // -> wr_uspl_else_24.
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x26fc90;
      R12 = R11 + R12;
      I1 = R12;
      R0 = R0 - R0;                     // 0
      DM(0, I1) = R0;
      R0 = 0x1;
      DM(0, I2) = R0;
      R0 = DM(4, I2);
      DM(5, I2) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(12, I2) = R0;
      DM(16, I2) = R0;
      DM(17, I2) = R0;
      DM(18, I2) = R0;
      DM(13, I2) = R0;
      DM(15, I2) = R0;
      DM(21, I2) = R0;
      DM(22, I2) = R0;
      DM(23, I2) = R0;
      DM(24, I2) = R0;
.GLOBAL wr_uspl_else_24.;
wr_uspl_else_24.:
      R0 = DM(0, I2);
      R0 = PASS R0;
      IF NE JUMP 0x81a212;                   // -> wr_uspl_else_25.
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x254a60;
      R12 = R11 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      I4 = R0;                          // the slot's buffer
      R5 = R5 - R5;                     // 0.0
      R10 = 0x20;
.GLOBAL wr_uspl_loop_26.;
wr_uspl_loop_26.:
      DM(I4, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP 0x81a20a;                   // -> wr_uspl_loop_26.
      JUMP 0x81a218;                         // -> wr_uspl_fi_27.
.GLOBAL wr_uspl_else_25.;
wr_uspl_else_25.:
      I12 = 0x81a217;                        // return address - 1: wr_uspl_rret_28. - 1
      JUMP 0x81a269;                         // -> wr_uspl_rt_sp_render.
.GLOBAL wr_uspl_rret_28.;
wr_uspl_rret_28.:
.GLOBAL wr_uspl_fi_27.;
wr_uspl_fi_27.:
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 7;
      R11 = -0x70000000;
      R12 = R11 + R12;
      I2 = R12;                         // this slot's SPALL voice (area 0)
      DM(-21, I5) = R12;
      R0 = DM(0, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x81a262;                   // -> wr_uspl_else_29.
      R0 = DM(31, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x81a262;                   // -> wr_uspl_else_30.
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
.GLOBAL wr_uspl_loop_31.;
wr_uspl_loop_31.:
      R6 = DM(I1, M6);
      F7 = MAX(F7, F6);
      F6 = F13 - F6;
      F7 = MAX(F7, F6);
      R10 = R10 - 1;
      IF NE JUMP 0x81a248;                   // -> wr_uspl_loop_31.
      R12 = 0x3b800000;                 // 0.00390625
      COMP(F7, F12);
      IF LT JUMP 0x81a262;                   // -> wr_uspl_else_32.
      R0 = DM(31, I2);
      R12 = 0x40000000;
      R0 = R0 OR R12;
      DM(31, I2) = R0;
.GLOBAL wr_uspl_else_32.;
wr_uspl_else_32.:
.GLOBAL wr_uspl_else_30.;
wr_uspl_else_30.:
.GLOBAL wr_uspl_else_29.;
wr_uspl_else_29.:
      R12 = DM(0x26fc08);
      I12 = R12;
      JUMP (M14, I12);                  // back to the RIFT walk
.GLOBAL wr_uspl_rt_sp_render.;
wr_uspl_rt_sp_render.:
      DM(9, I5) = I12;                  // the return address, in its own word
      R0 = DM(-13, I5);
      DM(-27, I5) = R0;
      R0 = TRUNC F0;
      DM(-24, I5) = R0;
      R0 = DM(-3, I5);
      DM(-27, I5) = R0;
      R0 = TRUNC F0;
      DM(-64, I5) = R0;
      R0 = DM(-12, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = 0x41400000;                  // 12.0
      F0 = F0 * F1;
      I12 = 0x81a28a;                        // return address - 1: wr_uspl_ret_33. - 1
      JUMP 0x81aa12;                         // -> wr_uspl_sub_o_exp2.
.GLOBAL wr_uspl_ret_33.;
wr_uspl_ret_33.:
      R1 = 0x3851b717;                  // 4.999999873689376e-05
      F0 = F1 * F0;
      R1 = 0x473b8000;                  // 48000.0
      F0 = F0 * F1;
      I12 = 0x81a299;                        // return address - 1: wr_uspl_ret_34. - 1
      JUMP 0x81aa62;                         // -> wr_uspl_sub_recip.
.GLOBAL wr_uspl_ret_34.;
wr_uspl_ret_34.:
      R1 = R1 - R1;                     // 0.0
      F0 = F1 - F0;
      R1 = 0x3fb8aa3b;                  // 1.4426950216293335
      F0 = F0 * F1;
      I12 = 0x81a2a6;                        // return address - 1: wr_uspl_ret_35. - 1
      JUMP 0x81aa12;                         // -> wr_uspl_sub_o_exp2.
.GLOBAL wr_uspl_ret_35.;
wr_uspl_ret_35.:
      DM(-29, I5) = R0;
      R0 = DM(-11, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = 0x41300000;                  // 11.0
      F0 = F0 * F1;
      I12 = 0x81a2b8;                        // return address - 1: wr_uspl_ret_36. - 1
      JUMP 0x81aa12;                         // -> wr_uspl_sub_o_exp2.
.GLOBAL wr_uspl_ret_36.;
wr_uspl_ret_36.:
      R1 = 0x3e800000;                  // 0.25
      F0 = F1 * F0;
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      DM(-50, I5) = R0;
      R1 = 0x41800000;                  // 16.0
      F0 = F0 * F1;
      DM(-62, I5) = R0;
      R0 = DM(-10, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = 0x3f733333;                  // 0.949999988079071
      F0 = F0 * F1;
      DM(-52, I5) = R0;
      R0 = DM(-8, I5);
      R1 = 0x3d800000;                  // 0.0625
      F0 = F0 * F1;
      DM(-26, I5) = R0;
      DM(-27, I5) = R0;
      R0 = TRUNC F0;
      DM(-40, I5) = R0;
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      DM(-43, I5) = R0;
      R0 = DM(-7, I5);
      R1 = 0x3e000000;                  // 0.125
      F0 = F0 * F1;
      DM(-26, I5) = R0;
      DM(-27, I5) = R0;
      R0 = TRUNC F0;
      DM(-40, I5) = R0;
      F0 = FLOAT R0 BY R12;
      DM(-45, I5) = R0;
      R0 = DM(-9, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 - F1;
      R1 = 0x41000000;                  // 8.0
      F0 = F0 * F1;
      I12 = 0x81a30e;                        // return address - 1: wr_uspl_ret_37. - 1
      JUMP 0x81aa12;                         // -> wr_uspl_sub_o_exp2.
.GLOBAL wr_uspl_ret_37.;
wr_uspl_ret_37.:
      DM(-55, I5) = R0;
      R0 = DM(-5, I5);
      R1 = 0x42800000;                  // 64.0
      F0 = F0 - F1;
      R1 = 0x3ec00000;                  // 0.375
      F0 = F0 * F1;
      R1 = DM(-42, I5);
      F0 = F1 + F0;
      R1 = 0x428a0000;                  // 69.0
      F0 = F0 - F1;
      R1 = 0x3daaaaab;                  // 0.0833333358168602
      F0 = F0 * F1;
      I12 = 0x81a32c;                        // return address - 1: wr_uspl_ret_38. - 1
      JUMP 0x81aa12;                         // -> wr_uspl_sub_o_exp2.
.GLOBAL wr_uspl_ret_38.;
wr_uspl_ret_38.:
      R1 = 0x43dc0000;                  // 440.0
      F0 = F1 * F0;
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      DM(-63, I5) = R0;
      R0 = DM(-4, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = 0x3fc00000;                  // 1.5
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      DM(-54, I5) = R0;
      R0 = R0 - R0;                     // 0.0
      R1 = DM(-54, I5);
      F0 = F0 * F1;
      I12 = 0x81a352;                        // return address - 1: wr_uspl_ret_39. - 1
      JUMP 0x81aa12;                         // -> wr_uspl_sub_o_exp2.
.GLOBAL wr_uspl_ret_39.;
wr_uspl_ret_39.:
      R1 = DM(-63, I5);
      F0 = F1 * F0;
      R1 = 0x3ee66666;                  // 0.44999998807907104
      F0 = MIN(F0, F1);
      DM(3, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-54, I5);
      F0 = F0 * F1;
      I12 = 0x81a369;                        // return address - 1: wr_uspl_ret_40. - 1
      JUMP 0x81aa12;                         // -> wr_uspl_sub_o_exp2.
.GLOBAL wr_uspl_ret_40.;
wr_uspl_ret_40.:
      R1 = DM(-63, I5);
      F0 = F1 * F0;
      R1 = 0x3ee66666;                  // 0.44999998807907104
      F0 = MIN(F0, F1);
      DM(4, I5) = R0;
      R0 = 0x3fcae00d;                  // 1.5849624872207642
      R1 = DM(-54, I5);
      F0 = F0 * F1;
      I12 = 0x81a380;                        // return address - 1: wr_uspl_ret_41. - 1
      JUMP 0x81aa12;                         // -> wr_uspl_sub_o_exp2.
.GLOBAL wr_uspl_ret_41.;
wr_uspl_ret_41.:
      R1 = DM(-63, I5);
      F0 = F1 * F0;
      R1 = 0x3ee66666;                  // 0.44999998807907104
      F0 = MIN(F0, F1);
      DM(5, I5) = R0;
      R0 = 0x40000000;                  // 2.0
      R1 = DM(-54, I5);
      F0 = F0 * F1;
      I12 = 0x81a397;                        // return address - 1: wr_uspl_ret_42. - 1
      JUMP 0x81aa12;                         // -> wr_uspl_sub_o_exp2.
.GLOBAL wr_uspl_ret_42.;
wr_uspl_ret_42.:
      R1 = DM(-63, I5);
      F0 = F1 * F0;
      R1 = 0x3ee66666;                  // 0.44999998807907104
      F0 = MIN(F0, F1);
      DM(6, I5) = R0;
      R0 = 0x40149a78;                  // 2.321928024291992
      R1 = DM(-54, I5);
      F0 = F0 * F1;
      I12 = 0x81a3ae;                        // return address - 1: wr_uspl_ret_43. - 1
      JUMP 0x81aa12;                         // -> wr_uspl_sub_o_exp2.
.GLOBAL wr_uspl_ret_43.;
wr_uspl_ret_43.:
      R1 = DM(-63, I5);
      F0 = F1 * F0;
      R1 = 0x3ee66666;                  // 0.44999998807907104
      F0 = MIN(F0, F1);
      DM(7, I5) = R0;
      R0 = 0x40257007;                  // 2.5849626064300537
      R1 = DM(-54, I5);
      F0 = F0 * F1;
      I12 = 0x81a3c5;                        // return address - 1: wr_uspl_ret_44. - 1
      JUMP 0x81aa12;                         // -> wr_uspl_sub_o_exp2.
.GLOBAL wr_uspl_ret_44.;
wr_uspl_ret_44.:
      R1 = DM(-63, I5);
      F0 = F1 * F0;
      R1 = 0x3ee66666;                  // 0.44999998807907104
      F0 = MIN(F0, F1);
      DM(8, I5) = R0;
      R0 = DM(0, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = 0x41200000;                  // 10.0
      F0 = F0 * F1;
      I12 = 0x81a3e0;                        // return address - 1: wr_uspl_ret_45. - 1
      JUMP 0x81aa12;                         // -> wr_uspl_sub_o_exp2.
.GLOBAL wr_uspl_ret_45.;
wr_uspl_ret_45.:
      R1 = 0x3ba3d70a;                  // 0.004999999888241291
      F0 = F1 * F0;
      R1 = 0x473b8000;                  // 48000.0
      F0 = F0 * F1;
      I12 = 0x81a3ef;                        // return address - 1: wr_uspl_ret_46. - 1
      JUMP 0x81aa62;                         // -> wr_uspl_sub_recip.
.GLOBAL wr_uspl_ret_46.;
wr_uspl_ret_46.:
      R1 = 0x40dd0cb3;                  // 6.907800197601318
      F0 = F1 * F0;
      R1 = R1 - R1;                     // 0.0
      F0 = F1 - F0;
      R1 = 0x3fb8aa3b;                  // 1.4426950216293335
      F0 = F0 * F1;
      I12 = 0x81a401;                        // return address - 1: wr_uspl_ret_47. - 1
      JUMP 0x81aa12;                         // -> wr_uspl_sub_o_exp2.
.GLOBAL wr_uspl_ret_47.;
wr_uspl_ret_47.:
      DM(-33, I5) = R0;
      R0 = DM(-2, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = 0x41100000;                  // 9.0
      F0 = F0 * F1;
      I12 = 0x81a413;                        // return address - 1: wr_uspl_ret_48. - 1
      JUMP 0x81aa12;                         // -> wr_uspl_sub_o_exp2.
.GLOBAL wr_uspl_ret_48.;
wr_uspl_ret_48.:
      R1 = 0x41f00000;                  // 30.0
      F0 = F1 * F0;
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      DM(-19, I5) = R0;
      R0 = 0x3b930ffc;                  // 0.004487989470362663
      R1 = DM(-19, I5);
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 - F0;
      R1 = DM(-33, I5);
      F0 = MIN(F1, F0);
      DM(-34, I5) = R0;
      R1 = DM(-34, I5);
      F0 = F0 * F1;
      DM(-36, I5) = R0;
      R0 = DM(-19, I5);
      R1 = 0x3e800000;                  // 0.25
      F0 = F0 + F1;
      I12 = 0x81a440;                        // return address - 1: wr_uspl_ret_49. - 1
      JUMP 0x81aa81;                         // -> wr_uspl_sub_o_sint.
.GLOBAL wr_uspl_ret_49.;
wr_uspl_ret_49.:
      R1 = 0x40000000;                  // 2.0
      R2 = DM(-34, I5);
      F1 = F1 * F2;
      F0 = F1 * F0;
      DM(-61, I5) = R0;
      R0 = DM(-19, I5);
      I12 = 0x81a452;                        // return address - 1: wr_uspl_ret_50. - 1
      JUMP 0x81aa81;                         // -> wr_uspl_sub_o_sint.
.GLOBAL wr_uspl_ret_50.;
wr_uspl_ret_50.:
      R1 = 0x3e800000;                  // 0.25
      F0 = F0 * F1;
      DM(-53, I5) = R0;
      R0 = DM(-1, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = 0x41100000;                  // 9.0
      F0 = F0 * F1;
      I12 = 0x81a468;                        // return address - 1: wr_uspl_ret_51. - 1
      JUMP 0x81aa12;                         // -> wr_uspl_sub_o_exp2.
.GLOBAL wr_uspl_ret_51.;
wr_uspl_ret_51.:
      R1 = 0x41f00000;                  // 30.0
      F0 = F1 * F0;
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      DM(-19, I5) = R0;
      R0 = 0x3b930ffc;                  // 0.004487989470362663
      R1 = DM(-19, I5);
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 - F0;
      R1 = DM(-33, I5);
      F0 = MIN(F1, F0);
      DM(-34, I5) = R0;
      R1 = DM(-34, I5);
      F0 = F0 * F1;
      DM(-35, I5) = R0;
      R0 = DM(-19, I5);
      R1 = 0x3e800000;                  // 0.25
      F0 = F0 + F1;
      I12 = 0x81a495;                        // return address - 1: wr_uspl_ret_52. - 1
      JUMP 0x81aa81;                         // -> wr_uspl_sub_o_sint.
.GLOBAL wr_uspl_ret_52.;
wr_uspl_ret_52.:
      R1 = 0x40000000;                  // 2.0
      R2 = DM(-34, I5);
      F1 = F1 * F2;
      F0 = F1 * F0;
      DM(-60, I5) = R0;
      R0 = DM(-19, I5);
      I12 = 0x81a4a7;                        // return address - 1: wr_uspl_ret_53. - 1
      JUMP 0x81aa81;                         // -> wr_uspl_sub_o_sint.
.GLOBAL wr_uspl_ret_53.;
wr_uspl_ret_53.:
      R1 = 0x3e800000;                  // 0.25
      F0 = F0 * F1;
      DM(-51, I5) = R0;
      R0 = DM(1, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = 0x3f666666;                  // 0.8999999761581421
      F0 = F0 * F1;
      DM(-57, I5) = R0;
      R0 = DM(2, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      DM(-44, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-44, I5);
      F0 = F0 - F1;
      DM(-56, I5) = R0;
      R0 = DM(-6, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = 0x3fa28f5c;                  // 1.2699999809265137
      F0 = F0 * F1;
      R1 = 0x3f666666;                  // 0.8999999761581421
      F0 = F0 * F1;
      DM(-46, I5) = R0;
      R0 = DM(-25, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81a516;                   // -> wr_uspl_else_54.
      I12 = 0x81a4e5;                        // return address - 1: wr_uspl_ret_55. - 1
      JUMP 0x81aad6;                         // -> wr_uspl_sub_sbi.
.GLOBAL wr_uspl_ret_55.;
wr_uspl_ret_55.:
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 + F1;
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 * F1;
      F0 = F0 + F1;
      DM(13, I2) = R0;
      R0 = DM(-29, I5);
      DM(14, I2) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(19, I2) = R0;
      R0 = DM(18, I2);
      DM(20, I2) = R0;
      R0 = DM(18, I2);
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 + F1;
      DM(-28, I5) = R0;
      R1 = 0x40c00000;                  // 6.0
      COMP(F0, F1);
      IF LT JUMP 0x81a512;                   // -> wr_uspl_else_56.
      R0 = R0 - R0;                     // 0.0
      DM(18, I2) = R0;
      JUMP 0x81a516;                         // -> wr_uspl_fi_57.
.GLOBAL wr_uspl_else_56.;
wr_uspl_else_56.:
      R0 = DM(-28, I5);
      DM(18, I2) = R0;
.GLOBAL wr_uspl_fi_57.;
wr_uspl_fi_57.:
.GLOBAL wr_uspl_else_54.;
wr_uspl_else_54.:
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x254a60;
      R12 = R11 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      DM(-39, I5) = R0;
      R0 = 0x20;
      DM(-59, I5) = R0;
.GLOBAL wr_uspl_loop_58.;
wr_uspl_loop_58.:
      I12 = 0x81a530;                        // return address - 1: wr_uspl_rret_59. - 1
      JUMP 0x81a53d;                         // -> wr_uspl_rt_sp_tick.
.GLOBAL wr_uspl_rret_59.;
wr_uspl_rret_59.:
      R0 = DM(-59, I5);
      R0 = R0 - 1;
      DM(-59, I5) = R0;
      IF NE JUMP 0x81a52b;                   // -> wr_uspl_loop_58.
      I12 = DM(9, I5);
      JUMP (M14, I12);
.GLOBAL wr_uspl_rt_sp_tick.;
wr_uspl_rt_sp_tick.:
      DM(10, I5) = I12;                 // the return address, in its own word
      R0 = DM(16, I2);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x81a56a;                   // -> wr_uspl_else_60.
      R0 = DM(12, I2);
      R1 = DM(-62, I5);
      F0 = F0 + F1;
      DM(12, I2) = R0;
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF LT JUMP 0x81a567;                   // -> wr_uspl_else_61.
      R0 = DM(12, I2);
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 - F1;
      DM(12, I2) = R0;
      R0 = DM(16, I2);
      F0 = F0 - F1;
      DM(16, I2) = R0;
      I12 = 0x81a566;                        // return address - 1: wr_uspl_rret_62. - 1
      JUMP 0x81a756;                         // -> wr_uspl_rt_sp_event.
.GLOBAL wr_uspl_rret_62.;
wr_uspl_rret_62.:
.GLOBAL wr_uspl_else_61.;
wr_uspl_else_61.:
      JUMP 0x81a5c3;                         // -> wr_uspl_fi_63.
.GLOBAL wr_uspl_else_60.;
wr_uspl_else_60.:
      R0 = DM(-11, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x81a5c3;                   // -> wr_uspl_else_64.
      R0 = DM(12, I2);
      R1 = DM(-50, I5);
      F0 = F0 + F1;
      DM(12, I2) = R0;
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF LT JUMP 0x81a5c3;                   // -> wr_uspl_else_65.
      R0 = DM(12, I2);
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 - F1;
      DM(12, I2) = R0;
      R0 = DM(-45, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x81a5a3;                   // -> wr_uspl_else_66.
      R0 = DM(17, I2);
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 + F1;
      DM(17, I2) = R0;
      R1 = DM(-45, I5);
      COMP(F0, F1);
      IF LT JUMP 0x81a5a3;                   // -> wr_uspl_else_67.
      R0 = R0 - R0;                     // 0.0
      DM(17, I2) = R0;
      R0 = DM(5, I2);
      DM(4, I2) = R0;
.GLOBAL wr_uspl_else_67.;
wr_uspl_else_67.:
.GLOBAL wr_uspl_else_66.;
wr_uspl_else_66.:
      I12 = 0x81a5a8;                        // return address - 1: wr_uspl_ret_68. - 1
      JUMP 0x81aad6;                         // -> wr_uspl_sub_sbi.
.GLOBAL wr_uspl_ret_68.;
wr_uspl_ret_68.:
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 + F1;
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      DM(-23, I5) = R0;
      R1 = DM(-52, I5);
      COMP(F0, F1);
      IF LT JUMP 0x81a5c3;                   // -> wr_uspl_else_69.
      I12 = 0x81a5be;                        // return address - 1: wr_uspl_rret_70. - 1
      JUMP 0x81a756;                         // -> wr_uspl_rt_sp_event.
.GLOBAL wr_uspl_rret_70.;
wr_uspl_rret_70.:
      R0 = DM(-43, I5);
      DM(16, I2) = R0;
.GLOBAL wr_uspl_else_69.;
wr_uspl_else_69.:
.GLOBAL wr_uspl_else_65.;
wr_uspl_else_65.:
.GLOBAL wr_uspl_else_64.;
wr_uspl_else_64.:
.GLOBAL wr_uspl_fi_63.;
wr_uspl_fi_63.:
      R0 = DM(6, I2);
      R1 = DM(3, I5);
      F0 = F0 + F1;
      DM(6, I2) = R0;
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF LT JUMP 0x81a5d9;                   // -> wr_uspl_else_71.
      R0 = DM(6, I2);
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 - F1;
      DM(6, I2) = R0;
.GLOBAL wr_uspl_else_71.;
wr_uspl_else_71.:
      R0 = DM(7, I2);
      R1 = DM(4, I5);
      F0 = F0 + F1;
      DM(7, I2) = R0;
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF LT JUMP 0x81a5ef;                   // -> wr_uspl_else_72.
      R0 = DM(7, I2);
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 - F1;
      DM(7, I2) = R0;
.GLOBAL wr_uspl_else_72.;
wr_uspl_else_72.:
      R0 = DM(8, I2);
      R1 = DM(5, I5);
      F0 = F0 + F1;
      DM(8, I2) = R0;
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF LT JUMP 0x81a605;                   // -> wr_uspl_else_73.
      R0 = DM(8, I2);
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 - F1;
      DM(8, I2) = R0;
.GLOBAL wr_uspl_else_73.;
wr_uspl_else_73.:
      R0 = DM(9, I2);
      R1 = DM(6, I5);
      F0 = F0 + F1;
      DM(9, I2) = R0;
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF LT JUMP 0x81a61b;                   // -> wr_uspl_else_74.
      R0 = DM(9, I2);
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 - F1;
      DM(9, I2) = R0;
.GLOBAL wr_uspl_else_74.;
wr_uspl_else_74.:
      R0 = DM(10, I2);
      R1 = DM(7, I5);
      F0 = F0 + F1;
      DM(10, I2) = R0;
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF LT JUMP 0x81a631;                   // -> wr_uspl_else_75.
      R0 = DM(10, I2);
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 - F1;
      DM(10, I2) = R0;
.GLOBAL wr_uspl_else_75.;
wr_uspl_else_75.:
      R0 = DM(11, I2);
      R1 = DM(8, I5);
      F0 = F0 + F1;
      DM(11, I2) = R0;
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF LT JUMP 0x81a647;                   // -> wr_uspl_else_76.
      R0 = DM(11, I2);
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 - F1;
      DM(11, I2) = R0;
.GLOBAL wr_uspl_else_76.;
wr_uspl_else_76.:
      R0 = DM(-24, I5);
      R0 = PASS R0;
      IF NE JUMP 0x81a65e;                   // -> wr_uspl_else_77.
      R0 = R0 - R0;                     // 0.0
      DM(-18, I5) = R0;
      R0 = DM(19, I2);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF NE JUMP 0x81a65b;                   // -> wr_uspl_else_78.
      R0 = DM(13, I2);
      DM(-18, I5) = R0;
.GLOBAL wr_uspl_else_78.;
wr_uspl_else_78.:
      JUMP 0x81a67a;                         // -> wr_uspl_fi_79.
.GLOBAL wr_uspl_else_77.;
wr_uspl_else_77.:
      R0 = DM(-24, I5);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP 0x81a674;                   // -> wr_uspl_else_80.
      I12 = 0x81a66b;                        // return address - 1: wr_uspl_ret_81. - 1
      JUMP 0x81aad6;                         // -> wr_uspl_sub_sbi.
.GLOBAL wr_uspl_ret_81.;
wr_uspl_ret_81.:
      R1 = DM(13, I2);
      F0 = F0 * F1;
      DM(-18, I5) = R0;
      JUMP 0x81a67a;                         // -> wr_uspl_fi_82.
.GLOBAL wr_uspl_else_80.;
wr_uspl_else_80.:
      I12 = 0x81a679;                        // return address - 1: wr_uspl_rret_83. - 1
      JUMP 0x81a792;                         // -> wr_uspl_rt_sp_tonal.
.GLOBAL wr_uspl_rret_83.;
wr_uspl_rret_83.:
.GLOBAL wr_uspl_fi_82.;
wr_uspl_fi_82.:
.GLOBAL wr_uspl_fi_79.;
wr_uspl_fi_79.:
      R0 = DM(13, I2);
      R1 = DM(14, I2);
      F0 = F0 * F1;
      DM(13, I2) = R0;
      R0 = DM(19, I2);
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 + F1;
      DM(19, I2) = R0;
      R0 = DM(-18, I5);
      R1 = DM(15, I2);
      F0 = F0 - F1;
      R1 = DM(-55, I5);
      F0 = F1 * F0;
      R1 = DM(15, I2);
      F0 = F1 + F0;
      DM(15, I2) = R0;
      R0 = DM(-61, I5);
      R1 = DM(21, I2);
      F0 = F0 * F1;
      R1 = DM(15, I2);
      F0 = F1 + F0;
      R1 = DM(-36, I5);
      R2 = DM(22, I2);
      F1 = F1 * F2;
      F0 = F0 - F1;
      DM(-22, I5) = R0;
      R0 = DM(21, I2);
      DM(22, I2) = R0;
      R0 = DM(-22, I5);
      DM(21, I2) = R0;
      R0 = DM(-22, I5);
      R1 = DM(-53, I5);
      F0 = F0 * F1;
      DM(-15, I5) = R0;
      R0 = DM(-57, I5);
      R1 = DM(-15, I5);
      F0 = F0 * F1;
      R1 = DM(15, I2);
      F0 = F1 + F0;
      R1 = DM(-60, I5);
      R2 = DM(23, I2);
      F1 = F1 * F2;
      F0 = F0 + F1;
      R1 = DM(-35, I5);
      R2 = DM(24, I2);
      F1 = F1 * F2;
      F0 = F0 - F1;
      DM(-22, I5) = R0;
      R0 = DM(23, I2);
      DM(24, I2) = R0;
      R0 = DM(-22, I5);
      DM(23, I2) = R0;
      R0 = DM(-22, I5);
      R1 = DM(-51, I5);
      F0 = F0 * F1;
      DM(-14, I5) = R0;
      R0 = DM(-56, I5);
      R1 = DM(15, I2);
      F0 = F0 * F1;
      R1 = DM(-15, I5);
      R2 = DM(-14, I5);
      F1 = F1 + F2;
      R2 = DM(-44, I5);
      F1 = F2 * F1;
      F0 = F0 + F1;
      DM(-16, I5) = R0;
      R1 = DM(-46, I5);
      F0 = F0 * F1;
      DM(-16, I5) = R0;
      R1 = 0x40400000;                  // 3.0
      COMP(F0, F1);
      IF LT JUMP 0x81a703;                   // -> wr_uspl_else_84.
      R0 = 0x3f800000;                  // 1.0
      DM(-16, I5) = R0;
      JUMP 0x81a73a;                         // -> wr_uspl_fi_85.
.GLOBAL wr_uspl_else_84.;
wr_uspl_else_84.:
      R0 = DM(-16, I5);
      R1 = -0x3fc00000;                 // -3.0
      COMP(F0, F1);
      IF GT JUMP 0x81a714;                   // -> wr_uspl_else_86.
      R0 = -0x40800000;                 // -1.0
      DM(-16, I5) = R0;
      JUMP 0x81a73a;                         // -> wr_uspl_fi_87.
.GLOBAL wr_uspl_else_86.;
wr_uspl_else_86.:
      R0 = DM(-16, I5);
      R1 = DM(-16, I5);
      F0 = F0 * F1;
      DM(-17, I5) = R0;
      R0 = 0x41100000;                  // 9.0
      R1 = DM(-17, I5);
      F0 = F0 * F1;
      R1 = 0x41d80000;                  // 27.0
      F0 = F1 + F0;
      I12 = 0x81a72b;                        // return address - 1: wr_uspl_ret_88. - 1
      JUMP 0x81aa62;                         // -> wr_uspl_sub_recip.
.GLOBAL wr_uspl_ret_88.;
wr_uspl_ret_88.:
      R1 = 0x41d80000;                  // 27.0
      R2 = DM(-17, I5);
      F1 = F1 + F2;
      R2 = DM(-16, I5);
      F1 = F2 * F1;
      F0 = F1 * F0;
      DM(-16, I5) = R0;
.GLOBAL wr_uspl_fi_87.;
wr_uspl_fi_87.:
.GLOBAL wr_uspl_fi_85.;
wr_uspl_fi_85.:
      R0 = DM(-16, I5);
      R1 = 0x3f666666;                  // 0.8999999761581421
      F0 = F0 * F1;
      DM(-16, I5) = R0;
      R12 = DM(-39, I5);
      I4 = R12;
      R0 = DM(-16, I5);
      DM(0, I4) = R0;
      R13 = DM(-39, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(-39, I5) = R13;
      I12 = DM(10, I5);
      JUMP (M14, I12);
.GLOBAL wr_uspl_rt_sp_event.;
wr_uspl_rt_sp_event.:
      DM(11, I5) = I12;                 // the return address, in its own word
      I12 = 0x81a75d;                        // return address - 1: wr_uspl_ret_89. - 1
      JUMP 0x81aad6;                         // -> wr_uspl_sub_sbi.
.GLOBAL wr_uspl_ret_89.;
wr_uspl_ret_89.:
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 + F1;
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 * F1;
      F0 = F0 + F1;
      DM(13, I2) = R0;
      R0 = DM(-29, I5);
      DM(14, I2) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(19, I2) = R0;
      R0 = DM(18, I2);
      DM(20, I2) = R0;
      R0 = DM(18, I2);
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 + F1;
      DM(-28, I5) = R0;
      R1 = 0x40c00000;                  // 6.0
      COMP(F0, F1);
      IF LT JUMP 0x81a78a;                   // -> wr_uspl_else_90.
      R0 = R0 - R0;                     // 0.0
      DM(18, I2) = R0;
      JUMP 0x81a78e;                         // -> wr_uspl_fi_91.
.GLOBAL wr_uspl_else_90.;
wr_uspl_else_90.:
      R0 = DM(-28, I5);
      DM(18, I2) = R0;
.GLOBAL wr_uspl_fi_91.;
wr_uspl_fi_91.:
      I12 = DM(11, I5);
      JUMP (M14, I12);
.GLOBAL wr_uspl_rt_sp_tonal.;
wr_uspl_rt_sp_tonal.:
      DM(12, I5) = I12;                 // the return address, in its own word
      R0 = DM(20, I2);
      DM(-27, I5) = R0;
      R0 = TRUNC F0;
      DM(-40, I5) = R0;
      R12 = 0x1;
      R1 = R12 + R0;
      R12 = 0x6;
      COMP(R1, R12);
      IF LT JUMP 0x81a7a7;                   // -> wr_uspl_else_92.
      R1 = R1 - R1;                     // 0
.GLOBAL wr_uspl_else_92.;
wr_uspl_else_92.:
      DM(-41, I5) = R1;
      R0 = DM(-24, I5);
      R1 = 0x3;
      COMP(R0, R1);
      IF NE JUMP 0x81a883;                   // -> wr_uspl_else_93.
      R0 = DM(-40, I5);
      R0 = PASS R0;
      IF NE JUMP 0x81a7bb;                   // -> wr_uspl_else_94.
      R0 = DM(6, I2);
      DM(-38, I5) = R0;
.GLOBAL wr_uspl_else_94.;
wr_uspl_else_94.:
      R0 = DM(-40, I5);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP 0x81a7c7;                   // -> wr_uspl_else_95.
      R0 = DM(7, I2);
      DM(-38, I5) = R0;
.GLOBAL wr_uspl_else_95.;
wr_uspl_else_95.:
      R0 = DM(-40, I5);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP 0x81a7d3;                   // -> wr_uspl_else_96.
      R0 = DM(8, I2);
      DM(-38, I5) = R0;
.GLOBAL wr_uspl_else_96.;
wr_uspl_else_96.:
      R0 = DM(-40, I5);
      R1 = 0x3;
      COMP(R0, R1);
      IF NE JUMP 0x81a7df;                   // -> wr_uspl_else_97.
      R0 = DM(9, I2);
      DM(-38, I5) = R0;
.GLOBAL wr_uspl_else_97.;
wr_uspl_else_97.:
      R0 = DM(-40, I5);
      R1 = 0x4;
      COMP(R0, R1);
      IF NE JUMP 0x81a7eb;                   // -> wr_uspl_else_98.
      R0 = DM(10, I2);
      DM(-38, I5) = R0;
.GLOBAL wr_uspl_else_98.;
wr_uspl_else_98.:
      R0 = DM(-40, I5);
      R1 = 0x5;
      COMP(R0, R1);
      IF NE JUMP 0x81a7f7;                   // -> wr_uspl_else_99.
      R0 = DM(11, I2);
      DM(-38, I5) = R0;
.GLOBAL wr_uspl_else_99.;
wr_uspl_else_99.:
      R0 = DM(-41, I5);
      R0 = PASS R0;
      IF NE JUMP 0x81a801;                   // -> wr_uspl_else_100.
      R0 = DM(6, I2);
      DM(-37, I5) = R0;
.GLOBAL wr_uspl_else_100.;
wr_uspl_else_100.:
      R0 = DM(-41, I5);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP 0x81a80d;                   // -> wr_uspl_else_101.
      R0 = DM(7, I2);
      DM(-37, I5) = R0;
.GLOBAL wr_uspl_else_101.;
wr_uspl_else_101.:
      R0 = DM(-41, I5);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP 0x81a819;                   // -> wr_uspl_else_102.
      R0 = DM(8, I2);
      DM(-37, I5) = R0;
.GLOBAL wr_uspl_else_102.;
wr_uspl_else_102.:
      R0 = DM(-41, I5);
      R1 = 0x3;
      COMP(R0, R1);
      IF NE JUMP 0x81a825;                   // -> wr_uspl_else_103.
      R0 = DM(9, I2);
      DM(-37, I5) = R0;
.GLOBAL wr_uspl_else_103.;
wr_uspl_else_103.:
      R0 = DM(-41, I5);
      R1 = 0x4;
      COMP(R0, R1);
      IF NE JUMP 0x81a831;                   // -> wr_uspl_else_104.
      R0 = DM(10, I2);
      DM(-37, I5) = R0;
.GLOBAL wr_uspl_else_104.;
wr_uspl_else_104.:
      R0 = DM(-41, I5);
      R1 = 0x5;
      COMP(R0, R1);
      IF NE JUMP 0x81a83d;                   // -> wr_uspl_else_105.
      R0 = DM(11, I2);
      DM(-37, I5) = R0;
.GLOBAL wr_uspl_else_105.;
wr_uspl_else_105.:
      R0 = DM(-38, I5);
      I12 = 0x81a844;                        // return address - 1: wr_uspl_ret_106. - 1
      JUMP 0x81aa81;                         // -> wr_uspl_sub_o_sint.
.GLOBAL wr_uspl_ret_106.;
wr_uspl_ret_106.:
      DM(-31, I5) = R0;
      R0 = DM(-37, I5);
      I12 = 0x81a84e;                        // return address - 1: wr_uspl_ret_107. - 1
      JUMP 0x81aa81;                         // -> wr_uspl_sub_o_sint.
.GLOBAL wr_uspl_ret_107.;
wr_uspl_ret_107.:
      DM(-30, I5) = R0;
      R0 = DM(-31, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LT JUMP 0x81a860;                   // -> wr_uspl_else_108.
      R0 = 0x3f800000;                  // 1.0
      DM(-31, I5) = R0;
      JUMP 0x81a865;                         // -> wr_uspl_fi_109.
.GLOBAL wr_uspl_else_108.;
wr_uspl_else_108.:
      R0 = -0x40800000;                 // -1.0
      DM(-31, I5) = R0;
.GLOBAL wr_uspl_fi_109.;
wr_uspl_fi_109.:
      R0 = DM(-30, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LT JUMP 0x81a874;                   // -> wr_uspl_else_110.
      R0 = 0x3f800000;                  // 1.0
      DM(-30, I5) = R0;
      JUMP 0x81a879;                         // -> wr_uspl_fi_111.
.GLOBAL wr_uspl_else_110.;
wr_uspl_else_110.:
      R0 = -0x40800000;                 // -1.0
      DM(-30, I5) = R0;
.GLOBAL wr_uspl_fi_111.;
wr_uspl_fi_111.:
      R0 = DM(-31, I5);
      R1 = DM(-30, I5);
      F0 = F0 * F1;
      DM(-32, I5) = R0;
      JUMP 0x81a9eb;                         // -> wr_uspl_fi_112.
.GLOBAL wr_uspl_else_93.;
wr_uspl_else_93.:
      R0 = DM(-64, I5);
      R0 = PASS R0;
      IF NE JUMP 0x81a8e9;                   // -> wr_uspl_else_113.
      R0 = R0 - R0;                     // 0.0
      DM(-32, I5) = R0;
      R0 = DM(6, I2);
      I12 = 0x81a893;                        // return address - 1: wr_uspl_ret_114. - 1
      JUMP 0x81aa81;                         // -> wr_uspl_sub_o_sint.
.GLOBAL wr_uspl_ret_114.;
wr_uspl_ret_114.:
      R1 = DM(-32, I5);
      F0 = F1 + F0;
      DM(-32, I5) = R0;
      R0 = DM(7, I2);
      I12 = 0x81a8a1;                        // return address - 1: wr_uspl_ret_115. - 1
      JUMP 0x81aa81;                         // -> wr_uspl_sub_o_sint.
.GLOBAL wr_uspl_ret_115.;
wr_uspl_ret_115.:
      R1 = DM(-32, I5);
      F0 = F1 + F0;
      DM(-32, I5) = R0;
      R0 = DM(8, I2);
      I12 = 0x81a8af;                        // return address - 1: wr_uspl_ret_116. - 1
      JUMP 0x81aa81;                         // -> wr_uspl_sub_o_sint.
.GLOBAL wr_uspl_ret_116.;
wr_uspl_ret_116.:
      R1 = DM(-32, I5);
      F0 = F1 + F0;
      DM(-32, I5) = R0;
      R0 = DM(9, I2);
      I12 = 0x81a8bd;                        // return address - 1: wr_uspl_ret_117. - 1
      JUMP 0x81aa81;                         // -> wr_uspl_sub_o_sint.
.GLOBAL wr_uspl_ret_117.;
wr_uspl_ret_117.:
      R1 = DM(-32, I5);
      F0 = F1 + F0;
      DM(-32, I5) = R0;
      R0 = DM(10, I2);
      I12 = 0x81a8cb;                        // return address - 1: wr_uspl_ret_118. - 1
      JUMP 0x81aa81;                         // -> wr_uspl_sub_o_sint.
.GLOBAL wr_uspl_ret_118.;
wr_uspl_ret_118.:
      R1 = DM(-32, I5);
      F0 = F1 + F0;
      DM(-32, I5) = R0;
      R0 = DM(11, I2);
      I12 = 0x81a8d9;                        // return address - 1: wr_uspl_ret_119. - 1
      JUMP 0x81aa81;                         // -> wr_uspl_sub_o_sint.
.GLOBAL wr_uspl_ret_119.;
wr_uspl_ret_119.:
      R1 = DM(-32, I5);
      F0 = F1 + F0;
      DM(-32, I5) = R0;
      R1 = 0x3eaaaaab;                  // 0.3333333432674408
      F0 = F0 * F1;
      DM(-32, I5) = R0;
      JUMP 0x81a9eb;                         // -> wr_uspl_fi_120.
.GLOBAL wr_uspl_else_113.;
wr_uspl_else_113.:
      R0 = DM(-64, I5);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP 0x81a99b;                   // -> wr_uspl_else_121.
      R0 = DM(-40, I5);
      R0 = PASS R0;
      IF NE JUMP 0x81a8fb;                   // -> wr_uspl_else_122.
      R0 = DM(6, I2);
      DM(-38, I5) = R0;
.GLOBAL wr_uspl_else_122.;
wr_uspl_else_122.:
      R0 = DM(-40, I5);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP 0x81a907;                   // -> wr_uspl_else_123.
      R0 = DM(7, I2);
      DM(-38, I5) = R0;
.GLOBAL wr_uspl_else_123.;
wr_uspl_else_123.:
      R0 = DM(-40, I5);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP 0x81a913;                   // -> wr_uspl_else_124.
      R0 = DM(8, I2);
      DM(-38, I5) = R0;
.GLOBAL wr_uspl_else_124.;
wr_uspl_else_124.:
      R0 = DM(-40, I5);
      R1 = 0x3;
      COMP(R0, R1);
      IF NE JUMP 0x81a91f;                   // -> wr_uspl_else_125.
      R0 = DM(9, I2);
      DM(-38, I5) = R0;
.GLOBAL wr_uspl_else_125.;
wr_uspl_else_125.:
      R0 = DM(-40, I5);
      R1 = 0x4;
      COMP(R0, R1);
      IF NE JUMP 0x81a92b;                   // -> wr_uspl_else_126.
      R0 = DM(10, I2);
      DM(-38, I5) = R0;
.GLOBAL wr_uspl_else_126.;
wr_uspl_else_126.:
      R0 = DM(-40, I5);
      R1 = 0x5;
      COMP(R0, R1);
      IF NE JUMP 0x81a937;                   // -> wr_uspl_else_127.
      R0 = DM(11, I2);
      DM(-38, I5) = R0;
.GLOBAL wr_uspl_else_127.;
wr_uspl_else_127.:
      R0 = DM(-41, I5);
      R0 = PASS R0;
      IF NE JUMP 0x81a941;                   // -> wr_uspl_else_128.
      R0 = DM(6, I2);
      DM(-37, I5) = R0;
.GLOBAL wr_uspl_else_128.;
wr_uspl_else_128.:
      R0 = DM(-41, I5);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP 0x81a94d;                   // -> wr_uspl_else_129.
      R0 = DM(7, I2);
      DM(-37, I5) = R0;
.GLOBAL wr_uspl_else_129.;
wr_uspl_else_129.:
      R0 = DM(-41, I5);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP 0x81a959;                   // -> wr_uspl_else_130.
      R0 = DM(8, I2);
      DM(-37, I5) = R0;
.GLOBAL wr_uspl_else_130.;
wr_uspl_else_130.:
      R0 = DM(-41, I5);
      R1 = 0x3;
      COMP(R0, R1);
      IF NE JUMP 0x81a965;                   // -> wr_uspl_else_131.
      R0 = DM(9, I2);
      DM(-37, I5) = R0;
.GLOBAL wr_uspl_else_131.;
wr_uspl_else_131.:
      R0 = DM(-41, I5);
      R1 = 0x4;
      COMP(R0, R1);
      IF NE JUMP 0x81a971;                   // -> wr_uspl_else_132.
      R0 = DM(10, I2);
      DM(-37, I5) = R0;
.GLOBAL wr_uspl_else_132.;
wr_uspl_else_132.:
      R0 = DM(-41, I5);
      R1 = 0x5;
      COMP(R0, R1);
      IF NE JUMP 0x81a97d;                   // -> wr_uspl_else_133.
      R0 = DM(11, I2);
      DM(-37, I5) = R0;
.GLOBAL wr_uspl_else_133.;
wr_uspl_else_133.:
      R0 = DM(-38, I5);
      I12 = 0x81a984;                        // return address - 1: wr_uspl_ret_134. - 1
      JUMP 0x81aa81;                         // -> wr_uspl_sub_o_sint.
.GLOBAL wr_uspl_ret_134.;
wr_uspl_ret_134.:
      R1 = DM(-37, I5);
      F2 = PASS F0;
      F0 = PASS F1;
      I12 = 0x81a990;                        // return address - 1: wr_uspl_ret_135. - 1
      JUMP 0x81aa81;                         // -> wr_uspl_sub_o_sint.
.GLOBAL wr_uspl_ret_135.;
wr_uspl_ret_135.:
      F1 = PASS F0;
      F0 = PASS F2;
      F0 = F0 * F1;
      DM(-32, I5) = R0;
      JUMP 0x81a9eb;                         // -> wr_uspl_fi_136.
.GLOBAL wr_uspl_else_121.;
wr_uspl_else_121.:
      R0 = DM(-40, I5);
      R0 = PASS R0;
      IF NE JUMP 0x81a9a5;                   // -> wr_uspl_else_137.
      R0 = DM(6, I2);
      DM(-38, I5) = R0;
.GLOBAL wr_uspl_else_137.;
wr_uspl_else_137.:
      R0 = DM(-40, I5);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP 0x81a9b1;                   // -> wr_uspl_else_138.
      R0 = DM(7, I2);
      DM(-38, I5) = R0;
.GLOBAL wr_uspl_else_138.;
wr_uspl_else_138.:
      R0 = DM(-40, I5);
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP 0x81a9bd;                   // -> wr_uspl_else_139.
      R0 = DM(8, I2);
      DM(-38, I5) = R0;
.GLOBAL wr_uspl_else_139.;
wr_uspl_else_139.:
      R0 = DM(-40, I5);
      R1 = 0x3;
      COMP(R0, R1);
      IF NE JUMP 0x81a9c9;                   // -> wr_uspl_else_140.
      R0 = DM(9, I2);
      DM(-38, I5) = R0;
.GLOBAL wr_uspl_else_140.;
wr_uspl_else_140.:
      R0 = DM(-40, I5);
      R1 = 0x4;
      COMP(R0, R1);
      IF NE JUMP 0x81a9d5;                   // -> wr_uspl_else_141.
      R0 = DM(10, I2);
      DM(-38, I5) = R0;
.GLOBAL wr_uspl_else_141.;
wr_uspl_else_141.:
      R0 = DM(-40, I5);
      R1 = 0x5;
      COMP(R0, R1);
      IF NE JUMP 0x81a9e1;                   // -> wr_uspl_else_142.
      R0 = DM(11, I2);
      DM(-38, I5) = R0;
.GLOBAL wr_uspl_else_142.;
wr_uspl_else_142.:
      R0 = DM(-38, I5);
      I12 = 0x81a9e8;                        // return address - 1: wr_uspl_ret_143. - 1
      JUMP 0x81aa81;                         // -> wr_uspl_sub_o_sint.
.GLOBAL wr_uspl_ret_143.;
wr_uspl_ret_143.:
      DM(-32, I5) = R0;
.GLOBAL wr_uspl_fi_136.;
wr_uspl_fi_136.:
.GLOBAL wr_uspl_fi_120.;
wr_uspl_fi_120.:
.GLOBAL wr_uspl_fi_112.;
wr_uspl_fi_112.:
      R0 = DM(-32, I5);
      R1 = 0x3eb33333;                  // 0.3499999940395355
      F0 = F0 * F1;
      R1 = DM(13, I2);
      F0 = F0 * F1;
      DM(-18, I5) = R0;
      I12 = DM(12, I5);
      JUMP (M14, I12);
.GLOBAL wr_uspl_sub_half.;
wr_uspl_sub_half.:
      R12 = 0x2;
      R1 = R0 AND R12;
      R12 = -0x4;
      R0 = R0 AND R12;
      I1 = R0;
      R0 = DM(0, I1);
      R1 = PASS R1;
      IF EQ JUMP 0x81aa0c;                   // -> wr_uspl_else_144.
      R0 = LSHIFT R0 BY -16;
.GLOBAL wr_uspl_else_144.;
wr_uspl_else_144.:
      R12 = 0xffff;
      R0 = R0 AND R12;
      JUMP (M14, I12);
.GLOBAL wr_uspl_sub_o_exp2.;
wr_uspl_sub_o_exp2.:
      F15 = PASS F0;
      R12 = -0x3d040000;                // -126.0
      COMP(F15, F12);
      IF GE JUMP 0x81aa1f;                   // -> wr_uspl_else_145.
      R15 = R15 - R15;                  // 0.0
      JUMP 0x81aa5e;                         // -> wr_uspl_fi_146.
.GLOBAL wr_uspl_else_145.;
wr_uspl_else_145.:
      R12 = 0x42fe0000;                 // 127.0
      F15 = MIN(F15, F12);
      R13 = TRUNC F15;
      R12 = R12 - R12;                  // 0
      F14 = FLOAT R13 BY R12;
      COMP(F15, F14);
      IF GE JUMP 0x81aa34;                   // -> wr_uspl_else_147.
      R12 = 0x3f800000;                 // 1.0
      F14 = F14 - F12;
      R12 = 0x1;
      R13 = R13 - R12;
.GLOBAL wr_uspl_else_147.;
wr_uspl_else_147.:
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
.GLOBAL wr_uspl_fi_146.;
wr_uspl_fi_146.:
      F0 = PASS F15;
      JUMP (M14, I12);
.GLOBAL wr_uspl_sub_recip.;
wr_uspl_sub_recip.:
      F15 = PASS F0;
      R12 = 0x7ef311c7;
      R14 = R12 - R15;
      F13 = F15 * F14;
      R12 = 0x40000000;                 // 2.0
      F13 = F12 - F13;
      F14 = F14 * F13;
      F13 = F15 * F14;
      F13 = F12 - F13;
      F14 = F14 * F13;
      F13 = F15 * F14;
      F13 = F12 - F13;
      F14 = F14 * F13;
      F15 = PASS F14;
      F0 = PASS F15;
      JUMP (M14, I12);
.GLOBAL wr_uspl_sub_o_sint.;
wr_uspl_sub_o_sint.:
      F15 = PASS F0;
      R12 = 0x3f000000;                 // 0.5
      F14 = F15 + F12;
      R12 = TRUNC F14;
      R13 = R13 - R13;                  // 0
      F13 = FLOAT R12 BY R13;
      COMP(F14, F13);
      IF GE JUMP 0x81aa95;                   // -> wr_uspl_else_148.
      R12 = 0x3f800000;                 // 1.0
      F13 = F13 - F12;
.GLOBAL wr_uspl_else_148.;
wr_uspl_else_148.:
      F15 = F15 - F13;
      R12 = 0x3e800000;                 // 0.25
      COMP(F15, F12);
      IF LE JUMP 0x81aaa5;                   // -> wr_uspl_else_149.
      R12 = 0x3f000000;                 // 0.5
      F15 = F12 - F15;
      JUMP 0x81aab1;                         // -> wr_uspl_fi_150.
.GLOBAL wr_uspl_else_149.;
wr_uspl_else_149.:
      R12 = -0x41800000;                // -0.25
      COMP(F15, F12);
      IF GE JUMP 0x81aab1;                   // -> wr_uspl_else_151.
      R12 = -0x41000000;                // -0.5
      F15 = F12 - F15;
.GLOBAL wr_uspl_else_151.;
wr_uspl_else_151.:
.GLOBAL wr_uspl_fi_150.;
wr_uspl_fi_150.:
      R12 = 0x40c90fdb;                 // 6.2831854820251465
      F15 = F15 * F12;
      F14 = F15 * F15;
      R13 = -0x4d28cdd5;                // -2.5052107943679403e-08
      F13 = F13 * F14;
      R12 = 0x3638ef1d;                 // 2.7557318844628753e-06
      F13 = F13 + F12;
      F13 = F13 * F14;
      R12 = -0x46aff2ff;                // -0.00019841270113829523
      F13 = F13 + F12;
      F13 = F13 * F14;
      R12 = 0x3c088889;                 // 0.008333333767950535
      F13 = F13 + F12;
      F13 = F13 * F14;
      R12 = -0x41d55555;                // -0.1666666716337204
      F13 = F13 + F12;
      F14 = F15 * F14;
      F14 = F14 * F13;
      F15 = F15 + F14;
      F0 = PASS F15;
      JUMP (M14, I12);
.GLOBAL wr_uspl_sub_sbi.;
wr_uspl_sub_sbi.:
      F15 = PASS F0;
      R15 = DM(4, I2);
      R14 = LSHIFT R15 BY 13;
      R13 = R15 AND R14;
      R15 = R15 OR R14;
      R15 = R15 - R13;
      R14 = LSHIFT R15 BY -17;
      R13 = R15 AND R14;
      R15 = R15 OR R14;
      R15 = R15 - R13;
      R14 = LSHIFT R15 BY 5;
      R13 = R15 AND R14;
      R15 = R15 OR R14;
      R15 = R15 - R13;
      DM(4, I2) = R15;
      R12 = -0x1f;
      F15 = FLOAT R15 BY R12;
      F0 = PASS F15;
      JUMP (M14, I12);
