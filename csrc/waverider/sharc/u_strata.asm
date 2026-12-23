// u_strata.asm -- RIFT's STRATA (machine type 47) as a genie unit. RIFT by De-Pattern (DN2-Rift),
// AGPL-3.0 (src/dnfw/rift/NOTICE.md). GENERATED from dnfw.rift.genie (unit); do not edit.

.SECTION/PM seg_pmco;

.GLOBAL wr_rift_u_strata.;
wr_rift_u_strata.:
      R0 = -0x6effff00;
      I5 = R0;                          // the hot scratch's base + WIN words (area 1)
      R0 = DM(0x26fc0c);
      R0 = PASS R0;
      IF EQ JUMP 0x81d022;                   // -> wr_usta_else_1.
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
      I12 = 0x81d051;                        // return address - 1: wr_usta_ret_2. - 1
      JUMP 0x81debd;                         // -> wr_usta_sub_half.
.GLOBAL wr_usta_ret_2.;
wr_usta_ret_2.:
      R8 = PASS R0;
      R12 = -0x8;
      F8 = FLOAT R8 BY R12;
      DM(5, I5) = R8;
      R0 = DM(3, I2);
      R1 = 0x53545241;
      COMP(R0, R1);
      IF EQ JUMP 0x81d07d;                   // -> wr_usta_else_3.
      R12 = DM(37, I5);
      I4 = R12;
      R5 = R5 - R5;                     // 0.0
      R10 = 0x127;
.GLOBAL wr_usta_loop_4.;
wr_usta_loop_4.:
      DM(I4, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP 0x81d069;                   // -> wr_usta_loop_4.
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
      IF EQ JUMP 0x81d095;                   // -> wr_usta_else_5.
      R0 = R0 - R0;                     // 0
      DM(0, I1) = R0;
      DM(0, I2) = R0;
.GLOBAL wr_usta_else_5.;
wr_usta_else_5.:
      R0 = DM(33, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81d0a2;                   // -> wr_usta_else_6.
      R0 = R0 - R0;                     // 0
      DM(295, I2) = R0;
      JUMP 0x81d134;                         // -> wr_usta_fi_7.
.GLOBAL wr_usta_else_6.;
wr_usta_else_6.:
      R0 = DM(0, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x81d134;                   // -> wr_usta_else_8.
      R0 = DM(295, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x81d121;                   // -> wr_usta_else_9.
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
      IF NE JUMP 0x81d0c4;                   // -> wr_usta_loop_10.
      R0 = DM(295, I2);
      R6 = LSHIFT R0 BY -30;
      R12 = 0x3fffffff;
      R0 = R0 AND R12;
      R12 = 0x37800000;                 // 1.52587890625e-05
      COMP(F7, F12);
      IF GE JUMP 0x81d110;                   // -> wr_usta_else_11.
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
      IF GT JUMP 0x81d109;                   // -> wr_usta_else_12.
      R11 = 0x1;
      R0 = R11 + R0;
      R6 = PASS R6;
      IF EQ JUMP 0x81d106;                   // -> wr_usta_else_13.
      R0 = 0x1;
.GLOBAL wr_usta_else_13.;
wr_usta_else_13.:
      JUMP 0x81d10d;                         // -> wr_usta_fi_14.
.GLOBAL wr_usta_else_12.;
wr_usta_else_12.:
      R11 = 0x20;
      R0 = R11 + R0;
.GLOBAL wr_usta_fi_14.;
wr_usta_fi_14.:
      JUMP 0x81d112;                         // -> wr_usta_fi_15.
.GLOBAL wr_usta_else_11.;
wr_usta_else_11.:
      R0 = 0x1;
.GLOBAL wr_usta_fi_15.;
wr_usta_fi_15.:
      DM(295, I2) = R0;
      R12 = 0x800;
      COMP(R0, R12);
      IF LE JUMP 0x81d11e;                   // -> wr_usta_else_16.
      R0 = R0 - R0;                     // 0
      DM(0, I2) = R0;
.GLOBAL wr_usta_else_16.;
wr_usta_else_16.:
      JUMP 0x81d134;                         // -> wr_usta_fi_17.
.GLOBAL wr_usta_else_9.;
wr_usta_else_9.:
      R10 = DM(0x26fc04);
      R0 = 0x1;
      R0 = LSHIFT R0 BY R10;
      R11 = DM(0x25c4b0);
      R0 = R0 AND R11;
      IF EQ JUMP 0x81d134;                   // -> wr_usta_else_18.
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
      IF EQ JUMP 0x81d1af;                   // -> wr_usta_else_19.
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 7;
      R13 = LSHIFT R9 BY 4;
      R12 = R12 + R13;
      R13 = LSHIFT R9 BY 1;
      R10 = R12 + R13;
      DM(-12, I5) = R10;
      R0 = 0x18;
      DM(-40, I5) = R0;
      R0 = -0x6e000000;
      DM(-9, I5) = R0;
      R0 = -0x6efffe50;
      DM(-11, I5) = R0;
.GLOBAL wr_usta_vloop_20.;
wr_usta_vloop_20.:
      R12 = DM(-9, I5);
      I3 = R12;
      R10 = DM(0, I3);
      R12 = DM(-12, I5);
      R10 = R12 + R10;
      R12 = 0x25c48c;
      R0 = R12 + R10;
      I12 = 0x81d16f;                        // return address - 1: wr_usta_ret_21. - 1
      JUMP 0x81debd;                         // -> wr_usta_sub_half.
.GLOBAL wr_usta_ret_21.;
wr_usta_ret_21.:
      R4 = PASS R0;
      R4 = LSHIFT R4 BY -8;
      R12 = DM(-9, I5);
      I3 = R12;
      R12 = DM(1, I3);
      R4 = MIN(R4, R12);
      R5 = DM(3, I3);
      R5 = PASS R5;
      IF EQ JUMP 0x81d18c;                   // -> wr_usta_else_22.
      R12 = R12 - R12;                  // 0
      F4 = FLOAT R4 BY R12;
      F4 = F4 * F5;
      R6 = 0x3f008312;                  // 0.5019999742507935
      F4 = F4 + F6;
      R4 = TRUNC F4;
.GLOBAL wr_usta_else_22.;
wr_usta_else_22.:
      R12 = R12 - R12;                  // 0
      F4 = FLOAT R4 BY R12;
      R12 = DM(-11, I5);
      I3 = R12;
      DM(0, I3) = R4;
      R13 = DM(-9, I5);
      R12 = 0x10;
      R13 = R12 + R13;
      DM(-9, I5) = R13;
      R13 = DM(-11, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(-11, I5) = R13;
      R0 = DM(-40, I5);
      R12 = 0x1;
      R0 = R0 - R12;
      DM(-40, I5) = R0;
      IF NE JUMP 0x81d15b;                   // -> wr_usta_vloop_20.
.GLOBAL wr_usta_else_19.;
wr_usta_else_19.:
      R0 = DM(33, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81d1bb;                   // -> wr_usta_else_23.
      I12 = 0x81d1ba;                        // return address - 1: wr_usta_rret_24. - 1
      JUMP 0x81d238;                         // -> wr_usta_rt_st_on.
.GLOBAL wr_usta_rret_24.;
wr_usta_rret_24.:
.GLOBAL wr_usta_else_23.;
wr_usta_else_23.:
      R0 = DM(0, I2);
      R0 = PASS R0;
      IF NE JUMP 0x81d1dd;                   // -> wr_usta_else_25.
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x254a60;
      R12 = R11 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      I4 = R0;                          // the slot's buffer
      R5 = R5 - R5;                     // 0.0
      R10 = 0x20;
.GLOBAL wr_usta_loop_26.;
wr_usta_loop_26.:
      DM(I4, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP 0x81d1d5;                   // -> wr_usta_loop_26.
      JUMP 0x81d1e3;                         // -> wr_usta_fi_27.
.GLOBAL wr_usta_else_25.;
wr_usta_else_25.:
      I12 = 0x81d1e2;                        // return address - 1: wr_usta_rret_28. - 1
      JUMP 0x81d47a;                         // -> wr_usta_rt_st_render.
.GLOBAL wr_usta_rret_28.;
wr_usta_rret_28.:
.GLOBAL wr_usta_fi_27.;
wr_usta_fi_27.:
      R9 = DM(0x26fc04);
      R12 = 0x4a0;
      R12 = R9 * R12 (SSI);
      R11 = -0x70000000;
      R12 = R11 + R12;
      I2 = R12;                         // this slot's STRATA voice (area 0)
      DM(37, I5) = R12;
      R0 = DM(0, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x81d231;                   // -> wr_usta_else_29.
      R0 = DM(295, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x81d231;                   // -> wr_usta_else_30.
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
.GLOBAL wr_usta_loop_31.;
wr_usta_loop_31.:
      R6 = DM(I1, M6);
      F7 = MAX(F7, F6);
      F6 = F13 - F6;
      F7 = MAX(F7, F6);
      R10 = R10 - 1;
      IF NE JUMP 0x81d215;                   // -> wr_usta_loop_31.
      R12 = 0x3b800000;                 // 0.00390625
      COMP(F7, F12);
      IF LT JUMP 0x81d231;                   // -> wr_usta_else_32.
      R0 = DM(295, I2);
      R12 = 0x40000000;
      R0 = R0 OR R12;
      DM(295, I2) = R0;
.GLOBAL wr_usta_else_32.;
wr_usta_else_32.:
.GLOBAL wr_usta_else_30.;
wr_usta_else_30.:
.GLOBAL wr_usta_else_29.;
wr_usta_else_29.:
      R12 = DM(0x26fc08);
      I12 = R12;
      JUMP (M14, I12);                  // back to the RIFT walk
.GLOBAL wr_usta_rt_st_on.;
wr_usta_rt_st_on.:
      DM(-64, I5) = I12;                // the return address, in its own word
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
      DM(5, I2) = R0;
      R12 = DM(37, I5);
      R13 = 0x4c;
      R12 = R12 + R13;
      DM(14, I5) = R12;
      R0 = 0xc;
      DM(-40, I5) = R0;
.GLOBAL wr_usta_vloop_33.;
wr_usta_vloop_33.:
      R12 = DM(14, I5);
      I3 = R12;
      R0 = R0 - R0;                     // 0.0
      I12 = 0x81d27c;                        // return address - 1: wr_usta_ret_34. - 1
      JUMP 0x81ded5;                         // -> wr_usta_sub_tnb.
.GLOBAL wr_usta_ret_34.;
wr_usta_ret_34.:
      DM(7, I3) = R0;
      R13 = DM(14, I5);
      R12 = 0x5c;
      R13 = R12 + R13;
      DM(14, I5) = R13;
      R0 = DM(-40, I5);
      R12 = 0x1;
      R0 = R0 - R12;
      DM(-40, I5) = R0;
      IF NE JUMP 0x81d272;                   // -> wr_usta_vloop_33.
      R12 = DM(37, I5);
      R13 = 0x4c;
      R12 = R12 + R13;
      DM(14, I5) = R12;
      R0 = 0xc;
      DM(-40, I5) = R0;
.GLOBAL wr_usta_vloop_35.;
wr_usta_vloop_35.:
      R12 = DM(14, I5);
      I3 = R12;
      R0 = R0 - R0;                     // 0.0
      I12 = 0x81d2a6;                        // return address - 1: wr_usta_ret_36. - 1
      JUMP 0x81ded5;                         // -> wr_usta_sub_tnb.
.GLOBAL wr_usta_ret_36.;
wr_usta_ret_36.:
      DM(19, I3) = R0;
      R13 = DM(14, I5);
      R12 = 0x5c;
      R13 = R12 + R13;
      DM(14, I5) = R13;
      R0 = DM(-40, I5);
      R12 = 0x1;
      R0 = R0 - R12;
      DM(-40, I5) = R0;
      IF NE JUMP 0x81d29c;                   // -> wr_usta_vloop_35.
      R12 = DM(37, I5);
      R13 = 0x4c;
      R12 = R12 + R13;
      DM(14, I5) = R12;
      R0 = 0xc;
      DM(-40, I5) = R0;
.GLOBAL wr_usta_vloop_37.;
wr_usta_vloop_37.:
      R12 = DM(14, I5);
      I3 = R12;
      R0 = R0 - R0;                     // 0.0
      I12 = 0x81d2d0;                        // return address - 1: wr_usta_ret_38. - 1
      JUMP 0x81ded5;                         // -> wr_usta_sub_tnb.
.GLOBAL wr_usta_ret_38.;
wr_usta_ret_38.:
      DM(20, I3) = R0;
      R13 = DM(14, I5);
      R12 = 0x5c;
      R13 = R12 + R13;
      DM(14, I5) = R13;
      R0 = DM(-40, I5);
      R12 = 0x1;
      R0 = R0 - R12;
      DM(-40, I5) = R0;
      IF NE JUMP 0x81d2c6;                   // -> wr_usta_vloop_37.
      R12 = DM(37, I5);
      R13 = 0x4c;
      R12 = R12 + R13;
      DM(14, I5) = R12;
      R0 = 0xc;
      DM(-40, I5) = R0;
.GLOBAL wr_usta_vloop_39.;
wr_usta_vloop_39.:
      R12 = DM(14, I5);
      I3 = R12;
      R0 = R0 - R0;                     // 0.0
      I12 = 0x81d2fa;                        // return address - 1: wr_usta_ret_40. - 1
      JUMP 0x81ded5;                         // -> wr_usta_sub_tnb.
.GLOBAL wr_usta_ret_40.;
wr_usta_ret_40.:
      DM(21, I3) = R0;
      R13 = DM(14, I5);
      R12 = 0x5c;
      R13 = R12 + R13;
      DM(14, I5) = R13;
      R0 = DM(-40, I5);
      R12 = 0x1;
      R0 = R0 - R12;
      DM(-40, I5) = R0;
      IF NE JUMP 0x81d2f0;                   // -> wr_usta_vloop_39.
      R12 = DM(37, I5);
      R13 = 0x4c;
      R12 = R12 + R13;
      DM(14, I5) = R12;
      R0 = 0xc;
      DM(-40, I5) = R0;
.GLOBAL wr_usta_vloop_41.;
wr_usta_vloop_41.:
      R12 = DM(14, I5);
      I3 = R12;
      R0 = R0 - R0;                     // 0.0
      I12 = 0x81d324;                        // return address - 1: wr_usta_ret_42. - 1
      JUMP 0x81ded5;                         // -> wr_usta_sub_tnb.
.GLOBAL wr_usta_ret_42.;
wr_usta_ret_42.:
      DM(22, I3) = R0;
      R13 = DM(14, I5);
      R12 = 0x5c;
      R13 = R12 + R13;
      DM(14, I5) = R13;
      R0 = DM(-40, I5);
      R12 = 0x1;
      R0 = R0 - R12;
      DM(-40, I5) = R0;
      IF NE JUMP 0x81d31a;                   // -> wr_usta_vloop_41.
      R0 = R0 - R0;                     // 0
      DM(-10, I5) = R0;
      R12 = DM(37, I5);
      R13 = 0x4c;
      R12 = R12 + R13;
      DM(14, I5) = R12;
      R0 = 0xc;
      DM(-40, I5) = R0;
.GLOBAL wr_usta_vloop_43.;
wr_usta_vloop_43.:
      R12 = DM(14, I5);
      I3 = R12;
      R0 = R0 - R0;                     // 0.0
      I12 = 0x81d351;                        // return address - 1: wr_usta_ret_44. - 1
      JUMP 0x81def8;                         // -> wr_usta_sub_tnu.
.GLOBAL wr_usta_ret_44.;
wr_usta_ret_44.:
      R1 = 0x41300000;                  // 11.0
      F0 = F0 * F1;
      DM(32, I5) = R0;
      DM(29, I5) = R0;
      R0 = TRUNC F0;
      DM(-43, I5) = R0;
      R0 = DM(-43, I5);
      R8 = DM(-10, I5);
      R0 = R8 + R0;
      R12 = 0x1;
      R0 = R12 + R0;
      R12 = 0xc;
      COMP(R0, R12);
      IF LT JUMP 0x81d36f;                   // -> wr_usta_else_45.
      R0 = R0 - R12;
.GLOBAL wr_usta_else_45.;
wr_usta_else_45.:
      R12 = 0x5c;
      R0 = R0 * R12 (SSI);
      R13 = -0x6efffda4;
      R0 = R13 + R0;
      DM(9, I3) = R0;
      R0 = DM(-10, I5);
      R0 = R0 + 1;
      R12 = 0xc;
      COMP(R0, R12);
      IF LT JUMP 0x81d384;                   // -> wr_usta_else_46.
      R0 = R0 - R0;                     // 0
.GLOBAL wr_usta_else_46.;
wr_usta_else_46.:
      R12 = 0x5c;
      R0 = R0 * R12 (SSI);
      R13 = -0x6efffda4;
      R0 = R13 + R0;
      DM(10, I3) = R0;
      R0 = DM(-10, I5);
      R12 = R12 - R12;                  // 0
      F1 = FLOAT R0 BY R12;
      DM(15, I3) = R1;
      R0 = PASS R0;
      IF EQ JUMP 0x81d39f;                   // -> wr_usta_else_47.
      R1 = 0x1;
      JUMP 0x81d3a0;                         // -> wr_usta_fi_48.
.GLOBAL wr_usta_else_47.;
wr_usta_else_47.:
      R1 = R1 - R1;                     // 0
.GLOBAL wr_usta_fi_48.;
wr_usta_fi_48.:
      DM(18, I3) = R1;
      R1 = LSHIFT R0 BY 2;
      R12 = -0x6dfffce0;
      R12 = R12 + R1;
      I0 = R12;
      R4 = DM(0, I0);
      DM(16, I3) = R4;
      R12 = -0x6dfffcb0;
      R12 = R12 + R1;
      I0 = R12;
      R4 = DM(0, I0);
      DM(17, I3) = R4;
      R0 = DM(-10, I5);
      R12 = 0x1;
      R0 = R12 + R0;
      DM(-10, I5) = R0;
      R13 = DM(14, I5);
      R12 = 0x5c;
      R13 = R12 + R13;
      DM(14, I5) = R13;
      R0 = DM(-40, I5);
      R12 = 0x1;
      R0 = R0 - R12;
      DM(-40, I5) = R0;
      IF NE JUMP 0x81d347;                   // -> wr_usta_vloop_43.
      R12 = DM(37, I5);
      R13 = 0x4c;
      R12 = R12 + R13;
      DM(14, I5) = R12;
      R0 = 0xc;
      DM(-40, I5) = R0;
.GLOBAL wr_usta_vloop_49.;
wr_usta_vloop_49.:
      R12 = DM(14, I5);
      I3 = R12;
      R0 = R0 - R0;                     // 0.0
      I12 = 0x81d3e8;                        // return address - 1: wr_usta_ret_50. - 1
      JUMP 0x81ded5;                         // -> wr_usta_sub_tnb.
.GLOBAL wr_usta_ret_50.;
wr_usta_ret_50.:
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 + F1;
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      DM(8, I3) = R0;
      R13 = DM(14, I5);
      R12 = 0x5c;
      R13 = R12 + R13;
      DM(14, I5) = R13;
      R0 = DM(-40, I5);
      R12 = 0x1;
      R0 = R0 - R12;
      DM(-40, I5) = R0;
      IF NE JUMP 0x81d3de;                   // -> wr_usta_vloop_49.
      R0 = R0 - R0;                     // 0.0
      DM(27, I2) = R0;
      R0 = DM(5, I2);
      DM(6, I2) = R0;
      R12 = DM(37, I5);
      R13 = 0x4c;
      R12 = R12 + R13;
      DM(14, I5) = R12;
      R0 = 0xc;
      DM(-40, I5) = R0;
.GLOBAL wr_usta_vloop_51.;
wr_usta_vloop_51.:
      R12 = DM(14, I5);
      I3 = R12;
      R0 = R0 - R0;                     // 0.0
      DM(0, I3) = R0;
      DM(1, I3) = R0;
      DM(3, I3) = R0;
      DM(5, I3) = R0;
      R0 = 0x3f800000;                  // 1.0
      DM(6, I3) = R0;
      R13 = DM(14, I5);
      R12 = 0x5c;
      R13 = R12 + R13;
      DM(14, I5) = R13;
      R0 = DM(-40, I5);
      R12 = 0x1;
      R0 = R0 - R12;
      DM(-40, I5) = R0;
      IF NE JUMP 0x81d417;                   // -> wr_usta_vloop_51.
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
      I12 = 0x81d464;                        // return address - 1: wr_usta_ret_52. - 1
      JUMP 0x81debd;                         // -> wr_usta_sub_half.
.GLOBAL wr_usta_ret_52.;
wr_usta_ret_52.:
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
      R9 = DM(0x26fc04);
      R12 = 0x4a0;
      R12 = R9 * R12 (SSI);
      R11 = -0x70000000;
      R12 = R11 + R12;
      I2 = R12;                         // this slot's STRATA voice (area 0)
      DM(37, I5) = R12;
      I4 = R12;
      R12 = -0x6efffdf0;
      I1 = R12;
      R10 = 0x94;
      R11 = 0x1;
.GLOBAL wr_usta_loop_53.;
wr_usta_loop_53.:
      R0 = DM(I4, M6);
      R13 = DM(I4, M6);
      DM(I1, M6) = F0;
      R10 = R10 - R11, DM(I1, M6) = R13;
      IF NE JUMP 0x81d497;                   // -> wr_usta_loop_53.
      R12 = -0x6efffdf0;
      I2 = R12;                         // this slot's STRATA voice: its copy in the hot area
      DM(37, I5) = R12;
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
      R12 = R12 - R12;                  // 0
      F1 = FLOAT R0 BY R12;
      DM(-24, I5) = R1;
      R0 = DM(10, I5);
      R1 = DM(-24, I5);
      F0 = F0 - F1;
      DM(-22, I5) = R0;
      R0 = DM(-15, I5);
      R1 = LSHIFT R0 BY 2;
      R12 = -0x6dfffd00;
      R12 = R12 + R1;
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
      R0 = R12 + R0;
      DM(3, I5) = R0;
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
      IF LE JUMP 0x81d512;                   // -> wr_usta_else_54.
      R0 = 0x1;
      DM(1, I5) = R0;
.GLOBAL wr_usta_else_54.;
wr_usta_else_54.:
      R0 = DM(63, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x81d550;                   // -> wr_usta_else_55.
      R0 = 0x1;
      DM(1, I5) = R0;
      R0 = DM(63, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = 0x40c00000;                  // 6.0
      F0 = F0 * F1;
      I12 = 0x81d52c;                        // return address - 1: wr_usta_ret_56. - 1
      JUMP 0x81df1e;                         // -> wr_usta_sub_o_exp2.
.GLOBAL wr_usta_ret_56.;
wr_usta_ret_56.:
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
      IF LT JUMP 0x81d550;                   // -> wr_usta_else_57.
      R0 = DM(8, I2);
      R1 = 0x40800000;                  // 4.0
      F0 = F0 - F1;
      DM(8, I2) = R0;
.GLOBAL wr_usta_else_57.;
wr_usta_else_57.:
.GLOBAL wr_usta_else_55.;
wr_usta_else_55.:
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
      IF LT JUMP 0x81d56e;                   // -> wr_usta_else_58.
      R0 = DM(2, I5);
      R1 = 0x40800000;                  // 4.0
      F0 = F0 - F1;
      DM(2, I5) = R0;
.GLOBAL wr_usta_else_58.;
wr_usta_else_58.:
      R0 = DM(2, I5);
      DM(29, I5) = R0;
      R0 = TRUNC F0;
      DM(-4, I5) = R0;
      R0 = DM(-4, I5);
      R12 = R12 - R12;                  // 0
      F1 = FLOAT R0 BY R12;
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
      R12 = 0x4c;
      R0 = LSHIFT R0 BY 2;
      R0 = R12 + R0;
      DM(-3, I5) = R0;
      R1 = LSHIFT R1 BY 2;
      R1 = R12 + R1;
      DM(-1, I5) = R1;
      R0 = DM(57, I5);
      R1 = 0x42800000;                  // 64.0
      F0 = F0 - F1;
      R1 = 0x3c820821;                  // 0.01587301678955555
      F0 = F0 * F1;
      R1 = -0x40800000;                 // -1.0
      F0 = MAX(F0, F1);
      DM(38, I5) = R0;
      R0 = R0 - R0;                     // 0.0
      R1 = DM(38, I5);
      F0 = F0 - F1;
      DM(6, I5) = R0;
      R0 = 0x3df5c28f;                  // 0.11999999731779099
      R1 = DM(38, I5);
      F0 = F0 * F1;
      DM(9, I5) = R0;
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
      IF GE JUMP 0x81d5fc;                   // -> wr_usta_else_59.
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
      JUMP 0x81d618;                         // -> wr_usta_fi_60.
.GLOBAL wr_usta_else_59.;
wr_usta_else_59.:
      R0 = DM(18, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x81d618;                   // -> wr_usta_else_61.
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
.GLOBAL wr_usta_else_61.;
wr_usta_else_61.:
.GLOBAL wr_usta_fi_60.;
wr_usta_fi_60.:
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
      I12 = 0x81d644;                        // return address - 1: wr_usta_ret_62. - 1
      JUMP 0x81df1e;                         // -> wr_usta_sub_o_exp2.
.GLOBAL wr_usta_ret_62.;
wr_usta_ret_62.:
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
      R12 = DM(37, I5);
      R13 = 0x4c;
      R12 = R12 + R13;
      DM(14, I5) = R12;
      R0 = 0xc;
      DM(-40, I5) = R0;
.GLOBAL wr_usta_vloop_63.;
wr_usta_vloop_63.:
      R12 = DM(14, I5);
      I3 = R12;
      I12 = 0x81d675;                        // return address - 1: wr_usta_ret_64. - 1
      JUMP 0x81df6e;                         // -> wr_usta_sub_tbi.
.GLOBAL wr_usta_ret_64.;
wr_usta_ret_64.:
      R1 = 0x3ca3d70a;                  // 0.019999999552965164
      F0 = F0 * F1;
      R1 = DM(5, I3);
      F0 = F1 + F0;
      R1 = 0x3f7eb852;                  // 0.9950000047683716
      F0 = F0 * F1;
      DM(5, I3) = R0;
      R12 = DM(3, I5);
      I0 = R12;
      R0 = DM(12, I0);
      R1 = DM(0, I0);
      F0 = F0 - F1;
      R1 = DM(-22, I5);
      F0 = F0 * F1;
      R1 = DM(0, I0);
      F0 = F1 + F0;
      R1 = DM(23, I5);
      F0 = F0 * F1;
      DM(14, I3) = R0;
      R13 = DM(3, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(3, I5) = R13;
      R0 = DM(18, I3);
      R0 = PASS R0;
      IF EQ JUMP 0x81d711;                   // -> wr_usta_else_65.
      R0 = DM(1, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81d6d7;                   // -> wr_usta_else_66.
      R12 = DM(14, I5);
      R13 = DM(-3, I5);
      R12 = R12 + R13;
      I0 = R12;
      R0 = DM(0, I0);
      DM(-6, I5) = R0;
      R12 = DM(14, I5);
      R13 = DM(-1, I5);
      R12 = R12 + R13;
      I0 = R12;
      R0 = DM(0, I0);
      DM(-5, I5) = R0;
      R1 = DM(-6, I5);
      F0 = F0 - F1;
      R1 = DM(0, I5);
      F0 = F0 * F1;
      R1 = DM(-6, I5);
      F0 = F1 + F0;
      R1 = 0x3da3d70a;                  // 0.07999999821186066
      F0 = F0 * F1;
      R1 = DM(14, I3);
      F0 = F1 + F0;
      DM(14, I3) = R0;
.GLOBAL wr_usta_else_66.;
wr_usta_else_66.:
      R0 = DM(38, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GE JUMP 0x81d6ef;                   // -> wr_usta_else_67.
      R0 = DM(16, I3);
      R1 = DM(14, I3);
      F0 = F0 - F1;
      R1 = DM(6, I5);
      F0 = F0 * F1;
      R1 = DM(14, I3);
      F0 = F1 + F0;
      DM(14, I3) = R0;
      JUMP 0x81d6fa;                         // -> wr_usta_fi_68.
.GLOBAL wr_usta_else_67.;
wr_usta_else_67.:
      R0 = DM(7, I3);
      R1 = DM(9, I5);
      F0 = F0 * F1;
      R1 = DM(14, I3);
      F0 = F1 + F0;
      DM(14, I3) = R0;
.GLOBAL wr_usta_fi_68.;
wr_usta_fi_68.:
      R0 = DM(5, I3);
      R1 = DM(39, I5);
      F0 = F0 * F1;
      R1 = DM(15, I3);
      R2 = 0x3e2aaaab;                  // 0.1666666716337204
      F1 = F1 * F2;
      R2 = 0x3f800000;                  // 1.0
      F1 = F2 + F1;
      F0 = F0 * F1;
      R1 = DM(14, I3);
      F0 = F1 + F0;
      DM(14, I3) = R0;
.GLOBAL wr_usta_else_65.;
wr_usta_else_65.:
      R0 = DM(14, I3);
      I12 = 0x81d718;                        // return address - 1: wr_usta_ret_69. - 1
      JUMP 0x81df1e;                         // -> wr_usta_sub_o_exp2.
.GLOBAL wr_usta_ret_69.;
wr_usta_ret_69.:
      R1 = DM(-30, I5);
      F0 = F1 * F0;
      DM(-16, I5) = R0;
      R0 = DM(18, I3);
      R0 = PASS R0;
      IF EQ JUMP 0x81d72c;                   // -> wr_usta_else_70.
      R0 = DM(-16, I5);
      R1 = DM(20, I5);
      F0 = F0 + F1;
      DM(-16, I5) = R0;
.GLOBAL wr_usta_else_70.;
wr_usta_else_70.:
      R0 = DM(-16, I5);
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      DM(11, I3) = R0;
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GE JUMP 0x81d73c;                   // -> wr_usta_else_71.
      R0 = R0 - R0;                     // 0.0
      DM(11, I3) = R0;
.GLOBAL wr_usta_else_71.;
wr_usta_else_71.:
      R13 = DM(14, I5);
      R12 = 0x5c;
      R13 = R12 + R13;
      DM(14, I5) = R13;
      R0 = DM(-40, I5);
      R12 = 0x1;
      R0 = R0 - R12;
      DM(-40, I5) = R0;
      IF NE JUMP 0x81d66c;                   // -> wr_usta_vloop_63.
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
      IF GE JUMP 0x81d78c;                   // -> wr_usta_else_72.
      R0 = -0x41000000;                 // -0.5
      DM(-2, I5) = R0;
.GLOBAL wr_usta_else_72.;
wr_usta_else_72.:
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
      R1 = 0x3fc00000;                  // 1.5
      F0 = F0 * F1;
      F0 = F1 + F0;
      DM(-23, I5) = R0;
      R0 = DM(56, I5);
      R1 = 0x42800000;                  // 64.0
      F0 = F0 - F1;
      R1 = 0x3c820821;                  // 0.01587301678955555
      F0 = F0 * F1;
      R1 = -0x40800000;                 // -1.0
      F0 = MAX(F0, F1);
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
      I12 = 0x81d801;                        // return address - 1: wr_usta_ret_73. - 1
      JUMP 0x81df91;                         // -> wr_usta_sub_recip.
.GLOBAL wr_usta_ret_73.;
wr_usta_ret_73.:
      DM(-13, I5) = R0;
      R0 = DM(61, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = 0x4103a92a;                  // 8.228799819946289
      F0 = F0 * F1;
      I12 = 0x81d813;                        // return address - 1: wr_usta_ret_74. - 1
      JUMP 0x81df1e;                         // -> wr_usta_sub_o_exp2.
.GLOBAL wr_usta_ret_74.;
wr_usta_ret_74.:
      R1 = 0x3da3d70a;                  // 0.07999999821186066
      F0 = F1 * F0;
      DM(25, I5) = R0;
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
      R0 = DM(50, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      DM(-32, I5) = R0;
      R1 = 0x3f59999a;                  // 0.8500000238418579
      F0 = F0 * F1;
      DM(30, I5) = R0;
      R0 = DM(50, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x81d873;                   // -> wr_usta_else_75.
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
      R13 = R0 AND R1;
      R14 = R0 OR R1;
      R1 = R14 - R13;
      DM(-42, I5) = R1;
.GLOBAL wr_usta_else_75.;
wr_usta_else_75.:
      R12 = DM(37, I5);
      R13 = 0x4c;
      R12 = R12 + R13;
      DM(14, I5) = R12;
      R0 = 0xc;
      DM(-40, I5) = R0;
.GLOBAL wr_usta_vloop_76.;
wr_usta_vloop_76.:
      R12 = DM(14, I5);
      I3 = R12;
      R0 = DM(4, I5);
      R1 = DM(16, I3);
      F0 = F0 * F1;
      I12 = 0x81d88c;                        // return address - 1: wr_usta_ret_77. - 1
      JUMP 0x81df1e;                         // -> wr_usta_sub_o_exp2.
.GLOBAL wr_usta_ret_77.;
wr_usta_ret_77.:
      DM(-56, I5) = R0;
      R0 = DM(-35, I5);
      R1 = DM(15, I3);
      F0 = F0 - F1;
      DM(-37, I5) = R0;
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF GE JUMP 0x81d8b1;                   // -> wr_usta_else_78.
      R0 = DM(-37, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x81d8ae;                   // -> wr_usta_else_79.
      R0 = DM(-56, I5);
      R1 = DM(-37, I5);
      F0 = F0 * F1;
      DM(-56, I5) = R0;
      JUMP 0x81d8b1;                         // -> wr_usta_fi_80.
.GLOBAL wr_usta_else_79.;
wr_usta_else_79.:
      R0 = R0 - R0;                     // 0.0
      DM(-56, I5) = R0;
.GLOBAL wr_usta_fi_80.;
wr_usta_fi_80.:
.GLOBAL wr_usta_else_78.;
wr_usta_else_78.:
      R0 = DM(-20, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x81d8db;                   // -> wr_usta_else_81.
      R0 = DM(14, I3);
      R1 = DM(-23, I5);
      F0 = F0 - F1;
      DM(-36, I5) = R0;
      R1 = DM(-36, I5);
      F0 = F0 * F1;
      R1 = -0x3fc75c29;                 // -2.884999990463257
      F0 = F1 * F0;
      I12 = 0x81d8cc;                        // return address - 1: wr_usta_ret_82. - 1
      JUMP 0x81df1e;                         // -> wr_usta_sub_o_exp2.
.GLOBAL wr_usta_ret_82.;
wr_usta_ret_82.:
      R1 = DM(-18, I5);
      F0 = F1 * F0;
      R1 = DM(-19, I5);
      F0 = F1 + F0;
      R1 = DM(-56, I5);
      F0 = F1 * F0;
      DM(-56, I5) = R0;
.GLOBAL wr_usta_else_81.;
wr_usta_else_81.:
      R0 = DM(11, I3);
      R1 = 0x3ee66666;                  // 0.44999998807907104
      COMP(F0, F1);
      IF LT JUMP 0x81d8ec;                   // -> wr_usta_else_83.
      R0 = R0 - R0;                     // 0.0
      DM(-56, I5) = R0;
      R0 = 0x3ee66666;                  // 0.44999998807907104
      DM(11, I3) = R0;
.GLOBAL wr_usta_else_83.;
wr_usta_else_83.:
      R0 = DM(8, I3);
      R1 = DM(22, I5);
      F0 = F0 * F1;
      R1 = DM(7, I2);
      F0 = F1 - F0;
      DM(27, I5) = R0;
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GE JUMP 0x81d902;                   // -> wr_usta_else_84.
      R0 = R0 - R0;                     // 0.0
      DM(-31, I5) = R0;
      JUMP 0x81d96d;                         // -> wr_usta_fi_85.
.GLOBAL wr_usta_else_84.;
wr_usta_else_84.:
      R0 = DM(27, I5);
      R1 = DM(-13, I5);
      F0 = F0 * F1;
      DM(-31, I5) = R0;
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF LE JUMP 0x81d915;                   // -> wr_usta_else_86.
      R0 = 0x3f800000;                  // 1.0
      DM(-31, I5) = R0;
.GLOBAL wr_usta_else_86.;
wr_usta_else_86.:
      R0 = DM(61, I5);
      R1 = 0x42fe0000;                  // 127.0
      COMP(F0, F1);
      IF GE JUMP 0x81d966;                   // -> wr_usta_else_87.
      R0 = DM(27, I5);
      R1 = DM(-53, I5);
      COMP(F0, F1);
      IF LE JUMP 0x81d966;                   // -> wr_usta_else_88.
      R0 = DM(15, I3);
      R1 = DM(31, I5);
      F0 = F0 * F1;
      R1 = 0x3eb33333;                  // 0.3499999940395355
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      I12 = 0x81d939;                        // return address - 1: wr_usta_ret_89. - 1
      JUMP 0x81df91;                         // -> wr_usta_sub_recip.
.GLOBAL wr_usta_ret_89.;
wr_usta_ret_89.:
      R1 = DM(25, I5);
      F0 = F1 * F0;
      DM(-7, I5) = R0;
      R1 = 0x3d000000;                  // 0.03125
      F0 = F0 * F1;
      R1 = 0x473b8000;                  // 48000.0
      F0 = F0 * F1;
      I12 = 0x81d94d;                        // return address - 1: wr_usta_ret_90. - 1
      JUMP 0x81df91;                         // -> wr_usta_sub_recip.
.GLOBAL wr_usta_ret_90.;
wr_usta_ret_90.:
      R1 = 0x40dd0cb3;                  // 6.907800197601318
      F0 = F1 * F0;
      R1 = R1 - R1;                     // 0.0
      F0 = F1 - F0;
      R1 = 0x3fb8aa3b;                  // 1.4426950216293335
      F0 = F0 * F1;
      I12 = 0x81d95f;                        // return address - 1: wr_usta_ret_91. - 1
      JUMP 0x81df1e;                         // -> wr_usta_sub_o_exp2.
.GLOBAL wr_usta_ret_91.;
wr_usta_ret_91.:
      R1 = DM(6, I3);
      F0 = F1 * F0;
      DM(6, I3) = R0;
.GLOBAL wr_usta_else_88.;
wr_usta_else_88.:
.GLOBAL wr_usta_else_87.;
wr_usta_else_87.:
      R0 = DM(-31, I5);
      R1 = DM(6, I3);
      F0 = F0 * F1;
      DM(-31, I5) = R0;
.GLOBAL wr_usta_fi_85.;
wr_usta_fi_85.:
      R0 = DM(-56, I5);
      R1 = DM(-31, I5);
      F0 = F0 * F1;
      DM(-56, I5) = R0;
      R0 = DM(50, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x81d9ba;                   // -> wr_usta_else_92.
      R0 = DM(18, I3);
      R0 = PASS R0;
      IF EQ JUMP 0x81d9ba;                   // -> wr_usta_else_93.
      R0 = DM(-42, I5);
      R1 = DM(17, I3);
      R13 = R0 AND R1;
      R14 = R0 OR R1;
      R0 = R14 - R13;
      R12 = 0x2545f491;
      R0 = PASS R0;
      IF NE JUMP 0x81d993;                   // -> wr_usta_else_94.
      R0 = PASS R12;
.GLOBAL wr_usta_else_94.;
wr_usta_else_94.:
      R14 = LSHIFT R0 BY 13;
      R13 = R0 AND R14;
      R0 = R0 OR R14;
      R0 = R0 - R13;
      R14 = LSHIFT R0 BY -17;
      R13 = R0 AND R14;
      R0 = R0 OR R14;
      R0 = R0 - R13;
      R14 = LSHIFT R0 BY 5;
      R13 = R0 AND R14;
      R0 = R0 OR R14;
      R0 = R0 - R13;
      R0 = LSHIFT R0 BY -8;
      R12 = -0x18;
      F0 = FLOAT R0 BY R12;
      DM(35, I5) = R0;
      R1 = DM(30, I5);
      COMP(F0, F1);
      IF GT JUMP 0x81d9ba;                   // -> wr_usta_else_95.
      R0 = R0 - R0;                     // 0.0
      DM(-56, I5) = R0;
.GLOBAL wr_usta_else_95.;
wr_usta_else_95.:
.GLOBAL wr_usta_else_93.;
wr_usta_else_93.:
.GLOBAL wr_usta_else_92.;
wr_usta_else_92.:
      R0 = DM(-56, I5);
      DM(13, I3) = R0;
      R13 = DM(14, I5);
      R12 = 0x5c;
      R13 = R12 + R13;
      DM(14, I5) = R13;
      R0 = DM(-40, I5);
      R12 = 0x1;
      R0 = R0 - R12;
      DM(-40, I5) = R0;
      IF NE JUMP 0x81d87e;                   // -> wr_usta_vloop_76.
      R0 = R0 - R0;                     // 0.0
      DM(-55, I5) = R0;
      DM(-54, I5) = R0;
      R12 = DM(37, I5);
      R13 = 0x4c;
      R12 = R12 + R13;
      DM(14, I5) = R12;
      R0 = 0xc;
      DM(-40, I5) = R0;
.GLOBAL wr_usta_vloop_96.;
wr_usta_vloop_96.:
      R12 = DM(14, I5);
      I3 = R12;
      R0 = DM(13, I3);
      R1 = DM(-55, I5);
      COMP(F0, F1);
      IF LE JUMP 0x81d9f0;                   // -> wr_usta_else_97.
      R0 = DM(13, I3);
      DM(-55, I5) = R0;
.GLOBAL wr_usta_else_97.;
wr_usta_else_97.:
      R0 = DM(-54, I5);
      R1 = DM(13, I3);
      F0 = F0 + F1;
      DM(-54, I5) = R0;
      R13 = DM(14, I5);
      R12 = 0x5c;
      R13 = R12 + R13;
      DM(14, I5) = R13;
      R0 = DM(-40, I5);
      R12 = 0x1;
      R0 = R0 - R12;
      DM(-40, I5) = R0;
      IF NE JUMP 0x81d9e0;                   // -> wr_usta_vloop_96.
      R0 = R0 - R0;                     // 0
      DM(-25, I5) = R0;
      R0 = DM(22, I5);
      R1 = DM(-53, I5);
      F0 = F0 + F1;
      DM(28, I5) = R0;
      R0 = DM(61, I5);
      R1 = 0x42fe0000;                  // 127.0
      COMP(F0, F1);
      IF GE JUMP 0x81da31;                   // -> wr_usta_else_98.
      R0 = DM(7, I2);
      R1 = DM(28, I5);
      COMP(F0, F1);
      IF LE JUMP 0x81da31;                   // -> wr_usta_else_99.
      R0 = DM(-55, I5);
      R1 = 0x33800000;                  // 5.960464477539063e-08
      COMP(F0, F1);
      IF GE JUMP 0x81da31;                   // -> wr_usta_else_100.
      R0 = 0x1;
      DM(-25, I5) = R0;
.GLOBAL wr_usta_else_100.;
wr_usta_else_100.:
.GLOBAL wr_usta_else_99.;
wr_usta_else_99.:
.GLOBAL wr_usta_else_98.;
wr_usta_else_98.:
      R0 = DM(-25, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81da56;                   // -> wr_usta_else_101.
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
.GLOBAL wr_usta_loop_102.;
wr_usta_loop_102.:
      DM(I4, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP 0x81da4e;                   // -> wr_usta_loop_102.
      JUMP 0x81dc4d;                         // -> wr_usta_fi_103.
.GLOBAL wr_usta_else_101.;
wr_usta_else_101.:
      R0 = R0 - R0;                     // 0.0
      DM(-14, I5) = R0;
      R0 = DM(-55, I5);
      R1 = 0x33800000;                  // 5.960464477539063e-08
      COMP(F0, F1);
      IF LT JUMP 0x81da6c;                   // -> wr_usta_else_104.
      R0 = DM(-55, I5);
      I12 = 0x81da69;                        // return address - 1: wr_usta_ret_105. - 1
      JUMP 0x81df91;                         // -> wr_usta_sub_recip.
.GLOBAL wr_usta_ret_105.;
wr_usta_ret_105.:
      DM(-14, I5) = R0;
.GLOBAL wr_usta_else_104.;
wr_usta_else_104.:
      R12 = DM(37, I5);
      R13 = 0x4c;
      R12 = R12 + R13;
      DM(14, I5) = R12;
      R0 = 0xc;
      DM(-40, I5) = R0;
.GLOBAL wr_usta_vloop_106.;
wr_usta_vloop_106.:
      R12 = DM(14, I5);
      I3 = R12;
      R12 = DM(9, I3);
      I0 = R12;
      R0 = DM(13, I0);
      R1 = DM(-14, I5);
      F0 = F0 * F1;
      DM(12, I3) = R0;
      R0 = DM(13, I3);
      R1 = DM(3, I3);
      F0 = F0 - F1;
      R1 = 0x3d000000;                  // 0.03125
      F0 = F0 * F1;
      DM(4, I3) = R0;
      R13 = DM(14, I5);
      R12 = 0x5c;
      R13 = R12 + R13;
      DM(14, I5) = R13;
      R0 = DM(-40, I5);
      R12 = 0x1;
      R0 = R0 - R12;
      DM(-40, I5) = R0;
      IF NE JUMP 0x81da77;                   // -> wr_usta_vloop_106.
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
      IF LE JUMP 0x81dac8;                   // -> wr_usta_else_107.
      R0 = 0x1;
      DM(-27, I5) = R0;
.GLOBAL wr_usta_else_107.;
wr_usta_else_107.:
      R0 = DM(59, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      DM(13, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(-21, I5) = R0;
      R0 = DM(13, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x81dade;                   // -> wr_usta_else_108.
      R0 = 0x1;
      DM(-21, I5) = R0;
.GLOBAL wr_usta_else_108.;
wr_usta_else_108.:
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
      IF LE JUMP 0x81db0b;                   // -> wr_usta_else_109.
      R0 = 0x1;
      DM(-29, I5) = R0;
.GLOBAL wr_usta_else_109.;
wr_usta_else_109.:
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
      IF LE JUMP 0x81db25;                   // -> wr_usta_else_110.
      R0 = 0x1;
      DM(-28, I5) = R0;
.GLOBAL wr_usta_else_110.;
wr_usta_else_110.:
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
      IF LE JUMP 0x81db7d;                   // -> wr_usta_else_111.
      R0 = 0x1;
      DM(-26, I5) = R0;
.GLOBAL wr_usta_else_111.;
wr_usta_else_111.:
      R0 = 0x41000000;                  // 8.0
      R1 = DM(-33, I5);
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      DM(-17, I5) = R0;
      R1 = 0x40400000;                  // 3.0
      COMP(F0, F1);
      IF LT JUMP 0x81db99;                   // -> wr_usta_else_112.
      R0 = 0x3f800000;                  // 1.0
      DM(19, I5) = R0;
      JUMP 0x81dbd0;                         // -> wr_usta_fi_113.
.GLOBAL wr_usta_else_112.;
wr_usta_else_112.:
      R0 = DM(-17, I5);
      R1 = -0x3fc00000;                 // -3.0
      COMP(F0, F1);
      IF GT JUMP 0x81dbaa;                   // -> wr_usta_else_114.
      R0 = -0x40800000;                 // -1.0
      DM(19, I5) = R0;
      JUMP 0x81dbd0;                         // -> wr_usta_fi_115.
.GLOBAL wr_usta_else_114.;
wr_usta_else_114.:
      R0 = DM(-17, I5);
      R1 = DM(-17, I5);
      F0 = F0 * F1;
      DM(41, I5) = R0;
      R0 = 0x41100000;                  // 9.0
      R1 = DM(41, I5);
      F0 = F0 * F1;
      R1 = 0x41d80000;                  // 27.0
      F0 = F1 + F0;
      I12 = 0x81dbc1;                        // return address - 1: wr_usta_ret_116. - 1
      JUMP 0x81df91;                         // -> wr_usta_sub_recip.
.GLOBAL wr_usta_ret_116.;
wr_usta_ret_116.:
      R1 = 0x41d80000;                  // 27.0
      R2 = DM(41, I5);
      F1 = F1 + F2;
      R2 = DM(-17, I5);
      F1 = F2 * F1;
      F0 = F1 * F0;
      DM(19, I5) = R0;
.GLOBAL wr_usta_fi_115.;
wr_usta_fi_115.:
.GLOBAL wr_usta_fi_113.;
wr_usta_fi_113.:
      R0 = DM(19, I5);
      I12 = 0x81dbd7;                        // return address - 1: wr_usta_ret_117. - 1
      JUMP 0x81df91;                         // -> wr_usta_sub_recip.
.GLOBAL wr_usta_ret_117.;
wr_usta_ret_117.:
      R1 = 0x3f4ccccd;                  // 0.800000011920929
      F0 = F1 * F0;
      DM(-34, I5) = R0;
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x254a60;
      R12 = R11 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      DM(8, I5) = R0;
      R0 = 0x20;
      DM(-41, I5) = R0;
.GLOBAL wr_usta_loop_118.;
wr_usta_loop_118.:
      I12 = 0x81dbf9;                        // return address - 1: wr_usta_rret_119. - 1
      JUMP 0x81dc75;                         // -> wr_usta_rt_st_tick.
.GLOBAL wr_usta_rret_119.;
wr_usta_rret_119.:
      R0 = DM(-41, I5);
      R0 = R0 - 1;
      DM(-41, I5) = R0;
      IF NE JUMP 0x81dbf4;                   // -> wr_usta_loop_118.
      R0 = DM(7, I2);
      R1 = 0x3a2ec33e;                  // 0.0006666666595265269
      F0 = F0 + F1;
      DM(7, I2) = R0;
      R0 = DM(18, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF EQ JUMP 0x81dc4d;                   // -> wr_usta_else_120.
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
      I12 = 0x81dc34;                        // return address - 1: wr_usta_ret_121. - 1
      JUMP 0x81df91;                         // -> wr_usta_sub_recip.
.GLOBAL wr_usta_ret_121.;
wr_usta_ret_121.:
      R1 = 0x40dd0cb3;                  // 6.907800197601318
      F0 = F1 * F0;
      R1 = R1 - R1;                     // 0.0
      F0 = F1 - F0;
      R1 = 0x3fb8aa3b;                  // 1.4426950216293335
      F0 = F0 * F1;
      I12 = 0x81dc46;                        // return address - 1: wr_usta_ret_122. - 1
      JUMP 0x81df1e;                         // -> wr_usta_sub_o_exp2.
.GLOBAL wr_usta_ret_122.;
wr_usta_ret_122.:
      R1 = DM(9, I2);
      F0 = F1 * F0;
      DM(9, I2) = R0;
.GLOBAL wr_usta_else_120.;
wr_usta_else_120.:
.GLOBAL wr_usta_fi_103.;
wr_usta_fi_103.:
      R9 = DM(0x26fc04);
      R12 = 0x4a0;
      R12 = R9 * R12 (SSI);
      R11 = -0x70000000;
      R12 = R11 + R12;
      I2 = R12;                         // this slot's STRATA voice (area 0)
      DM(37, I5) = R12;
      I1 = R12;
      R12 = -0x6efffdf0;
      I4 = R12;
      R10 = 0x94;
      R11 = 0x1;
.GLOBAL wr_usta_loop_123.;
wr_usta_loop_123.:
      R0 = DM(I4, M6);
      R13 = DM(I4, M6);
      DM(I1, M6) = F0;
      R10 = R10 - R11, DM(I1, M6) = R13;
      IF NE JUMP 0x81dc68;                   // -> wr_usta_loop_123.
      I12 = DM(-63, I5);
      JUMP (M14, I12);
.GLOBAL wr_usta_rt_st_tick.;
wr_usta_rt_st_tick.:
      DM(-62, I5) = I12;                // the return address, in its own word
      R0 = R0 - R0;                     // 0.0
      DM(42, I5) = R0;
      R12 = DM(37, I5);
      R13 = 0x4c;
      R12 = R12 + R13;
      DM(14, I5) = R12;
      R0 = 0xc;
      DM(-40, I5) = R0;
.GLOBAL wr_usta_vloop_124.;
wr_usta_vloop_124.:
      R12 = DM(14, I5);
      I3 = R12;
      R0 = DM(0, I3);
      R1 = DM(11, I3);
      F0 = F0 + F1;
      DM(0, I3) = R0;
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF LT JUMP 0x81dc9f;                   // -> wr_usta_else_125.
      R0 = DM(0, I3);
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 - F1;
      DM(0, I3) = R0;
.GLOBAL wr_usta_else_125.;
wr_usta_else_125.:
      R0 = DM(3, I3);
      R1 = DM(4, I3);
      F0 = F0 + F1;
      DM(3, I3) = R0;
      R0 = DM(-27, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81dcc7;                   // -> wr_usta_else_126.
      R12 = DM(9, I3);
      I0 = R12;
      R0 = DM(-38, I5);
      R1 = DM(1, I0);
      F0 = F0 * F1;
      R1 = DM(12, I3);
      F0 = F0 * F1;
      R1 = DM(0, I3);
      F0 = F1 + F0;
      I12 = 0x81dcc1;                        // return address - 1: wr_usta_ret_127. - 1
      JUMP 0x81dfb0;                         // -> wr_usta_sub_o_sint.
.GLOBAL wr_usta_ret_127.;
wr_usta_ret_127.:
      DM(16, I5) = R0;
      JUMP 0x81dcd1;                         // -> wr_usta_fi_128.
.GLOBAL wr_usta_else_126.;
wr_usta_else_126.:
      R0 = DM(0, I3);
      I12 = 0x81dcce;                        // return address - 1: wr_usta_ret_129. - 1
      JUMP 0x81dfb0;                         // -> wr_usta_sub_o_sint.
.GLOBAL wr_usta_ret_129.;
wr_usta_ret_129.:
      DM(16, I5) = R0;
.GLOBAL wr_usta_fi_128.;
wr_usta_fi_128.:
      R0 = DM(16, I5);
      DM(2, I3) = R0;
      R0 = DM(-21, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81dcef;                   // -> wr_usta_else_130.
      R12 = DM(10, I3);
      I0 = R12;
      R0 = DM(16, I5);
      R1 = DM(12, I5);
      F0 = F0 * F1;
      R1 = DM(16, I5);
      R2 = DM(15, I5);
      F1 = F1 * F2;
      R2 = DM(1, I0);
      F1 = F1 * F2;
      F0 = F0 + F1;
      DM(16, I5) = R0;
.GLOBAL wr_usta_else_130.;
wr_usta_else_130.:
      R0 = DM(16, I5);
      R1 = DM(3, I3);
      F0 = F0 * F1;
      R1 = DM(42, I5);
      F0 = F1 + F0;
      DM(42, I5) = R0;
      R13 = DM(14, I5);
      R12 = 0x5c;
      R13 = R12 + R13;
      DM(14, I5) = R13;
      R0 = DM(-40, I5);
      R12 = 0x1;
      R0 = R0 - R12;
      DM(-40, I5) = R0;
      IF NE JUMP 0x81dc85;                   // -> wr_usta_vloop_124.
      R0 = DM(-29, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81dd3a;                   // -> wr_usta_else_131.
      I12 = 0x81dd17;                        // return address - 1: wr_usta_ret_132. - 1
      JUMP 0x81df6e;                         // -> wr_usta_sub_tbi.
.GLOBAL wr_usta_ret_132.;
wr_usta_ret_132.:
      DM(7, I5) = R0;
      R0 = 0x3fc00000;                  // 1.5
      R1 = DM(21, I2);
      F0 = F0 * F1;
      R1 = DM(22, I2);
      F0 = F0 * F1;
      R1 = 0x3e19999a;                  // 0.15000000596046448
      R2 = DM(-54, I5);
      F1 = F1 * F2;
      R2 = DM(44, I2);
      F1 = F1 * F2;
      F0 = F0 + F1;
      R1 = DM(-47, I5);
      R2 = DM(7, I5);
      F1 = F1 * F2;
      F0 = F1 * F0;
      R1 = DM(42, I5);
      F0 = F1 + F0;
      DM(42, I5) = R0;
.GLOBAL wr_usta_else_131.;
wr_usta_else_131.:
      R12 = DM(37, I5);
      R13 = 0x4c;
      R12 = R12 + R13;
      DM(14, I5) = R12;
      R0 = 0xc;
      DM(-40, I5) = R0;
.GLOBAL wr_usta_vloop_133.;
wr_usta_vloop_133.:
      R12 = DM(14, I5);
      I3 = R12;
      R0 = DM(2, I3);
      DM(1, I3) = R0;
      R13 = DM(14, I5);
      R12 = 0x5c;
      R13 = R12 + R13;
      DM(14, I5) = R13;
      R0 = DM(-40, I5);
      R12 = 0x1;
      R0 = R0 - R12;
      DM(-40, I5) = R0;
      IF NE JUMP 0x81dd45;                   // -> wr_usta_vloop_133.
      R0 = DM(-28, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81ddf2;                   // -> wr_usta_else_134.
      R0 = DM(42, I5);
      DM(40, I5) = R0;
      R0 = DM(-52, I5);
      R1 = DM(40, I5);
      F0 = F0 * F1;
      R1 = R1 - R1;                     // 0.0
      F0 = F1 - F0;
      R1 = DM(11, I2);
      F0 = F0 + F1;
      R1 = DM(-52, I5);
      R2 = DM(12, I2);
      F1 = F1 * F2;
      F0 = F0 + F1;
      DM(43, I5) = R0;
      R0 = DM(40, I5);
      DM(11, I2) = R0;
      R0 = DM(43, I5);
      DM(12, I2) = R0;
      R0 = DM(43, I5);
      DM(40, I5) = R0;
      R0 = DM(-51, I5);
      R1 = DM(40, I5);
      F0 = F0 * F1;
      R1 = R1 - R1;                     // 0.0
      F0 = F1 - F0;
      R1 = DM(13, I2);
      F0 = F0 + F1;
      R1 = DM(-51, I5);
      R2 = DM(14, I2);
      F1 = F1 * F2;
      F0 = F0 + F1;
      DM(43, I5) = R0;
      R0 = DM(40, I5);
      DM(13, I2) = R0;
      R0 = DM(43, I5);
      DM(14, I2) = R0;
      R0 = DM(43, I5);
      DM(40, I5) = R0;
      R0 = DM(-50, I5);
      R1 = DM(40, I5);
      F0 = F0 * F1;
      R1 = R1 - R1;                     // 0.0
      F0 = F1 - F0;
      R1 = DM(15, I2);
      F0 = F0 + F1;
      R1 = DM(-50, I5);
      R2 = DM(16, I2);
      F1 = F1 * F2;
      F0 = F0 + F1;
      DM(43, I5) = R0;
      R0 = DM(40, I5);
      DM(15, I2) = R0;
      R0 = DM(43, I5);
      DM(16, I2) = R0;
      R0 = DM(43, I5);
      DM(40, I5) = R0;
      R0 = DM(-49, I5);
      R1 = DM(40, I5);
      F0 = F0 * F1;
      R1 = R1 - R1;                     // 0.0
      F0 = F1 - F0;
      R1 = DM(17, I2);
      F0 = F0 + F1;
      R1 = DM(-49, I5);
      R2 = DM(18, I2);
      F1 = F1 * F2;
      F0 = F0 + F1;
      DM(43, I5) = R0;
      R0 = DM(40, I5);
      DM(17, I2) = R0;
      R0 = DM(43, I5);
      DM(18, I2) = R0;
      R0 = DM(43, I5);
      DM(40, I5) = R0;
      R0 = DM(42, I5);
      R1 = DM(-48, I5);
      F0 = F0 * F1;
      R1 = DM(40, I5);
      R2 = DM(-45, I5);
      F1 = F1 * F2;
      F0 = F0 + F1;
      DM(42, I5) = R0;
.GLOBAL wr_usta_else_134.;
wr_usta_else_134.:
      R0 = DM(42, I5);
      R1 = DM(-8, I5);
      F0 = F0 * F1;
      DM(42, I5) = R0;
      R0 = DM(-26, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81de53;                   // -> wr_usta_else_135.
      R0 = DM(42, I5);
      R1 = DM(-17, I5);
      F0 = F0 * F1;
      DM(42, I5) = R0;
      R1 = 0x40400000;                  // 3.0
      COMP(F0, F1);
      IF LT JUMP 0x81de15;                   // -> wr_usta_else_136.
      R0 = 0x3f800000;                  // 1.0
      DM(42, I5) = R0;
      JUMP 0x81de4c;                         // -> wr_usta_fi_137.
.GLOBAL wr_usta_else_136.;
wr_usta_else_136.:
      R0 = DM(42, I5);
      R1 = -0x3fc00000;                 // -3.0
      COMP(F0, F1);
      IF GT JUMP 0x81de26;                   // -> wr_usta_else_138.
      R0 = -0x40800000;                 // -1.0
      DM(42, I5) = R0;
      JUMP 0x81de4c;                         // -> wr_usta_fi_139.
.GLOBAL wr_usta_else_138.;
wr_usta_else_138.:
      R0 = DM(42, I5);
      R1 = DM(42, I5);
      F0 = F0 * F1;
      DM(41, I5) = R0;
      R0 = 0x41100000;                  // 9.0
      R1 = DM(41, I5);
      F0 = F0 * F1;
      R1 = 0x41d80000;                  // 27.0
      F0 = F1 + F0;
      I12 = 0x81de3d;                        // return address - 1: wr_usta_ret_140. - 1
      JUMP 0x81df91;                         // -> wr_usta_sub_recip.
.GLOBAL wr_usta_ret_140.;
wr_usta_ret_140.:
      R1 = 0x41d80000;                  // 27.0
      R2 = DM(41, I5);
      F1 = F1 + F2;
      R2 = DM(42, I5);
      F1 = F2 * F1;
      F0 = F1 * F0;
      DM(42, I5) = R0;
.GLOBAL wr_usta_fi_139.;
wr_usta_fi_139.:
.GLOBAL wr_usta_fi_137.;
wr_usta_fi_137.:
      R0 = DM(42, I5);
      R1 = DM(-34, I5);
      F0 = F0 * F1;
      DM(42, I5) = R0;
.GLOBAL wr_usta_else_135.;
wr_usta_else_135.:
      R0 = DM(42, I5);
      R1 = 0x3f8ccccd;                  // 1.100000023841858
      F0 = F0 * F1;
      DM(42, I5) = R0;
      R1 = 0x40400000;                  // 3.0
      COMP(F0, F1);
      IF LT JUMP 0x81de6a;                   // -> wr_usta_else_141.
      R0 = 0x3f800000;                  // 1.0
      DM(42, I5) = R0;
      JUMP 0x81dea1;                         // -> wr_usta_fi_142.
.GLOBAL wr_usta_else_141.;
wr_usta_else_141.:
      R0 = DM(42, I5);
      R1 = -0x3fc00000;                 // -3.0
      COMP(F0, F1);
      IF GT JUMP 0x81de7b;                   // -> wr_usta_else_143.
      R0 = -0x40800000;                 // -1.0
      DM(42, I5) = R0;
      JUMP 0x81dea1;                         // -> wr_usta_fi_144.
.GLOBAL wr_usta_else_143.;
wr_usta_else_143.:
      R0 = DM(42, I5);
      R1 = DM(42, I5);
      F0 = F0 * F1;
      DM(41, I5) = R0;
      R0 = 0x41100000;                  // 9.0
      R1 = DM(41, I5);
      F0 = F0 * F1;
      R1 = 0x41d80000;                  // 27.0
      F0 = F1 + F0;
      I12 = 0x81de92;                        // return address - 1: wr_usta_ret_145. - 1
      JUMP 0x81df91;                         // -> wr_usta_sub_recip.
.GLOBAL wr_usta_ret_145.;
wr_usta_ret_145.:
      R1 = 0x41d80000;                  // 27.0
      R2 = DM(41, I5);
      F1 = F1 + F2;
      R2 = DM(42, I5);
      F1 = F2 * F1;
      F0 = F1 * F0;
      DM(42, I5) = R0;
.GLOBAL wr_usta_fi_144.;
wr_usta_fi_144.:
.GLOBAL wr_usta_fi_142.;
wr_usta_fi_142.:
      R0 = DM(42, I5);
      R1 = 0x3f68ba2e;                  // 0.9090908765792847
      F0 = F0 * F1;
      DM(42, I5) = R0;
      R12 = DM(8, I5);
      I4 = R12;
      R0 = DM(42, I5);
      DM(0, I4) = R0;
      R13 = DM(8, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(8, I5) = R13;
      I12 = DM(-62, I5);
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
      IF EQ JUMP 0x81decf;                   // -> wr_usta_else_146.
      R0 = LSHIFT R0 BY -16;
.GLOBAL wr_usta_else_146.;
wr_usta_else_146.:
      R12 = 0xffff;
      R0 = R0 AND R12;
      JUMP (M14, I12);
.GLOBAL wr_usta_sub_tnb.;
wr_usta_sub_tnb.:
      F15 = PASS F0;
      R15 = DM(5, I2);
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
      DM(5, I2) = R15;
      R12 = -0x1f;
      F15 = FLOAT R15 BY R12;
      F0 = PASS F15;
      JUMP (M14, I12);
.GLOBAL wr_usta_sub_tnu.;
wr_usta_sub_tnu.:
      F15 = PASS F0;
      R15 = DM(5, I2);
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
      DM(5, I2) = R15;
      R15 = LSHIFT R15 BY -8;
      R12 = -0x18;
      F15 = FLOAT R15 BY R12;
      F0 = PASS F15;
      JUMP (M14, I12);
.GLOBAL wr_usta_sub_o_exp2.;
wr_usta_sub_o_exp2.:
      F15 = PASS F0;
      R12 = -0x3d040000;                // -126.0
      COMP(F15, F12);
      IF GE JUMP 0x81df2b;                   // -> wr_usta_else_147.
      R15 = R15 - R15;                  // 0.0
      JUMP 0x81df6a;                         // -> wr_usta_fi_148.
.GLOBAL wr_usta_else_147.;
wr_usta_else_147.:
      R12 = 0x42fe0000;                 // 127.0
      F15 = MIN(F15, F12);
      R13 = TRUNC F15;
      R12 = R12 - R12;                  // 0
      F14 = FLOAT R13 BY R12;
      COMP(F15, F14);
      IF GE JUMP 0x81df40;                   // -> wr_usta_else_149.
      R12 = 0x3f800000;                 // 1.0
      F14 = F14 - F12;
      R12 = 0x1;
      R13 = R13 - R12;
.GLOBAL wr_usta_else_149.;
wr_usta_else_149.:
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
.GLOBAL wr_usta_fi_148.;
wr_usta_fi_148.:
      F0 = PASS F15;
      JUMP (M14, I12);
.GLOBAL wr_usta_sub_tbi.;
wr_usta_sub_tbi.:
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
.GLOBAL wr_usta_sub_o_sint.;
wr_usta_sub_o_sint.:
      F15 = PASS F0;
      R12 = 0x3f000000;                 // 0.5
      F14 = F15 + F12;
      R12 = TRUNC F14;
      R13 = R13 - R13;                  // 0
      F13 = FLOAT R12 BY R13;
      COMP(F14, F13);
      IF GE JUMP 0x81dfc4;                   // -> wr_usta_else_150.
      R12 = 0x3f800000;                 // 1.0
      F13 = F13 - F12;
.GLOBAL wr_usta_else_150.;
wr_usta_else_150.:
      F15 = F15 - F13;
      R12 = 0x3e800000;                 // 0.25
      COMP(F15, F12);
      IF LE JUMP 0x81dfd4;                   // -> wr_usta_else_151.
      R12 = 0x3f000000;                 // 0.5
      F15 = F12 - F15;
      JUMP 0x81dfe0;                         // -> wr_usta_fi_152.
.GLOBAL wr_usta_else_151.;
wr_usta_else_151.:
      R12 = -0x41800000;                // -0.25
      COMP(F15, F12);
      IF GE JUMP 0x81dfe0;                   // -> wr_usta_else_153.
      R12 = -0x41000000;                // -0.5
      F15 = F12 - F15;
.GLOBAL wr_usta_else_153.;
wr_usta_else_153.:
.GLOBAL wr_usta_fi_152.;
wr_usta_fi_152.:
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
