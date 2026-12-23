// u_contour.asm -- RIFT's CONTOUR (machine type 41) as a genie unit. RIFT by De-Pattern (DN2-Rift),
// AGPL-3.0 (src/dnfw/rift/NOTICE.md). GENERATED from dnfw.rift.genie (unit); do not edit.

.SECTION/PM seg_pmco;

.GLOBAL wr_rift_u_contour.;
wr_rift_u_contour.:
      R0 = -0x6effff00;
      I5 = R0;                          // the hot scratch's base + WIN words (area 1)
      R0 = DM(0x26fc0c);
      R0 = PASS R0;
      IF EQ JUMP 0x819020;                   // -> wr_uctr_else_1.
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 6;
      R11 = -0x70000000;
      R12 = R11 + R12;
      I2 = R12;                         // this slot's CONTOUR voice (area 0)
      DM(-12, I5) = R12;
      R0 = R0 - R0;                     // 0
      DM(3, I2) = R0;
      DM(15, I2) = R0;
.GLOBAL wr_uctr_else_1.;
wr_uctr_else_1.:
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 6;
      R11 = -0x70000000;
      R12 = R11 + R12;
      I2 = R12;                         // this slot's CONTOUR voice (area 0)
      DM(-12, I5) = R12;
      R0 = DM(0x25c4ac);
      R0 = LSHIFT R0 BY -16;
      R1 = 0x1;
      R9 = DM(0x26fc04);
      R1 = LSHIFT R1 BY R9;
      R0 = R0 AND R1;
      DM(-17, I5) = R0;
      R9 = DM(0x26fc04);
      R10 = R9 + R9;
      R12 = 0x25c48e;
      R0 = R12 + R10;
      I12 = 0x81904e;                        // return address - 1: wr_uctr_ret_2. - 1
      JUMP 0x819825;                         // -> wr_uctr_sub_half.
.GLOBAL wr_uctr_ret_2.;
wr_uctr_ret_2.:
      R8 = PASS R0;
      R12 = -0x8;
      F8 = FLOAT R8 BY R12;
      DM(-32, I5) = R8;
      R0 = DM(3, I2);
      R1 = 0x43545221;
      COMP(R0, R1);
      IF EQ JUMP 0x819070;                   // -> wr_uctr_else_3.
      R12 = DM(-12, I5);
      I4 = R12;
      R5 = R5 - R5;                     // 0.0
      R10 = 0xf;
.GLOBAL wr_uctr_loop_4.;
wr_uctr_loop_4.:
      DM(I4, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP 0x819066;                   // -> wr_uctr_loop_4.
      R0 = 0x43545221;
      DM(3, I2) = R0;
.GLOBAL wr_uctr_else_3.;
wr_uctr_else_3.:
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x26fcd0;
      R12 = R11 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      R0 = PASS R0;
      IF EQ JUMP 0x819088;                   // -> wr_uctr_else_5.
      R0 = R0 - R0;                     // 0
      DM(0, I1) = R0;
      DM(0, I2) = R0;
.GLOBAL wr_uctr_else_5.;
wr_uctr_else_5.:
      R0 = DM(-17, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x819094;                   // -> wr_uctr_else_6.
      R0 = R0 - R0;                     // 0
      DM(15, I2) = R0;
      JUMP 0x819122;                         // -> wr_uctr_fi_7.
.GLOBAL wr_uctr_else_6.;
wr_uctr_else_6.:
      R0 = DM(0, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x819122;                   // -> wr_uctr_else_8.
      R0 = DM(15, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x819110;                   // -> wr_uctr_else_9.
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
.GLOBAL wr_uctr_loop_10.;
wr_uctr_loop_10.:
      R6 = DM(I1, M6);
      F7 = MAX(F7, F6);
      F6 = F13 - F6;
      F7 = MAX(F7, F6);
      R10 = R10 - 1;
      IF NE JUMP 0x8190b5;                   // -> wr_uctr_loop_10.
      R0 = DM(15, I2);
      R6 = LSHIFT R0 BY -30;
      R12 = 0x3fffffff;
      R0 = R0 AND R12;
      R12 = 0x37800000;                 // 1.52587890625e-05
      COMP(F7, F12);
      IF GE JUMP 0x819100;                   // -> wr_uctr_else_11.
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
      IF GT JUMP 0x8190f9;                   // -> wr_uctr_else_12.
      R11 = 0x1;
      R0 = R11 + R0;
      R6 = PASS R6;
      IF EQ JUMP 0x8190f6;                   // -> wr_uctr_else_13.
      R0 = 0x1;
.GLOBAL wr_uctr_else_13.;
wr_uctr_else_13.:
      JUMP 0x8190fd;                         // -> wr_uctr_fi_14.
.GLOBAL wr_uctr_else_12.;
wr_uctr_else_12.:
      R11 = 0x20;
      R0 = R11 + R0;
.GLOBAL wr_uctr_fi_14.;
wr_uctr_fi_14.:
      JUMP 0x819102;                         // -> wr_uctr_fi_15.
.GLOBAL wr_uctr_else_11.;
wr_uctr_else_11.:
      R0 = 0x1;
.GLOBAL wr_uctr_fi_15.;
wr_uctr_fi_15.:
      DM(15, I2) = R0;
      R12 = 0x800;
      COMP(R0, R12);
      IF LE JUMP 0x81910d;                   // -> wr_uctr_else_16.
      R0 = R0 - R0;                     // 0
      DM(0, I2) = R0;
.GLOBAL wr_uctr_else_16.;
wr_uctr_else_16.:
      JUMP 0x819122;                         // -> wr_uctr_fi_17.
.GLOBAL wr_uctr_else_9.;
wr_uctr_else_9.:
      R10 = DM(0x26fc04);
      R0 = 0x1;
      R0 = LSHIFT R0 BY R10;
      R11 = DM(0x25c4b0);
      R0 = R0 AND R11;
      IF EQ JUMP 0x819122;                   // -> wr_uctr_else_18.
      R0 = 0x1;
      DM(15, I2) = R0;
.GLOBAL wr_uctr_else_18.;
wr_uctr_else_18.:
.GLOBAL wr_uctr_fi_17.;
wr_uctr_fi_17.:
.GLOBAL wr_uctr_else_8.;
wr_uctr_else_8.:
.GLOBAL wr_uctr_fi_7.;
wr_uctr_fi_7.:
      R1 = DM(0, I2);
      R0 = DM(-17, I5);
      R0 = R0 OR R1;
      IF EQ JUMP 0x81919d;                   // -> wr_uctr_else_19.
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 7;
      R13 = LSHIFT R9 BY 4;
      R12 = R12 + R13;
      R13 = LSHIFT R9 BY 1;
      R10 = R12 + R13;
      DM(-37, I5) = R10;
      R0 = 0x10;
      DM(-61, I5) = R0;
      R0 = -0x6e000000;
      DM(-35, I5) = R0;
      R0 = -0x6efffef0;
      DM(-36, I5) = R0;
.GLOBAL wr_uctr_vloop_20.;
wr_uctr_vloop_20.:
      R12 = DM(-35, I5);
      I3 = R12;
      R10 = DM(0, I3);
      R12 = DM(-37, I5);
      R10 = R12 + R10;
      R12 = 0x25c48c;
      R0 = R12 + R10;
      I12 = 0x81915d;                        // return address - 1: wr_uctr_ret_21. - 1
      JUMP 0x819825;                         // -> wr_uctr_sub_half.
.GLOBAL wr_uctr_ret_21.;
wr_uctr_ret_21.:
      R4 = PASS R0;
      R4 = LSHIFT R4 BY -8;
      R12 = DM(-35, I5);
      I3 = R12;
      R12 = DM(1, I3);
      R4 = MIN(R4, R12);
      R5 = DM(3, I3);
      R5 = PASS R5;
      IF EQ JUMP 0x81917a;                   // -> wr_uctr_else_22.
      R12 = R12 - R12;                  // 0
      F4 = FLOAT R4 BY R12;
      F4 = F4 * F5;
      R6 = 0x3f008312;                  // 0.5019999742507935
      F4 = F4 + F6;
      R4 = TRUNC F4;
.GLOBAL wr_uctr_else_22.;
wr_uctr_else_22.:
      R12 = R12 - R12;                  // 0
      F4 = FLOAT R4 BY R12;
      R12 = DM(-36, I5);
      I3 = R12;
      DM(0, I3) = R4;
      R13 = DM(-35, I5);
      R12 = 0x10;
      R13 = R12 + R13;
      DM(-35, I5) = R13;
      R13 = DM(-36, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(-36, I5) = R13;
      R0 = DM(-61, I5);
      R12 = 0x1;
      R0 = R0 - R12;
      DM(-61, I5) = R0;
      IF NE JUMP 0x819149;                   // -> wr_uctr_vloop_20.
.GLOBAL wr_uctr_else_19.;
wr_uctr_else_19.:
      R0 = DM(-17, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x8191cc;                   // -> wr_uctr_else_23.
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x26fc90;
      R12 = R11 + R12;
      I1 = R12;
      R0 = R0 - R0;                     // 0
      DM(0, I1) = R0;
      R0 = 0x1;
      DM(0, I2) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(4, I2) = R0;
      DM(5, I2) = R0;
      DM(7, I2) = R0;
      DM(8, I2) = R0;
      DM(9, I2) = R0;
      DM(10, I2) = R0;
      DM(11, I2) = R0;
      DM(12, I2) = R0;
      DM(13, I2) = R0;
      DM(14, I2) = R0;
.GLOBAL wr_uctr_else_23.;
wr_uctr_else_23.:
      R0 = DM(0, I2);
      R0 = PASS R0;
      IF NE JUMP 0x8191ee;                   // -> wr_uctr_else_24.
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x254a60;
      R12 = R11 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      I4 = R0;                          // the slot's buffer
      R5 = R5 - R5;                     // 0.0
      R10 = 0x20;
.GLOBAL wr_uctr_loop_25.;
wr_uctr_loop_25.:
      DM(I4, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP 0x8191e6;                   // -> wr_uctr_loop_25.
      JUMP 0x8191f4;                         // -> wr_uctr_fi_26.
.GLOBAL wr_uctr_else_24.;
wr_uctr_else_24.:
      I12 = 0x8191f3;                        // return address - 1: wr_uctr_rret_27. - 1
      JUMP 0x819245;                         // -> wr_uctr_rt_c_render.
.GLOBAL wr_uctr_rret_27.;
wr_uctr_rret_27.:
.GLOBAL wr_uctr_fi_26.;
wr_uctr_fi_26.:
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 6;
      R11 = -0x70000000;
      R12 = R11 + R12;
      I2 = R12;                         // this slot's CONTOUR voice (area 0)
      DM(-12, I5) = R12;
      R0 = DM(0, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x81923e;                   // -> wr_uctr_else_28.
      R0 = DM(15, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x81923e;                   // -> wr_uctr_else_29.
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
.GLOBAL wr_uctr_loop_30.;
wr_uctr_loop_30.:
      R6 = DM(I1, M6);
      F7 = MAX(F7, F6);
      F6 = F13 - F6;
      F7 = MAX(F7, F6);
      R10 = R10 - 1;
      IF NE JUMP 0x819224;                   // -> wr_uctr_loop_30.
      R12 = 0x3b800000;                 // 0.00390625
      COMP(F7, F12);
      IF LT JUMP 0x81923e;                   // -> wr_uctr_else_31.
      R0 = DM(15, I2);
      R12 = 0x40000000;
      R0 = R0 OR R12;
      DM(15, I2) = R0;
.GLOBAL wr_uctr_else_31.;
wr_uctr_else_31.:
.GLOBAL wr_uctr_else_29.;
wr_uctr_else_29.:
.GLOBAL wr_uctr_else_28.;
wr_uctr_else_28.:
      R12 = DM(0x26fc08);
      I12 = R12;
      JUMP (M14, I12);                  // back to the RIFT walk
.GLOBAL wr_uctr_rt_c_render.;
wr_uctr_rt_c_render.:
      DM(20, I5) = I12;                 // the return address, in its own word
      R0 = DM(4, I5);
      R1 = 0x42800000;                  // 64.0
      F0 = F0 - F1;
      R1 = 0x3ec00000;                  // 0.375
      F0 = F0 * F1;
      R1 = DM(-32, I5);
      F0 = F1 + F0;
      R1 = 0x428a0000;                  // 69.0
      F0 = F0 - F1;
      R1 = 0x3daaaaab;                  // 0.0833333358168602
      F0 = F0 * F1;
      I12 = 0x819262;                        // return address - 1: wr_uctr_ret_32. - 1
      JUMP 0x81983d;                         // -> wr_uctr_sub_o_exp2.
.GLOBAL wr_uctr_ret_32.;
wr_uctr_ret_32.:
      R1 = 0x43dc0000;                  // 440.0
      F0 = F1 * F0;
      DM(-43, I5) = R0;
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      DM(-41, I5) = R0;
      R0 = DM(5, I5);
      R0 = TRUNC F0;
      R0 = LSHIFT R0 BY -3;
      R12 = 0xf;
      R0 = MIN(R0, R12);
      R0 = LSHIFT R0 BY 2;
      R12 = -0x6dffff00;
      R0 = R12 + R0;
      I3 = R0;
      R0 = DM(0, I3);
      DM(-28, I5) = R0;
      R0 = DM(-41, I5);
      R1 = DM(-28, I5);
      F0 = F0 * F1;
      DM(-39, I5) = R0;
      R0 = DM(6, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      DM(-22, I5) = R0;
      R0 = DM(7, I5);
      F0 = F0 * F1;
      DM(-21, I5) = R0;
      R0 = DM(8, I5);
      R1 = 0x42800000;                  // 64.0
      F0 = F0 - F1;
      R1 = 0x3c800000;                  // 0.015625
      F0 = F0 * F1;
      DM(-60, I5) = R0;
      R0 = DM(9, I5);
      R1 = 0x42800000;                  // 64.0
      F0 = F0 - F1;
      R1 = 0x3c800000;                  // 0.015625
      F0 = F0 * F1;
      DM(-59, I5) = R0;
      R0 = DM(10, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      DM(-27, I5) = R0;
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      R1 = 0x3e800000;                  // 0.25
      F0 = F0 + F1;
      I12 = 0x8192ca;                        // return address - 1: wr_uctr_ret_33. - 1
      JUMP 0x81988d;                         // -> wr_uctr_sub_o_sint.
.GLOBAL wr_uctr_ret_33.;
wr_uctr_ret_33.:
      DM(-63, I5) = R0;
      R0 = DM(-27, I5);
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      I12 = 0x8192d8;                        // return address - 1: wr_uctr_ret_34. - 1
      JUMP 0x81988d;                         // -> wr_uctr_sub_o_sint.
.GLOBAL wr_uctr_ret_34.;
wr_uctr_ret_34.:
      DM(-24, I5) = R0;
      R0 = DM(11, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      DM(-58, I5) = R0;
      R1 = DM(-58, I5);
      F0 = F0 * F1;
      R1 = 0x3f19999a;                  // 0.6000000238418579
      F0 = F0 * F1;
      DM(-56, I5) = R0;
      R0 = DM(12, I5);
      R1 = 0x3d800000;                  // 0.0625
      F0 = F0 * F1;
      DM(-23, I5) = R0;
      R0 = TRUNC F0;
      DM(-26, I5) = R0;
      R0 = R0 + 1;
      R12 = 0x7;
      R0 = R0 AND R12;
      DM(-25, I5) = R0;
      R0 = DM(13, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      DM(-33, I5) = R0;
      R0 = DM(14, I5);
      F0 = F0 * F1;
      R1 = 0x3f4ccccd;                  // 0.800000011920929
      F0 = F0 * F1;
      DM(-9, I5) = R0;
      R0 = DM(15, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = 0x40400000;                  // 3.0
      F0 = F0 * F1;
      DM(-49, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-49, I5);
      F0 = F0 + F1;
      DM(-48, I5) = R0;
      R0 = DM(16, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = 0x3fc00000;                  // 1.5
      F0 = F0 * F1;
      DM(-50, I5) = R0;
      R0 = DM(17, I5);
      DM(-51, I5) = R0;
      R1 = 0x40d00000;                  // 6.5
      COMP(F0, F1);
      IF LE JUMP 0x81934b;                   // -> wr_uctr_else_35.
      R0 = DM(-51, I5);
      R1 = 0x40e00000;                  // 7.0
      F0 = F0 - F1;
      R1 = 0x3ef33333;                  // 0.4749999940395355
      F0 = F0 * F1;
      R1 = 0x40e00000;                  // 7.0
      F0 = F1 + F0;
      DM(-51, I5) = R0;
.GLOBAL wr_uctr_else_35.;
wr_uctr_else_35.:
      R0 = DM(-51, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = 0x3e800000;                  // 0.25
      F0 = F0 * F1;
      DM(-54, I5) = R0;
      R0 = DM(18, I5);
      R0 = TRUNC F0;
      R0 = LSHIFT R0 BY -3;
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      DM(-46, I5) = R0;
      R0 = DM(19, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = 0x3f4ccccd;                  // 0.800000011920929
      F0 = F0 * F1;
      DM(-34, I5) = R0;
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x254a60;
      R12 = R11 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      DM(-29, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      DM(-30, I5) = R0;
      R0 = 0x1;
      DM(-31, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(-45, I5) = R0;
      R0 = DM(-41, I5);
      R1 = 0x3e000000;                  // 0.125
      F0 = F0 * F1;
      DM(-64, I5) = R0;
      R0 = DM(-41, I5);
      R1 = 0x3ba8f5c2;                  // 0.005156249739229679
      COMP(F0, F1);
      IF LE JUMP 0x8193a1;                   // -> wr_uctr_else_36.
      R0 = 0x1;
      DM(-45, I5) = R0;
.GLOBAL wr_uctr_else_36.;
wr_uctr_else_36.:
      R0 = DM(14, I2);
      R1 = 0x3f000000;                  // 0.5
      COMP(F0, F1);
      IF LE JUMP 0x8193b3;                   // -> wr_uctr_else_37.
      R0 = 0x1;
      DM(-45, I5) = R0;
      R0 = 0x3a28f5c2;                  // 0.0006445312174037099
      DM(-64, I5) = R0;
.GLOBAL wr_uctr_else_37.;
wr_uctr_else_37.:
      R0 = R0 - R0;                     // 0
      DM(-10, I5) = R0;
      R0 = DM(-45, I5);
      R0 = PASS R0;
      IF NE JUMP 0x8193c7;                   // -> wr_uctr_else_38.
      R0 = DM(-54, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x8193c7;                   // -> wr_uctr_else_39.
      R0 = 0x1;
      DM(-10, I5) = R0;
.GLOBAL wr_uctr_else_39.;
wr_uctr_else_39.:
.GLOBAL wr_uctr_else_38.;
wr_uctr_else_38.:
      R0 = DM(-54, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x8193e3;                   // -> wr_uctr_else_40.
      R0 = DM(-41, I5);
      R1 = 0x3ba8f5c2;                  // 0.005156249739229679
      COMP(F0, F1);
      IF LE JUMP 0x8193e3;                   // -> wr_uctr_else_41.
      R0 = DM(-41, I5);
      R1 = 0x4341f07d;                  // 193.9394073486328
      F0 = F0 * F1;
      R1 = DM(-54, I5);
      F0 = F1 * F0;
      DM(-54, I5) = R0;
.GLOBAL wr_uctr_else_41.;
wr_uctr_else_41.:
.GLOBAL wr_uctr_else_40.;
wr_uctr_else_40.:
      R0 = 0x20;
      DM(-62, I5) = R0;
.GLOBAL wr_uctr_loop_42.;
wr_uctr_loop_42.:
      R0 = DM(7, I2);
      DM(-47, I5) = R0;
      R0 = DM(-45, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x8193f8;                   // -> wr_uctr_else_43.
      R0 = DM(7, I2);
      R1 = DM(12, I2);
      F0 = F0 - F1;
      DM(-47, I5) = R0;
.GLOBAL wr_uctr_else_43.;
wr_uctr_else_43.:
      R0 = DM(-54, I5);
      R1 = DM(-47, I5);
      F0 = F0 * F1;
      DM(-52, I5) = R0;
      R0 = DM(-41, I5);
      R1 = DM(-52, I5);
      F0 = F0 + F1;
      R1 = DM(4, I2);
      F0 = F1 + F0;
      I12 = 0x81940d;                        // return address - 1: wr_uctr_ret_44. - 1
      JUMP 0x8198e2;                         // -> wr_uctr_sub_frac.
.GLOBAL wr_uctr_ret_44.;
wr_uctr_ret_44.:
      DM(4, I2) = R0;
      R0 = DM(-39, I5);
      R1 = DM(-52, I5);
      F0 = F0 + F1;
      R1 = DM(5, I2);
      F0 = F1 + F0;
      I12 = 0x81941e;                        // return address - 1: wr_uctr_ret_45. - 1
      JUMP 0x8198e2;                         // -> wr_uctr_sub_frac.
.GLOBAL wr_uctr_ret_45.;
wr_uctr_ret_45.:
      DM(5, I2) = R0;
      R0 = DM(6, I2);
      R1 = 0x3635c0cf;                  // 2.7083331133326283e-06
      F0 = F0 + F1;
      I12 = 0x81942c;                        // return address - 1: wr_uctr_ret_46. - 1
      JUMP 0x8198e2;                         // -> wr_uctr_sub_frac.
.GLOBAL wr_uctr_ret_46.;
wr_uctr_ret_46.:
      DM(6, I2) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(-57, I5) = R0;
      R0 = DM(-56, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x819447;                   // -> wr_uctr_else_47.
      R0 = DM(6, I2);
      I12 = 0x819440;                        // return address - 1: wr_uctr_ret_48. - 1
      JUMP 0x81988d;                         // -> wr_uctr_sub_o_sint.
.GLOBAL wr_uctr_ret_48.;
wr_uctr_ret_48.:
      R1 = DM(-56, I5);
      F0 = F1 * F0;
      DM(-57, I5) = R0;
.GLOBAL wr_uctr_else_47.;
wr_uctr_else_47.:
      R0 = DM(5, I2);
      R1 = 0x3e800000;                  // 0.25
      F0 = F0 + F1;
      R1 = DM(-57, I5);
      F0 = F0 + F1;
      I12 = 0x819455;                        // return address - 1: wr_uctr_ret_49. - 1
      JUMP 0x81988d;                         // -> wr_uctr_sub_o_sint.
.GLOBAL wr_uctr_ret_49.;
wr_uctr_ret_49.:
      DM(-13, I5) = R0;
      R0 = DM(-50, I5);
      R1 = DM(-13, I5);
      F0 = F0 * F1;
      R1 = DM(4, I2);
      F0 = F1 + F0;
      R1 = DM(-57, I5);
      F0 = F0 + F1;
      I12 = 0x819469;                        // return address - 1: wr_uctr_ret_50. - 1
      JUMP 0x81988d;                         // -> wr_uctr_sub_o_sint.
.GLOBAL wr_uctr_ret_50.;
wr_uctr_ret_50.:
      DM(-14, I5) = R0;
      R0 = DM(-22, I5);
      R1 = DM(-14, I5);
      F0 = F0 * F1;
      DM(-7, I5) = R0;
      R0 = DM(-21, I5);
      R1 = DM(-13, I5);
      F0 = F0 * F1;
      DM(-2, I5) = R0;
      R0 = DM(-7, I5);
      R1 = DM(-63, I5);
      F0 = F0 * F1;
      R1 = DM(-2, I5);
      R2 = DM(-24, I5);
      F1 = F1 * F2;
      F0 = F0 - F1;
      R1 = DM(-60, I5);
      F0 = F0 + F1;
      DM(-8, I5) = R0;
      R0 = DM(-7, I5);
      R1 = DM(-24, I5);
      F0 = F0 * F1;
      R1 = DM(-2, I5);
      R2 = DM(-63, I5);
      F1 = F1 * F2;
      F0 = F0 + F1;
      R1 = DM(-59, I5);
      F0 = F0 + F1;
      DM(-3, I5) = R0;
      R1 = DM(-3, I5);
      F0 = F0 * F1;
      R1 = DM(-9, I5);
      F0 = F1 * F0;
      R1 = DM(-8, I5);
      F0 = F1 + F0;
      DM(-8, I5) = R0;
      R0 = DM(-26, I5);
      R1 = 0x4;
      COMP(R0, R1);
      IF GE JUMP 0x8194eb;                   // -> wr_uctr_else_51.
      R0 = DM(-26, I5);
      R1 = 0x2;
      COMP(R0, R1);
      IF GE JUMP 0x8194d1;                   // -> wr_uctr_else_52.
      R0 = DM(-26, I5);
      R1 = 0x1;
      COMP(R0, R1);
      IF GE JUMP 0x8194c8;                   // -> wr_uctr_else_53.
      I12 = 0x8194c4;                        // return address - 1: wr_uctr_rret_54. - 1
      JUMP 0x81967e;                         // -> wr_uctr_rt_c_s0.
.GLOBAL wr_uctr_rret_54.;
wr_uctr_rret_54.:
      JUMP 0x8194ce;                         // -> wr_uctr_fi_55.
.GLOBAL wr_uctr_else_53.;
wr_uctr_else_53.:
      I12 = 0x8194cd;                        // return address - 1: wr_uctr_rret_56. - 1
      JUMP 0x8196ab;                         // -> wr_uctr_rt_c_s1.
.GLOBAL wr_uctr_rret_56.;
wr_uctr_rret_56.:
.GLOBAL wr_uctr_fi_55.;
wr_uctr_fi_55.:
      JUMP 0x8194e8;                         // -> wr_uctr_fi_57.
.GLOBAL wr_uctr_else_52.;
wr_uctr_else_52.:
      R0 = DM(-26, I5);
      R1 = 0x3;
      COMP(R0, R1);
      IF GE JUMP 0x8194e2;                   // -> wr_uctr_else_58.
      I12 = 0x8194de;                        // return address - 1: wr_uctr_rret_59. - 1
      JUMP 0x8196d9;                         // -> wr_uctr_rt_c_s2.
.GLOBAL wr_uctr_rret_59.;
wr_uctr_rret_59.:
      JUMP 0x8194e8;                         // -> wr_uctr_fi_60.
.GLOBAL wr_uctr_else_58.;
wr_uctr_else_58.:
      I12 = 0x8194e7;                        // return address - 1: wr_uctr_rret_61. - 1
      JUMP 0x819711;                         // -> wr_uctr_rt_c_s3.
.GLOBAL wr_uctr_rret_61.;
wr_uctr_rret_61.:
.GLOBAL wr_uctr_fi_60.;
wr_uctr_fi_60.:
.GLOBAL wr_uctr_fi_57.;
wr_uctr_fi_57.:
      JUMP 0x819524;                         // -> wr_uctr_fi_62.
.GLOBAL wr_uctr_else_51.;
wr_uctr_else_51.:
      R0 = DM(-26, I5);
      R1 = 0x6;
      COMP(R0, R1);
      IF GE JUMP 0x81950d;                   // -> wr_uctr_else_63.
      R0 = DM(-26, I5);
      R1 = 0x5;
      COMP(R0, R1);
      IF GE JUMP 0x819504;                   // -> wr_uctr_else_64.
      I12 = 0x819500;                        // return address - 1: wr_uctr_rret_65. - 1
      JUMP 0x819738;                         // -> wr_uctr_rt_c_s4.
.GLOBAL wr_uctr_rret_65.;
wr_uctr_rret_65.:
      JUMP 0x81950a;                         // -> wr_uctr_fi_66.
.GLOBAL wr_uctr_else_64.;
wr_uctr_else_64.:
      I12 = 0x819509;                        // return address - 1: wr_uctr_rret_67. - 1
      JUMP 0x81975f;                         // -> wr_uctr_rt_c_s5.
.GLOBAL wr_uctr_rret_67.;
wr_uctr_rret_67.:
.GLOBAL wr_uctr_fi_66.;
wr_uctr_fi_66.:
      JUMP 0x819524;                         // -> wr_uctr_fi_68.
.GLOBAL wr_uctr_else_63.;
wr_uctr_else_63.:
      R0 = DM(-26, I5);
      R1 = 0x7;
      COMP(R0, R1);
      IF GE JUMP 0x81951e;                   // -> wr_uctr_else_69.
      I12 = 0x81951a;                        // return address - 1: wr_uctr_rret_70. - 1
      JUMP 0x8197a2;                         // -> wr_uctr_rt_c_s6.
.GLOBAL wr_uctr_rret_70.;
wr_uctr_rret_70.:
      JUMP 0x819524;                         // -> wr_uctr_fi_71.
.GLOBAL wr_uctr_else_69.;
wr_uctr_else_69.:
      I12 = 0x819523;                        // return address - 1: wr_uctr_rret_72. - 1
      JUMP 0x8197c0;                         // -> wr_uctr_rt_c_s7.
.GLOBAL wr_uctr_rret_72.;
wr_uctr_rret_72.:
.GLOBAL wr_uctr_fi_71.;
wr_uctr_fi_71.:
.GLOBAL wr_uctr_fi_68.;
wr_uctr_fi_68.:
.GLOBAL wr_uctr_fi_62.;
wr_uctr_fi_62.:
      R0 = DM(2, I5);
      DM(3, I5) = R0;
      R0 = DM(-33, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x8195bb;                   // -> wr_uctr_else_73.
      R0 = DM(-25, I5);
      R1 = 0x4;
      COMP(R0, R1);
      IF GE JUMP 0x819573;                   // -> wr_uctr_else_74.
      R0 = DM(-25, I5);
      R1 = 0x2;
      COMP(R0, R1);
      IF GE JUMP 0x819559;                   // -> wr_uctr_else_75.
      R0 = DM(-25, I5);
      R1 = 0x1;
      COMP(R0, R1);
      IF GE JUMP 0x819550;                   // -> wr_uctr_else_76.
      I12 = 0x81954c;                        // return address - 1: wr_uctr_rret_77. - 1
      JUMP 0x81967e;                         // -> wr_uctr_rt_c_s0.
.GLOBAL wr_uctr_rret_77.;
wr_uctr_rret_77.:
      JUMP 0x819556;                         // -> wr_uctr_fi_78.
.GLOBAL wr_uctr_else_76.;
wr_uctr_else_76.:
      I12 = 0x819555;                        // return address - 1: wr_uctr_rret_79. - 1
      JUMP 0x8196ab;                         // -> wr_uctr_rt_c_s1.
.GLOBAL wr_uctr_rret_79.;
wr_uctr_rret_79.:
.GLOBAL wr_uctr_fi_78.;
wr_uctr_fi_78.:
      JUMP 0x819570;                         // -> wr_uctr_fi_80.
.GLOBAL wr_uctr_else_75.;
wr_uctr_else_75.:
      R0 = DM(-25, I5);
      R1 = 0x3;
      COMP(R0, R1);
      IF GE JUMP 0x81956a;                   // -> wr_uctr_else_81.
      I12 = 0x819566;                        // return address - 1: wr_uctr_rret_82. - 1
      JUMP 0x8196d9;                         // -> wr_uctr_rt_c_s2.
.GLOBAL wr_uctr_rret_82.;
wr_uctr_rret_82.:
      JUMP 0x819570;                         // -> wr_uctr_fi_83.
.GLOBAL wr_uctr_else_81.;
wr_uctr_else_81.:
      I12 = 0x81956f;                        // return address - 1: wr_uctr_rret_84. - 1
      JUMP 0x819711;                         // -> wr_uctr_rt_c_s3.
.GLOBAL wr_uctr_rret_84.;
wr_uctr_rret_84.:
.GLOBAL wr_uctr_fi_83.;
wr_uctr_fi_83.:
.GLOBAL wr_uctr_fi_80.;
wr_uctr_fi_80.:
      JUMP 0x8195ac;                         // -> wr_uctr_fi_85.
.GLOBAL wr_uctr_else_74.;
wr_uctr_else_74.:
      R0 = DM(-25, I5);
      R1 = 0x6;
      COMP(R0, R1);
      IF GE JUMP 0x819595;                   // -> wr_uctr_else_86.
      R0 = DM(-25, I5);
      R1 = 0x5;
      COMP(R0, R1);
      IF GE JUMP 0x81958c;                   // -> wr_uctr_else_87.
      I12 = 0x819588;                        // return address - 1: wr_uctr_rret_88. - 1
      JUMP 0x819738;                         // -> wr_uctr_rt_c_s4.
.GLOBAL wr_uctr_rret_88.;
wr_uctr_rret_88.:
      JUMP 0x819592;                         // -> wr_uctr_fi_89.
.GLOBAL wr_uctr_else_87.;
wr_uctr_else_87.:
      I12 = 0x819591;                        // return address - 1: wr_uctr_rret_90. - 1
      JUMP 0x81975f;                         // -> wr_uctr_rt_c_s5.
.GLOBAL wr_uctr_rret_90.;
wr_uctr_rret_90.:
.GLOBAL wr_uctr_fi_89.;
wr_uctr_fi_89.:
      JUMP 0x8195ac;                         // -> wr_uctr_fi_91.
.GLOBAL wr_uctr_else_86.;
wr_uctr_else_86.:
      R0 = DM(-25, I5);
      R1 = 0x7;
      COMP(R0, R1);
      IF GE JUMP 0x8195a6;                   // -> wr_uctr_else_92.
      I12 = 0x8195a2;                        // return address - 1: wr_uctr_rret_93. - 1
      JUMP 0x8197a2;                         // -> wr_uctr_rt_c_s6.
.GLOBAL wr_uctr_rret_93.;
wr_uctr_rret_93.:
      JUMP 0x8195ac;                         // -> wr_uctr_fi_94.
.GLOBAL wr_uctr_else_92.;
wr_uctr_else_92.:
      I12 = 0x8195ab;                        // return address - 1: wr_uctr_rret_95. - 1
      JUMP 0x8197c0;                         // -> wr_uctr_rt_c_s7.
.GLOBAL wr_uctr_rret_95.;
wr_uctr_rret_95.:
.GLOBAL wr_uctr_fi_94.;
wr_uctr_fi_94.:
.GLOBAL wr_uctr_fi_91.;
wr_uctr_fi_91.:
.GLOBAL wr_uctr_fi_85.;
wr_uctr_fi_85.:
      R0 = DM(2, I5);
      R1 = DM(3, I5);
      F0 = F0 - F1;
      R1 = DM(-33, I5);
      F0 = F1 * F0;
      R1 = DM(3, I5);
      F0 = F1 + F0;
      DM(3, I5) = R0;
.GLOBAL wr_uctr_else_73.;
wr_uctr_else_73.:
      R0 = DM(-49, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x8195d3;                   // -> wr_uctr_else_96.
      R0 = DM(3, I5);
      R1 = DM(-48, I5);
      F0 = F0 * F1;
      R1 = 0x3e800000;                  // 0.25
      F0 = F0 * F1;
      I12 = 0x8195d0;                        // return address - 1: wr_uctr_ret_97. - 1
      JUMP 0x81988d;                         // -> wr_uctr_sub_o_sint.
.GLOBAL wr_uctr_ret_97.;
wr_uctr_ret_97.:
      DM(3, I5) = R0;
.GLOBAL wr_uctr_else_96.;
wr_uctr_else_96.:
      R0 = DM(-10, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x819612;                   // -> wr_uctr_else_98.
      R0 = DM(3, I5);
      R1 = DM(7, I2);
      F0 = F0 - F1;
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      R1 = 0x35800000;                  // 9.5367431640625e-07
      COMP(F0, F1);
      IF GE JUMP 0x8195f4;                   // -> wr_uctr_else_99.
      R0 = DM(13, I2);
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 + F1;
      DM(13, I2) = R0;
      JUMP 0x8195f7;                         // -> wr_uctr_fi_100.
.GLOBAL wr_uctr_else_99.;
wr_uctr_else_99.:
      R0 = R0 - R0;                     // 0.0
      DM(13, I2) = R0;
.GLOBAL wr_uctr_fi_100.;
wr_uctr_fi_100.:
      R0 = DM(13, I2);
      R1 = 0x44000000;                  // 512.0
      COMP(F0, F1);
      IF LT JUMP 0x819612;                   // -> wr_uctr_else_101.
      R0 = DM(14, I2);
      R1 = 0x3f000000;                  // 0.5
      COMP(F0, F1);
      IF GE JUMP 0x819612;                   // -> wr_uctr_else_102.
      R0 = 0x3f800000;                  // 1.0
      DM(14, I2) = R0;
      R0 = DM(3, I5);
      DM(12, I2) = R0;
.GLOBAL wr_uctr_else_102.;
wr_uctr_else_102.:
.GLOBAL wr_uctr_else_101.;
wr_uctr_else_101.:
.GLOBAL wr_uctr_else_98.;
wr_uctr_else_98.:
      R0 = DM(3, I5);
      DM(7, I2) = R0;
      R0 = DM(-45, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81962b;                   // -> wr_uctr_else_103.
      R0 = DM(3, I5);
      R1 = DM(12, I2);
      F0 = F0 - F1;
      R1 = DM(-64, I5);
      F0 = F1 * F0;
      R1 = DM(12, I2);
      F0 = F1 + F0;
      DM(12, I2) = R0;
.GLOBAL wr_uctr_else_103.;
wr_uctr_else_103.:
      R0 = DM(9, I2);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x81963d;                   // -> wr_uctr_else_104.
      R0 = DM(9, I2);
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 - F1;
      DM(9, I2) = R0;
      JUMP 0x819645;                         // -> wr_uctr_fi_105.
.GLOBAL wr_uctr_else_104.;
wr_uctr_else_104.:
      R0 = DM(3, I5);
      DM(8, I2) = R0;
      R0 = DM(-46, I5);
      DM(9, I2) = R0;
.GLOBAL wr_uctr_fi_105.;
wr_uctr_fi_105.:
      R0 = DM(8, I2);
      R1 = DM(10, I2);
      F0 = F0 - F1;
      R1 = 0x3f7eb852;                  // 0.9950000047683716
      R2 = DM(11, I2);
      F1 = F1 * F2;
      F0 = F0 + F1;
      DM(1, I5) = R0;
      R0 = DM(8, I2);
      DM(10, I2) = R0;
      R0 = DM(1, I5);
      DM(11, I2) = R0;
      R0 = DM(1, I5);
      R1 = DM(-34, I5);
      F0 = F0 * F1;
      DM(-1, I5) = R0;
      R12 = DM(-29, I5);
      I4 = R12;
      R0 = DM(-1, I5);
      DM(0, I4) = R0;
      R13 = DM(-29, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(-29, I5) = R13;
      R0 = DM(-62, I5);
      R0 = R0 - 1;
      DM(-62, I5) = R0;
      IF NE JUMP 0x8193e7;                   // -> wr_uctr_loop_42.
      I12 = DM(20, I5);
      JUMP (M14, I12);
.GLOBAL wr_uctr_rt_c_s0.;
wr_uctr_rt_c_s0.:
      DM(21, I5) = I12;                 // the return address, in its own word
      R0 = DM(-8, I5);
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      I12 = 0x81968b;                        // return address - 1: wr_uctr_ret_106. - 1
      JUMP 0x81988d;                         // -> wr_uctr_sub_o_sint.
.GLOBAL wr_uctr_ret_106.;
wr_uctr_ret_106.:
      R1 = DM(-3, I5);
      R2 = 0x3f000000;                  // 0.5
      F1 = F1 * F2;
      R2 = 0x3e800000;                  // 0.25
      F1 = F1 + F2;
      F2 = PASS F0;
      F0 = PASS F1;
      I12 = 0x81969f;                        // return address - 1: wr_uctr_ret_107. - 1
      JUMP 0x81988d;                         // -> wr_uctr_sub_o_sint.
.GLOBAL wr_uctr_ret_107.;
wr_uctr_ret_107.:
      F1 = PASS F0;
      F0 = PASS F2;
      F0 = F0 * F1;
      DM(2, I5) = R0;
      I12 = DM(21, I5);
      JUMP (M14, I12);
.GLOBAL wr_uctr_rt_c_s1.;
wr_uctr_rt_c_s1.:
      DM(22, I5) = I12;                 // the return address, in its own word
      R0 = DM(-8, I5);
      R1 = DM(-3, I5);
      F0 = F0 + F1;
      R1 = 0x3f400000;                  // 0.75
      F0 = F0 * F1;
      R1 = 0x3e800000;                  // 0.25
      F0 = F0 + F1;
      I12 = 0x8196bf;                        // return address - 1: wr_uctr_ret_108. - 1
      JUMP 0x8198e2;                         // -> wr_uctr_sub_frac.
.GLOBAL wr_uctr_ret_108.;
wr_uctr_ret_108.:
      DM(-20, I5) = R0;
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 - F1;
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      R1 = 0x40800000;                  // 4.0
      F0 = F1 * F0;
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 - F1;
      DM(2, I5) = R0;
      I12 = DM(22, I5);
      JUMP (M14, I12);
.GLOBAL wr_uctr_rt_c_s2.;
wr_uctr_rt_c_s2.:
      DM(23, I5) = I12;                 // the return address, in its own word
      R0 = DM(-8, I5);
      R1 = DM(-8, I5);
      F0 = F0 * F1;
      DM(-6, I5) = R0;
      R0 = 0x40800000;                  // 4.0
      R1 = DM(-6, I5);
      F0 = F0 * F1;
      R1 = 0x40400000;                  // 3.0
      F0 = F0 - F1;
      R1 = DM(-8, I5);
      F0 = F1 * F0;
      DM(-18, I5) = R0;
      R0 = DM(-3, I5);
      R1 = DM(-3, I5);
      F0 = F0 * F1;
      R1 = 0x40000000;                  // 2.0
      F0 = F1 * F0;
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 - F1;
      DM(-19, I5) = R0;
      R0 = DM(-18, I5);
      R1 = DM(-19, I5);
      F0 = F0 * F1;
      R1 = 0x3f4ccccd;                  // 0.800000011920929
      F0 = F0 * F1;
      DM(2, I5) = R0;
      I12 = DM(23, I5);
      JUMP (M14, I12);
.GLOBAL wr_uctr_rt_c_s3.;
wr_uctr_rt_c_s3.:
      DM(24, I5) = I12;                 // the return address, in its own word
      R0 = DM(-3, I5);
      R1 = 0x3fc00000;                  // 1.5
      F0 = F0 * F1;
      I12 = 0x81971e;                        // return address - 1: wr_uctr_ret_109. - 1
      JUMP 0x81988d;                         // -> wr_uctr_sub_o_sint.
.GLOBAL wr_uctr_ret_109.;
wr_uctr_ret_109.:
      R1 = 0x3eb33333;                  // 0.3499999940395355
      F0 = F1 * F0;
      R1 = DM(-8, I5);
      R2 = 0x3f000000;                  // 0.5
      F1 = F1 * F2;
      F0 = F1 + F0;
      I12 = 0x819731;                        // return address - 1: wr_uctr_ret_110. - 1
      JUMP 0x81988d;                         // -> wr_uctr_sub_o_sint.
.GLOBAL wr_uctr_ret_110.;
wr_uctr_ret_110.:
      DM(2, I5) = R0;
      I12 = DM(24, I5);
      JUMP (M14, I12);
.GLOBAL wr_uctr_rt_c_s4.;
wr_uctr_rt_c_s4.:
      DM(25, I5) = I12;                 // the return address, in its own word
      R0 = DM(-8, I5);
      R1 = 0x3eb33333;                  // 0.3499999940395355
      F0 = F0 + F1;
      DM(-5, I5) = R0;
      R1 = DM(-5, I5);
      F0 = F0 * F1;
      R1 = DM(-3, I5);
      R2 = DM(-3, I5);
      F1 = F1 * F2;
      R2 = 0x3f19999a;                  // 0.6000000238418579
      F1 = F1 * F2;
      F0 = F0 + F1;
      R1 = 0x3fc00000;                  // 1.5
      F0 = F0 * F1;
      I12 = 0x819758;                        // return address - 1: wr_uctr_ret_111. - 1
      JUMP 0x81988d;                         // -> wr_uctr_sub_o_sint.
.GLOBAL wr_uctr_ret_111.;
wr_uctr_ret_111.:
      DM(2, I5) = R0;
      I12 = DM(25, I5);
      JUMP (M14, I12);
.GLOBAL wr_uctr_rt_c_s5.;
wr_uctr_rt_c_s5.:
      DM(26, I5) = I12;                 // the return address, in its own word
      R0 = DM(-8, I5);
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      I12 = 0x81976c;                        // return address - 1: wr_uctr_ret_112. - 1
      JUMP 0x81988d;                         // -> wr_uctr_sub_o_sint.
.GLOBAL wr_uctr_ret_112.;
wr_uctr_ret_112.:
      R1 = 0x40800000;                  // 4.0
      F0 = F0 * F1;
      R1 = DM(-3, I5);
      R2 = 0x3e800000;                  // 0.25
      F1 = F1 * F2;
      F1 = F1 + F2;
      F2 = PASS F0;
      F0 = PASS F1;
      I12 = 0x819781;                        // return address - 1: wr_uctr_ret_113. - 1
      JUMP 0x81988d;                         // -> wr_uctr_sub_o_sint.
.GLOBAL wr_uctr_ret_113.;
wr_uctr_ret_113.:
      F1 = PASS F0;
      F0 = PASS F2;
      F0 = F0 * F1;
      DM(-55, I5) = R0;
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      I12 = 0x819797;                        // return address - 1: wr_uctr_ret_114. - 1
      JUMP 0x8198f9;                         // -> wr_uctr_sub_recip.
.GLOBAL wr_uctr_ret_114.;
wr_uctr_ret_114.:
      R1 = DM(-55, I5);
      F0 = F1 * F0;
      DM(2, I5) = R0;
      I12 = DM(26, I5);
      JUMP (M14, I12);
.GLOBAL wr_uctr_rt_c_s6.;
wr_uctr_rt_c_s6.:
      DM(27, I5) = I12;                 // the return address, in its own word
      R0 = DM(-8, I5);
      R1 = DM(-3, I5);
      F0 = F0 * F1;
      R1 = 0x40000000;                  // 2.0
      F0 = F0 * F1;
      R1 = DM(-8, I5);
      R2 = 0x3f400000;                  // 0.75
      F1 = F1 * F2;
      F0 = F0 + F1;
      I12 = 0x8197b9;                        // return address - 1: wr_uctr_ret_115. - 1
      JUMP 0x81988d;                         // -> wr_uctr_sub_o_sint.
.GLOBAL wr_uctr_ret_115.;
wr_uctr_ret_115.:
      DM(2, I5) = R0;
      I12 = DM(27, I5);
      JUMP (M14, I12);
.GLOBAL wr_uctr_rt_c_s7.;
wr_uctr_rt_c_s7.:
      DM(28, I5) = I12;                 // the return address, in its own word
      R0 = DM(-8, I5);
      R1 = 0x40800000;                  // 4.0
      F0 = F0 * F1;
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 + F1;
      DM(-16, I5) = R0;
      I12 = 0x8197d3;                        // return address - 1: wr_uctr_ret_116. - 1
      JUMP 0x8198e2;                         // -> wr_uctr_sub_frac.
.GLOBAL wr_uctr_ret_116.;
wr_uctr_ret_116.:
      R1 = DM(-16, I5);
      F0 = F1 - F0;
      R1 = 0x3e800000;                  // 0.25
      F0 = F0 * F1;
      DM(-4, I5) = R0;
      R0 = DM(-3, I5);
      R1 = 0x40400000;                  // 3.0
      F0 = F0 * F1;
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 + F1;
      DM(-15, I5) = R0;
      I12 = 0x8197ef;                        // return address - 1: wr_uctr_ret_117. - 1
      JUMP 0x8198e2;                         // -> wr_uctr_sub_frac.
.GLOBAL wr_uctr_ret_117.;
wr_uctr_ret_117.:
      R1 = DM(-15, I5);
      F0 = F1 - F0;
      R1 = 0x3eaaaaab;                  // 0.3333333432674408
      F0 = F0 * F1;
      DM(0, I5) = R0;
      R0 = DM(-4, I5);
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      I12 = 0x819805;                        // return address - 1: wr_uctr_ret_118. - 1
      JUMP 0x81988d;                         // -> wr_uctr_sub_o_sint.
.GLOBAL wr_uctr_ret_118.;
wr_uctr_ret_118.:
      R1 = DM(0, I5);
      R2 = 0x3f000000;                  // 0.5
      F1 = F1 * F2;
      R2 = 0x3e800000;                  // 0.25
      F1 = F1 + F2;
      F2 = PASS F0;
      F0 = PASS F1;
      I12 = 0x819819;                        // return address - 1: wr_uctr_ret_119. - 1
      JUMP 0x81988d;                         // -> wr_uctr_sub_o_sint.
.GLOBAL wr_uctr_ret_119.;
wr_uctr_ret_119.:
      F1 = PASS F0;
      F0 = PASS F2;
      F0 = F0 * F1;
      DM(2, I5) = R0;
      I12 = DM(28, I5);
      JUMP (M14, I12);
.GLOBAL wr_uctr_sub_half.;
wr_uctr_sub_half.:
      R12 = 0x2;
      R1 = R0 AND R12;
      R12 = -0x4;
      R0 = R0 AND R12;
      I1 = R0;
      R0 = DM(0, I1);
      R1 = PASS R1;
      IF EQ JUMP 0x819837;                   // -> wr_uctr_else_120.
      R0 = LSHIFT R0 BY -16;
.GLOBAL wr_uctr_else_120.;
wr_uctr_else_120.:
      R12 = 0xffff;
      R0 = R0 AND R12;
      JUMP (M14, I12);
.GLOBAL wr_uctr_sub_o_exp2.;
wr_uctr_sub_o_exp2.:
      F15 = PASS F0;
      R12 = -0x3d040000;                // -126.0
      COMP(F15, F12);
      IF GE JUMP 0x81984a;                   // -> wr_uctr_else_121.
      R15 = R15 - R15;                  // 0.0
      JUMP 0x819889;                         // -> wr_uctr_fi_122.
.GLOBAL wr_uctr_else_121.;
wr_uctr_else_121.:
      R12 = 0x42fe0000;                 // 127.0
      F15 = MIN(F15, F12);
      R13 = TRUNC F15;
      R12 = R12 - R12;                  // 0
      F14 = FLOAT R13 BY R12;
      COMP(F15, F14);
      IF GE JUMP 0x81985f;                   // -> wr_uctr_else_123.
      R12 = 0x3f800000;                 // 1.0
      F14 = F14 - F12;
      R12 = 0x1;
      R13 = R13 - R12;
.GLOBAL wr_uctr_else_123.;
wr_uctr_else_123.:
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
.GLOBAL wr_uctr_fi_122.;
wr_uctr_fi_122.:
      F0 = PASS F15;
      JUMP (M14, I12);
.GLOBAL wr_uctr_sub_o_sint.;
wr_uctr_sub_o_sint.:
      F15 = PASS F0;
      R12 = 0x3f000000;                 // 0.5
      F14 = F15 + F12;
      R12 = TRUNC F14;
      R13 = R13 - R13;                  // 0
      F13 = FLOAT R12 BY R13;
      COMP(F14, F13);
      IF GE JUMP 0x8198a1;                   // -> wr_uctr_else_124.
      R12 = 0x3f800000;                 // 1.0
      F13 = F13 - F12;
.GLOBAL wr_uctr_else_124.;
wr_uctr_else_124.:
      F15 = F15 - F13;
      R12 = 0x3e800000;                 // 0.25
      COMP(F15, F12);
      IF LE JUMP 0x8198b1;                   // -> wr_uctr_else_125.
      R12 = 0x3f000000;                 // 0.5
      F15 = F12 - F15;
      JUMP 0x8198bd;                         // -> wr_uctr_fi_126.
.GLOBAL wr_uctr_else_125.;
wr_uctr_else_125.:
      R12 = -0x41800000;                // -0.25
      COMP(F15, F12);
      IF GE JUMP 0x8198bd;                   // -> wr_uctr_else_127.
      R12 = -0x41000000;                // -0.5
      F15 = F12 - F15;
.GLOBAL wr_uctr_else_127.;
wr_uctr_else_127.:
.GLOBAL wr_uctr_fi_126.;
wr_uctr_fi_126.:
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
.GLOBAL wr_uctr_sub_frac.;
wr_uctr_sub_frac.:
      F15 = PASS F0;
      R13 = TRUNC F15;
      R12 = R12 - R12;                  // 0
      F14 = FLOAT R13 BY R12;
      COMP(F15, F14);
      IF GE JUMP 0x8198f4;                   // -> wr_uctr_else_128.
      R12 = 0x3f800000;                 // 1.0
      F14 = F14 - F12;
      R12 = 0x1;
      R13 = R13 - R12;
.GLOBAL wr_uctr_else_128.;
wr_uctr_else_128.:
      F15 = F15 - F14;
      F0 = PASS F15;
      JUMP (M14, I12);
.GLOBAL wr_uctr_sub_recip.;
wr_uctr_sub_recip.:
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
