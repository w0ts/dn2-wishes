// u_contact.asm -- RIFT's CONTACT (machine type 43) as a genie unit. RIFT by De-Pattern (DN2-Rift),
// AGPL-3.0 (src/dnfw/rift/NOTICE.md). GENERATED from dnfw.rift.genie (unit); do not edit.

.SECTION/PM seg_pmco;

.GLOBAL wr_rift_u_contact.;
wr_rift_u_contact.:
      R0 = -0x6effff00;
      I5 = R0;                          // the hot scratch's base + WIN words (area 1)
      R0 = DM(0x26fc0c);
      R0 = PASS R0;
      IF EQ JUMP 0x81e820;                   // -> wr_ucnt_else_1.
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 5;
      R11 = -0x70000000;
      R12 = R11 + R12;
      I2 = R12;                         // this slot's CONTACT voice (area 0)
      DM(-49, I5) = R12;
      R0 = R0 - R0;                     // 0
      DM(3, I2) = R0;
      DM(7, I2) = R0;
.GLOBAL wr_ucnt_else_1.;
wr_ucnt_else_1.:
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 5;
      R11 = -0x70000000;
      R12 = R11 + R12;
      I2 = R12;                         // this slot's CONTACT voice (area 0)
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
      I12 = 0x81e84e;                        // return address - 1: wr_ucnt_ret_2. - 1
      JUMP 0x81ebe6;                         // -> wr_ucnt_sub_half.
.GLOBAL wr_ucnt_ret_2.;
wr_ucnt_ret_2.:
      R8 = PASS R0;
      R12 = -0x8;
      F8 = FLOAT R8 BY R12;
      DM(-55, I5) = R8;
      R0 = DM(3, I2);
      R1 = 0x434e5421;
      COMP(R0, R1);
      IF EQ JUMP 0x81e870;                   // -> wr_ucnt_else_3.
      R12 = DM(-49, I5);
      I4 = R12;
      R5 = R5 - R5;                     // 0.0
      R10 = 0x4;
.GLOBAL wr_ucnt_loop_4.;
wr_ucnt_loop_4.:
      DM(I4, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP 0x81e866;                   // -> wr_ucnt_loop_4.
      R0 = 0x434e5421;
      DM(3, I2) = R0;
.GLOBAL wr_ucnt_else_3.;
wr_ucnt_else_3.:
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x26fcd0;
      R12 = R11 + R12;
      I1 = R12;
      R0 = R0 - R0;                     // 0
      DM(0, I1) = R0;
      R0 = DM(-50, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81e88c;                   // -> wr_ucnt_else_5.
      R0 = R0 - R0;                     // 0
      DM(7, I2) = R0;
      JUMP 0x81e909;                         // -> wr_ucnt_fi_6.
.GLOBAL wr_ucnt_else_5.;
wr_ucnt_else_5.:
      R0 = DM(0, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x81e909;                   // -> wr_ucnt_else_7.
      R0 = DM(7, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x81e8f7;                   // -> wr_ucnt_else_8.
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
.GLOBAL wr_ucnt_loop_9.;
wr_ucnt_loop_9.:
      R6 = DM(I1, M6);
      F7 = MAX(F7, F6);
      F6 = F13 - F6;
      F7 = MAX(F7, F6);
      R10 = R10 - 1;
      IF NE JUMP 0x81e8ad;                   // -> wr_ucnt_loop_9.
      R0 = DM(7, I2);
      R12 = 0x37800000;                 // 1.52587890625e-05
      COMP(F7, F12);
      IF GE JUMP 0x81e8e7;                   // -> wr_ucnt_else_10.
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
      IF GT JUMP 0x81e8e0;                   // -> wr_ucnt_else_11.
      JUMP 0x81e8e4;                         // -> wr_ucnt_fi_12.
.GLOBAL wr_ucnt_else_11.;
wr_ucnt_else_11.:
      R11 = 0x1;
      R0 = R11 + R0;
.GLOBAL wr_ucnt_fi_12.;
wr_ucnt_fi_12.:
      JUMP 0x81e8e9;                         // -> wr_ucnt_fi_13.
.GLOBAL wr_ucnt_else_10.;
wr_ucnt_else_10.:
      R0 = 0x1;
.GLOBAL wr_ucnt_fi_13.;
wr_ucnt_fi_13.:
      DM(7, I2) = R0;
      R12 = 0x40;
      COMP(R0, R12);
      IF LE JUMP 0x81e8f4;                   // -> wr_ucnt_else_14.
      R0 = R0 - R0;                     // 0
      DM(0, I2) = R0;
.GLOBAL wr_ucnt_else_14.;
wr_ucnt_else_14.:
      JUMP 0x81e909;                         // -> wr_ucnt_fi_15.
.GLOBAL wr_ucnt_else_8.;
wr_ucnt_else_8.:
      R10 = DM(0x26fc04);
      R0 = 0x1;
      R0 = LSHIFT R0 BY R10;
      R11 = DM(0x25c4b0);
      R0 = R0 AND R11;
      IF EQ JUMP 0x81e909;                   // -> wr_ucnt_else_16.
      R0 = 0x1;
      DM(7, I2) = R0;
.GLOBAL wr_ucnt_else_16.;
wr_ucnt_else_16.:
.GLOBAL wr_ucnt_fi_15.;
wr_ucnt_fi_15.:
.GLOBAL wr_ucnt_else_7.;
wr_ucnt_else_7.:
.GLOBAL wr_ucnt_fi_6.;
wr_ucnt_fi_6.:
      R0 = DM(0, I2);
      R1 = DM(-50, I5);
      R0 = R0 OR R1;
      IF EQ JUMP 0x81e998;                   // -> wr_ucnt_else_17.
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
.GLOBAL wr_ucnt_vloop_18.;
wr_ucnt_vloop_18.:
      R12 = DM(-58, I5);
      I3 = R12;
      R10 = DM(0, I3);
      R12 = DM(-60, I5);
      R10 = R12 + R10;
      R12 = 0x25c48c;
      R0 = R12 + R10;
      I12 = 0x81e944;                        // return address - 1: wr_ucnt_ret_19. - 1
      JUMP 0x81ebe6;                         // -> wr_ucnt_sub_half.
.GLOBAL wr_ucnt_ret_19.;
wr_ucnt_ret_19.:
      R4 = PASS R0;
      R4 = LSHIFT R4 BY -8;
      R12 = DM(-58, I5);
      I3 = R12;
      R12 = DM(1, I3);
      R4 = MIN(R4, R12);
      R5 = DM(3, I3);
      R5 = PASS R5;
      IF EQ JUMP 0x81e961;                   // -> wr_ucnt_else_20.
      R12 = R12 - R12;                  // 0
      F4 = FLOAT R4 BY R12;
      F4 = F4 * F5;
      R6 = 0x3f008312;                  // 0.5019999742507935
      F4 = F4 + F6;
      R4 = TRUNC F4;
.GLOBAL wr_ucnt_else_20.;
wr_ucnt_else_20.:
      R12 = DM(-58, I5);
      I3 = R12;
      R12 = DM(2, I3);
      R12 = PASS R12;
      IF EQ JUMP 0x81e975;                   // -> wr_ucnt_else_21.
      R4 = R4 * R12 (SSI);
      R4 = LSHIFT R4 BY -7;
      R13 = 0x1;
      R12 = R12 - R13;
      R4 = MIN(R4, R12);
.GLOBAL wr_ucnt_else_21.;
wr_ucnt_else_21.:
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
      IF NE JUMP 0x81e930;                   // -> wr_ucnt_vloop_18.
.GLOBAL wr_ucnt_else_17.;
wr_ucnt_else_17.:
      R9 = DM(0x26fc04);
      R10 = R9 + R9;
      R12 = 0x25cee6;
      R0 = R12 + R10;
      I12 = 0x81e9a7;                        // return address - 1: wr_ucnt_ret_22. - 1
      JUMP 0x81ebe6;                         // -> wr_ucnt_sub_half.
.GLOBAL wr_ucnt_ret_22.;
wr_ucnt_ret_22.:
      R4 = PASS R0;
      R12 = 0xf;
      R4 = R4 AND R12;
      DM(-56, I5) = R4;
      R0 = DM(-50, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81e9d9;                   // -> wr_ucnt_else_23.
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
      R11 = 0x26fd10;
      R12 = R11 + R12;
      I1 = R12;
      R9 = DM(0x26fc04);
      DM(0, I1) = R9;
.GLOBAL wr_ucnt_else_23.;
wr_ucnt_else_23.:
      R0 = DM(0, I2);
      R0 = PASS R0;
      IF NE JUMP 0x81e9fb;                   // -> wr_ucnt_else_24.
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x254a60;
      R12 = R11 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      I4 = R0;                          // the slot's buffer
      R5 = R5 - R5;                     // 0.0
      R10 = 0x20;
.GLOBAL wr_ucnt_loop_25.;
wr_ucnt_loop_25.:
      DM(I4, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP 0x81e9f3;                   // -> wr_ucnt_loop_25.
      JUMP 0x81ea67;                         // -> wr_ucnt_fi_26.
.GLOBAL wr_ucnt_else_24.;
wr_ucnt_else_24.:
      R9 = DM(-56, I5);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x26fd10;
      R12 = R11 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      R9 = DM(0x26fc04);
      COMP(R0, R9);
      IF NE JUMP 0x81ea4b;                   // -> wr_ucnt_else_27.
      R9 = DM(-56, I5);
      R9 = LSHIFT R9 BY 2;
      R12 = 0x26fd90;
      R12 = R12 + R9;
      I4 = R12;
      R0 = DM(0, I4);
      R8 = DM(0x2de118);
      COMP(R0, R8);
      IF NE JUMP 0x81ea40;                   // -> wr_ucnt_else_28.
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x254a60;
      R12 = R11 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      I4 = R0;                          // the slot's buffer
      R5 = R5 - R5;                     // 0.0
      R10 = 0x20;
.GLOBAL wr_ucnt_loop_29.;
wr_ucnt_loop_29.:
      DM(I4, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP 0x81ea38;                   // -> wr_ucnt_loop_29.
      JUMP 0x81ea48;                         // -> wr_ucnt_fi_30.
.GLOBAL wr_ucnt_else_28.;
wr_ucnt_else_28.:
      DM(0, I4) = R8;
      I12 = 0x81ea47;                        // return address - 1: wr_ucnt_rret_31. - 1
      JUMP 0x81ea6e;                         // -> wr_ucnt_rt_cn_render.
.GLOBAL wr_ucnt_rret_31.;
wr_ucnt_rret_31.:
.GLOBAL wr_ucnt_fi_30.;
wr_ucnt_fi_30.:
      JUMP 0x81ea67;                         // -> wr_ucnt_fi_32.
.GLOBAL wr_ucnt_else_27.;
wr_ucnt_else_27.:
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
.GLOBAL wr_ucnt_loop_33.;
wr_ucnt_loop_33.:
      DM(I4, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP 0x81ea62;                   // -> wr_ucnt_loop_33.
.GLOBAL wr_ucnt_fi_32.;
wr_ucnt_fi_32.:
.GLOBAL wr_ucnt_fi_26.;
wr_ucnt_fi_26.:
      R12 = DM(0x26fc08);
      I12 = R12;
      JUMP (M14, I12);                  // back to the RIFT walk
.GLOBAL wr_ucnt_rt_cn_render.;
wr_ucnt_rt_cn_render.:
      DM(-31, I5) = I12;                // the return address, in its own word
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
      IF LT JUMP 0x81eaf9;                   // -> wr_ucnt_else_34.
      R0 = R0 - R0;                     // 0
      DM(-54, I5) = R0;
      R0 = 0x10;
      DM(-63, I5) = R0;
.GLOBAL wr_ucnt_vloop_35.;
wr_ucnt_vloop_35.:
      R0 = DM(-53, I5);
      R12 = 0x3;
      R9 = R0 - R12;
      R9 = PASS R9;
      IF LT JUMP 0x81eadc;                   // -> wr_ucnt_else_36.
      R10 = DM(-56, I5);
      COMP(R9, R10);
      IF NE JUMP 0x81eab6;                   // -> wr_ucnt_else_37.
      R12 = 0x1;
      R0 = LSHIFT R12 BY R10;
      DM(-54, I5) = R0;
      R0 = R0 - R0;                     // 0
      JUMP 0x81eada;                         // -> wr_ucnt_fi_38.
.GLOBAL wr_ucnt_else_37.;
wr_ucnt_else_37.:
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
      IF EQ JUMP 0x81eada;                   // -> wr_ucnt_else_39.
      R0 = R0 - R0;                     // 0
.GLOBAL wr_ucnt_else_39.;
wr_ucnt_else_39.:
.GLOBAL wr_ucnt_fi_38.;
wr_ucnt_fi_38.:
      DM(-53, I5) = R0;
.GLOBAL wr_ucnt_else_36.;
wr_ucnt_else_36.:
      R0 = DM(-63, I5);
      R12 = 0x1;
      R0 = R0 - R12;
      DM(-63, I5) = R0;
      IF NE JUMP 0x81ea9c;                   // -> wr_ucnt_vloop_35.
      R9 = DM(-52, I5);
      R12 = 0x3;
      R9 = R9 - R12;
      R13 = LSHIFT R9 BY 2;
      R12 = 0x26fe10;
      R13 = R12 + R13;
      I1 = R13;
      R0 = DM(-54, I5);
      DM(0, I1) = R0;
.GLOBAL wr_ucnt_else_34.;
wr_ucnt_else_34.:
      R0 = DM(-47, I5);
      DM(-51, I5) = R0;
      R0 = TRUNC F0;
      DM(-52, I5) = R0;
      R0 = DM(-40, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = 0x3fa28f5c;                  // 1.2699999809265137
      F0 = F0 * F1;
      DM(-57, I5) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(-61, I5) = R0;
      R0 = DM(-46, I5);
      R1 = 0x3f000000;                  // 0.5
      COMP(F0, F1);
      IF LE JUMP 0x81eb2e;                   // -> wr_ucnt_else_40.
      R0 = DM(-46, I5);
      R1 = 0x42c00000;                  // 96.0
      F0 = F0 - F1;
      R1 = 0x3d83ad4c;                  // 0.06429538130760193
      F0 = F0 * F1;
      I12 = 0x81eb28;                        // return address - 1: wr_ucnt_ret_41. - 1
      JUMP 0x81ebfe;                         // -> wr_ucnt_sub_o_exp2.
.GLOBAL wr_ucnt_ret_41.;
wr_ucnt_ret_41.:
      R1 = DM(-57, I5);
      F0 = F0 * F1;
      DM(-61, I5) = R0;
.GLOBAL wr_ucnt_else_40.;
wr_ucnt_else_40.:
      R0 = 0x3f000000;                  // 0.5
      DM(-64, I5) = R0;
      DM(-62, I5) = R0;
      R0 = 0x268538;
      DM(-53, I5) = R0;
      R0 = DM(-52, I5);
      R12 = 0x1;
      COMP(R0, R12);
      IF NE JUMP 0x81eb4a;                   // -> wr_ucnt_else_42.
      R0 = 0x3f800000;                  // 1.0
      DM(-64, I5) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(-62, I5) = R0;
.GLOBAL wr_ucnt_else_42.;
wr_ucnt_else_42.:
      R0 = DM(-52, I5);
      R12 = 0x2;
      COMP(R0, R12);
      IF NE JUMP 0x81eb5a;                   // -> wr_ucnt_else_43.
      R0 = R0 - R0;                     // 0.0
      DM(-64, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      DM(-62, I5) = R0;
.GLOBAL wr_ucnt_else_43.;
wr_ucnt_else_43.:
      R0 = DM(-52, I5);
      R12 = 0x3;
      COMP(R0, R12);
      IF LT JUMP 0x81eba6;                   // -> wr_ucnt_else_44.
      R0 = DM(-52, I5);
      R12 = 0x3;
      R9 = R0 - R12;
      R10 = LSHIFT R9 BY 8;
      R12 = 0x259f68;
      R10 = R12 + R10;
      DM(-53, I5) = R10;
      R10 = DM(-56, I5);
      COMP(R9, R10);
      IF NE JUMP 0x81eb7b;                   // -> wr_ucnt_else_45.
      R0 = R0 - R0;                     // 0.0
      DM(-61, I5) = R0;
.GLOBAL wr_ucnt_else_45.;
wr_ucnt_else_45.:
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
      IF EQ JUMP 0x81eba6;                   // -> wr_ucnt_else_46.
      R0 = R0 - R0;                     // 0.0
      DM(-61, I5) = R0;
.GLOBAL wr_ucnt_else_46.;
wr_ucnt_else_46.:
.GLOBAL wr_ucnt_else_44.;
wr_ucnt_else_44.:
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
      IF NE JUMP 0x81ebd2;                   // -> wr_ucnt_else_47.
      R10 = 0x20;
.GLOBAL wr_ucnt_loop_48.;
wr_ucnt_loop_48.:
      DM(I4, M6) = F3;
      R10 = R10 - 1;
      IF NE JUMP 0x81ebca;                   // -> wr_ucnt_loop_48.
      JUMP 0x81ebe2;                         // -> wr_ucnt_fi_49.
.GLOBAL wr_ucnt_else_47.;
wr_ucnt_else_47.:
      R10 = 0x20;
.GLOBAL wr_ucnt_loop_50.;
wr_ucnt_loop_50.:
      R0 = DM(0, I1);
      R1 = DM(32, I1);
      F0 = F0 * F5;
      F1 = F1 * F6;
      F0 = F0 + F1;
      F0 = F0 * F7;
      DM(I4, M6) = F0;
      R2 = DM(I1, M6);
      R10 = R10 - 1;
      IF NE JUMP 0x81ebd4;                   // -> wr_ucnt_loop_50.
.GLOBAL wr_ucnt_fi_49.;
wr_ucnt_fi_49.:
      I12 = DM(-31, I5);
      JUMP (M14, I12);
.GLOBAL wr_ucnt_sub_half.;
wr_ucnt_sub_half.:
      R12 = 0x2;
      R1 = R0 AND R12;
      R12 = -0x4;
      R0 = R0 AND R12;
      I1 = R0;
      R0 = DM(0, I1);
      R1 = PASS R1;
      IF EQ JUMP 0x81ebf8;                   // -> wr_ucnt_else_51.
      R0 = LSHIFT R0 BY -16;
.GLOBAL wr_ucnt_else_51.;
wr_ucnt_else_51.:
      R12 = 0xffff;
      R0 = R0 AND R12;
      JUMP (M14, I12);
.GLOBAL wr_ucnt_sub_o_exp2.;
wr_ucnt_sub_o_exp2.:
      F15 = PASS F0;
      R12 = -0x3d040000;                // -126.0
      COMP(F15, F12);
      IF GE JUMP 0x81ec0b;                   // -> wr_ucnt_else_52.
      R15 = R15 - R15;                  // 0.0
      JUMP 0x81ec4a;                         // -> wr_ucnt_fi_53.
.GLOBAL wr_ucnt_else_52.;
wr_ucnt_else_52.:
      R12 = 0x42fe0000;                 // 127.0
      F15 = MIN(F15, F12);
      R13 = TRUNC F15;
      R12 = R12 - R12;                  // 0
      F14 = FLOAT R13 BY R12;
      COMP(F15, F14);
      IF GE JUMP 0x81ec20;                   // -> wr_ucnt_else_54.
      R12 = 0x3f800000;                 // 1.0
      F14 = F14 - F12;
      R12 = 0x1;
      R13 = R13 - R12;
.GLOBAL wr_ucnt_else_54.;
wr_ucnt_else_54.:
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
.GLOBAL wr_ucnt_fi_53.;
wr_ucnt_fi_53.:
      F0 = PASS F15;
      JUMP (M14, I12);
