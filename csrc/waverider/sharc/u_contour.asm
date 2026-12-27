// u_contour.asm -- RIFT's CONTOUR (machine type 41) as a genie unit. RIFT by De-Pattern (DN2-Rift),
// AGPL-3.0 (src/dnfw/rift/NOTICE.md). GENERATED from dnfw.rift.genie (unit); do not edit.

.SECTION/PM seg_pmco;

.GLOBAL wr_rift_u_contour.;
wr_rift_u_contour.:
      I1 = -0x6effff80;
      R1 = DM(0x26fc0c);
      R1 = PASS R1;
      IF EQ JUMP 0x81b01c;                   // -> wr_uctr_else_1.
.GLOBAL b_1.;
b_1.:
      R15 = DM(0x26fc04);
      R13 = LSHIFT R15 BY 6;
      R15 = -0x70000000;
      R11 = 0x0;
      R15 = R15 + R13;
      I0 = R15;
      DM(15, I0) = R11;
      DM(3, I0) = R11;
.GLOBAL wr_uctr_else_1.;
wr_uctr_else_1.:
      R9 = DM(0x26fc04);
      R15 = 0x1;
      R14 = LSHIFT R9 BY 6;
      R8 = R9 + R9, DM(-8, I1) = R15;
      R12 = -0x70000000;
      R10 = 0x25c48e;
      R11 = DM(0x25c4ac);
      R15 = R12 + R14, R12 = DM(-8, I1);
      R14 = LSHIFT R11 BY -16;
      R12 = LSHIFT R12 BY R9, DM(-25, I1) = R15;
      R12 = R12 AND R14;
      I3 = R15;
      R0 = R10 + R8, DM(-24, I1) = R12;
      R13 = 0x2;
      DM(3, I1) = R13;
      I12 = 0x81b048;                        // return address - 1: wr_uctr_ret_2. - 1
      JUMP 0x81b88e;                         // -> wr_uctr_sub_half.
.GLOBAL wr_uctr_ret_2.;
wr_uctr_ret_2.:
      R13 = -0x8;
      F8 = FLOAT R0 BY R13, R0 = DM(3, I3);
      R1 = 0x43545221;
      COMP(R0, R1);
      IF EQ JUMP 0x81b064;                   // -> wr_uctr_else_3.
.GLOBAL b_2.;
b_2.:
      R11 = DM(-25, I1);
      R5 = 0x0;
      I0 = R11;
      R10 = 0xf;
.GLOBAL wr_uctr_loop_4.;
wr_uctr_loop_4.:
      DM(I0, M6) = R5;
      R10 = R10 - 1;
      IF NE JUMP 0x81b05d;                   // -> wr_uctr_loop_4.
.GLOBAL b_3.;
b_3.:
      DM(3, I3) = R1;
.GLOBAL wr_uctr_else_3.;
wr_uctr_else_3.:
      R14 = LSHIFT R9 BY 2;
      R11 = 0x26fcd0;
      R14 = R14 + R11;
      I0 = R14;
      R13 = DM(0, I0);
      R13 = PASS R13;
      IF EQ JUMP 0x81b079;                   // -> wr_uctr_else_5.
.GLOBAL b_4.;
b_4.:
      R10 = 0x0;
      DM(0, I0) = R10;
      DM(0, I3) = R10;
.GLOBAL wr_uctr_else_5.;
wr_uctr_else_5.:
      R13 = DM(-24, I1);
      R13 = PASS R13;
      IF EQ JUMP 0x81b180;                   // -> wr_uctr_else_6.
.GLOBAL b_5.;
b_5.:
      R15 = 0x0;
      DM(15, I3) = R15;
.GLOBAL wr_uctr_fi_7.;
wr_uctr_fi_7.:
      R12 = DM(0, I3);
      R10 = DM(-24, I1);
      R14 = 0x4;
      R15 = R10 OR R12, DM(-5, I1) = R14;
      IF EQ JUMP 0x81b0ec;                   // -> wr_uctr_else_19.
.GLOBAL b_14.;
b_14.:
      R10 = LSHIFT R9 BY 7;
      R0 = LSHIFT R9 BY 4;
      R12 = LSHIFT R9 BY 1;
      R10 = R10 + R0;
      R10 = R10 + R12;
      R3 = -0x6efffef0;
      DM(-25, I1) = R10;
      R11 = 0x0;
      R7 = -0x6e000000;
      R14 = 0x10;
.GLOBAL wr_uctr_vloop_20.;
wr_uctr_vloop_20.:
      I2 = R7;
      R12 = DM(0, I2);
      R15 = DM(-25, I1);
      R12 = R15 + R12, R10 = DM(3, I1);
      R15 = 0x25c48c;
      R12 = R12 + R15;
      R15 = -0x4;
      R15 = R15 AND R12;
      I0 = R15;
      R12 = R12 AND R10, R13 = DM(0, I0);
      R0 = LSHIFT R13 BY -16;
      R12 = PASS R12;
      IF NE R13 = PASS R0;
      R10 = 0xffff;
      R13 = R13 AND R10, R10 = DM(1, I2);
      R13 = LSHIFT R13 BY -8;
      R4 = MIN(R13, R10), R5 = DM(3, I2);
      R5 = PASS R5;
      IF EQ JUMP 0x81b0db;                   // -> wr_uctr_else_22.
.GLOBAL b_15.;
b_15.:
      R6 = 0x3f008312;
      F0 = FLOAT R4 BY R11;
      F0 = F0 * F5;
      F0 = F0 + F6;
      R4 = TRUNC F0;
.GLOBAL wr_uctr_else_22.;
wr_uctr_else_22.:
      F4 = FLOAT R4 BY R11, R12 = DM(-5, I1);
      I2 = R3;
      R13 = 0x10;
      R3 = R12 + R3, R1 = DM(-8, I1);
      R7 = R13 + R7, DM(0, I2) = R4;
      R14 = R14 - R1;
      IF NE JUMP 0x81b0a6;                   // -> wr_uctr_vloop_20.
.GLOBAL wr_uctr_else_19.;
wr_uctr_else_19.:
      R14 = DM(-24, I1);
      R14 = PASS R14;
      IF EQ JUMP 0x81b119;                   // -> wr_uctr_else_23.
.GLOBAL b_16.;
b_16.:
      R10 = 0x26fc90;
      R14 = DM(-8, I1);
      R15 = 0x0;
      R13 = 0x0;
      DM(7, I3) = R13;
      DM(4, I3) = R13;
      R12 = LSHIFT R9 BY 2;
      R12 = R10 + R12, DM(0, I3) = R14;
      DM(11, I3) = R13;
      I0 = R12;
      DM(10, I3) = R13;
      DM(8, I3) = R13;
      DM(5, I3) = R13;
      DM(13, I3) = R13;
      DM(0, I0) = R15;
      DM(14, I3) = R13;
      DM(9, I3) = R13;
      DM(12, I3) = R13;
.GLOBAL wr_uctr_else_23.;
wr_uctr_else_23.:
      R12 = DM(0, I3);
      R15 = 0x40000000;
      R12 = PASS R12, DM(-10, I1) = R15;
      IF NE JUMP 0x81b217;                   // -> wr_uctr_rt_c_render_i0.
.GLOBAL b_17.;
b_17.:
      R11 = LSHIFT R9 BY 2;
      R3 = 0x254a60;
      R5 = 0x0;
      R10 = 0x10;
      R11 = R11 + R3;
      I0 = R11;
      R13 = DM(0, I0);
      I2 = R13;
      LCNTR = R10, DO wr_uctr_loop_25_e1. UNTIL LCE;
.GLOBAL wr_uctr_loop_25.;
wr_uctr_loop_25.:
      DM(I2, M6) = R5;
.GLOBAL wr_uctr_loop_25_e1.;
wr_uctr_loop_25_e1.:
      DM(I2, M6) = R5;
.GLOBAL wr_uctr_fi_26.;
wr_uctr_fi_26.:
      R9 = DM(0, I3);
      R9 = PASS R9;
      IF EQ JUMP 0x81b179;                   // -> wr_uctr_else_28.
.GLOBAL b_19.;
b_19.:
      R15 = DM(15, I3);
      R15 = PASS R15;
      IF EQ JUMP 0x81b179;                   // -> wr_uctr_else_28.
.GLOBAL b_20.;
b_20.:
      R15 = DM(0, I0);
      I0 = R15;
      R10 = 0x10;
      R13 = 0x0;
      R7 = PASS R13;
      LCNTR = R10, DO wr_uctr_loop_30_e2. UNTIL LCE;
.GLOBAL wr_uctr_loop_30.;
wr_uctr_loop_30.:
      R15 = DM(I0, M6);
      F12 = F13 - F15, R14 = DM(I0, M6);
      F9 = F13 - F14;
      F8 = MAX(F7, F15);
      F8 = MAX(F8, F12);
      F11 = MAX(F8, F14);
.GLOBAL wr_uctr_loop_30_e2.;
wr_uctr_loop_30_e2.:
      F7 = MAX(F11, F9);
.GLOBAL b_21.;
b_21.:
      R10 = 0x3b800000;
      COMP(F7, F10);
      IF LT JUMP 0x81b179;                   // -> wr_uctr_else_28.
.GLOBAL b_22.;
b_22.:
      R11 = DM(15, I3);
      R4 = DM(-10, I1);
      R11 = R11 OR R4;
      DM(15, I3) = R11;
.GLOBAL wr_uctr_else_28.;
wr_uctr_else_28.:
      R4 = DM(0x26fc08);
      I12 = R4;
      JUMP (M14, I12);
.GLOBAL wr_uctr_else_6.;
wr_uctr_else_6.:
      R11 = DM(0, I3);
      R11 = PASS R11;
      IF EQ JUMP 0x81b083;                   // -> wr_uctr_fi_7.
.GLOBAL b_6.;
b_6.:
      R1 = DM(15, I3);
      R1 = PASS R1;
      IF EQ JUMP 0x81b205;                   // -> wr_uctr_else_9.
.GLOBAL b_7.;
b_7.:
      R15 = LSHIFT R9 BY 2;
      R14 = 0x254a60;
      R15 = R15 + R14;
      I2 = R15;
      R1 = DM(0, I2);
      R13 = 0x0;
      I0 = R1;
      R10 = 0x10;
      R7 = PASS R13;
      LCNTR = R10, DO wr_uctr_loop_10_e3. UNTIL LCE;
.GLOBAL wr_uctr_loop_10.;
wr_uctr_loop_10.:
      R15 = DM(I0, M6);
      F11 = MAX(F7, F15), R12 = DM(I0, M6);
      F14 = F13 - F15;
      F11 = MAX(F11, F14);
      F11 = MAX(F11, F12);
      F15 = F13 - F12;
.GLOBAL wr_uctr_loop_10_e3.;
wr_uctr_loop_10_e3.:
      F7 = MAX(F11, F15);
.GLOBAL b_8.;
b_8.:
      R11 = DM(15, I3);
      R13 = 0x3fffffff;
      R0 = R11 AND R13;
      R6 = LSHIFT R11 BY -30;
      R12 = 0x37800000;
      COMP(F7, F12);
      IF GE JUMP 0x81b200;                   // -> wr_uctr_else_11.
.GLOBAL b_9.;
b_9.:
      R11 = LSHIFT R9 BY 5;
      R15 = LSHIFT R9 BY 2;
      R11 = R11 + R15;
      R13 = LSHIFT R15 BY 1;
      R13 = R13 + R11;
      R10 = 0x2547c8;
      R13 = R13 + R10;
      I0 = R13;
      R10 = DM(0, I0);
      F7 = F10 + F12;
      R13 = 0x0;
      COMP(F7, F13);
      IF GT JUMP 0x81b1f9;                   // -> wr_uctr_else_12.
.GLOBAL b_10.;
b_10.:
      R15 = DM(-8, I1);
      R0 = R15 + R0;
      R6 = PASS R6;
      IF NE R0 = PASS R15;
.GLOBAL wr_uctr_fi_15.;
wr_uctr_fi_15.:
      R14 = 0x800;
      COMP(R0, R14), DM(15, I3) = R0;
      IF LE JUMP 0x81b083;                   // -> wr_uctr_fi_7.
.GLOBAL b_12.;
b_12.:
      R12 = 0x0;
      DM(0, I3) = R12;
      JUMP 0x81b083;                         // -> wr_uctr_fi_7.
.GLOBAL wr_uctr_else_12.;
wr_uctr_else_12.:
      R15 = 0x20;
      R0 = R15 + R0;
      JUMP 0x81b1ea;                         // -> wr_uctr_fi_15.
.GLOBAL wr_uctr_else_11.;
wr_uctr_else_11.:
      R0 = DM(-8, I1);
      JUMP 0x81b1ea;                         // -> wr_uctr_fi_15.
.GLOBAL wr_uctr_else_9.;
wr_uctr_else_9.:
      R10 = DM(-8, I1);
      R15 = DM(0x25c4b0);
      R1 = LSHIFT R10 BY R9;
      R1 = R1 AND R15;
      IF EQ JUMP 0x81b083;                   // -> wr_uctr_fi_7.
.GLOBAL b_13.;
b_13.:
      R12 = DM(-8, I1);
      DM(15, I3) = R12;
      JUMP 0x81b083;                         // -> wr_uctr_fi_7.
.GLOBAL wr_uctr_rt_c_render_i0.;
wr_uctr_rt_c_render_i0.:
      R10 = DM(36, I1);
      R14 = 0x42800000;
      F10 = F10 - F14;
      R1 = 0x3ec00000;
      F1 = F1 * F10;
      F1 = F1 + F8;
      R14 = 0x428a0000;
      F1 = F1 - F14;
      R13 = 0x3daaaaab;
      R14 = 0x3f800000;
      F15 = F1 * F13, DM(-16, I1) = R14;
      R12 = -0x3d040000;
      COMP(F15, F12);
      IF GE JUMP 0x81b621;                   // -> wr_uctr_else_121_i0.
.GLOBAL b_56_i0.;
b_56_i0.:
      R15 = 0x0;
.GLOBAL wr_uctr_fi_122_i0.;
wr_uctr_fi_122_i0.:
      R14 = 0x3e800000;
      DM(-15, I1) = R14;
      R1 = 0x3c088889;
      R10 = -0x41000000;
      R11 = -0x41800000;
      R14 = -0x41d55555;
      R13 = -0x46aff2ff;
      R12 = -0x4d28cdd5;
      DM(-14, I1) = R1;
      R1 = 0x40c90fdb;
      DM(-23, I1) = R10;
      R10 = 0x3f000000;
      DM(-25, I1) = R10;
      R10 = 0x3638ef1d;
      DM(-24, I1) = R11;
      R11 = 0x43dc0000;
      F14 = F11 * F15, DM(-18, I1) = R14;
      R11 = 0x37aec33e;
      F14 = F14 * F11, DM(-19, I1) = R13;
      R13 = DM(37, I1);
      DM(18, I1) = R14;
      DM(-21, I1) = R12;
      R13 = TRUNC F13, DM(-22, I1) = R1;
      R12 = LSHIFT R13 BY -3;
      R1 = 0xf;
      R12 = MIN(R12, R1), DM(-20, I1) = R10;
      R12 = LSHIFT R12 BY 2;
      R15 = -0x6dffff00;
      R15 = R15 + R12, R1 = DM(18, I1);
      I2 = R15;
      R13 = DM(0, I2);
      R10 = DM(40, I1);
      DM(-13, I1) = R13;
      R12 = DM(38, I1);
      R11 = DM(39, I1);
      R13 = 0x42800000;
      F14 = F10 - F13, R15 = DM(-13, I1);
      R10 = 0x3c010204;
      R13 = 0x3c800000;
      F15 = F15 * F1;
      F1 = F12 * F10, DM(28, I1) = R15;
      R12 = DM(41, I1);
      R15 = 0x42800000;
      F12 = F12 - F15;
      F10 = F10 * F11;
      F14 = F14 * F13;
      DM(33, I1) = R1;
      R13 = 0x3c800000;
      F12 = F12 * F13, DM(22, I1) = R14;
      DM(34, I1) = R10;
      R1 = DM(42, I1);
      R14 = 0x3c010204;
      F1 = F1 * F14, R13 = DM(-25, I1);
      F11 = F1 * F13, R15 = DM(-15, I1);
      F0 = F11 + F15, DM(23, I1) = R12;
      DM(52, I1) = R1;
      I12 = 0x81b2c9;                        // return address - 1: wr_uctr_ret_33_i0. - 1
      JUMP 0x81b8a6;                         // -> wr_uctr_sub_o_sint.
.GLOBAL wr_uctr_ret_33_i0.;
wr_uctr_ret_33_i0.:
      R1 = DM(52, I1);
      R10 = DM(-25, I1);
      F0 = F1 * F10, DM(13, I1) = R0;
      I12 = 0x81b2d6;                        // return address - 1: wr_uctr_ret_34_i0. - 1
      JUMP 0x81b8a6;                         // -> wr_uctr_sub_o_sint.
.GLOBAL wr_uctr_ret_34_i0.;
wr_uctr_ret_34_i0.:
      R6 = 0x40400000;
      DM(-7, I1) = R6;
      R5 = DM(44, I1);
      R2 = DM(43, I1);
      R6 = 0x3f19999a;
      R3 = 0x3d800000;
      F5 = F5 * F3, DM(6, I1) = R6;
      R4 = 0x7;
      R10 = 0x3f4ccccd;
      R13 = TRUNC F5, DM(7, I1) = R4;
      DM(5, I1) = R10;
      R3 = 0x3fc00000;
      R7 = 0x3c010204;
      F7 = F2 * F7, DM(-6, I1) = R3;
      F7 = F7 * F7, R3 = DM(6, I1);
      R4 = DM(46, I1);
      F3 = F7 * F3, R2 = DM(7, I1);
      R12 = R13 + 1;
      R1 = 0x3c010204;
      R7 = DM(45, I1);
      F4 = F4 * F1, R11 = DM(5, I1);
      R2 = R12 AND R2, DM(24, I1) = R3;
      F1 = F7 * F1, DM(30, I1) = R13;
      DM(32, I1) = R0;
      R7 = DM(47, I1);
      F11 = F4 * F11, R3 = DM(-7, I1);
      R15 = 0x3c010204;
      F6 = F7 * F15, R8 = DM(-16, I1);
      F6 = F6 * F3, R7 = DM(-6, I1);
      R5 = DM(48, I1);
      DM(20, I1) = R6;
      R15 = DM(20, I1);
      R3 = 0x3c010204;
      F3 = F3 * F5, F15 = F8 + F15, DM(31, I1) = R2;
      F3 = F3 * F7, DM(15, I1) = R1;
      DM(35, I1) = R11;
      R0 = DM(49, I1);
      DM(26, I1) = R15;
      R12 = 0x40d00000;
      COMP(F0, F12), DM(25, I1) = R3;
      DM(-17, I1) = R0;
      IF LE JUMP 0x81b351;                   // -> wr_uctr_else_35_i0.
.GLOBAL b_23_i0.;
b_23_i0.:
      R3 = 0x3ef33333;
      R15 = 0x40e00000;
      F0 = F0 - F15;
      F3 = F3 * F0;
      R2 = 0x40e00000;
      F3 = F3 + F2;
      DM(-17, I1) = R3;
.GLOBAL wr_uctr_else_35_i0.;
wr_uctr_else_35_i0.:
      R15 = DM(50, I1);
      R13 = LSHIFT R9 BY 2;
      R10 = TRUNC F15, R1 = DM(-17, I1);
      R2 = DM(51, I1);
      R11 = 0x254a60;
      R11 = R11 + R13, R5 = DM(-15, I1);
      R4 = 0x3c010204;
      R6 = 0x3c010204;
      F3 = F1 * F4, R4 = DM(5, I1);
      F2 = F2 * F6, R7 = DM(18, I1);
      R10 = LSHIFT R10 BY -3;
      I0 = R11;
      R14 = 0x0;
      R1 = 0x3e000000;
      F5 = F3 * F5, F8 = FLOAT R10 BY R14, R14 = DM(18, I1);
      F4 = F2 * F4, R13 = DM(0, I0);
      F7 = F7 * F1, DM(17, I1) = R5;
      R15 = 0x0;
      R10 = 0x3ba8f5c2;
      COMP(F14, F10), DM(27, I1) = R8;
      DM(29, I1) = R4;
      DM(16, I1) = R13;
      DM(19, I1) = R7;
      DM(4, I1) = R15;
      IF LE JUMP 0x81b397;                   // -> wr_uctr_else_36_i0.
.GLOBAL b_24_i0.;
b_24_i0.:
      R5 = DM(-8, I1);
      DM(4, I1) = R5;
.GLOBAL wr_uctr_else_36_i0.;
wr_uctr_else_36_i0.:
      R2 = DM(14, I3);
      R1 = DM(-25, I1);
      COMP(F2, F1);
      IF LE JUMP 0x81b3a8;                   // -> wr_uctr_else_37_i0.
.GLOBAL b_25_i0.;
b_25_i0.:
      R1 = DM(-8, I1);
      DM(4, I1) = R1;
      R2 = 0x3a28f5c2;
      DM(19, I1) = R2;
.GLOBAL wr_uctr_else_37_i0.;
wr_uctr_else_37_i0.:
      R7 = 0x0;
      R3 = DM(4, I1);
      R3 = PASS R3, DM(21, I1) = R7;
      IF NE JUMP 0x81b3be;                   // -> wr_uctr_else_38_i0.
.GLOBAL b_26_i0.;
b_26_i0.:
      R1 = DM(17, I1);
      R2 = 0x0;
      COMP(F1, F2);
      IF LE JUMP 0x81b3be;                   // -> wr_uctr_else_38_i0.
.GLOBAL b_27_i0.;
b_27_i0.:
      R14 = DM(-8, I1);
      DM(21, I1) = R14;
.GLOBAL wr_uctr_else_38_i0.;
wr_uctr_else_38_i0.:
      R12 = 0x0;
      R6 = DM(17, I1);
      COMP(F6, F12);
      IF LE JUMP 0x81b3d8;                   // -> wr_uctr_else_40_i0.
.GLOBAL b_28_i0.;
b_28_i0.:
      R8 = 0x3ba8f5c2;
      R0 = DM(18, I1);
      COMP(F0, F8);
      IF LE JUMP 0x81b3d8;                   // -> wr_uctr_else_40_i0.
.GLOBAL b_29_i0.;
b_29_i0.:
      R7 = 0x4341f07d;
      F7 = F0 * F7, R2 = DM(17, I1);
      F2 = F2 * F7;
      DM(17, I1) = R2;
.GLOBAL wr_uctr_else_40_i0.;
wr_uctr_else_40_i0.:
      R3 = DM(53, I1);
      R4 = DM(-16, I1);
      R5 = DM(-25, I1);
      R7 = DM(-15, I1);
      R8 = DM(-14, I1);
      R2 = 0x7ef311c7;
      DM(11, I1) = R2;
      R1 = 0x3eaaaaab;
      DM(12, I1) = R1;
      R15 = 0x6;
      DM(9, I1) = R15;
      R1 = 0x5;
      DM(10, I1) = R1;
      R2 = 0x3;
      DM(8, I1) = R2;
      R1 = 0x3f400000;
      DM(-4, I1) = R1;
      R14 = 0x3eb33333;
      DM(-3, I1) = R14;
      R1 = 0x7fffffff;
      DM(-9, I1) = R1;
      R1 = 0x40800000;
      DM(-11, I1) = R1;
      R15 = 0x20;
      DM(14, I1) = R15;
      R6 = 0x0;
.GLOBAL wr_uctr_loop_42_i0.;
wr_uctr_loop_42_i0.:
      R2 = DM(4, I1);
      R2 = PASS R2, R13 = DM(7, I3);
      DM(-17, I1) = R13;
      IF EQ JUMP 0x81b423;                   // -> wr_uctr_else_43_i0.
.GLOBAL b_30_i0.;
b_30_i0.:
      R10 = DM(7, I3);
      R15 = DM(12, I3);
      F10 = F10 - F15;
      DM(-17, I1) = R10;
.GLOBAL wr_uctr_else_43_i0.;
wr_uctr_else_43_i0.:
      R2 = DM(17, I1);
      R14 = DM(-17, I1);
      F2 = F2 * F14, R12 = DM(18, I1);
      DM(-17, I1) = R2;
      R11 = DM(-17, I1);
      F12 = F12 + F11, R10 = DM(4, I3);
      F10 = F10 + F12;
      R11 = TRUNC F10, R13 = DM(28, I1);
      F11 = FLOAT R11 BY R6, R12 = DM(-17, I1);
      F14 = F11 - F4;
      COMP(F10, F11);
      IF GE R14 = PASS R11;
      F12 = F13 + F12, R11 = DM(5, I3);
      F11 = F11 + F12;
      F10 = F10 - F14;
      R10 = TRUNC F11, DM(4, I3) = R10;
      F10 = FLOAT R10 BY R6, R13 = DM(6, I3);
      F2 = F10 - F4;
      R12 = 0x3635c0cf;
      F12 = F12 + F13;
      COMP(F11, F10);
      IF GE R2 = PASS R10;
      F11 = F11 - F2;
      R11 = TRUNC F12, DM(5, I3) = R11;
      F10 = FLOAT R11 BY R6, R0 = DM(24, I1);
      F13 = F10 - F4, DM(-17, I1) = R6;
      COMP(F12, F10);
      IF GE R13 = PASS R10;
      F15 = F12 - F13;
      DM(6, I3) = R15;
      R1 = PASS R6;
      COMP(F0, F1);
      IF LE JUMP 0x81b497;                   // -> wr_uctr_else_47_i0.
.GLOBAL b_31_i0.;
b_31_i0.:
      F12 = F15 + F5;
      R11 = TRUNC F12;
      F10 = FLOAT R11 BY R1;
      F13 = F10 - F4;
      COMP(F12, F10);
      IF GE R13 = PASS R10;
      F15 = F15 - F13;
      COMP(F15, F7);
      IF LE JUMP 0x81b662;                   // -> wr_uctr_else_125_i4.
.GLOBAL b_59_i4.;
b_59_i4.:
      F15 = F5 - F15;
.GLOBAL wr_uctr_fi_126_i4.;
wr_uctr_fi_126_i4.:
      R2 = DM(-22, I1);
      F2 = F15 * F2, R1 = DM(-21, I1);
      F15 = F2 * F2, R10 = DM(-20, I1);
      F1 = F1 * F15, R14 = DM(-19, I1);
      F1 = F1 + F10;
      F1 = F1 * F15, R10 = DM(-18, I1);
      F14 = F14 + F1;
      F14 = F14 * F15;
      F14 = F14 + F8;
      F14 = F14 * F15;
      F14 = F14 + F10;
      F15 = F15 * F2;
      F14 = F14 * F15;
      F14 = F14 + F2;
      F14 = F14 * F0;
      DM(-17, I1) = R14;
.GLOBAL wr_uctr_else_47_i0.;
wr_uctr_else_47_i0.:
      R12 = DM(5, I3);
      F14 = F12 + F7, R10 = DM(-17, I1);
      F10 = F10 + F14;
      F0 = F10 + F5;
      R2 = TRUNC F0;
      F12 = FLOAT R2 BY R6;
      F13 = F12 - F4;
      COMP(F0, F12);
      IF GE R13 = PASS R12;
      F15 = F10 - F13;
      R11 = PASS R4;
      COMP(F15, F7);
      IF LE JUMP 0x81b66f;                   // -> wr_uctr_else_125_i5.
.GLOBAL b_59_i5.;
b_59_i5.:
      F15 = F5 - F15;
.GLOBAL wr_uctr_fi_126_i5.;
wr_uctr_fi_126_i5.:
      R1 = DM(-22, I1);
      F13 = F15 * F1, R0 = DM(-21, I1);
      F2 = F13 * F13, R12 = DM(-20, I1);
      F10 = F0 * F2, R14 = DM(-19, I1);
      F12 = F10 + F12, R10 = DM(-18, I1);
      F12 = F12 * F2, R1 = DM(25, I1);
      F12 = F12 + F14, R14 = DM(4, I3);
      F12 = F12 * F2;
      F12 = F12 + F8, R0 = DM(-17, I1);
      F12 = F12 * F2;
      F10 = F10 + F12;
      F2 = F2 * F13;
      F10 = F10 * F2;
      F13 = F13 + F10;
      F10 = F1 * F13, DM(-12, I1) = R13;
      F10 = F10 + F14;
      F10 = F10 + F0;
      F2 = F10 + F5;
      R12 = TRUNC F2;
      F1 = FLOAT R12 BY R6;
      F14 = F1 - F11;
      COMP(F2, F1);
      IF GE R14 = PASS R1;
      F15 = F10 - F14;
      COMP(F15, F7);
      IF LE JUMP 0x81b67c;                   // -> wr_uctr_else_125_i6.
.GLOBAL b_59_i6.;
b_59_i6.:
      F15 = F5 - F15;
.GLOBAL wr_uctr_fi_126_i6.;
wr_uctr_fi_126_i6.:
      R1 = DM(-22, I1);
      F1 = F15 * F1, R15 = DM(-21, I1);
      F0 = F1 * F1, R12 = DM(-20, I1);
      F10 = F15 * F0, R14 = DM(-19, I1);
      F12 = F10 + F12, R13 = DM(-18, I1);
      F10 = F12 * F0, R12 = DM(-12, I1);
      F14 = F10 + F14, R15 = DM(13, I1);
      F14 = F14 * F0, R10 = DM(22, I1);
      F14 = F14 + F8, R2 = DM(13, I1);
      F14 = F14 * F0;
      F13 = F13 + F14;
      F0 = F1 * F0, R14 = DM(23, I1);
      F13 = F13 * F0;
      F1 = F1 + F13, R0 = DM(30, I1);
      R13 = DM(33, I1);
      F1 = F1 * F13;
      DM(-13, I1) = R1;
      R1 = DM(34, I1);
      F12 = F1 * F12, R1 = DM(-13, I1);
      F15 = F1 * F15, DM(-12, I1) = R12;
      R1 = DM(-12, I1);
      R12 = DM(32, I1);
      F13 = F1 * F12, R1 = DM(-13, I1);
      F15 = F15 - F13;
      F13 = F1 * F12, R1 = DM(-12, I1);
      F15 = F15 + F10, R10 = DM(-5, I1);
      F1 = F1 * F2, DM(-17, I1) = R15;
      F13 = F13 + F1, R15 = DM(-17, I1);
      F14 = F14 + F13;
      R1 = DM(35, I1);
      F14 = F14 * F14, DM(-12, I1) = R14;
      F1 = F1 * F14;
      F15 = F15 + F1;
      COMP(R0, R10), DM(-17, I1) = R15;
      IF GE JUMP 0x81b6c3;                   // -> wr_uctr_else_51_i0.
.GLOBAL b_32_i0.;
b_32_i0.:
      R13 = DM(3, I1);
      COMP(R0, R13);
      IF GE JUMP 0x81b68f;                   // -> wr_uctr_else_52_i0.
.GLOBAL b_33_i0.;
b_33_i0.:
      R14 = DM(-8, I1);
      COMP(R0, R14);
      IF GE JUMP 0x81b689;                   // -> wr_uctr_else_53_i0.
.GLOBAL b_34_i0.;
b_34_i0.:
      I12 = 0x81b54b;                        // return address - 1: wr_uctr_fi_62_i0. - 1
      JUMP 0x81b76c;                         // -> wr_uctr_rt_c_s0.
.GLOBAL wr_uctr_fi_62_i0.;
wr_uctr_fi_62_i0.:
      R14 = DM(15, I1);
      R3 = DM(-13, I1);
      COMP(F14, F6);
      IF LE JUMP 0x81b575;                   // -> wr_uctr_else_73_i0.
.GLOBAL b_39_i0.;
b_39_i0.:
      R0 = DM(31, I1);
      R14 = DM(-5, I1);
      COMP(R0, R14);
      IF GE JUMP 0x81b727;                   // -> wr_uctr_else_74_i0.
.GLOBAL b_40_i0.;
b_40_i0.:
      R12 = DM(3, I1);
      COMP(R0, R12);
      IF GE JUMP 0x81b6f3;                   // -> wr_uctr_else_75_i0.
.GLOBAL b_41_i0.;
b_41_i0.:
      R12 = DM(-8, I1);
      COMP(R0, R12);
      IF GE JUMP 0x81b6ed;                   // -> wr_uctr_else_76_i0.
.GLOBAL b_42_i0.;
b_42_i0.:
      I12 = 0x81b56d;                        // return address - 1: wr_uctr_fi_85_i0. - 1
      JUMP 0x81b76c;                         // -> wr_uctr_rt_c_s0.
.GLOBAL wr_uctr_fi_85_i0.;
wr_uctr_fi_85_i0.:
      R10 = DM(-13, I1);
      F1 = F10 - F3, R2 = DM(15, I1);
      F1 = F1 * F2;
      F3 = F3 + F1;
.GLOBAL wr_uctr_else_73_i0.;
wr_uctr_else_73_i0.:
      R14 = DM(20, I1);
      COMP(F14, F6);
      IF LE JUMP 0x81b5ab;                   // -> wr_uctr_else_96_i0.
.GLOBAL b_47_i0.;
b_47_i0.:
      R10 = DM(26, I1);
      F3 = F3 * F10;
      F3 = F3 * F7;
      F10 = F3 + F5;
      R11 = TRUNC F10;
      F11 = FLOAT R11 BY R6;
      F13 = F11 - F4;
      COMP(F10, F11);
      IF GE R13 = PASS R11;
      F15 = F3 - F13;
      COMP(F15, F7);
      IF LE JUMP 0x81b751;                   // -> wr_uctr_else_125_i9.
.GLOBAL b_59_i9.;
b_59_i9.:
      F15 = F5 - F15;
.GLOBAL wr_uctr_fi_126_i9.;
wr_uctr_fi_126_i9.:
      R2 = DM(-22, I1);
      F15 = F15 * F2, R0 = DM(-21, I1);
      F2 = F15 * F15, R14 = DM(-20, I1);
      F0 = F0 * F2, R12 = DM(-19, I1);
      F0 = F0 + F14, R10 = DM(-18, I1);
      F0 = F0 * F2;
      F0 = F0 + F12;
      F0 = F0 * F2;
      F0 = F0 + F8;
      F0 = F0 * F2;
      F0 = F0 + F10;
      F2 = F2 * F15;
      F2 = F2 * F0;
      F3 = F15 + F2;
.GLOBAL wr_uctr_else_96_i0.;
wr_uctr_else_96_i0.:
      R11 = DM(21, I1);
      R11 = PASS R11;
      IF EQ JUMP 0x81b5d6;                   // -> wr_uctr_else_98_i0.
.GLOBAL b_48_i0.;
b_48_i0.:
      R13 = DM(7, I3);
      F15 = F3 - F13, R2 = DM(-9, I1);
      R15 = R15 AND R2;
      R12 = 0x35800000;
      COMP(F15, F12);
      IF GE JUMP 0x81b75e;                   // -> wr_uctr_else_99_i0.
.GLOBAL b_49_i0.;
b_49_i0.:
      R11 = DM(13, I3);
      F11 = F11 + F4;
      DM(13, I3) = R11;
.GLOBAL wr_uctr_fi_100_i0.;
wr_uctr_fi_100_i0.:
      R10 = DM(13, I3);
      R14 = 0x44000000;
      COMP(F10, F14);
      IF LT JUMP 0x81b5d6;                   // -> wr_uctr_else_98_i0.
.GLOBAL b_50_i0.;
b_50_i0.:
      R12 = DM(14, I3);
      COMP(F12, F5);
      IF GE JUMP 0x81b5d6;                   // -> wr_uctr_else_98_i0.
.GLOBAL b_51_i0.;
b_51_i0.:
      DM(14, I3) = R4;
      DM(12, I3) = R3;
.GLOBAL wr_uctr_else_98_i0.;
wr_uctr_else_98_i0.:
      R13 = DM(4, I1);
      R13 = PASS R13, DM(7, I3) = R3;
      IF EQ JUMP 0x81b5e9;                   // -> wr_uctr_else_103_i0.
.GLOBAL b_52_i0.;
b_52_i0.:
      R14 = DM(12, I3);
      F2 = F3 - F14, R13 = DM(19, I1);
      F13 = F13 * F2, R11 = DM(12, I3);
      F13 = F13 + F11;
      DM(12, I3) = R13;
.GLOBAL wr_uctr_else_103_i0.;
wr_uctr_else_103_i0.:
      R0 = DM(9, I3);
      COMP(F0, F6);
      IF LE JUMP 0x81b763;                   // -> wr_uctr_else_104_i0.
.GLOBAL b_53_i0.;
b_53_i0.:
      F0 = F0 - F4;
      DM(9, I3) = R0;
.GLOBAL wr_uctr_fi_105_i0.;
wr_uctr_fi_105_i0.:
      R10 = DM(8, I3);
      R14 = DM(10, I3);
      F15 = F10 - F14, R0 = DM(11, I3);
      R10 = 0x3f7eb852;
      F10 = F10 * F0, R14 = DM(8, I3);
      F10 = F15 + F10, DM(10, I3) = R14;
      DM(-17, I1) = R10;
      R0 = DM(-17, I1);
      R10 = DM(29, I1);
      F13 = F0 * F10, DM(11, I3) = R0;
      R15 = DM(16, I1);
      R12 = DM(-5, I1);
      I2 = R15;
      R10 = R12 + R15, DM(0, I2) = R13;
      R15 = DM(14, I1);
      DM(16, I1) = R10;
      R11 = R15 - 1;
      DM(14, I1) = R11;
      IF NE JUMP 0x81b412;                   // -> wr_uctr_loop_42_i0.
      JUMP 0x81b13e;                         // -> wr_uctr_fi_26.
.GLOBAL wr_uctr_else_121_i0.;
wr_uctr_else_121_i0.:
      R12 = 0x42fe0000;
      F15 = MIN(F15, F12);
      R13 = TRUNC F15;
      R12 = 0x0;
      F14 = FLOAT R13 BY R12;
      COMP(F15, F14);
      IF GE JUMP 0x81b636;                   // -> wr_uctr_else_123_i0.
.GLOBAL b_57_i0.;
b_57_i0.:
      R1 = DM(-8, I1);
      R13 = R13 - R1, R12 = DM(-16, I1);
      F14 = F14 - F12;
.GLOBAL wr_uctr_else_123_i0.;
wr_uctr_else_123_i0.:
      F0 = F15 - F14, R10 = DM(-16, I1);
      R12 = 0x396566fb;
      F12 = F12 * F0;
      R11 = 0x3aa25ea2;
      F11 = F11 + F12;
      F11 = F11 * F0;
      R14 = 0x3c1eac13;
      F11 = F11 + F14;
      F11 = F11 * F0;
      R12 = 0x3d633f72;
      F12 = F12 + F11;
      F12 = F12 * F0;
      R11 = 0x3e75fefc;
      F12 = F12 + F11;
      F12 = F12 * F0;
      R11 = 0x3f317214;
      F11 = F11 + F12;
      F11 = F11 * F0;
      F11 = F11 + F10;
      R12 = 0x7f;
      R13 = R13 + R12;
      R0 = LSHIFT R13 BY 23;
      F15 = F11 * F0;
      JUMP 0x81b238;                         // -> wr_uctr_fi_122_i0.
.GLOBAL wr_uctr_else_125_i4.;
wr_uctr_else_125_i4.:
      R10 = DM(-23, I1);
      F10 = F10 - F15, R12 = DM(-24, I1);
      COMP(F15, F12);
      IF GE R10 = PASS R15;
      R15 = PASS R10;
      JUMP 0x81b47d;                         // -> wr_uctr_fi_126_i4.
.GLOBAL wr_uctr_else_125_i5.;
wr_uctr_else_125_i5.:
      R10 = DM(-23, I1);
      F10 = F10 - F15, R0 = DM(-24, I1);
      COMP(F15, F0);
      IF GE R10 = PASS R15;
      R15 = PASS R10;
      JUMP 0x81b4b2;                         // -> wr_uctr_fi_126_i5.
.GLOBAL wr_uctr_else_125_i6.;
wr_uctr_else_125_i6.:
      R10 = DM(-23, I1);
      F1 = F10 - F15, R0 = DM(-24, I1);
      COMP(F15, F0);
      IF GE R1 = PASS R15;
      R15 = PASS R1;
      JUMP 0x81b4e8;                         // -> wr_uctr_fi_126_i6.
.GLOBAL wr_uctr_else_53_i0.;
wr_uctr_else_53_i0.:
      I12 = 0x81b54b;                        // return address - 1: wr_uctr_fi_62_i0. - 1
      JUMP 0x81b78b;                         // -> wr_uctr_rt_c_s1.
.GLOBAL wr_uctr_else_52_i0.;
wr_uctr_else_52_i0.:
      R14 = DM(8, I1);
      COMP(R0, R14);
      IF GE JUMP 0x81b6bd;                   // -> wr_uctr_else_58_i0.
.GLOBAL wr_uctr_rt_c_s2_i7.;
wr_uctr_rt_c_s2_i7.:
      R14 = DM(-17, I1);
      F14 = F14 * F14, R3 = DM(-11, I1);
      DM(-13, I1) = R14;
      R1 = DM(-13, I1);
      F1 = F3 * F1, R15 = DM(-7, I1);
      F1 = F1 - F15, R0 = DM(-17, I1);
      F0 = F0 * F1, R1 = DM(-12, I1);
      F1 = F1 * F1, R3 = DM(-10, I1);
      F10 = F3 * F1, DM(-2, I1) = R0;
      F10 = F10 - F11, R0 = DM(-2, I1);
      DM(-13, I1) = R10;
      R1 = DM(-13, I1);
      F0 = F0 * F1, R1 = DM(5, I1);
      F1 = F1 * F0;
      DM(-13, I1) = R1;
      JUMP 0x81b54c;                         // -> wr_uctr_fi_62_i0.
.GLOBAL wr_uctr_else_58_i0.;
wr_uctr_else_58_i0.:
      I12 = 0x81b54b;                        // return address - 1: wr_uctr_fi_62_i0. - 1
      JUMP 0x81b7ab;                         // -> wr_uctr_rt_c_s3.
.GLOBAL wr_uctr_else_51_i0.;
wr_uctr_else_51_i0.:
      R11 = DM(9, I1);
      COMP(R0, R11);
      IF GE JUMP 0x81b6db;                   // -> wr_uctr_else_63_i0.
.GLOBAL b_36_i0.;
b_36_i0.:
      R15 = DM(10, I1);
      COMP(R0, R15);
      IF GE JUMP 0x81b6d5;                   // -> wr_uctr_else_64_i0.
.GLOBAL b_37_i0.;
b_37_i0.:
      I12 = 0x81b54b;                        // return address - 1: wr_uctr_fi_62_i0. - 1
      JUMP 0x81b7ce;                         // -> wr_uctr_rt_c_s4.
.GLOBAL wr_uctr_else_64_i0.;
wr_uctr_else_64_i0.:
      I12 = 0x81b54b;                        // return address - 1: wr_uctr_fi_62_i0. - 1
      JUMP 0x81b7ec;                         // -> wr_uctr_rt_c_s5.
.GLOBAL wr_uctr_else_63_i0.;
wr_uctr_else_63_i0.:
      R14 = DM(7, I1);
      COMP(R0, R14);
      IF GE JUMP 0x81b6e7;                   // -> wr_uctr_else_69_i0.
.GLOBAL b_38_i0.;
b_38_i0.:
      I12 = 0x81b54b;                        // return address - 1: wr_uctr_fi_62_i0. - 1
      JUMP 0x81b827;                         // -> wr_uctr_rt_c_s6.
.GLOBAL wr_uctr_else_69_i0.;
wr_uctr_else_69_i0.:
      I12 = 0x81b54b;                        // return address - 1: wr_uctr_fi_62_i0. - 1
      JUMP 0x81b844;                         // -> wr_uctr_rt_c_s7.
.GLOBAL wr_uctr_else_76_i0.;
wr_uctr_else_76_i0.:
      I12 = 0x81b56d;                        // return address - 1: wr_uctr_fi_85_i0. - 1
      JUMP 0x81b78b;                         // -> wr_uctr_rt_c_s1.
.GLOBAL wr_uctr_else_75_i0.;
wr_uctr_else_75_i0.:
      R15 = DM(8, I1);
      COMP(R0, R15);
      IF GE JUMP 0x81b721;                   // -> wr_uctr_else_81_i0.
.GLOBAL wr_uctr_rt_c_s2_i8.;
wr_uctr_rt_c_s2_i8.:
      R10 = DM(-17, I1);
      F10 = F10 * F10, R0 = DM(-11, I1);
      DM(-13, I1) = R10;
      R2 = DM(-13, I1);
      F10 = F0 * F2, R15 = DM(-7, I1);
      F0 = F10 - F15, R12 = DM(-17, I1);
      F0 = F12 * F0, R13 = DM(-12, I1);
      F1 = F13 * F13, R13 = DM(-10, I1);
      F10 = F13 * F1, DM(-2, I1) = R0;
      F10 = F10 - F4, R1 = DM(-2, I1);
      DM(-13, I1) = R10;
      R2 = DM(-13, I1);
      F2 = F1 * F2, R13 = DM(5, I1);
      F13 = F13 * F2;
      DM(-13, I1) = R13;
      JUMP 0x81b56e;                         // -> wr_uctr_fi_85_i0.
.GLOBAL wr_uctr_else_81_i0.;
wr_uctr_else_81_i0.:
      I12 = 0x81b56d;                        // return address - 1: wr_uctr_fi_85_i0. - 1
      JUMP 0x81b7ab;                         // -> wr_uctr_rt_c_s3.
.GLOBAL wr_uctr_else_74_i0.;
wr_uctr_else_74_i0.:
      R10 = DM(9, I1);
      COMP(R0, R10);
      IF GE JUMP 0x81b73f;                   // -> wr_uctr_else_86_i0.
.GLOBAL b_44_i0.;
b_44_i0.:
      R14 = DM(10, I1);
      COMP(R0, R14);
      IF GE JUMP 0x81b739;                   // -> wr_uctr_else_87_i0.
.GLOBAL b_45_i0.;
b_45_i0.:
      I12 = 0x81b56d;                        // return address - 1: wr_uctr_fi_85_i0. - 1
      JUMP 0x81b7ce;                         // -> wr_uctr_rt_c_s4.
.GLOBAL wr_uctr_else_87_i0.;
wr_uctr_else_87_i0.:
      I12 = 0x81b56d;                        // return address - 1: wr_uctr_fi_85_i0. - 1
      JUMP 0x81b7ec;                         // -> wr_uctr_rt_c_s5.
.GLOBAL wr_uctr_else_86_i0.;
wr_uctr_else_86_i0.:
      R10 = DM(7, I1);
      COMP(R0, R10);
      IF GE JUMP 0x81b74b;                   // -> wr_uctr_else_92_i0.
.GLOBAL b_46_i0.;
b_46_i0.:
      I12 = 0x81b56d;                        // return address - 1: wr_uctr_fi_85_i0. - 1
      JUMP 0x81b827;                         // -> wr_uctr_rt_c_s6.
.GLOBAL wr_uctr_else_92_i0.;
wr_uctr_else_92_i0.:
      I12 = 0x81b56d;                        // return address - 1: wr_uctr_fi_85_i0. - 1
      JUMP 0x81b844;                         // -> wr_uctr_rt_c_s7.
.GLOBAL wr_uctr_else_125_i9.;
wr_uctr_else_125_i9.:
      R10 = DM(-23, I1);
      F10 = F10 - F15, R14 = DM(-24, I1);
      COMP(F15, F14);
      IF GE R10 = PASS R15;
      R15 = PASS R10;
      JUMP 0x81b593;                         // -> wr_uctr_fi_126_i9.
.GLOBAL wr_uctr_else_99_i0.;
wr_uctr_else_99_i0.:
      DM(13, I3) = R6;
      JUMP 0x81b5c3;                         // -> wr_uctr_fi_100_i0.
.GLOBAL wr_uctr_else_104_i0.;
wr_uctr_else_104_i0.:
      R10 = DM(27, I1);
      DM(8, I3) = R3;
      DM(9, I3) = R10;
      JUMP 0x81b5f2;                         // -> wr_uctr_fi_105_i0.
.GLOBAL wr_uctr_rt_c_s0.;
wr_uctr_rt_c_s0.:
      R1 = DM(-17, I1);
      F0 = F1 * F5;
      DM(-32, I1) = I12;
      I12 = 0x81b777;                        // return address - 1: wr_uctr_ret_106. - 1
      JUMP 0x81b8a6;                         // -> wr_uctr_sub_o_sint.
.GLOBAL wr_uctr_ret_106.;
wr_uctr_ret_106.:
      R1 = DM(-12, I1);
      F1 = F1 * F5;
      F1 = F1 + F7;
      R2 = PASS R0;
      R0 = PASS R1;
      I12 = 0x81b783;                        // return address - 1: wr_uctr_ret_107. - 1
      JUMP 0x81b8a6;                         // -> wr_uctr_sub_o_sint.
.GLOBAL wr_uctr_ret_107.;
wr_uctr_ret_107.:
      F0 = F0 * F2;
      I12 = DM(-32, I1);
      DM(-13, I1) = R0;
      JUMP (M14, I12);
.GLOBAL wr_uctr_rt_c_s1.;
wr_uctr_rt_c_s1.:
      DM(-31, I1) = I12;
      R13 = DM(-17, I1);
      R11 = DM(-12, I1);
      F1 = F13 + F11, R13 = DM(-4, I1);
      F13 = F13 * F1;
      F0 = F13 + F7;
      I12 = 0x81b79c;                        // return address - 1: wr_uctr_ret_108. - 1
      JUMP 0x81b8f1;                         // -> wr_uctr_sub_frac.
.GLOBAL wr_uctr_ret_108.;
wr_uctr_ret_108.:
      F0 = F0 - F5, R13 = DM(-9, I1);
      R0 = R0 AND R13, R10 = DM(-11, I1);
      F10 = F10 * F0;
      F10 = F10 - F4;
      I12 = DM(-31, I1);
      DM(-13, I1) = R10;
      JUMP (M14, I12);
.GLOBAL wr_uctr_rt_c_s3.;
wr_uctr_rt_c_s3.:
      R1 = DM(-6, I1);
      DM(-30, I1) = I12;
      R15 = DM(-12, I1);
      F0 = F15 * F1;
      I12 = 0x81b7b8;                        // return address - 1: wr_uctr_ret_109. - 1
      JUMP 0x81b8a6;                         // -> wr_uctr_sub_o_sint.
.GLOBAL wr_uctr_ret_109.;
wr_uctr_ret_109.:
      R11 = DM(-3, I1);
      F11 = F11 * F0, R1 = DM(-17, I1);
      F1 = F1 * F5;
      F0 = F1 + F11;
      R2 = PASS R5;
      I12 = 0x81b7c7;                        // return address - 1: wr_uctr_ret_110. - 1
      JUMP 0x81b8a6;                         // -> wr_uctr_sub_o_sint.
.GLOBAL wr_uctr_ret_110.;
wr_uctr_ret_110.:
      DM(-13, I1) = R0;
      I12 = DM(-30, I1);
      JUMP (M14, I12);
.GLOBAL wr_uctr_rt_c_s4.;
wr_uctr_rt_c_s4.:
      R14 = DM(-17, I1);
      R10 = DM(-3, I1);
      F10 = F14 + F10, R1 = DM(-12, I1);
      F1 = F1 * F1, R2 = DM(6, I1);
      F10 = F10 * F10, R0 = DM(-6, I1);
      DM(-29, I1) = I12;
      F1 = F1 * F2;
      F10 = F10 + F1;
      F0 = F0 * F10;
      I12 = 0x81b7e5;                        // return address - 1: wr_uctr_ret_111. - 1
      JUMP 0x81b8a6;                         // -> wr_uctr_sub_o_sint.
.GLOBAL wr_uctr_ret_111.;
wr_uctr_ret_111.:
      DM(-13, I1) = R0;
      I12 = DM(-29, I1);
      JUMP (M14, I12);
.GLOBAL wr_uctr_rt_c_s5.;
wr_uctr_rt_c_s5.:
      DM(-28, I1) = I12;
      R1 = DM(-17, I1);
      F0 = F1 * F5;
      I12 = 0x81b7f7;                        // return address - 1: wr_uctr_ret_112. - 1
      JUMP 0x81b8a6;                         // -> wr_uctr_sub_o_sint.
.GLOBAL wr_uctr_ret_112.;
wr_uctr_ret_112.:
      R11 = DM(-11, I1);
      F2 = F0 * F11, R1 = DM(-12, I1);
      F1 = F1 * F7;
      F0 = F1 + F7;
      I12 = 0x81b805;                        // return address - 1: wr_uctr_ret_113. - 1
      JUMP 0x81b8a6;                         // -> wr_uctr_sub_o_sint.
.GLOBAL wr_uctr_ret_113.;
wr_uctr_ret_113.:
      F0 = F2 * F0, R15 = DM(-9, I1);
      R15 = R0 AND R15, R11 = DM(11, I1);
      F1 = F4 + F15, DM(-13, I1) = R0;
      R11 = R11 - R1, R10 = DM(-10, I1);
      F14 = F1 * F11;
      F13 = F10 - F14;
      F13 = F13 * F11;
      F15 = F1 * F13, R0 = DM(-13, I1);
      F14 = F10 - F15;
      F13 = F13 * F14;
      F1 = F1 * F13;
      F10 = F10 - F1;
      F10 = F10 * F13;
      F10 = F10 * F0;
      I12 = DM(-28, I1);
      DM(-13, I1) = R10;
      JUMP (M14, I12);
.GLOBAL wr_uctr_rt_c_s6.;
wr_uctr_rt_c_s6.:
      R1 = DM(-17, I1);
      DM(-27, I1) = I12;
      R13 = DM(-12, I1);
      F1 = F1 * F13, R11 = DM(-10, I1);
      F11 = F1 * F11, R1 = DM(-17, I1);
      R2 = DM(-4, I1);
      F1 = F1 * F2;
      F0 = F11 + F1;
      I12 = 0x81b83d;                        // return address - 1: wr_uctr_ret_115. - 1
      JUMP 0x81b8a6;                         // -> wr_uctr_sub_o_sint.
.GLOBAL wr_uctr_ret_115.;
wr_uctr_ret_115.:
      I12 = DM(-27, I1);
      DM(-13, I1) = R0;
      JUMP (M14, I12);
.GLOBAL wr_uctr_rt_c_s7.;
wr_uctr_rt_c_s7.:
      R1 = DM(-17, I1);
      DM(-26, I1) = I12;
      R10 = DM(-11, I1);
      F10 = F10 * F1;
      F0 = F10 + F5;
      DM(-1, I1) = R0;
      I12 = 0x81b854;                        // return address - 1: wr_uctr_ret_116. - 1
      JUMP 0x81b8f1;                         // -> wr_uctr_sub_frac.
.GLOBAL wr_uctr_ret_116.;
wr_uctr_ret_116.:
      R10 = DM(-1, I1);
      F10 = F10 - F0, R1 = DM(-12, I1);
      F10 = F10 * F7, R13 = DM(-7, I1);
      F1 = F1 * F13, DM(1, I1) = R10;
      F0 = F1 + F5;
      DM(0, I1) = R0;
      I12 = 0x81b869;                        // return address - 1: wr_uctr_ret_117. - 1
      JUMP 0x81b8f1;                         // -> wr_uctr_sub_frac.
.GLOBAL wr_uctr_ret_117.;
wr_uctr_ret_117.:
      R10 = DM(0, I1);
      F1 = F10 - F0, R11 = DM(12, I1);
      F11 = F1 * F11, R1 = DM(1, I1);
      F0 = F1 * F5, DM(2, I1) = R11;
      I12 = 0x81b87a;                        // return address - 1: wr_uctr_ret_118. - 1
      JUMP 0x81b8a6;                         // -> wr_uctr_sub_o_sint.
.GLOBAL wr_uctr_ret_118.;
wr_uctr_ret_118.:
      R1 = DM(2, I1);
      F1 = F1 * F5;
      F1 = F1 + F7;
      R2 = PASS R0;
      R0 = PASS R1;
      I12 = 0x81b886;                        // return address - 1: wr_uctr_ret_119. - 1
      JUMP 0x81b8a6;                         // -> wr_uctr_sub_o_sint.
.GLOBAL wr_uctr_ret_119.;
wr_uctr_ret_119.:
      F0 = F0 * F2;
      DM(-13, I1) = R0;
      I12 = DM(-26, I1);
      JUMP (M14, I12);
.GLOBAL wr_uctr_sub_half.;
wr_uctr_sub_half.:
      R1 = -0x4;
      R8 = R0 AND R1, R15 = DM(3, I1);
      I0 = R8;
      R10 = R0 AND R15, R14 = DM(0, I0);
      R15 = LSHIFT R14 BY -16;
      R10 = PASS R10;
      IF NE R14 = PASS R15;
      R13 = 0xffff;
      R0 = R14 AND R13;
      JUMP (M14, I12);
.GLOBAL wr_uctr_sub_o_sint.;
wr_uctr_sub_o_sint.:
      R11 = DM(-25, I1);
      F11 = F0 + F11, R12 = DM(-16, I1);
      R14 = 0x0;
      R10 = TRUNC F11, R13 = DM(-15, I1);
      F10 = FLOAT R10 BY R14;
      F14 = F10 - F12;
      COMP(F11, F10);
      IF GE R14 = PASS R10;
      F15 = F0 - F14;
      COMP(F15, F13);
      IF LE JUMP 0x81b8e4;                   // -> wr_uctr_else_125.
.GLOBAL b_59.;
b_59.:
      R10 = DM(-25, I1);
      F15 = F10 - F15;
.GLOBAL wr_uctr_fi_126.;
wr_uctr_fi_126.:
      R10 = DM(-22, I1);
      F15 = F15 * F10, R1 = DM(-21, I1);
      F0 = F15 * F15, R14 = DM(-20, I1);
      F10 = F1 * F0;
      F10 = F10 + F14, R11 = DM(-19, I1);
      F13 = F10 * F0;
      F10 = F13 + F11, R11 = DM(-14, I1);
      F12 = F10 * F0;
      F11 = F12 + F11, R13 = DM(-18, I1);
      F1 = F15 * F0;
      F10 = F11 * F0;
      F10 = F10 + F13;
      F11 = F1 * F10;
      F0 = F15 + F11;
      JUMP (M14, I12);
.GLOBAL wr_uctr_else_125.;
wr_uctr_else_125.:
      R10 = DM(-23, I1);
      F10 = F10 - F15, R11 = DM(-24, I1);
      COMP(F15, F11);
      IF GE R10 = PASS R15;
      R15 = PASS R10;
      JUMP 0x81b8c2;                         // -> wr_uctr_fi_126.
.GLOBAL wr_uctr_sub_frac.;
wr_uctr_sub_frac.:
      R10 = TRUNC F0;
      F11 = FLOAT R10 BY R6;
      F15 = F11 - F4;
      COMP(F0, F11);
      IF GE R15 = PASS R11;
      F0 = F0 - F15;
      JUMP (M14, I12);
