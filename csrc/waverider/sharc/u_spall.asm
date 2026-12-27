// u_spall.asm -- RIFT's SPALL (machine type 42) as a genie unit. RIFT by De-Pattern (DN2-Rift),
// AGPL-3.0 (src/dnfw/rift/NOTICE.md). GENERATED from dnfw.rift.genie (unit); do not edit.

.SECTION/PM seg_pmco;

.GLOBAL wr_rift_u_spall.;
wr_rift_u_spall.:
      R0 = -0x6effff00;
      I5 = R0;                          // the hot scratch's base + WIN words (area 1)
      R0 = DM(0x26fc0c);
      R0 = PASS R0;
      IF EQ JUMP 0x81c020;                   // -> wr_uspl_else_1.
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
      I12 = 0x81c04e;                        // return address - 1: wr_uspl_ret_2. - 1
      JUMP 0x81c8ff;                         // -> wr_uspl_sub_half.
.GLOBAL wr_uspl_ret_2.;
wr_uspl_ret_2.:
      R8 = PASS R0;
      R12 = -0x8;
      F8 = FLOAT R8 BY R12;
      DM(-42, I5) = R8;
      R0 = DM(3, I2);
      R1 = 0x53504c21;
      COMP(R0, R1);
      IF EQ JUMP 0x81c07c;                   // -> wr_uspl_else_3.
      R12 = DM(-21, I5);
      I4 = R12;
      R5 = R5 - R5;                     // 0.0
      R10 = 0x19;
.GLOBAL wr_uspl_loop_4.;
wr_uspl_loop_4.:
      DM(I4, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP 0x81c066;                   // -> wr_uspl_loop_4.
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
      IF EQ JUMP 0x81c094;                   // -> wr_uspl_else_5.
      R0 = R0 - R0;                     // 0
      DM(0, I1) = R0;
      DM(0, I2) = R0;
.GLOBAL wr_uspl_else_5.;
wr_uspl_else_5.:
      R0 = DM(-25, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81c0a0;                   // -> wr_uspl_else_6.
      R0 = R0 - R0;                     // 0
      DM(31, I2) = R0;
      JUMP 0x81c12e;                         // -> wr_uspl_fi_7.
.GLOBAL wr_uspl_else_6.;
wr_uspl_else_6.:
      R0 = DM(0, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x81c12e;                   // -> wr_uspl_else_8.
      R0 = DM(31, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x81c11c;                   // -> wr_uspl_else_9.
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
      IF NE JUMP 0x81c0c1;                   // -> wr_uspl_loop_10.
      R0 = DM(31, I2);
      R6 = LSHIFT R0 BY -30;
      R12 = 0x3fffffff;
      R0 = R0 AND R12;
      R12 = 0x37800000;                 // 1.52587890625e-05
      COMP(F7, F12);
      IF GE JUMP 0x81c10c;                   // -> wr_uspl_else_11.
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
      IF GT JUMP 0x81c105;                   // -> wr_uspl_else_12.
      R11 = 0x1;
      R0 = R11 + R0;
      R6 = PASS R6;
      IF EQ JUMP 0x81c102;                   // -> wr_uspl_else_13.
      R0 = 0x1;
.GLOBAL wr_uspl_else_13.;
wr_uspl_else_13.:
      JUMP 0x81c109;                         // -> wr_uspl_fi_14.
.GLOBAL wr_uspl_else_12.;
wr_uspl_else_12.:
      R11 = 0x100;
      R0 = R11 + R0;
.GLOBAL wr_uspl_fi_14.;
wr_uspl_fi_14.:
      JUMP 0x81c10e;                         // -> wr_uspl_fi_15.
.GLOBAL wr_uspl_else_11.;
wr_uspl_else_11.:
      R0 = 0x1;
.GLOBAL wr_uspl_fi_15.;
wr_uspl_fi_15.:
      DM(31, I2) = R0;
      R12 = 0x4000;
      COMP(R0, R12);
      IF LE JUMP 0x81c119;                   // -> wr_uspl_else_16.
      R0 = R0 - R0;                     // 0
      DM(0, I2) = R0;
.GLOBAL wr_uspl_else_16.;
wr_uspl_else_16.:
      JUMP 0x81c12e;                         // -> wr_uspl_fi_17.
.GLOBAL wr_uspl_else_9.;
wr_uspl_else_9.:
      R10 = DM(0x26fc04);
      R0 = 0x1;
      R0 = LSHIFT R0 BY R10;
      R11 = DM(0x25c4b0);
      R0 = R0 AND R11;
      IF EQ JUMP 0x81c12e;                   // -> wr_uspl_else_18.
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
      IF EQ JUMP 0x81c19b;                   // -> wr_uspl_else_19.
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 7;
      R13 = LSHIFT R9 BY 4;
      R12 = R12 + R13;
      R13 = LSHIFT R9 BY 1;
      R10 = R12 + R13;
      DM(-49, I5) = R10;
      R12 = 0x25c48c;
      R7 = R12 + R10;
      R12 = -0x6e000000;
      I1 = R12;
      R12 = -0x6effff34;
      I4 = R12;
      R2 = 0x2;
      R3 = -0x4;
      R6 = 0xff;
      R15 = R15 - R15;                  // 0
      R14 = 0x3f008312;                 // 0.5019999742507935
      R11 = 0x10;
      R13 = 0x1;
.GLOBAL wr_uspl_loop_20.;
wr_uspl_loop_20.:
      R10 = DM(I1, M6);
      R9 = DM(I1, M6);
      R8 = DM(I1, M6);
      R5 = DM(I1, M6);
      R0 = R10 + R7;
      R1 = R0 AND R2;
      R0 = R0 AND R3;
      I3 = R0;
      R4 = DM(0, I3);
      R1 = PASS R1;
      IF EQ JUMP 0x81c178;                   // -> wr_uspl_else_21.
      R4 = LSHIFT R4 BY -16;
.GLOBAL wr_uspl_else_21.;
wr_uspl_else_21.:
      R4 = LSHIFT R4 BY -8;
      R4 = R4 AND R6;
      R4 = MIN(R4, R9);
      R5 = PASS R5;
      IF EQ JUMP 0x81c188;                   // -> wr_uspl_else_22.
      F4 = FLOAT R4 BY R15;
      F4 = F4 * F5;
      F4 = F4 + F14;
      R4 = TRUNC F4;
.GLOBAL wr_uspl_else_22.;
wr_uspl_else_22.:
      R8 = PASS R8;
      IF EQ JUMP 0x81c194;                   // -> wr_uspl_else_23.
      R4 = R4 * R8 (SSI);
      R4 = LSHIFT R4 BY -7;
      R8 = R8 - R13;
      R4 = MIN(R4, R8);
.GLOBAL wr_uspl_else_23.;
wr_uspl_else_23.:
      F4 = FLOAT R4 BY R15;
      DM(I4, M6) = F4;
      R11 = R11 - R13;
      IF NE JUMP 0x81c164;                   // -> wr_uspl_loop_20.
.GLOBAL wr_uspl_else_19.;
wr_uspl_else_19.:
      R0 = DM(-25, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81c1ce;                   // -> wr_uspl_else_24.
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
      IF NE JUMP 0x81c1f0;                   // -> wr_uspl_else_25.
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
      IF NE JUMP 0x81c1e8;                   // -> wr_uspl_loop_26.
      JUMP 0x81c1f6;                         // -> wr_uspl_fi_27.
.GLOBAL wr_uspl_else_25.;
wr_uspl_else_25.:
      I12 = 0x81c1f5;                        // return address - 1: wr_uspl_rret_28. - 1
      JUMP 0x81c247;                         // -> wr_uspl_rt_sp_render.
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
      IF EQ JUMP 0x81c240;                   // -> wr_uspl_else_29.
      R0 = DM(31, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x81c240;                   // -> wr_uspl_else_30.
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
      IF NE JUMP 0x81c226;                   // -> wr_uspl_loop_31.
      R12 = 0x3b800000;                 // 0.00390625
      COMP(F7, F12);
      IF LT JUMP 0x81c240;                   // -> wr_uspl_else_32.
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
      I12 = 0x81c268;                        // return address - 1: wr_uspl_ret_33. - 1
      JUMP 0x81c917;                         // -> wr_uspl_sub_o_exp2.
.GLOBAL wr_uspl_ret_33.;
wr_uspl_ret_33.:
      R1 = 0x3851b717;                  // 4.999999873689376e-05
      F0 = F1 * F0;
      R1 = 0x473b8000;                  // 48000.0
      F0 = F0 * F1;
      I12 = 0x81c277;                        // return address - 1: wr_uspl_ret_34. - 1
      JUMP 0x81c967;                         // -> wr_uspl_sub_recip.
.GLOBAL wr_uspl_ret_34.;
wr_uspl_ret_34.:
      R1 = R1 - R1;                     // 0.0
      F0 = F1 - F0;
      R1 = 0x3fb8aa3b;                  // 1.4426950216293335
      F0 = F0 * F1;
      I12 = 0x81c284;                        // return address - 1: wr_uspl_ret_35. - 1
      JUMP 0x81c917;                         // -> wr_uspl_sub_o_exp2.
.GLOBAL wr_uspl_ret_35.;
wr_uspl_ret_35.:
      DM(-29, I5) = R0;
      R0 = DM(-11, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = 0x41300000;                  // 11.0
      F0 = F0 * F1;
      I12 = 0x81c296;                        // return address - 1: wr_uspl_ret_36. - 1
      JUMP 0x81c917;                         // -> wr_uspl_sub_o_exp2.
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
      I12 = 0x81c2ec;                        // return address - 1: wr_uspl_ret_37. - 1
      JUMP 0x81c917;                         // -> wr_uspl_sub_o_exp2.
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
      I12 = 0x81c30a;                        // return address - 1: wr_uspl_ret_38. - 1
      JUMP 0x81c917;                         // -> wr_uspl_sub_o_exp2.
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
      I12 = 0x81c330;                        // return address - 1: wr_uspl_ret_39. - 1
      JUMP 0x81c917;                         // -> wr_uspl_sub_o_exp2.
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
      I12 = 0x81c347;                        // return address - 1: wr_uspl_ret_40. - 1
      JUMP 0x81c917;                         // -> wr_uspl_sub_o_exp2.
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
      I12 = 0x81c35e;                        // return address - 1: wr_uspl_ret_41. - 1
      JUMP 0x81c917;                         // -> wr_uspl_sub_o_exp2.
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
      I12 = 0x81c375;                        // return address - 1: wr_uspl_ret_42. - 1
      JUMP 0x81c917;                         // -> wr_uspl_sub_o_exp2.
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
      I12 = 0x81c38c;                        // return address - 1: wr_uspl_ret_43. - 1
      JUMP 0x81c917;                         // -> wr_uspl_sub_o_exp2.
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
      I12 = 0x81c3a3;                        // return address - 1: wr_uspl_ret_44. - 1
      JUMP 0x81c917;                         // -> wr_uspl_sub_o_exp2.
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
      I12 = 0x81c3be;                        // return address - 1: wr_uspl_ret_45. - 1
      JUMP 0x81c917;                         // -> wr_uspl_sub_o_exp2.
.GLOBAL wr_uspl_ret_45.;
wr_uspl_ret_45.:
      R1 = 0x3ba3d70a;                  // 0.004999999888241291
      F0 = F1 * F0;
      R1 = 0x473b8000;                  // 48000.0
      F0 = F0 * F1;
      I12 = 0x81c3cd;                        // return address - 1: wr_uspl_ret_46. - 1
      JUMP 0x81c967;                         // -> wr_uspl_sub_recip.
.GLOBAL wr_uspl_ret_46.;
wr_uspl_ret_46.:
      R1 = 0x40dd0cb3;                  // 6.907800197601318
      F0 = F1 * F0;
      R1 = R1 - R1;                     // 0.0
      F0 = F1 - F0;
      R1 = 0x3fb8aa3b;                  // 1.4426950216293335
      F0 = F0 * F1;
      I12 = 0x81c3df;                        // return address - 1: wr_uspl_ret_47. - 1
      JUMP 0x81c917;                         // -> wr_uspl_sub_o_exp2.
.GLOBAL wr_uspl_ret_47.;
wr_uspl_ret_47.:
      DM(-33, I5) = R0;
      R0 = DM(-2, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = 0x41100000;                  // 9.0
      F0 = F0 * F1;
      I12 = 0x81c3f1;                        // return address - 1: wr_uspl_ret_48. - 1
      JUMP 0x81c917;                         // -> wr_uspl_sub_o_exp2.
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
      I12 = 0x81c41e;                        // return address - 1: wr_uspl_ret_49. - 1
      JUMP 0x81c986;                         // -> wr_uspl_sub_o_sint.
.GLOBAL wr_uspl_ret_49.;
wr_uspl_ret_49.:
      R1 = 0x40000000;                  // 2.0
      R2 = DM(-34, I5);
      F1 = F1 * F2;
      F0 = F1 * F0;
      DM(-61, I5) = R0;
      R0 = DM(-19, I5);
      I12 = 0x81c430;                        // return address - 1: wr_uspl_ret_50. - 1
      JUMP 0x81c986;                         // -> wr_uspl_sub_o_sint.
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
      I12 = 0x81c446;                        // return address - 1: wr_uspl_ret_51. - 1
      JUMP 0x81c917;                         // -> wr_uspl_sub_o_exp2.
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
      I12 = 0x81c473;                        // return address - 1: wr_uspl_ret_52. - 1
      JUMP 0x81c986;                         // -> wr_uspl_sub_o_sint.
.GLOBAL wr_uspl_ret_52.;
wr_uspl_ret_52.:
      R1 = 0x40000000;                  // 2.0
      R2 = DM(-34, I5);
      F1 = F1 * F2;
      F0 = F1 * F0;
      DM(-60, I5) = R0;
      R0 = DM(-19, I5);
      I12 = 0x81c485;                        // return address - 1: wr_uspl_ret_53. - 1
      JUMP 0x81c986;                         // -> wr_uspl_sub_o_sint.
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
      IF EQ JUMP 0x81c4f4;                   // -> wr_uspl_else_54.
      I12 = 0x81c4c3;                        // return address - 1: wr_uspl_ret_55. - 1
      JUMP 0x81c9db;                         // -> wr_uspl_sub_sbi.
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
      IF LT JUMP 0x81c4f0;                   // -> wr_uspl_else_56.
      R0 = R0 - R0;                     // 0.0
      DM(18, I2) = R0;
      JUMP 0x81c4f4;                         // -> wr_uspl_fi_57.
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
      R2 = DM(12, I2);
      R3 = DM(16, I2);
      R4 = DM(13, I2);
      R5 = DM(19, I2);
      R6 = DM(14, I2);
      R8 = DM(4, I2);
      R7 = 0x3f800000;                  // 1.0
      R0 = DM(20, I2);
      R11 = TRUNC F0;
      R10 = PASS R11;
      R10 = R10 + 1;
      R12 = 0x6;
      COMP(R10, R12);
      IF LT JUMP 0x81c521;                   // -> wr_uspl_else_58.
      R10 = R10 - R10;                  // 0
.GLOBAL wr_uspl_else_58.;
wr_uspl_else_58.:
      R11 = LSHIFT R11 BY 2;
      R10 = LSHIFT R10 BY 2;
      F3 = PASS F3;
      IF LE JUMP 0x81c531;                   // -> wr_uspl_else_59.
      R9 = DM(-62, I5);
      JUMP 0x81c53b;                         // -> wr_uspl_fi_60.
.GLOBAL wr_uspl_else_59.;
wr_uspl_else_59.:
      R9 = DM(-50, I5);
      R0 = DM(-11, I5);
      F0 = PASS F0;
      IF GT JUMP 0x81c53b;                   // -> wr_uspl_else_61.
      R9 = R9 - R9;                     // 0.0
.GLOBAL wr_uspl_else_61.;
wr_uspl_else_61.:
.GLOBAL wr_uspl_fi_60.;
wr_uspl_fi_60.:
      R12 = -0x6efffe5c;
      I1 = R12;
      R12 = -0x6efffddc;
      I4 = R12;
      R0 = DM(-24, I5);
      R0 = PASS R0;
      IF NE JUMP 0x81c56a;                   // -> wr_uspl_else_62.
      R15 = 0x20;
.GLOBAL wr_uspl_loop_63.;
wr_uspl_loop_63.:
      F2 = F2 + F9;
      COMP(F2, F7);
      IF LT JUMP 0x81c558;                   // -> wr_uspl_else_64.
      I12 = 0x81c557;                        // return address - 1: wr_uspl_rret_65. - 1
      JUMP 0x81c85d;                         // -> wr_uspl_rt_sp_fire.
.GLOBAL wr_uspl_rret_65.;
wr_uspl_rret_65.:
.GLOBAL wr_uspl_else_64.;
wr_uspl_else_64.:
      R0 = R0 - R0;                     // 0.0
      F5 = PASS F5;
      IF NE JUMP 0x81c560;                   // -> wr_uspl_else_66.
      F0 = PASS F4;
.GLOBAL wr_uspl_else_66.;
wr_uspl_else_66.:
      DM(I1, M6) = F0;
      F4 = F4 * F6;
      F5 = F5 + F7;
      R15 = R15 - 1;
      IF NE JUMP 0x81c54d;                   // -> wr_uspl_loop_63.
      JUMP 0x81c5ac;                         // -> wr_uspl_fi_67.
.GLOBAL wr_uspl_else_62.;
wr_uspl_else_62.:
      R0 = R0 - 1;
      IF NE JUMP 0x81c596;                   // -> wr_uspl_else_68.
      R15 = 0x20;
.GLOBAL wr_uspl_loop_69.;
wr_uspl_loop_69.:
      F2 = F2 + F9;
      COMP(F2, F7);
      IF LT JUMP 0x81c57b;                   // -> wr_uspl_else_70.
      I12 = 0x81c57a;                        // return address - 1: wr_uspl_rret_71. - 1
      JUMP 0x81c85d;                         // -> wr_uspl_rt_sp_fire.
.GLOBAL wr_uspl_rret_71.;
wr_uspl_rret_71.:
.GLOBAL wr_uspl_else_70.;
wr_uspl_else_70.:
      R14 = LSHIFT R8 BY 13;
      R8 = R8 XOR R14;
      R14 = LSHIFT R8 BY -17;
      R8 = R8 XOR R14;
      R14 = LSHIFT R8 BY 5;
      R8 = R8 XOR R14;
      R14 = -0x1f;
      F0 = FLOAT R8 BY R14;
      F0 = F0 * F4;
      DM(I1, M6) = F0;
      F4 = F4 * F6;
      F5 = F5 + F7;
      R15 = R15 - 1;
      IF NE JUMP 0x81c570;                   // -> wr_uspl_loop_69.
      JUMP 0x81c5ac;                         // -> wr_uspl_fi_72.
.GLOBAL wr_uspl_else_68.;
wr_uspl_else_68.:
      R15 = 0x20;
.GLOBAL wr_uspl_loop_73.;
wr_uspl_loop_73.:
      F2 = F2 + F9;
      COMP(F2, F7);
      IF LT JUMP 0x81c5a3;                   // -> wr_uspl_else_74.
      I12 = 0x81c5a2;                        // return address - 1: wr_uspl_rret_75. - 1
      JUMP 0x81c85d;                         // -> wr_uspl_rt_sp_fire.
.GLOBAL wr_uspl_rret_75.;
wr_uspl_rret_75.:
.GLOBAL wr_uspl_else_74.;
wr_uspl_else_74.:
      DM(I1, M6) = F4;
      DM(I4, M6) = F11;
      DM(I4, M6) = F10;
      F4 = F4 * F6;
      F5 = F5 + F7;
      R15 = R15 - 1;
      IF NE JUMP 0x81c598;                   // -> wr_uspl_loop_73.
.GLOBAL wr_uspl_fi_72.;
wr_uspl_fi_72.:
.GLOBAL wr_uspl_fi_67.;
wr_uspl_fi_67.:
      DM(12, I2) = R2;
      DM(16, I2) = R3;
      DM(13, I2) = R4;
      DM(19, I2) = R5;
      DM(14, I2) = R6;
      DM(4, I2) = R8;
      R0 = DM(3, I5);
      R12 = -0x6efffc7c;
      I1 = R12;
      DM(I1, M6) = F0;
      R0 = DM(4, I5);
      DM(I1, M6) = F0;
      R0 = DM(5, I5);
      DM(I1, M6) = F0;
      R0 = DM(6, I5);
      DM(I1, M6) = F0;
      R0 = DM(7, I5);
      DM(I1, M6) = F0;
      R0 = DM(8, I5);
      DM(I1, M6) = F0;
      R0 = DM(6, I2);
      DM(I1, M6) = F0;
      R0 = DM(7, I2);
      DM(I1, M6) = F0;
      R0 = DM(8, I2);
      DM(I1, M6) = F0;
      R0 = DM(9, I2);
      DM(I1, M6) = F0;
      R0 = DM(10, I2);
      DM(I1, M6) = F0;
      R0 = DM(11, I2);
      DM(I1, M6) = F0;
      R0 = 0x3f800000;                  // 1.0
      DM(I1, M6) = F0;
      R0 = DM(15, I2);
      R12 = -0x6efffc00;
      I1 = R12;
      DM(I1, M6) = F0;
      R0 = DM(21, I2);
      DM(I1, M6) = F0;
      R0 = DM(22, I2);
      DM(I1, M6) = F0;
      R0 = DM(23, I2);
      DM(I1, M6) = F0;
      R0 = DM(24, I2);
      DM(I1, M6) = F0;
      R0 = DM(-55, I5);
      DM(I1, M6) = F0;
      R0 = DM(-61, I5);
      DM(I1, M6) = F0;
      R0 = DM(-36, I5);
      DM(I1, M6) = F0;
      R0 = DM(-53, I5);
      DM(I1, M6) = F0;
      R0 = DM(-57, I5);
      DM(I1, M6) = F0;
      R0 = DM(-60, I5);
      DM(I1, M6) = F0;
      R0 = DM(-35, I5);
      DM(I1, M6) = F0;
      R0 = DM(-51, I5);
      DM(I1, M6) = F0;
      R0 = DM(-56, I5);
      DM(I1, M6) = F0;
      R0 = DM(-44, I5);
      DM(I1, M6) = F0;
      R0 = DM(-46, I5);
      DM(I1, M6) = F0;
      R0 = 0x41d80000;                  // 27.0
      DM(I1, M6) = F0;
      R0 = 0x41100000;                  // 9.0
      DM(I1, M6) = F0;
      R0 = 0x40000000;                  // 2.0
      DM(I1, M6) = F0;
      R0 = 0x7ef311c7;
      DM(I1, M6) = F0;
      R0 = 0x40400000;                  // 3.0
      DM(I1, M6) = F0;
      R0 = -0x3fc00000;                 // -3.0
      DM(I1, M6) = F0;
      R0 = 0x3f800000;                  // 1.0
      DM(I1, M6) = F0;
      R0 = -0x40800000;                 // -1.0
      DM(I1, M6) = F0;
      R0 = 0x3f666666;                  // 0.8999999761581421
      DM(I1, M6) = F0;
      R0 = -0x6efffe5c;
      DM(-0x6efffe68) = R0;
      R0 = -0x6efffddc;
      DM(-0x6efffe64) = R0;
      R0 = DM(-24, I5);
      R1 = 0x2;
      COMP(R0, R1);
      IF LT JUMP 0x81c685;                   // -> wr_uspl_else_76.
      R0 = 0x3f000000;                  // 0.5
      R12 = -0x6efffc48;
      I1 = R12;
      DM(I1, M6) = F0;
      R0 = -0x41000000;                 // -0.5
      DM(I1, M6) = F0;
      R0 = 0x40c90fdb;                  // 6.2831854820251465
      DM(I1, M6) = F0;
      R0 = -0x41d55555;                 // -0.1666666716337204
      DM(I1, M6) = F0;
      R0 = 0x3c088889;                  // 0.008333333767950535
      DM(I1, M6) = F0;
      R0 = -0x46aff2ff;                 // -0.00019841270113829523
      DM(I1, M6) = F0;
      R0 = 0x3638ef1d;                  // 2.7557318844628753e-06
      DM(I1, M6) = F0;
      R0 = -0x4d28cdd5;                 // -2.5052107943679403e-08
      DM(I1, M6) = F0;
      R0 = 0x3eaaaaab;                  // 0.3333333432674408
      DM(I1, M6) = F0;
      R0 = 0x3eb33333;                  // 0.3499999940395355
      DM(I1, M6) = F0;
      R0 = R0 - R0;                     // 0.0
      DM(I1, M6) = F0;
      R0 = 0x3f800000;                  // 1.0
      DM(I1, M6) = F0;
.GLOBAL wr_uspl_else_76.;
wr_uspl_else_76.:
      R0 = 0x8;
      DM(-0x6efffe6c) = R0;
.GLOBAL wr_uspl_loop_77.;
wr_uspl_loop_77.:
      R12 = -0x6efffbfc;
      I1 = R12;
      R12 = -0x6efffcdc;
      I2 = R12;
      I12 = 0x81c699;                        // return address - 1: wr_uspl_ret_78. - 1
      JUMP 0x81c9fe;                         // -> wr_uspl_sub_k_phases.
.GLOBAL wr_uspl_ret_78.;
wr_uspl_ret_78.:
      R0 = DM(-24, I5);
      R1 = 0x2;
      COMP(R0, R1);
      IF LT JUMP 0x81c803;                   // -> wr_uspl_else_79.
      R12 = -0x6efffc48;
      I3 = R12;
      R12 = DM(-0x6efffe68);
      I4 = R12;
      R0 = DM(-24, I5);
      R1 = 0x3;
      COMP(R0, R1);
      IF NE JUMP 0x81c714;                   // -> wr_uspl_else_80.
      R12 = DM(-0x6efffe64);
      I0 = R12;
      R11 = -0x6efffcdc;
      R0 = DM(0, I0);
      R12 = R11 + R0;
      I1 = R12;
      R0 = DM(1, I0);
      R12 = R11 + R0;
      I2 = R12;
      I12 = 0x81c6cd;                        // return address - 1: wr_uspl_ret_81. - 1
      JUMP 0x81caef;                         // -> wr_uspl_sub_k_tone_chip.
.GLOBAL wr_uspl_ret_81.;
wr_uspl_ret_81.:
      R0 = DM(I4, M6);
      R11 = -0x6efffcc4;
      R0 = DM(2, I0);
      R12 = R11 + R0;
      I1 = R12;
      R0 = DM(3, I0);
      R12 = R11 + R0;
      I2 = R12;
      I12 = 0x81c6e3;                        // return address - 1: wr_uspl_ret_82. - 1
      JUMP 0x81caef;                         // -> wr_uspl_sub_k_tone_chip.
.GLOBAL wr_uspl_ret_82.;
wr_uspl_ret_82.:
      R0 = DM(I4, M6);
      R11 = -0x6efffcac;
      R0 = DM(4, I0);
      R12 = R11 + R0;
      I1 = R12;
      R0 = DM(5, I0);
      R12 = R11 + R0;
      I2 = R12;
      I12 = 0x81c6f9;                        // return address - 1: wr_uspl_ret_83. - 1
      JUMP 0x81caef;                         // -> wr_uspl_sub_k_tone_chip.
.GLOBAL wr_uspl_ret_83.;
wr_uspl_ret_83.:
      R0 = DM(I4, M6);
      R11 = -0x6efffc94;
      R0 = DM(6, I0);
      R12 = R11 + R0;
      I1 = R12;
      R0 = DM(7, I0);
      R12 = R11 + R0;
      I2 = R12;
      I12 = 0x81c70f;                        // return address - 1: wr_uspl_ret_84. - 1
      JUMP 0x81caef;                         // -> wr_uspl_sub_k_tone_chip.
.GLOBAL wr_uspl_ret_84.;
wr_uspl_ret_84.:
      R0 = DM(I4, M6);
      JUMP 0x81c7fa;                         // -> wr_uspl_fi_85.
.GLOBAL wr_uspl_else_80.;
wr_uspl_else_80.:
      R0 = DM(-64, I5);
      R0 = PASS R0;
      IF NE JUMP 0x81c74d;                   // -> wr_uspl_else_86.
      R12 = -0x6efffcdc;
      I0 = R12;
      I12 = 0x81c724;                        // return address - 1: wr_uspl_ret_87. - 1
      JUMP 0x81cb5b;                         // -> wr_uspl_sub_k_tone_sum.
.GLOBAL wr_uspl_ret_87.;
wr_uspl_ret_87.:
      R0 = DM(I4, M6);
      R12 = -0x6efffcc4;
      I0 = R12;
      I12 = 0x81c730;                        // return address - 1: wr_uspl_ret_88. - 1
      JUMP 0x81cb5b;                         // -> wr_uspl_sub_k_tone_sum.
.GLOBAL wr_uspl_ret_88.;
wr_uspl_ret_88.:
      R0 = DM(I4, M6);
      R12 = -0x6efffcac;
      I0 = R12;
      I12 = 0x81c73c;                        // return address - 1: wr_uspl_ret_89. - 1
      JUMP 0x81cb5b;                         // -> wr_uspl_sub_k_tone_sum.
.GLOBAL wr_uspl_ret_89.;
wr_uspl_ret_89.:
      R0 = DM(I4, M6);
      R12 = -0x6efffc94;
      I0 = R12;
      I12 = 0x81c748;                        // return address - 1: wr_uspl_ret_90. - 1
      JUMP 0x81cb5b;                         // -> wr_uspl_sub_k_tone_sum.
.GLOBAL wr_uspl_ret_90.;
wr_uspl_ret_90.:
      R0 = DM(I4, M6);
      JUMP 0x81c7fa;                         // -> wr_uspl_fi_91.
.GLOBAL wr_uspl_else_86.;
wr_uspl_else_86.:
      R0 = DM(-64, I5);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP 0x81c7b5;                   // -> wr_uspl_else_92.
      R12 = DM(-0x6efffe64);
      I0 = R12;
      R11 = -0x6efffcdc;
      R0 = DM(0, I0);
      R12 = R11 + R0;
      I1 = R12;
      R0 = DM(1, I0);
      R12 = R11 + R0;
      I2 = R12;
      I12 = 0x81c76e;                        // return address - 1: wr_uspl_ret_93. - 1
      JUMP 0x81cc65;                         // -> wr_uspl_sub_k_tone_ring.
.GLOBAL wr_uspl_ret_93.;
wr_uspl_ret_93.:
      R0 = DM(I4, M6);
      R11 = -0x6efffcc4;
      R0 = DM(2, I0);
      R12 = R11 + R0;
      I1 = R12;
      R0 = DM(3, I0);
      R12 = R11 + R0;
      I2 = R12;
      I12 = 0x81c784;                        // return address - 1: wr_uspl_ret_94. - 1
      JUMP 0x81cc65;                         // -> wr_uspl_sub_k_tone_ring.
.GLOBAL wr_uspl_ret_94.;
wr_uspl_ret_94.:
      R0 = DM(I4, M6);
      R11 = -0x6efffcac;
      R0 = DM(4, I0);
      R12 = R11 + R0;
      I1 = R12;
      R0 = DM(5, I0);
      R12 = R11 + R0;
      I2 = R12;
      I12 = 0x81c79a;                        // return address - 1: wr_uspl_ret_95. - 1
      JUMP 0x81cc65;                         // -> wr_uspl_sub_k_tone_ring.
.GLOBAL wr_uspl_ret_95.;
wr_uspl_ret_95.:
      R0 = DM(I4, M6);
      R11 = -0x6efffc94;
      R0 = DM(6, I0);
      R12 = R11 + R0;
      I1 = R12;
      R0 = DM(7, I0);
      R12 = R11 + R0;
      I2 = R12;
      I12 = 0x81c7b0;                        // return address - 1: wr_uspl_ret_96. - 1
      JUMP 0x81cc65;                         // -> wr_uspl_sub_k_tone_ring.
.GLOBAL wr_uspl_ret_96.;
wr_uspl_ret_96.:
      R0 = DM(I4, M6);
      JUMP 0x81c7fa;                         // -> wr_uspl_fi_97.
.GLOBAL wr_uspl_else_92.;
wr_uspl_else_92.:
      R12 = DM(-0x6efffe64);
      I0 = R12;
      R11 = -0x6efffcdc;
      R0 = DM(0, I0);
      R12 = R11 + R0;
      I1 = R12;
      I12 = 0x81c7c8;                        // return address - 1: wr_uspl_ret_98. - 1
      JUMP 0x81ccc5;                         // -> wr_uspl_sub_k_tone_scan.
.GLOBAL wr_uspl_ret_98.;
wr_uspl_ret_98.:
      R0 = DM(I4, M6);
      R11 = -0x6efffcc4;
      R0 = DM(2, I0);
      R12 = R11 + R0;
      I1 = R12;
      I12 = 0x81c7d8;                        // return address - 1: wr_uspl_ret_99. - 1
      JUMP 0x81ccc5;                         // -> wr_uspl_sub_k_tone_scan.
.GLOBAL wr_uspl_ret_99.;
wr_uspl_ret_99.:
      R0 = DM(I4, M6);
      R11 = -0x6efffcac;
      R0 = DM(4, I0);
      R12 = R11 + R0;
      I1 = R12;
      I12 = 0x81c7e8;                        // return address - 1: wr_uspl_ret_100. - 1
      JUMP 0x81ccc5;                         // -> wr_uspl_sub_k_tone_scan.
.GLOBAL wr_uspl_ret_100.;
wr_uspl_ret_100.:
      R0 = DM(I4, M6);
      R11 = -0x6efffc94;
      R0 = DM(6, I0);
      R12 = R11 + R0;
      I1 = R12;
      I12 = 0x81c7f8;                        // return address - 1: wr_uspl_ret_101. - 1
      JUMP 0x81ccc5;                         // -> wr_uspl_sub_k_tone_scan.
.GLOBAL wr_uspl_ret_101.;
wr_uspl_ret_101.:
      R0 = DM(I4, M6);
.GLOBAL wr_uspl_fi_97.;
wr_uspl_fi_97.:
.GLOBAL wr_uspl_fi_91.;
wr_uspl_fi_91.:
.GLOBAL wr_uspl_fi_85.;
wr_uspl_fi_85.:
      R12 = DM(-0x6efffe64);
      R11 = 0x20;
      R12 = R12 + R11;
      DM(-0x6efffe64) = R12;
.GLOBAL wr_uspl_else_79.;
wr_uspl_else_79.:
      R12 = DM(-0x6efffe68);
      I0 = R12;
      R11 = 0x10;
      R12 = R12 + R11;
      DM(-0x6efffe68) = R12;
      R12 = DM(-39, I5);
      I2 = R12;
      R12 = R12 + R11;
      DM(-39, I5) = R12;
      R12 = -0x6efffb80;
      I3 = R12;
      I12 = 0x81c81f;                        // return address - 1: wr_uspl_ret_102. - 1
      JUMP 0x81cd02;                         // -> wr_uspl_sub_k_finish.
.GLOBAL wr_uspl_ret_102.;
wr_uspl_ret_102.:
      R0 = DM(-0x6efffe6c);
      R0 = R0 - 1;
      DM(-0x6efffe6c) = R0;
      IF NE JUMP 0x81c68a;                   // -> wr_uspl_loop_77.
      R12 = DM(-21, I5);
      I2 = R12;
      R12 = -0x6efffc64;
      I1 = R12;
      R0 = DM(I1, M6);
      DM(6, I2) = R0;
      R0 = DM(I1, M6);
      DM(7, I2) = R0;
      R0 = DM(I1, M6);
      DM(8, I2) = R0;
      R0 = DM(I1, M6);
      DM(9, I2) = R0;
      R0 = DM(I1, M6);
      DM(10, I2) = R0;
      R0 = DM(I1, M6);
      DM(11, I2) = R0;
      R12 = -0x6efffc00;
      I1 = R12;
      R0 = DM(I1, M6);
      DM(15, I2) = R0;
      R0 = DM(I1, M6);
      DM(21, I2) = R0;
      R0 = DM(I1, M6);
      DM(22, I2) = R0;
      R0 = DM(I1, M6);
      DM(23, I2) = R0;
      R0 = DM(I1, M6);
      DM(24, I2) = R0;
      I12 = DM(9, I5);
      JUMP (M14, I12);
.GLOBAL wr_uspl_rt_sp_fire.;
wr_uspl_rt_sp_fire.:
      DM(10, I5) = I12;                 // the return address, in its own word
      F2 = F2 - F7;
      F3 = PASS F3;
      IF LE JUMP 0x81c86f;                   // -> wr_uspl_else_103.
      F3 = F3 - F7;
      I12 = 0x81c86b;                        // return address - 1: wr_uspl_rret_104. - 1
      JUMP 0x81c8bd;                         // -> wr_uspl_rt_sp_event_r.
.GLOBAL wr_uspl_rret_104.;
wr_uspl_rret_104.:
      JUMP 0x81c8a5;                         // -> wr_uspl_fi_105.
.GLOBAL wr_uspl_else_103.;
wr_uspl_else_103.:
      R1 = DM(-45, I5);
      F1 = PASS F1;
      IF LE JUMP 0x81c882;                   // -> wr_uspl_else_106.
      R0 = DM(17, I2);
      F0 = F0 + F7;
      COMP(F0, F1);
      IF LT JUMP 0x81c880;                   // -> wr_uspl_else_107.
      R0 = R0 - R0;                     // 0.0
      R8 = DM(5, I2);
.GLOBAL wr_uspl_else_107.;
wr_uspl_else_107.:
      DM(17, I2) = R0;
.GLOBAL wr_uspl_else_106.;
wr_uspl_else_106.:
      R14 = LSHIFT R8 BY 13;
      R8 = R8 XOR R14;
      R14 = LSHIFT R8 BY -17;
      R8 = R8 XOR R14;
      R14 = LSHIFT R8 BY 5;
      R8 = R8 XOR R14;
      R14 = -0x1f;
      F0 = FLOAT R8 BY R14;
      F0 = F0 + F7;
      R12 = 0x3f000000;                 // 0.5
      F0 = F0 * F12;
      R1 = DM(-52, I5);
      COMP(F0, F1);
      IF LT JUMP 0x81c8a5;                   // -> wr_uspl_else_108.
      I12 = 0x81c8a2;                        // return address - 1: wr_uspl_rret_109. - 1
      JUMP 0x81c8bd;                         // -> wr_uspl_rt_sp_event_r.
.GLOBAL wr_uspl_rret_109.;
wr_uspl_rret_109.:
      R3 = DM(-43, I5);
.GLOBAL wr_uspl_else_108.;
wr_uspl_else_108.:
.GLOBAL wr_uspl_fi_105.;
wr_uspl_fi_105.:
      F3 = PASS F3;
      IF LE JUMP 0x81c8af;                   // -> wr_uspl_else_110.
      R9 = DM(-62, I5);
      JUMP 0x81c8b9;                         // -> wr_uspl_fi_111.
.GLOBAL wr_uspl_else_110.;
wr_uspl_else_110.:
      R9 = DM(-50, I5);
      R0 = DM(-11, I5);
      F0 = PASS F0;
      IF GT JUMP 0x81c8b9;                   // -> wr_uspl_else_112.
      R9 = R9 - R9;                     // 0.0
.GLOBAL wr_uspl_else_112.;
wr_uspl_else_112.:
.GLOBAL wr_uspl_fi_111.;
wr_uspl_fi_111.:
      I12 = DM(10, I5);
      JUMP (M14, I12);
.GLOBAL wr_uspl_rt_sp_event_r.;
wr_uspl_rt_sp_event_r.:
      DM(11, I5) = I12;                 // the return address, in its own word
      R14 = LSHIFT R8 BY 13;
      R8 = R8 XOR R14;
      R14 = LSHIFT R8 BY -17;
      R8 = R8 XOR R14;
      R14 = LSHIFT R8 BY 5;
      R8 = R8 XOR R14;
      R14 = -0x1f;
      F4 = FLOAT R8 BY R14;
      F4 = F4 + F7;
      R12 = 0x3f000000;                 // 0.5
      F4 = F4 * F12;
      F4 = F4 * F12;
      F4 = F4 + F12;
      R6 = DM(-29, I5);
      R5 = R5 - R5;                     // 0.0
      R0 = DM(18, I2);
      DM(20, I2) = R0;
      F0 = F0 + F7;
      R1 = 0x40c00000;                  // 6.0
      COMP(F0, F1);
      IF LT JUMP 0x81c8e6;                   // -> wr_uspl_else_113.
      R0 = R0 - R0;                     // 0.0
.GLOBAL wr_uspl_else_113.;
wr_uspl_else_113.:
      DM(18, I2) = R0;
      R0 = DM(20, I2);
      R11 = TRUNC F0;
      R10 = PASS R11;
      R10 = R10 + 1;
      R12 = 0x6;
      COMP(R10, R12);
      IF LT JUMP 0x81c8f5;                   // -> wr_uspl_else_114.
      R10 = R10 - R10;                  // 0
.GLOBAL wr_uspl_else_114.;
wr_uspl_else_114.:
      R11 = LSHIFT R11 BY 2;
      R10 = LSHIFT R10 BY 2;
      I12 = DM(11, I5);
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
      IF EQ JUMP 0x81c911;                   // -> wr_uspl_else_115.
      R0 = LSHIFT R0 BY -16;
.GLOBAL wr_uspl_else_115.;
wr_uspl_else_115.:
      R12 = 0xffff;
      R0 = R0 AND R12;
      JUMP (M14, I12);
.GLOBAL wr_uspl_sub_o_exp2.;
wr_uspl_sub_o_exp2.:
      F15 = PASS F0;
      R12 = -0x3d040000;                // -126.0
      COMP(F15, F12);
      IF GE JUMP 0x81c924;                   // -> wr_uspl_else_116.
      R15 = R15 - R15;                  // 0.0
      JUMP 0x81c963;                         // -> wr_uspl_fi_117.
.GLOBAL wr_uspl_else_116.;
wr_uspl_else_116.:
      R12 = 0x42fe0000;                 // 127.0
      F15 = MIN(F15, F12);
      R13 = TRUNC F15;
      R12 = R12 - R12;                  // 0
      F14 = FLOAT R13 BY R12;
      COMP(F15, F14);
      IF GE JUMP 0x81c939;                   // -> wr_uspl_else_118.
      R12 = 0x3f800000;                 // 1.0
      F14 = F14 - F12;
      R12 = 0x1;
      R13 = R13 - R12;
.GLOBAL wr_uspl_else_118.;
wr_uspl_else_118.:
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
.GLOBAL wr_uspl_fi_117.;
wr_uspl_fi_117.:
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
      IF GE JUMP 0x81c99a;                   // -> wr_uspl_else_119.
      R12 = 0x3f800000;                 // 1.0
      F13 = F13 - F12;
.GLOBAL wr_uspl_else_119.;
wr_uspl_else_119.:
      F15 = F15 - F13;
      R12 = 0x3e800000;                 // 0.25
      COMP(F15, F12);
      IF LE JUMP 0x81c9aa;                   // -> wr_uspl_else_120.
      R12 = 0x3f000000;                 // 0.5
      F15 = F12 - F15;
      JUMP 0x81c9b6;                         // -> wr_uspl_fi_121.
.GLOBAL wr_uspl_else_120.;
wr_uspl_else_120.:
      R12 = -0x41800000;                // -0.25
      COMP(F15, F12);
      IF GE JUMP 0x81c9b6;                   // -> wr_uspl_else_122.
      R12 = -0x41000000;                // -0.5
      F15 = F12 - F15;
.GLOBAL wr_uspl_else_122.;
wr_uspl_else_122.:
.GLOBAL wr_uspl_fi_121.;
wr_uspl_fi_121.:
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
.GLOBAL wr_uspl_sub_k_phases.;
wr_uspl_sub_k_phases.:
      R8 = DM(-26, I1);
      R14 = DM(-32, I1);
      F8 = F8 + F14, F15 = DM(-20, I1);
      F6 = F8 - F15, F12 = DM(-25, I1);
      COMP(F15, F8);
      IF LE F8 = PASS F6;
      F9 = F8 + F14, DM(0, I2) = F8;
      F3 = F9 - F15, F11 = DM(-31, I1);
      COMP(F15, F9);
      IF LE F9 = PASS F3;
      F8 = F9 + F14, DM(6, I2) = F9;
      F13 = F8 - F15, F9 = DM(-24, I1);
      COMP(F15, F8);
      IF LE F8 = PASS F13;
      F10 = F8 + F14, DM(12, I2) = F8;
      F2 = F10 - F15, F14 = DM(-30, I1);
      COMP(F15, F10);
      IF LE F10 = PASS F2;
      F8 = F12 + F11, DM(-26, I1) = F10;
      F0 = F8 - F15, DM(18, I2) = F10;
      COMP(F15, F8);
      IF LE F8 = PASS F0;
      F10 = F8 + F11, DM(1, I2) = F8;
      F5 = F10 - F15, F12 = DM(-23, I1);
      COMP(F15, F10);
      IF LE F10 = PASS F5;
      F8 = F10 + F11, DM(7, I2) = F10;
      F3 = F8 - F15, F10 = DM(-29, I1);
      COMP(F15, F8);
      IF LE F8 = PASS F3;
      F11 = F8 + F11, DM(13, I2) = F8;
      F4 = F11 - F15, F8 = DM(-22, I1);
      COMP(F15, F11);
      IF LE F11 = PASS F4;
      F9 = F9 + F14, DM(19, I2) = F11;
      F2 = F9 - F15, DM(-25, I1) = F11;
      COMP(F15, F9);
      IF LE F9 = PASS F2;
      F11 = F9 + F14, DM(2, I2) = F9;
      F3 = F11 - F15, F13 = DM(-28, I1);
      COMP(F15, F11);
      IF LE F11 = PASS F3;
      F9 = F11 + F14, DM(8, I2) = F11;
      F3 = F9 - F15, F11 = DM(-21, I1);
      COMP(F15, F9);
      IF LE F9 = PASS F3;
      F3 = F9 + F14, DM(14, I2) = F9;
      F6 = F3 - F15, F14 = DM(-27, I1);
      COMP(F15, F3);
      IF LE F3 = PASS F6;
      F9 = F12 + F10, DM(-24, I1) = F3;
      F1 = F9 - F15, DM(20, I2) = F3;
      COMP(F15, F9);
      IF LE F9 = PASS F1;
      F7 = F9 + F10, DM(3, I2) = F9;
      F1 = F7 - F15;
      COMP(F15, F7);
      IF LE F7 = PASS F1;
      F9 = F7 + F10, DM(9, I2) = F7;
      F5 = F9 - F15;
      COMP(F15, F9);
      IF LE F9 = PASS F5;
      F10 = F9 + F10, DM(15, I2) = F9;
      F6 = F10 - F15;
      COMP(F15, F10);
      IF LE F10 = PASS F6;
      F9 = F8 + F13, DM(21, I2) = F10;
      F5 = F9 - F15, DM(-23, I1) = F10;
      COMP(F15, F9);
      IF LE F9 = PASS F5;
      F8 = F9 + F13, DM(4, I2) = F9;
      F7 = F8 - F15;
      COMP(F15, F8);
      IF LE F8 = PASS F7;
      F10 = F8 + F13, DM(10, I2) = F8;
      F5 = F10 - F15;
      COMP(F15, F10);
      IF LE F10 = PASS F5;
      F9 = F10 + F13, DM(16, I2) = F10;
      F4 = F9 - F15;
      COMP(F15, F9);
      IF LE F9 = PASS F4;
      F10 = F11 + F14, DM(-22, I1) = F9;
      F13 = F10 - F15, DM(22, I2) = F9;
      COMP(F15, F10);
      IF LE F10 = PASS F13;
      F8 = F10 + F14, DM(5, I2) = F10;
      F11 = F8 - F15;
      COMP(F15, F8);
      IF LE F8 = PASS F11;
      F11 = F8 + F14, DM(11, I2) = F8;
      F2 = F11 - F15;
      COMP(F15, F11);
      IF LE F11 = PASS F2;
      F9 = F11 + F14, DM(17, I2) = F11;
      F14 = F9 - F15;
      COMP(F15, F9);
      IF LE F9 = PASS F14;
      DM(23, I2) = R9;
      DM(-21, I1) = R9;
      JUMP (M14, I12);
.GLOBAL wr_uspl_sub_k_tone_chip.;
wr_uspl_sub_k_tone_chip.:
      R11 = DM(0, I1);
      R10 = DM(0, I3);
      F8 = F11 + F10, F14 = DM(0, I2);
      R6 = TRUNC F8, F9 = DM(1, I3);
      F1 = F14 + F10;
      R13 = TRUNC F1;
      R2 = R2 - R2;                     // 0
      F12 = FLOAT R13 BY R2, F4 = DM(2, I3);
      F13 = F14 - F12;
      F14 = FLOAT R6 BY R2, F8 = DM(6, I3);
      F15 = F9 - F13;
      F12 = F11 - F14;
      F14 = F10 - F12;
      F11 = MIN(F12, F14);
      F14 = F10 - F13, F0 = DM(7, I3);
      F10 = MIN(F13, F14);
      F1 = MAX(F10, F15);
      F3 = F1 * F4, F13 = F9 - F12;
      F5 = F3 * F3, F10 = DM(5, I3);
      F13 = F0 * F5, F1 = MAX(F11, F13);
      F1 = F1 * F4, F2 = F8 + F13;
      F7 = F1 * F1, F11 = DM(4, I3);
      F12 = F0 * F7;
      F12 = F2 * F5, F0 = F8 + F12, F9 = DM(10, I3);
      F13 = F0 * F7, F2 = F10 + F12, F12 = DM(11, I3);
      F14 = F2 * F5, F2 = F10 + F13;
      F14 = F2 * F7, F0 = F11 + F14, F13 = DM(3, I3);
      F4 = F1 * F7, F2 = F11 + F14;
      F8 = F2 * F7, F15 = F9 - F12;
      F11 = F0 * F5, F0 = F8 + F13, F2 = DM(9, I3);
      F5 = F3 * F5, F6 = F11 + F13;
      F11 = F0 * F4, F10 = F9 - F12;
      F11 = F1 + F11;
      F14 = F5 * F6;
      F5 = F3 + F14;
      COMP(F9, F5);
      IF LE F15 = PASS F12;
      COMP(F9, F11);
      IF LE F10 = PASS F12;
      F5 = F10 * F15;
      F6 = F5 * F2;
      R3 = DM(0, I4);
      F3 = F6 * F3;
      DM(0, I4) = R3;
      JUMP (M14, I12);
.GLOBAL wr_uspl_sub_k_tone_sum.;
wr_uspl_sub_k_tone_sum.:
      R10 = DM(0, I0);
      R11 = DM(0, I3);
      F14 = F10 + F11, F8 = DM(1, I0);
      R3 = TRUNC F14;
      F14 = F8 + F11, F9 = DM(1, I3);
      R2 = TRUNC F14;
      R0 = R0 - R0;                     // 0
      F12 = FLOAT R3 BY R0;
      F13 = F10 - F12;
      F12 = FLOAT R2 BY R0;
      F15 = F11 - F13;
      F14 = F8 - F12;
      F12 = F9 - F13, F5 = DM(2, I3);
      F4 = F11 - F14;
      F8 = MIN(F13, F15);
      F2 = MAX(F8, F12);
      F1 = F2 * F5, F13 = F9 - F14, F2 = DM(7, I3);
      F10 = MIN(F14, F4), F14 = DM(6, I3);
      F3 = MAX(F10, F13);
      F7 = F3 * F5;
      F6 = F1 * F1, F8 = DM(2, I0);
      F3 = F7 * F7, F12 = DM(5, I3);
      F10 = F2 * F6;
      F10 = F10 + F14;
      F15 = F2 * F3;
      F10 = F10 * F6, F13 = DM(3, I0);
      F4 = F15 + F14;
      F10 = F3 * F4, F15 = F10 + F12;
      F4 = F10 + F12, F10 = DM(4, I3);
      F4 = F3 * F4, F12 = F11 + F13;
      F14 = F8 + F11;
      F15 = F15 * F6;
      R14 = TRUNC F14;
      F15 = F1 * F6, F2 = F10 + F15;
      F14 = FLOAT R14 BY R0, F5 = DM(3, I3);
      F8 = F2 * F6, F14 = F8 - F14;
      F6 = F4 + F10;
      F4 = F3 * F6, F6 = F11 - F14;
      R12 = TRUNC F12;
      F12 = FLOAT R12 BY R0;
      F2 = F8 + F5;
      F3 = F3 * F7, F8 = F9 - F14;
      F15 = F15 * F2;
      F4 = F4 + F5;
      F12 = F13 - F12, F13 = DM(10, I3);
      F3 = F3 * F4, F4 = F11 - F12;
      F14 = MIN(F14, F6);
      F2 = F1 + F15;
      F6 = MAX(F14, F8), F1 = DM(2, I3);
      F6 = F1 * F6, F14 = F9 - F12;
      F15 = F7 + F3, F8 = DM(4, I0);
      F7 = F13 + F2;
      F3 = MIN(F12, F4), F13 = DM(5, I0);
      F4 = MAX(F3, F14), F2 = DM(7, I3);
      F14 = F7 + F15;
      F7 = F6 * F6, F15 = DM(6, I3);
      F4 = F4 * F1;
      F12 = F2 * F7, F3 = F11 + F13;
      F5 = F4 * F4;
      F1 = F8 + F11;
      F10 = F2 * F5;
      F12 = F12 + F15;
      R1 = TRUNC F1;
      F1 = FLOAT R1 BY R0, F2 = DM(5, I3);
      F10 = F10 + F15;
      F12 = F12 * F7;
      R3 = TRUNC F3;
      F10 = F10 * F5;
      F0 = FLOAT R3 BY R0;
      F3 = F12 + F2;
      F12 = F8 - F1;
      F8 = F3 * F7, F3 = F11 - F12;
      F1 = F10 + F2, F10 = DM(4, I3);
      F1 = F1 * F5, F2 = F9 - F12;
      F13 = F13 - F0;
      F12 = MIN(F12, F3);
      F0 = F11 - F13;
      F3 = F8 + F10;
      F11 = F3 * F7, F9 = F9 - F13;
      F2 = MAX(F12, F2), F3 = DM(2, I3);
      F1 = F1 + F10, F12 = DM(3, I3);
      F8 = F1 * F5, F1 = F11 + F12;
      F11 = MIN(F13, F0);
      F13 = MAX(F11, F9);
      F2 = F2 * F3;
      F7 = F6 * F7;
      F9 = F1 * F7, F0 = F8 + F12, F7 = DM(7, I3);
      F1 = F2 * F2;
      F3 = F13 * F3;
      F5 = F4 * F5;
      F8 = F6 + F9;
      F9 = F1 * F7, F13 = F8 + F14;
      F11 = F0 * F5, F5 = F9 + F15;
      F0 = F3 * F3;
      F9 = F4 + F11, F8 = DM(5, I3);
      F9 = F0 * F7, F11 = F9 + F13;
      F13 = F1 * F5, F7 = F9 + F15;
      F14 = F0 * F7, F5 = F8 + F13;
      F14 = F1 * F5, F6 = F8 + F14;
      F13 = F0 * F6, F5 = F10 + F14;
      F8 = F1 * F5, F4 = F10 + F13;
      F9 = F0 * F4, F4 = F8 + F12;
      F1 = F2 * F1;
      F12 = F1 * F4, F7 = F9 + F12;
      F0 = F3 * F0, F5 = DM(8, I3);
      F15 = F2 + F12, F4 = DM(9, I3);
      F14 = F0 * F7, F12 = F11 + F15;
      F11 = F3 + F14;
      F2 = F12 + F11;
      F0 = F2 * F5;
      F3 = F0 * F4;
      R5 = DM(0, I4);
      F7 = F3 * F5;
      DM(0, I4) = R7;
      JUMP (M14, I12);
.GLOBAL wr_uspl_sub_k_tone_ring.;
wr_uspl_sub_k_tone_ring.:
      R9 = DM(0, I1);
      R11 = DM(0, I3);
      F10 = F9 + F11, F8 = DM(0, I2);
      R14 = TRUNC F10, F10 = DM(1, I3);
      F1 = F8 + F11, F6 = DM(2, I3);
      R0 = TRUNC F1;
      R7 = R7 - R7;                     // 0
      F13 = FLOAT R14 BY R7;
      F12 = FLOAT R0 BY R7;
      F14 = F8 - F12;
      F12 = F10 - F14;
      F15 = F9 - F13, F9 = DM(6, I3);
      F13 = F11 - F15, F8 = DM(5, I3);
      F4 = MIN(F15, F13);
      F15 = F10 - F15;
      F1 = MAX(F4, F15);
      F4 = F1 * F6, F13 = F11 - F14, F5 = DM(7, I3);
      F1 = F4 * F4;
      F10 = MIN(F14, F13);
      F14 = F1 * F5, F0 = MAX(F10, F12), F15 = DM(3, I3);
      F6 = F0 * F6, F7 = F9 + F14;
      F0 = F6 * F6, F13 = DM(4, I3);
      F12 = F7 * F1;
      F14 = F0 * F5, F7 = F8 + F12;
      F3 = F1 * F4, F5 = F9 + F14;
      F12 = F5 * F0, F2 = DM(9, I3);
      F8 = F1 * F7, F5 = F8 + F12;
      F10 = F0 * F5, F5 = F8 + F13;
      F10 = F1 * F5, F5 = F10 + F13;
      F9 = F0 * F5, F5 = F10 + F15;
      F0 = F0 * F6, F1 = F9 + F15;
      F9 = F0 * F1;
      F1 = F6 + F9;
      F10 = F3 * F5;
      F6 = F4 + F10;
      F6 = F6 * F1;
      F4 = F6 * F2;
      R0 = DM(0, I4);
      F4 = F4 * F0;
      DM(0, I4) = R4;
      JUMP (M14, I12);
.GLOBAL wr_uspl_sub_k_tone_scan.;
wr_uspl_sub_k_tone_scan.:
      R8 = DM(0, I1);
      R15 = DM(0, I3);
      F4 = F8 + F15, F9 = DM(1, I3);
      R7 = TRUNC F4, F1 = DM(2, I3);
      R13 = R13 - R13;                  // 0
      F14 = FLOAT R7 BY R13, F4 = DM(7, I3);
      F12 = F8 - F14, F14 = DM(6, I3);
      F13 = F15 - F12, F10 = DM(5, I3);
      F15 = F9 - F12, F9 = DM(4, I3);
      F8 = MIN(F12, F13);
      F7 = MAX(F8, F15), F12 = DM(3, I3);
      F7 = F7 * F1;
      F3 = F7 * F7;
      F8 = F4 * F3;
      F4 = F3 * F7, F5 = F8 + F14, F1 = DM(9, I3);
      F15 = F5 * F3;
      F5 = F15 + F10;
      F15 = F5 * F3;
      F6 = F15 + F9;
      F11 = F6 * F3;
      F0 = F11 + F12;
      F14 = F4 * F0;
      F7 = F7 + F14;
      F0 = F7 * F1;
      R4 = DM(0, I4);
      F7 = F0 * F4;
      DM(0, I4) = R7;
      JUMP (M14, I12);
.GLOBAL wr_uspl_sub_k_finish.;
wr_uspl_sub_k_finish.:
      R9 = DM(0, I0);
      R15 = DM(-32, I3);
      F1 = F9 - F15, F0 = DM(-27, I3);
      F10 = F0 * F1, F2 = DM(-31, I3);
      F12 = F15 + F10, F9 = DM(1, I0);
      F6 = F9 - F12, F4 = DM(-26, I3);
      F11 = F4 * F2, F1 = DM(-30, I3);
      F11 = F0 * F6, F9 = F11 + F12, F5 = DM(-25, I3);
      F15 = F1 * F5, F14 = F11 + F12, F8 = DM(2, I0);
      F13 = F2 * F5, F2 = F9 - F15, F1 = DM(-24, I3);
      F9 = F2 * F4, F6 = F8 - F14, F7 = DM(-23, I3);
      F11 = F0 * F6, F10 = F9 + F14, F6 = DM(-29, I3);
      F15 = F2 * F5, F3 = F10 - F13, F9 = DM(3, I0);
      F8 = F3 * F4, F13 = F11 + F14, DM(-7, I3) = F15;
      F10 = F3 * F5, F5 = F9 - F13, DM(-6, I3) = F14;
      F9 = F0 * F5, F11 = F8 + F13, F5 = DM(-28, I3);
      F2 = F2 * F1, DM(-5, I3) = F10;
      F8 = F2 * F7, F0 = F11 - F15, DM(-4, I3) = F9;
      F8 = F0 * F4, F15 = F8 + F12, F4 = DM(-22, I3);
      F11 = F4 * F6, DM(-3, I3) = F12;
      F3 = F3 * F1, DM(-2, I3) = F2;
      F11 = F3 * F7, F15 = F11 + F15, DM(-1, I3) = F8;
      F9 = F13 + F9, DM(0, I3) = F3;
      F11 = F14 + F11, DM(1, I3) = F13;
      F14 = F0 * F1, DM(2, I3) = F11;
      F8 = F9 + F8, DM(-7, I3) = F0;
      F0 = F7 * F14, DM(-4, I3) = F9;
      F10 = F8 - F10, F8 = DM(-21, I3);
      F5 = F8 * F5, DM(-1, I3) = F14;
      F5 = F15 - F5, DM(-5, I3) = F10;
      F15 = F4 * F5, F14 = DM(-20, I3);
      F9 = F5 * F14, F3 = DM(-19, I3);
      F6 = F8 * F6, F7 = DM(-18, I3);
      F15 = F11 + F15, F11 = DM(-23, I3);
      F2 = F2 + F9, DM(2, I3) = F5;
      F6 = F15 - F6, DM(-2, I3) = F2;
      F15 = F4 * F6, F9 = DM(0, I3);
      F0 = F13 + F0, F4 = DM(-17, I3);
      F12 = F3 * F12, F13 = DM(-4, I3);
      F2 = F7 * F2, DM(-3, I3) = F0;
      F3 = F6 * F14, DM(-2, I3) = F15;
      F1 = F10 * F1;
      F2 = F12 + F2, F12 = DM(-22, I3);
      F5 = F8 * F5, F10 = DM(-19, I3);
      F0 = F0 + F15, DM(2, I3) = F6;
      F11 = F11 * F1, DM(-3, I3) = F0;
      F2 = F2 * F4, F11 = F11 + F13, DM(-2, I3) = F1;
      F3 = F9 + F3, F9 = DM(-6, I3);
      F5 = F0 - F5, DM(0, I3) = F11;
      F15 = F12 * F5, DM(-3, I3) = F2;
      F11 = F3 * F7, F3 = F11 + F15, F0 = DM(-15, I3);
      F12 = F10 * F9, DM(0, I3) = F3;
      F15 = F2 * F2, DM(-6, I3) = F11;
      F9 = F5 * F14, F2 = DM(-1, I3);
      F11 = F12 + F11, F12 = DM(1, I3);
      F6 = F8 * F6, DM(-6, I3) = F5;
      F8 = F0 * F15, DM(2, I3) = F11;
      F2 = F2 + F9, F9 = DM(-16, I3);
      F3 = F3 - F6, DM(-1, I3) = F15;
      F6 = F11 * F4, DM(0, I3) = F3;
      F12 = F10 * F12, F11 = DM(-13, I3);
      F8 = F9 + F8, DM(2, I3) = F12;
      F2 = F7 * F2, DM(1, I3) = F8;
      F5 = F6 * F6, F15 = DM(-14, I3);
      F14 = F3 * F14;
      R3 = R11 - R8;
      F2 = F12 + F2;
      F12 = F0 * F5, DM(2, I3) = F6;
      F2 = F2 * F4, F12 = F9 + F12;
      F1 = F1 + F14;
      F14 = F8 * F3, DM(-2, I3) = F5;
      F10 = F10 * F13;
      F1 = F7 * F1, F7 = DM(-1, I3);
      F14 = F15 - F14;
      F13 = F2 * F2;
      F1 = F10 + F1;
      R10 = R11 - R12, F6 = DM(-3, I3);
      F3 = F3 * F14;
      F14 = F0 * F13;
      F4 = F1 * F4, F1 = F9 + F14;
      F14 = F12 * F10;
      F5 = F8 * F3;
      F14 = F15 - F14;
      F6 = F4 * F4;
      R7 = R11 - R1;
      F5 = F15 - F5;
      F10 = F10 * F14, F14 = DM(-1, I3);
      F14 = F0 * F6, F0 = F9 + F14;
      F14 = F1 * F7, F11 = F9 + F14, DM(-1, I3) = F4;
      F3 = F3 * F5, F5 = DM(-13, I3);
      F4 = F12 * F10, F9 = DM(-3, I3);
      F8 = F8 * F3;
      F14 = F15 - F14, DM(1, I3) = F6;
      R5 = R5 - R11, F6 = DM(-16, I3);
      F4 = F15 - F4;
      F8 = F15 - F8;
      F7 = F7 * F14, F14 = DM(-2, I3);
      F6 = F11 * F5;
      F4 = F10 * F4, F10 = DM(-16, I3);
      F14 = F1 * F7, F15 = F10 + F14;
      F3 = F3 * F8, F8 = DM(-14, I3);
      F0 = F9 * F0, DM(-2, I3) = F2;
      F12 = F12 * F4, F2 = DM(-11, I3);
      F6 = F8 - F6, F10 = DM(-9, I3);
      F0 = F0 * F3, F3 = DM(2, I3);
      F14 = F8 - F14;
      F12 = F8 - F12;
      F6 = F5 * F6, F5 = DM(-12, I3);
      F7 = F7 * F14, F14 = DM(-10, I3);
      COMP(F9, F2);
      IF LE F0 = PASS F10;
      F15 = F3 * F15;
      F4 = F4 * F12, F12 = DM(-8, I3);
      F2 = F11 * F6;
      COMP(F5, F9);
      IF LE F0 = PASS F14;
      F1 = F1 * F7, DM(-3, I3) = F11;
      F2 = F8 - F2, F9 = DM(-16, I3);
      F6 = F2 * F6, F2 = F9 + F13, F13 = DM(-11, I3);
      F15 = F15 * F4, F4 = DM(-2, I3);
      F0 = F0 * F12;
      F1 = F8 - F1, DM(0, I2) = F0;
      COMP(F3, F13);
      IF LE F15 = PASS F10;
      F0 = F7 * F1, F1 = DM(1, I3);
      F7 = F4 * F2, F2 = DM(-1, I3);
      F11 = F11 * F6;
      COMP(F5, F3);
      IF LE F15 = PASS F14;
      F7 = F7 * F0, DM(2, I3) = F6;
      F9 = F9 + F1, F0 = DM(-4, I3);
      F1 = F15 * F12, DM(-32, I3) = F0;
      F3 = F8 - F11, DM(1, I2) = F1;
      COMP(F4, F13);
      IF LE F7 = PASS F10;
      F1 = F2 * F9, F0 = DM(0, I3);
      F6 = F6 * F3, DM(-29, I3) = F0;
      COMP(F5, F4);
      IF LE F7 = PASS F14;
      F3 = F1 * F6, F8 = DM(-7, I3);
      F4 = F7 * F12, DM(-30, I3) = F8;
      COMP(F2, F13);
      IF LE F3 = PASS F10;
      COMP(F5, F2);
      IF LE F3 = PASS F14;
      F0 = F3 * F12, DM(2, I2) = F4;
      DM(3, I2) = R0;
      R0 = DM(-6, I3);
      DM(-28, I3) = R0;
      R3 = DM(-5, I3);
      DM(-31, I3) = R3;
      JUMP (M14, I12);
