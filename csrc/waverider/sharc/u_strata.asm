// u_strata.asm -- RIFT's STRATA (machine type 47) as a genie unit. RIFT by De-Pattern (DN2-Rift),
// AGPL-3.0 (src/dnfw/rift/NOTICE.md). GENERATED from dnfw.rift.genie (unit); do not edit.

.SECTION/PM seg_pmco;

.GLOBAL wr_rift_u_strata.;
wr_rift_u_strata.:
      R0 = -0x6effff00;
      I5 = R0;                          // the hot scratch's base + WIN words (area 1)
      R0 = DM(0x26fc0c);
      R0 = PASS R0;
      IF EQ JUMP 0x81f022;                   // -> wr_usta_else_1.
      R9 = DM(0x26fc04);
      R12 = 0x4a0;
      R12 = R9 * R12 (SSI);
      R11 = -0x70000000;
      R12 = R11 + R12;
      I2 = R12;                         // this slot's STRATA voice (area 0)
      DM(37, I5) = R12;
      R0 = R0 - R0;                     // 0
      DM(3, I2) = R0;
      DM(295, I2) = R0;
.GLOBAL wr_usta_else_1.;
wr_usta_else_1.:
      R9 = DM(0x26fc04);
      R12 = 0x4a0;
      R12 = R9 * R12 (SSI);
      R11 = -0x70000000;
      R12 = R11 + R12;
      I2 = R12;                         // this slot's STRATA voice (area 0)
      DM(37, I5) = R12;
      R0 = DM(0x25c4ac);
      R0 = LSHIFT R0 BY -16;
      R1 = 0x1;
      R9 = DM(0x26fc04);
      R1 = LSHIFT R1 BY R9;
      R0 = R0 AND R1;
      DM(33, I5) = R0;
      R9 = DM(0x26fc04);
      R10 = R9 + R9;
      R12 = 0x25c48e;
      R0 = R12 + R10;
      I12 = 0x81f051;                        // return address - 1: wr_usta_ret_2. - 1
      JUMP 0x82119a;                         // -> wr_usta_sub_half.
.GLOBAL wr_usta_ret_2.;
wr_usta_ret_2.:
      R8 = PASS R0;
      R12 = -0x8;
      F8 = FLOAT R8 BY R12;
      DM(5, I5) = R8;
      R0 = DM(3, I2);
      R1 = 0x53545241;
      COMP(R0, R1);
      IF EQ JUMP 0x81f07d;                   // -> wr_usta_else_3.
      R12 = DM(37, I5);
      I4 = R12;
      R5 = R5 - R5;                     // 0.0
      R10 = 0x127;
.GLOBAL wr_usta_loop_4.;
wr_usta_loop_4.:
      DM(I4, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP 0x81f069;                   // -> wr_usta_loop_4.
      R9 = DM(0x26fc04);
      R12 = 0x2545f491;
      R0 = R12 + R9;
      DM(4, I2) = R0;
      R0 = 0x53545241;
      DM(3, I2) = R0;
.GLOBAL wr_usta_else_3.;
wr_usta_else_3.:
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x26fcd0;
      R12 = R11 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      R0 = PASS R0;
      IF EQ JUMP 0x81f095;                   // -> wr_usta_else_5.
      R0 = R0 - R0;                     // 0
      DM(0, I1) = R0;
      DM(0, I2) = R0;
.GLOBAL wr_usta_else_5.;
wr_usta_else_5.:
      R0 = DM(33, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81f0a2;                   // -> wr_usta_else_6.
      R0 = R0 - R0;                     // 0
      DM(295, I2) = R0;
      JUMP 0x81f134;                         // -> wr_usta_fi_7.
.GLOBAL wr_usta_else_6.;
wr_usta_else_6.:
      R0 = DM(0, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x81f134;                   // -> wr_usta_else_8.
      R0 = DM(295, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x81f121;                   // -> wr_usta_else_9.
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
.GLOBAL wr_usta_loop_10.;
wr_usta_loop_10.:
      R6 = DM(I1, M6);
      F7 = MAX(F7, F6);
      F6 = F13 - F6;
      F7 = MAX(F7, F6);
      R10 = R10 - 1;
      IF NE JUMP 0x81f0c4;                   // -> wr_usta_loop_10.
      R0 = DM(295, I2);
      R6 = LSHIFT R0 BY -30;
      R12 = 0x3fffffff;
      R0 = R0 AND R12;
      R12 = 0x37800000;                 // 1.52587890625e-05
      COMP(F7, F12);
      IF GE JUMP 0x81f110;                   // -> wr_usta_else_11.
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
      IF GT JUMP 0x81f109;                   // -> wr_usta_else_12.
      R11 = 0x1;
      R0 = R11 + R0;
      R6 = PASS R6;
      IF EQ JUMP 0x81f106;                   // -> wr_usta_else_13.
      R0 = 0x1;
.GLOBAL wr_usta_else_13.;
wr_usta_else_13.:
      JUMP 0x81f10d;                         // -> wr_usta_fi_14.
.GLOBAL wr_usta_else_12.;
wr_usta_else_12.:
      R11 = 0x20;
      R0 = R11 + R0;
.GLOBAL wr_usta_fi_14.;
wr_usta_fi_14.:
      JUMP 0x81f112;                         // -> wr_usta_fi_15.
.GLOBAL wr_usta_else_11.;
wr_usta_else_11.:
      R0 = 0x1;
.GLOBAL wr_usta_fi_15.;
wr_usta_fi_15.:
      DM(295, I2) = R0;
      R12 = 0x800;
      COMP(R0, R12);
      IF LE JUMP 0x81f11e;                   // -> wr_usta_else_16.
      R0 = R0 - R0;                     // 0
      DM(0, I2) = R0;
.GLOBAL wr_usta_else_16.;
wr_usta_else_16.:
      JUMP 0x81f134;                         // -> wr_usta_fi_17.
.GLOBAL wr_usta_else_9.;
wr_usta_else_9.:
      R10 = DM(0x26fc04);
      R0 = 0x1;
      R0 = LSHIFT R0 BY R10;
      R11 = DM(0x25c4b0);
      R0 = R0 AND R11;
      IF EQ JUMP 0x81f134;                   // -> wr_usta_else_18.
      R0 = 0x1;
      DM(295, I2) = R0;
.GLOBAL wr_usta_else_18.;
wr_usta_else_18.:
.GLOBAL wr_usta_fi_17.;
wr_usta_fi_17.:
.GLOBAL wr_usta_else_8.;
wr_usta_else_8.:
.GLOBAL wr_usta_fi_7.;
wr_usta_fi_7.:
      R1 = DM(0, I2);
      R0 = DM(33, I5);
      R0 = R0 OR R1;
      IF EQ JUMP 0x81f293;                   // -> wr_usta_else_19.
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 7;
      R13 = LSHIFT R9 BY 4;
      R12 = R12 + R13;
      R13 = LSHIFT R9 BY 1;
      R10 = R12 + R13;
      R11 = 0x25c58c;
      R10 = R11 + R10;
      R12 = 0x2;
      R11 = R10 AND R12;
      R13 = R10 - R11;
      I0 = R13;
      R13 = R10 + R11;
      I1 = R13;
      R12 = LSHIFT R11 BY 3;
      R13 = -0x8;
      R6 = R13 - R12;
      R13 = -0x18;
      R7 = R13 + R12;
      R4 = 0xff;
      R5 = 0x7f;
      R0 = DM(-9, I0);
      R0 = LSHIFT R0 BY R6;
      R0 = R0 AND R4;
      R12 = 0x78;
      R0 = MIN(R0, R12);
      F0 = FLOAT R0;
      R12 = 0x3f877777;
      F0 = F0 * F12;
      R12 = 0x3f008312;                 // 0.5019999742507935
      F0 = F0 + F12;
      R0 = TRUNC F0;
      F0 = FLOAT R0;
      DM(44, I5) = R0;
      R0 = DM(-7, I0);
      R0 = LSHIFT R0 BY R6;
      R0 = R0 AND R4;
      R0 = MIN(R0, R5);
      F0 = FLOAT R0;
      DM(45, I5) = R0;
      R0 = DM(-4, I0);
      R0 = LSHIFT R0 BY R6;
      R0 = R0 AND R4;
      R0 = MIN(R0, R5);
      F0 = FLOAT R0;
      DM(46, I5) = R0;
      R0 = DM(-2, I1);
      R0 = LSHIFT R0 BY R7;
      R0 = R0 AND R4;
      R0 = MIN(R0, R5);
      F0 = FLOAT R0;
      DM(47, I5) = R0;
      R0 = DM(-2, I0);
      R0 = LSHIFT R0 BY R6;
      R0 = R0 AND R4;
      R0 = MIN(R0, R5);
      F0 = FLOAT R0;
      DM(48, I5) = R0;
      R0 = DM(-3, I0);
      R0 = LSHIFT R0 BY R6;
      R0 = R0 AND R4;
      R0 = MIN(R0, R5);
      F0 = FLOAT R0;
      DM(49, I5) = R0;
      R0 = DM(-1, I0);
      R0 = LSHIFT R0 BY R6;
      R0 = R0 AND R4;
      R0 = MIN(R0, R5);
      F0 = FLOAT R0;
      DM(50, I5) = R0;
      R0 = DM(0, I1);
      R0 = LSHIFT R0 BY R7;
      R0 = R0 AND R4;
      R0 = MIN(R0, R5);
      F0 = FLOAT R0;
      DM(51, I5) = R0;
      R0 = DM(-1, I1);
      R0 = LSHIFT R0 BY R7;
      R0 = R0 AND R4;
      R0 = MIN(R0, R5);
      F0 = FLOAT R0;
      DM(52, I5) = R0;
      R0 = DM(1, I1);
      R0 = LSHIFT R0 BY R7;
      R0 = R0 AND R4;
      R0 = MIN(R0, R5);
      F0 = FLOAT R0;
      DM(53, I5) = R0;
      R0 = DM(0, I0);
      R0 = LSHIFT R0 BY R6;
      R0 = R0 AND R4;
      R0 = MIN(R0, R5);
      F0 = FLOAT R0;
      DM(54, I5) = R0;
      R0 = DM(7, I0);
      R0 = LSHIFT R0 BY R6;
      R0 = R0 AND R4;
      R0 = MIN(R0, R5);
      F0 = FLOAT R0;
      DM(55, I5) = R0;
      R0 = DM(7, I1);
      R0 = LSHIFT R0 BY R7;
      R0 = R0 AND R4;
      R0 = MIN(R0, R5);
      F0 = FLOAT R0;
      DM(56, I5) = R0;
      R0 = DM(8, I0);
      R0 = LSHIFT R0 BY R6;
      R0 = R0 AND R4;
      R0 = MIN(R0, R5);
      F0 = FLOAT R0;
      DM(57, I5) = R0;
      R0 = DM(3, I0);
      R0 = LSHIFT R0 BY R6;
      R0 = R0 AND R4;
      R0 = MIN(R0, R5);
      F0 = FLOAT R0;
      DM(58, I5) = R0;
      R0 = DM(3, I1);
      R0 = LSHIFT R0 BY R7;
      R0 = R0 AND R4;
      R0 = MIN(R0, R5);
      F0 = FLOAT R0;
      DM(59, I5) = R0;
      R0 = DM(4, I0);
      R0 = LSHIFT R0 BY R6;
      R0 = R0 AND R4;
      R0 = MIN(R0, R5);
      F0 = FLOAT R0;
      DM(60, I5) = R0;
      R0 = DM(4, I1);
      R0 = LSHIFT R0 BY R7;
      R0 = R0 AND R4;
      R0 = MIN(R0, R5);
      F0 = FLOAT R0;
      DM(61, I5) = R0;
      R0 = DM(-6, I0);
      R0 = LSHIFT R0 BY R6;
      R0 = R0 AND R4;
      R12 = 0x78;
      R0 = MIN(R0, R12);
      F0 = FLOAT R0;
      R12 = 0x3f877777;
      F0 = F0 * F12;
      R12 = 0x3f008312;                 // 0.5019999742507935
      F0 = F0 + F12;
      R0 = TRUNC F0;
      F0 = FLOAT R0;
      DM(62, I5) = R0;
      R0 = DM(2, I0);
      R0 = LSHIFT R0 BY R6;
      R0 = R0 AND R4;
      R0 = MIN(R0, R5);
      F0 = FLOAT R0;
      DM(63, I5) = R0;
      R0 = DM(5, I0);
      R0 = LSHIFT R0 BY R6;
      R0 = R0 AND R4;
      R0 = MIN(R0, R5);
      F0 = FLOAT R0;
      DM(64, I5) = R0;
      R0 = DM(5, I1);
      R0 = LSHIFT R0 BY R7;
      R0 = R0 AND R4;
      R0 = MIN(R0, R5);
      F0 = FLOAT R0;
      DM(65, I5) = R0;
      R0 = DM(6, I0);
      R0 = LSHIFT R0 BY R6;
      R0 = R0 AND R4;
      R0 = MIN(R0, R5);
      F0 = FLOAT R0;
      DM(66, I5) = R0;
      R0 = DM(6, I1);
      R0 = LSHIFT R0 BY R7;
      R0 = R0 AND R4;
      R0 = MIN(R0, R5);
      F0 = FLOAT R0;
      DM(67, I5) = R0;
.GLOBAL wr_usta_else_19.;
wr_usta_else_19.:
      R0 = DM(33, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81f29f;                   // -> wr_usta_else_20.
      I12 = 0x81f29e;                        // return address - 1: wr_usta_rret_21. - 1
      JUMP 0x81f31c;                         // -> wr_usta_rt_st_on.
.GLOBAL wr_usta_rret_21.;
wr_usta_rret_21.:
.GLOBAL wr_usta_else_20.;
wr_usta_else_20.:
      R0 = DM(0, I2);
      R0 = PASS R0;
      IF NE JUMP 0x81f2c1;                   // -> wr_usta_else_22.
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x254a60;
      R12 = R11 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      I4 = R0;                          // the slot's buffer
      R5 = R5 - R5;                     // 0.0
      R10 = 0x20;
.GLOBAL wr_usta_loop_23.;
wr_usta_loop_23.:
      DM(I4, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP 0x81f2b9;                   // -> wr_usta_loop_23.
      JUMP 0x81f2c7;                         // -> wr_usta_fi_24.
.GLOBAL wr_usta_else_22.;
wr_usta_else_22.:
      I12 = 0x81f2c6;                        // return address - 1: wr_usta_rret_25. - 1
      JUMP 0x81f534;                         // -> wr_usta_rt_st_render.
.GLOBAL wr_usta_rret_25.;
wr_usta_rret_25.:
.GLOBAL wr_usta_fi_24.;
wr_usta_fi_24.:
      R9 = DM(0x26fc04);
      R12 = 0x4a0;
      R12 = R9 * R12 (SSI);
      R11 = -0x70000000;
      R12 = R11 + R12;
      I2 = R12;                         // this slot's STRATA voice (area 0)
      DM(37, I5) = R12;
      R0 = DM(0, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x81f315;                   // -> wr_usta_else_26.
      R0 = DM(295, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x81f315;                   // -> wr_usta_else_27.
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
.GLOBAL wr_usta_loop_28.;
wr_usta_loop_28.:
      R6 = DM(I1, M6);
      F7 = MAX(F7, F6);
      F6 = F13 - F6;
      F7 = MAX(F7, F6);
      R10 = R10 - 1;
      IF NE JUMP 0x81f2f9;                   // -> wr_usta_loop_28.
      R12 = 0x3b800000;                 // 0.00390625
      COMP(F7, F12);
      IF LT JUMP 0x81f315;                   // -> wr_usta_else_29.
      R0 = DM(295, I2);
      R12 = 0x40000000;
      R0 = R0 OR R12;
      DM(295, I2) = R0;
.GLOBAL wr_usta_else_29.;
wr_usta_else_29.:
.GLOBAL wr_usta_else_27.;
wr_usta_else_27.:
.GLOBAL wr_usta_else_26.;
wr_usta_else_26.:
      R12 = DM(0x26fc08);
      I12 = R12;
      JUMP (M14, I12);                  // back to the RIFT walk
.GLOBAL wr_usta_rt_st_on.;
wr_usta_rt_st_on.:
      DM(-64, I5) = I12;                // the return address, in its own word
      R12 = -0x6efffde9;
      R13 = -0x8;
      R12 = R12 AND R13;
      DM(14, I5) = R12;
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x26fc90;
      R12 = R11 + R12;
      I1 = R12;
      R0 = R0 - R0;                     // 0
      DM(0, I1) = R0;
      R0 = 0x1;
      DM(0, I2) = R0;
      R0 = DM(65, I5);
      DM(29, I5) = R0;
      R0 = TRUNC F0;
      DM(21, I5) = R0;
      R0 = DM(21, I5);
      R0 = LSHIFT R0 BY 2;
      R12 = -0x6dfffb80;
      R0 = R12 + R0;
      I0 = R0;
      R0 = DM(0, I0);
      R3 = -0x1f;
      R12 = DM(37, I5);
      R11 = 0x80;
      R12 = R11 + R12;
      I1 = R12;
      I12 = 0x81f360;                        // return address - 1: wr_usta_rret_30. - 1
      JUMP 0x821032;                         // -> wr_usta_rt_st_twelve.
.GLOBAL wr_usta_rret_30.;
wr_usta_rret_30.:
      R12 = DM(37, I5);
      R11 = 0x260;
      R12 = R11 + R12;
      I1 = R12;
      I12 = 0x81f36e;                        // return address - 1: wr_usta_rret_31. - 1
      JUMP 0x821032;                         // -> wr_usta_rt_st_twelve.
.GLOBAL wr_usta_rret_31.;
wr_usta_rret_31.:
      R12 = DM(37, I5);
      R11 = 0x290;
      R12 = R11 + R12;
      I1 = R12;
      I12 = 0x81f37c;                        // return address - 1: wr_usta_rret_32. - 1
      JUMP 0x821032;                         // -> wr_usta_rt_st_twelve.
.GLOBAL wr_usta_rret_32.;
wr_usta_rret_32.:
      R12 = DM(37, I5);
      R11 = 0x2c0;
      R12 = R11 + R12;
      I1 = R12;
      I12 = 0x81f38a;                        // return address - 1: wr_usta_rret_33. - 1
      JUMP 0x821032;                         // -> wr_usta_rt_st_twelve.
.GLOBAL wr_usta_rret_33.;
wr_usta_rret_33.:
      R12 = DM(37, I5);
      R11 = 0x2f0;
      R12 = R11 + R12;
      I1 = R12;
      I12 = 0x81f398;                        // return address - 1: wr_usta_rret_34. - 1
      JUMP 0x821032;                         // -> wr_usta_rt_st_twelve.
.GLOBAL wr_usta_rret_34.;
wr_usta_rret_34.:
      R12 = DM(37, I5);
      R11 = 0x320;
      R12 = R11 + R12;
      I4 = R12;
      R8 = DM(14, I5);
      R12 = 0xf0;
      R8 = R8 + R12;
      R4 = -0x18;
      R5 = 0x41300000;                  // 11.0
      R6 = 0xc;
      R7 = 0x6;
      R9 = 0x1;
      R10 = 0xb;
      R13 = 0xc;
      LCNTR = R13, DO wr_usta_hwend_35. UNTIL LCE;
      R1 = LSHIFT R0 BY 13;
      R0 = R0 XOR R1;
      R1 = LSHIFT R0 BY -17;
      R0 = R0 XOR R1;
      R1 = LSHIFT R0 BY 5;
      R0 = R0 XOR R1;
      R1 = LSHIFT R0 BY -8;
      F1 = FLOAT R1 BY R4;
      F1 = F1 * F5;
      R1 = TRUNC F1;
      R11 = R9 + R1;
      COMP(R11, R6);
      IF GE R11 = R11 - R6;
      R12 = R11 + R11;
      COMP(R11, R7);
      IF GE R12 = R12 - R10;
      R12 = LSHIFT R12 BY 2;
      R12 = R8 + R12;
      DM(I4, M6) = F12;
.GLOBAL wr_usta_hwend_35.;
wr_usta_hwend_35.:
      R9 = R9 + 1;
      R12 = DM(37, I5);
      R11 = 0x140;
      R12 = R11 + R12;
      I1 = R12;
      I12 = 0x81f401;                        // return address - 1: wr_usta_rret_36. - 1
      JUMP 0x821032;                         // -> wr_usta_rt_st_twelve.
.GLOBAL wr_usta_rret_36.;
wr_usta_rret_36.:
      DM(6, I2) = R0;
      R12 = DM(37, I5);
      R11 = 0x140;
      R12 = R11 + R12;
      I1 = R12;
      R12 = 0x3f800000;                 // 1.0
      R5 = 0x3f000000;                  // 0.5
      R8 = DM(0, I1);
      F2 = F8 + F12, F8 = DM(1, I1);
      F3 = F2 * F5, F2 = F8 + F12, F8 = DM(2, I1);
      DM(0, I1) = R3;
      F3 = F2 * F5, F2 = F8 + F12, F8 = DM(3, I1);
      DM(1, I1) = R3;
      F3 = F2 * F5, F2 = F8 + F12, F8 = DM(4, I1);
      DM(2, I1) = R3;
      F3 = F2 * F5, F2 = F8 + F12, F8 = DM(5, I1);
      DM(3, I1) = R3;
      F3 = F2 * F5, F2 = F8 + F12, F8 = DM(6, I1);
      DM(4, I1) = R3;
      F3 = F2 * F5, F2 = F8 + F12, F8 = DM(7, I1);
      DM(5, I1) = R3;
      F3 = F2 * F5, F2 = F8 + F12, F8 = DM(8, I1);
      DM(6, I1) = R3;
      F3 = F2 * F5, F2 = F8 + F12, F8 = DM(9, I1);
      DM(7, I1) = R3;
      F3 = F2 * F5, F2 = F8 + F12, F8 = DM(10, I1);
      DM(8, I1) = R3;
      F3 = F2 * F5, F2 = F8 + F12, F8 = DM(11, I1);
      DM(9, I1) = R3;
      F3 = F2 * F5, F2 = F8 + F12;
      DM(10, I1) = R3;
      F3 = F2 * F5, F2 = F8 + F12;
      DM(11, I1) = R3;
      R12 = DM(37, I5);
      I2 = R12;
      R1 = R1 - R1;                     // 0.0
      DM(80, I2) = R1;
      DM(32, I2) = R1;
      DM(152, I2) = R1;
      DM(164, I2) = R1;
      DM(176, I2) = R1;
      DM(188, I2) = R1;
      R12 = -0x6dfffce0;
      I4 = R12;
      R4 = 0x3f800000;                  // 1.0
      R5 = 0x3e2aaaab;                  // 0.1666666716337204
      R12 = DM(37, I5);
      R11 = 0xe0;
      R12 = R11 + R12;
      I1 = R12;
      R13 = 0x6;
      LCNTR = R13, DO wr_usta_hwend_37. UNTIL LCE;
      R3 = DM(12, I4);
      R2 = DM(I4, M6);
      F6 = F1 * F5, DM(12, I1) = F1;
      DM(48, I1) = R3;
      F6 = F6 + F4;
      F1 = F1 + F4, DM(-12, I1) = F6;
.GLOBAL wr_usta_hwend_37.;
wr_usta_hwend_37.:
      R3 = PASS R3, DM(I1, 2) = F2;
      R12 = DM(37, I5);
      R11 = 0xe4;
      R12 = R11 + R12;
      I1 = R12;
      R13 = 0x6;
      LCNTR = R13, DO wr_usta_hwend_38. UNTIL LCE;
      R3 = DM(12, I4);
      R2 = DM(I4, M6);
      F6 = F1 * F5, DM(12, I1) = F1;
      DM(48, I1) = R3;
      F6 = F6 + F4;
      F1 = F1 + F4, DM(-12, I1) = F6;
.GLOBAL wr_usta_hwend_38.;
wr_usta_hwend_38.:
      R3 = PASS R3, DM(I1, 2) = F2;
      R1 = R1 - R1;                     // 0.0
      R2 = 0x3f800000;                  // 1.0
      R12 = DM(37, I5);
      R11 = 0x1d0;
      R12 = R11 + R12;
      I1 = R12;
      R13 = 0x12;
      LCNTR = R13, DO wr_usta_hwend_39. UNTIL LCE;
      DM(I1, M6) = F1;
.GLOBAL wr_usta_hwend_39.;
wr_usta_hwend_39.:
      DM(I1, M6) = F1;
      R12 = DM(37, I5);
      R11 = 0x50;
      R12 = R11 + R12;
      I1 = R12;
      R13 = 0x6;
      LCNTR = R13, DO wr_usta_hwend_40. UNTIL LCE;
      DM(I1, M6) = F1;
.GLOBAL wr_usta_hwend_40.;
wr_usta_hwend_40.:
      DM(I1, M6) = F1;
      R12 = DM(37, I5);
      R11 = 0x170;
      R12 = R11 + R12;
      I1 = R12;
      R13 = 0x6;
      LCNTR = R13, DO wr_usta_hwend_41. UNTIL LCE;
      DM(I1, M6) = F2;
.GLOBAL wr_usta_hwend_41.;
wr_usta_hwend_41.:
      DM(I1, M6) = F2;
      R0 = R0 - R0;                     // 0.0
      DM(11, I2) = R0;
      DM(12, I2) = R0;
      DM(13, I2) = R0;
      DM(14, I2) = R0;
      DM(15, I2) = R0;
      DM(16, I2) = R0;
      DM(17, I2) = R0;
      DM(18, I2) = R0;
      DM(7, I2) = R0;
      DM(8, I2) = R0;
      R0 = 0x3f800000;                  // 1.0
      DM(9, I2) = R0;
      R9 = DM(0x26fc04);
      R10 = R9 + R9;
      R12 = 0x25c4c0;
      R0 = R12 + R10;
      I12 = 0x81f51e;                        // return address - 1: wr_usta_ret_42. - 1
      JUMP 0x82119a;                         // -> wr_usta_sub_half.
.GLOBAL wr_usta_ret_42.;
wr_usta_ret_42.:
      R4 = PASS R0;
      R4 = LSHIFT R4 BY -8;
      R12 = 0x7f;
      R4 = MIN(R4, R12);
      R12 = R12 - R12;                  // 0
      F4 = FLOAT R4 BY R12;
      R5 = 0x3c010204;                  // 0.007874015718698502
      F4 = F4 * F5;
      DM(10, I2) = R4;
      I12 = DM(-64, I5);
      JUMP (M14, I12);
.GLOBAL wr_usta_rt_st_render.;
wr_usta_rt_st_render.:
      DM(-63, I5) = I12;                // the return address, in its own word
      R12 = -0x6efffde9;
      R13 = -0x8;
      R12 = R12 AND R13;
      DM(14, I5) = R12;
      R0 = DM(44, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = 0x40e00000;                  // 7.0
      F0 = F0 * F1;
      DM(10, I5) = R0;
      DM(29, I5) = R0;
      R0 = TRUNC F0;
      DM(-15, I5) = R0;
      R0 = DM(-15, I5);
      R12 = 0x6;
      R0 = MIN(R0, R12);
      DM(-15, I5) = R0;
      R0 = DM(-15, I5);
      F1 = FLOAT R0;
      DM(-24, I5) = R1;
      R0 = DM(10, I5);
      R1 = DM(-24, I5);
      F0 = F0 - F1;
      DM(-22, I5) = R0;
      R0 = DM(-15, I5);
      R12 = 0x4;
      R0 = R0 * R12 (SSI);
      R12 = -0x6dfffd00;
      R12 = R12 + R0;
      I0 = R12;
      R0 = DM(1, I0);
      R1 = DM(0, I0);
      F0 = F0 - F1;
      R1 = DM(-22, I5);
      F0 = F0 * F1;
      R1 = DM(0, I0);
      F0 = F1 + F0;
      DM(31, I5) = R0;
      R0 = DM(-15, I5);
      R12 = 0x30;
      R0 = R0 * R12 (SSI);
      R12 = -0x6dfffe80;
      R12 = R12 + R0;
      DM(3, I5) = R12;
      R0 = DM(45, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = 0x3f8ccccd;                  // 1.100000023841858
      F0 = F0 * F1;
      R1 = 0x3f000000;                  // 0.5
      F0 = F1 + F0;
      DM(23, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(1, I5) = R0;
      R0 = DM(52, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x81f5aa;                   // -> wr_usta_else_43.
      R0 = 0x1;
      DM(1, I5) = R0;
.GLOBAL wr_usta_else_43.;
wr_usta_else_43.:
      R0 = DM(63, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x81f5e8;                   // -> wr_usta_else_44.
      R0 = 0x1;
      DM(1, I5) = R0;
      R0 = DM(63, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = 0x40c00000;                  // 6.0
      F0 = F0 * F1;
      I12 = 0x81f5c4;                        // return address - 1: wr_usta_ret_45. - 1
      JUMP 0x8211b2;                         // -> wr_usta_sub_o_exp2.
.GLOBAL wr_usta_ret_45.;
wr_usta_ret_45.:
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 - F1;
      R1 = 0x3d4ccccd;                  // 0.05000000074505806
      F0 = F0 * F1;
      DM(11, I5) = R0;
      R1 = 0x3a2ec33e;                  // 0.0006666666595265269
      F0 = F0 * F1;
      R1 = DM(8, I2);
      F0 = F1 + F0;
      DM(8, I2) = R0;
      R1 = 0x40800000;                  // 4.0
      COMP(F0, F1);
      IF LT JUMP 0x81f5e8;                   // -> wr_usta_else_46.
      R0 = DM(8, I2);
      R1 = 0x40800000;                  // 4.0
      F0 = F0 - F1;
      DM(8, I2) = R0;
.GLOBAL wr_usta_else_46.;
wr_usta_else_46.:
.GLOBAL wr_usta_else_44.;
wr_usta_else_44.:
      R0 = DM(1, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81f63e;                   // -> wr_usta_else_47.
      R0 = DM(52, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = 0x40400000;                  // 3.0
      F0 = F0 * F1;
      R1 = DM(8, I2);
      F0 = F0 + F1;
      DM(2, I5) = R0;
      R1 = 0x40800000;                  // 4.0
      COMP(F0, F1);
      IF LT JUMP 0x81f60c;                   // -> wr_usta_else_48.
      R0 = DM(2, I5);
      R1 = 0x40800000;                  // 4.0
      F0 = F0 - F1;
      DM(2, I5) = R0;
.GLOBAL wr_usta_else_48.;
wr_usta_else_48.:
      R0 = DM(2, I5);
      DM(29, I5) = R0;
      R0 = TRUNC F0;
      DM(-4, I5) = R0;
      R0 = DM(-4, I5);
      F1 = FLOAT R0;
      DM(-24, I5) = R1;
      R0 = DM(2, I5);
      R1 = DM(-24, I5);
      F0 = F0 - F1;
      DM(0, I5) = R0;
      R0 = DM(-4, I5);
      R12 = 0x1;
      R1 = R12 + R0;
      R12 = 0x3;
      R1 = R1 AND R12;
      R12 = 0x30;
      R0 = R0 * R12 (SSI);
      R12 = 0x260;
      R0 = R12 + R0;
      DM(-3, I5) = R0;
      R12 = 0x30;
      R1 = R1 * R12 (SSI);
      R12 = 0x260;
      R1 = R12 + R1;
      DM(-1, I5) = R1;
.GLOBAL wr_usta_else_47.;
wr_usta_else_47.:
      R0 = DM(57, I5);
      R1 = 0x42800000;                  // 64.0
      F0 = F0 - F1;
      R1 = 0x3c820821;                  // 0.01587301678955555
      F0 = F0 * F1;
      R1 = -0x40800000;                 // -1.0
      F0 = MAX(F0, F1);
      DM(38, I5) = R0;
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GE JUMP 0x81f660;                   // -> wr_usta_else_49.
      R0 = R0 - R0;                     // 0.0
      R1 = DM(38, I5);
      F0 = F0 - F1;
      DM(6, I5) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(9, I5) = R0;
      JUMP 0x81f66b;                         // -> wr_usta_fi_50.
.GLOBAL wr_usta_else_49.;
wr_usta_else_49.:
      R0 = R0 - R0;                     // 0.0
      DM(6, I5) = R0;
      R0 = 0x3df5c28f;                  // 0.11999999731779099
      R1 = DM(38, I5);
      F0 = F0 * F1;
      DM(9, I5) = R0;
.GLOBAL wr_usta_fi_50.;
wr_usta_fi_50.:
      R0 = DM(49, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = DM(49, I5);
      R2 = 0x3c010204;                  // 0.007874015718698502
      F1 = F1 * F2;
      F0 = F0 * F1;
      DM(34, I5) = R0;
      R0 = DM(64, I5);
      R1 = 0x42800000;                  // 64.0
      F0 = F0 - F1;
      R1 = 0x3c820821;                  // 0.01587301678955555
      F0 = F0 * F1;
      R1 = -0x40800000;                 // -1.0
      F0 = MAX(F0, F1);
      DM(18, I5) = R0;
      R0 = DM(34, I5);
      DM(17, I5) = R0;
      R0 = DM(18, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GE JUMP 0x81f6ab;                   // -> wr_usta_else_51.
      R0 = R0 - R0;                     // 0.0
      R1 = DM(18, I5);
      F0 = F0 - F1;
      R1 = 0x3f19999a;                  // 0.6000000238418579
      R2 = DM(9, I2);
      F1 = F1 * F2;
      F0 = F0 * F1;
      R1 = DM(34, I5);
      F0 = F1 + F0;
      DM(17, I5) = R0;
      JUMP 0x81f6c7;                         // -> wr_usta_fi_52.
.GLOBAL wr_usta_else_51.;
wr_usta_else_51.:
      R0 = DM(18, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x81f6c7;                   // -> wr_usta_else_53.
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(9, I2);
      F0 = F0 - F1;
      R1 = 0x3f19999a;                  // 0.6000000238418579
      F0 = F1 * F0;
      R1 = DM(18, I5);
      F0 = F1 * F0;
      R1 = DM(34, I5);
      F0 = F1 + F0;
      DM(17, I5) = R0;
.GLOBAL wr_usta_else_53.;
wr_usta_else_53.:
.GLOBAL wr_usta_fi_52.;
wr_usta_fi_52.:
      R0 = 0x3d75c28f;                  // 0.05999999865889549
      R1 = DM(17, I5);
      F0 = F0 * F1;
      DM(39, I5) = R0;
      R0 = DM(54, I5);
      R1 = 0x42800000;                  // 64.0
      F0 = F0 - F1;
      R1 = 0x3c820821;                  // 0.01587301678955555
      F0 = F0 * F1;
      R1 = -0x40800000;                 // -1.0
      F0 = MAX(F0, F1);
      R1 = 0x41c00000;                  // 24.0
      F0 = F0 * F1;
      R1 = DM(5, I5);
      F0 = F1 + F0;
      R1 = 0x428a0000;                  // 69.0
      F0 = F0 - F1;
      R1 = 0x3daaaaab;                  // 0.0833333358168602
      F0 = F0 * F1;
      I12 = 0x81f6f3;                        // return address - 1: wr_usta_ret_54. - 1
      JUMP 0x8211b2;                         // -> wr_usta_sub_o_exp2.
.GLOBAL wr_usta_ret_54.;
wr_usta_ret_54.:
      R1 = 0x43dc0000;                  // 440.0
      F0 = F1 * F0;
      DM(-30, I5) = R0;
      R0 = DM(55, I5);
      R1 = 0x42800000;                  // 64.0
      F0 = F0 - F1;
      R1 = 0x3c820821;                  // 0.01587301678955555
      F0 = F0 * F1;
      R1 = -0x40800000;                 // -1.0
      F0 = MAX(F0, F1);
      R1 = 0x43960000;                  // 300.0
      F0 = F0 * F1;
      DM(20, I5) = R0;
      R0 = DM(10, I2);
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 - F1;
      R1 = DM(67, I5);
      R2 = 0x42800000;                  // 64.0
      F1 = F1 - F2;
      R2 = 0x3c820821;                  // 0.01587301678955555
      F1 = F1 * F2;
      R2 = -0x40800000;                 // -1.0
      F1 = MAX(F1, F2);
      F0 = F0 * F1;
      R1 = 0x40000000;                  // 2.0
      F0 = F0 * F1;
      DM(36, I5) = R0;
      R0 = DM(47, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = 0x4019999a;                  // 2.4000000953674316
      F0 = F1 * F0;
      R1 = 0x400ccccd;                  // 2.200000047683716
      F0 = F1 - F0;
      R1 = DM(36, I5);
      F0 = F0 - F1;
      DM(-2, I5) = R0;
      R1 = -0x41000000;                 // -0.5
      COMP(F0, F1);
      IF GE JUMP 0x81f74e;                   // -> wr_usta_else_55.
      R0 = -0x41000000;                 // -0.5
      DM(-2, I5) = R0;
.GLOBAL wr_usta_else_55.;
wr_usta_else_55.:
      R0 = R0 - R0;                     // 0.0
      R1 = DM(-2, I5);
      F0 = F0 - F1;
      DM(4, I5) = R0;
      R0 = DM(46, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = 0x41300000;                  // 11.0
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      DM(-35, I5) = R0;
      R0 = DM(56, I5);
      R1 = 0x42800000;                  // 64.0
      F0 = F0 - F1;
      R1 = 0x3c820821;                  // 0.01587301678955555
      F0 = F0 * F1;
      R1 = -0x40800000;                 // -1.0
      F0 = MAX(F0, F1);
      DM(38, I5) = R0;
      R1 = 0x3fc00000;                  // 1.5
      F0 = F0 * F1;
      F0 = F1 + F0;
      DM(-23, I5) = R0;
      R0 = DM(38, I5);
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      R1 = 0x3f4ccccd;                  // 0.800000011920929
      F0 = F0 * F1;
      DM(-20, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(-20, I5);
      F0 = F0 - F1;
      DM(-19, I5) = R0;
      R0 = DM(-20, I5);
      R1 = 0x40200000;                  // 2.5
      F0 = F0 * F1;
      DM(-18, I5) = R0;
      R0 = DM(60, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = DM(60, I5);
      R2 = 0x3c010204;                  // 0.007874015718698502
      F1 = F1 * F2;
      F0 = F0 * F1;
      R1 = 0x40400000;                  // 3.0
      F0 = F1 * F0;
      R1 = 0x3b03126f;                  // 0.0020000000949949026
      F0 = F1 + F0;
      DM(-53, I5) = R0;
      I12 = 0x81f7b8;                        // return address - 1: wr_usta_ret_56. - 1
      JUMP 0x821202;                         // -> wr_usta_sub_recip.
.GLOBAL wr_usta_ret_56.;
wr_usta_ret_56.:
      DM(-13, I5) = R0;
      R0 = DM(62, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = DM(62, I5);
      R2 = 0x3c010204;                  // 0.007874015718698502
      F1 = F1 * F2;
      F0 = F0 * F1;
      R1 = 0x40400000;                  // 3.0
      F0 = F0 * F1;
      DM(22, I5) = R0;
      R0 = DM(61, I5);
      R1 = 0x42fe0000;                  // 127.0
      COMP(F0, F1);
      IF GE JUMP 0x81f7ee;                   // -> wr_usta_else_57.
      R0 = DM(61, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = 0x4103a92a;                  // 8.228799819946289
      F0 = F0 * F1;
      I12 = 0x81f7e6;                        // return address - 1: wr_usta_ret_58. - 1
      JUMP 0x8211b2;                         // -> wr_usta_sub_o_exp2.
.GLOBAL wr_usta_ret_58.;
wr_usta_ret_58.:
      R1 = 0x3da3d70a;                  // 0.07999999821186066
      F0 = F1 * F0;
      DM(25, I5) = R0;
.GLOBAL wr_usta_else_57.;
wr_usta_else_57.:
      R0 = DM(50, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x81f82f;                   // -> wr_usta_else_59.
      R0 = DM(50, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      DM(-32, I5) = R0;
      R1 = 0x3f59999a;                  // 0.8500000238418579
      F0 = F0 * F1;
      DM(30, I5) = R0;
      R0 = 0x42700000;                  // 60.0
      R1 = DM(-32, I5);
      F0 = F0 * F1;
      R1 = 0x40800000;                  // 4.0
      F0 = F1 + F0;
      R1 = DM(7, I2);
      F0 = F1 * F0;
      DM(29, I5) = R0;
      R0 = TRUNC F0;
      DM(-44, I5) = R0;
      R0 = DM(-44, I5);
      R12 = 0x3f;
      R0 = R0 AND R12;
      R0 = LSHIFT R0 BY 2;
      R12 = -0x6dfffc80;
      R0 = R12 + R0;
      I0 = R0;
      R1 = DM(0, I0);
      R0 = DM(6, I2);
      R1 = R0 XOR R1;
      DM(-42, I5) = R1;
.GLOBAL wr_usta_else_59.;
wr_usta_else_59.:
      R12 = DM(14, I5);
      R11 = 0x80;
      R12 = R11 + R12;
      I0 = R12;
      R12 = DM(14, I5);
      R11 = 0x180;
      R12 = R11 + R12;
      I3 = R12;
      R0 = DM(-22, I5);
      DM(2, I3) = R0;
      R0 = DM(23, I5);
      DM(3, I3) = R0;
      R12 = DM(3, I5);
      I1 = R12;
      R1 = DM(2, I3);
      R3 = DM(3, I3);
      F0 = DM(12, I1);
      F4 = DM(0, I1);
      F0 = F0 - F4;
      F0 = F0 * F1;
      F2 = F4 + F0, F0 = DM(13, I1);
      F2 = F2 * F3, F4 = DM(1, I1);
      F0 = F0 - F4, DM(16, I0) = F2;
      F0 = F0 * F1;
      F2 = F4 + F0, F0 = DM(14, I1);
      F2 = F2 * F3, F4 = DM(2, I1);
      F0 = F0 - F4, DM(18, I0) = F2;
      F0 = F0 * F1;
      F2 = F4 + F0, F0 = DM(15, I1);
      F2 = F2 * F3, F4 = DM(3, I1);
      F0 = F0 - F4, DM(20, I0) = F2;
      F0 = F0 * F1;
      F2 = F4 + F0, F0 = DM(16, I1);
      F2 = F2 * F3, F4 = DM(4, I1);
      F0 = F0 - F4, DM(22, I0) = F2;
      F0 = F0 * F1;
      F2 = F4 + F0, F0 = DM(17, I1);
      F2 = F2 * F3, F4 = DM(5, I1);
      F0 = F0 - F4, DM(24, I0) = F2;
      F0 = F0 * F1;
      F2 = F4 + F0, F0 = DM(18, I1);
      F2 = F2 * F3, F4 = DM(6, I1);
      F0 = F0 - F4, DM(26, I0) = F2;
      F0 = F0 * F1;
      F2 = F4 + F0, F0 = DM(19, I1);
      F2 = F2 * F3, F4 = DM(7, I1);
      F0 = F0 - F4, DM(17, I0) = F2;
      F0 = F0 * F1;
      F2 = F4 + F0, F0 = DM(20, I1);
      F2 = F2 * F3, F4 = DM(8, I1);
      F0 = F0 - F4, DM(19, I0) = F2;
      F0 = F0 * F1;
      F2 = F4 + F0, F0 = DM(21, I1);
      F2 = F2 * F3, F4 = DM(9, I1);
      F0 = F0 - F4, DM(21, I0) = F2;
      F0 = F0 * F1;
      F2 = F4 + F0, F0 = DM(22, I1);
      F2 = F2 * F3, F4 = DM(10, I1);
      F0 = F0 - F4, DM(23, I0) = F2;
      F0 = F0 * F1;
      F2 = F4 + F0, F0 = DM(23, I1);
      F2 = F2 * F3, F4 = DM(11, I1);
      F0 = F0 - F4, DM(25, I0) = F2;
      F0 = F0 * F1;
      F2 = F4 + F0;
      F2 = F2 * F3;
      DM(27, I0) = F2;
      R0 = DM(0, I5);
      DM(30, I3) = R0;
      DM(31, I3) = R0;
      R0 = DM(1, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81f955;                   // -> wr_usta_else_60.
      R0 = 0x3da3d70a;                  // 0.07999999821186066
      DM(2, I3) = R0;
      DM(3, I3) = R0;
      R12 = DM(37, I5);
      R11 = DM(-3, I5);
      R12 = R11 + R12;
      I1 = R12;
      R12 = DM(37, I5);
      R11 = DM(-1, I5);
      R12 = R11 + R12;
      I2 = R12;
      BIT SET MODE1 0x200000;
      NOP;
      R1 = DM(30, I3);
      F8 = DM(0, I2);
      F12 = DM(0, I1);
      F0 = F8 - F12;
      F0 = F0 * F1, F3 = DM(2, I3);
      F0 = F12 + F0, F2 = DM(16, I0);
      F0 = F0 * F3, F8 = DM(2, I2);
      F0 = F2 + F0, F12 = DM(2, I1);
      F0 = F8 - F12, DM(16, I0) = F0;
      F0 = F0 * F1, F3 = DM(2, I3);
      F0 = F12 + F0, F2 = DM(18, I0);
      F0 = F0 * F3, F8 = DM(4, I2);
      F0 = F2 + F0, F12 = DM(4, I1);
      F0 = F8 - F12, DM(18, I0) = F0;
      F0 = F0 * F1, F3 = DM(2, I3);
      F0 = F12 + F0, F2 = DM(20, I0);
      F0 = F0 * F3, F8 = DM(6, I2);
      F0 = F2 + F0, F12 = DM(6, I1);
      F0 = F8 - F12, DM(20, I0) = F0;
      F0 = F0 * F1, F3 = DM(2, I3);
      F0 = F12 + F0, F2 = DM(22, I0);
      F0 = F0 * F3, F8 = DM(8, I2);
      F0 = F2 + F0, F12 = DM(8, I1);
      F0 = F8 - F12, DM(22, I0) = F0;
      F0 = F0 * F1, F3 = DM(2, I3);
      F0 = F12 + F0, F2 = DM(24, I0);
      F0 = F0 * F3, F8 = DM(10, I2);
      F0 = F2 + F0, F12 = DM(10, I1);
      F0 = F8 - F12, DM(24, I0) = F0;
      F0 = F0 * F1, F3 = DM(2, I3);
      F0 = F12 + F0, F2 = DM(26, I0);
      F0 = F0 * F3;
      F0 = F2 + F0;
      DM(26, I0) = F0;
      BIT CLR MODE1 0x200000;
      NOP;
      R12 = DM(37, I5);
      I2 = R12;
.GLOBAL wr_usta_else_60.;
wr_usta_else_60.:
      R0 = DM(4, I2);
      R1 = LSHIFT R0 BY 13;
      R0 = R0 XOR R1;
      R1 = LSHIFT R0 BY -17;
      R0 = R0 XOR R1;
      R1 = LSHIFT R0 BY 5;
      R0 = R0 XOR R1;
      F2 = FLOAT R0;
      R1 = LSHIFT R0 BY 13;
      R0 = R0 XOR R1;
      R1 = LSHIFT R0 BY -17;
      R0 = R0 XOR R1;
      R1 = LSHIFT R0 BY 5;
      R0 = R0 XOR R1;
      F2 = FLOAT R0;
      R1 = LSHIFT R0 BY 13;
      R0 = R0 XOR R1, DM(-8, I3) = F2;
      R1 = LSHIFT R0 BY -17;
      R0 = R0 XOR R1;
      R1 = LSHIFT R0 BY 5;
      R0 = R0 XOR R1;
      F2 = FLOAT R0;
      R1 = LSHIFT R0 BY 13;
      R0 = R0 XOR R1, DM(-6, I3) = F2;
      R1 = LSHIFT R0 BY -17;
      R0 = R0 XOR R1;
      R1 = LSHIFT R0 BY 5;
      R0 = R0 XOR R1;
      F2 = FLOAT R0;
      R1 = LSHIFT R0 BY 13;
      R0 = R0 XOR R1, DM(-4, I3) = F2;
      R1 = LSHIFT R0 BY -17;
      R0 = R0 XOR R1;
      R1 = LSHIFT R0 BY 5;
      R0 = R0 XOR R1;
      F2 = FLOAT R0;
      R1 = LSHIFT R0 BY 13;
      R0 = R0 XOR R1, DM(-2, I3) = F2;
      R1 = LSHIFT R0 BY -17;
      R0 = R0 XOR R1;
      R1 = LSHIFT R0 BY 5;
      R0 = R0 XOR R1;
      F2 = FLOAT R0;
      R1 = LSHIFT R0 BY 13;
      R0 = R0 XOR R1, DM(0, I3) = F2;
      R1 = LSHIFT R0 BY -17;
      R0 = R0 XOR R1;
      R1 = LSHIFT R0 BY 5;
      R0 = R0 XOR R1;
      F2 = FLOAT R0;
      R1 = LSHIFT R0 BY 13;
      R0 = R0 XOR R1, DM(-9, I3) = F2;
      R1 = LSHIFT R0 BY -17;
      R0 = R0 XOR R1;
      R1 = LSHIFT R0 BY 5;
      R0 = R0 XOR R1;
      F2 = FLOAT R0;
      R1 = LSHIFT R0 BY 13;
      R0 = R0 XOR R1, DM(-7, I3) = F2;
      R1 = LSHIFT R0 BY -17;
      R0 = R0 XOR R1;
      R1 = LSHIFT R0 BY 5;
      R0 = R0 XOR R1;
      F2 = FLOAT R0;
      R1 = LSHIFT R0 BY 13;
      R0 = R0 XOR R1, DM(-5, I3) = F2;
      R1 = LSHIFT R0 BY -17;
      R0 = R0 XOR R1;
      R1 = LSHIFT R0 BY 5;
      R0 = R0 XOR R1;
      F2 = FLOAT R0;
      R1 = LSHIFT R0 BY 13;
      R0 = R0 XOR R1, DM(-3, I3) = F2;
      R1 = LSHIFT R0 BY -17;
      R0 = R0 XOR R1;
      R1 = LSHIFT R0 BY 5;
      R0 = R0 XOR R1;
      F2 = FLOAT R0;
      R1 = LSHIFT R0 BY 13;
      R0 = R0 XOR R1, DM(-1, I3) = F2;
      R1 = LSHIFT R0 BY -17;
      R0 = R0 XOR R1;
      R1 = LSHIFT R0 BY 5;
      R0 = R0 XOR R1;
      F2 = FLOAT R0;
      DM(1, I3) = R2;
      DM(4, I2) = R0;
      R2 = R2 - R2;                     // 0.0
      DM(-10, I3) = R2;
      R12 = DM(14, I5);
      R11 = 0x280;
      R12 = R11 + R12;
      I1 = R12;
      R0 = 0x396566fb;                  // 0.00021877505059819669
      DM(2, I3) = R0;
      DM(3, I3) = R0;
      R0 = 0x3aa25ea2;                  // 0.0012387821916490793
      DM(4, I3) = R0;
      DM(5, I3) = R0;
      R0 = 0x3c1eac13;                  // 0.009684580378234386
      DM(6, I3) = R0;
      DM(7, I3) = R0;
      R0 = 0x3d633f72;                  // 0.05548042804002762
      DM(8, I3) = R0;
      DM(9, I3) = R0;
      R0 = 0x3e75fefc;                  // 0.2402305006980896
      DM(10, I3) = R0;
      DM(11, I3) = R0;
      R0 = 0x3f317214;                  // 0.6931469440460205
      DM(12, I3) = R0;
      DM(13, I3) = R0;
      R0 = 0x3f800000;                  // 1.0
      DM(14, I3) = R0;
      DM(15, I3) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(16, I3) = R0;
      DM(17, I3) = R0;
      R0 = 0x3ee66666;                  // 0.44999998807907104
      DM(24, I3) = R0;
      DM(25, I3) = R0;
      R0 = 0x3d000000;                  // 0.03125
      DM(26, I3) = R0;
      DM(27, I3) = R0;
      R0 = 0x30000000;                  // 4.656612873077393e-10
      DM(-32, I1) = R0;
      DM(-31, I1) = R0;
      R0 = 0x3ca3d70a;                  // 0.019999999552965164
      DM(-30, I1) = R0;
      DM(-29, I1) = R0;
      R0 = 0x3f7eb852;                  // 0.9950000047683716
      DM(-28, I1) = R0;
      DM(-27, I1) = R0;
      R0 = 0x37aec33e;                  // 2.0833333110203966e-05
      DM(-12, I1) = R0;
      DM(-11, I1) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(-24, I1) = R0;
      DM(-23, I1) = R0;
      DM(-14, I1) = R0;
      DM(-13, I1) = R0;
      R0 = -0x3fc75c29;                 // -2.884999990463257
      DM(2, I1) = R0;
      DM(3, I1) = R0;
      R0 = -0x3d040000;                 // -126.0
      DM(4, I1) = R0;
      DM(5, I1) = R0;
      R0 = 0x4c800000;                  // 67108864.0
      DM(6, I1) = R0;
      DM(7, I1) = R0;
      R0 = DM(22, I5);
      DM(20, I3) = R0;
      DM(21, I3) = R0;
      R0 = DM(-13, I5);
      DM(22, I3) = R0;
      DM(23, I3) = R0;
      R0 = DM(9, I5);
      DM(-22, I1) = R0;
      DM(-21, I1) = R0;
      R0 = DM(39, I5);
      DM(-20, I1) = R0;
      DM(-19, I1) = R0;
      R0 = DM(-30, I5);
      DM(-18, I1) = R0;
      DM(-17, I1) = R0;
      R0 = DM(20, I5);
      DM(-16, I1) = R0;
      DM(-15, I1) = R0;
      DM(-13, I1) = R0;
      R0 = DM(6, I5);
      DM(-26, I1) = R0;
      DM(-25, I1) = R0;
      DM(-23, I1) = R0;
      R0 = DM(4, I5);
      DM(-8, I1) = R0;
      DM(-7, I1) = R0;
      R0 = DM(-35, I5);
      DM(-6, I1) = R0;
      DM(-5, I1) = R0;
      R0 = DM(-23, I5);
      DM(-4, I1) = R0;
      DM(-3, I1) = R0;
      R0 = DM(-19, I5);
      DM(-2, I1) = R0;
      DM(-1, I1) = R0;
      R0 = DM(-18, I5);
      DM(0, I1) = R0;
      DM(1, I1) = R0;
      R0 = DM(7, I2);
      DM(18, I3) = R0;
      DM(19, I3) = R0;
      R12 = DM(37, I5);
      R11 = 0xd0;
      R12 = R11 + R12;
      I2 = R12;
      BIT SET MODE1 0x200000;
      NOP;
      R8 = DM(-32, I1);
      R2 = DM(-30, I1);
      R3 = DM(-28, I1);
      R6 = DM(-20, I1);
      F1 = DM(-10, I3);
      F9 = DM(4, I2);
      F0 = DM(-32, I2);
      F4 = F1 * F8;
      NOP;
      F4 = F2 * F4, F12 = DM(16, I0);
      NOP;
      F4 = F0 + F4;
      F0 = F3 * F4, F10 = DM(-24, I1);
      F13 = F9 - F12;
      F0 = F0 * F6, DM(-32, I2) = F0;
      NOP;
      F9 = F13 * F10, F5 = DM(-22, I1);
      F12 = F9 + F12, F1 = DM(-20, I2);
      F9 = F1 * F5;
      F12 = F9 + F12, F5 = DM(-8, I2);
      F9 = F0 * F5;
      F10 = F9 + F12, F15 = DM(6, I3);
      R5 = TRUNC F10;
      F12 = FLOAT R5;
      DM(-22, I3) = F10;
      F11 = F10 - F12;
      R0 = LSHIFT R11 BY -31;
      R5 = R5 - R0;
      F1 = DM(-8, I3);
      F9 = DM(6, I2);
      F13 = FLOAT R5, F0 = DM(-30, I2);
      F4 = F1 * F8;
      NOP;
      F4 = F2 * F4, F12 = DM(18, I0);
      NOP;
      F4 = F0 + F4, F1 = DM(2, I3);
      F0 = F3 * F4, F4 = F10 - F13, F10 = DM(-26, I1);
      F14 = F1 * F4, F13 = F9 - F12, F9 = DM(4, I3);
      F0 = F0 * F6, F1 = F9 + F14, DM(-30, I2) = F0;
      R14 = LSHIFT R5 BY 23;
      F9 = F13 * F10, F5 = DM(-22, I1);
      F9 = F1 * F4, F12 = F9 + F12, F1 = DM(-18, I2);
      F9 = F1 * F5, F1 = F9 + F15, F13 = DM(8, I3);
      F9 = F1 * F4, F12 = F9 + F12, F5 = DM(-6, I2);
      F9 = F0 * F5, F0 = F9 + F13, F11 = DM(10, I3);
      F13 = F0 * F4, F10 = F9 + F12, F15 = DM(6, I3);
      R5 = TRUNC F10;
      F12 = FLOAT R5;
      F0 = F11 + F13, DM(-20, I3) = F10;
      F7 = F0 * F4, F11 = F10 - F12, F12 = DM(14, I3);
      R0 = LSHIFT R11 BY -31;
      R5 = R5 - R0, F0 = DM(12, I3);
      F0 = F7 + F0, F1 = DM(-6, I3);
      F11 = F0 * F4, F9 = DM(8, I2);
      F13 = FLOAT R5, F0 = DM(-28, I2);
      F4 = F1 * F8;
      F7 = F11 + F12;
      F4 = F2 * F4, F12 = DM(20, I0);
      R7 = R14 + R7;
      F4 = F0 + F4, F1 = DM(2, I3);
      F0 = F3 * F4, F4 = F10 - F13, F10 = DM(-26, I1);
      F14 = F1 * F4, F13 = F9 - F12, F9 = DM(4, I3);
      F0 = F0 * F6, F1 = F9 + F14, DM(-28, I2) = F0;
      R14 = LSHIFT R5 BY 23;
      F9 = F13 * F10, F5 = DM(-22, I1);
      F9 = F1 * F4, F12 = F9 + F12, F1 = DM(-16, I2);
      F9 = F1 * F5, F1 = F9 + F15, F13 = DM(8, I3);
      F9 = F1 * F4, F12 = F9 + F12, F5 = DM(-4, I2);
      F9 = F0 * F5, F0 = F9 + F13, F11 = DM(10, I3);
      F13 = F0 * F4, F10 = F9 + F12, F15 = DM(6, I3);
      R5 = TRUNC F10, F9 = DM(-14, I1);
      F12 = FLOAT R5, F0 = DM(-18, I1);
      F13 = F0 * F7, F0 = F11 + F13, DM(-18, I3) = F10;
      F7 = F0 * F4, F11 = F10 - F12, F12 = DM(14, I3);
      R0 = LSHIFT R11 BY -31;
      R5 = R5 - R0, F0 = DM(12, I3);
      F0 = F7 + F0, F1 = DM(-4, I3);
      F11 = F0 * F4, F7 = F9 + F13, F9 = DM(10, I2);
      F13 = FLOAT R5, F0 = DM(-26, I2);
      F4 = F1 * F8, F1 = DM(-12, I1);
      F12 = F1 * F7, F7 = F11 + F12, F11 = DM(16, I3);
      F4 = F2 * F4, F11 = MAX(F11, F12), F12 = DM(22, I0);
      R7 = R14 + R7, DM(-8, I0) = F11;
      F4 = F0 + F4, F1 = DM(2, I3);
      F0 = F3 * F4, F4 = F10 - F13, F10 = DM(-26, I1);
      F14 = F1 * F4, F13 = F9 - F12, F9 = DM(4, I3);
      F0 = F0 * F6, F1 = F9 + F14, DM(-26, I2) = F0;
      R14 = LSHIFT R5 BY 23;
      F9 = F13 * F10, F5 = DM(-22, I1);
      F9 = F1 * F4, F12 = F9 + F12, F1 = DM(-14, I2);
      F9 = F1 * F5, F1 = F9 + F15, F13 = DM(8, I3);
      F9 = F1 * F4, F12 = F9 + F12, F5 = DM(-2, I2);
      F9 = F0 * F5, F0 = F9 + F13, F11 = DM(10, I3);
      F13 = F0 * F4, F10 = F9 + F12, F15 = DM(6, I3);
      R5 = TRUNC F10, F9 = DM(-16, I1);
      F12 = FLOAT R5, F0 = DM(-18, I1);
      F13 = F0 * F7, F0 = F11 + F13, DM(-16, I3) = F10;
      F7 = F0 * F4, F11 = F10 - F12, F12 = DM(14, I3);
      R0 = LSHIFT R11 BY -31;
      R5 = R5 - R0, F0 = DM(12, I3);
      F0 = F7 + F0, F1 = DM(-2, I3);
      F11 = F0 * F4, F7 = F9 + F13, F9 = DM(12, I2);
      F13 = FLOAT R5, F0 = DM(-24, I2);
      F4 = F1 * F8, F1 = DM(-12, I1);
      F12 = F1 * F7, F7 = F11 + F12, F11 = DM(16, I3);
      F4 = F2 * F4, F11 = MAX(F11, F12), F12 = DM(24, I0);
      R7 = R14 + R7, DM(-6, I0) = F11;
      F4 = F0 + F4, F1 = DM(2, I3);
      F0 = F3 * F4, F4 = F10 - F13, F10 = DM(-26, I1);
      F14 = F1 * F4, F13 = F9 - F12, F9 = DM(4, I3);
      F0 = F0 * F6, F1 = F9 + F14, DM(-24, I2) = F0;
      R14 = LSHIFT R5 BY 23;
      F9 = F13 * F10, F5 = DM(-22, I1);
      F9 = F1 * F4, F12 = F9 + F12, F1 = DM(-12, I2);
      F9 = F1 * F5, F1 = F9 + F15, F13 = DM(8, I3);
      F9 = F1 * F4, F12 = F9 + F12, F5 = DM(0, I2);
      F9 = F0 * F5, F0 = F9 + F13, F11 = DM(10, I3);
      F13 = F0 * F4, F10 = F9 + F12, F15 = DM(6, I3);
      R5 = TRUNC F10, F9 = DM(-16, I1);
      F12 = FLOAT R5, F0 = DM(-18, I1);
      F13 = F0 * F7, F0 = F11 + F13, DM(-14, I3) = F10;
      F7 = F0 * F4, F11 = F10 - F12, F12 = DM(14, I3);
      R0 = LSHIFT R11 BY -31;
      R5 = R5 - R0, F0 = DM(12, I3);
      F0 = F7 + F0, F1 = DM(0, I3);
      F11 = F0 * F4, F7 = F9 + F13, F9 = DM(14, I2);
      F13 = FLOAT R5, F0 = DM(-22, I2);
      F4 = F1 * F8, F1 = DM(-12, I1);
      F12 = F1 * F7, F7 = F11 + F12, F11 = DM(16, I3);
      F4 = F2 * F4, F11 = MAX(F11, F12), F12 = DM(26, I0);
      R7 = R14 + R7, DM(-4, I0) = F11;
      F4 = F0 + F4, F1 = DM(2, I3);
      F0 = F3 * F4, F4 = F10 - F13, F10 = DM(-26, I1);
      F14 = F1 * F4, F13 = F9 - F12, F9 = DM(4, I3);
      F0 = F0 * F6, F1 = F9 + F14, DM(-22, I2) = F0;
      R14 = LSHIFT R5 BY 23;
      F9 = F13 * F10, F5 = DM(-22, I1);
      F9 = F1 * F4, F12 = F9 + F12, F1 = DM(-10, I2);
      F9 = F1 * F5, F1 = F9 + F15, F13 = DM(8, I3);
      F9 = F1 * F4, F12 = F9 + F12, F5 = DM(2, I2);
      F9 = F0 * F5, F0 = F9 + F13, F11 = DM(10, I3);
      F13 = F0 * F4, F10 = F9 + F12, F15 = DM(6, I3);
      R5 = TRUNC F10, F9 = DM(-16, I1);
      F12 = FLOAT R5, F0 = DM(-18, I1);
      F13 = F0 * F7, F0 = F11 + F13, DM(-12, I3) = F10;
      F7 = F0 * F4, F11 = F10 - F12, F12 = DM(14, I3);
      R0 = LSHIFT R11 BY -31;
      R5 = R5 - R0, F0 = DM(12, I3);
      F0 = F7 + F0;
      F11 = F0 * F4, F7 = F9 + F13;
      F13 = FLOAT R5;
      F1 = DM(-12, I1);
      F12 = F1 * F7, F7 = F11 + F12, F11 = DM(16, I3);
      F11 = MAX(F11, F12);
      R7 = R14 + R7, DM(-2, I0) = F11;
      F1 = DM(2, I3);
      F4 = F10 - F13;
      F14 = F1 * F4, F9 = DM(4, I3);
      F1 = F9 + F14;
      R14 = LSHIFT R5 BY 23;
      NOP;
      F9 = F1 * F4;
      F1 = F9 + F15, F13 = DM(8, I3);
      F9 = F1 * F4;
      F0 = F9 + F13, F11 = DM(10, I3);
      F13 = F0 * F4;
      F9 = DM(-16, I1);
      F0 = DM(-18, I1);
      F13 = F0 * F7, F0 = F11 + F13;
      F7 = F0 * F4, F12 = DM(14, I3);
      NOP;
      F0 = DM(12, I3);
      F0 = F7 + F0;
      F11 = F0 * F4, F7 = F9 + F13;
      NOP;
      F1 = DM(-12, I1);
      F12 = F1 * F7, F7 = F11 + F12, F11 = DM(16, I3);
      F11 = MAX(F11, F12);
      R7 = R14 + R7, DM(0, I0) = F11;
      NOP;
      NOP;
      NOP;
      NOP;
      NOP;
      NOP;
      NOP;
      NOP;
      NOP;
      NOP;
      NOP;
      F9 = DM(-16, I1);
      F0 = DM(-18, I1);
      F13 = F0 * F7;
      NOP;
      NOP;
      NOP;
      NOP;
      F7 = F9 + F13;
      NOP;
      F1 = DM(-12, I1);
      F12 = F1 * F7, F11 = DM(16, I3);
      F11 = MAX(F11, F12);
      DM(2, I0) = F11;
      BIT CLR MODE1 0x200000;
      NOP;
      R0 = DM(61, I5);
      R1 = 0x42fe0000;                  // 127.0
      COMP(F0, F1);
      IF GE JUMP 0x820009;                   // -> wr_usta_else_61.
      R0 = 0x3eb33333;                  // 0.3499999940395355
      DM(10, I1) = R0;
      DM(11, I1) = R0;
      R0 = 0x7ef311c7;
      DM(14, I1) = R0;
      DM(15, I1) = R0;
      R0 = 0x40000000;                  // 2.0
      DM(16, I1) = R0;
      DM(17, I1) = R0;
      R0 = 0x473b8000;                  // 48000.0
      DM(18, I1) = R0;
      DM(19, I1) = R0;
      R0 = 0x40dd0cb3;                  // 6.907800197601318
      DM(20, I1) = R0;
      DM(21, I1) = R0;
      R0 = -0x404755c5;                 // -1.4426950216293335
      DM(22, I1) = R0;
      DM(23, I1) = R0;
      R0 = 0x5d800000;                  // 1.152921504606847e+18
      DM(26, I1) = R0;
      DM(27, I1) = R0;
      R0 = DM(31, I5);
      DM(8, I1) = R0;
      DM(9, I1) = R0;
      R0 = DM(25, I5);
      DM(12, I1) = R0;
      DM(13, I1) = R0;
      R0 = DM(-53, I5);
      DM(24, I1) = R0;
      DM(25, I1) = R0;
      R12 = DM(37, I5);
      R11 = 0x190;
      R12 = R11 + R12;
      I2 = R12;
      BIT SET MODE1 0x200000;
      NOP;
      R13 = DM(14, I3);
      R3 = DM(8, I1);
      R0 = DM(18, I1);
      R4 = DM(22, I1);
      F5 = DM(-32, I2);
      F5 = F3 * F5;
      NOP;
      F6 = DM(14, I1);
      F1 = DM(10, I1);
      F11 = F1 * F5;
      F5 = F11 + F13;
      R1 = R6 - R5, F8 = DM(16, I1);
      F14 = F1 * F5;
      F2 = F8 - F14;
      F1 = F1 * F2;
      F14 = F1 * F5;
      F2 = F8 - F14;
      F1 = F1 * F2;
      F14 = F1 * F5;
      F5 = F8 - F14, F12 = DM(26, I3);
      NOP;
      F1 = F1 * F5, F5 = DM(12, I1);
      F5 = F1 * F5, F11 = DM(18, I3);
      F5 = F5 * F12;
      NOP;
      F1 = F0 * F5, F5 = DM(-20, I2);
      NOP;
      R6 = R6 - R1;
      F14 = F1 * F6;
      F10 = DM(4, I3);
      F12 = F8 - F14, F2 = DM(20, I3);
      F6 = F6 * F12;
      F14 = F1 * F6;
      F12 = F2 * F5, F2 = F8 - F14;
      F5 = F2 * F6, F11 = F11 - F12, F14 = DM(24, I1);
      F14 = F1 * F5, F6 = F11 - F14, F2 = DM(26, I1);
      F11 = F2 * F6, F1 = F8 - F14, F8 = DM(16, I3);
      F2 = F5 * F1, F5 = DM(20, I1);
      F2 = F2 * F5, F12 = MIN(F11, F13);
      F2 = F2 * F4, F5 = MAX(F8, F12);
      F12 = F2 * F5;
      F11 = F12 + F8;
      R1 = TRUNC F11;
      F12 = FLOAT R1, F5 = DM(-30, I2);
      F5 = F3 * F5, F12 = F11 - F12, F9 = DM(6, I3);
      R12 = LSHIFT R12 BY -31;
      R15 = R1 - R12, F6 = DM(14, I1);
      F12 = FLOAT R15, F1 = DM(10, I1);
      F11 = F1 * F5, F7 = F11 - F12, F1 = DM(2, I3);
      F14 = F1 * F7, F5 = F11 + F13;
      R1 = R6 - R5, F8 = DM(16, I1);
      F14 = F1 * F5, F2 = F10 + F14;
      F14 = F2 * F7, F2 = F8 - F14;
      F1 = F1 * F2;
      F14 = F1 * F5, F2 = F9 + F14, F10 = DM(8, I3);
      F14 = F2 * F7, F2 = F8 - F14;
      F1 = F1 * F2, F9 = DM(10, I3);
      F14 = F1 * F5, F2 = F10 + F14;
      F14 = F2 * F7, F5 = F8 - F14, F12 = DM(26, I3);
      R15 = LSHIFT R15 BY 23;
      F1 = F1 * F5, F5 = DM(12, I1);
      F5 = F1 * F5, F1 = F9 + F14, F11 = DM(18, I3);
      F5 = F5 * F12, F14 = DM(12, I3);
      F9 = F1 * F7;
      F1 = F0 * F5, F2 = F9 + F14, F5 = DM(-18, I2);
      F9 = F2 * F7;
      R6 = R6 - R1;
      F14 = F1 * F6, F2 = F9 + F13, F7 = DM(-8, I2);
      R2 = R15 + R2, F10 = DM(4, I3);
      F15 = F2 * F7, F12 = F8 - F14, F2 = DM(20, I3);
      F6 = F6 * F12, DM(-8, I2) = F15;
      F14 = F1 * F6;
      F12 = F2 * F5, F2 = F8 - F14;
      F5 = F2 * F6, F11 = F11 - F12, F14 = DM(24, I1);
      F14 = F1 * F5, F6 = F11 - F14, F2 = DM(26, I1);
      F11 = F2 * F6, F1 = F8 - F14, F8 = DM(16, I3);
      F2 = F5 * F1, F5 = DM(20, I1);
      F2 = F2 * F5, F12 = MIN(F11, F13);
      F2 = F2 * F4, F5 = MAX(F8, F12);
      F12 = F2 * F5;
      F11 = F12 + F8;
      R1 = TRUNC F11;
      F12 = FLOAT R1, F5 = DM(-28, I2);
      F5 = F3 * F5, F12 = F11 - F12, F9 = DM(6, I3);
      R12 = LSHIFT R12 BY -31;
      R15 = R1 - R12, F6 = DM(14, I1);
      F12 = FLOAT R15, F1 = DM(10, I1);
      F11 = F1 * F5, F7 = F11 - F12, F1 = DM(2, I3);
      F14 = F1 * F7, F5 = F11 + F13;
      R1 = R6 - R5, F8 = DM(16, I1);
      F14 = F1 * F5, F2 = F10 + F14;
      F14 = F2 * F7, F2 = F8 - F14;
      F1 = F1 * F2;
      F14 = F1 * F5, F2 = F9 + F14, F10 = DM(8, I3);
      F14 = F2 * F7, F2 = F8 - F14;
      F1 = F1 * F2, F9 = DM(10, I3);
      F14 = F1 * F5, F2 = F10 + F14;
      F14 = F2 * F7, F5 = F8 - F14, F12 = DM(26, I3);
      R15 = LSHIFT R15 BY 23;
      F1 = F1 * F5, F5 = DM(12, I1);
      F5 = F1 * F5, F1 = F9 + F14, F11 = DM(18, I3);
      F5 = F5 * F12, F14 = DM(12, I3);
      F9 = F1 * F7;
      F1 = F0 * F5, F2 = F9 + F14, F5 = DM(-16, I2);
      F9 = F2 * F7;
      R6 = R6 - R1;
      F14 = F1 * F6, F2 = F9 + F13, F7 = DM(-6, I2);
      R2 = R15 + R2, F10 = DM(4, I3);
      F15 = F2 * F7, F12 = F8 - F14, F2 = DM(20, I3);
      F6 = F6 * F12, DM(-6, I2) = F15;
      F14 = F1 * F6;
      F12 = F2 * F5, F2 = F8 - F14;
      F5 = F2 * F6, F11 = F11 - F12, F14 = DM(24, I1);
      F14 = F1 * F5, F6 = F11 - F14, F2 = DM(26, I1);
      F11 = F2 * F6, F1 = F8 - F14, F8 = DM(16, I3);
      F2 = F5 * F1, F5 = DM(20, I1);
      F2 = F2 * F5, F12 = MIN(F11, F13);
      F2 = F2 * F4, F5 = MAX(F8, F12);
      F12 = F2 * F5;
      F11 = F12 + F8;
      R1 = TRUNC F11;
      F12 = FLOAT R1, F5 = DM(-26, I2);
      F5 = F3 * F5, F12 = F11 - F12, F9 = DM(6, I3);
      R12 = LSHIFT R12 BY -31;
      R15 = R1 - R12, F6 = DM(14, I1);
      F12 = FLOAT R15, F1 = DM(10, I1);
      F11 = F1 * F5, F7 = F11 - F12, F1 = DM(2, I3);
      F14 = F1 * F7, F5 = F11 + F13;
      R1 = R6 - R5, F8 = DM(16, I1);
      F14 = F1 * F5, F2 = F10 + F14;
      F14 = F2 * F7, F2 = F8 - F14;
      F1 = F1 * F2;
      F14 = F1 * F5, F2 = F9 + F14, F10 = DM(8, I3);
      F14 = F2 * F7, F2 = F8 - F14;
      F1 = F1 * F2, F9 = DM(10, I3);
      F14 = F1 * F5, F2 = F10 + F14;
      F14 = F2 * F7, F5 = F8 - F14, F12 = DM(26, I3);
      R15 = LSHIFT R15 BY 23;
      F1 = F1 * F5, F5 = DM(12, I1);
      F5 = F1 * F5, F1 = F9 + F14, F11 = DM(18, I3);
      F5 = F5 * F12, F14 = DM(12, I3);
      F9 = F1 * F7;
      F1 = F0 * F5, F2 = F9 + F14, F5 = DM(-14, I2);
      F9 = F2 * F7;
      R6 = R6 - R1;
      F14 = F1 * F6, F2 = F9 + F13, F7 = DM(-4, I2);
      R2 = R15 + R2, F10 = DM(4, I3);
      F15 = F2 * F7, F12 = F8 - F14, F2 = DM(20, I3);
      F6 = F6 * F12, DM(-4, I2) = F15;
      F14 = F1 * F6;
      F12 = F2 * F5, F2 = F8 - F14;
      F5 = F2 * F6, F11 = F11 - F12, F14 = DM(24, I1);
      F14 = F1 * F5, F6 = F11 - F14, F2 = DM(26, I1);
      F11 = F2 * F6, F1 = F8 - F14, F8 = DM(16, I3);
      F2 = F5 * F1, F5 = DM(20, I1);
      F2 = F2 * F5, F12 = MIN(F11, F13);
      F2 = F2 * F4, F5 = MAX(F8, F12);
      F12 = F2 * F5;
      F11 = F12 + F8;
      R1 = TRUNC F11;
      F12 = FLOAT R1, F5 = DM(-24, I2);
      F5 = F3 * F5, F12 = F11 - F12, F9 = DM(6, I3);
      R12 = LSHIFT R12 BY -31;
      R15 = R1 - R12, F6 = DM(14, I1);
      F12 = FLOAT R15, F1 = DM(10, I1);
      F11 = F1 * F5, F7 = F11 - F12, F1 = DM(2, I3);
      F14 = F1 * F7, F5 = F11 + F13;
      R1 = R6 - R5, F8 = DM(16, I1);
      F14 = F1 * F5, F2 = F10 + F14;
      F14 = F2 * F7, F2 = F8 - F14;
      F1 = F1 * F2;
      F14 = F1 * F5, F2 = F9 + F14, F10 = DM(8, I3);
      F14 = F2 * F7, F2 = F8 - F14;
      F1 = F1 * F2, F9 = DM(10, I3);
      F14 = F1 * F5, F2 = F10 + F14;
      F14 = F2 * F7, F5 = F8 - F14, F12 = DM(26, I3);
      R15 = LSHIFT R15 BY 23;
      F1 = F1 * F5, F5 = DM(12, I1);
      F5 = F1 * F5, F1 = F9 + F14, F11 = DM(18, I3);
      F5 = F5 * F12, F14 = DM(12, I3);
      F9 = F1 * F7;
      F1 = F0 * F5, F2 = F9 + F14, F5 = DM(-12, I2);
      F9 = F2 * F7;
      R6 = R6 - R1;
      F14 = F1 * F6, F2 = F9 + F13, F7 = DM(-2, I2);
      R2 = R15 + R2, F10 = DM(4, I3);
      F15 = F2 * F7, F12 = F8 - F14, F2 = DM(20, I3);
      F6 = F6 * F12, DM(-2, I2) = F15;
      F14 = F1 * F6;
      F12 = F2 * F5, F2 = F8 - F14;
      F5 = F2 * F6, F11 = F11 - F12, F14 = DM(24, I1);
      F14 = F1 * F5, F6 = F11 - F14, F2 = DM(26, I1);
      F11 = F2 * F6, F1 = F8 - F14, F8 = DM(16, I3);
      F2 = F5 * F1, F5 = DM(20, I1);
      F2 = F2 * F5, F12 = MIN(F11, F13);
      F2 = F2 * F4, F5 = MAX(F8, F12);
      F12 = F2 * F5;
      F11 = F12 + F8;
      R1 = TRUNC F11;
      F12 = FLOAT R1, F5 = DM(-22, I2);
      F5 = F3 * F5, F12 = F11 - F12, F9 = DM(6, I3);
      R12 = LSHIFT R12 BY -31;
      R15 = R1 - R12, F6 = DM(14, I1);
      F12 = FLOAT R15, F1 = DM(10, I1);
      F11 = F1 * F5, F7 = F11 - F12, F1 = DM(2, I3);
      F14 = F1 * F7, F5 = F11 + F13;
      R1 = R6 - R5, F8 = DM(16, I1);
      F14 = F1 * F5, F2 = F10 + F14;
      F14 = F2 * F7, F2 = F8 - F14;
      F1 = F1 * F2;
      F14 = F1 * F5, F2 = F9 + F14, F10 = DM(8, I3);
      F14 = F2 * F7, F2 = F8 - F14;
      F1 = F1 * F2, F9 = DM(10, I3);
      F14 = F1 * F5, F2 = F10 + F14;
      F14 = F2 * F7, F5 = F8 - F14, F12 = DM(26, I3);
      R15 = LSHIFT R15 BY 23;
      F1 = F1 * F5, F5 = DM(12, I1);
      F5 = F1 * F5, F1 = F9 + F14, F11 = DM(18, I3);
      F5 = F5 * F12, F14 = DM(12, I3);
      F9 = F1 * F7;
      F1 = F0 * F5, F2 = F9 + F14, F5 = DM(-10, I2);
      F9 = F2 * F7;
      R6 = R6 - R1;
      F14 = F1 * F6, F2 = F9 + F13, F7 = DM(0, I2);
      R2 = R15 + R2, F10 = DM(4, I3);
      F15 = F2 * F7, F12 = F8 - F14, F2 = DM(20, I3);
      F6 = F6 * F12, DM(0, I2) = F15;
      F14 = F1 * F6;
      F12 = F2 * F5, F2 = F8 - F14;
      F5 = F2 * F6, F11 = F11 - F12, F14 = DM(24, I1);
      F14 = F1 * F5, F6 = F11 - F14, F2 = DM(26, I1);
      F11 = F2 * F6, F1 = F8 - F14, F8 = DM(16, I3);
      F2 = F5 * F1, F5 = DM(20, I1);
      F2 = F2 * F5, F12 = MIN(F11, F13);
      F2 = F2 * F4, F5 = MAX(F8, F12);
      F12 = F2 * F5;
      F11 = F12 + F8;
      R1 = TRUNC F11;
      F12 = FLOAT R1;
      F12 = F11 - F12, F9 = DM(6, I3);
      R12 = LSHIFT R12 BY -31;
      R15 = R1 - R12;
      F12 = FLOAT R15;
      F7 = F11 - F12, F1 = DM(2, I3);
      F14 = F1 * F7;
      NOP;
      F2 = F10 + F14;
      F14 = F2 * F7;
      NOP;
      F2 = F9 + F14, F10 = DM(8, I3);
      F14 = F2 * F7;
      F9 = DM(10, I3);
      F2 = F10 + F14;
      F14 = F2 * F7;
      R15 = LSHIFT R15 BY 23;
      NOP;
      F1 = F9 + F14;
      F14 = DM(12, I3);
      F9 = F1 * F7;
      F2 = F9 + F14;
      F9 = F2 * F7;
      NOP;
      F2 = F9 + F13, F7 = DM(2, I2);
      R2 = R15 + R2;
      F15 = F2 * F7;
      DM(2, I2) = F15;
      BIT CLR MODE1 0x200000;
      NOP;
.GLOBAL wr_usta_else_61.;
wr_usta_else_61.:
      BIT SET MODE1 0x200000;
      NOP;
      R9 = DM(4, I3);
      F8 = DM(-22, I3);
      F12 = DM(-4, I1);
      NOP;
      F0 = F8 - F12;
      F4 = F0 * F0, F0 = DM(2, I1);
      F8 = F0 * F4, F12 = DM(4, I1);
      F8 = MAX(F8, F12);
      R4 = TRUNC F8, F1 = DM(2, I3);
      NOP;
      F12 = FLOAT R4, F13 = DM(8, I3);
      F3 = DM(6, I3);
      F7 = F8 - F12;
      NOP;
      R2 = LSHIFT R7 BY -31;
      R7 = R4 - R2;
      F12 = FLOAT R7;
      F5 = F8 - F12;
      F12 = F1 * F5;
      F2 = DM(12, I3);
      F0 = F9 + F12, F8 = DM(-20, I3);
      F1 = F0 * F5, F12 = DM(-4, I1);
      F0 = F1 + F3;
      F11 = F0 * F5, F0 = F8 - F12, F10 = DM(-2, I1);
      F4 = F0 * F0, F0 = DM(2, I1);
      F8 = F0 * F4, F0 = F11 + F13, F12 = DM(4, I1);
      F0 = F0 * F5, F8 = MAX(F8, F12), F3 = DM(10, I3);
      R4 = TRUNC F8, F1 = DM(2, I3);
      R15 = LSHIFT R7 BY 23;
      F12 = FLOAT R4, F13 = DM(8, I3);
      F0 = F0 + F3, F3 = DM(6, I3);
      F0 = F0 * F5, F7 = F8 - F12, F6 = DM(0, I1);
      F0 = F0 + F2, F11 = DM(14, I3);
      R2 = LSHIFT R7 BY -31;
      R7 = R4 - R2;
      F12 = FLOAT R7;
      F12 = F0 * F5, F5 = F8 - F12;
      F12 = F1 * F5, F0 = F11 + F12;
      R0 = R15 + R0, F2 = DM(12, I3);
      F12 = F0 * F6, F0 = F9 + F12, F8 = DM(-18, I3);
      F1 = F0 * F5, F0 = F10 + F12, F12 = DM(-4, I1);
      F0 = F1 + F3, DM(-22, I3) = F0;
      F11 = F0 * F5, F0 = F8 - F12, F10 = DM(-2, I1);
      F4 = F0 * F0, F0 = DM(2, I1);
      F8 = F0 * F4, F0 = F11 + F13, F12 = DM(4, I1);
      F0 = F0 * F5, F8 = MAX(F8, F12), F3 = DM(10, I3);
      R4 = TRUNC F8, F1 = DM(2, I3);
      R15 = LSHIFT R7 BY 23;
      F12 = FLOAT R4, F13 = DM(8, I3);
      F0 = F0 + F3, F3 = DM(6, I3);
      F0 = F0 * F5, F7 = F8 - F12, F6 = DM(0, I1);
      F0 = F0 + F2, F11 = DM(14, I3);
      R2 = LSHIFT R7 BY -31;
      R7 = R4 - R2;
      F12 = FLOAT R7;
      F12 = F0 * F5, F5 = F8 - F12;
      F12 = F1 * F5, F0 = F11 + F12;
      R0 = R15 + R0, F2 = DM(12, I3);
      F12 = F0 * F6, F0 = F9 + F12, F8 = DM(-16, I3);
      F1 = F0 * F5, F0 = F10 + F12, F12 = DM(-4, I1);
      F0 = F1 + F3, DM(-20, I3) = F0;
      F11 = F0 * F5, F0 = F8 - F12, F10 = DM(-2, I1);
      F4 = F0 * F0, F0 = DM(2, I1);
      F8 = F0 * F4, F0 = F11 + F13, F12 = DM(4, I1);
      F0 = F0 * F5, F8 = MAX(F8, F12), F3 = DM(10, I3);
      R4 = TRUNC F8, F1 = DM(2, I3);
      R15 = LSHIFT R7 BY 23;
      F12 = FLOAT R4, F13 = DM(8, I3);
      F0 = F0 + F3, F3 = DM(6, I3);
      F0 = F0 * F5, F7 = F8 - F12, F6 = DM(0, I1);
      F0 = F0 + F2, F11 = DM(14, I3);
      R2 = LSHIFT R7 BY -31;
      R7 = R4 - R2;
      F12 = FLOAT R7;
      F12 = F0 * F5, F5 = F8 - F12;
      F12 = F1 * F5, F0 = F11 + F12;
      R0 = R15 + R0, F2 = DM(12, I3);
      F12 = F0 * F6, F0 = F9 + F12, F8 = DM(-14, I3);
      F1 = F0 * F5, F0 = F10 + F12, F12 = DM(-4, I1);
      F0 = F1 + F3, DM(-18, I3) = F0;
      F11 = F0 * F5, F0 = F8 - F12, F10 = DM(-2, I1);
      F4 = F0 * F0, F0 = DM(2, I1);
      F8 = F0 * F4, F0 = F11 + F13, F12 = DM(4, I1);
      F0 = F0 * F5, F8 = MAX(F8, F12), F3 = DM(10, I3);
      R4 = TRUNC F8, F1 = DM(2, I3);
      R15 = LSHIFT R7 BY 23;
      F12 = FLOAT R4, F13 = DM(8, I3);
      F0 = F0 + F3, F3 = DM(6, I3);
      F0 = F0 * F5, F7 = F8 - F12, F6 = DM(0, I1);
      F0 = F0 + F2, F11 = DM(14, I3);
      R2 = LSHIFT R7 BY -31;
      R7 = R4 - R2;
      F12 = FLOAT R7;
      F12 = F0 * F5, F5 = F8 - F12;
      F12 = F1 * F5, F0 = F11 + F12;
      R0 = R15 + R0, F2 = DM(12, I3);
      F12 = F0 * F6, F0 = F9 + F12, F8 = DM(-12, I3);
      F1 = F0 * F5, F0 = F10 + F12, F12 = DM(-4, I1);
      F0 = F1 + F3, DM(-16, I3) = F0;
      F11 = F0 * F5, F0 = F8 - F12, F10 = DM(-2, I1);
      F4 = F0 * F0, F0 = DM(2, I1);
      F8 = F0 * F4, F0 = F11 + F13, F12 = DM(4, I1);
      F0 = F0 * F5, F8 = MAX(F8, F12), F3 = DM(10, I3);
      R4 = TRUNC F8, F1 = DM(2, I3);
      R15 = LSHIFT R7 BY 23;
      F12 = FLOAT R4, F13 = DM(8, I3);
      F0 = F0 + F3, F3 = DM(6, I3);
      F0 = F0 * F5, F7 = F8 - F12, F6 = DM(0, I1);
      F0 = F0 + F2, F11 = DM(14, I3);
      R2 = LSHIFT R7 BY -31;
      R7 = R4 - R2;
      F12 = FLOAT R7;
      F12 = F0 * F5, F5 = F8 - F12;
      F12 = F1 * F5, F0 = F11 + F12;
      R0 = R15 + R0, F2 = DM(12, I3);
      F12 = F0 * F6, F0 = F9 + F12;
      F1 = F0 * F5, F0 = F10 + F12;
      F0 = F1 + F3, DM(-14, I3) = F0;
      F11 = F0 * F5, F10 = DM(-2, I1);
      NOP;
      F0 = F11 + F13;
      F0 = F0 * F5, F3 = DM(10, I3);
      NOP;
      R15 = LSHIFT R7 BY 23;
      NOP;
      F0 = F0 + F3;
      F0 = F0 * F5, F6 = DM(0, I1);
      F0 = F0 + F2, F11 = DM(14, I3);
      NOP;
      NOP;
      NOP;
      F12 = F0 * F5;
      F0 = F11 + F12;
      R0 = R15 + R0;
      F12 = F0 * F6;
      F0 = F10 + F12;
      DM(-12, I3) = F0;
      BIT CLR MODE1 0x200000;
      NOP;
      R12 = DM(37, I5);
      R11 = 0x160;
      R12 = R11 + R12;
      I2 = R12;
      BIT SET MODE1 0x200000;
      NOP;
      R0 = DM(-8, I1);
      F4 = DM(-32, I2);
      F8 = F0 * F4, F12 = DM(16, I3);
      F8 = F8 + F12;
      R4 = TRUNC F8;
      F13 = FLOAT R4, F1 = DM(-6, I1);
      F5 = F8 - F13, F13 = DM(-20, I2);
      F9 = F1 - F13, F1 = DM(-8, I2);
      R5 = LSHIFT R5 BY -31;
      R4 = R4 - R5, F10 = DM(18, I3);
      F13 = FLOAT R4, F5 = DM(20, I3);
      F13 = F1 * F5, F5 = F8 - F13, F1 = DM(2, I3);
      F13 = F1 * F5, F6 = F10 - F13, F1 = DM(4, I3);
      F1 = F13 + F1, F15 = DM(14, I3);
      R2 = LSHIFT R4 BY 23;
      F13 = F1 * F5, F9 = MIN(F9, F15), F8 = DM(6, I3);
      F1 = F13 + F8, F3 = DM(22, I3);
      F13 = F1 * F5, F4 = MAX(F9, F12), F8 = DM(8, I3);
      F8 = F3 * F6, F1 = F8 + F13, F14 = DM(12, I3);
      F13 = F1 * F5, F9 = MIN(F8, F15), F8 = DM(10, I3);
      F1 = F13 + F8, F13 = DM(-8, I0);
      F8 = F1 * F5, F6 = MAX(F9, F12), F1 = DM(4, I2);
      F6 = F1 * F6, F1 = F8 + F14, F9 = DM(24, I3);
      F8 = F1 * F5, F1 = F9 - F13, F5 = DM(6, I1);
      F10 = F1 * F5, F8 = F8 + F15, F3 = DM(-22, I3);
      R1 = R8 + R2;
      F4 = F1 * F4, F8 = MIN(F10, F15);
      F1 = F3 * F4, F4 = MAX(F8, F12);
      F1 = F1 * F4, F4 = DM(-30, I2);
      F8 = F0 * F4, F4 = MIN(F9, F13), F12 = DM(16, I3);
      F1 = F1 * F6, F8 = F8 + F12, DM(-8, I0) = F4;
      R4 = TRUNC F8, DM(4, I0) = F1;
      F13 = FLOAT R4, F1 = DM(-6, I1);
      F5 = F8 - F13, F13 = DM(-18, I2);
      F9 = F1 - F13, F1 = DM(-6, I2);
      R5 = LSHIFT R5 BY -31;
      R4 = R4 - R5, F10 = DM(18, I3);
      F13 = FLOAT R4, F5 = DM(20, I3);
      F13 = F1 * F5, F5 = F8 - F13, F1 = DM(2, I3);
      F13 = F1 * F5, F6 = F10 - F13, F1 = DM(4, I3);
      F1 = F13 + F1, F15 = DM(14, I3);
      R2 = LSHIFT R4 BY 23;
      F13 = F1 * F5, F9 = MIN(F9, F15), F8 = DM(6, I3);
      F1 = F13 + F8, F3 = DM(22, I3);
      F13 = F1 * F5, F4 = MAX(F9, F12), F8 = DM(8, I3);
      F8 = F3 * F6, F1 = F8 + F13, F14 = DM(12, I3);
      F13 = F1 * F5, F9 = MIN(F8, F15), F8 = DM(10, I3);
      F1 = F13 + F8, F13 = DM(-6, I0);
      F8 = F1 * F5, F6 = MAX(F9, F12), F1 = DM(6, I2);
      F6 = F1 * F6, F1 = F8 + F14, F9 = DM(24, I3);
      F8 = F1 * F5, F1 = F9 - F13, F5 = DM(6, I1);
      F10 = F1 * F5, F8 = F8 + F15, F3 = DM(-20, I3);
      R1 = R8 + R2;
      F4 = F1 * F4, F8 = MIN(F10, F15);
      F1 = F3 * F4, F4 = MAX(F8, F12);
      F1 = F1 * F4, F4 = DM(-28, I2);
      F8 = F0 * F4, F4 = MIN(F9, F13), F12 = DM(16, I3);
      F1 = F1 * F6, F8 = F8 + F12, DM(-6, I0) = F4;
      R4 = TRUNC F8, DM(6, I0) = F1;
      F13 = FLOAT R4, F1 = DM(-6, I1);
      F5 = F8 - F13, F13 = DM(-16, I2);
      F9 = F1 - F13, F1 = DM(-4, I2);
      R5 = LSHIFT R5 BY -31;
      R4 = R4 - R5, F10 = DM(18, I3);
      F13 = FLOAT R4, F5 = DM(20, I3);
      F13 = F1 * F5, F5 = F8 - F13, F1 = DM(2, I3);
      F13 = F1 * F5, F6 = F10 - F13, F1 = DM(4, I3);
      F1 = F13 + F1, F15 = DM(14, I3);
      R2 = LSHIFT R4 BY 23;
      F13 = F1 * F5, F9 = MIN(F9, F15), F8 = DM(6, I3);
      F1 = F13 + F8, F3 = DM(22, I3);
      F13 = F1 * F5, F4 = MAX(F9, F12), F8 = DM(8, I3);
      F8 = F3 * F6, F1 = F8 + F13, F14 = DM(12, I3);
      F13 = F1 * F5, F9 = MIN(F8, F15), F8 = DM(10, I3);
      F1 = F13 + F8, F13 = DM(-4, I0);
      F8 = F1 * F5, F6 = MAX(F9, F12), F1 = DM(8, I2);
      F6 = F1 * F6, F1 = F8 + F14, F9 = DM(24, I3);
      F8 = F1 * F5, F1 = F9 - F13, F5 = DM(6, I1);
      F10 = F1 * F5, F8 = F8 + F15, F3 = DM(-18, I3);
      R1 = R8 + R2;
      F4 = F1 * F4, F8 = MIN(F10, F15);
      F1 = F3 * F4, F4 = MAX(F8, F12);
      F1 = F1 * F4, F4 = DM(-26, I2);
      F8 = F0 * F4, F4 = MIN(F9, F13), F12 = DM(16, I3);
      F1 = F1 * F6, F8 = F8 + F12, DM(-4, I0) = F4;
      R4 = TRUNC F8, DM(8, I0) = F1;
      F13 = FLOAT R4, F1 = DM(-6, I1);
      F5 = F8 - F13, F13 = DM(-14, I2);
      F9 = F1 - F13, F1 = DM(-2, I2);
      R5 = LSHIFT R5 BY -31;
      R4 = R4 - R5, F10 = DM(18, I3);
      F13 = FLOAT R4, F5 = DM(20, I3);
      F13 = F1 * F5, F5 = F8 - F13, F1 = DM(2, I3);
      F13 = F1 * F5, F6 = F10 - F13, F1 = DM(4, I3);
      F1 = F13 + F1, F15 = DM(14, I3);
      R2 = LSHIFT R4 BY 23;
      F13 = F1 * F5, F9 = MIN(F9, F15), F8 = DM(6, I3);
      F1 = F13 + F8, F3 = DM(22, I3);
      F13 = F1 * F5, F4 = MAX(F9, F12), F8 = DM(8, I3);
      F8 = F3 * F6, F1 = F8 + F13, F14 = DM(12, I3);
      F13 = F1 * F5, F9 = MIN(F8, F15), F8 = DM(10, I3);
      F1 = F13 + F8, F13 = DM(-2, I0);
      F8 = F1 * F5, F6 = MAX(F9, F12), F1 = DM(10, I2);
      F6 = F1 * F6, F1 = F8 + F14, F9 = DM(24, I3);
      F8 = F1 * F5, F1 = F9 - F13, F5 = DM(6, I1);
      F10 = F1 * F5, F8 = F8 + F15, F3 = DM(-16, I3);
      R1 = R8 + R2;
      F4 = F1 * F4, F8 = MIN(F10, F15);
      F1 = F3 * F4, F4 = MAX(F8, F12);
      F1 = F1 * F4, F4 = DM(-24, I2);
      F8 = F0 * F4, F4 = MIN(F9, F13), F12 = DM(16, I3);
      F1 = F1 * F6, F8 = F8 + F12, DM(-2, I0) = F4;
      R4 = TRUNC F8, DM(10, I0) = F1;
      F13 = FLOAT R4, F1 = DM(-6, I1);
      F5 = F8 - F13, F13 = DM(-12, I2);
      F9 = F1 - F13, F1 = DM(0, I2);
      R5 = LSHIFT R5 BY -31;
      R4 = R4 - R5, F10 = DM(18, I3);
      F13 = FLOAT R4, F5 = DM(20, I3);
      F13 = F1 * F5, F5 = F8 - F13, F1 = DM(2, I3);
      F13 = F1 * F5, F6 = F10 - F13, F1 = DM(4, I3);
      F1 = F13 + F1, F15 = DM(14, I3);
      R2 = LSHIFT R4 BY 23;
      F13 = F1 * F5, F9 = MIN(F9, F15), F8 = DM(6, I3);
      F1 = F13 + F8, F3 = DM(22, I3);
      F13 = F1 * F5, F4 = MAX(F9, F12), F8 = DM(8, I3);
      F8 = F3 * F6, F1 = F8 + F13, F14 = DM(12, I3);
      F13 = F1 * F5, F9 = MIN(F8, F15), F8 = DM(10, I3);
      F1 = F13 + F8, F13 = DM(0, I0);
      F8 = F1 * F5, F6 = MAX(F9, F12), F1 = DM(12, I2);
      F6 = F1 * F6, F1 = F8 + F14, F9 = DM(24, I3);
      F8 = F1 * F5, F1 = F9 - F13, F5 = DM(6, I1);
      F10 = F1 * F5, F8 = F8 + F15, F3 = DM(-14, I3);
      R1 = R8 + R2;
      F4 = F1 * F4, F8 = MIN(F10, F15);
      F1 = F3 * F4, F4 = MAX(F8, F12);
      F1 = F1 * F4, F4 = DM(-22, I2);
      F8 = F0 * F4, F4 = MIN(F9, F13), F12 = DM(16, I3);
      F1 = F1 * F6, F8 = F8 + F12, DM(0, I0) = F4;
      R4 = TRUNC F8, DM(12, I0) = F1;
      F13 = FLOAT R4, F1 = DM(-6, I1);
      F5 = F8 - F13, F13 = DM(-10, I2);
      F9 = F1 - F13, F1 = DM(2, I2);
      R5 = LSHIFT R5 BY -31;
      R4 = R4 - R5, F10 = DM(18, I3);
      F13 = FLOAT R4, F5 = DM(20, I3);
      F13 = F1 * F5, F5 = F8 - F13, F1 = DM(2, I3);
      F13 = F1 * F5, F6 = F10 - F13, F1 = DM(4, I3);
      F1 = F13 + F1, F15 = DM(14, I3);
      R2 = LSHIFT R4 BY 23;
      F13 = F1 * F5, F9 = MIN(F9, F15), F8 = DM(6, I3);
      F1 = F13 + F8, F3 = DM(22, I3);
      F13 = F1 * F5, F4 = MAX(F9, F12), F8 = DM(8, I3);
      F8 = F3 * F6, F1 = F8 + F13, F14 = DM(12, I3);
      F13 = F1 * F5, F9 = MIN(F8, F15), F8 = DM(10, I3);
      F1 = F13 + F8, F13 = DM(2, I0);
      F8 = F1 * F5, F6 = MAX(F9, F12), F1 = DM(14, I2);
      F6 = F1 * F6, F1 = F8 + F14, F9 = DM(24, I3);
      F8 = F1 * F5, F1 = F9 - F13, F5 = DM(6, I1);
      F10 = F1 * F5, F8 = F8 + F15, F3 = DM(-12, I3);
      R1 = R8 + R2;
      F4 = F1 * F4, F8 = MIN(F10, F15);
      F1 = F3 * F4, F4 = MAX(F8, F12);
      F1 = F1 * F4;
      F4 = MIN(F9, F13);
      F1 = F1 * F6, DM(2, I0) = F4;
      DM(14, I0) = F1;
      BIT CLR MODE1 0x200000;
      NOP;
      R12 = DM(37, I5);
      I2 = R12;
      R0 = DM(50, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x820518;                   // -> wr_usta_else_62.
      R0 = 0x2545f491;
      DM(-30, I1) = R0;
      DM(-29, I1) = R0;
      R0 = -0x1;
      DM(-28, I1) = R0;
      DM(-27, I1) = R0;
      R0 = -0x40800000;                 // -1.0
      DM(-24, I1) = R0;
      DM(-23, I1) = R0;
      R0 = 0x33800000;                  // 5.960464477539063e-08
      DM(-22, I1) = R0;
      DM(-21, I1) = R0;
      R0 = 0x53800000;                  // 1099511627776.0
      DM(-20, I1) = R0;
      DM(-19, I1) = R0;
      R0 = DM(-42, I5);
      DM(-32, I1) = R0;
      DM(-31, I1) = R0;
      R0 = DM(30, I5);
      DM(-26, I1) = R0;
      DM(-25, I1) = R0;
      DM(-23, I1) = R0;
      R12 = DM(37, I5);
      R11 = 0x220;
      R12 = R11 + R12;
      I2 = R12;
      BIT SET MODE1 0x200000;
      NOP;
      R0 = DM(-32, I1);
      R12 = DM(16, I3);
      F1 = DM(-32, I2);
      R4 = R0 XOR R1;
      R1 = R12 - R4, F2 = DM(-22, I1);
      R1 = R4 OR R1, F8 = DM(-28, I1);
      R1 = LSHIFT R1 BY -31;
      R1 = R8 + R1, F5 = DM(-30, I1);
      R1 = R1 AND R5;
      NOP;
      R1 = R4 OR R1;
      R4 = LSHIFT R1 BY 13;
      R1 = R1 XOR R4;
      R8 = LSHIFT R1 BY -17;
      R8 = R1 XOR R8;
      R1 = LSHIFT R8 BY 5;
      R1 = R8 XOR R1;
      R1 = LSHIFT R1 BY -8;
      F4 = FLOAT R1, F13 = DM(-24, I1);
      F8 = F2 * F4, F6 = DM(-20, I1);
      F3 = F8 - F13, F1 = DM(-30, I2);
      R4 = R0 XOR R1;
      R1 = R12 - R4, F2 = DM(-22, I1);
      R1 = R4 OR R1, F8 = DM(-28, I1);
      R1 = LSHIFT R1 BY -31;
      R1 = R8 + R1, F5 = DM(-30, I1);
      R1 = R1 AND R5;
      F9 = F3 * F6;
      R1 = R4 OR R1;
      R4 = LSHIFT R1 BY 13;
      R1 = R1 XOR R4, F14 = DM(14, I3);
      R8 = LSHIFT R1 BY -17;
      R8 = R1 XOR R8;
      R1 = LSHIFT R8 BY 5;
      R1 = R8 XOR R1;
      R1 = LSHIFT R1 BY -8;
      F4 = FLOAT R1, F13 = DM(-26, I1);
      F8 = F2 * F4, F9 = MIN(F9, F14), F6 = DM(-20, I1);
      F3 = F8 - F13, F1 = DM(-28, I2);
      R4 = R0 XOR R1;
      R1 = R12 - R4, F2 = DM(-22, I1);
      R1 = R4 OR R1, F8 = DM(-28, I1);
      R1 = LSHIFT R1 BY -31;
      R1 = R8 + R1, F5 = DM(-30, I1);
      R1 = R1 AND R5;
      F9 = F3 * F6, F3 = MAX(F9, F12);
      R1 = R4 OR R1;
      R4 = LSHIFT R1 BY 13;
      R1 = R1 XOR R4, F14 = DM(14, I3);
      R8 = LSHIFT R1 BY -17;
      R8 = R1 XOR R8;
      R1 = LSHIFT R8 BY 5;
      R1 = R8 XOR R1, F5 = DM(4, I0);
      R1 = LSHIFT R1 BY -8;
      F4 = FLOAT R1, F13 = DM(-26, I1);
      F8 = F2 * F4, F9 = MIN(F9, F14), F6 = DM(-20, I1);
      F2 = F3 * F5, F3 = F8 - F13, F1 = DM(-26, I2);
      R4 = R0 XOR R1, DM(4, I0) = F2;
      R1 = R12 - R4, F2 = DM(-22, I1);
      R1 = R4 OR R1, F8 = DM(-28, I1);
      R1 = LSHIFT R1 BY -31;
      R1 = R8 + R1, F5 = DM(-30, I1);
      R1 = R1 AND R5;
      F9 = F3 * F6, F3 = MAX(F9, F12);
      R1 = R4 OR R1;
      R4 = LSHIFT R1 BY 13;
      R1 = R1 XOR R4, F14 = DM(14, I3);
      R8 = LSHIFT R1 BY -17;
      R8 = R1 XOR R8;
      R1 = LSHIFT R8 BY 5;
      R1 = R8 XOR R1, F5 = DM(6, I0);
      R1 = LSHIFT R1 BY -8;
      F4 = FLOAT R1, F13 = DM(-26, I1);
      F8 = F2 * F4, F9 = MIN(F9, F14), F6 = DM(-20, I1);
      F2 = F3 * F5, F3 = F8 - F13, F1 = DM(-24, I2);
      R4 = R0 XOR R1, DM(6, I0) = F2;
      R1 = R12 - R4, F2 = DM(-22, I1);
      R1 = R4 OR R1, F8 = DM(-28, I1);
      R1 = LSHIFT R1 BY -31;
      R1 = R8 + R1, F5 = DM(-30, I1);
      R1 = R1 AND R5;
      F9 = F3 * F6, F3 = MAX(F9, F12);
      R1 = R4 OR R1;
      R4 = LSHIFT R1 BY 13;
      R1 = R1 XOR R4, F14 = DM(14, I3);
      R8 = LSHIFT R1 BY -17;
      R8 = R1 XOR R8;
      R1 = LSHIFT R8 BY 5;
      R1 = R8 XOR R1, F5 = DM(8, I0);
      R1 = LSHIFT R1 BY -8;
      F4 = FLOAT R1, F13 = DM(-26, I1);
      F8 = F2 * F4, F9 = MIN(F9, F14), F6 = DM(-20, I1);
      F2 = F3 * F5, F3 = F8 - F13, F1 = DM(-22, I2);
      R4 = R0 XOR R1, DM(8, I0) = F2;
      R1 = R12 - R4, F2 = DM(-22, I1);
      R1 = R4 OR R1, F8 = DM(-28, I1);
      R1 = LSHIFT R1 BY -31;
      R1 = R8 + R1, F5 = DM(-30, I1);
      R1 = R1 AND R5;
      F9 = F3 * F6, F3 = MAX(F9, F12);
      R1 = R4 OR R1;
      R4 = LSHIFT R1 BY 13;
      R1 = R1 XOR R4, F14 = DM(14, I3);
      R8 = LSHIFT R1 BY -17;
      R8 = R1 XOR R8;
      R1 = LSHIFT R8 BY 5;
      R1 = R8 XOR R1, F5 = DM(10, I0);
      R1 = LSHIFT R1 BY -8;
      F4 = FLOAT R1, F13 = DM(-26, I1);
      F8 = F2 * F4, F9 = MIN(F9, F14), F6 = DM(-20, I1);
      F2 = F3 * F5, F3 = F8 - F13;
      DM(10, I0) = F2;
      NOP;
      NOP;
      NOP;
      NOP;
      NOP;
      F9 = F3 * F6, F3 = MAX(F9, F12);
      NOP;
      NOP;
      F14 = DM(14, I3);
      NOP;
      NOP;
      NOP;
      F5 = DM(12, I0);
      NOP;
      NOP;
      F9 = MIN(F9, F14);
      F2 = F3 * F5;
      DM(12, I0) = F2;
      NOP;
      NOP;
      NOP;
      NOP;
      NOP;
      F3 = MAX(F9, F12);
      NOP;
      NOP;
      NOP;
      NOP;
      NOP;
      NOP;
      F5 = DM(14, I0);
      NOP;
      NOP;
      NOP;
      F2 = F3 * F5;
      DM(14, I0) = F2;
      BIT CLR MODE1 0x200000;
      NOP;
      R12 = DM(37, I5);
      I2 = R12;
.GLOBAL wr_usta_else_62.;
wr_usta_else_62.:
      R1 = R1 - R1;                     // 0.0
      R2 = DM(4, I0);
      F1 = MAX(F1, F2), F2 = DM(6, I0);
      F1 = MAX(F1, F2), F2 = DM(8, I0);
      F1 = MAX(F1, F2), F2 = DM(10, I0);
      F1 = MAX(F1, F2), F2 = DM(12, I0);
      F1 = MAX(F1, F2), F2 = DM(14, I0);
      F1 = MAX(F1, F2), F2 = DM(5, I0);
      F1 = MAX(F1, F2), F2 = DM(7, I0);
      F1 = MAX(F1, F2), F2 = DM(9, I0);
      F1 = MAX(F1, F2), F2 = DM(11, I0);
      F1 = MAX(F1, F2), F2 = DM(13, I0);
      F1 = MAX(F1, F2), F2 = DM(15, I0);
      F1 = MAX(F1, F2);
      DM(-55, I5) = R1;
      R1 = R1 - R1;                     // 0.0
      R2 = DM(4, I0);
      F1 = F1 + F2, F2 = DM(6, I0);
      F1 = F1 + F2, F2 = DM(8, I0);
      F1 = F1 + F2, F2 = DM(10, I0);
      F1 = F1 + F2, F2 = DM(12, I0);
      F1 = F1 + F2, F2 = DM(14, I0);
      F1 = F1 + F2, F2 = DM(5, I0);
      F1 = F1 + F2, F2 = DM(7, I0);
      F1 = F1 + F2, F2 = DM(9, I0);
      F1 = F1 + F2, F2 = DM(11, I0);
      F1 = F1 + F2, F2 = DM(13, I0);
      F1 = F1 + F2, F2 = DM(15, I0);
      F1 = F1 + F2;
      DM(-54, I5) = R1;
      R0 = R0 - R0;                     // 0
      DM(-25, I5) = R0;
      R0 = DM(22, I5);
      R1 = DM(-53, I5);
      F0 = F0 + F1;
      DM(28, I5) = R0;
      R0 = DM(61, I5);
      R1 = 0x42fe0000;                  // 127.0
      COMP(F0, F1);
      IF GE JUMP 0x82058f;                   // -> wr_usta_else_63.
      R0 = DM(7, I2);
      R1 = DM(28, I5);
      COMP(F0, F1);
      IF LE JUMP 0x82058f;                   // -> wr_usta_else_64.
      R0 = DM(-55, I5);
      R1 = 0x33800000;                  // 5.960464477539063e-08
      COMP(F0, F1);
      IF GE JUMP 0x82058f;                   // -> wr_usta_else_65.
      R0 = 0x1;
      DM(-25, I5) = R0;
.GLOBAL wr_usta_else_65.;
wr_usta_else_65.:
.GLOBAL wr_usta_else_64.;
wr_usta_else_64.:
.GLOBAL wr_usta_else_63.;
wr_usta_else_63.:
      R0 = DM(-25, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x8205b4;                   // -> wr_usta_else_66.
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
.GLOBAL wr_usta_loop_67.;
wr_usta_loop_67.:
      DM(I4, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP 0x8205ac;                   // -> wr_usta_loop_67.
      JUMP 0x82102e;                         // -> wr_usta_fi_68.
.GLOBAL wr_usta_else_66.;
wr_usta_else_66.:
      R0 = R0 - R0;                     // 0.0
      DM(-14, I5) = R0;
      R0 = DM(-55, I5);
      R1 = 0x33800000;                  // 5.960464477539063e-08
      COMP(F0, F1);
      IF LT JUMP 0x8205ca;                   // -> wr_usta_else_69.
      R0 = DM(-55, I5);
      I12 = 0x8205c7;                        // return address - 1: wr_usta_ret_70. - 1
      JUMP 0x821202;                         // -> wr_usta_sub_recip.
.GLOBAL wr_usta_ret_70.;
wr_usta_ret_70.:
      DM(-14, I5) = R0;
.GLOBAL wr_usta_else_69.;
wr_usta_else_69.:
      R0 = DM(48, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = DM(48, I5);
      R2 = 0x3c010204;                  // 0.007874015718698502
      F1 = F1 * F2;
      F0 = F0 * F1;
      R1 = 0x400ccccd;                  // 2.200000047683716
      F0 = F0 * F1;
      R1 = 0x3e22d0e5;                  // 0.1589999943971634
      F0 = F0 * F1;
      DM(-38, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(-27, I5) = R0;
      R0 = DM(-38, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x8205ef;                   // -> wr_usta_else_71.
      R0 = 0x1;
      DM(-27, I5) = R0;
.GLOBAL wr_usta_else_71.;
wr_usta_else_71.:
      R0 = DM(59, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      DM(13, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(-21, I5) = R0;
      R0 = DM(13, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x820605;                   // -> wr_usta_else_72.
      R0 = 0x1;
      DM(-21, I5) = R0;
.GLOBAL wr_usta_else_72.;
wr_usta_else_72.:
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(13, I5);
      F0 = F0 - F1;
      DM(12, I5) = R0;
      R0 = DM(13, I5);
      R1 = 0x3fcccccd;                  // 1.600000023841858
      F0 = F0 * F1;
      DM(15, I5) = R0;
      R0 = DM(58, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = DM(58, I5);
      R2 = 0x3c010204;                  // 0.007874015718698502
      F1 = F1 * F2;
      F0 = F0 * F1;
      DM(-47, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(-29, I5) = R0;
      R0 = DM(-47, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x820632;                   // -> wr_usta_else_73.
      R0 = 0x1;
      DM(-29, I5) = R0;
.GLOBAL wr_usta_else_73.;
wr_usta_else_73.:
      R0 = DM(53, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = 0x3f59999a;                  // 0.8500000238418579
      F0 = F0 * F1;
      DM(-46, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(-28, I5) = R0;
      R0 = DM(-46, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x82064c;                   // -> wr_usta_else_74.
      R0 = 0x1;
      DM(-28, I5) = R0;
.GLOBAL wr_usta_else_74.;
wr_usta_else_74.:
      R0 = DM(-28, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x820687;                   // -> wr_usta_else_75.
      R0 = DM(-46, I5);
      R1 = 0x3f4ccccd;                  // 0.800000011920929
      F0 = F0 * F1;
      DM(-52, I5) = R0;
      R0 = DM(-46, I5);
      R1 = -0x41666666;                 // -0.30000001192092896
      F0 = F0 * F1;
      DM(-51, I5) = R0;
      R0 = DM(-46, I5);
      R1 = 0x3f4ccccd;                  // 0.800000011920929
      F0 = F0 * F1;
      DM(-50, I5) = R0;
      R0 = DM(-46, I5);
      R1 = -0x41000000;                 // -0.5
      F0 = F0 * F1;
      DM(-49, I5) = R0;
      R0 = DM(-46, I5);
      R1 = 0x3f19999a;                  // 0.6000000238418579
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 - F0;
      DM(-48, I5) = R0;
      R0 = DM(-46, I5);
      R1 = 0x3f666666;                  // 0.8999999761581421
      F0 = F0 * F1;
      DM(-45, I5) = R0;
.GLOBAL wr_usta_else_75.;
wr_usta_else_75.:
      R0 = DM(51, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = 0x3f333333;                  // 0.699999988079071
      F0 = F0 * F1;
      DM(-8, I5) = R0;
      R0 = DM(66, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      DM(-33, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(-26, I5) = R0;
      R0 = DM(-33, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x8206aa;                   // -> wr_usta_else_76.
      R0 = 0x1;
      DM(-26, I5) = R0;
.GLOBAL wr_usta_else_76.;
wr_usta_else_76.:
      R0 = DM(-26, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x820712;                   // -> wr_usta_else_77.
      R0 = 0x41000000;                  // 8.0
      R1 = DM(-33, I5);
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      DM(-17, I5) = R0;
      R1 = 0x40400000;                  // 3.0
      COMP(F0, F1);
      IF LT JUMP 0x8206cc;                   // -> wr_usta_else_78.
      R0 = 0x3f800000;                  // 1.0
      DM(19, I5) = R0;
      JUMP 0x820703;                         // -> wr_usta_fi_79.
.GLOBAL wr_usta_else_78.;
wr_usta_else_78.:
      R0 = DM(-17, I5);
      R1 = -0x3fc00000;                 // -3.0
      COMP(F0, F1);
      IF GT JUMP 0x8206dd;                   // -> wr_usta_else_80.
      R0 = -0x40800000;                 // -1.0
      DM(19, I5) = R0;
      JUMP 0x820703;                         // -> wr_usta_fi_81.
.GLOBAL wr_usta_else_80.;
wr_usta_else_80.:
      R0 = DM(-17, I5);
      R1 = DM(-17, I5);
      F0 = F0 * F1;
      DM(41, I5) = R0;
      R0 = 0x41100000;                  // 9.0
      R1 = DM(41, I5);
      F0 = F0 * F1;
      R1 = 0x41d80000;                  // 27.0
      F0 = F1 + F0;
      I12 = 0x8206f4;                        // return address - 1: wr_usta_ret_82. - 1
      JUMP 0x821202;                         // -> wr_usta_sub_recip.
.GLOBAL wr_usta_ret_82.;
wr_usta_ret_82.:
      R1 = 0x41d80000;                  // 27.0
      R2 = DM(41, I5);
      F1 = F1 + F2;
      R2 = DM(-17, I5);
      F1 = F2 * F1;
      F0 = F1 * F0;
      DM(19, I5) = R0;
.GLOBAL wr_usta_fi_81.;
wr_usta_fi_81.:
.GLOBAL wr_usta_fi_79.;
wr_usta_fi_79.:
      R0 = DM(19, I5);
      I12 = 0x82070a;                        // return address - 1: wr_usta_ret_83. - 1
      JUMP 0x821202;                         // -> wr_usta_sub_recip.
.GLOBAL wr_usta_ret_83.;
wr_usta_ret_83.:
      R1 = 0x3f4ccccd;                  // 0.800000011920929
      F0 = F1 * F0;
      DM(-34, I5) = R0;
.GLOBAL wr_usta_else_77.;
wr_usta_else_77.:
      R0 = DM(-14, I5);
      DM(28, I3) = R0;
      DM(29, I3) = R0;
      R12 = DM(37, I5);
      R11 = 0x250;
      R12 = R11 + R12;
      I2 = R12;
      BIT SET MODE1 0x200000;
      NOP;
      R6 = DM(28, I3);
      R3 = DM(26, I3);
      F5 = DM(-8, I2);
      F4 = DM(4, I0);
      F2 = F4 * F6, F1 = DM(-20, I2);
      F0 = F4 - F1, DM(-20, I0) = F1;
      F0 = F0 * F3, DM(16, I0) = F2;
      DM(4, I0) = F0;
      DM(28, I0) = F5;
      F0 = DM(-32, I2);
      DM(-32, I0) = F0;
      F5 = DM(-6, I2);
      F4 = DM(6, I0);
      F2 = F4 * F6, F1 = DM(-18, I2);
      F0 = F4 - F1, DM(-18, I0) = F1;
      F0 = F0 * F3, DM(18, I0) = F2;
      DM(6, I0) = F0;
      DM(30, I0) = F5;
      F0 = DM(-30, I2);
      DM(-30, I0) = F0;
      F5 = DM(-4, I2);
      F4 = DM(8, I0);
      F2 = F4 * F6, F1 = DM(-16, I2);
      F0 = F4 - F1, DM(-16, I0) = F1;
      F0 = F0 * F3, DM(20, I0) = F2;
      DM(8, I0) = F0;
      DM(-32, I3) = F5;
      F0 = DM(-28, I2);
      DM(-28, I0) = F0;
      F5 = DM(-2, I2);
      F4 = DM(10, I0);
      F2 = F4 * F6, F1 = DM(-14, I2);
      F0 = F4 - F1, DM(-14, I0) = F1;
      F0 = F0 * F3, DM(22, I0) = F2;
      DM(10, I0) = F0;
      DM(-30, I3) = F5;
      F0 = DM(-26, I2);
      DM(-26, I0) = F0;
      F5 = DM(0, I2);
      F4 = DM(12, I0);
      F2 = F4 * F6, F1 = DM(-12, I2);
      F0 = F4 - F1, DM(-12, I0) = F1;
      F0 = F0 * F3, DM(24, I0) = F2;
      DM(12, I0) = F0;
      DM(-28, I3) = F5;
      F0 = DM(-24, I2);
      DM(-24, I0) = F0;
      F5 = DM(2, I2);
      F4 = DM(14, I0);
      F2 = F4 * F6, F1 = DM(-10, I2);
      F0 = F4 - F1, DM(-10, I0) = F1;
      F0 = F0 * F3, DM(26, I0) = F2;
      DM(14, I0) = F0;
      DM(-26, I3) = F5;
      F0 = DM(-22, I2);
      DM(-22, I0) = F0;
      BIT CLR MODE1 0x200000;
      NOP;
      R0 = R0 - R0;                     // 0
      R1 = DM(-27, I5);
      R0 = R0 OR R1;
      R1 = DM(-21, I5);
      R0 = R0 OR R1;
      R1 = DM(-29, I5);
      R0 = R0 OR R1;
      IF EQ JUMP 0x820b72;                   // -> wr_usta_else_84.
      R12 = DM(37, I5);
      R11 = 0x320;
      R12 = R11 + R12;
      I4 = R12;
      R0 = DM(I4, M6);
      DM(-56, I5) = R0;
      R0 = DM(I4, M6);
      DM(-37, I5) = R0;
      R0 = DM(I4, M6);
      DM(-36, I5) = R0;
      R0 = DM(I4, M6);
      DM(-31, I5) = R0;
      R0 = DM(I4, M6);
      DM(-16, I5) = R0;
      R0 = DM(I4, M6);
      DM(-9, I5) = R0;
      R0 = DM(I4, M6);
      DM(-11, I5) = R0;
      R0 = DM(I4, M6);
      DM(-7, I5) = R0;
      R0 = DM(I4, M6);
      DM(-6, I5) = R0;
      R0 = DM(I4, M6);
      DM(-5, I5) = R0;
      R0 = DM(I4, M6);
      DM(16, I5) = R0;
      R0 = DM(I4, M6);
      DM(27, I5) = R0;
      I1 = DM(-56, I5);
      I2 = DM(-37, I5);
      F4 = DM(-12, I1);
      DM(-10, I3) = F4;
      I1 = DM(-36, I5);
      F4 = DM(-12, I2);
      DM(-8, I3) = F4;
      I2 = DM(-31, I5);
      F4 = DM(-12, I1);
      DM(-6, I3) = F4;
      I1 = DM(-16, I5);
      F4 = DM(-12, I2);
      DM(-4, I3) = F4;
      I2 = DM(-9, I5);
      F4 = DM(-12, I1);
      DM(-2, I3) = F4;
      I1 = DM(-11, I5);
      F4 = DM(-12, I2);
      DM(0, I3) = F4;
      I2 = DM(-7, I5);
      F4 = DM(-12, I1);
      DM(-9, I3) = F4;
      I1 = DM(-6, I5);
      F4 = DM(-12, I2);
      DM(-7, I3) = F4;
      I2 = DM(-5, I5);
      F4 = DM(-12, I1);
      DM(-5, I3) = F4;
      I1 = DM(16, I5);
      F4 = DM(-12, I2);
      DM(-3, I3) = F4;
      I2 = DM(27, I5);
      F4 = DM(-12, I1);
      DM(-1, I3) = F4;
      F4 = DM(-12, I2);
      DM(1, I3) = F4;
      I1 = DM(-56, I5);
      I2 = DM(-37, I5);
      F4 = DM(0, I1);
      DM(-22, I3) = F4;
      I1 = DM(-36, I5);
      F4 = DM(0, I2);
      DM(-20, I3) = F4;
      I2 = DM(-31, I5);
      F4 = DM(0, I1);
      DM(-18, I3) = F4;
      I1 = DM(-16, I5);
      F4 = DM(0, I2);
      DM(-16, I3) = F4;
      I2 = DM(-9, I5);
      F4 = DM(0, I1);
      DM(-14, I3) = F4;
      I1 = DM(-11, I5);
      F4 = DM(0, I2);
      DM(-12, I3) = F4;
      I2 = DM(-7, I5);
      F4 = DM(0, I1);
      DM(-21, I3) = F4;
      I1 = DM(-6, I5);
      F4 = DM(0, I2);
      DM(-19, I3) = F4;
      I2 = DM(-5, I5);
      F4 = DM(0, I1);
      DM(-17, I3) = F4;
      I1 = DM(16, I5);
      F4 = DM(0, I2);
      DM(-15, I3) = F4;
      I2 = DM(27, I5);
      F4 = DM(0, I1);
      DM(-13, I3) = F4;
      F4 = DM(0, I2);
      DM(-11, I3) = F4;
      R4 = DM(29, I0);
      DM(-24, I3) = R4;
      R4 = DM(28, I0);
      DM(-23, I3) = R4;
      R0 = -0x4d28cdd5;                 // -2.5052107943679403e-08
      DM(2, I3) = R0;
      DM(3, I3) = R0;
      R0 = 0x3638ef1d;                  // 2.7557318844628753e-06
      DM(4, I3) = R0;
      DM(5, I3) = R0;
      R0 = -0x46aff2ff;                 // -0.00019841270113829523
      DM(6, I3) = R0;
      DM(7, I3) = R0;
      R0 = 0x3c088889;                  // 0.008333333767950535
      DM(8, I3) = R0;
      DM(9, I3) = R0;
      R0 = -0x41d55555;                 // -0.1666666716337204
      DM(10, I3) = R0;
      DM(11, I3) = R0;
      R0 = 0x40c90fdb;                  // 6.2831854820251465
      DM(12, I3) = R0;
      DM(13, I3) = R0;
      R0 = 0x3f000000;                  // 0.5
      DM(14, I3) = R0;
      DM(15, I3) = R0;
      R0 = -0x41000000;                 // -0.5
      DM(16, I3) = R0;
      DM(17, I3) = R0;
      R0 = DM(-38, I5);
      DM(18, I3) = R0;
      DM(19, I3) = R0;
      R0 = DM(12, I5);
      DM(20, I3) = R0;
      DM(21, I3) = R0;
      R0 = DM(15, I5);
      DM(22, I3) = R0;
      DM(23, I3) = R0;
      R0 = 0x3fc00000;                  // 1.5
      DM(24, I3) = R0;
      DM(25, I3) = R0;
      R0 = 0x3e19999a;                  // 0.15000000596046448
      R1 = DM(-54, I5);
      F0 = F0 * F1;
      DM(40, I5) = R0;
      R0 = DM(40, I5);
      DM(26, I3) = R0;
      DM(27, I3) = R0;
      R12 = DM(14, I5);
      R11 = 0x300;
      R12 = R11 + R12;
      I4 = R12;
      R15 = 0x20;
      LCNTR = R15, DO wr_usta_hwend_85. UNTIL LCE;
      BIT SET MODE1 0x200000;
      NOP;
      R1 = DM(22, I3);
      F8 = DM(-8, I0);
      F12 = DM(-32, I0);
      F8 = F8 + F12;
      R0 = TRUNC F8, F2 = DM(-22, I3);
      F12 = FLOAT R0, F4 = DM(18, I3);
      F4 = F2 * F4, F12 = F8 - F12, F0 = DM(-10, I3);
      F8 = F0 * F4, F9 = DM(14, I3);
      F14 = F8 + F12;
      DM(-32, I0) = F12;
      F4 = F9 + F14;
      F10 = DM(16, I3);
      R8 = TRUNC F4, F11 = DM(8, I3);
      F4 = FLOAT R8, F15 = DM(4, I3);
      F12 = F14 - F4;
      F10 = F10 - F12;
      NOP;
      F9 = F9 - F12, F0 = DM(12, I3);
      F12 = MIN(F9, F12), F2 = DM(2, I3);
      F4 = MAX(F10, F12), F10 = DM(6, I3);
      F3 = F0 * F4;
      F5 = F3 * F3;
      F9 = F2 * F5, F8 = DM(-6, I0);
      F2 = F9 + F15, F12 = DM(-30, I0);
      F13 = F2 * F5, F8 = F8 + F12;
      R0 = TRUNC F8, F2 = DM(-20, I3);
      F12 = FLOAT R0, F4 = DM(18, I3);
      F4 = F2 * F4, F12 = F8 - F12, F0 = DM(-8, I3);
      F8 = F0 * F4, F0 = F10 + F13, F9 = DM(14, I3);
      F13 = F0 * F5, F14 = F8 + F12, F8 = DM(10, I3);
      F2 = F13 + F11, DM(-30, I0) = F12;
      F13 = F2 * F5, F4 = F9 + F14, F2 = DM(20, I3);
      F0 = F3 * F5, F5 = F8 + F13, F10 = DM(16, I3);
      R8 = TRUNC F4, F11 = DM(8, I3);
      F4 = FLOAT R8, F15 = DM(4, I3);
      F12 = F14 - F4, F8 = DM(-20, I0);
      F0 = F0 * F5, F10 = F10 - F12, F14 = DM(4, I0);
      F5 = F3 + F0, F3 = DM(30, I0);
      F13 = F2 * F5, F9 = F9 - F12, F0 = DM(12, I3);
      F4 = F1 * F5, F12 = MIN(F9, F12), F2 = DM(2, I3);
      F9 = F3 * F4, F4 = MAX(F10, F12), F10 = DM(6, I3);
      F3 = F0 * F4, F4 = F8 + F14, DM(28, I0) = F5;
      F5 = F3 * F3, DM(-20, I0) = F4;
      F9 = F2 * F5, F0 = F9 + F13, F8 = DM(-4, I0);
      F0 = F0 * F4, F2 = F9 + F15, F12 = DM(-28, I0);
      F13 = F2 * F5, F8 = F8 + F12, DM(16, I0) = F0;
      R0 = TRUNC F8, F2 = DM(-18, I3);
      F12 = FLOAT R0, F4 = DM(18, I3);
      F4 = F2 * F4, F12 = F8 - F12, F0 = DM(-6, I3);
      F8 = F0 * F4, F0 = F10 + F13, F9 = DM(14, I3);
      F13 = F0 * F5, F14 = F8 + F12, F8 = DM(10, I3);
      F2 = F13 + F11, DM(-28, I0) = F12;
      F13 = F2 * F5, F4 = F9 + F14, F2 = DM(20, I3);
      F0 = F3 * F5, F5 = F8 + F13, F10 = DM(16, I3);
      R8 = TRUNC F4, F11 = DM(8, I3);
      F4 = FLOAT R8, F15 = DM(4, I3);
      F12 = F14 - F4, F8 = DM(-18, I0);
      F0 = F0 * F5, F10 = F10 - F12, F14 = DM(6, I0);
      F5 = F3 + F0, F3 = DM(-32, I3);
      F13 = F2 * F5, F9 = F9 - F12, F0 = DM(12, I3);
      F4 = F1 * F5, F12 = MIN(F9, F12), F2 = DM(2, I3);
      F9 = F3 * F4, F4 = MAX(F10, F12), F10 = DM(6, I3);
      F3 = F0 * F4, F4 = F8 + F14, DM(30, I0) = F5;
      F5 = F3 * F3, DM(-18, I0) = F4;
      F9 = F2 * F5, F0 = F9 + F13, F8 = DM(-2, I0);
      F0 = F0 * F4, F2 = F9 + F15, F12 = DM(-26, I0);
      F13 = F2 * F5, F8 = F8 + F12, DM(18, I0) = F0;
      R0 = TRUNC F8, F2 = DM(-16, I3);
      F12 = FLOAT R0, F4 = DM(18, I3);
      F4 = F2 * F4, F12 = F8 - F12, F0 = DM(-4, I3);
      F8 = F0 * F4, F0 = F10 + F13, F9 = DM(14, I3);
      F13 = F0 * F5, F14 = F8 + F12, F8 = DM(10, I3);
      F2 = F13 + F11, DM(-26, I0) = F12;
      F13 = F2 * F5, F4 = F9 + F14, F2 = DM(20, I3);
      F0 = F3 * F5, F5 = F8 + F13, F10 = DM(16, I3);
      R8 = TRUNC F4, F11 = DM(8, I3);
      F4 = FLOAT R8, F15 = DM(4, I3);
      F12 = F14 - F4, F8 = DM(-16, I0);
      F0 = F0 * F5, F10 = F10 - F12, F14 = DM(8, I0);
      F5 = F3 + F0, F3 = DM(-30, I3);
      F13 = F2 * F5, F9 = F9 - F12, F0 = DM(12, I3);
      F4 = F1 * F5, F12 = MIN(F9, F12), F2 = DM(2, I3);
      F9 = F3 * F4, F4 = MAX(F10, F12), F10 = DM(6, I3);
      F3 = F0 * F4, F4 = F8 + F14, DM(-32, I3) = F5;
      F5 = F3 * F3, DM(-16, I0) = F4;
      F9 = F2 * F5, F0 = F9 + F13, F8 = DM(0, I0);
      F0 = F0 * F4, F2 = F9 + F15, F12 = DM(-24, I0);
      F13 = F2 * F5, F8 = F8 + F12, DM(20, I0) = F0;
      R0 = TRUNC F8, F2 = DM(-14, I3);
      F12 = FLOAT R0, F4 = DM(18, I3);
      F4 = F2 * F4, F12 = F8 - F12, F0 = DM(-2, I3);
      F8 = F0 * F4, F0 = F10 + F13, F9 = DM(14, I3);
      F13 = F0 * F5, F14 = F8 + F12, F8 = DM(10, I3);
      F2 = F13 + F11, DM(-24, I0) = F12;
      F13 = F2 * F5, F4 = F9 + F14, F2 = DM(20, I3);
      F0 = F3 * F5, F5 = F8 + F13, F10 = DM(16, I3);
      R8 = TRUNC F4, F11 = DM(8, I3);
      F4 = FLOAT R8, F15 = DM(4, I3);
      F12 = F14 - F4, F8 = DM(-14, I0);
      F0 = F0 * F5, F10 = F10 - F12, F14 = DM(10, I0);
      F5 = F3 + F0, F3 = DM(-28, I3);
      F13 = F2 * F5, F9 = F9 - F12, F0 = DM(12, I3);
      F4 = F1 * F5, F12 = MIN(F9, F12), F2 = DM(2, I3);
      F9 = F3 * F4, F4 = MAX(F10, F12), F10 = DM(6, I3);
      F3 = F0 * F4, F4 = F8 + F14, DM(-30, I3) = F5;
      F5 = F3 * F3, DM(-14, I0) = F4;
      F9 = F2 * F5, F0 = F9 + F13, F8 = DM(2, I0);
      F0 = F0 * F4, F2 = F9 + F15, F12 = DM(-22, I0);
      F13 = F2 * F5, F8 = F8 + F12, DM(22, I0) = F0;
      R0 = TRUNC F8, F2 = DM(-12, I3);
      F12 = FLOAT R0, F4 = DM(18, I3);
      F4 = F2 * F4, F12 = F8 - F12, F0 = DM(0, I3);
      F8 = F0 * F4, F0 = F10 + F13, F9 = DM(14, I3);
      F13 = F0 * F5, F14 = F8 + F12, F8 = DM(10, I3);
      F2 = F13 + F11, DM(-22, I0) = F12;
      F13 = F2 * F5, F4 = F9 + F14, F2 = DM(20, I3);
      F0 = F3 * F5, F5 = F8 + F13, F10 = DM(16, I3);
      R8 = TRUNC F4, F11 = DM(8, I3);
      F4 = FLOAT R8, F15 = DM(4, I3);
      F12 = F14 - F4, F8 = DM(-12, I0);
      F0 = F0 * F5, F10 = F10 - F12, F14 = DM(12, I0);
      F5 = F3 + F0, F3 = DM(-26, I3);
      F13 = F2 * F5, F9 = F9 - F12, F0 = DM(12, I3);
      F4 = F1 * F5, F12 = MIN(F9, F12), F2 = DM(2, I3);
      F9 = F3 * F4, F4 = MAX(F10, F12), F10 = DM(6, I3);
      F3 = F0 * F4, F4 = F8 + F14, DM(-28, I3) = F5;
      F5 = F3 * F3, DM(-12, I0) = F4;
      F9 = F2 * F5, F0 = F9 + F13;
      F0 = F0 * F4, F2 = F9 + F15;
      F13 = F2 * F5, DM(24, I0) = F0;
      NOP;
      NOP;
      NOP;
      F0 = F10 + F13;
      F13 = F0 * F5, F8 = DM(10, I3);
      F2 = F13 + F11;
      F13 = F2 * F5, F2 = DM(20, I3);
      F0 = F3 * F5, F5 = F8 + F13;
      NOP;
      NOP;
      F8 = DM(-10, I0);
      F0 = F0 * F5, F14 = DM(14, I0);
      F5 = F3 + F0, F3 = DM(-24, I3);
      F13 = F2 * F5;
      F4 = F1 * F5;
      F9 = F3 * F4;
      F4 = F8 + F14, DM(-26, I3) = F5;
      DM(-10, I0) = F4;
      F0 = F9 + F13;
      F0 = F0 * F4;
      DM(26, I0) = F0;
      BIT CLR MODE1 0x200000;
      NOP;
      F1 = DM(28, I0);
      F5 = DM(24, I3);
      F1 = F5 * F1, F6 = DM(-20, I0);
      F1 = F1 * F6, F7 = DM(30, I0);
      F9 = DM(26, I3);
      F2 = DM(16, I0);
      R8 = R8 - R8;                     // 0.0
      I1 = DM(-56, I5);
      I2 = DM(-37, I5);
      F8 = F8 + F2, F2 = DM(18, I0);
      F7 = F9 * F7, F4 = DM(0, I1);
      F1 = F1 + F7, DM(-22, I3) = F4;
      DM(32, I4) = R1;
      I1 = DM(-36, I5);
      F8 = F8 + F2, F2 = DM(20, I0);
      F4 = DM(0, I2);
      DM(-20, I3) = F4;
      I2 = DM(-31, I5);
      F8 = F8 + F2, F2 = DM(22, I0);
      F4 = DM(0, I1);
      DM(-18, I3) = F4;
      I1 = DM(-16, I5);
      F8 = F8 + F2, F2 = DM(24, I0);
      F4 = DM(0, I2);
      DM(-16, I3) = F4;
      I2 = DM(-9, I5);
      F8 = F8 + F2, F2 = DM(26, I0);
      F4 = DM(0, I1);
      DM(-14, I3) = F4;
      I1 = DM(-11, I5);
      F8 = F8 + F2, F2 = DM(17, I0);
      F4 = DM(0, I2);
      DM(-12, I3) = F4;
      I2 = DM(-7, I5);
      F8 = F8 + F2, F2 = DM(19, I0);
      F4 = DM(0, I1);
      DM(-21, I3) = F4;
      I1 = DM(-6, I5);
      F8 = F8 + F2, F2 = DM(21, I0);
      F4 = DM(0, I2);
      DM(-19, I3) = F4;
      I2 = DM(-5, I5);
      F8 = F8 + F2, F2 = DM(23, I0);
      F4 = DM(0, I1);
      DM(-17, I3) = F4;
      I1 = DM(16, I5);
      F8 = F8 + F2, F2 = DM(25, I0);
      F4 = DM(0, I2);
      DM(-15, I3) = F4;
      I2 = DM(27, I5);
      F8 = F8 + F2, F2 = DM(27, I0);
      F4 = DM(0, I1);
      DM(-13, I3) = F4;
      F8 = F8 + F2;
      F4 = DM(0, I2);
      DM(-11, I3) = F4;
      R4 = DM(29, I0);
      DM(-24, I3) = R4;
      R4 = DM(28, I0);
      DM(-23, I3) = R4;
.GLOBAL wr_usta_hwend_85.;
wr_usta_hwend_85.:
      DM(I4, M6) = F8;
      JUMP 0x820d7f;                         // -> wr_usta_fi_86.
.GLOBAL wr_usta_else_84.;
wr_usta_else_84.:
      R0 = -0x4d28cdd5;                 // -2.5052107943679403e-08
      DM(2, I3) = R0;
      DM(3, I3) = R0;
      R0 = 0x3638ef1d;                  // 2.7557318844628753e-06
      DM(4, I3) = R0;
      DM(5, I3) = R0;
      R0 = -0x46aff2ff;                 // -0.00019841270113829523
      DM(6, I3) = R0;
      DM(7, I3) = R0;
      R0 = 0x3c088889;                  // 0.008333333767950535
      DM(8, I3) = R0;
      DM(9, I3) = R0;
      R0 = -0x41d55555;                 // -0.1666666716337204
      DM(10, I3) = R0;
      DM(11, I3) = R0;
      R0 = 0x40c90fdb;                  // 6.2831854820251465
      DM(12, I3) = R0;
      DM(13, I3) = R0;
      R0 = 0x3f000000;                  // 0.5
      DM(14, I3) = R0;
      DM(15, I3) = R0;
      R0 = -0x41000000;                 // -0.5
      DM(16, I3) = R0;
      DM(17, I3) = R0;
      R12 = DM(14, I5);
      R11 = 0x300;
      R12 = R11 + R12;
      I4 = R12;
      R15 = 0x20;
      LCNTR = R15, DO wr_usta_hwend_87. UNTIL LCE;
      BIT SET MODE1 0x200000;
      NOP;
      F8 = DM(-8, I0);
      F12 = DM(-32, I0);
      F8 = F8 + F12, F9 = DM(14, I3);
      R12 = TRUNC F8, F11 = DM(16, I3);
      F12 = FLOAT R12;
      F13 = DM(4, I0);
      F8 = F8 - F12;
      F12 = F8 + F9;
      F5 = DM(2, I3);
      R10 = TRUNC F12;
      F12 = FLOAT R10, F14 = DM(6, I3);
      F12 = F8 - F12;
      NOP;
      F0 = F11 - F12, DM(-32, I0) = F8;
      F2 = DM(12, I3);
      F9 = F9 - F12, F1 = DM(8, I3);
      F8 = DM(-20, I0);
      F9 = MIN(F9, F12);
      F4 = MAX(F9, F0);
      F4 = F2 * F4, F3 = F8 + F13, F8 = DM(-6, I0);
      F0 = F4 * F4, F12 = DM(-30, I0);
      F5 = F0 * F5, F8 = F8 + F12, F9 = DM(14, I3);
      R12 = TRUNC F8, F11 = DM(16, I3);
      F12 = FLOAT R12, F6 = DM(4, I3);
      F5 = F5 + F6, F13 = DM(6, I0);
      F10 = F0 * F5, F8 = F8 - F12;
      F12 = F8 + F9;
      F7 = F0 * F4, F6 = F10 + F14, F5 = DM(2, I3);
      R10 = TRUNC F12, DM(-20, I0) = F3;
      F12 = FLOAT R10, F14 = DM(6, I3);
      F6 = F0 * F6, F12 = F8 - F12, F10 = DM(10, I3);
      F6 = F6 + F1;
      F15 = F0 * F6, F0 = F11 - F12, DM(-30, I0) = F8;
      F1 = F15 + F10, F2 = DM(12, I3);
      F15 = F1 * F7, F9 = F9 - F12, F1 = DM(8, I3);
      F4 = F4 + F15, F8 = DM(-18, I0);
      F3 = F3 * F4, F9 = MIN(F9, F12), DM(28, I0) = F4;
      F4 = MAX(F9, F0), DM(16, I0) = F3;
      F4 = F2 * F4, F3 = F8 + F13, F8 = DM(-4, I0);
      F0 = F4 * F4, F12 = DM(-28, I0);
      F5 = F0 * F5, F8 = F8 + F12, F9 = DM(14, I3);
      R12 = TRUNC F8, F11 = DM(16, I3);
      F12 = FLOAT R12, F6 = DM(4, I3);
      F5 = F5 + F6, F13 = DM(8, I0);
      F10 = F0 * F5, F8 = F8 - F12;
      F12 = F8 + F9;
      F7 = F0 * F4, F6 = F10 + F14, F5 = DM(2, I3);
      R10 = TRUNC F12, DM(-18, I0) = F3;
      F12 = FLOAT R10, F14 = DM(6, I3);
      F6 = F0 * F6, F12 = F8 - F12, F10 = DM(10, I3);
      F6 = F6 + F1;
      F15 = F0 * F6, F0 = F11 - F12, DM(-28, I0) = F8;
      F1 = F15 + F10, F2 = DM(12, I3);
      F15 = F1 * F7, F9 = F9 - F12, F1 = DM(8, I3);
      F4 = F4 + F15, F8 = DM(-16, I0);
      F3 = F3 * F4, F9 = MIN(F9, F12), DM(30, I0) = F4;
      F4 = MAX(F9, F0), DM(18, I0) = F3;
      F4 = F2 * F4, F3 = F8 + F13, F8 = DM(-2, I0);
      F0 = F4 * F4, F12 = DM(-26, I0);
      F5 = F0 * F5, F8 = F8 + F12, F9 = DM(14, I3);
      R12 = TRUNC F8, F11 = DM(16, I3);
      F12 = FLOAT R12, F6 = DM(4, I3);
      F5 = F5 + F6, F13 = DM(10, I0);
      F10 = F0 * F5, F8 = F8 - F12;
      F12 = F8 + F9;
      F7 = F0 * F4, F6 = F10 + F14, F5 = DM(2, I3);
      R10 = TRUNC F12, DM(-16, I0) = F3;
      F12 = FLOAT R10, F14 = DM(6, I3);
      F6 = F0 * F6, F12 = F8 - F12, F10 = DM(10, I3);
      F6 = F6 + F1;
      F15 = F0 * F6, F0 = F11 - F12, DM(-26, I0) = F8;
      F1 = F15 + F10, F2 = DM(12, I3);
      F15 = F1 * F7, F9 = F9 - F12, F1 = DM(8, I3);
      F4 = F4 + F15, F8 = DM(-14, I0);
      F3 = F3 * F4, F9 = MIN(F9, F12), DM(-32, I3) = F4;
      F4 = MAX(F9, F0), DM(20, I0) = F3;
      F4 = F2 * F4, F3 = F8 + F13, F8 = DM(0, I0);
      F0 = F4 * F4, F12 = DM(-24, I0);
      F5 = F0 * F5, F8 = F8 + F12, F9 = DM(14, I3);
      R12 = TRUNC F8, F11 = DM(16, I3);
      F12 = FLOAT R12, F6 = DM(4, I3);
      F5 = F5 + F6, F13 = DM(12, I0);
      F10 = F0 * F5, F8 = F8 - F12;
      F12 = F8 + F9;
      F7 = F0 * F4, F6 = F10 + F14, F5 = DM(2, I3);
      R10 = TRUNC F12, DM(-14, I0) = F3;
      F12 = FLOAT R10, F14 = DM(6, I3);
      F6 = F0 * F6, F12 = F8 - F12, F10 = DM(10, I3);
      F6 = F6 + F1;
      F15 = F0 * F6, F0 = F11 - F12, DM(-24, I0) = F8;
      F1 = F15 + F10, F2 = DM(12, I3);
      F15 = F1 * F7, F9 = F9 - F12, F1 = DM(8, I3);
      F4 = F4 + F15, F8 = DM(-12, I0);
      F3 = F3 * F4, F9 = MIN(F9, F12), DM(-30, I3) = F4;
      F4 = MAX(F9, F0), DM(22, I0) = F3;
      F4 = F2 * F4, F3 = F8 + F13, F8 = DM(2, I0);
      F0 = F4 * F4, F12 = DM(-22, I0);
      F5 = F0 * F5, F8 = F8 + F12, F9 = DM(14, I3);
      R12 = TRUNC F8, F11 = DM(16, I3);
      F12 = FLOAT R12, F6 = DM(4, I3);
      F5 = F5 + F6, F13 = DM(14, I0);
      F10 = F0 * F5, F8 = F8 - F12;
      F12 = F8 + F9;
      F7 = F0 * F4, F6 = F10 + F14, F5 = DM(2, I3);
      R10 = TRUNC F12, DM(-12, I0) = F3;
      F12 = FLOAT R10, F14 = DM(6, I3);
      F6 = F0 * F6, F12 = F8 - F12, F10 = DM(10, I3);
      F6 = F6 + F1;
      F15 = F0 * F6, F0 = F11 - F12, DM(-22, I0) = F8;
      F1 = F15 + F10, F2 = DM(12, I3);
      F15 = F1 * F7, F9 = F9 - F12, F1 = DM(8, I3);
      F4 = F4 + F15, F8 = DM(-10, I0);
      F3 = F3 * F4, F9 = MIN(F9, F12), DM(-28, I3) = F4;
      F4 = MAX(F9, F0), DM(24, I0) = F3;
      F4 = F2 * F4, F3 = F8 + F13;
      F0 = F4 * F4;
      F5 = F0 * F5;
      NOP;
      F6 = DM(4, I3);
      F5 = F5 + F6;
      F10 = F0 * F5;
      NOP;
      F7 = F0 * F4, F6 = F10 + F14;
      DM(-10, I0) = F3;
      NOP;
      F6 = F0 * F6, F10 = DM(10, I3);
      F6 = F6 + F1;
      F15 = F0 * F6;
      F1 = F15 + F10;
      F15 = F1 * F7;
      F4 = F4 + F15;
      F3 = F3 * F4, DM(-26, I3) = F4;
      DM(26, I0) = F3;
      BIT CLR MODE1 0x200000;
      NOP;
      F2 = DM(16, I0);
      R8 = R8 - R8;                     // 0.0
      F8 = F8 + F2, F2 = DM(18, I0);
      F8 = F8 + F2, F2 = DM(20, I0);
      F8 = F8 + F2, F2 = DM(22, I0);
      F8 = F8 + F2, F2 = DM(24, I0);
      F8 = F8 + F2, F2 = DM(26, I0);
      F8 = F8 + F2, F2 = DM(17, I0);
      F8 = F8 + F2, F2 = DM(19, I0);
      F8 = F8 + F2, F2 = DM(21, I0);
      F8 = F8 + F2, F2 = DM(23, I0);
      F8 = F8 + F2, F2 = DM(25, I0);
      F8 = F8 + F2, F2 = DM(27, I0);
      F8 = F8 + F2;
.GLOBAL wr_usta_hwend_87.;
wr_usta_hwend_87.:
      DM(I4, M6) = F8;
.GLOBAL wr_usta_fi_86.;
wr_usta_fi_86.:
      R12 = DM(37, I5);
      R11 = 0x250;
      R12 = R11 + R12;
      I2 = R12;
      BIT SET MODE1 0x200000;
      NOP;
      R0 = DM(-32, I0);
      R1 = DM(-30, I0);
      R2 = DM(-28, I0);
      R3 = DM(-26, I0);
      R4 = DM(-24, I0);
      R5 = DM(-22, I0);
      DM(-32, I2) = R0;
      DM(-30, I2) = R1;
      DM(-28, I2) = R2;
      DM(-26, I2) = R3;
      DM(-24, I2) = R4;
      DM(-22, I2) = R5;
      R0 = DM(-20, I0);
      R1 = DM(-18, I0);
      R2 = DM(-16, I0);
      R3 = DM(-14, I0);
      R4 = DM(-12, I0);
      R5 = DM(-10, I0);
      DM(-20, I2) = R0;
      DM(-18, I2) = R1;
      DM(-16, I2) = R2;
      DM(-14, I2) = R3;
      DM(-12, I2) = R4;
      DM(-10, I2) = R5;
      R0 = DM(28, I0);
      R1 = DM(30, I0);
      R2 = DM(-32, I3);
      R3 = DM(-30, I3);
      R4 = DM(-28, I3);
      R5 = DM(-26, I3);
      DM(-8, I2) = R0;
      DM(-6, I2) = R1;
      DM(-4, I2) = R2;
      DM(-2, I2) = R3;
      DM(0, I2) = R4;
      DM(2, I2) = R5;
      BIT CLR MODE1 0x200000;
      NOP;
      R12 = DM(37, I5);
      I2 = R12;
      R0 = DM(-29, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x820e23;                   // -> wr_usta_else_88.
      R0 = DM(4, I2);
      R12 = DM(14, I5);
      R11 = 0x300;
      R12 = R11 + R12;
      I1 = R12;
      R12 = DM(14, I5);
      R11 = 0x380;
      R12 = R11 + R12;
      I2 = R12;
      R3 = -0x1f;
      R4 = DM(-47, I5);
      R15 = 0x20;
      LCNTR = R15, DO wr_usta_hwend_89. UNTIL LCE;
      R1 = LSHIFT R0 BY 13;
      R0 = R0 XOR R1, F5 = DM(I2, M6);
      R1 = LSHIFT R0 BY -17;
      R0 = R0 XOR R1, F6 = DM(0, I1);
      R1 = LSHIFT R0 BY 5;
      R0 = R0 XOR R1;
      F2 = FLOAT R0 BY R3;
      F2 = F4 * F2;
      F2 = F2 * F5;
      F6 = F6 + F2;
.GLOBAL wr_usta_hwend_89.;
wr_usta_hwend_89.:
      DM(I1, M6) = F6;
      R12 = DM(37, I5);
      I2 = R12;
      DM(4, I2) = R0;
.GLOBAL wr_usta_else_88.;
wr_usta_else_88.:
      R0 = DM(-28, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x820f16;                   // -> wr_usta_else_90.
      R12 = DM(14, I5);
      R11 = 0x300;
      R12 = R11 + R12;
      I1 = R12;
      R12 = DM(14, I5);
      R11 = 0x268;
      R12 = R11 + R12;
      I3 = R12;
      R0 = DM(11, I2);
      DM(0, I3) = R0;
      R0 = DM(12, I2);
      DM(1, I3) = R0;
      R0 = DM(13, I2);
      DM(2, I3) = R0;
      R0 = DM(14, I2);
      DM(3, I3) = R0;
      R0 = DM(15, I2);
      DM(4, I3) = R0;
      R0 = DM(16, I2);
      DM(5, I3) = R0;
      R0 = DM(17, I2);
      DM(6, I3) = R0;
      R0 = DM(18, I2);
      DM(7, I3) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(8, I3) = R0;
      R0 = DM(-52, I5);
      DM(9, I3) = R0;
      R0 = DM(-51, I5);
      DM(10, I3) = R0;
      R0 = DM(-50, I5);
      DM(11, I3) = R0;
      R0 = DM(-49, I5);
      DM(12, I3) = R0;
      R0 = DM(-48, I5);
      DM(13, I3) = R0;
      R0 = DM(-45, I5);
      DM(14, I3) = R0;
      R15 = 0x1f;
      R0 = DM(9, I3);
      R13 = DM(8, I3);
      R5 = DM(10, I3);
      R1 = DM(11, I3);
      R7 = DM(12, I3);
      R3 = DM(13, I3);
      R11 = DM(14, I3);
      F4 = DM(I1, M6);
      F12 = DM(0, I3);
      NOP;
      F9 = F0 * F4;
      LCNTR = R15, DO wr_usta_hwend_91. UNTIL LCE;
      F9 = F13 - F9, F6 = DM(1, I3);
      F9 = F0 * F6, F12 = F9 + F12, F8 = DM(4, I3);
      F14 = F3 * F4, F6 = F9 + F12, F2 = DM(3, I3);
      F12 = F5 * F6, F9 = DM(6, I3);
      F10 = F13 - F12, F12 = DM(2, I3);
      F12 = F2 * F5, F10 = F10 + F12, F2 = DM(7, I3);
      F10 = F2 * F7, F2 = F10 + F12, DM(1, I3) = F6;
      F6 = F1 * F2, DM(2, I3) = F6;
      F12 = F13 - F6, F6 = DM(5, I3);
      F12 = F1 * F6, F8 = F8 + F12, DM(4, I3) = F2;
      F8 = F8 + F12, DM(3, I3) = F2;
      F4 = F7 * F8, DM(0, I3) = F4;
      F12 = F13 - F4, DM(6, I3) = F8;
      F12 = F12 + F9, DM(5, I3) = F8;
      F6 = F12 + F10, F4 = DM(I1, M6);
      F8 = F6 * F11, F12 = DM(0, I3);
      F8 = F14 + F8, DM(7, I3) = F6;
.GLOBAL wr_usta_hwend_91.;
wr_usta_hwend_91.:
      F9 = F0 * F4, DM(-2, I1) = F8;
      F9 = F13 - F9, F6 = DM(1, I3);
      F9 = F0 * F6, F12 = F9 + F12, F8 = DM(4, I3);
      F14 = F3 * F4, F6 = F9 + F12, F2 = DM(3, I3);
      F12 = F5 * F6, F9 = DM(6, I3);
      F10 = F13 - F12, F12 = DM(2, I3);
      F12 = F2 * F5, F10 = F10 + F12, F2 = DM(7, I3);
      F10 = F2 * F7, F2 = F10 + F12, DM(1, I3) = F6;
      F6 = F1 * F2, DM(2, I3) = F6;
      F12 = F13 - F6, F6 = DM(5, I3);
      F12 = F1 * F6, F8 = F8 + F12, DM(4, I3) = F2;
      F8 = F8 + F12, DM(3, I3) = F2;
      F4 = F7 * F8, DM(0, I3) = F4;
      F12 = F13 - F4, DM(6, I3) = F8;
      F12 = F12 + F9, DM(5, I3) = F8;
      F6 = F12 + F10;
      F8 = F6 * F11;
      F8 = F14 + F8, DM(7, I3) = F6;
      DM(-1, I1) = F8;
      R0 = DM(0, I3);
      DM(11, I2) = R0;
      R0 = DM(1, I3);
      DM(12, I2) = R0;
      R0 = DM(2, I3);
      DM(13, I2) = R0;
      R0 = DM(3, I3);
      DM(14, I2) = R0;
      R0 = DM(4, I3);
      DM(15, I2) = R0;
      R0 = DM(5, I3);
      DM(16, I2) = R0;
      R0 = DM(6, I3);
      DM(17, I2) = R0;
      R0 = DM(7, I3);
      DM(18, I2) = R0;
.GLOBAL wr_usta_else_90.;
wr_usta_else_90.:
      R12 = DM(14, I5);
      R11 = 0x280;
      R12 = R11 + R12;
      I1 = R12;
      R0 = 0x41d80000;                  // 27.0
      DM(-32, I1) = R0;
      DM(-31, I1) = R0;
      R0 = 0x41100000;                  // 9.0
      DM(-30, I1) = R0;
      DM(-29, I1) = R0;
      R0 = 0x40400000;                  // 3.0
      DM(-28, I1) = R0;
      DM(-27, I1) = R0;
      R0 = -0x3fc00000;                 // -3.0
      DM(-26, I1) = R0;
      DM(-25, I1) = R0;
      R0 = 0x7ef311c7;
      DM(-24, I1) = R0;
      DM(-23, I1) = R0;
      R0 = 0x40000000;                  // 2.0
      DM(-22, I1) = R0;
      DM(-21, I1) = R0;
      R0 = 0x3f800000;                  // 1.0
      DM(-20, I1) = R0;
      DM(-19, I1) = R0;
      R0 = -0x40800000;                 // -1.0
      DM(-18, I1) = R0;
      DM(-17, I1) = R0;
      R0 = 0x403fffff;                  // 2.999999761581421
      DM(-16, I1) = R0;
      DM(-15, I1) = R0;
      R0 = 0x4b000000;                  // 8388608.0
      DM(-14, I1) = R0;
      DM(-13, I1) = R0;
      R0 = DM(-8, I5);
      DM(-12, I1) = R0;
      DM(-11, I1) = R0;
      R0 = DM(-26, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x820f99;                   // -> wr_usta_else_92.
      R12 = DM(14, I5);
      R11 = 0x280;
      R12 = R11 + R12;
      I1 = R12;
      R0 = DM(-17, I5);
      DM(-10, I1) = R0;
      DM(-9, I1) = R0;
      R0 = DM(-34, I5);
      DM(-8, I1) = R0;
      DM(-7, I1) = R0;
      I12 = 0x820f89;                        // return address - 1: wr_usta_rret_93. - 1
      JUMP 0x8210f8;                         // -> wr_usta_rt_st_out.
.GLOBAL wr_usta_rret_93.;
wr_usta_rret_93.:
      R12 = DM(14, I5);
      R11 = 0x280;
      R12 = R11 + R12;
      I1 = R12;
      R0 = 0x3f800000;                  // 1.0
      DM(-12, I1) = R0;
      DM(-11, I1) = R0;
.GLOBAL wr_usta_else_92.;
wr_usta_else_92.:
      R12 = DM(14, I5);
      R11 = 0x280;
      R12 = R11 + R12;
      I1 = R12;
      R0 = 0x3f8ccccd;                  // 1.100000023841858
      DM(-10, I1) = R0;
      DM(-9, I1) = R0;
      R0 = 0x3f68ba2e;                  // 0.9090908765792847
      DM(-8, I1) = R0;
      DM(-7, I1) = R0;
      I12 = 0x820fb4;                        // return address - 1: wr_usta_rret_94. - 1
      JUMP 0x8210f8;                         // -> wr_usta_rt_st_out.
.GLOBAL wr_usta_rret_94.;
wr_usta_rret_94.:
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x254a60;
      R12 = R11 + R12;
      I1 = R12;
      R12 = DM(0, I1);
      I1 = R12;
      R12 = DM(14, I5);
      R11 = 0x300;
      R12 = R11 + R12;
      I4 = R12;
      R15 = 0x10;
      LCNTR = R15, DO wr_usta_hwend_95. UNTIL LCE;
      R0 = DM(I4, M6);
      R13 = DM(I4, M6);
      DM(I1, M6) = F0;
.GLOBAL wr_usta_hwend_95.;
wr_usta_hwend_95.:
      DM(I1, M6) = F13;
      R12 = DM(37, I5);
      I2 = R12;
      R0 = DM(7, I2);
      R1 = 0x3a2ec33e;                  // 0.0006666666595265269
      F0 = F0 + F1;
      DM(7, I2) = R0;
      R0 = DM(18, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF EQ JUMP 0x82102e;                   // -> wr_usta_else_96.
      R0 = DM(18, I5);
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      R1 = 0x40000000;                  // 2.0
      F0 = F1 * F0;
      R1 = 0x3e99999a;                  // 0.30000001192092896
      F0 = F1 + F0;
      DM(26, I5) = R0;
      R1 = 0x3e143bf7;                  // 0.14475999772548676
      F0 = F0 * F1;
      R1 = 0x3d000000;                  // 0.03125
      F0 = F0 * F1;
      R1 = 0x473b8000;                  // 48000.0
      F0 = F0 * F1;
      I12 = 0x821015;                        // return address - 1: wr_usta_ret_97. - 1
      JUMP 0x821202;                         // -> wr_usta_sub_recip.
.GLOBAL wr_usta_ret_97.;
wr_usta_ret_97.:
      R1 = 0x40dd0cb3;                  // 6.907800197601318
      F0 = F1 * F0;
      R1 = R1 - R1;                     // 0.0
      F0 = F1 - F0;
      R1 = 0x3fb8aa3b;                  // 1.4426950216293335
      F0 = F0 * F1;
      I12 = 0x821027;                        // return address - 1: wr_usta_ret_98. - 1
      JUMP 0x8211b2;                         // -> wr_usta_sub_o_exp2.
.GLOBAL wr_usta_ret_98.;
wr_usta_ret_98.:
      R1 = DM(9, I2);
      F0 = F1 * F0;
      DM(9, I2) = R0;
.GLOBAL wr_usta_else_96.;
wr_usta_else_96.:
.GLOBAL wr_usta_fi_68.;
wr_usta_fi_68.:
      I12 = DM(-63, I5);
      JUMP (M14, I12);
.GLOBAL wr_usta_rt_st_twelve.;
wr_usta_rt_st_twelve.:
      DM(-62, I5) = I12;                // the return address, in its own word
      R1 = LSHIFT R0 BY 13;
      R0 = R0 XOR R1;
      R1 = LSHIFT R0 BY -17;
      R0 = R0 XOR R1;
      R1 = LSHIFT R0 BY 5;
      R0 = R0 XOR R1;
      F2 = FLOAT R0 BY R3;
      R1 = LSHIFT R0 BY 13;
      R0 = R0 XOR R1, DM(0, I1) = F2;
      R1 = LSHIFT R0 BY -17;
      R0 = R0 XOR R1;
      R1 = LSHIFT R0 BY 5;
      R0 = R0 XOR R1;
      F2 = FLOAT R0 BY R3;
      R1 = LSHIFT R0 BY 13;
      R0 = R0 XOR R1, DM(2, I1) = F2;
      R1 = LSHIFT R0 BY -17;
      R0 = R0 XOR R1;
      R1 = LSHIFT R0 BY 5;
      R0 = R0 XOR R1;
      F2 = FLOAT R0 BY R3;
      R1 = LSHIFT R0 BY 13;
      R0 = R0 XOR R1, DM(4, I1) = F2;
      R1 = LSHIFT R0 BY -17;
      R0 = R0 XOR R1;
      R1 = LSHIFT R0 BY 5;
      R0 = R0 XOR R1;
      F2 = FLOAT R0 BY R3;
      R1 = LSHIFT R0 BY 13;
      R0 = R0 XOR R1, DM(6, I1) = F2;
      R1 = LSHIFT R0 BY -17;
      R0 = R0 XOR R1;
      R1 = LSHIFT R0 BY 5;
      R0 = R0 XOR R1;
      F2 = FLOAT R0 BY R3;
      R1 = LSHIFT R0 BY 13;
      R0 = R0 XOR R1, DM(8, I1) = F2;
      R1 = LSHIFT R0 BY -17;
      R0 = R0 XOR R1;
      R1 = LSHIFT R0 BY 5;
      R0 = R0 XOR R1;
      F2 = FLOAT R0 BY R3;
      R1 = LSHIFT R0 BY 13;
      R0 = R0 XOR R1, DM(10, I1) = F2;
      R1 = LSHIFT R0 BY -17;
      R0 = R0 XOR R1;
      R1 = LSHIFT R0 BY 5;
      R0 = R0 XOR R1;
      F2 = FLOAT R0 BY R3;
      R1 = LSHIFT R0 BY 13;
      R0 = R0 XOR R1, DM(1, I1) = F2;
      R1 = LSHIFT R0 BY -17;
      R0 = R0 XOR R1;
      R1 = LSHIFT R0 BY 5;
      R0 = R0 XOR R1;
      F2 = FLOAT R0 BY R3;
      R1 = LSHIFT R0 BY 13;
      R0 = R0 XOR R1, DM(3, I1) = F2;
      R1 = LSHIFT R0 BY -17;
      R0 = R0 XOR R1;
      R1 = LSHIFT R0 BY 5;
      R0 = R0 XOR R1;
      F2 = FLOAT R0 BY R3;
      R1 = LSHIFT R0 BY 13;
      R0 = R0 XOR R1, DM(5, I1) = F2;
      R1 = LSHIFT R0 BY -17;
      R0 = R0 XOR R1;
      R1 = LSHIFT R0 BY 5;
      R0 = R0 XOR R1;
      F2 = FLOAT R0 BY R3;
      R1 = LSHIFT R0 BY 13;
      R0 = R0 XOR R1, DM(7, I1) = F2;
      R1 = LSHIFT R0 BY -17;
      R0 = R0 XOR R1;
      R1 = LSHIFT R0 BY 5;
      R0 = R0 XOR R1;
      F2 = FLOAT R0 BY R3;
      R1 = LSHIFT R0 BY 13;
      R0 = R0 XOR R1, DM(9, I1) = F2;
      R1 = LSHIFT R0 BY -17;
      R0 = R0 XOR R1;
      R1 = LSHIFT R0 BY 5;
      R0 = R0 XOR R1;
      F2 = FLOAT R0 BY R3;
      DM(11, I1) = R2;
      I12 = DM(-62, I5);
      JUMP (M14, I12);
.GLOBAL wr_usta_rt_st_out.;
wr_usta_rt_st_out.:
      DM(-61, I5) = I12;                // the return address, in its own word
      R12 = DM(14, I5);
      R11 = 0x300;
      R12 = R11 + R12;
      I2 = R12;
      R12 = DM(14, I5);
      R11 = 0x200;
      R12 = R11 + R12;
      I3 = R12;
      R15 = 0xf;
      S15 = R15;
      BIT SET MODE1 0xA00000;
      NOP;
      R5 = DM(20, I3);
      R13 = DM(0, I3);
      R0 = DM(2, I3);
      R10 = DM(10, I3);
      R2 = PASS R2, F1 = DM(I2, 2);
      F4 = F1 * F5, F1 = DM(22, I3);
      F8 = F4 * F1, F12 = DM(6, I3);
      F12 = MAX(F8, F12), F9 = DM(4, I3);
      F4 = MIN(F9, F12);
      F6 = F4 * F4;
      F2 = F13 + F6, F12 = DM(16, I3);
      F9 = F0 * F6;
      F2 = F2 * F4, F3 = DM(18, I3);
      F6 = F9 + F13, F1 = DM(8, I3);
      R1 = R1 - R6;
      LCNTR = R15, DO wr_usta_hwend_99. UNTIL LCE;
      F14 = F1 * F6, F4 = F8 - F12, F9 = DM(12, I3);
      F14 = F3 * F4, F4 = F10 - F14;
      F1 = F1 * F4, F4 = F8 + F12;
      F12 = F1 * F6, F14 = MIN(F9, F14), F11 = DM(14, I3);
      F12 = F3 * F4, F4 = F10 - F12;
      F3 = F1 * F4, F11 = MAX(F11, F12);
      F12 = F6 * F3, F1 = DM(I2, 2);
      F4 = F1 * F5, F6 = F10 - F12, F1 = DM(22, I3);
      F8 = F4 * F1, F12 = DM(6, I3);
      F4 = F3 * F6, F12 = MAX(F8, F12), F9 = DM(4, I3);
      F9 = F2 * F4, F4 = MIN(F9, F12), F1 = DM(24, I3);
      F6 = F4 * F4;
      F2 = F13 + F6, F12 = DM(16, I3);
      F9 = F0 * F6, F14 = MAX(F9, F14);
      F2 = F2 * F4, F4 = MIN(F11, F14), F3 = DM(18, I3);
      F14 = F1 * F4, F6 = F9 + F13, F1 = DM(8, I3);
.GLOBAL wr_usta_hwend_99.;
wr_usta_hwend_99.:
      R1 = R1 - R6, DM(-4, I2) = F14;
      F14 = F1 * F6, F4 = F8 - F12, F9 = DM(12, I3);
      F14 = F3 * F4, F4 = F10 - F14;
      F1 = F1 * F4, F4 = F8 + F12;
      F12 = F1 * F6, F14 = MIN(F9, F14), F11 = DM(14, I3);
      F12 = F3 * F4, F4 = F10 - F12;
      F3 = F1 * F4, F11 = MAX(F11, F12);
      F12 = F6 * F3;
      F6 = F10 - F12;
      NOP;
      F4 = F3 * F6;
      F9 = F2 * F4, F1 = DM(24, I3);
      NOP;
      NOP;
      F14 = MAX(F9, F14);
      F4 = MIN(F11, F14);
      F14 = F1 * F4;
      DM(-2, I2) = F14;
      BIT CLR MODE1 0xA00000;
      NOP;
      I12 = DM(-61, I5);
      JUMP (M14, I12);
.GLOBAL wr_usta_sub_half.;
wr_usta_sub_half.:
      R12 = 0x2;
      R1 = R0 AND R12;
      R12 = -0x4;
      R0 = R0 AND R12;
      I1 = R0;
      R0 = DM(0, I1);
      R1 = PASS R1;
      IF EQ JUMP 0x8211ac;                   // -> wr_usta_else_100.
      R0 = LSHIFT R0 BY -16;
.GLOBAL wr_usta_else_100.;
wr_usta_else_100.:
      R12 = 0xffff;
      R0 = R0 AND R12;
      JUMP (M14, I12);
.GLOBAL wr_usta_sub_o_exp2.;
wr_usta_sub_o_exp2.:
      F15 = PASS F0;
      R12 = -0x3d040000;                // -126.0
      COMP(F15, F12);
      IF GE JUMP 0x8211bf;                   // -> wr_usta_else_101.
      R15 = R15 - R15;                  // 0.0
      JUMP 0x8211fe;                         // -> wr_usta_fi_102.
.GLOBAL wr_usta_else_101.;
wr_usta_else_101.:
      R12 = 0x42fe0000;                 // 127.0
      F15 = MIN(F15, F12);
      R13 = TRUNC F15;
      R12 = R12 - R12;                  // 0
      F14 = FLOAT R13 BY R12;
      COMP(F15, F14);
      IF GE JUMP 0x8211d4;                   // -> wr_usta_else_103.
      R12 = 0x3f800000;                 // 1.0
      F14 = F14 - F12;
      R12 = 0x1;
      R13 = R13 - R12;
.GLOBAL wr_usta_else_103.;
wr_usta_else_103.:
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
.GLOBAL wr_usta_fi_102.;
wr_usta_fi_102.:
      F0 = PASS F15;
      JUMP (M14, I12);
.GLOBAL wr_usta_sub_recip.;
wr_usta_sub_recip.:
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
