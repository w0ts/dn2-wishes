// u_organ.asm -- RIFT's ORGAN (machine type 37) as a genie unit. RIFT by De-Pattern (DN2-Rift),
// AGPL-3.0 (src/dnfw/rift/NOTICE.md). GENERATED from dnfw.rift.genie (unit); do not edit.

.SECTION/PM seg_pmco;

.GLOBAL wr_rift_u_organ.;
wr_rift_u_organ.:
      R0 = -0x6effff00;
      I5 = R0;                          // the hot scratch's base + WIN words (area 1)
      R0 = DM(0x26fc0c);
      R0 = PASS R0;
      IF EQ JUMP 0x81b022;                   // -> wr_uorg_else_1.
      R9 = DM(0x26fc04);
      R12 = 0x110;
      R12 = R9 * R12 (SSI);
      R11 = -0x70000000;
      R12 = R11 + R12;
      I2 = R12;                         // this slot's ORGAN voice (area 0)
      R0 = R0 - R0;                     // 0
      DM(5, I2) = R0;
      DM(67, I2) = R0;
      DM(1, I2) = R0;
.GLOBAL wr_uorg_else_1.;
wr_uorg_else_1.:
      R9 = DM(0x26fc04);
      R12 = 0x110;
      R12 = R9 * R12 (SSI);
      R11 = -0x70000000;
      R12 = R11 + R12;
      I2 = R12;                         // this slot's ORGAN voice (area 0)
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x26fcd0;
      R12 = R11 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      R0 = PASS R0;
      IF EQ JUMP 0x81b04a;                   // -> wr_uorg_else_2.
      R0 = R0 - R0;                     // 0
      DM(0, I1) = R0;
      DM(0, I2) = R0;
      DM(2, I2) = R0;
.GLOBAL wr_uorg_else_2.;
wr_uorg_else_2.:
      R0 = DM(0x25c4ac);
      R0 = LSHIFT R0 BY -16;
      R1 = 0x1;
      R9 = DM(0x26fc04);
      R1 = LSHIFT R1 BY R9;
      R0 = R0 AND R1;
      DM(-55, I5) = R0;
      R9 = DM(0x26fc04);
      R10 = R9 + R9;
      R12 = 0x25c48e;
      R0 = R12 + R10;
      I12 = 0x81b069;                        // return address - 1: wr_uorg_ret_3. - 1
      JUMP 0x81c987;                         // -> wr_uorg_sub_half.
.GLOBAL wr_uorg_ret_3.;
wr_uorg_ret_3.:
      R8 = PASS R0;
      R12 = -0x8;
      F8 = FLOAT R8 BY R12;
      DM(-54, I5) = R8;
      R0 = DM(-55, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81b07e;                   // -> wr_uorg_else_4.
      R0 = R0 - R0;                     // 0
      DM(67, I2) = R0;
      JUMP 0x81b112;                         // -> wr_uorg_fi_5.
.GLOBAL wr_uorg_else_4.;
wr_uorg_else_4.:
      R0 = DM(0, I2);
      R6 = DM(1, I2);
      R0 = R0 OR R6;
      IF EQ JUMP 0x81b112;                   // -> wr_uorg_else_6.
      R0 = DM(67, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x81b0ff;                   // -> wr_uorg_else_7.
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
.GLOBAL wr_uorg_loop_8.;
wr_uorg_loop_8.:
      R6 = DM(I1, M6);
      F7 = MAX(F7, F6);
      F6 = F13 - F6;
      F7 = MAX(F7, F6);
      R10 = R10 - 1;
      IF NE JUMP 0x81b0a2;                   // -> wr_uorg_loop_8.
      R0 = DM(67, I2);
      R6 = LSHIFT R0 BY -30;
      R12 = 0x3fffffff;
      R0 = R0 AND R12;
      R12 = 0x37800000;                 // 1.52587890625e-05
      COMP(F7, F12);
      IF GE JUMP 0x81b0ee;                   // -> wr_uorg_else_9.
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
      IF GT JUMP 0x81b0e7;                   // -> wr_uorg_else_10.
      R11 = 0x1;
      R0 = R11 + R0;
      R6 = PASS R6;
      IF EQ JUMP 0x81b0e4;                   // -> wr_uorg_else_11.
      R0 = 0x1;
.GLOBAL wr_uorg_else_11.;
wr_uorg_else_11.:
      JUMP 0x81b0eb;                         // -> wr_uorg_fi_12.
.GLOBAL wr_uorg_else_10.;
wr_uorg_else_10.:
      R11 = 0x20;
      R0 = R11 + R0;
.GLOBAL wr_uorg_fi_12.;
wr_uorg_fi_12.:
      JUMP 0x81b0f0;                         // -> wr_uorg_fi_13.
.GLOBAL wr_uorg_else_9.;
wr_uorg_else_9.:
      R0 = 0x1;
.GLOBAL wr_uorg_fi_13.;
wr_uorg_fi_13.:
      DM(67, I2) = R0;
      R12 = 0x800;
      COMP(R0, R12);
      IF LE JUMP 0x81b0fc;                   // -> wr_uorg_else_14.
      R0 = R0 - R0;                     // 0
      DM(0, I2) = R0;
.GLOBAL wr_uorg_else_14.;
wr_uorg_else_14.:
      JUMP 0x81b112;                         // -> wr_uorg_fi_15.
.GLOBAL wr_uorg_else_7.;
wr_uorg_else_7.:
      R10 = DM(0x26fc04);
      R0 = 0x1;
      R0 = LSHIFT R0 BY R10;
      R11 = DM(0x25c4b0);
      R0 = R0 AND R11;
      IF EQ JUMP 0x81b112;                   // -> wr_uorg_else_16.
      R0 = 0x1;
      DM(67, I2) = R0;
.GLOBAL wr_uorg_else_16.;
wr_uorg_else_16.:
.GLOBAL wr_uorg_fi_15.;
wr_uorg_fi_15.:
.GLOBAL wr_uorg_else_6.;
wr_uorg_else_6.:
.GLOBAL wr_uorg_fi_5.;
wr_uorg_fi_5.:
      R0 = DM(0, I2);
      R1 = 0x1;
      COMP(R0, R1);
      IF EQ JUMP 0x81b11d;                   // -> wr_uorg_else_17.
      R0 = R0 - R0;                     // 0
      DM(0, I2) = R0;
.GLOBAL wr_uorg_else_17.;
wr_uorg_else_17.:
      R0 = DM(1, I2);
      R1 = 0x1;
      COMP(R0, R1);
      IF EQ JUMP 0x81b128;                   // -> wr_uorg_else_18.
      R0 = R0 - R0;                     // 0
      DM(1, I2) = R0;
.GLOBAL wr_uorg_else_18.;
wr_uorg_else_18.:
      R0 = DM(2, I2);
      R1 = 0x1;
      COMP(R0, R1);
      IF EQ JUMP 0x81b133;                   // -> wr_uorg_else_19.
      R0 = R0 - R0;                     // 0
      DM(2, I2) = R0;
.GLOBAL wr_uorg_else_19.;
wr_uorg_else_19.:
      R0 = DM(5, I2);
      R1 = 0x4f524721;
      COMP(R0, R1);
      IF EQ JUMP 0x81b141;                   // -> wr_uorg_else_20.
      R0 = R0 - R0;                     // 0
      DM(0, I2) = R0;
      DM(2, I2) = R0;
.GLOBAL wr_uorg_else_20.;
wr_uorg_else_20.:
      R0 = DM(-55, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81b184;                   // -> wr_uorg_else_21.
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x26fc90;
      R12 = R11 + R12;
      I1 = R12;
      R0 = R0 - R0;                     // 0
      DM(0, I1) = R0;
      R0 = DM(-54, I5);
      DM(3, I2) = R0;
      R9 = DM(0x26fc04);
      R10 = R9 + R9;
      R12 = 0x25c4c0;
      R0 = R12 + R10;
      I12 = 0x81b16a;                        // return address - 1: wr_uorg_ret_22. - 1
      JUMP 0x81c987;                         // -> wr_uorg_sub_half.
.GLOBAL wr_uorg_ret_22.;
wr_uorg_ret_22.:
      R4 = PASS R0;
      R4 = LSHIFT R4 BY -8;
      R12 = 0x7f;
      R4 = MIN(R4, R12);
      R12 = R12 - R12;                  // 0
      F4 = FLOAT R4 BY R12;
      R5 = 0x3c010204;                  // 0.007874015718698502
      F4 = F4 * F5;
      DM(39, I2) = R4;
      R0 = 0x1;
      DM(1, I2) = R0;
      R0 = DM(0, I2);
      DM(2, I2) = R0;
.GLOBAL wr_uorg_else_21.;
wr_uorg_else_21.:
      R0 = DM(0, I2);
      R1 = DM(1, I2);
      R0 = R0 OR R1;
      IF EQ JUMP 0x81b65d;                   // -> wr_uorg_else_23.
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 7;
      R13 = LSHIFT R9 BY 4;
      R12 = R12 + R13;
      R13 = LSHIFT R9 BY 1;
      R10 = R12 + R13;
      DM(-56, I5) = R10;
      R10 = DM(-56, I5);
      R12 = 0x25c568;
      R0 = R12 + R10;
      I12 = 0x81b1a9;                        // return address - 1: wr_uorg_ret_24. - 1
      JUMP 0x81c987;                         // -> wr_uorg_sub_half.
.GLOBAL wr_uorg_ret_24.;
wr_uorg_ret_24.:
      R4 = PASS R0;
      R4 = LSHIFT R4 BY -8;
      R12 = 0x78;
      R4 = MIN(R4, R12);
      R12 = R12 - R12;                  // 0
      F4 = FLOAT R4 BY R12;
      R6 = 0x3f877777;                  // 1.0583332777023315
      F4 = F4 * F6;
      R6 = 0x3f008312;                  // 0.5019999742507935
      F4 = F4 + F6;
      R4 = TRUNC F4;
      DM(-46, I5) = R4;
      R12 = LSHIFT R4 BY 2;
      R4 = R12 + R4;
      R4 = LSHIFT R4 BY -7;
      R12 = 0x4;
      R4 = MIN(R4, R12);
      DM(-53, I5) = R4;
      R12 = R12 - R12;                  // 0
      F4 = FLOAT R4 BY R12;
      DM(-14, I5) = R4;
      R10 = DM(-56, I5);
      R12 = 0x25c570;
      R0 = R12 + R10;
      I12 = 0x81b1e0;                        // return address - 1: wr_uorg_ret_25. - 1
      JUMP 0x81c987;                         // -> wr_uorg_sub_half.
.GLOBAL wr_uorg_ret_25.;
wr_uorg_ret_25.:
      R4 = PASS R0;
      R4 = LSHIFT R4 BY -8;
      R12 = 0x7f;
      R4 = MIN(R4, R12);
      DM(-45, I5) = R4;
      R12 = R12 - R12;                  // 0
      F4 = FLOAT R4 BY R12;
      DM(-13, I5) = R4;
      R10 = DM(-56, I5);
      R12 = 0x25c57c;
      R0 = R12 + R10;
      I12 = 0x81b1fc;                        // return address - 1: wr_uorg_ret_26. - 1
      JUMP 0x81c987;                         // -> wr_uorg_sub_half.
.GLOBAL wr_uorg_ret_26.;
wr_uorg_ret_26.:
      R4 = PASS R0;
      R4 = LSHIFT R4 BY -8;
      R12 = 0x7f;
      R4 = MIN(R4, R12);
      DM(-44, I5) = R4;
      R12 = R12 - R12;                  // 0
      F4 = FLOAT R4 BY R12;
      DM(-12, I5) = R4;
      R10 = DM(-56, I5);
      R12 = 0x25c586;
      R0 = R12 + R10;
      I12 = 0x81b218;                        // return address - 1: wr_uorg_ret_27. - 1
      JUMP 0x81c987;                         // -> wr_uorg_sub_half.
.GLOBAL wr_uorg_ret_27.;
wr_uorg_ret_27.:
      R4 = PASS R0;
      R4 = LSHIFT R4 BY -8;
      R12 = 0x7f;
      R4 = MIN(R4, R12);
      DM(-43, I5) = R4;
      R12 = R12 - R12;                  // 0
      F4 = FLOAT R4 BY R12;
      DM(-11, I5) = R4;
      R10 = DM(-56, I5);
      R12 = 0x25c584;
      R0 = R12 + R10;
      I12 = 0x81b234;                        // return address - 1: wr_uorg_ret_28. - 1
      JUMP 0x81c987;                         // -> wr_uorg_sub_half.
.GLOBAL wr_uorg_ret_28.;
wr_uorg_ret_28.:
      R4 = PASS R0;
      R4 = LSHIFT R4 BY -8;
      R12 = 0x7f;
      R4 = MIN(R4, R12);
      DM(-42, I5) = R4;
      R12 = R12 - R12;                  // 0
      F4 = FLOAT R4 BY R12;
      DM(-10, I5) = R4;
      R10 = DM(-56, I5);
      R12 = 0x25c580;
      R0 = R12 + R10;
      I12 = 0x81b250;                        // return address - 1: wr_uorg_ret_29. - 1
      JUMP 0x81c987;                         // -> wr_uorg_sub_half.
.GLOBAL wr_uorg_ret_29.;
wr_uorg_ret_29.:
      R4 = PASS R0;
      R4 = LSHIFT R4 BY -8;
      R12 = 0x7f;
      R4 = MIN(R4, R12);
      DM(-41, I5) = R4;
      R12 = R12 - R12;                  // 0
      F4 = FLOAT R4 BY R12;
      DM(-9, I5) = R4;
      R10 = DM(-56, I5);
      R12 = 0x25c588;
      R0 = R12 + R10;
      I12 = 0x81b26c;                        // return address - 1: wr_uorg_ret_30. - 1
      JUMP 0x81c987;                         // -> wr_uorg_sub_half.
.GLOBAL wr_uorg_ret_30.;
wr_uorg_ret_30.:
      R4 = PASS R0;
      R4 = LSHIFT R4 BY -8;
      R12 = 0x7f;
      R4 = MIN(R4, R12);
      DM(-40, I5) = R4;
      R12 = R12 - R12;                  // 0
      F4 = FLOAT R4 BY R12;
      DM(-8, I5) = R4;
      R10 = DM(-56, I5);
      R12 = 0x25c58e;
      R0 = R12 + R10;
      I12 = 0x81b288;                        // return address - 1: wr_uorg_ret_31. - 1
      JUMP 0x81c987;                         // -> wr_uorg_sub_half.
.GLOBAL wr_uorg_ret_31.;
wr_uorg_ret_31.:
      R4 = PASS R0;
      R4 = LSHIFT R4 BY -8;
      R12 = 0x7f;
      R4 = MIN(R4, R12);
      DM(-39, I5) = R4;
      R12 = R12 - R12;                  // 0
      F4 = FLOAT R4 BY R12;
      DM(-7, I5) = R4;
      R10 = DM(-56, I5);
      R12 = 0x25c58a;
      R0 = R12 + R10;
      I12 = 0x81b2a4;                        // return address - 1: wr_uorg_ret_32. - 1
      JUMP 0x81c987;                         // -> wr_uorg_sub_half.
.GLOBAL wr_uorg_ret_32.;
wr_uorg_ret_32.:
      R4 = PASS R0;
      R4 = LSHIFT R4 BY -8;
      R12 = 0x7f;
      R4 = MIN(R4, R12);
      DM(-38, I5) = R4;
      R12 = R12 - R12;                  // 0
      F4 = FLOAT R4 BY R12;
      DM(-6, I5) = R4;
      R10 = DM(-56, I5);
      R12 = 0x25c592;
      R0 = R12 + R10;
      I12 = 0x81b2c0;                        // return address - 1: wr_uorg_ret_33. - 1
      JUMP 0x81c987;                         // -> wr_uorg_sub_half.
.GLOBAL wr_uorg_ret_33.;
wr_uorg_ret_33.:
      R4 = PASS R0;
      R4 = LSHIFT R4 BY -8;
      R12 = 0x7f;
      R4 = MIN(R4, R12);
      DM(-37, I5) = R4;
      R12 = R12 - R12;                  // 0
      F4 = FLOAT R4 BY R12;
      DM(-5, I5) = R4;
      R10 = DM(-56, I5);
      R12 = 0x25c58c;
      R0 = R12 + R10;
      I12 = 0x81b2dc;                        // return address - 1: wr_uorg_ret_34. - 1
      JUMP 0x81c987;                         // -> wr_uorg_sub_half.
.GLOBAL wr_uorg_ret_34.;
wr_uorg_ret_34.:
      R4 = PASS R0;
      R4 = LSHIFT R4 BY -8;
      R12 = 0x7f;
      R4 = MIN(R4, R12);
      DM(-36, I5) = R4;
      R12 = R12 - R12;                  // 0
      F4 = FLOAT R4 BY R12;
      DM(-4, I5) = R4;
      R10 = DM(-56, I5);
      R12 = 0x25c5a8;
      R0 = R12 + R10;
      I12 = 0x81b2f8;                        // return address - 1: wr_uorg_ret_35. - 1
      JUMP 0x81c987;                         // -> wr_uorg_sub_half.
.GLOBAL wr_uorg_ret_35.;
wr_uorg_ret_35.:
      R4 = PASS R0;
      R4 = LSHIFT R4 BY -8;
      R12 = 0x7f;
      R4 = MIN(R4, R12);
      DM(-35, I5) = R4;
      R12 = R12 - R12;                  // 0
      F4 = FLOAT R4 BY R12;
      DM(-3, I5) = R4;
      R10 = DM(-56, I5);
      R12 = 0x25c5aa;
      R0 = R12 + R10;
      I12 = 0x81b314;                        // return address - 1: wr_uorg_ret_36. - 1
      JUMP 0x81c987;                         // -> wr_uorg_sub_half.
.GLOBAL wr_uorg_ret_36.;
wr_uorg_ret_36.:
      R4 = PASS R0;
      R4 = LSHIFT R4 BY -8;
      R12 = 0x7f;
      R4 = MIN(R4, R12);
      DM(-34, I5) = R4;
      R12 = R12 - R12;                  // 0
      F4 = FLOAT R4 BY R12;
      DM(-2, I5) = R4;
      R10 = DM(-56, I5);
      R12 = 0x25c5ac;
      R0 = R12 + R10;
      I12 = 0x81b330;                        // return address - 1: wr_uorg_ret_37. - 1
      JUMP 0x81c987;                         // -> wr_uorg_sub_half.
.GLOBAL wr_uorg_ret_37.;
wr_uorg_ret_37.:
      R4 = PASS R0;
      R4 = LSHIFT R4 BY -8;
      R12 = 0x7f;
      R4 = MIN(R4, R12);
      DM(-33, I5) = R4;
      R12 = R12 - R12;                  // 0
      F4 = FLOAT R4 BY R12;
      DM(-1, I5) = R4;
      R10 = DM(-56, I5);
      R12 = 0x25c598;
      R0 = R12 + R10;
      I12 = 0x81b34c;                        // return address - 1: wr_uorg_ret_38. - 1
      JUMP 0x81c987;                         // -> wr_uorg_sub_half.
.GLOBAL wr_uorg_ret_38.;
wr_uorg_ret_38.:
      R4 = PASS R0;
      R4 = LSHIFT R4 BY -8;
      R12 = 0x7f;
      R4 = MIN(R4, R12);
      DM(-32, I5) = R4;
      R12 = R12 - R12;                  // 0
      F4 = FLOAT R4 BY R12;
      DM(0, I5) = R4;
      R10 = DM(-56, I5);
      R12 = 0x25c59a;
      R0 = R12 + R10;
      I12 = 0x81b368;                        // return address - 1: wr_uorg_ret_39. - 1
      JUMP 0x81c987;                         // -> wr_uorg_sub_half.
.GLOBAL wr_uorg_ret_39.;
wr_uorg_ret_39.:
      R4 = PASS R0;
      R4 = LSHIFT R4 BY -8;
      R12 = 0x7f;
      R4 = MIN(R4, R12);
      DM(-31, I5) = R4;
      R12 = R12 - R12;                  // 0
      F4 = FLOAT R4 BY R12;
      DM(1, I5) = R4;
      R10 = DM(-56, I5);
      R12 = 0x25c59c;
      R0 = R12 + R10;
      I12 = 0x81b384;                        // return address - 1: wr_uorg_ret_40. - 1
      JUMP 0x81c987;                         // -> wr_uorg_sub_half.
.GLOBAL wr_uorg_ret_40.;
wr_uorg_ret_40.:
      R4 = PASS R0;
      R4 = LSHIFT R4 BY -8;
      R12 = 0x7f;
      R4 = MIN(R4, R12);
      DM(-30, I5) = R4;
      R12 = R12 - R12;                  // 0
      F4 = FLOAT R4 BY R12;
      DM(2, I5) = R4;
      R10 = DM(-56, I5);
      R12 = 0x25c59e;
      R0 = R12 + R10;
      I12 = 0x81b3a0;                        // return address - 1: wr_uorg_ret_41. - 1
      JUMP 0x81c987;                         // -> wr_uorg_sub_half.
.GLOBAL wr_uorg_ret_41.;
wr_uorg_ret_41.:
      R4 = PASS R0;
      R4 = LSHIFT R4 BY -8;
      R12 = 0x7f;
      R4 = MIN(R4, R12);
      DM(-29, I5) = R4;
      R12 = R12 - R12;                  // 0
      F4 = FLOAT R4 BY R12;
      DM(3, I5) = R4;
      R10 = DM(-56, I5);
      R12 = 0x25c574;
      R0 = R12 + R10;
      I12 = 0x81b3bc;                        // return address - 1: wr_uorg_ret_42. - 1
      JUMP 0x81c987;                         // -> wr_uorg_sub_half.
.GLOBAL wr_uorg_ret_42.;
wr_uorg_ret_42.:
      R4 = PASS R0;
      R4 = LSHIFT R4 BY -8;
      R12 = 0x78;
      R4 = MIN(R4, R12);
      R12 = R12 - R12;                  // 0
      F4 = FLOAT R4 BY R12;
      R6 = 0x3f877777;                  // 1.0583332777023315
      F4 = F4 * F6;
      R6 = 0x3f008312;                  // 0.5019999742507935
      F4 = F4 + F6;
      R4 = TRUNC F4;
      DM(-28, I5) = R4;
      F4 = FLOAT R4 BY R12;
      DM(4, I5) = R4;
      R10 = DM(-56, I5);
      R12 = 0x25c594;
      R0 = R12 + R10;
      I12 = 0x81b3e4;                        // return address - 1: wr_uorg_ret_43. - 1
      JUMP 0x81c987;                         // -> wr_uorg_sub_half.
.GLOBAL wr_uorg_ret_43.;
wr_uorg_ret_43.:
      R4 = PASS R0;
      R4 = LSHIFT R4 BY -8;
      R12 = 0x7f;
      R4 = MIN(R4, R12);
      DM(-27, I5) = R4;
      R12 = R12 - R12;                  // 0
      F4 = FLOAT R4 BY R12;
      DM(5, I5) = R4;
      R10 = DM(-56, I5);
      R12 = 0x25c5a0;
      R0 = R12 + R10;
      I12 = 0x81b400;                        // return address - 1: wr_uorg_ret_44. - 1
      JUMP 0x81c987;                         // -> wr_uorg_sub_half.
.GLOBAL wr_uorg_ret_44.;
wr_uorg_ret_44.:
      R4 = PASS R0;
      R4 = LSHIFT R4 BY -8;
      R12 = 0x7f;
      R4 = MIN(R4, R12);
      DM(-26, I5) = R4;
      R12 = R12 - R12;                  // 0
      F4 = FLOAT R4 BY R12;
      DM(6, I5) = R4;
      R10 = DM(-56, I5);
      R12 = 0x25c5a2;
      R0 = R12 + R10;
      I12 = 0x81b41c;                        // return address - 1: wr_uorg_ret_45. - 1
      JUMP 0x81c987;                         // -> wr_uorg_sub_half.
.GLOBAL wr_uorg_ret_45.;
wr_uorg_ret_45.:
      R4 = PASS R0;
      R4 = LSHIFT R4 BY -8;
      R12 = 0x7f;
      R4 = MIN(R4, R12);
      DM(-25, I5) = R4;
      R12 = R12 - R12;                  // 0
      F4 = FLOAT R4 BY R12;
      DM(7, I5) = R4;
      R10 = DM(-56, I5);
      R12 = 0x25c5a4;
      R0 = R12 + R10;
      I12 = 0x81b438;                        // return address - 1: wr_uorg_ret_46. - 1
      JUMP 0x81c987;                         // -> wr_uorg_sub_half.
.GLOBAL wr_uorg_ret_46.;
wr_uorg_ret_46.:
      R4 = PASS R0;
      R4 = LSHIFT R4 BY -8;
      R12 = 0x7f;
      R4 = MIN(R4, R12);
      DM(-24, I5) = R4;
      R12 = R12 - R12;                  // 0
      F4 = FLOAT R4 BY R12;
      DM(8, I5) = R4;
      R10 = DM(-56, I5);
      R12 = 0x25c5a6;
      R0 = R12 + R10;
      I12 = 0x81b454;                        // return address - 1: wr_uorg_ret_47. - 1
      JUMP 0x81c987;                         // -> wr_uorg_sub_half.
.GLOBAL wr_uorg_ret_47.;
wr_uorg_ret_47.:
      R4 = PASS R0;
      R4 = LSHIFT R4 BY -8;
      R12 = 0x7f;
      R4 = MIN(R4, R12);
      DM(-23, I5) = R4;
      R12 = R12 - R12;                  // 0
      F4 = FLOAT R4 BY R12;
      DM(9, I5) = R4;
      R10 = DM(-56, I5);
      R12 = 0x25c596;
      R0 = R12 + R10;
      I12 = 0x81b470;                        // return address - 1: wr_uorg_ret_48. - 1
      JUMP 0x81c987;                         // -> wr_uorg_sub_half.
.GLOBAL wr_uorg_ret_48.;
wr_uorg_ret_48.:
      R4 = PASS R0;
      R4 = LSHIFT R4 BY -8;
      R12 = 0x7f;
      R4 = MIN(R4, R12);
      DM(-22, I5) = R4;
      R12 = R12 - R12;                  // 0
      F4 = FLOAT R4 BY R12;
      DM(10, I5) = R4;
      R10 = DM(-56, I5);
      R12 = 0x25c56e;
      R0 = R12 + R10;
      I12 = 0x81b48c;                        // return address - 1: wr_uorg_ret_49. - 1
      JUMP 0x81c987;                         // -> wr_uorg_sub_half.
.GLOBAL wr_uorg_ret_49.;
wr_uorg_ret_49.:
      R4 = PASS R0;
      R4 = LSHIFT R4 BY -8;
      R12 = 0x64;
      R4 = MIN(R4, R12);
      R12 = R12 - R12;                  // 0
      F4 = FLOAT R4 BY R12;
      R6 = 0x3fa28f5c;                  // 1.2699999809265137
      F4 = F4 * F6;
      R6 = 0x3f008312;                  // 0.5019999742507935
      F4 = F4 + F6;
      R4 = TRUNC F4;
      DM(-21, I5) = R4;
      F4 = FLOAT R4 BY R12;
      DM(11, I5) = R4;
      R10 = DM(-56, I5);
      R12 = 0x25c57a;
      R0 = R12 + R10;
      I12 = 0x81b4b4;                        // return address - 1: wr_uorg_ret_50. - 1
      JUMP 0x81c987;                         // -> wr_uorg_sub_half.
.GLOBAL wr_uorg_ret_50.;
wr_uorg_ret_50.:
      R4 = PASS R0;
      R4 = LSHIFT R4 BY -8;
      R12 = 0x64;
      R4 = MIN(R4, R12);
      R12 = R12 - R12;                  // 0
      F4 = FLOAT R4 BY R12;
      R6 = 0x3fa28f5c;                  // 1.2699999809265137
      F4 = F4 * F6;
      R6 = 0x3f008312;                  // 0.5019999742507935
      F4 = F4 + F6;
      R4 = TRUNC F4;
      DM(-20, I5) = R4;
      F4 = FLOAT R4 BY R12;
      DM(12, I5) = R4;
      R10 = DM(-56, I5);
      R12 = 0x25c578;
      R0 = R12 + R10;
      I12 = 0x81b4dc;                        // return address - 1: wr_uorg_ret_51. - 1
      JUMP 0x81c987;                         // -> wr_uorg_sub_half.
.GLOBAL wr_uorg_ret_51.;
wr_uorg_ret_51.:
      R4 = PASS R0;
      R4 = LSHIFT R4 BY -8;
      R12 = 0x64;
      R4 = MIN(R4, R12);
      R12 = R12 - R12;                  // 0
      F4 = FLOAT R4 BY R12;
      R6 = 0x3fa28f5c;                  // 1.2699999809265137
      F4 = F4 * F6;
      R6 = 0x3f008312;                  // 0.5019999742507935
      F4 = F4 + F6;
      R4 = TRUNC F4;
      DM(-19, I5) = R4;
      F4 = FLOAT R4 BY R12;
      DM(13, I5) = R4;
      R10 = DM(-56, I5);
      R12 = 0x25c56c;
      R0 = R12 + R10;
      I12 = 0x81b504;                        // return address - 1: wr_uorg_ret_52. - 1
      JUMP 0x81c987;                         // -> wr_uorg_sub_half.
.GLOBAL wr_uorg_ret_52.;
wr_uorg_ret_52.:
      R4 = PASS R0;
      R4 = LSHIFT R4 BY -8;
      R12 = 0x64;
      R4 = MIN(R4, R12);
      R12 = R12 - R12;                  // 0
      F4 = FLOAT R4 BY R12;
      R6 = 0x3fa28f5c;                  // 1.2699999809265137
      F4 = F4 * F6;
      R6 = 0x3f008312;                  // 0.5019999742507935
      F4 = F4 + F6;
      R4 = TRUNC F4;
      DM(-18, I5) = R4;
      F4 = FLOAT R4 BY R12;
      DM(14, I5) = R4;
      R10 = DM(-56, I5);
      R12 = 0x25c5b0;
      R0 = R12 + R10;
      I12 = 0x81b52c;                        // return address - 1: wr_uorg_ret_53. - 1
      JUMP 0x81c987;                         // -> wr_uorg_sub_half.
.GLOBAL wr_uorg_ret_53.;
wr_uorg_ret_53.:
      R4 = PASS R0;
      R4 = LSHIFT R4 BY -8;
      R12 = 0x7f;
      R4 = MIN(R4, R12);
      DM(-17, I5) = R4;
      R12 = R12 - R12;                  // 0
      F4 = FLOAT R4 BY R12;
      DM(15, I5) = R4;
      R10 = DM(-56, I5);
      R12 = 0x25c5b2;
      R0 = R12 + R10;
      I12 = 0x81b548;                        // return address - 1: wr_uorg_ret_54. - 1
      JUMP 0x81c987;                         // -> wr_uorg_sub_half.
.GLOBAL wr_uorg_ret_54.;
wr_uorg_ret_54.:
      R4 = PASS R0;
      R4 = LSHIFT R4 BY -8;
      R12 = 0x7f;
      R4 = MIN(R4, R12);
      DM(-16, I5) = R4;
      R12 = R12 - R12;                  // 0
      F4 = FLOAT R4 BY R12;
      DM(16, I5) = R4;
      R10 = DM(-56, I5);
      R12 = 0x25c5b4;
      R0 = R12 + R10;
      I12 = 0x81b564;                        // return address - 1: wr_uorg_ret_55. - 1
      JUMP 0x81c987;                         // -> wr_uorg_sub_half.
.GLOBAL wr_uorg_ret_55.;
wr_uorg_ret_55.:
      R4 = PASS R0;
      R4 = LSHIFT R4 BY -8;
      R12 = 0x7f;
      R4 = MIN(R4, R12);
      DM(-15, I5) = R4;
      R12 = R12 - R12;                  // 0
      F4 = FLOAT R4 BY R12;
      DM(17, I5) = R4;
      R0 = 0x1;
      DM(100, I5) = R0;
      R4 = DM(-30, I5);
      R12 = 0x40;
      COMP(R4, R12);
      IF EQ JUMP 0x81b585;                   // -> wr_uorg_else_56.
      R0 = R0 - R0;                     // 0
      DM(100, I5) = R0;
.GLOBAL wr_uorg_else_56.;
wr_uorg_else_56.:
      R4 = DM(-29, I5);
      R12 = 0x40;
      COMP(R4, R12);
      IF EQ JUMP 0x81b591;                   // -> wr_uorg_else_57.
      R0 = R0 - R0;                     // 0
      DM(100, I5) = R0;
.GLOBAL wr_uorg_else_57.;
wr_uorg_else_57.:
      R4 = DM(-28, I5);
      R12 = R12 - R12;                  // 0
      COMP(R4, R12);
      IF EQ JUMP 0x81b59c;                   // -> wr_uorg_else_58.
      R0 = R0 - R0;                     // 0
      DM(100, I5) = R0;
.GLOBAL wr_uorg_else_58.;
wr_uorg_else_58.:
      R4 = DM(-27, I5);
      R12 = 0x40;
      COMP(R4, R12);
      IF EQ JUMP 0x81b5a8;                   // -> wr_uorg_else_59.
      R0 = R0 - R0;                     // 0
      DM(100, I5) = R0;
.GLOBAL wr_uorg_else_59.;
wr_uorg_else_59.:
      R4 = DM(-26, I5);
      R12 = 0x40;
      COMP(R4, R12);
      IF EQ JUMP 0x81b5b4;                   // -> wr_uorg_else_60.
      R0 = R0 - R0;                     // 0
      DM(100, I5) = R0;
.GLOBAL wr_uorg_else_60.;
wr_uorg_else_60.:
      R4 = DM(-25, I5);
      R12 = 0x40;
      COMP(R4, R12);
      IF EQ JUMP 0x81b5c0;                   // -> wr_uorg_else_61.
      R0 = R0 - R0;                     // 0
      DM(100, I5) = R0;
.GLOBAL wr_uorg_else_61.;
wr_uorg_else_61.:
      R4 = DM(-24, I5);
      R12 = 0x40;
      COMP(R4, R12);
      IF EQ JUMP 0x81b5cc;                   // -> wr_uorg_else_62.
      R0 = R0 - R0;                     // 0
      DM(100, I5) = R0;
.GLOBAL wr_uorg_else_62.;
wr_uorg_else_62.:
      R4 = DM(-23, I5);
      R12 = 0x40;
      COMP(R4, R12);
      IF EQ JUMP 0x81b5d8;                   // -> wr_uorg_else_63.
      R0 = R0 - R0;                     // 0
      DM(100, I5) = R0;
.GLOBAL wr_uorg_else_63.;
wr_uorg_else_63.:
      R4 = DM(-22, I5);
      R12 = 0x40;
      COMP(R4, R12);
      IF EQ JUMP 0x81b5e4;                   // -> wr_uorg_else_64.
      R0 = R0 - R0;                     // 0
      DM(100, I5) = R0;
.GLOBAL wr_uorg_else_64.;
wr_uorg_else_64.:
      R4 = DM(-21, I5);
      R12 = 0x40;
      COMP(R4, R12);
      IF EQ JUMP 0x81b5f0;                   // -> wr_uorg_else_65.
      R0 = R0 - R0;                     // 0
      DM(100, I5) = R0;
.GLOBAL wr_uorg_else_65.;
wr_uorg_else_65.:
      R4 = DM(-20, I5);
      R12 = 0x40;
      COMP(R4, R12);
      IF EQ JUMP 0x81b5fc;                   // -> wr_uorg_else_66.
      R0 = R0 - R0;                     // 0
      DM(100, I5) = R0;
.GLOBAL wr_uorg_else_66.;
wr_uorg_else_66.:
      R4 = DM(-19, I5);
      R12 = 0x40;
      COMP(R4, R12);
      IF EQ JUMP 0x81b608;                   // -> wr_uorg_else_67.
      R0 = R0 - R0;                     // 0
      DM(100, I5) = R0;
.GLOBAL wr_uorg_else_67.;
wr_uorg_else_67.:
      R4 = DM(-18, I5);
      R12 = 0x40;
      COMP(R4, R12);
      IF EQ JUMP 0x81b614;                   // -> wr_uorg_else_68.
      R0 = R0 - R0;                     // 0
      DM(100, I5) = R0;
.GLOBAL wr_uorg_else_68.;
wr_uorg_else_68.:
      R4 = DM(-17, I5);
      R12 = R12 - R12;                  // 0
      COMP(R4, R12);
      IF EQ JUMP 0x81b61f;                   // -> wr_uorg_else_69.
      R0 = R0 - R0;                     // 0
      DM(100, I5) = R0;
.GLOBAL wr_uorg_else_69.;
wr_uorg_else_69.:
      R4 = DM(-16, I5);
      R12 = R12 - R12;                  // 0
      COMP(R4, R12);
      IF EQ JUMP 0x81b62a;                   // -> wr_uorg_else_70.
      R0 = R0 - R0;                     // 0
      DM(100, I5) = R0;
.GLOBAL wr_uorg_else_70.;
wr_uorg_else_70.:
      R4 = DM(-15, I5);
      R12 = R12 - R12;                  // 0
      COMP(R4, R12);
      IF EQ JUMP 0x81b635;                   // -> wr_uorg_else_71.
      R0 = R0 - R0;                     // 0
      DM(100, I5) = R0;
.GLOBAL wr_uorg_else_71.;
wr_uorg_else_71.:
      R0 = DM(100, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81b65d;                   // -> wr_uorg_else_72.
      R4 = R4 - R4;                     // 0.0
      DM(2, I5) = R4;
      DM(3, I5) = R4;
      DM(4, I5) = R4;
      DM(5, I5) = R4;
      DM(6, I5) = R4;
      DM(7, I5) = R4;
      DM(8, I5) = R4;
      DM(9, I5) = R4;
      DM(10, I5) = R4;
      DM(11, I5) = R4;
      DM(12, I5) = R4;
      DM(13, I5) = R4;
      DM(14, I5) = R4;
      DM(15, I5) = R4;
      DM(16, I5) = R4;
      DM(17, I5) = R4;
.GLOBAL wr_uorg_else_72.;
wr_uorg_else_72.:
.GLOBAL wr_uorg_else_23.;
wr_uorg_else_23.:
      R0 = DM(2, I2);
      R1 = DM(0, I2);
      R0 = R0 AND R1;
      IF EQ JUMP 0x81b677;                   // -> wr_uorg_else_73.
      R0 = R0 - R0;                     // 0
      DM(2, I2) = R0;
      DM(0, I2) = R0;
      R0 = 0x1;
      DM(55, I5) = R0;
      I12 = 0x81b673;                        // return address - 1: wr_uorg_rret_74. - 1
      JUMP 0x81b9a0;                         // -> wr_uorg_rt_o_render.
.GLOBAL wr_uorg_rret_74.;
wr_uorg_rret_74.:
      JUMP 0x81b94d;                         // -> wr_uorg_fi_75.
.GLOBAL wr_uorg_else_73.;
wr_uorg_else_73.:
      R0 = DM(1, I2);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP 0x81b922;                   // -> wr_uorg_else_76.
      R0 = R0 - R0;                     // 0
      DM(1, I2) = R0;
      R0 = DM(3, I2);
      R12 = LSHIFT R0 BY -23;
      R13 = 0xff;
      R12 = R12 AND R13;
      COMP(R12, R13);
      IF NE JUMP 0x81b68f;                   // -> wr_uorg_else_77.
      R0 = R0 - R0;                     // 0.0
.GLOBAL wr_uorg_else_77.;
wr_uorg_else_77.:
      DM(41, I5) = R0;
      R1 = 0x428a0000;                  // 69.0
      F0 = F0 - F1;
      R1 = 0x3daaaaab;                  // 0.0833333358168602
      F0 = F0 * F1;
      I12 = 0x81b69e;                        // return address - 1: wr_uorg_ret_78. - 1
      JUMP 0x81c99f;                         // -> wr_uorg_sub_o_exp2.
.GLOBAL wr_uorg_ret_78.;
wr_uorg_ret_78.:
      R1 = 0x43dc0000;                  // 440.0
      F0 = F1 * F0;
      DM(4, I2) = R0;
      R0 = DM(5, I2);
      R1 = 0x4f524721;
      COMP(R0, R1);
      IF EQ JUMP 0x81b72e;                   // -> wr_uorg_else_79.
      R0 = R0 - R0;                     // 0
      DM(6, I2) = R0;
      DM(7, I2) = R0;
      DM(8, I2) = R0;
      DM(9, I2) = R0;
      DM(10, I2) = R0;
      DM(11, I2) = R0;
      DM(12, I2) = R0;
      DM(13, I2) = R0;
      DM(14, I2) = R0;
      DM(41, I2) = R0;
      DM(42, I2) = R0;
      DM(43, I2) = R0;
      DM(44, I2) = R0;
      DM(45, I2) = R0;
      DM(46, I2) = R0;
      DM(47, I2) = R0;
      DM(48, I2) = R0;
      DM(49, I2) = R0;
      DM(50, I2) = R0;
      DM(51, I2) = R0;
      DM(52, I2) = R0;
      DM(53, I2) = R0;
      DM(54, I2) = R0;
      DM(55, I2) = R0;
      DM(56, I2) = R0;
      DM(57, I2) = R0;
      DM(58, I2) = R0;
      DM(59, I2) = R0;
      DM(60, I2) = R0;
      DM(61, I2) = R0;
      DM(62, I2) = R0;
      DM(63, I2) = R0;
      R0 = 0x3f800000;                  // 1.0
      DM(40, I2) = R0;
      DM(64, I2) = R0;
      R0 = R0 - R0;                     // 0
      DM(15, I2) = R0;
      DM(16, I2) = R0;
      DM(17, I2) = R0;
      DM(18, I2) = R0;
      DM(19, I2) = R0;
      DM(20, I2) = R0;
      DM(21, I2) = R0;
      DM(22, I2) = R0;
      DM(23, I2) = R0;
      DM(24, I2) = R0;
      DM(25, I2) = R0;
      DM(26, I2) = R0;
      DM(27, I2) = R0;
      DM(28, I2) = R0;
      DM(29, I2) = R0;
      DM(30, I2) = R0;
      DM(31, I2) = R0;
      DM(32, I2) = R0;
      DM(33, I2) = R0;
      DM(34, I2) = R0;
      DM(35, I2) = R0;
      DM(36, I2) = R0;
      DM(37, I2) = R0;
      DM(38, I2) = R0;
      R0 = 0x4f524721;
      DM(5, I2) = R0;
.GLOBAL wr_uorg_else_79.;
wr_uorg_else_79.:
      R0 = DM(-4, I5);
      R1 = 0x39907d23;                  // 0.00027559054433368146
      F0 = F0 * F1;
      DM(49, I5) = R0;
      R0 = DM(-2, I5);
      R1 = 0x3d010204;                  // 0.031496062874794006
      F0 = F0 * F1;
      DM(50, I5) = R0;
      R0 = DM(6, I2);
      R0 = PASS R0;
      IF NE JUMP 0x81b751;                   // -> wr_uorg_else_80.
      R9 = DM(0x26fc04);
      R12 = 0x2545f491;
      R0 = R12 + R9;
      R12 = 0x1;
      R0 = R0 OR R12;
      DM(6, I2) = R0;
.GLOBAL wr_uorg_else_80.;
wr_uorg_else_80.:
      R0 = R0 - R0;                     // 0.0
      DM(7, I2) = R0;
      R0 = 0x3f800000;                  // 1.0
      DM(8, I2) = R0;
      I12 = 0x81b75e;                        // return address - 1: wr_uorg_ret_81. - 1
      JUMP 0x81c9ef;                         // -> wr_uorg_sub_obi.
.GLOBAL wr_uorg_ret_81.;
wr_uorg_ret_81.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      R1 = DM(49, I5);
      F0 = F1 * F0;
      DM(23, I2) = R0;
      I12 = 0x81b76f;                        // return address - 1: wr_uorg_ret_82. - 1
      JUMP 0x81c9ef;                         // -> wr_uorg_sub_obi.
.GLOBAL wr_uorg_ret_82.;
wr_uorg_ret_82.:
      R1 = DM(50, I5);
      R2 = 0x3f000000;                  // 0.5
      F1 = F1 * F2;
      F0 = F1 * F0;
      DM(31, I2) = R0;
      I12 = 0x81b77f;                        // return address - 1: wr_uorg_ret_83. - 1
      JUMP 0x81c9ef;                         // -> wr_uorg_sub_obi.
.GLOBAL wr_uorg_ret_83.;
wr_uorg_ret_83.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      DM(15, I2) = R0;
      I12 = 0x81b78c;                        // return address - 1: wr_uorg_ret_84. - 1
      JUMP 0x81c9ef;                         // -> wr_uorg_sub_obi.
.GLOBAL wr_uorg_ret_84.;
wr_uorg_ret_84.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      R1 = DM(49, I5);
      F0 = F1 * F0;
      DM(24, I2) = R0;
      I12 = 0x81b79d;                        // return address - 1: wr_uorg_ret_85. - 1
      JUMP 0x81c9ef;                         // -> wr_uorg_sub_obi.
.GLOBAL wr_uorg_ret_85.;
wr_uorg_ret_85.:
      R1 = DM(50, I5);
      R2 = 0x3f000000;                  // 0.5
      F1 = F1 * F2;
      F0 = F1 * F0;
      DM(32, I2) = R0;
      I12 = 0x81b7ad;                        // return address - 1: wr_uorg_ret_86. - 1
      JUMP 0x81c9ef;                         // -> wr_uorg_sub_obi.
.GLOBAL wr_uorg_ret_86.;
wr_uorg_ret_86.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      DM(16, I2) = R0;
      I12 = 0x81b7ba;                        // return address - 1: wr_uorg_ret_87. - 1
      JUMP 0x81c9ef;                         // -> wr_uorg_sub_obi.
.GLOBAL wr_uorg_ret_87.;
wr_uorg_ret_87.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      R1 = DM(49, I5);
      F0 = F1 * F0;
      DM(25, I2) = R0;
      I12 = 0x81b7cb;                        // return address - 1: wr_uorg_ret_88. - 1
      JUMP 0x81c9ef;                         // -> wr_uorg_sub_obi.
.GLOBAL wr_uorg_ret_88.;
wr_uorg_ret_88.:
      R1 = DM(50, I5);
      R2 = 0x3f000000;                  // 0.5
      F1 = F1 * F2;
      F0 = F1 * F0;
      DM(33, I2) = R0;
      I12 = 0x81b7db;                        // return address - 1: wr_uorg_ret_89. - 1
      JUMP 0x81c9ef;                         // -> wr_uorg_sub_obi.
.GLOBAL wr_uorg_ret_89.;
wr_uorg_ret_89.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      DM(17, I2) = R0;
      I12 = 0x81b7e8;                        // return address - 1: wr_uorg_ret_90. - 1
      JUMP 0x81c9ef;                         // -> wr_uorg_sub_obi.
.GLOBAL wr_uorg_ret_90.;
wr_uorg_ret_90.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      R1 = DM(49, I5);
      F0 = F1 * F0;
      DM(26, I2) = R0;
      I12 = 0x81b7f9;                        // return address - 1: wr_uorg_ret_91. - 1
      JUMP 0x81c9ef;                         // -> wr_uorg_sub_obi.
.GLOBAL wr_uorg_ret_91.;
wr_uorg_ret_91.:
      R1 = DM(50, I5);
      R2 = 0x3f000000;                  // 0.5
      F1 = F1 * F2;
      F0 = F1 * F0;
      DM(34, I2) = R0;
      I12 = 0x81b809;                        // return address - 1: wr_uorg_ret_92. - 1
      JUMP 0x81c9ef;                         // -> wr_uorg_sub_obi.
.GLOBAL wr_uorg_ret_92.;
wr_uorg_ret_92.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      DM(18, I2) = R0;
      I12 = 0x81b816;                        // return address - 1: wr_uorg_ret_93. - 1
      JUMP 0x81c9ef;                         // -> wr_uorg_sub_obi.
.GLOBAL wr_uorg_ret_93.;
wr_uorg_ret_93.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      R1 = DM(49, I5);
      F0 = F1 * F0;
      DM(27, I2) = R0;
      I12 = 0x81b827;                        // return address - 1: wr_uorg_ret_94. - 1
      JUMP 0x81c9ef;                         // -> wr_uorg_sub_obi.
.GLOBAL wr_uorg_ret_94.;
wr_uorg_ret_94.:
      R1 = DM(50, I5);
      R2 = 0x3f000000;                  // 0.5
      F1 = F1 * F2;
      F0 = F1 * F0;
      DM(35, I2) = R0;
      I12 = 0x81b837;                        // return address - 1: wr_uorg_ret_95. - 1
      JUMP 0x81c9ef;                         // -> wr_uorg_sub_obi.
.GLOBAL wr_uorg_ret_95.;
wr_uorg_ret_95.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      DM(19, I2) = R0;
      I12 = 0x81b844;                        // return address - 1: wr_uorg_ret_96. - 1
      JUMP 0x81c9ef;                         // -> wr_uorg_sub_obi.
.GLOBAL wr_uorg_ret_96.;
wr_uorg_ret_96.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      R1 = DM(49, I5);
      F0 = F1 * F0;
      DM(28, I2) = R0;
      I12 = 0x81b855;                        // return address - 1: wr_uorg_ret_97. - 1
      JUMP 0x81c9ef;                         // -> wr_uorg_sub_obi.
.GLOBAL wr_uorg_ret_97.;
wr_uorg_ret_97.:
      R1 = DM(50, I5);
      R2 = 0x3f000000;                  // 0.5
      F1 = F1 * F2;
      F0 = F1 * F0;
      DM(36, I2) = R0;
      I12 = 0x81b865;                        // return address - 1: wr_uorg_ret_98. - 1
      JUMP 0x81c9ef;                         // -> wr_uorg_sub_obi.
.GLOBAL wr_uorg_ret_98.;
wr_uorg_ret_98.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      DM(20, I2) = R0;
      I12 = 0x81b872;                        // return address - 1: wr_uorg_ret_99. - 1
      JUMP 0x81c9ef;                         // -> wr_uorg_sub_obi.
.GLOBAL wr_uorg_ret_99.;
wr_uorg_ret_99.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      R1 = DM(49, I5);
      F0 = F1 * F0;
      DM(29, I2) = R0;
      I12 = 0x81b883;                        // return address - 1: wr_uorg_ret_100. - 1
      JUMP 0x81c9ef;                         // -> wr_uorg_sub_obi.
.GLOBAL wr_uorg_ret_100.;
wr_uorg_ret_100.:
      R1 = DM(50, I5);
      R2 = 0x3f000000;                  // 0.5
      F1 = F1 * F2;
      F0 = F1 * F0;
      DM(37, I2) = R0;
      I12 = 0x81b893;                        // return address - 1: wr_uorg_ret_101. - 1
      JUMP 0x81c9ef;                         // -> wr_uorg_sub_obi.
.GLOBAL wr_uorg_ret_101.;
wr_uorg_ret_101.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      DM(21, I2) = R0;
      I12 = 0x81b8a0;                        // return address - 1: wr_uorg_ret_102. - 1
      JUMP 0x81c9ef;                         // -> wr_uorg_sub_obi.
.GLOBAL wr_uorg_ret_102.;
wr_uorg_ret_102.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      R1 = DM(49, I5);
      F0 = F1 * F0;
      DM(30, I2) = R0;
      I12 = 0x81b8b1;                        // return address - 1: wr_uorg_ret_103. - 1
      JUMP 0x81c9ef;                         // -> wr_uorg_sub_obi.
.GLOBAL wr_uorg_ret_103.;
wr_uorg_ret_103.:
      R1 = DM(50, I5);
      R2 = 0x3f000000;                  // 0.5
      F1 = F1 * F2;
      F0 = F1 * F0;
      DM(38, I2) = R0;
      I12 = 0x81b8c1;                        // return address - 1: wr_uorg_ret_104. - 1
      JUMP 0x81c9ef;                         // -> wr_uorg_sub_obi.
.GLOBAL wr_uorg_ret_104.;
wr_uorg_ret_104.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      DM(22, I2) = R0;
      R0 = DM(50, I2);
      R0 = PASS R0;
      IF NE JUMP 0x81b8dc;                   // -> wr_uorg_else_105.
      R9 = DM(0x26fc04);
      R12 = 0x61b4e803;
      R0 = R12 + R9;
      R12 = 0x1;
      R0 = R0 OR R12;
      DM(50, I2) = R0;
.GLOBAL wr_uorg_else_105.;
wr_uorg_else_105.:
      R0 = DM(53, I2);
      R0 = PASS R0;
      IF NE JUMP 0x81b8ef;                   // -> wr_uorg_else_106.
      R9 = DM(0x26fc04);
      R12 = -0x5b6f8f5a;
      R0 = R12 + R9;
      R12 = 0x1;
      R0 = R0 OR R12;
      DM(53, I2) = R0;
.GLOBAL wr_uorg_else_106.;
wr_uorg_else_106.:
      R0 = R0 - R0;                     // 0.0
      DM(57, I2) = R0;
      R0 = 0x3f800000;                  // 1.0
      DM(41, I2) = R0;
      DM(43, I2) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(42, I2) = R0;
      DM(44, I2) = R0;
      DM(51, I2) = R0;
      DM(52, I2) = R0;
      R0 = DM(1, I5);
      R1 = 0x3de1c387;                  // 0.11023622006177902
      F0 = F0 * F1;
      R1 = 0x3c23d70a;                  // 0.009999999776482582
      COMP(F0, F1);
      IF LE JUMP 0x81b917;                   // -> wr_uorg_else_107.
      R0 = 0x3f800000;                  // 1.0
      DM(48, I2) = R0;
      JUMP 0x81b91a;                         // -> wr_uorg_fi_108.
.GLOBAL wr_uorg_else_107.;
wr_uorg_else_107.:
      R0 = R0 - R0;                     // 0.0
      DM(48, I2) = R0;
.GLOBAL wr_uorg_fi_108.;
wr_uorg_fi_108.:
      R0 = DM(39, I2);
      DM(40, I2) = R0;
      R0 = 0x1;
      DM(0, I2) = R0;
.GLOBAL wr_uorg_else_76.;
wr_uorg_else_76.:
      R0 = R0 - R0;                     // 0
      DM(55, I5) = R0;
      R0 = DM(0, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x81b934;                   // -> wr_uorg_else_109.
      I12 = 0x81b930;                        // return address - 1: wr_uorg_rret_110. - 1
      JUMP 0x81b9a0;                         // -> wr_uorg_rt_o_render.
.GLOBAL wr_uorg_rret_110.;
wr_uorg_rret_110.:
      JUMP 0x81b94d;                         // -> wr_uorg_fi_111.
.GLOBAL wr_uorg_else_109.;
wr_uorg_else_109.:
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x254a60;
      R12 = R11 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      I4 = R0;                          // the slot's buffer
      R5 = R5 - R5;                     // 0.0
      R10 = 0x20;
.GLOBAL wr_uorg_loop_112.;
wr_uorg_loop_112.:
      DM(I4, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP 0x81b948;                   // -> wr_uorg_loop_112.
.GLOBAL wr_uorg_fi_111.;
wr_uorg_fi_111.:
.GLOBAL wr_uorg_fi_75.;
wr_uorg_fi_75.:
      R9 = DM(0x26fc04);
      R12 = 0x110;
      R12 = R9 * R12 (SSI);
      R11 = -0x70000000;
      R12 = R11 + R12;
      I2 = R12;                         // this slot's ORGAN voice (area 0)
      R0 = DM(0, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x81b999;                   // -> wr_uorg_else_113.
      R0 = DM(67, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x81b999;                   // -> wr_uorg_else_114.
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
.GLOBAL wr_uorg_loop_115.;
wr_uorg_loop_115.:
      R6 = DM(I1, M6);
      F7 = MAX(F7, F6);
      F6 = F13 - F6;
      F7 = MAX(F7, F6);
      R10 = R10 - 1;
      IF NE JUMP 0x81b97d;                   // -> wr_uorg_loop_115.
      R12 = 0x3b800000;                 // 0.00390625
      COMP(F7, F12);
      IF LT JUMP 0x81b999;                   // -> wr_uorg_else_116.
      R0 = DM(67, I2);
      R12 = 0x40000000;
      R0 = R0 OR R12;
      DM(67, I2) = R0;
.GLOBAL wr_uorg_else_116.;
wr_uorg_else_116.:
.GLOBAL wr_uorg_else_114.;
wr_uorg_else_114.:
.GLOBAL wr_uorg_else_113.;
wr_uorg_else_113.:
      R12 = DM(0x26fc08);
      I12 = R12;
      JUMP (M14, I12);                  // back to the RIFT walk
.GLOBAL wr_uorg_rt_o_render.;
wr_uorg_rt_o_render.:
      DM(-64, I5) = I12;                // the return address, in its own word
      R9 = DM(0x26fc04);
      R12 = 0x110;
      R12 = R9 * R12 (SSI);
      R11 = -0x70000000;
      R12 = R11 + R12;
      I2 = R12;                         // this slot's ORGAN voice (area 0)
      I4 = R12;
      R12 = -0x6efffcbc;
      I1 = R12;
      R10 = 0x21;
      R11 = 0x1;
.GLOBAL wr_uorg_loop_117.;
wr_uorg_loop_117.:
      R0 = DM(I4, M6);
      R13 = DM(I4, M6);
      DM(I1, M6) = F0;
      R10 = R10 - R11, DM(I1, M6) = R13;
      IF NE JUMP 0x81b9bb;                   // -> wr_uorg_loop_117.
      R12 = -0x6efffcbc;
      I2 = R12;                         // this slot's ORGAN voice: its copy in L1
      R0 = DM(-5, I5);
      R1 = 0x3cfb90bb;                  // 0.030708661302924156
      F0 = F0 * F1;
      I12 = 0x81b9d4;                        // return address - 1: wr_uorg_ret_118. - 1
      JUMP 0x81c99f;                         // -> wr_uorg_sub_o_exp2.
.GLOBAL wr_uorg_ret_118.;
wr_uorg_ret_118.:
      R1 = 0x3c23d70a;                  // 0.009999999776482582
      F0 = F1 * F0;
      DM(18, I5) = R0;
      R0 = DM(-6, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      DM(19, I5) = R0;
      R0 = DM(-3, I5);
      R1 = 0x39f7b1f3;                  // 0.000472440937301144
      F0 = F0 * F1;
      DM(20, I5) = R0;
      R0 = DM(-2, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      DM(21, I5) = R0;
      R0 = DM(-1, I5);
      F0 = F0 * F1;
      DM(22, I5) = R0;
      R0 = DM(0, I5);
      R1 = 0x3c4e69a0;                  // 0.012598425149917603
      F0 = F0 * F1;
      I12 = 0x81ba04;                        // return address - 1: wr_uorg_ret_119. - 1
      JUMP 0x81c99f;                         // -> wr_uorg_sub_o_exp2.
.GLOBAL wr_uorg_ret_119.;
wr_uorg_ret_119.:
      R1 = 0x40400000;                  // 3.0
      F0 = F1 * F0;
      DM(23, I5) = R0;
      R0 = DM(1, I5);
      R1 = 0x3de1c387;                  // 0.11023622006177902
      F0 = F0 * F1;
      DM(24, I5) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(25, I5) = R0;
      DM(26, I5) = R0;
      DM(-52, I5) = R0;
      I12 = 0x81ba20;                        // return address - 1: wr_uorg_ret_120. - 1
      JUMP 0x81c9ef;                         // -> wr_uorg_sub_obi.
.GLOBAL wr_uorg_ret_120.;
wr_uorg_ret_120.:
      R1 = DM(11, I2);
      F0 = F0 - F1;
      R1 = 0x3a2ec33e;                  // 0.0006666666595265269
      F0 = F0 * F1;
      R1 = 0x40400000;                  // 3.0
      F0 = F0 * F1;
      R1 = DM(11, I2);
      F0 = F1 + F0;
      DM(11, I2) = R0;
      R1 = DM(10, I2);
      F0 = F0 - F1;
      R1 = 0x3a2ec33e;                  // 0.0006666666595265269
      F0 = F0 * F1;
      R1 = 0x3fc00000;                  // 1.5
      F0 = F0 * F1;
      R1 = DM(10, I2);
      F0 = F1 + F0;
      DM(10, I2) = R0;
      R0 = DM(23, I5);
      R1 = 0x3a2ec33e;                  // 0.0006666666595265269
      F0 = F0 * F1;
      R1 = DM(12, I2);
      F0 = F1 + F0;
      DM(12, I2) = R0;
      DM(41, I5) = R0;
      F15 = PASS F0;
      R13 = TRUNC F15;
      R12 = R12 - R12;                  // 0
      F14 = FLOAT R13 BY R12;
      COMP(F15, F14);
      IF GE JUMP 0x81ba63;                   // -> wr_uorg_else_121.
      R12 = 0x3f800000;                 // 1.0
      F14 = F14 - F12;
      R12 = 0x1;
      R13 = R13 - R12;
.GLOBAL wr_uorg_else_121.;
wr_uorg_else_121.:
      F0 = F0 - F14;
      DM(12, I2) = R0;
      I12 = 0x81ba6b;                        // return address - 1: wr_uorg_ret_122. - 1
      JUMP 0x81ca12;                         // -> wr_uorg_sub_o_sint.
.GLOBAL wr_uorg_ret_122.;
wr_uorg_ret_122.:
      R1 = DM(22, I5);
      F0 = F1 * F0;
      DM(27, I5) = R0;
      R0 = DM(10, I2);
      R1 = DM(21, I5);
      F0 = F0 * F1;
      DM(28, I5) = R0;
      R0 = DM(24, I5);
      R1 = 0x3c23d70a;                  // 0.009999999776482582
      COMP(F0, F1);
      IF LE JUMP 0x81baa2;                   // -> wr_uorg_else_123.
      R0 = DM(48, I2);
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF GE JUMP 0x81ba9f;                   // -> wr_uorg_else_124.
      R0 = DM(48, I2);
      R1 = 0x3e000000;                  // 0.125
      F0 = F0 + F1;
      DM(48, I2) = R0;
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF LE JUMP 0x81ba9f;                   // -> wr_uorg_else_125.
      R0 = 0x3f800000;                  // 1.0
      DM(48, I2) = R0;
.GLOBAL wr_uorg_else_125.;
wr_uorg_else_125.:
.GLOBAL wr_uorg_else_124.;
wr_uorg_else_124.:
      JUMP 0x81bab9;                         // -> wr_uorg_fi_126.
.GLOBAL wr_uorg_else_123.;
wr_uorg_else_123.:
      R0 = DM(48, I2);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x81bab9;                   // -> wr_uorg_else_127.
      R0 = DM(48, I2);
      R1 = 0x3e000000;                  // 0.125
      F0 = F0 - F1;
      DM(48, I2) = R0;
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GE JUMP 0x81bab9;                   // -> wr_uorg_else_128.
      R0 = R0 - R0;                     // 0.0
      DM(48, I2) = R0;
.GLOBAL wr_uorg_else_128.;
wr_uorg_else_128.:
.GLOBAL wr_uorg_else_127.;
wr_uorg_else_127.:
.GLOBAL wr_uorg_fi_126.;
wr_uorg_fi_126.:
      R0 = DM(8, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      DM(56, I5) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(57, I5) = R0;
      DM(49, I2) = R0;
      R0 = DM(56, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x81bb42;                   // -> wr_uorg_else_129.
      R0 = DM(9, I5);
      R1 = 0x3ce4fd2d;                  // 0.027952754870057106
      F0 = F0 * F1;
      I12 = 0x81bad8;                        // return address - 1: wr_uorg_ret_130. - 1
      JUMP 0x81c99f;                         // -> wr_uorg_sub_o_exp2.
.GLOBAL wr_uorg_ret_130.;
wr_uorg_ret_130.:
      R1 = 0x3f19999a;                  // 0.6000000238418579
      F0 = F1 * F0;
      DM(58, I5) = R0;
      R0 = DM(46, I2);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GT JUMP 0x81baee;                   // -> wr_uorg_else_131.
      R0 = DM(58, I5);
      DM(46, I2) = R0;
      JUMP 0x81bb01;                         // -> wr_uorg_fi_132.
.GLOBAL wr_uorg_else_131.;
wr_uorg_else_131.:
      R0 = DM(58, I5);
      R1 = DM(46, I2);
      F0 = F0 - F1;
      R1 = 0x3a2ec33e;                  // 0.0006666666595265269
      F0 = F0 * F1;
      R1 = 0x3fb33333;                  // 1.399999976158142
      F0 = F0 * F1;
      R1 = DM(46, I2);
      F0 = F1 + F0;
      DM(46, I2) = R0;
.GLOBAL wr_uorg_fi_132.;
wr_uorg_fi_132.:
      R0 = DM(46, I2);
      R1 = 0x3a2ec33e;                  // 0.0006666666595265269
      F0 = F0 * F1;
      R1 = DM(45, I2);
      F0 = F1 + F0;
      DM(45, I2) = R0;
      DM(41, I5) = R0;
      F15 = PASS F0;
      R13 = TRUNC F15;
      R12 = R12 - R12;                  // 0
      F14 = FLOAT R13 BY R12;
      COMP(F15, F14);
      IF GE JUMP 0x81bb21;                   // -> wr_uorg_else_133.
      R12 = 0x3f800000;                 // 1.0
      F14 = F14 - F12;
      R12 = 0x1;
      R13 = R13 - R12;
.GLOBAL wr_uorg_else_133.;
wr_uorg_else_133.:
      F0 = F0 - F14;
      DM(45, I2) = R0;
      I12 = 0x81bb29;                        // return address - 1: wr_uorg_ret_134. - 1
      JUMP 0x81ca12;                         // -> wr_uorg_sub_o_sint.
.GLOBAL wr_uorg_ret_134.;
wr_uorg_ret_134.:
      DM(49, I2) = R0;
      R0 = DM(45, I2);
      R1 = 0x3e800000;                  // 0.25
      F0 = F0 + F1;
      I12 = 0x81bb37;                        // return address - 1: wr_uorg_ret_135. - 1
      JUMP 0x81ca12;                         // -> wr_uorg_sub_o_sint.
.GLOBAL wr_uorg_ret_135.;
wr_uorg_ret_135.:
      R1 = DM(56, I5);
      R2 = 0x41000000;                  // 8.0
      F1 = F1 * F2;
      F0 = F1 * F0;
      DM(57, I5) = R0;
.GLOBAL wr_uorg_else_129.;
wr_uorg_else_129.:
      R0 = DM(10, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      DM(59, I5) = R0;
      R0 = DM(12, I5);
      F0 = F0 * F1;
      DM(60, I5) = R0;
      R0 = DM(16, I5);
      F0 = F0 * F1;
      DM(61, I5) = R0;
      R0 = DM(17, I5);
      F0 = F0 * F1;
      R1 = DM(40, I2);
      R2 = 0x3f000000;                  // 0.5
      F1 = F1 - F2;
      F0 = F0 * F1;
      R1 = DM(14, I5);
      R2 = 0x3c010204;                  // 0.007874015718698502
      F1 = F1 * F2;
      F0 = F1 + F0;
      DM(58, I5) = R0;
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GE JUMP 0x81bb73;                   // -> wr_uorg_else_136.
      R0 = R0 - R0;                     // 0.0
      DM(58, I5) = R0;
      JUMP 0x81bb81;                         // -> wr_uorg_fi_137.
.GLOBAL wr_uorg_else_136.;
wr_uorg_else_136.:
      R0 = DM(58, I5);
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF LE JUMP 0x81bb81;                   // -> wr_uorg_else_138.
      R0 = 0x3f800000;                  // 1.0
      DM(58, I5) = R0;
.GLOBAL wr_uorg_else_138.;
wr_uorg_else_138.:
.GLOBAL wr_uorg_fi_137.;
wr_uorg_fi_137.:
      R0 = DM(58, I5);
      DM(60, I2) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(59, I2) = R0;
      DM(100, I5) = R0;
      R0 = DM(59, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x81bb97;                   // -> wr_uorg_else_139.
      R0 = 0x1;
      DM(100, I5) = R0;
.GLOBAL wr_uorg_else_139.;
wr_uorg_else_139.:
      R0 = DM(60, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x81bba3;                   // -> wr_uorg_else_140.
      R0 = 0x1;
      DM(100, I5) = R0;
.GLOBAL wr_uorg_else_140.;
wr_uorg_else_140.:
      R0 = DM(61, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x81bbaf;                   // -> wr_uorg_else_141.
      R0 = 0x1;
      DM(100, I5) = R0;
.GLOBAL wr_uorg_else_141.;
wr_uorg_else_141.:
      R0 = DM(100, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81bc33;                   // -> wr_uorg_else_142.
      R0 = DM(11, I5);
      R1 = 0x3d2aef79;                  // 0.04173228517174721
      F0 = F0 * F1;
      I12 = 0x81bbc1;                        // return address - 1: wr_uorg_ret_143. - 1
      JUMP 0x81c99f;                         // -> wr_uorg_sub_o_exp2.
.GLOBAL wr_uorg_ret_143.;
wr_uorg_ret_143.:
      R1 = 0x3fc00000;                  // 1.5
      F0 = F1 * F0;
      DM(62, I5) = R0;
      R1 = 0x40c90fdb;                  // 6.2831854820251465
      F0 = F0 * F1;
      R1 = 0x3a2ec33e;                  // 0.0006666666595265269
      F0 = F0 * F1;
      DM(63, I5) = R0;
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF LE JUMP 0x81bbdf;                   // -> wr_uorg_else_144.
      R0 = 0x3f800000;                  // 1.0
      DM(63, I5) = R0;
.GLOBAL wr_uorg_else_144.;
wr_uorg_else_144.:
      R0 = R0 - R0;                     // 0.0
      I12 = 0x81bbe5;                        // return address - 1: wr_uorg_ret_145. - 1
      JUMP 0x81ca67;                         // -> wr_uorg_sub_ojb.
.GLOBAL wr_uorg_ret_145.;
wr_uorg_ret_145.:
      R1 = DM(54, I2);
      F0 = F0 - F1;
      R1 = DM(63, I5);
      F0 = F0 * F1;
      R1 = DM(54, I2);
      F0 = F1 + F0;
      DM(54, I2) = R0;
      R1 = DM(55, I2);
      F0 = F0 - F1;
      R1 = DM(63, I5);
      F0 = F0 * F1;
      R1 = DM(55, I2);
      F0 = F1 + F0;
      DM(55, I2) = R0;
      R0 = DM(63, I5);
      I12 = 0x81bc05;                        // return address - 1: wr_uorg_ret_146. - 1
      JUMP 0x81ca8a;                         // -> wr_uorg_sub_recip.
.GLOBAL wr_uorg_ret_146.;
wr_uorg_ret_146.:
      I12 = 0x81bc0b;                        // return address - 1: wr_uorg_ret_147. - 1
      JUMP 0x81caa9;                         // -> wr_uorg_sub_o_sqrt.
.GLOBAL wr_uorg_ret_147.;
wr_uorg_ret_147.:
      R1 = DM(55, I2);
      F0 = F1 * F0;
      R1 = 0x40600000;                  // 3.5
      F0 = F0 * F1;
      DM(59, I2) = R0;
      R1 = -0x3fc00000;                 // -3.0
      COMP(F0, F1);
      IF GE JUMP 0x81bc25;                   // -> wr_uorg_else_148.
      R0 = -0x3fc00000;                 // -3.0
      DM(59, I2) = R0;
      JUMP 0x81bc33;                         // -> wr_uorg_fi_149.
.GLOBAL wr_uorg_else_148.;
wr_uorg_else_148.:
      R0 = DM(59, I2);
      R1 = 0x40400000;                  // 3.0
      COMP(F0, F1);
      IF LE JUMP 0x81bc33;                   // -> wr_uorg_else_150.
      R0 = 0x40400000;                  // 3.0
      DM(59, I2) = R0;
.GLOBAL wr_uorg_else_150.;
wr_uorg_else_150.:
.GLOBAL wr_uorg_fi_149.;
wr_uorg_fi_149.:
.GLOBAL wr_uorg_else_142.;
wr_uorg_else_142.:
      R0 = DM(59, I5);
      R1 = 0x42480000;                  // 50.0
      F0 = F0 * F1;
      R1 = DM(59, I2);
      F0 = F0 * F1;
      R1 = DM(60, I2);
      R2 = 0x41700000;                  // 15.0
      F1 = F1 * F2;
      F0 = F0 + F1;
      R1 = DM(57, I5);
      F0 = F1 + F0;
      DM(57, I5) = R0;
      R0 = DM(60, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x81bcb1;                   // -> wr_uorg_else_151.
      R0 = DM(60, I2);
      R1 = 0x3fc00000;                  // 1.5
      F0 = F0 * F1;
      R1 = DM(59, I2);
      F0 = F1 + F0;
      R1 = DM(60, I5);
      R2 = 0x4019999a;                  // 2.4000000953674316
      F1 = F1 * F2;
      R2 = 0x400ccccd;                  // 2.200000047683716
      F1 = F2 - F1;
      F0 = F0 - F1;
      R1 = 0x40000000;                  // 2.0
      F0 = F0 * F1;
      DM(58, I5) = R0;
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GE JUMP 0x81bc77;                   // -> wr_uorg_else_152.
      R0 = R0 - R0;                     // 0.0
      DM(58, I5) = R0;
      JUMP 0x81bc85;                         // -> wr_uorg_fi_153.
.GLOBAL wr_uorg_else_152.;
wr_uorg_else_152.:
      R0 = DM(58, I5);
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF LE JUMP 0x81bc85;                   // -> wr_uorg_else_154.
      R0 = 0x3f800000;                  // 1.0
      DM(58, I5) = R0;
.GLOBAL wr_uorg_else_154.;
wr_uorg_else_154.:
.GLOBAL wr_uorg_fi_153.;
wr_uorg_fi_153.:
      R0 = DM(58, I5);
      R1 = DM(56, I2);
      COMP(F0, F1);
      IF LE JUMP 0x81bc9f;                   // -> wr_uorg_else_155.
      R0 = DM(58, I5);
      R1 = DM(56, I2);
      F0 = F0 - F1;
      R1 = 0x3e19999a;                  // 0.15000000596046448
      F0 = F0 * F1;
      R1 = DM(56, I2);
      F0 = F1 + F0;
      DM(56, I2) = R0;
      JUMP 0x81bcae;                         // -> wr_uorg_fi_156.
.GLOBAL wr_uorg_else_155.;
wr_uorg_else_155.:
      R0 = DM(58, I5);
      R1 = DM(56, I2);
      F0 = F0 - F1;
      R1 = 0x3cf5c28f;                  // 0.029999999329447746
      F0 = F0 * F1;
      R1 = DM(56, I2);
      F0 = F1 + F0;
      DM(56, I2) = R0;
.GLOBAL wr_uorg_fi_156.;
wr_uorg_fi_156.:
      JUMP 0x81bcb4;                         // -> wr_uorg_fi_157.
.GLOBAL wr_uorg_else_151.;
wr_uorg_else_151.:
      R0 = R0 - R0;                     // 0.0
      DM(56, I2) = R0;
.GLOBAL wr_uorg_fi_157.;
wr_uorg_fi_157.:
      R0 = DM(13, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = 0x3eb33333;                  // 0.3499999940395355
      F0 = F1 + F0;
      R1 = DM(56, I2);
      F0 = F1 * F0;
      DM(61, I2) = R0;
      R0 = -0x6efffd3c;
      I4 = R0;
      R5 = R5 - R5;                     // 0.0
      R10 = 0x20;
.GLOBAL wr_uorg_loop_158.;
wr_uorg_loop_158.:
      DM(I4, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP 0x81bccd;                   // -> wr_uorg_loop_158.
      R0 = DM(-13, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      DM(29, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      DM(52, I5) = R0;
      R0 = 0x3f000000;                  // 0.5
      DM(53, I5) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(54, I5) = R0;
      R12 = -0x6efffcbc;
      I0 = R12;                         // rank's words (the copy's)
      I12 = 0x81bcf1;                        // return address - 1: wr_uorg_rret_159. - 1
      JUMP 0x81c783;                         // -> wr_uorg_rt_o_rank.
.GLOBAL wr_uorg_rret_159.;
wr_uorg_rret_159.:
      R0 = DM(-12, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      DM(29, I5) = R0;
      R0 = 0x3f6e147b;                  // 0.9300000071525574
      DM(52, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      DM(53, I5) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(54, I5) = R0;
      R12 = -0x6efffcb8;
      I0 = R12;                         // rank's words (the copy's)
      I12 = 0x81bd11;                        // return address - 1: wr_uorg_rret_160. - 1
      JUMP 0x81c783;                         // -> wr_uorg_rt_o_rank.
.GLOBAL wr_uorg_rret_160.;
wr_uorg_rret_160.:
      R0 = DM(-11, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      DM(29, I5) = R0;
      R0 = 0x3f5c28f6;                  // 0.8600000143051147
      DM(52, I5) = R0;
      R0 = 0x40000000;                  // 2.0
      DM(53, I5) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(54, I5) = R0;
      R12 = -0x6efffcb4;
      I0 = R12;                         // rank's words (the copy's)
      I12 = 0x81bd31;                        // return address - 1: wr_uorg_rret_161. - 1
      JUMP 0x81c783;                         // -> wr_uorg_rt_o_rank.
.GLOBAL wr_uorg_rret_161.;
wr_uorg_rret_161.:
      R0 = DM(-10, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      DM(29, I5) = R0;
      R0 = 0x3f4a3d70;                  // 0.7899999618530273
      DM(52, I5) = R0;
      R0 = 0x40400000;                  // 3.0
      DM(53, I5) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(54, I5) = R0;
      R12 = -0x6efffcb0;
      I0 = R12;                         // rank's words (the copy's)
      I12 = 0x81bd51;                        // return address - 1: wr_uorg_rret_162. - 1
      JUMP 0x81c783;                         // -> wr_uorg_rt_o_rank.
.GLOBAL wr_uorg_rret_162.;
wr_uorg_rret_162.:
      R0 = DM(-9, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      DM(29, I5) = R0;
      R0 = 0x3f3851ec;                  // 0.7200000286102295
      DM(52, I5) = R0;
      R0 = 0x40800000;                  // 4.0
      DM(53, I5) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(54, I5) = R0;
      R12 = -0x6efffcac;
      I0 = R12;                         // rank's words (the copy's)
      I12 = 0x81bd71;                        // return address - 1: wr_uorg_rret_163. - 1
      JUMP 0x81c783;                         // -> wr_uorg_rt_o_rank.
.GLOBAL wr_uorg_rret_163.;
wr_uorg_rret_163.:
      R0 = DM(-8, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      DM(29, I5) = R0;
      R0 = 0x3f266666;                  // 0.6499999761581421
      DM(52, I5) = R0;
      R0 = 0x40a00000;                  // 5.0
      DM(53, I5) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(54, I5) = R0;
      R12 = -0x6efffca8;
      I0 = R12;                         // rank's words (the copy's)
      I12 = 0x81bd91;                        // return address - 1: wr_uorg_rret_164. - 1
      JUMP 0x81c783;                         // -> wr_uorg_rt_o_rank.
.GLOBAL wr_uorg_rret_164.;
wr_uorg_rret_164.:
      R0 = DM(-7, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      DM(29, I5) = R0;
      R0 = 0x3f147ae1;                  // 0.5799999833106995
      DM(52, I5) = R0;
      R0 = 0x41000000;                  // 8.0
      DM(53, I5) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(54, I5) = R0;
      R12 = -0x6efffca4;
      I0 = R12;                         // rank's words (the copy's)
      I12 = 0x81bdb1;                        // return address - 1: wr_uorg_rret_165. - 1
      JUMP 0x81c783;                         // -> wr_uorg_rt_o_rank.
.GLOBAL wr_uorg_rret_165.;
wr_uorg_rret_165.:
      R0 = DM(48, I2);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x81bdc7;                   // -> wr_uorg_else_166.
      R0 = DM(-12, I5);
      R1 = 0x3bce69a0;                  // 0.006299212574958801
      F0 = F0 * F1;
      R1 = DM(48, I2);
      F0 = F0 * F1;
      DM(29, I5) = R0;
      JUMP 0x81bdca;                         // -> wr_uorg_fi_167.
.GLOBAL wr_uorg_else_166.;
wr_uorg_else_166.:
      R0 = R0 - R0;                     // 0.0
      DM(29, I5) = R0;
.GLOBAL wr_uorg_fi_167.;
wr_uorg_fi_167.:
      R0 = 0x3f6e147b;                  // 0.9300000071525574
      DM(52, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      DM(53, I5) = R0;
      R0 = DM(24, I5);
      DM(54, I5) = R0;
      R12 = -0x6efffca0;
      I0 = R12;                         // rank's words (the copy's)
      I12 = 0x81bde2;                        // return address - 1: wr_uorg_rret_168. - 1
      JUMP 0x81c783;                         // -> wr_uorg_rt_o_rank.
.GLOBAL wr_uorg_rret_168.;
wr_uorg_rret_168.:
      R0 = DM(25, I5);
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF LE JUMP 0x81be04;                   // -> wr_uorg_else_169.
      R0 = DM(25, I5);
      I12 = 0x81bdf3;                        // return address - 1: wr_uorg_ret_170. - 1
      JUMP 0x81caa9;                         // -> wr_uorg_sub_o_sqrt.
.GLOBAL wr_uorg_ret_170.;
wr_uorg_ret_170.:
      I12 = 0x81bdf9;                        // return address - 1: wr_uorg_ret_171. - 1
      JUMP 0x81ca8a;                         // -> wr_uorg_sub_recip.
.GLOBAL wr_uorg_ret_171.;
wr_uorg_ret_171.:
      R1 = 0x3f0ccccd;                  // 0.550000011920929
      F0 = F1 * F0;
      DM(25, I5) = R0;
      JUMP 0x81be09;                         // -> wr_uorg_fi_172.
.GLOBAL wr_uorg_else_169.;
wr_uorg_else_169.:
      R0 = 0x3f0ccccd;                  // 0.550000011920929
      DM(25, I5) = R0;
.GLOBAL wr_uorg_fi_172.;
wr_uorg_fi_172.:
      R0 = DM(-53, I5);
      R12 = 0x4;
      R0 = MIN(R0, R12);
      R12 = R12 - R12;                  // 0
      R0 = MAX(R0, R12);
      R0 = LSHIFT R0 BY 2;
      R12 = -0x6dffc400;
      R0 = R12 + R0;
      I1 = R0;
      R1 = DM(0, I1);
      R0 = DM(25, I5);
      F0 = F0 * F1;
      DM(25, I5) = R0;
      R0 = DM(4, I2);
      R1 = 0x40400000;                  // 3.0
      F0 = F0 * F1;
      DM(51, I5) = R0;
      R1 = 0x460ca000;                  // 9000.0
      COMP(F0, F1);
      IF LT JUMP 0x81be37;                   // -> wr_uorg_else_173.
      R0 = 0x460ca000;                  // 9000.0
      DM(51, I5) = R0;
.GLOBAL wr_uorg_else_173.;
wr_uorg_else_173.:
      R0 = DM(51, I5);
      R1 = 0x41200000;                  // 10.0
      COMP(F0, F1);
      IF LE JUMP 0x81be62;                   // -> wr_uorg_else_174.
      R0 = DM(51, I5);
      R1 = 0x46a8c000;                  // 21600.0
      COMP(F0, F1);
      IF LT JUMP 0x81be5f;                   // -> wr_uorg_else_175.
      R0 = DM(51, I5);
      R1 = 0x41200000;                  // 10.0
      COMP(F0, F1);
      IF LE JUMP 0x81be5a;                   // -> wr_uorg_else_176.
      R0 = 0x46a8c000;                  // 21600.0
      DM(51, I5) = R0;
      JUMP 0x81be5f;                         // -> wr_uorg_fi_177.
.GLOBAL wr_uorg_else_176.;
wr_uorg_else_176.:
      R0 = 0x41200000;                  // 10.0
      DM(51, I5) = R0;
.GLOBAL wr_uorg_fi_177.;
wr_uorg_fi_177.:
.GLOBAL wr_uorg_else_175.;
wr_uorg_else_175.:
      JUMP 0x81be78;                         // -> wr_uorg_fi_178.
.GLOBAL wr_uorg_else_174.;
wr_uorg_else_174.:
      R0 = DM(51, I5);
      R1 = 0x41200000;                  // 10.0
      COMP(F0, F1);
      IF LE JUMP 0x81be73;                   // -> wr_uorg_else_179.
      R0 = 0x46a8c000;                  // 21600.0
      DM(51, I5) = R0;
      JUMP 0x81be78;                         // -> wr_uorg_fi_180.
.GLOBAL wr_uorg_else_179.;
wr_uorg_else_179.:
      R0 = 0x41200000;                  // 10.0
      DM(51, I5) = R0;
.GLOBAL wr_uorg_fi_180.;
wr_uorg_fi_180.:
.GLOBAL wr_uorg_fi_178.;
wr_uorg_fi_178.:
      R0 = 0x40490fdb;                  // 3.1415927410125732
      R1 = DM(51, I5);
      F0 = F0 * F1;
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      DM(41, I5) = R0;
      R1 = 0x3fc90fdb;                  // 1.5707963705062866
      F0 = F0 + F1;
      I12 = 0x81be8d;                        // return address - 1: wr_uorg_ret_181. - 1
      JUMP 0x81cb2a;                         // -> wr_uorg_sub_o_sinf.
.GLOBAL wr_uorg_ret_181.;
wr_uorg_ret_181.:
      DM(47, I5) = R0;
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      DM(42, I5) = R0;
      R1 = 0x33d6bf95;                  // 1.0000000116860974e-07
      COMP(F0, F1);
      IF GE JUMP 0x81beb1;                   // -> wr_uorg_else_182.
      R0 = DM(47, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GE JUMP 0x81beac;                   // -> wr_uorg_else_183.
      R0 = -0x4c29406b;                 // -1.0000000116860974e-07
      DM(47, I5) = R0;
      JUMP 0x81beb1;                         // -> wr_uorg_fi_184.
.GLOBAL wr_uorg_else_183.;
wr_uorg_else_183.:
      R0 = 0x33d6bf95;                  // 1.0000000116860974e-07
      DM(47, I5) = R0;
.GLOBAL wr_uorg_fi_184.;
wr_uorg_fi_184.:
.GLOBAL wr_uorg_else_182.;
wr_uorg_else_182.:
      R0 = DM(41, I5);
      I12 = 0x81beb8;                        // return address - 1: wr_uorg_ret_185. - 1
      JUMP 0x81cb2a;                         // -> wr_uorg_sub_o_sinf.
.GLOBAL wr_uorg_ret_185.;
wr_uorg_ret_185.:
      R1 = DM(47, I5);
      F2 = PASS F0;
      F0 = PASS F1;
      I12 = 0x81bec4;                        // return address - 1: wr_uorg_ret_186. - 1
      JUMP 0x81ca8a;                         // -> wr_uorg_sub_recip.
.GLOBAL wr_uorg_ret_186.;
wr_uorg_ret_186.:
      F1 = PASS F0;
      F0 = PASS F2;
      F0 = F0 * F1;
      DM(46, I5) = R0;
      R1 = 0x3e4ccccd;                  // 0.20000000298023224
      F0 = F0 + F1;
      R1 = DM(46, I5);
      F0 = F1 * F0;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      I12 = 0x81bede;                        // return address - 1: wr_uorg_ret_187. - 1
      JUMP 0x81ca8a;                         // -> wr_uorg_sub_recip.
.GLOBAL wr_uorg_ret_187.;
wr_uorg_ret_187.:
      DM(43, I5) = R0;
      R0 = DM(46, I5);
      R1 = DM(43, I5);
      F0 = F0 * F1;
      DM(44, I5) = R0;
      R0 = DM(46, I5);
      R1 = DM(44, I5);
      F0 = F0 * F1;
      DM(45, I5) = R0;
      R0 = DM(-52, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81bf0b;                   // -> wr_uorg_else_188.
      R0 = DM(-52, I5);
      DM(38, I5) = R0;
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      I12 = 0x81bf01;                        // return address - 1: wr_uorg_ret_189. - 1
      JUMP 0x81ca8a;                         // -> wr_uorg_sub_recip.
.GLOBAL wr_uorg_ret_189.;
wr_uorg_ret_189.:
      R1 = DM(26, I5);
      F0 = F1 * F0;
      DM(39, I5) = R0;
      JUMP 0x81bf0e;                         // -> wr_uorg_fi_190.
.GLOBAL wr_uorg_else_188.;
wr_uorg_else_188.:
      R0 = R0 - R0;                     // 0.0
      DM(39, I5) = R0;
.GLOBAL wr_uorg_fi_190.;
wr_uorg_fi_190.:
      R0 = 0x3f333333;                  // 0.699999988079071
      R1 = DM(39, I5);
      F0 = F0 * F1;
      R1 = 0x3e99999a;                  // 0.30000001192092896
      F0 = F1 + F0;
      DM(40, I5) = R0;
      R0 = DM(7, I2);
      R1 = 0x3a2ec33e;                  // 0.0006666666595265269
      F0 = F0 + F1;
      DM(90, I5) = R0;
      R0 = DM(2, I5);
      R1 = 0x3be836d4;                  // 0.007086614146828651
      F0 = F0 * F1;
      DM(64, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(96, I5) = R0;
      R0 = DM(64, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x81bf87;                   // -> wr_uorg_else_191.
      R0 = DM(4, I2);
      R1 = 0x40000000;                  // 2.0
      F0 = F0 * F1;
      DM(65, I5) = R0;
      R1 = 0x46a8c000;                  // 21600.0
      COMP(F0, F1);
      IF GE JUMP 0x81bf4e;                   // -> wr_uorg_else_192.
      R0 = 0x1;
      DM(96, I5) = R0;
.GLOBAL wr_uorg_else_192.;
wr_uorg_else_192.:
      R0 = DM(65, I5);
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      DM(66, I5) = R0;
      R0 = DM(3, I5);
      R1 = 0x3d27b5d2;                  // 0.04094488173723221
      F0 = F0 * F1;
      I12 = 0x81bf63;                        // return address - 1: wr_uorg_ret_193. - 1
      JUMP 0x81c99f;                         // -> wr_uorg_sub_o_exp2.
.GLOBAL wr_uorg_ret_193.;
wr_uorg_ret_193.:
      R1 = 0x3d23d70a;                  // 0.03999999910593033
      F0 = F1 * F0;
      DM(67, I5) = R0;
      I12 = 0x81bf71;                        // return address - 1: wr_uorg_ret_194. - 1
      JUMP 0x81ca8a;                         // -> wr_uorg_sub_recip.
.GLOBAL wr_uorg_ret_194.;
wr_uorg_ret_194.:
      R1 = -0x48513cc2;                 // -2.0833333110203966e-05
      F0 = F1 * F0;
      R1 = 0x3fb8aa3b;                  // 1.4426950216293335
      F0 = F0 * F1;
      I12 = 0x81bf80;                        // return address - 1: wr_uorg_ret_195. - 1
      JUMP 0x81c99f;                         // -> wr_uorg_sub_o_exp2.
.GLOBAL wr_uorg_ret_195.;
wr_uorg_ret_195.:
      DM(68, I5) = R0;
      JUMP 0x81bf8a;                         // -> wr_uorg_fi_196.
.GLOBAL wr_uorg_else_191.;
wr_uorg_else_191.:
      R0 = R0 - R0;                     // 0.0
      DM(41, I2) = R0;
.GLOBAL wr_uorg_fi_196.;
wr_uorg_fi_196.:
      R0 = DM(5, I5);
      R1 = 0x3b77b1f3;                  // 0.003779527498409152
      F0 = F0 * F1;
      DM(69, I5) = R0;
      R0 = DM(90, I5);
      R1 = 0x3c4ccccd;                  // 0.012500000186264515
      COMP(F0, F1);
      IF LE JUMP 0x81bfa0;                   // -> wr_uorg_else_197.
      R0 = R0 - R0;                     // 0.0
      DM(43, I2) = R0;
.GLOBAL wr_uorg_else_197.;
wr_uorg_else_197.:
      R0 = R0 - R0;                     // 0
      DM(97, I5) = R0;
      R0 = DM(69, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x81bfb8;                   // -> wr_uorg_else_198.
      R0 = DM(43, I2);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x81bfb8;                   // -> wr_uorg_else_199.
      R0 = 0x1;
      DM(97, I5) = R0;
.GLOBAL wr_uorg_else_199.;
wr_uorg_else_199.:
.GLOBAL wr_uorg_else_198.;
wr_uorg_else_198.:
      R0 = R0 - R0;                     // 0
      DM(98, I5) = R0;
      DM(99, I5) = R0;
      R0 = DM(7, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x81c05a;                   // -> wr_uorg_else_200.
      R0 = DM(4, I5);
      R1 = 0x3e912245;                  // 0.28346458077430725
      F0 = F0 * F1;
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 + F1;
      DM(42, I5) = R0;
      F15 = PASS F0;
      R12 = TRUNC F15;
      R14 = R14 - R14;                  // 0
      F14 = FLOAT R12 BY R14;
      COMP(F15, F14);
      IF GE JUMP 0x81bfe1;                   // -> wr_uorg_else_201.
      R12 = 0x3f800000;                 // 1.0
      F14 = F14 - F12;
.GLOBAL wr_uorg_else_201.;
wr_uorg_else_201.:
      F0 = PASS F14;
      DM(42, I5) = R0;
      R1 = -0x40800000;                 // -1.0
      F0 = F0 * F1;
      R1 = 0x3daaaaab;                  // 0.0833333358168602
      F0 = F0 * F1;
      I12 = 0x81bff2;                        // return address - 1: wr_uorg_ret_202. - 1
      JUMP 0x81c99f;                         // -> wr_uorg_sub_o_exp2.
.GLOBAL wr_uorg_ret_202.;
wr_uorg_ret_202.:
      DM(92, I5) = R0;
      R0 = DM(4, I2);
      R1 = 0x40c00000;                  // 6.0
      F0 = F0 * F1;
      R1 = DM(92, I5);
      F0 = F0 * F1;
      DM(41, I5) = R0;
      R1 = 0x469d8000;                  // 20160.0
      COMP(F0, F1);
      IF GE JUMP 0x81c028;                   // -> wr_uorg_else_203.
      R0 = 0x1;
      DM(98, I5) = R0;
      R0 = DM(41, I5);
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      R1 = 0x43800000;                  // 256.0
      F0 = F0 * F1;
      DM(72, I5) = R0;
      R0 = DM(7, I5);
      R1 = 0x3b8de89e;                  // 0.004330708645284176
      F0 = F0 * F1;
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      DM(70, I5) = R0;
.GLOBAL wr_uorg_else_203.;
wr_uorg_else_203.:
      R0 = DM(4, I2);
      R1 = 0x41800000;                  // 16.0
      F0 = F0 * F1;
      R1 = DM(92, I5);
      F0 = F0 * F1;
      DM(41, I5) = R0;
      R1 = 0x469d8000;                  // 20160.0
      COMP(F0, F1);
      IF GE JUMP 0x81c05a;                   // -> wr_uorg_else_204.
      R0 = 0x1;
      DM(99, I5) = R0;
      R0 = DM(41, I5);
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      R1 = 0x43800000;                  // 256.0
      F0 = F0 * F1;
      DM(73, I5) = R0;
      R0 = DM(7, I5);
      R1 = 0x3b349c6c;                  // 0.0027559055015444756
      F0 = F0 * F1;
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      DM(71, I5) = R0;
.GLOBAL wr_uorg_else_204.;
wr_uorg_else_204.:
.GLOBAL wr_uorg_else_200.;
wr_uorg_else_200.:
      R0 = DM(-53, I5);
      R12 = 0x4;
      R0 = MIN(R0, R12);
      R12 = R12 - R12;                  // 0
      R0 = MAX(R0, R12);
      R1 = LSHIFT R0 BY 1;
      R12 = PASS R1;
      R0 = R12 + R0;
      R12 = 0x1;
      R0 = R12 + R0;
      R0 = LSHIFT R0 BY 10;
      R12 = -0x6e000000;
      R0 = R12 + R0;
      DM(91, I5) = R0;
      R0 = DM(-53, I5);
      R12 = 0x4;
      R1 = 0xd;
      COMP(R0, R12);
      IF LT JUMP 0x81c084;                   // -> wr_uorg_else_205.
      R1 = 0x1;
.GLOBAL wr_uorg_else_205.;
wr_uorg_else_205.:
      R1 = LSHIFT R1 BY 10;
      R12 = -0x6e000000;
      R1 = R12 + R1;
      DM(94, I5) = R1;
      R0 = DM(96, I5);
      R1 = DM(97, I5);
      R0 = R0 OR R1;
      R1 = DM(98, I5);
      R0 = R0 OR R1;
      R1 = DM(99, I5);
      R0 = R0 OR R1;
      DM(100, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(101, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      DM(74, I5) = R0;
      R0 = DM(6, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      DM(93, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(106, I5) = R0;
      R0 = DM(56, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x81c0f0;                   // -> wr_uorg_else_206.
      R0 = 0x1;
      DM(106, I5) = R0;
      R0 = DM(56, I5);
      R1 = 0x3e99999a;                  // 0.30000001192092896
      F0 = F0 * F1;
      R1 = 0x3f000000;                  // 0.5
      R2 = DM(49, I2);
      F1 = F1 * F2;
      R2 = 0x3f000000;                  // 0.5
      F1 = F2 + F1;
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 - F0;
      DM(75, I5) = R0;
      R0 = DM(56, I5);
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      R2 = DM(49, I2);
      F1 = F1 * F2;
      R2 = 0x3f000000;                  // 0.5
      F1 = F2 - F1;
      F0 = F0 * F1;
      DM(76, I5) = R0;
.GLOBAL wr_uorg_else_206.;
wr_uorg_else_206.:
      R0 = R0 - R0;                     // 0
      DM(103, I5) = R0;
      R0 = DM(59, I5);
      DM(95, I5) = R0;
      R0 = DM(15, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x81c143;                   // -> wr_uorg_else_207.
      R0 = 0x1;
      DM(103, I5) = R0;
      R0 = DM(15, I5);
      R1 = 0x3d581693;                  // 0.05275590345263481
      F0 = F0 * F1;
      I12 = 0x81c110;                        // return address - 1: wr_uorg_ret_208. - 1
      JUMP 0x81c99f;                         // -> wr_uorg_sub_o_exp2.
.GLOBAL wr_uorg_ret_208.;
wr_uorg_ret_208.:
      R1 = 0x3cf5c28f;                  // 0.029999999329447746
      F0 = F1 * F0;
      DM(79, I5) = R0;
      I12 = 0x81c11e;                        // return address - 1: wr_uorg_ret_209. - 1
      JUMP 0x81ca8a;                         // -> wr_uorg_sub_recip.
.GLOBAL wr_uorg_ret_209.;
wr_uorg_ret_209.:
      R1 = DM(90, I5);
      R2 = -0x40800000;                 // -1.0
      F1 = F1 * F2;
      F0 = F1 * F0;
      R1 = 0x3fb8aa3b;                  // 1.4426950216293335
      F0 = F0 * F1;
      I12 = 0x81c131;                        // return address - 1: wr_uorg_ret_210. - 1
      JUMP 0x81c99f;                         // -> wr_uorg_sub_o_exp2.
.GLOBAL wr_uorg_ret_210.;
wr_uorg_ret_210.:
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 - F0;
      DM(80, I5) = R0;
      R0 = DM(59, I5);
      R1 = DM(80, I5);
      F0 = F0 * F1;
      DM(95, I5) = R0;
.GLOBAL wr_uorg_else_207.;
wr_uorg_else_207.:
      R0 = R0 - R0;                     // 0
      DM(102, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      DM(77, I5) = R0;
      R0 = DM(95, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x81c1ac;                   // -> wr_uorg_else_211.
      R0 = 0x1;
      DM(102, I5) = R0;
      R0 = DM(95, I5);
      R1 = 0x3ee66666;                  // 0.44999998807907104
      F0 = F0 * F1;
      R1 = DM(59, I2);
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      DM(77, I5) = R0;
      R1 = 0x3e4ccccd;                  // 0.20000000298023224
      COMP(F0, F1);
      IF GE JUMP 0x81c179;                   // -> wr_uorg_else_212.
      R0 = 0x3e4ccccd;                  // 0.20000000298023224
      DM(77, I5) = R0;
.GLOBAL wr_uorg_else_212.;
wr_uorg_else_212.:
      R0 = 0x3f000000;                  // 0.5
      R1 = DM(59, I2);
      F0 = F0 * F1;
      R1 = 0x3f000000;                  // 0.5
      F0 = F1 - F0;
      DM(42, I5) = R0;
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GE JUMP 0x81c191;                   // -> wr_uorg_else_213.
      R0 = R0 - R0;                     // 0.0
      DM(42, I5) = R0;
      JUMP 0x81c19f;                         // -> wr_uorg_fi_214.
.GLOBAL wr_uorg_else_213.;
wr_uorg_else_213.:
      R0 = DM(42, I5);
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF LE JUMP 0x81c19f;                   // -> wr_uorg_else_215.
      R0 = 0x3f800000;                  // 1.0
      DM(42, I5) = R0;
.GLOBAL wr_uorg_else_215.;
wr_uorg_else_215.:
.GLOBAL wr_uorg_fi_214.;
wr_uorg_fi_214.:
      R0 = DM(95, I5);
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      R1 = DM(42, I5);
      F0 = F0 * F1;
      DM(78, I5) = R0;
.GLOBAL wr_uorg_else_211.;
wr_uorg_else_211.:
      R0 = DM(64, I2);
      DM(107, I5) = R0;
      R0 = DM(77, I5);
      R1 = DM(107, I5);
      F0 = F0 - F1;
      DM(108, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(109, I5) = R0;
      R0 = DM(102, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81c1cf;                   // -> wr_uorg_else_216.
      R0 = 0x1;
      DM(109, I5) = R0;
      JUMP 0x81c1de;                         // -> wr_uorg_fi_217.
.GLOBAL wr_uorg_else_216.;
wr_uorg_else_216.:
      R0 = DM(107, I5);
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF EQ JUMP 0x81c1de;                   // -> wr_uorg_else_218.
      R0 = 0x1;
      DM(109, I5) = R0;
.GLOBAL wr_uorg_else_218.;
wr_uorg_else_218.:
.GLOBAL wr_uorg_fi_217.;
wr_uorg_fi_217.:
      R0 = DM(77, I5);
      DM(64, I2) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(110, I5) = R0;
      DM(104, I5) = R0;
      R0 = DM(61, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x81c1f7;                   // -> wr_uorg_else_219.
      R0 = 0x1;
      DM(104, I5) = R0;
.GLOBAL wr_uorg_else_219.;
wr_uorg_else_219.:
      R0 = DM(104, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81c2f5;                   // -> wr_uorg_else_220.
      R0 = DM(61, I5);
      R1 = 0x40000000;                  // 2.0
      F0 = F0 * F1;
      DM(81, I5) = R0;
      R0 = DM(103, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81c218;                   // -> wr_uorg_else_221.
      R0 = DM(81, I5);
      R1 = DM(80, I5);
      F0 = F0 * F1;
      DM(81, I5) = R0;
.GLOBAL wr_uorg_else_221.;
wr_uorg_else_221.:
      R0 = DM(95, I5);
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      R1 = DM(59, I2);
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      R1 = DM(81, I5);
      F0 = F1 * F0;
      R1 = DM(25, I5);
      F0 = F0 * F1;
      R1 = 0x3f04dd2f;                  // 0.5189999938011169
      F0 = F0 * F1;
      DM(81, I5) = R0;
      R0 = DM(4, I2);
      DM(51, I5) = R0;
      R1 = 0x41200000;                  // 10.0
      COMP(F0, F1);
      IF LE JUMP 0x81c263;                   // -> wr_uorg_else_222.
      R0 = DM(51, I5);
      R1 = 0x46a8c000;                  // 21600.0
      COMP(F0, F1);
      IF LT JUMP 0x81c260;                   // -> wr_uorg_else_223.
      R0 = DM(51, I5);
      R1 = 0x41200000;                  // 10.0
      COMP(F0, F1);
      IF LE JUMP 0x81c25b;                   // -> wr_uorg_else_224.
      R0 = 0x46a8c000;                  // 21600.0
      DM(51, I5) = R0;
      JUMP 0x81c260;                         // -> wr_uorg_fi_225.
.GLOBAL wr_uorg_else_224.;
wr_uorg_else_224.:
      R0 = 0x41200000;                  // 10.0
      DM(51, I5) = R0;
.GLOBAL wr_uorg_fi_225.;
wr_uorg_fi_225.:
.GLOBAL wr_uorg_else_223.;
wr_uorg_else_223.:
      JUMP 0x81c279;                         // -> wr_uorg_fi_226.
.GLOBAL wr_uorg_else_222.;
wr_uorg_else_222.:
      R0 = DM(51, I5);
      R1 = 0x41200000;                  // 10.0
      COMP(F0, F1);
      IF LE JUMP 0x81c274;                   // -> wr_uorg_else_227.
      R0 = 0x46a8c000;                  // 21600.0
      DM(51, I5) = R0;
      JUMP 0x81c279;                         // -> wr_uorg_fi_228.
.GLOBAL wr_uorg_else_227.;
wr_uorg_else_227.:
      R0 = 0x41200000;                  // 10.0
      DM(51, I5) = R0;
.GLOBAL wr_uorg_fi_228.;
wr_uorg_fi_228.:
.GLOBAL wr_uorg_fi_226.;
wr_uorg_fi_226.:
      R0 = 0x40490fdb;                  // 3.1415927410125732
      R1 = DM(51, I5);
      F0 = F0 * F1;
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      DM(41, I5) = R0;
      R1 = 0x3fc90fdb;                  // 1.5707963705062866
      F0 = F0 + F1;
      I12 = 0x81c28e;                        // return address - 1: wr_uorg_ret_229. - 1
      JUMP 0x81cb2a;                         // -> wr_uorg_sub_o_sinf.
.GLOBAL wr_uorg_ret_229.;
wr_uorg_ret_229.:
      DM(47, I5) = R0;
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      DM(42, I5) = R0;
      R1 = 0x33d6bf95;                  // 1.0000000116860974e-07
      COMP(F0, F1);
      IF GE JUMP 0x81c2b2;                   // -> wr_uorg_else_230.
      R0 = DM(47, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GE JUMP 0x81c2ad;                   // -> wr_uorg_else_231.
      R0 = -0x4c29406b;                 // -1.0000000116860974e-07
      DM(47, I5) = R0;
      JUMP 0x81c2b2;                         // -> wr_uorg_fi_232.
.GLOBAL wr_uorg_else_231.;
wr_uorg_else_231.:
      R0 = 0x33d6bf95;                  // 1.0000000116860974e-07
      DM(47, I5) = R0;
.GLOBAL wr_uorg_fi_232.;
wr_uorg_fi_232.:
.GLOBAL wr_uorg_else_230.;
wr_uorg_else_230.:
      R0 = DM(41, I5);
      I12 = 0x81c2b9;                        // return address - 1: wr_uorg_ret_233. - 1
      JUMP 0x81cb2a;                         // -> wr_uorg_sub_o_sinf.
.GLOBAL wr_uorg_ret_233.;
wr_uorg_ret_233.:
      R1 = DM(47, I5);
      F2 = PASS F0;
      F0 = PASS F1;
      I12 = 0x81c2c5;                        // return address - 1: wr_uorg_ret_234. - 1
      JUMP 0x81ca8a;                         // -> wr_uorg_sub_recip.
.GLOBAL wr_uorg_ret_234.;
wr_uorg_ret_234.:
      F1 = PASS F0;
      F0 = PASS F2;
      F0 = F0 * F1;
      DM(46, I5) = R0;
      R1 = 0x3e2aaaab;                  // 0.1666666716337204
      F0 = F0 + F1;
      R1 = DM(46, I5);
      F0 = F1 * F0;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      I12 = 0x81c2df;                        // return address - 1: wr_uorg_ret_235. - 1
      JUMP 0x81ca8a;                         // -> wr_uorg_sub_recip.
.GLOBAL wr_uorg_ret_235.;
wr_uorg_ret_235.:
      DM(82, I5) = R0;
      R0 = DM(46, I5);
      R1 = DM(82, I5);
      F0 = F0 * F1;
      DM(83, I5) = R0;
      R0 = DM(46, I5);
      R1 = DM(83, I5);
      F0 = F0 * F1;
      DM(84, I5) = R0;
.GLOBAL wr_uorg_else_220.;
wr_uorg_else_220.:
      R0 = R0 - R0;                     // 0
      DM(105, I5) = R0;
      R0 = DM(61, I2);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x81c326;                   // -> wr_uorg_else_236.
      R0 = 0x1;
      DM(105, I5) = R0;
      R0 = DM(4, I2);
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      DM(85, I5) = R0;
      R0 = DM(61, I2);
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      I12 = 0x81c322;                        // return address - 1: wr_uorg_ret_237. - 1
      JUMP 0x81ca8a;                         // -> wr_uorg_sub_recip.
.GLOBAL wr_uorg_ret_237.;
wr_uorg_ret_237.:
      DM(86, I5) = R0;
.GLOBAL wr_uorg_else_236.;
wr_uorg_else_236.:
      R0 = R0 - R0;                     // 0
      DM(-51, I5) = R0;
      R0 = -0x6efffd3c;
      DM(-48, I5) = R0;
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x254a60;
      R12 = R11 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      DM(-47, I5) = R0;
      R0 = -0x6dffc3ec;
      DM(38, I5) = R0;
      R0 = 0x20;
      DM(-50, I5) = R0;
.GLOBAL wr_uorg_loop_238.;
wr_uorg_loop_238.:
      R12 = DM(-48, I5);
      I4 = R12;
      I12 = 0x81c351;                        // return address - 1: wr_uorg_ret_239. - 1
      JUMP 0x81c9ef;                         // -> wr_uorg_sub_obi.
.GLOBAL wr_uorg_ret_239.;
wr_uorg_ret_239.:
      DM(41, I5) = R0;
      R1 = DM(14, I2);
      F0 = F0 - F1;
      DM(42, I5) = R0;
      R0 = DM(43, I5);
      R1 = DM(13, I2);
      F0 = F0 * F1;
      R1 = DM(44, I5);
      R2 = DM(42, I5);
      F1 = F1 * F2;
      F0 = F0 + F1;
      DM(31, I5) = R0;
      R0 = DM(44, I5);
      R1 = DM(13, I2);
      F0 = F0 * F1;
      R1 = DM(14, I2);
      F0 = F1 + F0;
      R1 = DM(45, I5);
      R2 = DM(42, I5);
      F1 = F1 * F2;
      F0 = F0 + F1;
      DM(29, I5) = R0;
      R0 = 0x40000000;                  // 2.0
      R1 = DM(31, I5);
      F0 = F0 * F1;
      R1 = DM(13, I2);
      F0 = F0 - F1;
      DM(13, I2) = R0;
      R0 = 0x40000000;                  // 2.0
      R1 = DM(29, I5);
      F0 = F0 * F1;
      R1 = DM(14, I2);
      F0 = F0 - F1;
      DM(14, I2) = R0;
      R0 = DM(41, I5);
      R1 = DM(9, I2);
      F0 = F0 - F1;
      R1 = 0x3da3d70a;                  // 0.07999999821186066
      F0 = F0 * F1;
      R1 = DM(9, I2);
      F0 = F1 + F0;
      DM(9, I2) = R0;
      R0 = DM(31, I5);
      R1 = DM(19, I5);
      F0 = F0 * F1;
      R1 = DM(8, I2);
      F0 = F0 * F1;
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      R1 = DM(9, I2);
      R2 = DM(20, I5);
      F1 = F1 * F2;
      R2 = DM(40, I5);
      F1 = F1 * F2;
      F0 = F0 + F1;
      R1 = DM(0, I4);
      R2 = 0x3c010204;                  // 0.007874015718698502
      F1 = F1 * F2;
      F0 = F1 + F0;
      R1 = DM(25, I5);
      F0 = F0 * F1;
      R1 = 0x3f04dd2f;                  // 0.5189999938011169
      F0 = F0 * F1;
      DM(88, I5) = R0;
      R0 = DM(100, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81c558;                   // -> wr_uorg_else_240.
      R0 = R0 - R0;                     // 0.0
      DM(87, I5) = R0;
      R0 = DM(96, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81c41d;                   // -> wr_uorg_else_241.
      R0 = DM(42, I2);
      I12 = 0x81c3dc;                        // return address - 1: wr_uorg_ret_242. - 1
      JUMP 0x81ca12;                         // -> wr_uorg_sub_o_sint.
.GLOBAL wr_uorg_ret_242.;
wr_uorg_ret_242.:
      R1 = DM(41, I2);
      F0 = F0 * F1;
      R1 = DM(64, I5);
      F0 = F0 * F1;
      R1 = DM(87, I5);
      F0 = F1 + F0;
      DM(87, I5) = R0;
      R0 = DM(42, I2);
      R1 = DM(66, I5);
      F0 = F0 + F1;
      DM(42, I2) = R0;
      DM(41, I5) = R0;
      F15 = PASS F0;
      R13 = TRUNC F15;
      R12 = R12 - R12;                  // 0
      F14 = FLOAT R13 BY R12;
      COMP(F15, F14);
      IF GE JUMP 0x81c408;                   // -> wr_uorg_else_243.
      R12 = 0x3f800000;                 // 1.0
      F14 = F14 - F12;
      R12 = 0x1;
      R13 = R13 - R12;
.GLOBAL wr_uorg_else_243.;
wr_uorg_else_243.:
      F0 = F0 - F14;
      DM(42, I2) = R0;
      R0 = DM(41, I2);
      R1 = DM(68, I5);
      F0 = F0 * F1;
      DM(41, I2) = R0;
      R1 = 0xda24260;                   // 1.0000000031710769e-30
      COMP(F0, F1);
      IF GE JUMP 0x81c41d;                   // -> wr_uorg_else_244.
      R0 = R0 - R0;                     // 0.0
      DM(41, I2) = R0;
.GLOBAL wr_uorg_else_244.;
wr_uorg_else_244.:
.GLOBAL wr_uorg_else_241.;
wr_uorg_else_241.:
      R0 = DM(97, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81c44d;                   // -> wr_uorg_else_245.
      R0 = R0 - R0;                     // 0.0
      I12 = 0x81c42a;                        // return address - 1: wr_uorg_ret_246. - 1
      JUMP 0x81cb92;                         // -> wr_uorg_sub_okb.
.GLOBAL wr_uorg_ret_246.;
wr_uorg_ret_246.:
      DM(89, I5) = R0;
      R1 = DM(44, I2);
      F0 = F0 - F1;
      R1 = DM(43, I2);
      F0 = F0 * F1;
      R1 = DM(69, I5);
      F0 = F0 * F1;
      R1 = DM(87, I5);
      F0 = F1 + F0;
      DM(87, I5) = R0;
      R0 = DM(89, I5);
      DM(44, I2) = R0;
      R0 = DM(43, I2);
      R1 = 0x3f7de023;                  // 0.9917013049125671
      F0 = F0 * F1;
      DM(43, I2) = R0;
.GLOBAL wr_uorg_else_245.;
wr_uorg_else_245.:
      R0 = DM(98, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81c4c9;                   // -> wr_uorg_else_247.
      R0 = DM(51, I2);
      R1 = DM(72, I5);
      F0 = F0 + F1;
      DM(41, I5) = R0;
      R1 = 0x43800000;                  // 256.0
      COMP(F0, F1);
      IF LT JUMP 0x81c46b;                   // -> wr_uorg_else_248.
      R0 = DM(41, I5);
      R1 = 0x43800000;                  // 256.0
      F0 = F0 - F1;
      DM(41, I5) = R0;
.GLOBAL wr_uorg_else_248.;
wr_uorg_else_248.:
      R0 = DM(41, I5);
      DM(51, I2) = R0;
      R0 = DM(41, I5);
      R12 = TRUNC F0;
      R13 = 0xff;
      R12 = R12 AND R13;
      R13 = R13 - R13;                  // 0
      F4 = FLOAT R12 BY R13;
      F4 = F0 - F4;
      R13 = 0x1;
      R13 = R13 + R12;
      R14 = 0xff;
      R13 = R13 AND R14;
      R12 = LSHIFT R12 BY 2;
      R13 = LSHIFT R13 BY 2;
      R8 = DM(91, I5);
      R14 = R8 + R12;
      I1 = R14;
      R5 = DM(0, I1);
      R14 = R8 + R13;
      I1 = R14;
      R6 = DM(0, I1);
      F6 = F6 - F5;
      F6 = F6 * F4;
      F5 = F5 + F6;
      R6 = DM(93, I5);
      R7 = R7 - R7;                     // 0.0
      COMP(F6, F7);
      IF LE JUMP 0x81c4b9;                   // -> wr_uorg_else_249.
      R8 = DM(94, I5);
      R14 = R8 + R12;
      I1 = R14;
      R6 = DM(0, I1);
      R14 = R8 + R13;
      I1 = R14;
      R7 = DM(0, I1);
      F7 = F7 - F6;
      F7 = F7 * F4;
      F6 = F6 + F7;
      F6 = F6 - F5;
      R7 = DM(93, I5);
      F6 = F6 * F7;
      F5 = F5 + F6;
.GLOBAL wr_uorg_else_249.;
wr_uorg_else_249.:
      DM(42, I5) = R5;
      R0 = DM(42, I5);
      R1 = DM(70, I5);
      F0 = F0 * F1;
      R1 = DM(87, I5);
      F0 = F1 + F0;
      DM(87, I5) = R0;
.GLOBAL wr_uorg_else_247.;
wr_uorg_else_247.:
      R0 = DM(99, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81c545;                   // -> wr_uorg_else_250.
      R0 = DM(52, I2);
      R1 = DM(73, I5);
      F0 = F0 + F1;
      DM(41, I5) = R0;
      R1 = 0x43800000;                  // 256.0
      COMP(F0, F1);
      IF LT JUMP 0x81c4e7;                   // -> wr_uorg_else_251.
      R0 = DM(41, I5);
      R1 = 0x43800000;                  // 256.0
      F0 = F0 - F1;
      DM(41, I5) = R0;
.GLOBAL wr_uorg_else_251.;
wr_uorg_else_251.:
      R0 = DM(41, I5);
      DM(52, I2) = R0;
      R0 = DM(41, I5);
      R12 = TRUNC F0;
      R13 = 0xff;
      R12 = R12 AND R13;
      R13 = R13 - R13;                  // 0
      F4 = FLOAT R12 BY R13;
      F4 = F0 - F4;
      R13 = 0x1;
      R13 = R13 + R12;
      R14 = 0xff;
      R13 = R13 AND R14;
      R12 = LSHIFT R12 BY 2;
      R13 = LSHIFT R13 BY 2;
      R8 = DM(91, I5);
      R14 = R8 + R12;
      I1 = R14;
      R5 = DM(0, I1);
      R14 = R8 + R13;
      I1 = R14;
      R6 = DM(0, I1);
      F6 = F6 - F5;
      F6 = F6 * F4;
      F5 = F5 + F6;
      R6 = DM(93, I5);
      R7 = R7 - R7;                     // 0.0
      COMP(F6, F7);
      IF LE JUMP 0x81c535;                   // -> wr_uorg_else_252.
      R8 = DM(94, I5);
      R14 = R8 + R12;
      I1 = R14;
      R6 = DM(0, I1);
      R14 = R8 + R13;
      I1 = R14;
      R7 = DM(0, I1);
      F7 = F7 - F6;
      F7 = F7 * F4;
      F6 = F6 + F7;
      F6 = F6 - F5;
      R7 = DM(93, I5);
      F6 = F6 * F7;
      F5 = F5 + F6;
.GLOBAL wr_uorg_else_252.;
wr_uorg_else_252.:
      DM(42, I5) = R5;
      R0 = DM(42, I5);
      R1 = DM(71, I5);
      F0 = F0 * F1;
      R1 = DM(87, I5);
      F0 = F1 + F0;
      DM(87, I5) = R0;
.GLOBAL wr_uorg_else_250.;
wr_uorg_else_250.:
      R0 = DM(87, I5);
      R1 = 0x3ee66666;                  // 0.44999998807907104
      F0 = F0 * F1;
      R1 = DM(74, I5);
      F0 = F0 * F1;
      R1 = DM(88, I5);
      F0 = F1 + F0;
      DM(88, I5) = R0;
.GLOBAL wr_uorg_else_240.;
wr_uorg_else_240.:
      R0 = DM(101, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81c569;                   // -> wr_uorg_else_253.
      R0 = DM(88, I5);
      R1 = DM(74, I5);
      F0 = F0 * F1;
      DM(88, I5) = R0;
.GLOBAL wr_uorg_else_253.;
wr_uorg_else_253.:
      R0 = DM(109, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81c590;                   // -> wr_uorg_else_254.
      R0 = DM(110, I5);
      R1 = 0x3f800000;                  // 1.0
      F0 = F0 + F1;
      DM(110, I5) = R0;
      R1 = 0x3d000000;                  // 0.03125
      F0 = F0 * F1;
      R1 = DM(108, I5);
      F0 = F1 * F0;
      R1 = DM(107, I5);
      F0 = F1 + F0;
      R1 = DM(88, I5);
      F0 = F1 * F0;
      DM(88, I5) = R0;
.GLOBAL wr_uorg_else_254.;
wr_uorg_else_254.:
      R0 = DM(105, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81c5d3;                   // -> wr_uorg_else_255.
      R0 = DM(57, I2);
      I12 = 0x81c59e;                        // return address - 1: wr_uorg_ret_256. - 1
      JUMP 0x81ca12;                         // -> wr_uorg_sub_o_sint.
.GLOBAL wr_uorg_ret_256.;
wr_uorg_ret_256.:
      R1 = DM(61, I2);
      F0 = F1 * F0;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      R1 = DM(88, I5);
      F0 = F1 * F0;
      R1 = DM(86, I5);
      F0 = F0 * F1;
      DM(88, I5) = R0;
      R0 = DM(57, I2);
      R1 = DM(85, I5);
      F0 = F0 + F1;
      DM(57, I2) = R0;
      DM(41, I5) = R0;
      F15 = PASS F0;
      R13 = TRUNC F15;
      R12 = R12 - R12;                  // 0
      F14 = FLOAT R13 BY R12;
      COMP(F15, F14);
      IF GE JUMP 0x81c5d0;                   // -> wr_uorg_else_257.
      R12 = 0x3f800000;                 // 1.0
      F14 = F14 - F12;
      R12 = 0x1;
      R13 = R13 - R12;
.GLOBAL wr_uorg_else_257.;
wr_uorg_else_257.:
      F0 = F0 - F14;
      DM(57, I2) = R0;
.GLOBAL wr_uorg_else_255.;
wr_uorg_else_255.:
      R0 = DM(102, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81c5fb;                   // -> wr_uorg_else_258.
      R0 = DM(88, I5);
      R1 = DM(58, I2);
      F0 = F0 - F1;
      R1 = 0x3df5c28f;                  // 0.11999999731779099
      F0 = F0 * F1;
      R1 = DM(58, I2);
      F0 = F1 + F0;
      DM(58, I2) = R0;
      R1 = DM(88, I5);
      F0 = F0 - F1;
      R1 = DM(78, I5);
      F0 = F1 * F0;
      R1 = DM(88, I5);
      F0 = F1 + F0;
      DM(88, I5) = R0;
.GLOBAL wr_uorg_else_258.;
wr_uorg_else_258.:
      R0 = DM(104, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81c657;                   // -> wr_uorg_else_259.
      R0 = R0 - R0;                     // 0.0
      I12 = 0x81c608;                        // return address - 1: wr_uorg_ret_260. - 1
      JUMP 0x81ca67;                         // -> wr_uorg_sub_ojb.
.GLOBAL wr_uorg_ret_260.;
wr_uorg_ret_260.:
      DM(89, I5) = R0;
      R1 = DM(63, I2);
      F0 = F0 - F1;
      DM(42, I5) = R0;
      R0 = DM(82, I5);
      R1 = DM(62, I2);
      F0 = F0 * F1;
      R1 = DM(83, I5);
      R2 = DM(42, I5);
      F1 = F1 * F2;
      F0 = F0 + F1;
      DM(31, I5) = R0;
      R0 = DM(83, I5);
      R1 = DM(62, I2);
      F0 = F0 * F1;
      R1 = DM(63, I2);
      F0 = F1 + F0;
      R1 = DM(84, I5);
      R2 = DM(42, I5);
      F1 = F1 * F2;
      F0 = F0 + F1;
      DM(29, I5) = R0;
      R0 = 0x40000000;                  // 2.0
      R1 = DM(31, I5);
      F0 = F0 * F1;
      R1 = DM(62, I2);
      F0 = F0 - F1;
      DM(62, I2) = R0;
      R0 = 0x40000000;                  // 2.0
      R1 = DM(29, I5);
      F0 = F0 * F1;
      R1 = DM(63, I2);
      F0 = F0 - F1;
      DM(63, I2) = R0;
      R0 = DM(31, I5);
      R1 = DM(81, I5);
      F0 = F0 * F1;
      R1 = DM(88, I5);
      F0 = F1 + F0;
      DM(88, I5) = R0;
.GLOBAL wr_uorg_else_259.;
wr_uorg_else_259.:
      R0 = DM(106, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81c684;                   // -> wr_uorg_else_261.
      R0 = DM(88, I5);
      R1 = DM(47, I2);
      F0 = F0 - F1;
      R1 = 0x3e19999a;                  // 0.15000000596046448
      F0 = F0 * F1;
      R1 = DM(47, I2);
      F0 = F1 + F0;
      DM(47, I2) = R0;
      R0 = DM(88, I5);
      R1 = DM(75, I5);
      F0 = F0 * F1;
      R1 = DM(47, I2);
      R2 = DM(88, I5);
      F1 = F1 - F2;
      R2 = DM(76, I5);
      F1 = F2 * F1;
      F0 = F0 + F1;
      DM(88, I5) = R0;
.GLOBAL wr_uorg_else_261.;
wr_uorg_else_261.:
      R0 = DM(88, I5);
      R1 = DM(55, I5);
      R1 = PASS R1;
      IF EQ JUMP 0x81c694;                   // -> wr_uorg_else_262.
      R12 = DM(38, I5);
      I3 = R12;
      R1 = DM(0, I3);
      F0 = F0 * F1;
.GLOBAL wr_uorg_else_262.;
wr_uorg_else_262.:
      DM(88, I5) = R0;
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      DM(111, I5) = R0;
      R1 = 0x3f666666;                  // 0.8999999761581421
      COMP(F0, F1);
      IF LE JUMP 0x81c6eb;                   // -> wr_uorg_else_263.
      R0 = DM(111, I5);
      R1 = 0x3f666666;                  // 0.8999999761581421
      F0 = F0 - F1;
      R1 = 0x411ffffe;                  // 9.999998092651367
      F0 = F0 * F1;
      DM(112, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(112, I5);
      F0 = F0 + F1;
      I12 = 0x81c6bf;                        // return address - 1: wr_uorg_ret_264. - 1
      JUMP 0x81ca8a;                         // -> wr_uorg_sub_recip.
.GLOBAL wr_uorg_ret_264.;
wr_uorg_ret_264.:
      R1 = DM(112, I5);
      F0 = F1 * F0;
      R1 = 0x3dccccd0;                  // 0.10000002384185791
      F0 = F1 * F0;
      R1 = 0x3f666666;                  // 0.8999999761581421
      F0 = F1 + F0;
      DM(111, I5) = R0;
      R0 = DM(88, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x81c6e3;                   // -> wr_uorg_else_265.
      R0 = DM(111, I5);
      DM(88, I5) = R0;
      JUMP 0x81c6eb;                         // -> wr_uorg_fi_266.
.GLOBAL wr_uorg_else_265.;
wr_uorg_else_265.:
      R0 = R0 - R0;                     // 0.0
      R1 = DM(111, I5);
      F0 = F0 - F1;
      DM(88, I5) = R0;
.GLOBAL wr_uorg_fi_266.;
wr_uorg_fi_266.:
.GLOBAL wr_uorg_else_263.;
wr_uorg_else_263.:
      R0 = DM(88, I5);
      R12 = DM(-47, I5);
      I3 = R12;
      DM(0, I3) = R0;
      R1 = 0x7f800000;
      R2 = R0 AND R1;
      COMP(R2, R1);
      IF NE JUMP 0x81c701;                   // -> wr_uorg_else_267.
      R3 = 0x1;
      DM(-51, I5) = R3;
.GLOBAL wr_uorg_else_267.;
wr_uorg_else_267.:
      R0 = DM(8, I2);
      R1 = 0x3f7fcb92;                  // 0.9991999864578247
      F0 = F0 * F1;
      DM(8, I2) = R0;
      R1 = 0xda24260;                   // 1.0000000031710769e-30
      COMP(F0, F1);
      IF GE JUMP 0x81c713;                   // -> wr_uorg_else_268.
      R0 = R0 - R0;                     // 0.0
      DM(8, I2) = R0;
.GLOBAL wr_uorg_else_268.;
wr_uorg_else_268.:
      R13 = DM(-48, I5);
      R12 = 0x4;
      R13 = R12 + R13;
      DM(-48, I5) = R13;
      R13 = DM(-47, I5);
      R13 = R12 + R13;
      DM(-47, I5) = R13;
      R13 = DM(38, I5);
      R13 = R12 + R13;
      DM(38, I5) = R13;
      R0 = DM(-50, I5);
      R0 = R0 - 1;
      DM(-50, I5) = R0;
      IF NE JUMP 0x81c348;                   // -> wr_uorg_loop_238.
      R0 = DM(7, I2);
      R1 = 0x3a2ec33e;                  // 0.0006666666595265269
      F0 = F0 + F1;
      DM(7, I2) = R0;
      R0 = DM(-51, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81c75d;                   // -> wr_uorg_else_269.
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x254a60;
      R12 = R11 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      I4 = R0;                          // the slot's buffer
      R5 = R5 - R5;                     // 0.0
      R10 = 0x20;
.GLOBAL wr_uorg_loop_270.;
wr_uorg_loop_270.:
      DM(I4, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP 0x81c751;                   // -> wr_uorg_loop_270.
      R0 = R0 - R0;                     // 0
      DM(0, I2) = R0;
      DM(2, I2) = R0;
      DM(5, I2) = R0;
.GLOBAL wr_uorg_else_269.;
wr_uorg_else_269.:
      R9 = DM(0x26fc04);
      R12 = 0x110;
      R12 = R9 * R12 (SSI);
      R11 = -0x70000000;
      R12 = R11 + R12;
      I2 = R12;                         // this slot's ORGAN voice (area 0)
      I1 = R12;
      R12 = -0x6efffcbc;
      I4 = R12;
      R10 = 0x21;
      R11 = 0x1;
.GLOBAL wr_uorg_loop_271.;
wr_uorg_loop_271.:
      R0 = DM(I4, M6);
      R13 = DM(I4, M6);
      DM(I1, M6) = F0;
      R10 = R10 - R11, DM(I1, M6) = R13;
      IF NE JUMP 0x81c776;                   // -> wr_uorg_loop_271.
      I12 = DM(-64, I5);
      JUMP (M14, I12);
.GLOBAL wr_uorg_rt_o_rank.;
wr_uorg_rt_o_rank.:
      DM(-63, I5) = I12;                // the return address, in its own word
      R0 = DM(7, I2);
      R1 = DM(23, I0);
      F0 = F0 - F1;
      DM(30, I5) = R0;
      R0 = DM(18, I5);
      R1 = DM(52, I5);
      F0 = F0 * F1;
      DM(42, I5) = R0;
      R0 = DM(29, I5);
      R1 = 0x3b03126f;                  // 0.0020000000949949026
      COMP(F0, F1);
      IF LT JUMP 0x81c983;                   // -> wr_uorg_else_272.
      R0 = DM(30, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GT JUMP 0x81c7a9;                   // -> wr_uorg_else_273.
      R0 = R0 - R0;                     // 0.0
      DM(31, I5) = R0;
      JUMP 0x81c7ca;                         // -> wr_uorg_fi_274.
.GLOBAL wr_uorg_else_273.;
wr_uorg_else_273.:
      R0 = DM(42, I5);
      I12 = 0x81c7b0;                        // return address - 1: wr_uorg_ret_275. - 1
      JUMP 0x81ca8a;                         // -> wr_uorg_sub_recip.
.GLOBAL wr_uorg_ret_275.;
wr_uorg_ret_275.:
      R1 = DM(30, I5);
      R2 = -0x40800000;                 // -1.0
      F1 = F1 * F2;
      F0 = F1 * F0;
      R1 = 0x3fb8aa3b;                  // 1.4426950216293335
      F0 = F0 * F1;
      I12 = 0x81c7c2;                        // return address - 1: wr_uorg_ret_276. - 1
      JUMP 0x81c99f;                         // -> wr_uorg_sub_o_exp2.
.GLOBAL wr_uorg_ret_276.;
wr_uorg_ret_276.:
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 - F0;
      DM(31, I5) = R0;
.GLOBAL wr_uorg_fi_274.;
wr_uorg_fi_274.:
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(31, I5);
      F0 = F0 - F1;
      R1 = 0x41900000;                  // 18.0
      F0 = F0 * F1;
      R1 = DM(31, I0);
      F0 = F1 - F0;
      R1 = DM(28, I5);
      R2 = 0x40400000;                  // 3.0
      F1 = F1 * F2;
      F0 = F0 + F1;
      R1 = DM(27, I5);
      R2 = 0x40c00000;                  // 6.0
      F1 = F1 * F2;
      F0 = F0 + F1;
      R1 = DM(54, I5);
      F0 = F0 + F1;
      R1 = DM(57, I5);
      F0 = F0 + F1;
      DM(32, I5) = R0;
      R1 = 0x3a5a740e;                  // 0.0008333333535119891
      F0 = F0 * F1;
      I12 = 0x81c7f7;                        // return address - 1: wr_uorg_ret_277. - 1
      JUMP 0x81c99f;                         // -> wr_uorg_sub_o_exp2.
.GLOBAL wr_uorg_ret_277.;
wr_uorg_ret_277.:
      R1 = DM(4, I2);
      R2 = DM(53, I5);
      F1 = F1 * F2;
      F0 = F1 * F0;
      DM(33, I5) = R0;
      R1 = 0x46a8c000;                  // 21600.0
      COMP(F0, F1);
      IF GT JUMP 0x81c983;                   // -> wr_uorg_else_278.
      R0 = DM(27, I5);
      R1 = 0x3e6147ae;                  // 0.2199999988079071
      F0 = F0 * F1;
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 + F0;
      R1 = DM(28, I5);
      R2 = 0x3cf5c28f;                  // 0.029999999329447746
      F1 = F1 * F2;
      F0 = F0 + F1;
      R1 = DM(29, I5);
      R2 = DM(31, I5);
      F1 = F1 * F2;
      F0 = F1 * F0;
      DM(36, I5) = R0;
      R0 = DM(33, I5);
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      R1 = 0x43800000;                  // 256.0
      F0 = F0 * F1;
      DM(37, I5) = R0;
      R0 = DM(33, I5);
      I12 = 0x81c836;                        // return address - 1: wr_uorg_ret_279. - 1
      JUMP 0x81ca8a;                         // -> wr_uorg_sub_recip.
.GLOBAL wr_uorg_ret_279.;
wr_uorg_ret_279.:
      R1 = 0x46a8c000;                  // 21600.0
      F0 = F1 * F0;
      DM(34, I5) = R0;
      R1 = 0x41c00000;                  // 24.0
      COMP(F0, F1);
      IF LT JUMP 0x81c84b;                   // -> wr_uorg_else_280.
      R0 = R0 - R0;                     // 0.0
      DM(35, I5) = R0;
      JUMP 0x81c890;                         // -> wr_uorg_fi_281.
.GLOBAL wr_uorg_else_280.;
wr_uorg_else_280.:
      R0 = DM(34, I5);
      R1 = 0x40800000;                  // 4.0
      COMP(F0, F1);
      IF LT JUMP 0x81c863;                   // -> wr_uorg_else_282.
      R0 = 0x41c00000;                  // 24.0
      R1 = DM(34, I5);
      F0 = F0 - F1;
      R1 = 0x3d4ccccd;                  // 0.05000000074505806
      F0 = F0 * F1;
      DM(35, I5) = R0;
      JUMP 0x81c890;                         // -> wr_uorg_fi_283.
.GLOBAL wr_uorg_else_282.;
wr_uorg_else_282.:
      R0 = 0x40800000;                  // 4.0
      R1 = DM(34, I5);
      F0 = F0 - F1;
      R1 = 0x3eaaaaab;                  // 0.3333333432674408
      F0 = F0 * F1;
      DM(41, I5) = R0;
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x81c885;                   // -> wr_uorg_else_284.
      R0 = DM(41, I5);
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF LT JUMP 0x81c882;                   // -> wr_uorg_else_285.
      R0 = 0x3f800000;                  // 1.0
      DM(41, I5) = R0;
.GLOBAL wr_uorg_else_285.;
wr_uorg_else_285.:
      JUMP 0x81c888;                         // -> wr_uorg_fi_286.
.GLOBAL wr_uorg_else_284.;
wr_uorg_else_284.:
      R0 = R0 - R0;                     // 0.0
      DM(41, I5) = R0;
.GLOBAL wr_uorg_fi_286.;
wr_uorg_fi_286.:
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(41, I5);
      F0 = F0 + F1;
      DM(35, I5) = R0;
.GLOBAL wr_uorg_fi_283.;
wr_uorg_fi_283.:
.GLOBAL wr_uorg_fi_281.;
wr_uorg_fi_281.:
      R0 = DM(25, I5);
      R1 = DM(29, I5);
      F0 = F0 + F1;
      DM(25, I5) = R0;
      R0 = DM(26, I5);
      R1 = DM(31, I5);
      F0 = F0 + F1;
      DM(26, I5) = R0;
      R0 = DM(-52, I5);
      R12 = 0x1;
      R0 = R12 + R0;
      DM(-52, I5) = R0;
      R0 = R0 - R0;                     // 0
      DM(38, I5) = R0;
      R0 = DM(35, I5);
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF LT JUMP 0x81c8b6;                   // -> wr_uorg_else_287.
      R0 = 0x1;
      DM(38, I5) = R0;
.GLOBAL wr_uorg_else_287.;
wr_uorg_else_287.:
      R0 = DM(38, I5);
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      R1 = DM(35, I5);
      F0 = F1 - F0;
      DM(35, I5) = R0;
      R0 = DM(-53, I5);
      R12 = 0x4;
      R0 = MIN(R0, R12);
      R12 = R12 - R12;                  // 0
      R0 = MAX(R0, R12);
      R1 = LSHIFT R0 BY 1;
      R12 = PASS R1;
      R0 = R12 + R0;
      R1 = DM(38, I5);
      R12 = PASS R1;
      R0 = R12 + R0;
      R0 = LSHIFT R0 BY 10;
      R12 = -0x6e000000;
      R8 = R12 + R0;
      R12 = 0x400;
      R9 = R8 + R12;
      R0 = DM(15, I0);
      R1 = DM(37, I5);
      R2 = DM(36, I5);
      R3 = DM(35, I5);
      R4 = 0x3a83126f;                  // 0.0010000000474974513
      COMP(F3, F4);
      IF LE JUMP 0x81c943;                   // -> wr_uorg_else_288.
      R12 = -0x6efffd3c;
      I4 = R12;
      R10 = 0x20;
.GLOBAL wr_uorg_loop_289.;
wr_uorg_loop_289.:
      F0 = F0 + F1;
      R4 = 0x43800000;                  // 256.0
      COMP(F0, F4);
      IF LT JUMP 0x81c900;                   // -> wr_uorg_else_290.
      F0 = F0 - F4;
.GLOBAL wr_uorg_else_290.;
wr_uorg_else_290.:
      R12 = TRUNC F0;
      R13 = 0xff;
      R12 = R12 AND R13;
      R13 = R13 - R13;                  // 0
      F4 = FLOAT R12 BY R13;
      F4 = F0 - F4;
      R13 = 0x1;
      R13 = R13 + R12;
      R14 = 0xff;
      R13 = R13 AND R14;
      R12 = LSHIFT R12 BY 2;
      R13 = LSHIFT R13 BY 2;
      R14 = R8 + R12;
      I1 = R14;
      R5 = DM(0, I1);
      R14 = R8 + R13;
      I1 = R14;
      R6 = DM(0, I1);
      F6 = F6 - F5;
      F6 = F6 * F4;
      F5 = F5 + F6;
      R14 = R9 + R12;
      I1 = R14;
      R6 = DM(0, I1);
      R14 = R9 + R13;
      I1 = R14;
      R7 = DM(0, I1);
      F7 = F7 - F6;
      F7 = F7 * F4;
      F6 = F6 + F7;
      F6 = F6 - F5;
      F6 = F6 * F3;
      F5 = F5 + F6;
      F5 = F5 * F2;
      R6 = DM(0, I4);
      F6 = F6 + F5;
      DM(I4, M6) = F6;
      R10 = R10 - 1;
      IF NE JUMP 0x81c8f7;                   // -> wr_uorg_loop_289.
      JUMP 0x81c981;                         // -> wr_uorg_fi_291.
.GLOBAL wr_uorg_else_288.;
wr_uorg_else_288.:
      R15 = 0x43800000;                 // 256.0
      R7 = 0xff;
      R3 = R3 - R3;                     // 0
      R12 = -0x6efffd3c;
      I1 = R12;
      R10 = 0x20;
      R11 = 0x1;
.GLOBAL wr_uorg_loop_292.;
wr_uorg_loop_292.:
      F0 = F0 + F1;
      COMP(F0, F15);
      IF LT JUMP 0x81c958;                   // -> wr_uorg_else_293.
      F0 = F0 - F15;
.GLOBAL wr_uorg_else_293.;
wr_uorg_else_293.:
      R12 = TRUNC F0;
      R12 = R12 AND R7;
      F4 = FLOAT R12 BY R3;
      F4 = F0 - F4;
      R13 = R11 + R12;
      R13 = R13 AND R7;
      R12 = LSHIFT R12 BY 2;
      R13 = LSHIFT R13 BY 2;
      R14 = R8 + R12;
      I4 = R14;
      R5 = DM(0, I4);
      R14 = R8 + R13;
      I4 = R14;
      R6 = DM(0, I4);
      F6 = F6 - F5;
      R13 = DM(0, I1);
      F6 = F6 * F4;
      F5 = F5 + F6;
      F5 = F5 * F2;
      F13 = F13 + F5;
      R10 = R10 - R11, DM(I1, M6) = R13;
      IF NE JUMP 0x81c952;                   // -> wr_uorg_loop_292.
.GLOBAL wr_uorg_fi_291.;
wr_uorg_fi_291.:
      DM(15, I0) = R0;
.GLOBAL wr_uorg_else_278.;
wr_uorg_else_278.:
.GLOBAL wr_uorg_else_272.;
wr_uorg_else_272.:
      I12 = DM(-63, I5);
      JUMP (M14, I12);
.GLOBAL wr_uorg_sub_half.;
wr_uorg_sub_half.:
      R12 = 0x2;
      R1 = R0 AND R12;
      R12 = -0x4;
      R0 = R0 AND R12;
      I1 = R0;
      R0 = DM(0, I1);
      R1 = PASS R1;
      IF EQ JUMP 0x81c999;                   // -> wr_uorg_else_294.
      R0 = LSHIFT R0 BY -16;
.GLOBAL wr_uorg_else_294.;
wr_uorg_else_294.:
      R12 = 0xffff;
      R0 = R0 AND R12;
      JUMP (M14, I12);
.GLOBAL wr_uorg_sub_o_exp2.;
wr_uorg_sub_o_exp2.:
      F15 = PASS F0;
      R12 = -0x3d040000;                // -126.0
      COMP(F15, F12);
      IF GE JUMP 0x81c9ac;                   // -> wr_uorg_else_295.
      R15 = R15 - R15;                  // 0.0
      JUMP 0x81c9eb;                         // -> wr_uorg_fi_296.
.GLOBAL wr_uorg_else_295.;
wr_uorg_else_295.:
      R12 = 0x42fe0000;                 // 127.0
      F15 = MIN(F15, F12);
      R13 = TRUNC F15;
      R12 = R12 - R12;                  // 0
      F14 = FLOAT R13 BY R12;
      COMP(F15, F14);
      IF GE JUMP 0x81c9c1;                   // -> wr_uorg_else_297.
      R12 = 0x3f800000;                 // 1.0
      F14 = F14 - F12;
      R12 = 0x1;
      R13 = R13 - R12;
.GLOBAL wr_uorg_else_297.;
wr_uorg_else_297.:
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
.GLOBAL wr_uorg_fi_296.;
wr_uorg_fi_296.:
      F0 = PASS F15;
      JUMP (M14, I12);
.GLOBAL wr_uorg_sub_obi.;
wr_uorg_sub_obi.:
      F15 = PASS F0;
      R15 = DM(6, I2);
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
      DM(6, I2) = R15;
      R12 = -0x1f;
      F15 = FLOAT R15 BY R12;
      F0 = PASS F15;
      JUMP (M14, I12);
.GLOBAL wr_uorg_sub_o_sint.;
wr_uorg_sub_o_sint.:
      F15 = PASS F0;
      R12 = 0x3f000000;                 // 0.5
      F14 = F15 + F12;
      R12 = TRUNC F14;
      R13 = R13 - R13;                  // 0
      F13 = FLOAT R12 BY R13;
      COMP(F14, F13);
      IF GE JUMP 0x81ca26;                   // -> wr_uorg_else_298.
      R12 = 0x3f800000;                 // 1.0
      F13 = F13 - F12;
.GLOBAL wr_uorg_else_298.;
wr_uorg_else_298.:
      F15 = F15 - F13;
      R12 = 0x3e800000;                 // 0.25
      COMP(F15, F12);
      IF LE JUMP 0x81ca36;                   // -> wr_uorg_else_299.
      R12 = 0x3f000000;                 // 0.5
      F15 = F12 - F15;
      JUMP 0x81ca42;                         // -> wr_uorg_fi_300.
.GLOBAL wr_uorg_else_299.;
wr_uorg_else_299.:
      R12 = -0x41800000;                // -0.25
      COMP(F15, F12);
      IF GE JUMP 0x81ca42;                   // -> wr_uorg_else_301.
      R12 = -0x41000000;                // -0.5
      F15 = F12 - F15;
.GLOBAL wr_uorg_else_301.;
wr_uorg_else_301.:
.GLOBAL wr_uorg_fi_300.;
wr_uorg_fi_300.:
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
.GLOBAL wr_uorg_sub_ojb.;
wr_uorg_sub_ojb.:
      F15 = PASS F0;
      R15 = DM(53, I2);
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
      DM(53, I2) = R15;
      R12 = -0x1f;
      F15 = FLOAT R15 BY R12;
      F0 = PASS F15;
      JUMP (M14, I12);
.GLOBAL wr_uorg_sub_recip.;
wr_uorg_sub_recip.:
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
.GLOBAL wr_uorg_sub_o_sqrt.;
wr_uorg_sub_o_sqrt.:
      F15 = PASS F0;
      R12 = R12 - R12;                  // 0.0
      COMP(F15, F12);
      IF GT JUMP 0x81cab4;                   // -> wr_uorg_else_302.
      R15 = R15 - R15;                  // 0.0
      JUMP 0x81cb26;                         // -> wr_uorg_fi_303.
.GLOBAL wr_uorg_else_302.;
wr_uorg_else_302.:
      DM(48, I5) = R15;
      R14 = LSHIFT R15 BY -1;
      R12 = 0x1fbd1df5;
      R14 = R12 + R14;
      R12 = 0x7ef311c7;
      R13 = R12 - R14;
      F15 = F14 * F13;
      R12 = 0x40000000;                 // 2.0
      F15 = F12 - F15;
      F13 = F13 * F15;
      F15 = F14 * F13;
      F15 = F12 - F15;
      F13 = F13 * F15;
      F15 = F14 * F13;
      F15 = F12 - F15;
      F13 = F13 * F15;
      R15 = DM(48, I5);
      F13 = F15 * F13;
      F13 = F14 + F13;
      R12 = 0x3f000000;                 // 0.5
      F14 = F12 * F13;
      R12 = 0x7ef311c7;
      R13 = R12 - R14;
      F15 = F14 * F13;
      R12 = 0x40000000;                 // 2.0
      F15 = F12 - F15;
      F13 = F13 * F15;
      F15 = F14 * F13;
      F15 = F12 - F15;
      F13 = F13 * F15;
      F15 = F14 * F13;
      F15 = F12 - F15;
      F13 = F13 * F15;
      R15 = DM(48, I5);
      F13 = F15 * F13;
      F13 = F14 + F13;
      R12 = 0x3f000000;                 // 0.5
      F14 = F12 * F13;
      R12 = 0x7ef311c7;
      R13 = R12 - R14;
      F15 = F14 * F13;
      R12 = 0x40000000;                 // 2.0
      F15 = F12 - F15;
      F13 = F13 * F15;
      F15 = F14 * F13;
      F15 = F12 - F15;
      F13 = F13 * F15;
      F15 = F14 * F13;
      F15 = F12 - F15;
      F13 = F13 * F15;
      R15 = DM(48, I5);
      F13 = F15 * F13;
      F13 = F14 + F13;
      R12 = 0x3f000000;                 // 0.5
      F14 = F12 * F13;
      F15 = PASS F14;
.GLOBAL wr_uorg_fi_303.;
wr_uorg_fi_303.:
      F0 = PASS F15;
      JUMP (M14, I12);
.GLOBAL wr_uorg_sub_o_sinf.;
wr_uorg_sub_o_sinf.:
      F15 = PASS F0;
      R12 = 0x3e22f983;                 // 0.15915493667125702
      F14 = F15 * F12;
      R12 = 0x3f000000;                 // 0.5
      F14 = F14 + F12;
      R12 = TRUNC F14;
      R13 = R13 - R13;                  // 0
      F13 = FLOAT R12 BY R13;
      COMP(F14, F13);
      IF GE JUMP 0x81cb42;                   // -> wr_uorg_else_304.
      R12 = 0x3f800000;                 // 1.0
      F13 = F13 - F12;
.GLOBAL wr_uorg_else_304.;
wr_uorg_else_304.:
      R12 = 0x40c90000;                 // 6.28125
      F14 = F13 * F12;
      F15 = F15 - F14;
      R12 = 0x3afdaa22;                 // 0.0019353071693331003
      F14 = F13 * F12;
      F15 = F15 - F14;
      R12 = 0x3e22f983;                 // 0.15915493667125702
      F15 = F15 * F12;
      R12 = 0x3e800000;                 // 0.25
      COMP(F15, F12);
      IF LE JUMP 0x81cb61;                   // -> wr_uorg_else_305.
      R12 = 0x3f000000;                 // 0.5
      F15 = F12 - F15;
      JUMP 0x81cb6d;                         // -> wr_uorg_fi_306.
.GLOBAL wr_uorg_else_305.;
wr_uorg_else_305.:
      R12 = -0x41800000;                // -0.25
      COMP(F15, F12);
      IF GE JUMP 0x81cb6d;                   // -> wr_uorg_else_307.
      R12 = -0x41000000;                // -0.5
      F15 = F12 - F15;
.GLOBAL wr_uorg_else_307.;
wr_uorg_else_307.:
.GLOBAL wr_uorg_fi_306.;
wr_uorg_fi_306.:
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
.GLOBAL wr_uorg_sub_okb.;
wr_uorg_sub_okb.:
      F15 = PASS F0;
      R15 = DM(50, I2);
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
      DM(50, I2) = R15;
      R12 = -0x1f;
      F15 = FLOAT R15 BY R12;
      F0 = PASS F15;
      JUMP (M14, I12);
