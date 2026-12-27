// u_organ.asm -- RIFT's ORGAN (machine type 37) as a genie unit. RIFT by De-Pattern (DN2-Rift),
// AGPL-3.0 (src/dnfw/rift/NOTICE.md). GENERATED from dnfw.rift.genie (unit); do not edit.

.SECTION/PM seg_pmco;

.GLOBAL wr_rift_u_organ.;
wr_rift_u_organ.:
      R0 = -0x6effff00;
      I5 = R0;                          // the hot scratch's base + WIN words (area 1)
      R0 = DM(0x26fc0c);
      R0 = PASS R0;
      IF EQ JUMP 0x81d022;                   // -> wr_uorg_else_1.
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
      IF EQ JUMP 0x81d04a;                   // -> wr_uorg_else_2.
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
      I12 = 0x81d069;                        // return address - 1: wr_uorg_ret_3. - 1
      JUMP 0x81ebaa;                         // -> wr_uorg_sub_half.
.GLOBAL wr_uorg_ret_3.;
wr_uorg_ret_3.:
      R8 = PASS R0;
      R12 = -0x8;
      F8 = FLOAT R8 BY R12;
      DM(-54, I5) = R8;
      R0 = DM(-55, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81d07e;                   // -> wr_uorg_else_4.
      R0 = R0 - R0;                     // 0
      DM(67, I2) = R0;
      JUMP 0x81d112;                         // -> wr_uorg_fi_5.
.GLOBAL wr_uorg_else_4.;
wr_uorg_else_4.:
      R0 = DM(0, I2);
      R6 = DM(1, I2);
      R0 = R0 OR R6;
      IF EQ JUMP 0x81d112;                   // -> wr_uorg_else_6.
      R0 = DM(67, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x81d0ff;                   // -> wr_uorg_else_7.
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
      IF NE JUMP 0x81d0a2;                   // -> wr_uorg_loop_8.
      R0 = DM(67, I2);
      R6 = LSHIFT R0 BY -30;
      R12 = 0x3fffffff;
      R0 = R0 AND R12;
      R12 = 0x37800000;                 // 1.52587890625e-05
      COMP(F7, F12);
      IF GE JUMP 0x81d0ee;                   // -> wr_uorg_else_9.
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
      IF GT JUMP 0x81d0e7;                   // -> wr_uorg_else_10.
      R11 = 0x1;
      R0 = R11 + R0;
      R6 = PASS R6;
      IF EQ JUMP 0x81d0e4;                   // -> wr_uorg_else_11.
      R0 = 0x1;
.GLOBAL wr_uorg_else_11.;
wr_uorg_else_11.:
      JUMP 0x81d0eb;                         // -> wr_uorg_fi_12.
.GLOBAL wr_uorg_else_10.;
wr_uorg_else_10.:
      R11 = 0x20;
      R0 = R11 + R0;
.GLOBAL wr_uorg_fi_12.;
wr_uorg_fi_12.:
      JUMP 0x81d0f0;                         // -> wr_uorg_fi_13.
.GLOBAL wr_uorg_else_9.;
wr_uorg_else_9.:
      R0 = 0x1;
.GLOBAL wr_uorg_fi_13.;
wr_uorg_fi_13.:
      DM(67, I2) = R0;
      R12 = 0x800;
      COMP(R0, R12);
      IF LE JUMP 0x81d0fc;                   // -> wr_uorg_else_14.
      R0 = R0 - R0;                     // 0
      DM(0, I2) = R0;
.GLOBAL wr_uorg_else_14.;
wr_uorg_else_14.:
      JUMP 0x81d112;                         // -> wr_uorg_fi_15.
.GLOBAL wr_uorg_else_7.;
wr_uorg_else_7.:
      R10 = DM(0x26fc04);
      R0 = 0x1;
      R0 = LSHIFT R0 BY R10;
      R11 = DM(0x25c4b0);
      R0 = R0 AND R11;
      IF EQ JUMP 0x81d112;                   // -> wr_uorg_else_16.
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
      IF EQ JUMP 0x81d11d;                   // -> wr_uorg_else_17.
      R0 = R0 - R0;                     // 0
      DM(0, I2) = R0;
.GLOBAL wr_uorg_else_17.;
wr_uorg_else_17.:
      R0 = DM(1, I2);
      R1 = 0x1;
      COMP(R0, R1);
      IF EQ JUMP 0x81d128;                   // -> wr_uorg_else_18.
      R0 = R0 - R0;                     // 0
      DM(1, I2) = R0;
.GLOBAL wr_uorg_else_18.;
wr_uorg_else_18.:
      R0 = DM(2, I2);
      R1 = 0x1;
      COMP(R0, R1);
      IF EQ JUMP 0x81d133;                   // -> wr_uorg_else_19.
      R0 = R0 - R0;                     // 0
      DM(2, I2) = R0;
.GLOBAL wr_uorg_else_19.;
wr_uorg_else_19.:
      R0 = DM(5, I2);
      R1 = 0x4f524721;
      COMP(R0, R1);
      IF EQ JUMP 0x81d141;                   // -> wr_uorg_else_20.
      R0 = R0 - R0;                     // 0
      DM(0, I2) = R0;
      DM(2, I2) = R0;
.GLOBAL wr_uorg_else_20.;
wr_uorg_else_20.:
      R0 = DM(-55, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81d184;                   // -> wr_uorg_else_21.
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
      I12 = 0x81d16a;                        // return address - 1: wr_uorg_ret_22. - 1
      JUMP 0x81ebaa;                         // -> wr_uorg_sub_half.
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
      IF EQ JUMP 0x81d3f0;                   // -> wr_uorg_else_23.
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
      R1 = LSHIFT R0 BY 2;
      R8 = PASS R0;
      R1 = R8 + R1;
      R1 = LSHIFT R1 BY -7;
      R12 = 0x4;
      R1 = MIN(R1, R12);
      DM(-53, I5) = R1;
      R8 = R8 - R8;                     // 0
      F0 = FLOAT R0;
      DM(-14, I5) = R0;
      R0 = DM(-7, I0);
      R0 = LSHIFT R0 BY R6;
      R0 = R0 AND R4;
      R0 = MIN(R0, R5);
      F0 = FLOAT R0;
      DM(-13, I5) = R0;
      R0 = DM(-4, I0);
      R0 = LSHIFT R0 BY R6;
      R0 = R0 AND R4;
      R0 = MIN(R0, R5);
      F0 = FLOAT R0;
      DM(-12, I5) = R0;
      R0 = DM(-2, I1);
      R0 = LSHIFT R0 BY R7;
      R0 = R0 AND R4;
      R0 = MIN(R0, R5);
      F0 = FLOAT R0;
      DM(-11, I5) = R0;
      R0 = DM(-2, I0);
      R0 = LSHIFT R0 BY R6;
      R0 = R0 AND R4;
      R0 = MIN(R0, R5);
      F0 = FLOAT R0;
      DM(-10, I5) = R0;
      R0 = DM(-3, I0);
      R0 = LSHIFT R0 BY R6;
      R0 = R0 AND R4;
      R0 = MIN(R0, R5);
      F0 = FLOAT R0;
      DM(-9, I5) = R0;
      R0 = DM(-1, I0);
      R0 = LSHIFT R0 BY R6;
      R0 = R0 AND R4;
      R0 = MIN(R0, R5);
      F0 = FLOAT R0;
      DM(-8, I5) = R0;
      R0 = DM(0, I1);
      R0 = LSHIFT R0 BY R7;
      R0 = R0 AND R4;
      R0 = MIN(R0, R5);
      F0 = FLOAT R0;
      DM(-7, I5) = R0;
      R0 = DM(-1, I1);
      R0 = LSHIFT R0 BY R7;
      R0 = R0 AND R4;
      R0 = MIN(R0, R5);
      F0 = FLOAT R0;
      DM(-6, I5) = R0;
      R0 = DM(1, I1);
      R0 = LSHIFT R0 BY R7;
      R0 = R0 AND R4;
      R0 = MIN(R0, R5);
      F0 = FLOAT R0;
      DM(-5, I5) = R0;
      R0 = DM(0, I0);
      R0 = LSHIFT R0 BY R6;
      R0 = R0 AND R4;
      R0 = MIN(R0, R5);
      F0 = FLOAT R0;
      DM(-4, I5) = R0;
      R0 = DM(7, I0);
      R0 = LSHIFT R0 BY R6;
      R0 = R0 AND R4;
      R0 = MIN(R0, R5);
      F0 = FLOAT R0;
      DM(-3, I5) = R0;
      R0 = DM(7, I1);
      R0 = LSHIFT R0 BY R7;
      R0 = R0 AND R4;
      R0 = MIN(R0, R5);
      F0 = FLOAT R0;
      DM(-2, I5) = R0;
      R0 = DM(8, I0);
      R0 = LSHIFT R0 BY R6;
      R0 = R0 AND R4;
      R0 = MIN(R0, R5);
      F0 = FLOAT R0;
      DM(-1, I5) = R0;
      R0 = DM(3, I0);
      R0 = LSHIFT R0 BY R6;
      R0 = R0 AND R4;
      R0 = MIN(R0, R5);
      F0 = FLOAT R0;
      DM(0, I5) = R0;
      R0 = DM(3, I1);
      R0 = LSHIFT R0 BY R7;
      R0 = R0 AND R4;
      R0 = MIN(R0, R5);
      F0 = FLOAT R0;
      DM(1, I5) = R0;
      R0 = DM(4, I0);
      R0 = LSHIFT R0 BY R6;
      R0 = R0 AND R4;
      R0 = MIN(R0, R5);
      R1 = 0x40;
      R1 = R0 XOR R1;
      R8 = R8 OR R1;
      F0 = FLOAT R0;
      DM(2, I5) = R0;
      R0 = DM(4, I1);
      R0 = LSHIFT R0 BY R7;
      R0 = R0 AND R4;
      R0 = MIN(R0, R5);
      R1 = 0x40;
      R1 = R0 XOR R1;
      R8 = R8 OR R1;
      F0 = FLOAT R0;
      DM(3, I5) = R0;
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
      R1 = R1 - R1;                     // 0
      R1 = R0 XOR R1;
      R8 = R8 OR R1;
      F0 = FLOAT R0;
      DM(4, I5) = R0;
      R0 = DM(2, I0);
      R0 = LSHIFT R0 BY R6;
      R0 = R0 AND R4;
      R0 = MIN(R0, R5);
      R1 = 0x40;
      R1 = R0 XOR R1;
      R8 = R8 OR R1;
      F0 = FLOAT R0;
      DM(5, I5) = R0;
      R0 = DM(5, I0);
      R0 = LSHIFT R0 BY R6;
      R0 = R0 AND R4;
      R0 = MIN(R0, R5);
      R1 = 0x40;
      R1 = R0 XOR R1;
      R8 = R8 OR R1;
      F0 = FLOAT R0;
      DM(6, I5) = R0;
      R0 = DM(5, I1);
      R0 = LSHIFT R0 BY R7;
      R0 = R0 AND R4;
      R0 = MIN(R0, R5);
      R1 = 0x40;
      R1 = R0 XOR R1;
      R8 = R8 OR R1;
      F0 = FLOAT R0;
      DM(7, I5) = R0;
      R0 = DM(6, I0);
      R0 = LSHIFT R0 BY R6;
      R0 = R0 AND R4;
      R0 = MIN(R0, R5);
      R1 = 0x40;
      R1 = R0 XOR R1;
      R8 = R8 OR R1;
      F0 = FLOAT R0;
      DM(8, I5) = R0;
      R0 = DM(6, I1);
      R0 = LSHIFT R0 BY R7;
      R0 = R0 AND R4;
      R0 = MIN(R0, R5);
      R1 = 0x40;
      R1 = R0 XOR R1;
      R8 = R8 OR R1;
      F0 = FLOAT R0;
      DM(9, I5) = R0;
      R0 = DM(2, I1);
      R0 = LSHIFT R0 BY R7;
      R0 = R0 AND R4;
      R0 = MIN(R0, R5);
      R1 = 0x40;
      R1 = R0 XOR R1;
      R8 = R8 OR R1;
      F0 = FLOAT R0;
      DM(10, I5) = R0;
      R0 = DM(-8, I1);
      R0 = LSHIFT R0 BY R7;
      R0 = R0 AND R4;
      R12 = 0x64;
      R0 = MIN(R0, R12);
      F0 = FLOAT R0;
      R12 = 0x3fa28f5c;
      F0 = F0 * F12;
      R12 = 0x3f008312;                 // 0.5019999742507935
      F0 = F0 + F12;
      R0 = TRUNC F0;
      R1 = 0x40;
      R1 = R0 XOR R1;
      R8 = R8 OR R1;
      F0 = FLOAT R0;
      DM(11, I5) = R0;
      R0 = DM(-5, I1);
      R0 = LSHIFT R0 BY R7;
      R0 = R0 AND R4;
      R12 = 0x64;
      R0 = MIN(R0, R12);
      F0 = FLOAT R0;
      R12 = 0x3fa28f5c;
      F0 = F0 * F12;
      R12 = 0x3f008312;                 // 0.5019999742507935
      F0 = F0 + F12;
      R0 = TRUNC F0;
      R1 = 0x40;
      R1 = R0 XOR R1;
      R8 = R8 OR R1;
      F0 = FLOAT R0;
      DM(12, I5) = R0;
      R0 = DM(-5, I0);
      R0 = LSHIFT R0 BY R6;
      R0 = R0 AND R4;
      R12 = 0x64;
      R0 = MIN(R0, R12);
      F0 = FLOAT R0;
      R12 = 0x3fa28f5c;
      F0 = F0 * F12;
      R12 = 0x3f008312;                 // 0.5019999742507935
      F0 = F0 + F12;
      R0 = TRUNC F0;
      R1 = 0x40;
      R1 = R0 XOR R1;
      R8 = R8 OR R1;
      F0 = FLOAT R0;
      DM(13, I5) = R0;
      R0 = DM(-8, I0);
      R0 = LSHIFT R0 BY R6;
      R0 = R0 AND R4;
      R12 = 0x64;
      R0 = MIN(R0, R12);
      F0 = FLOAT R0;
      R12 = 0x3fa28f5c;
      F0 = F0 * F12;
      R12 = 0x3f008312;                 // 0.5019999742507935
      F0 = F0 + F12;
      R0 = TRUNC F0;
      R1 = 0x40;
      R1 = R0 XOR R1;
      R8 = R8 OR R1;
      F0 = FLOAT R0;
      DM(14, I5) = R0;
      R0 = DM(9, I0);
      R0 = LSHIFT R0 BY R6;
      R0 = R0 AND R4;
      R0 = MIN(R0, R5);
      R1 = R1 - R1;                     // 0
      R1 = R0 XOR R1;
      R8 = R8 OR R1;
      F0 = FLOAT R0;
      DM(15, I5) = R0;
      R0 = DM(9, I1);
      R0 = LSHIFT R0 BY R7;
      R0 = R0 AND R4;
      R0 = MIN(R0, R5);
      R1 = R1 - R1;                     // 0
      R1 = R0 XOR R1;
      R8 = R8 OR R1;
      F0 = FLOAT R0;
      DM(16, I5) = R0;
      R0 = DM(10, I0);
      R0 = LSHIFT R0 BY R6;
      R0 = R0 AND R4;
      R0 = MIN(R0, R5);
      R1 = R1 - R1;                     // 0
      R1 = R0 XOR R1;
      R8 = R8 OR R1;
      F0 = FLOAT R0;
      DM(17, I5) = R0;
      R8 = PASS R8;
      IF NE JUMP 0x81d3f0;                   // -> wr_uorg_else_24.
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
.GLOBAL wr_uorg_else_24.;
wr_uorg_else_24.:
.GLOBAL wr_uorg_else_23.;
wr_uorg_else_23.:
      R0 = DM(2, I2);
      R1 = DM(0, I2);
      R0 = R0 AND R1;
      IF EQ JUMP 0x81d40a;                   // -> wr_uorg_else_25.
      R0 = R0 - R0;                     // 0
      DM(2, I2) = R0;
      DM(0, I2) = R0;
      R0 = 0x1;
      DM(55, I5) = R0;
      I12 = 0x81d406;                        // return address - 1: wr_uorg_rret_26. - 1
      JUMP 0x81d758;                         // -> wr_uorg_rt_o_render.
.GLOBAL wr_uorg_rret_26.;
wr_uorg_rret_26.:
      JUMP 0x81d705;                         // -> wr_uorg_fi_27.
.GLOBAL wr_uorg_else_25.;
wr_uorg_else_25.:
      R0 = DM(1, I2);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP 0x81d6da;                   // -> wr_uorg_else_28.
      R9 = DM(0x26fc04);
      R12 = 0x110;
      R12 = R9 * R12 (SSI);
      R11 = -0x70000000;
      R12 = R11 + R12;
      I2 = R12;                         // this slot's ORGAN voice (area 0)
      I4 = R12;
      R12 = -0x6efffcbc;
      I1 = R12;
      R13 = 0x42;
      LCNTR = R13, DO wr_uorg_hwend_29. UNTIL LCE;
      R0 = DM(I4, M6);
.GLOBAL wr_uorg_hwend_29.;
wr_uorg_hwend_29.:
      DM(I1, M6) = F0;
      R12 = -0x6efffcbc;
      I2 = R12;
      R0 = R0 - R0;                     // 0
      DM(1, I2) = R0;
      R0 = DM(3, I2);
      R12 = LSHIFT R0 BY -23;
      R13 = 0xff;
      R12 = R12 AND R13;
      COMP(R12, R13);
      IF NE JUMP 0x81d447;                   // -> wr_uorg_else_30.
      R0 = R0 - R0;                     // 0.0
.GLOBAL wr_uorg_else_30.;
wr_uorg_else_30.:
      DM(41, I5) = R0;
      R1 = 0x428a0000;                  // 69.0
      F0 = F0 - F1;
      R1 = 0x3daaaaab;                  // 0.0833333358168602
      F0 = F0 * F1;
      I12 = 0x81d456;                        // return address - 1: wr_uorg_ret_31. - 1
      JUMP 0x81ebc2;                         // -> wr_uorg_sub_o_exp2.
.GLOBAL wr_uorg_ret_31.;
wr_uorg_ret_31.:
      R1 = 0x43dc0000;                  // 440.0
      F0 = F1 * F0;
      DM(4, I2) = R0;
      R0 = DM(5, I2);
      R1 = 0x4f524721;
      COMP(R0, R1);
      IF EQ JUMP 0x81d4e6;                   // -> wr_uorg_else_32.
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
.GLOBAL wr_uorg_else_32.;
wr_uorg_else_32.:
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
      IF NE JUMP 0x81d509;                   // -> wr_uorg_else_33.
      R9 = DM(0x26fc04);
      R12 = 0x2545f491;
      R0 = R12 + R9;
      R12 = 0x1;
      R0 = R0 OR R12;
      DM(6, I2) = R0;
.GLOBAL wr_uorg_else_33.;
wr_uorg_else_33.:
      R0 = R0 - R0;                     // 0.0
      DM(7, I2) = R0;
      R0 = 0x3f800000;                  // 1.0
      DM(8, I2) = R0;
      I12 = 0x81d516;                        // return address - 1: wr_uorg_ret_34. - 1
      JUMP 0x81ec12;                         // -> wr_uorg_sub_obi.
.GLOBAL wr_uorg_ret_34.;
wr_uorg_ret_34.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      R1 = DM(49, I5);
      F0 = F1 * F0;
      DM(23, I2) = R0;
      I12 = 0x81d527;                        // return address - 1: wr_uorg_ret_35. - 1
      JUMP 0x81ec12;                         // -> wr_uorg_sub_obi.
.GLOBAL wr_uorg_ret_35.;
wr_uorg_ret_35.:
      R1 = DM(50, I5);
      R2 = 0x3f000000;                  // 0.5
      F1 = F1 * F2;
      F0 = F1 * F0;
      DM(31, I2) = R0;
      I12 = 0x81d537;                        // return address - 1: wr_uorg_ret_36. - 1
      JUMP 0x81ec12;                         // -> wr_uorg_sub_obi.
.GLOBAL wr_uorg_ret_36.;
wr_uorg_ret_36.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      DM(15, I2) = R0;
      I12 = 0x81d544;                        // return address - 1: wr_uorg_ret_37. - 1
      JUMP 0x81ec12;                         // -> wr_uorg_sub_obi.
.GLOBAL wr_uorg_ret_37.;
wr_uorg_ret_37.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      R1 = DM(49, I5);
      F0 = F1 * F0;
      DM(24, I2) = R0;
      I12 = 0x81d555;                        // return address - 1: wr_uorg_ret_38. - 1
      JUMP 0x81ec12;                         // -> wr_uorg_sub_obi.
.GLOBAL wr_uorg_ret_38.;
wr_uorg_ret_38.:
      R1 = DM(50, I5);
      R2 = 0x3f000000;                  // 0.5
      F1 = F1 * F2;
      F0 = F1 * F0;
      DM(32, I2) = R0;
      I12 = 0x81d565;                        // return address - 1: wr_uorg_ret_39. - 1
      JUMP 0x81ec12;                         // -> wr_uorg_sub_obi.
.GLOBAL wr_uorg_ret_39.;
wr_uorg_ret_39.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      DM(16, I2) = R0;
      I12 = 0x81d572;                        // return address - 1: wr_uorg_ret_40. - 1
      JUMP 0x81ec12;                         // -> wr_uorg_sub_obi.
.GLOBAL wr_uorg_ret_40.;
wr_uorg_ret_40.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      R1 = DM(49, I5);
      F0 = F1 * F0;
      DM(25, I2) = R0;
      I12 = 0x81d583;                        // return address - 1: wr_uorg_ret_41. - 1
      JUMP 0x81ec12;                         // -> wr_uorg_sub_obi.
.GLOBAL wr_uorg_ret_41.;
wr_uorg_ret_41.:
      R1 = DM(50, I5);
      R2 = 0x3f000000;                  // 0.5
      F1 = F1 * F2;
      F0 = F1 * F0;
      DM(33, I2) = R0;
      I12 = 0x81d593;                        // return address - 1: wr_uorg_ret_42. - 1
      JUMP 0x81ec12;                         // -> wr_uorg_sub_obi.
.GLOBAL wr_uorg_ret_42.;
wr_uorg_ret_42.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      DM(17, I2) = R0;
      I12 = 0x81d5a0;                        // return address - 1: wr_uorg_ret_43. - 1
      JUMP 0x81ec12;                         // -> wr_uorg_sub_obi.
.GLOBAL wr_uorg_ret_43.;
wr_uorg_ret_43.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      R1 = DM(49, I5);
      F0 = F1 * F0;
      DM(26, I2) = R0;
      I12 = 0x81d5b1;                        // return address - 1: wr_uorg_ret_44. - 1
      JUMP 0x81ec12;                         // -> wr_uorg_sub_obi.
.GLOBAL wr_uorg_ret_44.;
wr_uorg_ret_44.:
      R1 = DM(50, I5);
      R2 = 0x3f000000;                  // 0.5
      F1 = F1 * F2;
      F0 = F1 * F0;
      DM(34, I2) = R0;
      I12 = 0x81d5c1;                        // return address - 1: wr_uorg_ret_45. - 1
      JUMP 0x81ec12;                         // -> wr_uorg_sub_obi.
.GLOBAL wr_uorg_ret_45.;
wr_uorg_ret_45.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      DM(18, I2) = R0;
      I12 = 0x81d5ce;                        // return address - 1: wr_uorg_ret_46. - 1
      JUMP 0x81ec12;                         // -> wr_uorg_sub_obi.
.GLOBAL wr_uorg_ret_46.;
wr_uorg_ret_46.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      R1 = DM(49, I5);
      F0 = F1 * F0;
      DM(27, I2) = R0;
      I12 = 0x81d5df;                        // return address - 1: wr_uorg_ret_47. - 1
      JUMP 0x81ec12;                         // -> wr_uorg_sub_obi.
.GLOBAL wr_uorg_ret_47.;
wr_uorg_ret_47.:
      R1 = DM(50, I5);
      R2 = 0x3f000000;                  // 0.5
      F1 = F1 * F2;
      F0 = F1 * F0;
      DM(35, I2) = R0;
      I12 = 0x81d5ef;                        // return address - 1: wr_uorg_ret_48. - 1
      JUMP 0x81ec12;                         // -> wr_uorg_sub_obi.
.GLOBAL wr_uorg_ret_48.;
wr_uorg_ret_48.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      DM(19, I2) = R0;
      I12 = 0x81d5fc;                        // return address - 1: wr_uorg_ret_49. - 1
      JUMP 0x81ec12;                         // -> wr_uorg_sub_obi.
.GLOBAL wr_uorg_ret_49.;
wr_uorg_ret_49.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      R1 = DM(49, I5);
      F0 = F1 * F0;
      DM(28, I2) = R0;
      I12 = 0x81d60d;                        // return address - 1: wr_uorg_ret_50. - 1
      JUMP 0x81ec12;                         // -> wr_uorg_sub_obi.
.GLOBAL wr_uorg_ret_50.;
wr_uorg_ret_50.:
      R1 = DM(50, I5);
      R2 = 0x3f000000;                  // 0.5
      F1 = F1 * F2;
      F0 = F1 * F0;
      DM(36, I2) = R0;
      I12 = 0x81d61d;                        // return address - 1: wr_uorg_ret_51. - 1
      JUMP 0x81ec12;                         // -> wr_uorg_sub_obi.
.GLOBAL wr_uorg_ret_51.;
wr_uorg_ret_51.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      DM(20, I2) = R0;
      I12 = 0x81d62a;                        // return address - 1: wr_uorg_ret_52. - 1
      JUMP 0x81ec12;                         // -> wr_uorg_sub_obi.
.GLOBAL wr_uorg_ret_52.;
wr_uorg_ret_52.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      R1 = DM(49, I5);
      F0 = F1 * F0;
      DM(29, I2) = R0;
      I12 = 0x81d63b;                        // return address - 1: wr_uorg_ret_53. - 1
      JUMP 0x81ec12;                         // -> wr_uorg_sub_obi.
.GLOBAL wr_uorg_ret_53.;
wr_uorg_ret_53.:
      R1 = DM(50, I5);
      R2 = 0x3f000000;                  // 0.5
      F1 = F1 * F2;
      F0 = F1 * F0;
      DM(37, I2) = R0;
      I12 = 0x81d64b;                        // return address - 1: wr_uorg_ret_54. - 1
      JUMP 0x81ec12;                         // -> wr_uorg_sub_obi.
.GLOBAL wr_uorg_ret_54.;
wr_uorg_ret_54.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      DM(21, I2) = R0;
      I12 = 0x81d658;                        // return address - 1: wr_uorg_ret_55. - 1
      JUMP 0x81ec12;                         // -> wr_uorg_sub_obi.
.GLOBAL wr_uorg_ret_55.;
wr_uorg_ret_55.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      R1 = DM(49, I5);
      F0 = F1 * F0;
      DM(30, I2) = R0;
      I12 = 0x81d669;                        // return address - 1: wr_uorg_ret_56. - 1
      JUMP 0x81ec12;                         // -> wr_uorg_sub_obi.
.GLOBAL wr_uorg_ret_56.;
wr_uorg_ret_56.:
      R1 = DM(50, I5);
      R2 = 0x3f000000;                  // 0.5
      F1 = F1 * F2;
      F0 = F1 * F0;
      DM(38, I2) = R0;
      I12 = 0x81d679;                        // return address - 1: wr_uorg_ret_57. - 1
      JUMP 0x81ec12;                         // -> wr_uorg_sub_obi.
.GLOBAL wr_uorg_ret_57.;
wr_uorg_ret_57.:
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      F0 = F0 + F1;
      DM(22, I2) = R0;
      R0 = DM(50, I2);
      R0 = PASS R0;
      IF NE JUMP 0x81d694;                   // -> wr_uorg_else_58.
      R9 = DM(0x26fc04);
      R12 = 0x61b4e803;
      R0 = R12 + R9;
      R12 = 0x1;
      R0 = R0 OR R12;
      DM(50, I2) = R0;
.GLOBAL wr_uorg_else_58.;
wr_uorg_else_58.:
      R0 = DM(53, I2);
      R0 = PASS R0;
      IF NE JUMP 0x81d6a7;                   // -> wr_uorg_else_59.
      R9 = DM(0x26fc04);
      R12 = -0x5b6f8f5a;
      R0 = R12 + R9;
      R12 = 0x1;
      R0 = R0 OR R12;
      DM(53, I2) = R0;
.GLOBAL wr_uorg_else_59.;
wr_uorg_else_59.:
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
      IF LE JUMP 0x81d6cf;                   // -> wr_uorg_else_60.
      R0 = 0x3f800000;                  // 1.0
      DM(48, I2) = R0;
      JUMP 0x81d6d2;                         // -> wr_uorg_fi_61.
.GLOBAL wr_uorg_else_60.;
wr_uorg_else_60.:
      R0 = R0 - R0;                     // 0.0
      DM(48, I2) = R0;
.GLOBAL wr_uorg_fi_61.;
wr_uorg_fi_61.:
      R0 = DM(39, I2);
      DM(40, I2) = R0;
      R0 = 0x1;
      DM(0, I2) = R0;
.GLOBAL wr_uorg_else_28.;
wr_uorg_else_28.:
      R0 = R0 - R0;                     // 0
      DM(55, I5) = R0;
      R0 = DM(0, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x81d6ec;                   // -> wr_uorg_else_62.
      I12 = 0x81d6e8;                        // return address - 1: wr_uorg_rret_63. - 1
      JUMP 0x81d758;                         // -> wr_uorg_rt_o_render.
.GLOBAL wr_uorg_rret_63.;
wr_uorg_rret_63.:
      JUMP 0x81d705;                         // -> wr_uorg_fi_64.
.GLOBAL wr_uorg_else_62.;
wr_uorg_else_62.:
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x254a60;
      R12 = R11 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      I4 = R0;                          // the slot's buffer
      R5 = R5 - R5;                     // 0.0
      R10 = 0x20;
.GLOBAL wr_uorg_loop_65.;
wr_uorg_loop_65.:
      DM(I4, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP 0x81d700;                   // -> wr_uorg_loop_65.
.GLOBAL wr_uorg_fi_64.;
wr_uorg_fi_64.:
.GLOBAL wr_uorg_fi_27.;
wr_uorg_fi_27.:
      R9 = DM(0x26fc04);
      R12 = 0x110;
      R12 = R9 * R12 (SSI);
      R11 = -0x70000000;
      R12 = R11 + R12;
      I2 = R12;                         // this slot's ORGAN voice (area 0)
      R0 = DM(0, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x81d751;                   // -> wr_uorg_else_66.
      R0 = DM(67, I2);
      R0 = PASS R0;
      IF EQ JUMP 0x81d751;                   // -> wr_uorg_else_67.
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
.GLOBAL wr_uorg_loop_68.;
wr_uorg_loop_68.:
      R6 = DM(I1, M6);
      F7 = MAX(F7, F6);
      F6 = F13 - F6;
      F7 = MAX(F7, F6);
      R10 = R10 - 1;
      IF NE JUMP 0x81d735;                   // -> wr_uorg_loop_68.
      R12 = 0x3b800000;                 // 0.00390625
      COMP(F7, F12);
      IF LT JUMP 0x81d751;                   // -> wr_uorg_else_69.
      R0 = DM(67, I2);
      R12 = 0x40000000;
      R0 = R0 OR R12;
      DM(67, I2) = R0;
.GLOBAL wr_uorg_else_69.;
wr_uorg_else_69.:
.GLOBAL wr_uorg_else_67.;
wr_uorg_else_67.:
.GLOBAL wr_uorg_else_66.;
wr_uorg_else_66.:
      R12 = DM(0x26fc08);
      I12 = R12;
      JUMP (M14, I12);                  // back to the RIFT walk
.GLOBAL wr_uorg_rt_o_render.;
wr_uorg_rt_o_render.:
      DM(-64, I5) = I12;                // the return address, in its own word
      R8 = I2;
      R9 = -0x6efffcbc;
      COMP(R8, R9);
      IF EQ JUMP 0x81d788;                   // -> wr_uorg_else_70.
      R9 = DM(0x26fc04);
      R12 = 0x110;
      R12 = R9 * R12 (SSI);
      R11 = -0x70000000;
      R12 = R11 + R12;
      I2 = R12;                         // this slot's ORGAN voice (area 0)
      I4 = R12;
      R12 = -0x6efffcbc;
      I1 = R12;
      R13 = 0x42;
      LCNTR = R13, DO wr_uorg_hwend_71. UNTIL LCE;
      R0 = DM(I4, M6);
.GLOBAL wr_uorg_hwend_71.;
wr_uorg_hwend_71.:
      DM(I1, M6) = F0;
      R12 = -0x6efffcbc;
      I2 = R12;
.GLOBAL wr_uorg_else_70.;
wr_uorg_else_70.:
      R0 = DM(-5, I5);
      R1 = 0x3cfb90bb;                  // 0.030708661302924156
      F0 = F0 * F1;
      I12 = 0x81d793;                        // return address - 1: wr_uorg_ret_72. - 1
      JUMP 0x81ebc2;                         // -> wr_uorg_sub_o_exp2.
.GLOBAL wr_uorg_ret_72.;
wr_uorg_ret_72.:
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
      I12 = 0x81d7c3;                        // return address - 1: wr_uorg_ret_73. - 1
      JUMP 0x81ebc2;                         // -> wr_uorg_sub_o_exp2.
.GLOBAL wr_uorg_ret_73.;
wr_uorg_ret_73.:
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
      I12 = 0x81d7df;                        // return address - 1: wr_uorg_ret_74. - 1
      JUMP 0x81ec12;                         // -> wr_uorg_sub_obi.
.GLOBAL wr_uorg_ret_74.;
wr_uorg_ret_74.:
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
      IF GE JUMP 0x81d822;                   // -> wr_uorg_else_75.
      R12 = 0x3f800000;                 // 1.0
      F14 = F14 - F12;
      R12 = 0x1;
      R13 = R13 - R12;
.GLOBAL wr_uorg_else_75.;
wr_uorg_else_75.:
      F0 = F0 - F14;
      DM(12, I2) = R0;
      I12 = 0x81d82a;                        // return address - 1: wr_uorg_ret_76. - 1
      JUMP 0x81ec35;                         // -> wr_uorg_sub_o_sint.
.GLOBAL wr_uorg_ret_76.;
wr_uorg_ret_76.:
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
      IF LE JUMP 0x81d861;                   // -> wr_uorg_else_77.
      R0 = DM(48, I2);
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF GE JUMP 0x81d85e;                   // -> wr_uorg_else_78.
      R0 = DM(48, I2);
      R1 = 0x3e000000;                  // 0.125
      F0 = F0 + F1;
      DM(48, I2) = R0;
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF LE JUMP 0x81d85e;                   // -> wr_uorg_else_79.
      R0 = 0x3f800000;                  // 1.0
      DM(48, I2) = R0;
.GLOBAL wr_uorg_else_79.;
wr_uorg_else_79.:
.GLOBAL wr_uorg_else_78.;
wr_uorg_else_78.:
      JUMP 0x81d878;                         // -> wr_uorg_fi_80.
.GLOBAL wr_uorg_else_77.;
wr_uorg_else_77.:
      R0 = DM(48, I2);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x81d878;                   // -> wr_uorg_else_81.
      R0 = DM(48, I2);
      R1 = 0x3e000000;                  // 0.125
      F0 = F0 - F1;
      DM(48, I2) = R0;
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GE JUMP 0x81d878;                   // -> wr_uorg_else_82.
      R0 = R0 - R0;                     // 0.0
      DM(48, I2) = R0;
.GLOBAL wr_uorg_else_82.;
wr_uorg_else_82.:
.GLOBAL wr_uorg_else_81.;
wr_uorg_else_81.:
.GLOBAL wr_uorg_fi_80.;
wr_uorg_fi_80.:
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
      IF LE JUMP 0x81d901;                   // -> wr_uorg_else_83.
      R0 = DM(9, I5);
      R1 = 0x3ce4fd2d;                  // 0.027952754870057106
      F0 = F0 * F1;
      I12 = 0x81d897;                        // return address - 1: wr_uorg_ret_84. - 1
      JUMP 0x81ebc2;                         // -> wr_uorg_sub_o_exp2.
.GLOBAL wr_uorg_ret_84.;
wr_uorg_ret_84.:
      R1 = 0x3f19999a;                  // 0.6000000238418579
      F0 = F1 * F0;
      DM(58, I5) = R0;
      R0 = DM(46, I2);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GT JUMP 0x81d8ad;                   // -> wr_uorg_else_85.
      R0 = DM(58, I5);
      DM(46, I2) = R0;
      JUMP 0x81d8c0;                         // -> wr_uorg_fi_86.
.GLOBAL wr_uorg_else_85.;
wr_uorg_else_85.:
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
.GLOBAL wr_uorg_fi_86.;
wr_uorg_fi_86.:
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
      IF GE JUMP 0x81d8e0;                   // -> wr_uorg_else_87.
      R12 = 0x3f800000;                 // 1.0
      F14 = F14 - F12;
      R12 = 0x1;
      R13 = R13 - R12;
.GLOBAL wr_uorg_else_87.;
wr_uorg_else_87.:
      F0 = F0 - F14;
      DM(45, I2) = R0;
      I12 = 0x81d8e8;                        // return address - 1: wr_uorg_ret_88. - 1
      JUMP 0x81ec35;                         // -> wr_uorg_sub_o_sint.
.GLOBAL wr_uorg_ret_88.;
wr_uorg_ret_88.:
      DM(49, I2) = R0;
      R0 = DM(45, I2);
      R1 = 0x3e800000;                  // 0.25
      F0 = F0 + F1;
      I12 = 0x81d8f6;                        // return address - 1: wr_uorg_ret_89. - 1
      JUMP 0x81ec35;                         // -> wr_uorg_sub_o_sint.
.GLOBAL wr_uorg_ret_89.;
wr_uorg_ret_89.:
      R1 = DM(56, I5);
      R2 = 0x41000000;                  // 8.0
      F1 = F1 * F2;
      F0 = F1 * F0;
      DM(57, I5) = R0;
.GLOBAL wr_uorg_else_83.;
wr_uorg_else_83.:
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
      IF GE JUMP 0x81d932;                   // -> wr_uorg_else_90.
      R0 = R0 - R0;                     // 0.0
      DM(58, I5) = R0;
      JUMP 0x81d940;                         // -> wr_uorg_fi_91.
.GLOBAL wr_uorg_else_90.;
wr_uorg_else_90.:
      R0 = DM(58, I5);
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF LE JUMP 0x81d940;                   // -> wr_uorg_else_92.
      R0 = 0x3f800000;                  // 1.0
      DM(58, I5) = R0;
.GLOBAL wr_uorg_else_92.;
wr_uorg_else_92.:
.GLOBAL wr_uorg_fi_91.;
wr_uorg_fi_91.:
      R0 = DM(58, I5);
      DM(60, I2) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(59, I2) = R0;
      DM(100, I5) = R0;
      R0 = DM(59, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x81d956;                   // -> wr_uorg_else_93.
      R0 = 0x1;
      DM(100, I5) = R0;
.GLOBAL wr_uorg_else_93.;
wr_uorg_else_93.:
      R0 = DM(60, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x81d962;                   // -> wr_uorg_else_94.
      R0 = 0x1;
      DM(100, I5) = R0;
.GLOBAL wr_uorg_else_94.;
wr_uorg_else_94.:
      R0 = DM(61, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x81d96e;                   // -> wr_uorg_else_95.
      R0 = 0x1;
      DM(100, I5) = R0;
.GLOBAL wr_uorg_else_95.;
wr_uorg_else_95.:
      R0 = DM(100, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81d9f2;                   // -> wr_uorg_else_96.
      R0 = DM(11, I5);
      R1 = 0x3d2aef79;                  // 0.04173228517174721
      F0 = F0 * F1;
      I12 = 0x81d980;                        // return address - 1: wr_uorg_ret_97. - 1
      JUMP 0x81ebc2;                         // -> wr_uorg_sub_o_exp2.
.GLOBAL wr_uorg_ret_97.;
wr_uorg_ret_97.:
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
      IF LE JUMP 0x81d99e;                   // -> wr_uorg_else_98.
      R0 = 0x3f800000;                  // 1.0
      DM(63, I5) = R0;
.GLOBAL wr_uorg_else_98.;
wr_uorg_else_98.:
      R0 = R0 - R0;                     // 0.0
      I12 = 0x81d9a4;                        // return address - 1: wr_uorg_ret_99. - 1
      JUMP 0x81ec8a;                         // -> wr_uorg_sub_ojb.
.GLOBAL wr_uorg_ret_99.;
wr_uorg_ret_99.:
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
      I12 = 0x81d9c4;                        // return address - 1: wr_uorg_ret_100. - 1
      JUMP 0x81ecad;                         // -> wr_uorg_sub_recip.
.GLOBAL wr_uorg_ret_100.;
wr_uorg_ret_100.:
      I12 = 0x81d9ca;                        // return address - 1: wr_uorg_ret_101. - 1
      JUMP 0x81eccc;                         // -> wr_uorg_sub_o_sqrt.
.GLOBAL wr_uorg_ret_101.;
wr_uorg_ret_101.:
      R1 = DM(55, I2);
      F0 = F1 * F0;
      R1 = 0x40600000;                  // 3.5
      F0 = F0 * F1;
      DM(59, I2) = R0;
      R1 = -0x3fc00000;                 // -3.0
      COMP(F0, F1);
      IF GE JUMP 0x81d9e4;                   // -> wr_uorg_else_102.
      R0 = -0x3fc00000;                 // -3.0
      DM(59, I2) = R0;
      JUMP 0x81d9f2;                         // -> wr_uorg_fi_103.
.GLOBAL wr_uorg_else_102.;
wr_uorg_else_102.:
      R0 = DM(59, I2);
      R1 = 0x40400000;                  // 3.0
      COMP(F0, F1);
      IF LE JUMP 0x81d9f2;                   // -> wr_uorg_else_104.
      R0 = 0x40400000;                  // 3.0
      DM(59, I2) = R0;
.GLOBAL wr_uorg_else_104.;
wr_uorg_else_104.:
.GLOBAL wr_uorg_fi_103.;
wr_uorg_fi_103.:
.GLOBAL wr_uorg_else_96.;
wr_uorg_else_96.:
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
      IF LE JUMP 0x81da70;                   // -> wr_uorg_else_105.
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
      IF GE JUMP 0x81da36;                   // -> wr_uorg_else_106.
      R0 = R0 - R0;                     // 0.0
      DM(58, I5) = R0;
      JUMP 0x81da44;                         // -> wr_uorg_fi_107.
.GLOBAL wr_uorg_else_106.;
wr_uorg_else_106.:
      R0 = DM(58, I5);
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF LE JUMP 0x81da44;                   // -> wr_uorg_else_108.
      R0 = 0x3f800000;                  // 1.0
      DM(58, I5) = R0;
.GLOBAL wr_uorg_else_108.;
wr_uorg_else_108.:
.GLOBAL wr_uorg_fi_107.;
wr_uorg_fi_107.:
      R0 = DM(58, I5);
      R1 = DM(56, I2);
      COMP(F0, F1);
      IF LE JUMP 0x81da5e;                   // -> wr_uorg_else_109.
      R0 = DM(58, I5);
      R1 = DM(56, I2);
      F0 = F0 - F1;
      R1 = 0x3e19999a;                  // 0.15000000596046448
      F0 = F0 * F1;
      R1 = DM(56, I2);
      F0 = F1 + F0;
      DM(56, I2) = R0;
      JUMP 0x81da6d;                         // -> wr_uorg_fi_110.
.GLOBAL wr_uorg_else_109.;
wr_uorg_else_109.:
      R0 = DM(58, I5);
      R1 = DM(56, I2);
      F0 = F0 - F1;
      R1 = 0x3cf5c28f;                  // 0.029999999329447746
      F0 = F0 * F1;
      R1 = DM(56, I2);
      F0 = F1 + F0;
      DM(56, I2) = R0;
.GLOBAL wr_uorg_fi_110.;
wr_uorg_fi_110.:
      JUMP 0x81da73;                         // -> wr_uorg_fi_111.
.GLOBAL wr_uorg_else_105.;
wr_uorg_else_105.:
      R0 = R0 - R0;                     // 0.0
      DM(56, I2) = R0;
.GLOBAL wr_uorg_fi_111.;
wr_uorg_fi_111.:
      R0 = DM(13, I5);
      R1 = 0x3c010204;                  // 0.007874015718698502
      F0 = F0 * F1;
      R1 = 0x3eb33333;                  // 0.3499999940395355
      F0 = F1 + F0;
      R1 = DM(56, I2);
      F0 = F1 * F0;
      DM(61, I2) = R0;
      R12 = -0x6efffbb4;
      I4 = R12;
      R5 = R5 - R5;                     // 0.0
      R13 = 0x20;
      LCNTR = R13, DO wr_uorg_hwend_112. UNTIL LCE;
      DM(I4, M6) = F5;
.GLOBAL wr_uorg_hwend_112.;
wr_uorg_hwend_112.:
      DM(I4, M6) = F5;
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
      I12 = 0x81dab4;                        // return address - 1: wr_uorg_rret_113. - 1
      JUMP 0x81e7a8;                         // -> wr_uorg_rt_o_rank.
.GLOBAL wr_uorg_rret_113.;
wr_uorg_rret_113.:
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
      I12 = 0x81dad4;                        // return address - 1: wr_uorg_rret_114. - 1
      JUMP 0x81e7a8;                         // -> wr_uorg_rt_o_rank.
.GLOBAL wr_uorg_rret_114.;
wr_uorg_rret_114.:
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
      I12 = 0x81daf4;                        // return address - 1: wr_uorg_rret_115. - 1
      JUMP 0x81e7a8;                         // -> wr_uorg_rt_o_rank.
.GLOBAL wr_uorg_rret_115.;
wr_uorg_rret_115.:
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
      I12 = 0x81db14;                        // return address - 1: wr_uorg_rret_116. - 1
      JUMP 0x81e7a8;                         // -> wr_uorg_rt_o_rank.
.GLOBAL wr_uorg_rret_116.;
wr_uorg_rret_116.:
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
      I12 = 0x81db34;                        // return address - 1: wr_uorg_rret_117. - 1
      JUMP 0x81e7a8;                         // -> wr_uorg_rt_o_rank.
.GLOBAL wr_uorg_rret_117.;
wr_uorg_rret_117.:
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
      I12 = 0x81db54;                        // return address - 1: wr_uorg_rret_118. - 1
      JUMP 0x81e7a8;                         // -> wr_uorg_rt_o_rank.
.GLOBAL wr_uorg_rret_118.;
wr_uorg_rret_118.:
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
      I12 = 0x81db74;                        // return address - 1: wr_uorg_rret_119. - 1
      JUMP 0x81e7a8;                         // -> wr_uorg_rt_o_rank.
.GLOBAL wr_uorg_rret_119.;
wr_uorg_rret_119.:
      R0 = DM(48, I2);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x81db8a;                   // -> wr_uorg_else_120.
      R0 = DM(-12, I5);
      R1 = 0x3bce69a0;                  // 0.006299212574958801
      F0 = F0 * F1;
      R1 = DM(48, I2);
      F0 = F0 * F1;
      DM(29, I5) = R0;
      JUMP 0x81db8d;                         // -> wr_uorg_fi_121.
.GLOBAL wr_uorg_else_120.;
wr_uorg_else_120.:
      R0 = R0 - R0;                     // 0.0
      DM(29, I5) = R0;
.GLOBAL wr_uorg_fi_121.;
wr_uorg_fi_121.:
      R0 = 0x3f6e147b;                  // 0.9300000071525574
      DM(52, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      DM(53, I5) = R0;
      R0 = DM(24, I5);
      DM(54, I5) = R0;
      R12 = -0x6efffca0;
      I0 = R12;                         // rank's words (the copy's)
      I12 = 0x81dba5;                        // return address - 1: wr_uorg_rret_122. - 1
      JUMP 0x81e7a8;                         // -> wr_uorg_rt_o_rank.
.GLOBAL wr_uorg_rret_122.;
wr_uorg_rret_122.:
      R0 = DM(25, I5);
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF LE JUMP 0x81dbc7;                   // -> wr_uorg_else_123.
      R0 = DM(25, I5);
      I12 = 0x81dbb6;                        // return address - 1: wr_uorg_ret_124. - 1
      JUMP 0x81eccc;                         // -> wr_uorg_sub_o_sqrt.
.GLOBAL wr_uorg_ret_124.;
wr_uorg_ret_124.:
      I12 = 0x81dbbc;                        // return address - 1: wr_uorg_ret_125. - 1
      JUMP 0x81ecad;                         // -> wr_uorg_sub_recip.
.GLOBAL wr_uorg_ret_125.;
wr_uorg_ret_125.:
      R1 = 0x3f0ccccd;                  // 0.550000011920929
      F0 = F1 * F0;
      DM(25, I5) = R0;
      JUMP 0x81dbcc;                         // -> wr_uorg_fi_126.
.GLOBAL wr_uorg_else_123.;
wr_uorg_else_123.:
      R0 = 0x3f0ccccd;                  // 0.550000011920929
      DM(25, I5) = R0;
.GLOBAL wr_uorg_fi_126.;
wr_uorg_fi_126.:
      R0 = DM(-53, I5);
      R0 = LSHIFT R0 BY 2;
      R12 = -0x6dffc3c4;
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
      IF LT JUMP 0x81dbf3;                   // -> wr_uorg_else_127.
      R0 = 0x460ca000;                  // 9000.0
      DM(51, I5) = R0;
.GLOBAL wr_uorg_else_127.;
wr_uorg_else_127.:
      R0 = DM(51, I5);
      R1 = 0x41200000;                  // 10.0
      COMP(F0, F1);
      IF LE JUMP 0x81dc1e;                   // -> wr_uorg_else_128.
      R0 = DM(51, I5);
      R1 = 0x46a8c000;                  // 21600.0
      COMP(F0, F1);
      IF LT JUMP 0x81dc1b;                   // -> wr_uorg_else_129.
      R0 = DM(51, I5);
      R1 = 0x41200000;                  // 10.0
      COMP(F0, F1);
      IF LE JUMP 0x81dc16;                   // -> wr_uorg_else_130.
      R0 = 0x46a8c000;                  // 21600.0
      DM(51, I5) = R0;
      JUMP 0x81dc1b;                         // -> wr_uorg_fi_131.
.GLOBAL wr_uorg_else_130.;
wr_uorg_else_130.:
      R0 = 0x41200000;                  // 10.0
      DM(51, I5) = R0;
.GLOBAL wr_uorg_fi_131.;
wr_uorg_fi_131.:
.GLOBAL wr_uorg_else_129.;
wr_uorg_else_129.:
      JUMP 0x81dc34;                         // -> wr_uorg_fi_132.
.GLOBAL wr_uorg_else_128.;
wr_uorg_else_128.:
      R0 = DM(51, I5);
      R1 = 0x41200000;                  // 10.0
      COMP(F0, F1);
      IF LE JUMP 0x81dc2f;                   // -> wr_uorg_else_133.
      R0 = 0x46a8c000;                  // 21600.0
      DM(51, I5) = R0;
      JUMP 0x81dc34;                         // -> wr_uorg_fi_134.
.GLOBAL wr_uorg_else_133.;
wr_uorg_else_133.:
      R0 = 0x41200000;                  // 10.0
      DM(51, I5) = R0;
.GLOBAL wr_uorg_fi_134.;
wr_uorg_fi_134.:
.GLOBAL wr_uorg_fi_132.;
wr_uorg_fi_132.:
      R0 = 0x40490fdb;                  // 3.1415927410125732
      R1 = DM(51, I5);
      F0 = F0 * F1;
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      DM(41, I5) = R0;
      R1 = 0x3fc90fdb;                  // 1.5707963705062866
      F0 = F0 + F1;
      I12 = 0x81dc49;                        // return address - 1: wr_uorg_ret_135. - 1
      JUMP 0x81ed4d;                         // -> wr_uorg_sub_o_sinf.
.GLOBAL wr_uorg_ret_135.;
wr_uorg_ret_135.:
      DM(47, I5) = R0;
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      DM(42, I5) = R0;
      R1 = 0x33d6bf95;                  // 1.0000000116860974e-07
      COMP(F0, F1);
      IF GE JUMP 0x81dc6d;                   // -> wr_uorg_else_136.
      R0 = DM(47, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GE JUMP 0x81dc68;                   // -> wr_uorg_else_137.
      R0 = -0x4c29406b;                 // -1.0000000116860974e-07
      DM(47, I5) = R0;
      JUMP 0x81dc6d;                         // -> wr_uorg_fi_138.
.GLOBAL wr_uorg_else_137.;
wr_uorg_else_137.:
      R0 = 0x33d6bf95;                  // 1.0000000116860974e-07
      DM(47, I5) = R0;
.GLOBAL wr_uorg_fi_138.;
wr_uorg_fi_138.:
.GLOBAL wr_uorg_else_136.;
wr_uorg_else_136.:
      R0 = DM(41, I5);
      I12 = 0x81dc74;                        // return address - 1: wr_uorg_ret_139. - 1
      JUMP 0x81ed4d;                         // -> wr_uorg_sub_o_sinf.
.GLOBAL wr_uorg_ret_139.;
wr_uorg_ret_139.:
      R1 = DM(47, I5);
      F2 = PASS F0;
      F0 = PASS F1;
      I12 = 0x81dc80;                        // return address - 1: wr_uorg_ret_140. - 1
      JUMP 0x81ecad;                         // -> wr_uorg_sub_recip.
.GLOBAL wr_uorg_ret_140.;
wr_uorg_ret_140.:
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
      I12 = 0x81dc9a;                        // return address - 1: wr_uorg_ret_141. - 1
      JUMP 0x81ecad;                         // -> wr_uorg_sub_recip.
.GLOBAL wr_uorg_ret_141.;
wr_uorg_ret_141.:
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
      IF EQ JUMP 0x81dcc5;                   // -> wr_uorg_else_142.
      R0 = DM(-52, I5);
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      I12 = 0x81dcbb;                        // return address - 1: wr_uorg_ret_143. - 1
      JUMP 0x81ecad;                         // -> wr_uorg_sub_recip.
.GLOBAL wr_uorg_ret_143.;
wr_uorg_ret_143.:
      R1 = DM(26, I5);
      F0 = F1 * F0;
      DM(39, I5) = R0;
      JUMP 0x81dcc8;                         // -> wr_uorg_fi_144.
.GLOBAL wr_uorg_else_142.;
wr_uorg_else_142.:
      R0 = R0 - R0;                     // 0.0
      DM(39, I5) = R0;
.GLOBAL wr_uorg_fi_144.;
wr_uorg_fi_144.:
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
      IF LE JUMP 0x81dd41;                   // -> wr_uorg_else_145.
      R0 = DM(4, I2);
      R1 = 0x40000000;                  // 2.0
      F0 = F0 * F1;
      DM(65, I5) = R0;
      R1 = 0x46a8c000;                  // 21600.0
      COMP(F0, F1);
      IF GE JUMP 0x81dd08;                   // -> wr_uorg_else_146.
      R0 = 0x1;
      DM(96, I5) = R0;
.GLOBAL wr_uorg_else_146.;
wr_uorg_else_146.:
      R0 = DM(65, I5);
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      DM(66, I5) = R0;
      R0 = DM(3, I5);
      R1 = 0x3d27b5d2;                  // 0.04094488173723221
      F0 = F0 * F1;
      I12 = 0x81dd1d;                        // return address - 1: wr_uorg_ret_147. - 1
      JUMP 0x81ebc2;                         // -> wr_uorg_sub_o_exp2.
.GLOBAL wr_uorg_ret_147.;
wr_uorg_ret_147.:
      R1 = 0x3d23d70a;                  // 0.03999999910593033
      F0 = F1 * F0;
      DM(67, I5) = R0;
      I12 = 0x81dd2b;                        // return address - 1: wr_uorg_ret_148. - 1
      JUMP 0x81ecad;                         // -> wr_uorg_sub_recip.
.GLOBAL wr_uorg_ret_148.;
wr_uorg_ret_148.:
      R1 = -0x48513cc2;                 // -2.0833333110203966e-05
      F0 = F1 * F0;
      R1 = 0x3fb8aa3b;                  // 1.4426950216293335
      F0 = F0 * F1;
      I12 = 0x81dd3a;                        // return address - 1: wr_uorg_ret_149. - 1
      JUMP 0x81ebc2;                         // -> wr_uorg_sub_o_exp2.
.GLOBAL wr_uorg_ret_149.;
wr_uorg_ret_149.:
      DM(68, I5) = R0;
      JUMP 0x81dd44;                         // -> wr_uorg_fi_150.
.GLOBAL wr_uorg_else_145.;
wr_uorg_else_145.:
      R0 = R0 - R0;                     // 0.0
      DM(41, I2) = R0;
.GLOBAL wr_uorg_fi_150.;
wr_uorg_fi_150.:
      R0 = DM(5, I5);
      R1 = 0x3b77b1f3;                  // 0.003779527498409152
      F0 = F0 * F1;
      DM(69, I5) = R0;
      R0 = DM(90, I5);
      R1 = 0x3c4ccccd;                  // 0.012500000186264515
      COMP(F0, F1);
      IF LE JUMP 0x81dd5a;                   // -> wr_uorg_else_151.
      R0 = R0 - R0;                     // 0.0
      DM(43, I2) = R0;
.GLOBAL wr_uorg_else_151.;
wr_uorg_else_151.:
      R0 = R0 - R0;                     // 0
      DM(97, I5) = R0;
      R0 = DM(69, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x81dd72;                   // -> wr_uorg_else_152.
      R0 = DM(43, I2);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x81dd72;                   // -> wr_uorg_else_153.
      R0 = 0x1;
      DM(97, I5) = R0;
.GLOBAL wr_uorg_else_153.;
wr_uorg_else_153.:
.GLOBAL wr_uorg_else_152.;
wr_uorg_else_152.:
      R0 = R0 - R0;                     // 0
      DM(98, I5) = R0;
      DM(99, I5) = R0;
      R0 = DM(7, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x81de14;                   // -> wr_uorg_else_154.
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
      IF GE JUMP 0x81dd9b;                   // -> wr_uorg_else_155.
      R12 = 0x3f800000;                 // 1.0
      F14 = F14 - F12;
.GLOBAL wr_uorg_else_155.;
wr_uorg_else_155.:
      F0 = PASS F14;
      DM(42, I5) = R0;
      R1 = -0x40800000;                 // -1.0
      F0 = F0 * F1;
      R1 = 0x3daaaaab;                  // 0.0833333358168602
      F0 = F0 * F1;
      I12 = 0x81ddac;                        // return address - 1: wr_uorg_ret_156. - 1
      JUMP 0x81ebc2;                         // -> wr_uorg_sub_o_exp2.
.GLOBAL wr_uorg_ret_156.;
wr_uorg_ret_156.:
      DM(92, I5) = R0;
      R0 = DM(4, I2);
      R1 = 0x40c00000;                  // 6.0
      F0 = F0 * F1;
      R1 = DM(92, I5);
      F0 = F0 * F1;
      DM(41, I5) = R0;
      R1 = 0x469d8000;                  // 20160.0
      COMP(F0, F1);
      IF GE JUMP 0x81dde2;                   // -> wr_uorg_else_157.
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
.GLOBAL wr_uorg_else_157.;
wr_uorg_else_157.:
      R0 = DM(4, I2);
      R1 = 0x41800000;                  // 16.0
      F0 = F0 * F1;
      R1 = DM(92, I5);
      F0 = F0 * F1;
      DM(41, I5) = R0;
      R1 = 0x469d8000;                  // 20160.0
      COMP(F0, F1);
      IF GE JUMP 0x81de14;                   // -> wr_uorg_else_158.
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
.GLOBAL wr_uorg_else_158.;
wr_uorg_else_158.:
.GLOBAL wr_uorg_else_154.;
wr_uorg_else_154.:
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
      IF LT JUMP 0x81de3e;                   // -> wr_uorg_else_159.
      R1 = 0x1;
.GLOBAL wr_uorg_else_159.;
wr_uorg_else_159.:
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
      IF LE JUMP 0x81deaa;                   // -> wr_uorg_else_160.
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
.GLOBAL wr_uorg_else_160.;
wr_uorg_else_160.:
      R0 = R0 - R0;                     // 0
      DM(103, I5) = R0;
      R0 = DM(59, I5);
      DM(95, I5) = R0;
      R0 = DM(15, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x81defd;                   // -> wr_uorg_else_161.
      R0 = 0x1;
      DM(103, I5) = R0;
      R0 = DM(15, I5);
      R1 = 0x3d581693;                  // 0.05275590345263481
      F0 = F0 * F1;
      I12 = 0x81deca;                        // return address - 1: wr_uorg_ret_162. - 1
      JUMP 0x81ebc2;                         // -> wr_uorg_sub_o_exp2.
.GLOBAL wr_uorg_ret_162.;
wr_uorg_ret_162.:
      R1 = 0x3cf5c28f;                  // 0.029999999329447746
      F0 = F1 * F0;
      DM(79, I5) = R0;
      I12 = 0x81ded8;                        // return address - 1: wr_uorg_ret_163. - 1
      JUMP 0x81ecad;                         // -> wr_uorg_sub_recip.
.GLOBAL wr_uorg_ret_163.;
wr_uorg_ret_163.:
      R1 = DM(90, I5);
      R2 = -0x40800000;                 // -1.0
      F1 = F1 * F2;
      F0 = F1 * F0;
      R1 = 0x3fb8aa3b;                  // 1.4426950216293335
      F0 = F0 * F1;
      I12 = 0x81deeb;                        // return address - 1: wr_uorg_ret_164. - 1
      JUMP 0x81ebc2;                         // -> wr_uorg_sub_o_exp2.
.GLOBAL wr_uorg_ret_164.;
wr_uorg_ret_164.:
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 - F0;
      DM(80, I5) = R0;
      R0 = DM(59, I5);
      R1 = DM(80, I5);
      F0 = F0 * F1;
      DM(95, I5) = R0;
.GLOBAL wr_uorg_else_161.;
wr_uorg_else_161.:
      R0 = R0 - R0;                     // 0
      DM(102, I5) = R0;
      R0 = 0x3f800000;                  // 1.0
      DM(77, I5) = R0;
      R0 = DM(95, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x81df66;                   // -> wr_uorg_else_165.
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
      IF GE JUMP 0x81df33;                   // -> wr_uorg_else_166.
      R0 = 0x3e4ccccd;                  // 0.20000000298023224
      DM(77, I5) = R0;
.GLOBAL wr_uorg_else_166.;
wr_uorg_else_166.:
      R0 = 0x3f000000;                  // 0.5
      R1 = DM(59, I2);
      F0 = F0 * F1;
      R1 = 0x3f000000;                  // 0.5
      F0 = F1 - F0;
      DM(42, I5) = R0;
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GE JUMP 0x81df4b;                   // -> wr_uorg_else_167.
      R0 = R0 - R0;                     // 0.0
      DM(42, I5) = R0;
      JUMP 0x81df59;                         // -> wr_uorg_fi_168.
.GLOBAL wr_uorg_else_167.;
wr_uorg_else_167.:
      R0 = DM(42, I5);
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF LE JUMP 0x81df59;                   // -> wr_uorg_else_169.
      R0 = 0x3f800000;                  // 1.0
      DM(42, I5) = R0;
.GLOBAL wr_uorg_else_169.;
wr_uorg_else_169.:
.GLOBAL wr_uorg_fi_168.;
wr_uorg_fi_168.:
      R0 = DM(95, I5);
      R1 = 0x3f000000;                  // 0.5
      F0 = F0 * F1;
      R1 = DM(42, I5);
      F0 = F0 * F1;
      DM(78, I5) = R0;
.GLOBAL wr_uorg_else_165.;
wr_uorg_else_165.:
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
      IF EQ JUMP 0x81df89;                   // -> wr_uorg_else_170.
      R0 = 0x1;
      DM(109, I5) = R0;
      JUMP 0x81df98;                         // -> wr_uorg_fi_171.
.GLOBAL wr_uorg_else_170.;
wr_uorg_else_170.:
      R0 = DM(107, I5);
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF EQ JUMP 0x81df98;                   // -> wr_uorg_else_172.
      R0 = 0x1;
      DM(109, I5) = R0;
.GLOBAL wr_uorg_else_172.;
wr_uorg_else_172.:
.GLOBAL wr_uorg_fi_171.;
wr_uorg_fi_171.:
      R0 = DM(77, I5);
      DM(64, I2) = R0;
      R0 = R0 - R0;                     // 0.0
      DM(110, I5) = R0;
      DM(104, I5) = R0;
      R0 = DM(61, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x81dfb1;                   // -> wr_uorg_else_173.
      R0 = 0x1;
      DM(104, I5) = R0;
.GLOBAL wr_uorg_else_173.;
wr_uorg_else_173.:
      R0 = DM(104, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81e0af;                   // -> wr_uorg_else_174.
      R0 = DM(61, I5);
      R1 = 0x40000000;                  // 2.0
      F0 = F0 * F1;
      DM(81, I5) = R0;
      R0 = DM(103, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81dfd2;                   // -> wr_uorg_else_175.
      R0 = DM(81, I5);
      R1 = DM(80, I5);
      F0 = F0 * F1;
      DM(81, I5) = R0;
.GLOBAL wr_uorg_else_175.;
wr_uorg_else_175.:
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
      IF LE JUMP 0x81e01d;                   // -> wr_uorg_else_176.
      R0 = DM(51, I5);
      R1 = 0x46a8c000;                  // 21600.0
      COMP(F0, F1);
      IF LT JUMP 0x81e01a;                   // -> wr_uorg_else_177.
      R0 = DM(51, I5);
      R1 = 0x41200000;                  // 10.0
      COMP(F0, F1);
      IF LE JUMP 0x81e015;                   // -> wr_uorg_else_178.
      R0 = 0x46a8c000;                  // 21600.0
      DM(51, I5) = R0;
      JUMP 0x81e01a;                         // -> wr_uorg_fi_179.
.GLOBAL wr_uorg_else_178.;
wr_uorg_else_178.:
      R0 = 0x41200000;                  // 10.0
      DM(51, I5) = R0;
.GLOBAL wr_uorg_fi_179.;
wr_uorg_fi_179.:
.GLOBAL wr_uorg_else_177.;
wr_uorg_else_177.:
      JUMP 0x81e033;                         // -> wr_uorg_fi_180.
.GLOBAL wr_uorg_else_176.;
wr_uorg_else_176.:
      R0 = DM(51, I5);
      R1 = 0x41200000;                  // 10.0
      COMP(F0, F1);
      IF LE JUMP 0x81e02e;                   // -> wr_uorg_else_181.
      R0 = 0x46a8c000;                  // 21600.0
      DM(51, I5) = R0;
      JUMP 0x81e033;                         // -> wr_uorg_fi_182.
.GLOBAL wr_uorg_else_181.;
wr_uorg_else_181.:
      R0 = 0x41200000;                  // 10.0
      DM(51, I5) = R0;
.GLOBAL wr_uorg_fi_182.;
wr_uorg_fi_182.:
.GLOBAL wr_uorg_fi_180.;
wr_uorg_fi_180.:
      R0 = 0x40490fdb;                  // 3.1415927410125732
      R1 = DM(51, I5);
      F0 = F0 * F1;
      R1 = 0x37aec33e;                  // 2.0833333110203966e-05
      F0 = F0 * F1;
      DM(41, I5) = R0;
      R1 = 0x3fc90fdb;                  // 1.5707963705062866
      F0 = F0 + F1;
      I12 = 0x81e048;                        // return address - 1: wr_uorg_ret_183. - 1
      JUMP 0x81ed4d;                         // -> wr_uorg_sub_o_sinf.
.GLOBAL wr_uorg_ret_183.;
wr_uorg_ret_183.:
      DM(47, I5) = R0;
      R1 = 0x7fffffff;
      R0 = R0 AND R1;
      DM(42, I5) = R0;
      R1 = 0x33d6bf95;                  // 1.0000000116860974e-07
      COMP(F0, F1);
      IF GE JUMP 0x81e06c;                   // -> wr_uorg_else_184.
      R0 = DM(47, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GE JUMP 0x81e067;                   // -> wr_uorg_else_185.
      R0 = -0x4c29406b;                 // -1.0000000116860974e-07
      DM(47, I5) = R0;
      JUMP 0x81e06c;                         // -> wr_uorg_fi_186.
.GLOBAL wr_uorg_else_185.;
wr_uorg_else_185.:
      R0 = 0x33d6bf95;                  // 1.0000000116860974e-07
      DM(47, I5) = R0;
.GLOBAL wr_uorg_fi_186.;
wr_uorg_fi_186.:
.GLOBAL wr_uorg_else_184.;
wr_uorg_else_184.:
      R0 = DM(41, I5);
      I12 = 0x81e073;                        // return address - 1: wr_uorg_ret_187. - 1
      JUMP 0x81ed4d;                         // -> wr_uorg_sub_o_sinf.
.GLOBAL wr_uorg_ret_187.;
wr_uorg_ret_187.:
      R1 = DM(47, I5);
      F2 = PASS F0;
      F0 = PASS F1;
      I12 = 0x81e07f;                        // return address - 1: wr_uorg_ret_188. - 1
      JUMP 0x81ecad;                         // -> wr_uorg_sub_recip.
.GLOBAL wr_uorg_ret_188.;
wr_uorg_ret_188.:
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
      I12 = 0x81e099;                        // return address - 1: wr_uorg_ret_189. - 1
      JUMP 0x81ecad;                         // -> wr_uorg_sub_recip.
.GLOBAL wr_uorg_ret_189.;
wr_uorg_ret_189.:
      DM(82, I5) = R0;
      R0 = DM(46, I5);
      R1 = DM(82, I5);
      F0 = F0 * F1;
      DM(83, I5) = R0;
      R0 = DM(46, I5);
      R1 = DM(83, I5);
      F0 = F0 * F1;
      DM(84, I5) = R0;
.GLOBAL wr_uorg_else_174.;
wr_uorg_else_174.:
      R0 = R0 - R0;                     // 0
      DM(105, I5) = R0;
      R0 = DM(61, I2);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x81e0e0;                   // -> wr_uorg_else_190.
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
      I12 = 0x81e0dc;                        // return address - 1: wr_uorg_ret_191. - 1
      JUMP 0x81ecad;                         // -> wr_uorg_sub_recip.
.GLOBAL wr_uorg_ret_191.;
wr_uorg_ret_191.:
      DM(86, I5) = R0;
.GLOBAL wr_uorg_else_190.;
wr_uorg_else_190.:
      R8 = DM(-53, I5);
      R9 = R8 + R8;
      R8 = R9 + R8;
      R8 = R8 + 1;
      R12 = 0x404;
      R0 = R8 * R12 (SSI);
      R12 = -0x6e000000;
      R0 = R12 + R0;
      DM(91, I5) = R0;
      R0 = DM(-53, I5);
      R12 = 0x4;
      R8 = 0xd;
      COMP(R0, R12);
      IF LT JUMP 0x81e0ff;                   // -> wr_uorg_else_192.
      R8 = 0x1;
.GLOBAL wr_uorg_else_192.;
wr_uorg_else_192.:
      R12 = 0x404;
      R0 = R8 * R12 (SSI);
      R12 = -0x6e000000;
      R0 = R12 + R0;
      DM(94, I5) = R0;
      R12 = -0x6efffc3c;
      I0 = R12;
      R12 = -0x6efffd3c;
      I3 = R12;
      R0 = -0x1f;
      DM(0, I3) = R0;
      R12 = -0x6efffbb0;
      I1 = R12;
      R15 = 0x1f;
      F0 = DM(-26, I0);
      R1 = LSHIFT R0 BY 13;
      R0 = R0 XOR R1;
      LCNTR = R15, DO wr_uorg_hwend_193. UNTIL LCE;
      R1 = LSHIFT R0 BY -17;
      R0 = R0 XOR R1;
      R1 = LSHIFT R0 BY 5;
      R0 = R0 XOR R1, F1 = DM(0, I3);
      F2 = FLOAT R0 BY R1, DM(-26, I0) = F0;
      F0 = DM(-26, I0);
      R1 = LSHIFT R0 BY 13;
.GLOBAL wr_uorg_hwend_193.;
wr_uorg_hwend_193.:
      R0 = R0 XOR R1, DM(I1, 2) = F2;
      R1 = LSHIFT R0 BY -17;
      R0 = R0 XOR R1;
      R1 = LSHIFT R0 BY 5;
      R0 = R0 XOR R1, F1 = DM(0, I3);
      F2 = FLOAT R0 BY R1, DM(-26, I0) = F0;
      NOP;
      NOP;
      R3 = PASS R3, DM(I1, 2) = F2;
      R12 = -0x6efffab4;
      I2 = R12;
      R12 = -0x6efffbb0;
      I1 = R12;
      R0 = 0x3da3d70a;                  // 0.07999999821186066
      R1 = DM(20, I5);
      R3 = DM(40, I5);
      R15 = 0x1f;
      R9 = PASS R9, F8 = DM(I1, 2);
      NOP;
      F12 = DM(-23, I0);
      F4 = F8 - F12;
      LCNTR = R15, DO wr_uorg_hwend_194. UNTIL LCE;
      F2 = F4 * F0;
      F2 = F12 + F2, F8 = DM(I1, 2);
      F2 = F2 * F1, DM(-23, I0) = F2;
      F13 = F2 * F3, F12 = DM(-23, I0);
.GLOBAL wr_uorg_hwend_194.;
wr_uorg_hwend_194.:
      F4 = F8 - F12, DM(I2, M6) = F13;
      F2 = F4 * F0;
      F2 = F12 + F2;
      F2 = F2 * F1, DM(-23, I0) = F2;
      F13 = F2 * F3;
      DM(I2, M6) = F13;
      R12 = -0x6efffab4;
      I2 = R12;
      R12 = -0x6efffbb0;
      I1 = R12;
      R9 = DM(43, I5);
      R4 = DM(44, I5);
      R5 = DM(45, I5);
      R1 = 0x40000000;                  // 2.0
      R2 = DM(19, I5);
      R3 = 0x3f000000;                  // 0.5
      R7 = 0x3f7fcb92;                  // 0.9991999864578247
      R11 = 0xda24260;                  // 1.0000000031710769e-30
      R15 = 0x1f;
      F13 = DM(-18, I0);
      R9 = PASS R9, F8 = DM(I1, 2);
      F0 = F8 - F13;
      F8 = F0 * F4, F12 = DM(-19, I0);
      F10 = F4 * F12;
      F10 = F0 * F5, F14 = F10 + F13, F0 = DM(-24, I0);
      F10 = F0 * F7, F6 = F10 + F14;
      LCNTR = R15, DO wr_uorg_hwend_195. UNTIL LCE;
      F14 = F9 * F12;
      F8 = F1 * F6, F6 = F8 + F14;
      F8 = F1 * F6, F13 = F8 - F13, F14 = DM(I2, M6);
      COMP(F10, F11), DM(-18, I0) = F13;
      IF LT F10 = F10 - F10;
      F8 = F2 * F6, F12 = F8 - F12, F13 = DM(-18, I0);
      F6 = F8 * F0, F8 = DM(I1, 2);
      F8 = F3 * F6, F0 = F8 - F13, DM(-19, I0) = F12;
      F8 = F0 * F4, F6 = F8 + F14, F12 = DM(-19, I0);
      F10 = F4 * F12, DM(-24, I0) = F10;
      F10 = F0 * F5, F14 = F10 + F13, F0 = DM(-24, I0);
.GLOBAL wr_uorg_hwend_195.;
wr_uorg_hwend_195.:
      F10 = F0 * F7, F6 = F10 + F14, DM(-4, I1) = F6;
      F14 = F9 * F12;
      F8 = F1 * F6, F6 = F8 + F14;
      F8 = F1 * F6, F13 = F8 - F13, F14 = DM(I2, M6);
      COMP(F10, F11), DM(-18, I0) = F13;
      IF LT F10 = F10 - F10;
      F8 = F2 * F6, F12 = F8 - F12;
      F6 = F8 * F0;
      F8 = F3 * F6, DM(-19, I0) = F12;
      F6 = F8 + F14;
      DM(-24, I0) = F10;
      NOP;
      DM(-2, I1) = F6;
      R12 = -0x6efffcbc;
      I2 = R12;
      R12 = -0x6efffbb4;
      I1 = R12;
      R2 = 0x3c010204;                  // 0.007874015718698502
      R4 = DM(25, I5);
      R3 = 0x3f04dd2f;                  // 0.5189999938011169
      R6 = R6 - R6;                     // 0.0
      R15 = 0x1f;
      F5 = DM(1, I1);
      R1 = PASS R1, F0 = DM(I1, 2);
      F0 = F0 * F2;
      LCNTR = R15, DO wr_uorg_hwend_196. UNTIL LCE;
      F0 = F0 + F5, DM(-1, I1) = F6;
      F1 = F0 * F4, F5 = DM(1, I1);
      F1 = F1 * F3, F0 = DM(I1, 2);
.GLOBAL wr_uorg_hwend_196.;
wr_uorg_hwend_196.:
      F0 = F0 * F2, DM(-4, I1) = F1;
      F0 = F0 + F5, DM(-1, I1) = F6;
      F1 = F0 * F4;
      F1 = F1 * F3;
      DM(-2, I1) = F1;
      R0 = DM(100, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81e443;                   // -> wr_uorg_else_197.
      R0 = DM(96, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81e352;                   // -> wr_uorg_else_198.
      R12 = -0x6efffbb0;
      I1 = R12;
      R12 = DM(66, I5);
      R10 = 0x3f000000;                 // 0.5
      R11 = -0x41000000;                // -0.5
      R5 = 0x40c90fdb;                  // 6.2831854820251465
      R2 = -0x4d28cdd5;                 // -2.5052107943679403e-08
      R6 = 0x3638ef1d;                  // 2.7557318844628753e-06
      R3 = -0x46aff2ff;                 // -0.00019841270113829523
      R7 = 0x3c088889;                  // 0.008333333767950535
      R14 = -0x41d55555;                // -0.1666666716337204
      R15 = 0x1e;
      F8 = DM(10, I0);
      NOP;
      F9 = F8 + F12;
      F4 = F8 + F10;
      R0 = TRUNC F4;
      NOP;
      R13 = TRUNC F9;
      F13 = FLOAT R13;
      F13 = F9 - F13;
      F13 = FLOAT R0, DM(10, I0) = F13;
      NOP;
      F13 = F8 - F13;
      NOP;
      F8 = F10 - F13;
      NOP;
      F9 = MIN(F8, F13);
      NOP;
      F13 = F11 - F13;
      F8 = DM(10, I0);
      F0 = MAX(F9, F13);
      LCNTR = R15, DO wr_uorg_hwend_199. UNTIL LCE;
      F1 = F0 * F5, F9 = F8 + F12;
      F4 = F8 + F10;
      R0 = TRUNC F4;
      F4 = F1 * F1;
      R13 = TRUNC F9;
      F13 = FLOAT R13;
      F9 = F2 * F4, F13 = F9 - F13;
      F13 = FLOAT R0, DM(10, I0) = F13;
      F0 = F9 + F6;
      F0 = F0 * F4, F13 = F8 - F13;
      F0 = F0 + F3;
      F9 = F0 * F4, F8 = F10 - F13;
      F0 = F9 + F7;
      F8 = F0 * F4, F9 = MIN(F8, F13);
      F0 = F1 * F4, F4 = F8 + F14;
      F0 = F0 * F4, F13 = F11 - F13;
      F0 = F1 + F0, F8 = DM(10, I0);
.GLOBAL wr_uorg_hwend_199.;
wr_uorg_hwend_199.:
      F0 = MAX(F9, F13), DM(I1, 2) = F0;
      F1 = F0 * F5, F9 = F8 + F12;
      F4 = F8 + F10;
      R0 = TRUNC F4;
      F4 = F1 * F1;
      R13 = TRUNC F9;
      F13 = FLOAT R13;
      F9 = F2 * F4, F13 = F9 - F13;
      F13 = FLOAT R0, DM(10, I0) = F13;
      F0 = F9 + F6;
      F0 = F0 * F4, F13 = F8 - F13;
      F0 = F0 + F3;
      F9 = F0 * F4, F8 = F10 - F13;
      F0 = F9 + F7;
      F8 = F0 * F4, F9 = MIN(F8, F13);
      F0 = F1 * F4, F4 = F8 + F14;
      F0 = F0 * F4, F13 = F11 - F13;
      F0 = F1 + F0;
      F0 = MAX(F9, F13), DM(I1, 2) = F0;
      F1 = F0 * F5;
      NOP;
      NOP;
      F4 = F1 * F1;
      NOP;
      NOP;
      F9 = F2 * F4;
      NOP;
      F0 = F9 + F6;
      F0 = F0 * F4;
      F0 = F0 + F3;
      F9 = F0 * F4;
      F0 = F9 + F7;
      F8 = F0 * F4;
      F0 = F1 * F4, F4 = F8 + F14;
      F0 = F0 * F4;
      F0 = F1 + F0;
      R1 = PASS R1, DM(I1, 2) = F0;
      R12 = -0x6efffbb0;
      I1 = R12;
      R11 = R11 - R11;                  // 0.0
      R1 = DM(64, I5);
      R0 = DM(68, I5);
      R3 = 0xda24260;                   // 1.0000000031710769e-30
      R15 = 0x1e;
      F2 = DM(9, I0);
      F13 = F2 * F0;
      COMP(F13, F3), F4 = DM(I1, 2);
      IF LT F13 = F13 - F13;
      DM(9, I0) = F13;
      F12 = F2 * F4, F2 = DM(9, I0);
      F13 = F2 * F0;
      LCNTR = R15, DO wr_uorg_hwend_200. UNTIL LCE;
      COMP(F13, F3), F4 = DM(I1, 2);
      IF LT F13 = F13 - F13;
      F14 = F12 * F1, DM(9, I0) = F13;
      F12 = F2 * F4, F8 = F11 + F14, F2 = DM(9, I0);
.GLOBAL wr_uorg_hwend_200.;
wr_uorg_hwend_200.:
      F13 = F2 * F0, DM(-4, I1) = F8;
      COMP(F13, F3), F4 = DM(I1, 2);
      IF LT F13 = F13 - F13;
      F14 = F12 * F1, DM(9, I0) = F13;
      F12 = F2 * F4, F8 = F11 + F14;
      DM(-4, I1) = F8;
      NOP;
      NOP;
      F14 = F12 * F1;
      F8 = F11 + F14;
      DM(-2, I1) = F8;
.GLOBAL wr_uorg_else_198.;
wr_uorg_else_198.:
      R0 = DM(97, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81e3ae;                   // -> wr_uorg_else_201.
      R12 = -0x6efffbb0;
      I1 = R12;
      R3 = -0x1f;
      R2 = DM(69, I5);
      R4 = 0x3f7de023;                  // 0.9917013049125671
      R15 = 0x1f;
      F0 = DM(18, I0);
      R8 = LSHIFT R0 BY 13;
      R0 = R0 XOR R8;
      LCNTR = R15, DO wr_uorg_hwend_202. UNTIL LCE;
      R1 = LSHIFT R0 BY -17;
      R0 = R0 XOR R1, F1 = DM(11, I0);
      R8 = LSHIFT R0 BY 5;
      R0 = R0 XOR R8, F12 = DM(12, I0);
      F8 = FLOAT R0 BY R3, DM(18, I0) = F0;
      F0 = F1 * F4, F12 = F8 - F12, DM(12, I0) = F8;
      F0 = F12 * F1, DM(11, I0) = F0;
      F0 = F0 * F2, F1 = DM(I1, 2);
      F1 = F1 + F0, F0 = DM(18, I0);
      R8 = LSHIFT R0 BY 13;
.GLOBAL wr_uorg_hwend_202.;
wr_uorg_hwend_202.:
      R0 = R0 XOR R8, DM(-2, I1) = F1;
      R1 = LSHIFT R0 BY -17;
      R0 = R0 XOR R1, F1 = DM(11, I0);
      R8 = LSHIFT R0 BY 5;
      R0 = R0 XOR R8, F12 = DM(12, I0);
      F8 = FLOAT R0 BY R3, DM(18, I0) = F0;
      F0 = F1 * F4, F12 = F8 - F12, DM(12, I0) = F8;
      F0 = F12 * F1, DM(11, I0) = F0;
      F0 = F0 * F2, F1 = DM(I1, 2);
      F1 = F1 + F0;
      NOP;
      DM(-2, I1) = F1;
.GLOBAL wr_uorg_else_201.;
wr_uorg_else_201.:
      R0 = DM(98, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81e3ea;                   // -> wr_uorg_else_203.
      R0 = DM(72, I5);
      DM(37, I5) = R0;
      R0 = DM(70, I5);
      DM(36, I5) = R0;
      R0 = DM(93, I5);
      DM(35, I5) = R0;
      R12 = -0x6efffc2c;
      I0 = R12;
      R0 = DM(93, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x81e3df;                   // -> wr_uorg_else_204.
      I12 = 0x81e3d6;                        // return address - 1: wr_uorg_rret_205. - 1
      JUMP 0x81e92a;                         // -> wr_uorg_rt_o_cross_x.
.GLOBAL wr_uorg_rret_205.;
wr_uorg_rret_205.:
      R12 = -0x6efffcbc;
      I2 = R12;
      JUMP 0x81e3ea;                         // -> wr_uorg_fi_206.
.GLOBAL wr_uorg_else_204.;
wr_uorg_else_204.:
      I12 = 0x81e3e4;                        // return address - 1: wr_uorg_rret_207. - 1
      JUMP 0x81e9c2;                         // -> wr_uorg_rt_o_plain_x.
.GLOBAL wr_uorg_rret_207.;
wr_uorg_rret_207.:
      R12 = -0x6efffcbc;
      I2 = R12;
.GLOBAL wr_uorg_fi_206.;
wr_uorg_fi_206.:
.GLOBAL wr_uorg_else_203.;
wr_uorg_else_203.:
      R0 = DM(99, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81e426;                   // -> wr_uorg_else_208.
      R0 = DM(73, I5);
      DM(37, I5) = R0;
      R0 = DM(71, I5);
      DM(36, I5) = R0;
      R0 = DM(93, I5);
      DM(35, I5) = R0;
      R12 = -0x6efffc28;
      I0 = R12;
      R0 = DM(93, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x81e41b;                   // -> wr_uorg_else_209.
      I12 = 0x81e412;                        // return address - 1: wr_uorg_rret_210. - 1
      JUMP 0x81e92a;                         // -> wr_uorg_rt_o_cross_x.
.GLOBAL wr_uorg_rret_210.;
wr_uorg_rret_210.:
      R12 = -0x6efffcbc;
      I2 = R12;
      JUMP 0x81e426;                         // -> wr_uorg_fi_211.
.GLOBAL wr_uorg_else_209.;
wr_uorg_else_209.:
      I12 = 0x81e420;                        // return address - 1: wr_uorg_rret_212. - 1
      JUMP 0x81e9c2;                         // -> wr_uorg_rt_o_plain_x.
.GLOBAL wr_uorg_rret_212.;
wr_uorg_rret_212.:
      R12 = -0x6efffcbc;
      I2 = R12;
.GLOBAL wr_uorg_fi_211.;
wr_uorg_fi_211.:
.GLOBAL wr_uorg_else_208.;
wr_uorg_else_208.:
      R12 = -0x6efffc3c;
      I0 = R12;
      R12 = -0x6efffbb4;
      I1 = R12;
      R1 = 0x3ee66666;                  // 0.44999998807907104
      F4 = DM(1, I1);
      R13 = 0x20;
      LCNTR = R13, DO wr_uorg_hwend_213. UNTIL LCE;
      F12 = F1 * F4, F8 = DM(0, I1);
      F0 = F8 + F12, F4 = DM(3, I1);
.GLOBAL wr_uorg_hwend_213.;
wr_uorg_hwend_213.:
      R2 = PASS R2, DM(I1, 2) = F0;
.GLOBAL wr_uorg_else_197.;
wr_uorg_else_197.:
      R0 = DM(109, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81e494;                   // -> wr_uorg_else_214.
      R12 = -0x6efffd3c;
      I3 = R12;
      R0 = R0 - R0;                     // 0.0
      DM(4, I3) = R0;
      R12 = -0x6efffbb4;
      I1 = R12;
      R9 = 0x3f800000;                  // 1.0
      R12 = DM(107, I5);
      R5 = DM(108, I5);
      R1 = 0x3d000000;                  // 0.03125
      R15 = 0x1e;
      F14 = DM(4, I3);
      F4 = F9 + F14;
      F0 = F4 * F1, DM(4, I3) = F4;
      NOP;
      F14 = DM(4, I3);
      F8 = F0 * F5, F4 = F9 + F14;
      LCNTR = R15, DO wr_uorg_hwend_215. UNTIL LCE;
      F0 = F4 * F1, DM(4, I3) = F4;
      F2 = F12 + F8, F4 = DM(I1, 2);
      F13 = F4 * F2, F14 = DM(4, I3);
.GLOBAL wr_uorg_hwend_215.;
wr_uorg_hwend_215.:
      F8 = F0 * F5, F4 = F9 + F14, DM(-2, I1) = F13;
      F0 = F4 * F1, DM(4, I3) = F4;
      F2 = F12 + F8, F4 = DM(I1, 2);
      F13 = F4 * F2;
      F8 = F0 * F5, DM(-2, I1) = F13;
      NOP;
      F2 = F12 + F8, F4 = DM(I1, 2);
      F13 = F4 * F2;
      DM(-2, I1) = F13;
.GLOBAL wr_uorg_else_214.;
wr_uorg_else_214.:
      R0 = DM(105, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81e592;                   // -> wr_uorg_else_216.
      R12 = -0x6efffd3c;
      I3 = R12;
      R0 = -0x4d28cdd5;                 // -2.5052107943679403e-08
      DM(0, I3) = R0;
      R0 = 0x3638ef1d;                  // 2.7557318844628753e-06
      DM(1, I3) = R0;
      R0 = 0x3c088889;                  // 0.008333333767950535
      DM(3, I3) = R0;
      R0 = -0x41d55555;                 // -0.1666666716337204
      DM(4, I3) = R0;
      R0 = 0x3f800000;                  // 1.0
      DM(8, I3) = R0;
      R0 = DM(86, I5);
      DM(11, I3) = R0;
      R12 = -0x6efffbb4;
      I1 = R12;
      R12 = DM(85, I5);
      R14 = 0x3f000000;                 // 0.5
      R10 = -0x41000000;                // -0.5
      R2 = 0x40c90fdb;                  // 6.2831854820251465
      R11 = -0x46aff2ff;                // -0.00019841270113829523
      R7 = DM(61, I2);
      R15 = 0x1e;
      F8 = DM(25, I0);
      F0 = F8 + F14;
      R0 = TRUNC F0;
      F9 = F8 + F12;
      NOP;
      F13 = FLOAT R0;
      F13 = F8 - F13;
      NOP;
      F8 = F14 - F13;
      R0 = TRUNC F9;
      F8 = MIN(F8, F13);
      NOP;
      F13 = F10 - F13, F5 = DM(0, I3);
      NOP;
      F4 = MAX(F8, F13);
      F13 = FLOAT R0;
      F4 = F2 * F4, F0 = F9 - F13, F9 = DM(1, I3);
      F1 = F4 * F4;
      F13 = F1 * F5, DM(25, I0) = F0;
      F5 = F9 + F13, F8 = DM(25, I0);
      F0 = F8 + F14;
      R0 = TRUNC F0;
      LCNTR = R15, DO wr_uorg_hwend_217. UNTIL LCE;
      F13 = F1 * F5, F9 = F8 + F12;
      F6 = F1 * F4, F5 = F11 + F13;
      F13 = FLOAT R0;
      F0 = F1 * F5, F13 = F8 - F13, F5 = DM(3, I3);
      F5 = F0 + F5;
      F8 = F14 - F13, F3 = DM(4, I3);
      R0 = TRUNC F9;
      F1 = F1 * F5, F8 = MIN(F8, F13);
      F1 = F1 + F3;
      F1 = F1 * F6, F13 = F10 - F13, F5 = DM(0, I3);
      F1 = F4 + F1, F3 = DM(I1, 2);
      F8 = F1 * F7, F4 = MAX(F8, F13), F6 = DM(11, I3);
      F13 = FLOAT R0;
      F4 = F2 * F4, F0 = F9 - F13, F9 = DM(1, I3);
      F1 = F4 * F4, F13 = DM(8, I3);
      F13 = F1 * F5, F5 = F8 + F13, DM(25, I0) = F0;
      F0 = F3 * F5, F5 = F9 + F13, F8 = DM(25, I0);
      F3 = F0 * F6, F0 = F8 + F14;
.GLOBAL wr_uorg_hwend_217.;
wr_uorg_hwend_217.:
      R0 = TRUNC F0, DM(-2, I1) = F3;
      F13 = F1 * F5, F9 = F8 + F12;
      F6 = F1 * F4, F5 = F11 + F13;
      F13 = FLOAT R0;
      F0 = F1 * F5, F13 = F8 - F13, F5 = DM(3, I3);
      F5 = F0 + F5;
      F8 = F14 - F13, F3 = DM(4, I3);
      R0 = TRUNC F9;
      F1 = F1 * F5, F8 = MIN(F8, F13);
      F1 = F1 + F3;
      F1 = F1 * F6, F13 = F10 - F13, F5 = DM(0, I3);
      F1 = F4 + F1, F3 = DM(I1, 2);
      F8 = F1 * F7, F4 = MAX(F8, F13), F6 = DM(11, I3);
      F13 = FLOAT R0;
      F4 = F2 * F4, F0 = F9 - F13, F9 = DM(1, I3);
      F1 = F4 * F4, F13 = DM(8, I3);
      F13 = F1 * F5, F5 = F8 + F13, DM(25, I0) = F0;
      F0 = F3 * F5, F5 = F9 + F13;
      F3 = F0 * F6;
      DM(-2, I1) = F3;
      F13 = F1 * F5;
      F6 = F1 * F4, F5 = F11 + F13;
      NOP;
      F0 = F1 * F5, F5 = DM(3, I3);
      F5 = F0 + F5;
      F3 = DM(4, I3);
      NOP;
      F1 = F1 * F5;
      F1 = F1 + F3;
      F1 = F1 * F6;
      F1 = F4 + F1, F3 = DM(I1, 2);
      F8 = F1 * F7, F6 = DM(11, I3);
      NOP;
      NOP;
      F13 = DM(8, I3);
      F5 = F8 + F13;
      F0 = F3 * F5;
      F3 = F0 * F6;
      DM(-2, I1) = F3;
.GLOBAL wr_uorg_else_216.;
wr_uorg_else_216.:
      R0 = DM(102, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81e5cf;                   // -> wr_uorg_else_218.
      R12 = -0x6efffbb4;
      I1 = R12;
      R1 = 0x3df5c28f;                  // 0.11999999731779099
      R2 = DM(78, I5);
      R15 = 0x1f;
      F12 = DM(26, I0);
      R14 = PASS R14, F13 = DM(I1, 2);
      F3 = F13 - F12;
      LCNTR = R15, DO wr_uorg_hwend_219. UNTIL LCE;
      F0 = F3 * F1;
      F8 = F12 + F0;
      F0 = F8 - F13, DM(26, I0) = F8;
      F0 = F2 * F0, F12 = DM(26, I0);
      F0 = F13 + F0, F13 = DM(I1, 2);
.GLOBAL wr_uorg_hwend_219.;
wr_uorg_hwend_219.:
      F3 = F13 - F12, DM(-4, I1) = F0;
      F0 = F3 * F1;
      F8 = F12 + F0;
      F0 = F8 - F13, DM(26, I0) = F8;
      F0 = F2 * F0;
      F0 = F13 + F0;
      DM(-2, I1) = F0;
.GLOBAL wr_uorg_else_218.;
wr_uorg_else_218.:
      R0 = DM(104, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81e64f;                   // -> wr_uorg_else_220.
      R12 = -0x6efffbb4;
      I1 = R12;
      R7 = -0x1f;
      R14 = DM(82, I5);
      R0 = DM(83, I5);
      R1 = DM(84, I5);
      R2 = 0x40000000;                  // 2.0
      R3 = DM(81, I5);
      R15 = 0x1f;
      F9 = DM(21, I0);
      NOP;
      R10 = LSHIFT R9 BY 13;
      NOP;
      R5 = R9 XOR R10;
      LCNTR = R15, DO wr_uorg_hwend_221. UNTIL LCE;
      R4 = LSHIFT R5 BY -17;
      R4 = R5 XOR R4, F5 = DM(30, I0);
      R6 = LSHIFT R4 BY 5;
      R4 = R4 XOR R6;
      F9 = FLOAT R4 BY R7, F13 = DM(31, I0);
      F11 = F0 * F5, F4 = F9 - F13, DM(21, I0) = F4;
      F12 = F1 * F4, F8 = F11 + F13;
      F12 = F0 * F4, F4 = F8 + F12;
      F9 = F14 * F5, F8 = DM(I1, 2);
      F9 = F2 * F4, F4 = F9 + F12;
      F12 = F3 * F4, F13 = F9 - F13, F9 = DM(21, I0);
      F11 = F2 * F4, F8 = F8 + F12, DM(31, I0) = F13;
      R10 = LSHIFT R9 BY 13;
      F12 = F11 - F5, DM(-2, I1) = F8;
.GLOBAL wr_uorg_hwend_221.;
wr_uorg_hwend_221.:
      R5 = R9 XOR R10, DM(30, I0) = F12;
      R4 = LSHIFT R5 BY -17;
      R4 = R5 XOR R4, F5 = DM(30, I0);
      R6 = LSHIFT R4 BY 5;
      R4 = R4 XOR R6;
      F9 = FLOAT R4 BY R7, F13 = DM(31, I0);
      F11 = F0 * F5, F4 = F9 - F13, DM(21, I0) = F4;
      F12 = F1 * F4, F8 = F11 + F13;
      F12 = F0 * F4, F4 = F8 + F12;
      F9 = F14 * F5, F8 = DM(I1, 2);
      F9 = F2 * F4, F4 = F9 + F12;
      F12 = F3 * F4, F13 = F9 - F13;
      F11 = F2 * F4, F8 = F8 + F12, DM(31, I0) = F13;
      NOP;
      F12 = F11 - F5, DM(-2, I1) = F8;
      DM(30, I0) = F12;
.GLOBAL wr_uorg_else_220.;
wr_uorg_else_220.:
      R0 = DM(106, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81e690;                   // -> wr_uorg_else_222.
      R12 = -0x6efffbb4;
      I1 = R12;
      R0 = 0x3e19999a;                  // 0.15000000596046448
      R1 = DM(75, I5);
      R5 = DM(76, I5);
      R15 = 0x1f;
      R7 = PASS R7, F6 = DM(I1, 2);
      F13 = F1 * F6, F12 = DM(15, I0);
      F4 = F6 - F12;
      LCNTR = R15, DO wr_uorg_hwend_223. UNTIL LCE;
      F8 = F4 * F0;
      F8 = F12 + F8;
      F2 = F8 - F6, DM(15, I0) = F8;
      F8 = F5 * F2, F6 = DM(I1, 2);
      F13 = F1 * F6, F2 = F8 + F13, F12 = DM(15, I0);
.GLOBAL wr_uorg_hwend_223.;
wr_uorg_hwend_223.:
      F4 = F6 - F12, DM(-4, I1) = F2;
      F8 = F4 * F0;
      F8 = F12 + F8;
      F2 = F8 - F6, DM(15, I0) = F8;
      F8 = F5 * F2;
      F2 = F8 + F13;
      DM(-2, I1) = F2;
.GLOBAL wr_uorg_else_222.;
wr_uorg_else_222.:
      R0 = DM(55, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x81e6b1;                   // -> wr_uorg_else_224.
      R12 = -0x6efffbb4;
      I1 = R12;
      R12 = -0x6dffc3b0;
      I4 = R12;
      R13 = 0x20;
      LCNTR = R13, DO wr_uorg_hwend_225. UNTIL LCE;
      R4 = DM(I4, M6);
      F0 = DM(0, I1);
      F0 = F0 * F4;
.GLOBAL wr_uorg_hwend_225.;
wr_uorg_hwend_225.:
      R2 = PASS R2, DM(I1, 2) = F0;
.GLOBAL wr_uorg_else_224.;
wr_uorg_else_224.:
      I12 = 0x81e6b6;                        // return address - 1: wr_uorg_rret_226. - 1
      JUMP 0x81ea52;                         // -> wr_uorg_rt_o_out.
.GLOBAL wr_uorg_rret_226.;
wr_uorg_rret_226.:
      R9 = 0x3f666666;                  // 0.8999999761581421
      COMP(R8, R9);
      IF LE JUMP 0x81e753;                   // -> wr_uorg_else_227.
      R12 = -0x6efffd3c;
      I3 = R12;
      R0 = 0x3dccccd0;                  // 0.10000002384185791
      DM(4, I3) = R0;
      R0 = 0x7ef311c7;
      DM(7, I3) = R0;
      R12 = -0x6efffbb4;
      I1 = R12;
      R5 = -0x80000000;
      R1 = 0x7fffffff;
      R12 = 0x3f666666;                 // 0.8999999761581421
      R6 = 0x411ffffe;                  // 9.999998092651367
      R9 = R9 - R9;                     // 0.0
      R3 = 0x3f800000;                  // 1.0
      R10 = 0x40000000;                 // 2.0
      R15 = 0x1f;
      R5 = PASS R5, F4 = DM(I1, 2);
      R8 = R4 AND R1;
      F2 = F8 - F12;
      F13 = F2 * F6;
      NOP;
      NOP;
      F14 = MAX(F9, F13);
      F2 = F3 + F14, F7 = DM(7, I3);
      R7 = R7 - R2;
      F11 = F2 * F7;
      NOP;
      F11 = F10 - F11;
      LCNTR = R15, DO wr_uorg_hwend_228. UNTIL LCE;
      F7 = F7 * F11;
      F8 = F2 * F7, F11 = MIN(F8, F12);
      R0 = R4 AND R5;
      F13 = F10 - F8;
      F7 = F7 * F13, F4 = DM(I1, 2);
      R8 = R4 AND R1;
      F13 = F2 * F7, F2 = F8 - F12;
      F13 = F2 * F6, F2 = F10 - F13;
      F2 = F7 * F2;
      F7 = F14 * F2, F2 = DM(4, I3);
      F13 = F2 * F7, F14 = MAX(F9, F13);
      F2 = F3 + F14, F7 = DM(7, I3);
      R7 = R7 - R2;
      F11 = F2 * F7, F13 = F11 + F13;
      R0 = R13 OR R0;
.GLOBAL wr_uorg_hwend_228.;
wr_uorg_hwend_228.:
      F11 = F10 - F11, DM(-4, I1) = F0;
      F7 = F7 * F11;
      F8 = F2 * F7, F11 = MIN(F8, F12);
      R0 = R4 AND R5;
      F13 = F10 - F8;
      F7 = F7 * F13;
      NOP;
      F13 = F2 * F7;
      F2 = F10 - F13;
      F2 = F7 * F2;
      F7 = F14 * F2, F2 = DM(4, I3);
      F13 = F2 * F7;
      NOP;
      NOP;
      F13 = F11 + F13;
      R0 = R13 OR R0;
      DM(-2, I1) = F0;
      I12 = 0x81e752;                        // return address - 1: wr_uorg_rret_229. - 1
      JUMP 0x81ea52;                         // -> wr_uorg_rt_o_out.
.GLOBAL wr_uorg_rret_229.;
wr_uorg_rret_229.:
.GLOBAL wr_uorg_else_227.;
wr_uorg_else_227.:
      R0 = DM(7, I2);
      R1 = 0x3a2ec33e;                  // 0.0006666666595265269
      F0 = F0 + F1;
      DM(7, I2) = R0;
      R8 = DM(-51, I5);
      R9 = 0x7f800000;
      COMP(R8, R9);
      IF LT JUMP 0x81e784;                   // -> wr_uorg_else_230.
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x254a60;
      R12 = R11 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      I4 = R0;                          // the slot's buffer
      R5 = R5 - R5;                     // 0.0
      R10 = 0x20;
.GLOBAL wr_uorg_loop_231.;
wr_uorg_loop_231.:
      DM(I4, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP 0x81e778;                   // -> wr_uorg_loop_231.
      R0 = R0 - R0;                     // 0
      DM(0, I2) = R0;
      DM(2, I2) = R0;
      DM(5, I2) = R0;
.GLOBAL wr_uorg_else_230.;
wr_uorg_else_230.:
      R9 = DM(0x26fc04);
      R12 = 0x110;
      R12 = R9 * R12 (SSI);
      R11 = -0x70000000;
      R12 = R11 + R12;
      I2 = R12;                         // this slot's ORGAN voice (area 0)
      I1 = R12;
      R12 = -0x6efffcbc;
      I4 = R12;
      R13 = 0x42;
      LCNTR = R13, DO wr_uorg_hwend_232. UNTIL LCE;
      R0 = DM(I4, M6);
.GLOBAL wr_uorg_hwend_232.;
wr_uorg_hwend_232.:
      DM(I1, M6) = F0;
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
      IF LT JUMP 0x81e926;                   // -> wr_uorg_else_233.
      R0 = DM(30, I5);
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF GT JUMP 0x81e7ce;                   // -> wr_uorg_else_234.
      R0 = R0 - R0;                     // 0.0
      DM(31, I5) = R0;
      JUMP 0x81e7ef;                         // -> wr_uorg_fi_235.
.GLOBAL wr_uorg_else_234.;
wr_uorg_else_234.:
      R0 = DM(42, I5);
      I12 = 0x81e7d5;                        // return address - 1: wr_uorg_ret_236. - 1
      JUMP 0x81ecad;                         // -> wr_uorg_sub_recip.
.GLOBAL wr_uorg_ret_236.;
wr_uorg_ret_236.:
      R1 = DM(30, I5);
      R2 = -0x40800000;                 // -1.0
      F1 = F1 * F2;
      F0 = F1 * F0;
      R1 = 0x3fb8aa3b;                  // 1.4426950216293335
      F0 = F0 * F1;
      I12 = 0x81e7e7;                        // return address - 1: wr_uorg_ret_237. - 1
      JUMP 0x81ebc2;                         // -> wr_uorg_sub_o_exp2.
.GLOBAL wr_uorg_ret_237.;
wr_uorg_ret_237.:
      R1 = 0x3f800000;                  // 1.0
      F0 = F1 - F0;
      DM(31, I5) = R0;
.GLOBAL wr_uorg_fi_235.;
wr_uorg_fi_235.:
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
      I12 = 0x81e81c;                        // return address - 1: wr_uorg_ret_238. - 1
      JUMP 0x81ebc2;                         // -> wr_uorg_sub_o_exp2.
.GLOBAL wr_uorg_ret_238.;
wr_uorg_ret_238.:
      R1 = DM(4, I2);
      R2 = DM(53, I5);
      F1 = F1 * F2;
      F0 = F1 * F0;
      DM(33, I5) = R0;
      R1 = 0x46a8c000;                  // 21600.0
      COMP(F0, F1);
      IF GT JUMP 0x81e926;                   // -> wr_uorg_else_239.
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
      I12 = 0x81e85b;                        // return address - 1: wr_uorg_ret_240. - 1
      JUMP 0x81ecad;                         // -> wr_uorg_sub_recip.
.GLOBAL wr_uorg_ret_240.;
wr_uorg_ret_240.:
      R1 = 0x46a8c000;                  // 21600.0
      F0 = F1 * F0;
      DM(34, I5) = R0;
      R1 = 0x41c00000;                  // 24.0
      COMP(F0, F1);
      IF LT JUMP 0x81e870;                   // -> wr_uorg_else_241.
      R0 = R0 - R0;                     // 0.0
      DM(35, I5) = R0;
      JUMP 0x81e8b5;                         // -> wr_uorg_fi_242.
.GLOBAL wr_uorg_else_241.;
wr_uorg_else_241.:
      R0 = DM(34, I5);
      R1 = 0x40800000;                  // 4.0
      COMP(F0, F1);
      IF LT JUMP 0x81e888;                   // -> wr_uorg_else_243.
      R0 = 0x41c00000;                  // 24.0
      R1 = DM(34, I5);
      F0 = F0 - F1;
      R1 = 0x3d4ccccd;                  // 0.05000000074505806
      F0 = F0 * F1;
      DM(35, I5) = R0;
      JUMP 0x81e8b5;                         // -> wr_uorg_fi_244.
.GLOBAL wr_uorg_else_243.;
wr_uorg_else_243.:
      R0 = 0x40800000;                  // 4.0
      R1 = DM(34, I5);
      F0 = F0 - F1;
      R1 = 0x3eaaaaab;                  // 0.3333333432674408
      F0 = F0 * F1;
      DM(41, I5) = R0;
      R1 = R1 - R1;                     // 0.0
      COMP(F0, F1);
      IF LE JUMP 0x81e8aa;                   // -> wr_uorg_else_245.
      R0 = DM(41, I5);
      R1 = 0x3f800000;                  // 1.0
      COMP(F0, F1);
      IF LT JUMP 0x81e8a7;                   // -> wr_uorg_else_246.
      R0 = 0x3f800000;                  // 1.0
      DM(41, I5) = R0;
.GLOBAL wr_uorg_else_246.;
wr_uorg_else_246.:
      JUMP 0x81e8ad;                         // -> wr_uorg_fi_247.
.GLOBAL wr_uorg_else_245.;
wr_uorg_else_245.:
      R0 = R0 - R0;                     // 0.0
      DM(41, I5) = R0;
.GLOBAL wr_uorg_fi_247.;
wr_uorg_fi_247.:
      R0 = 0x3f800000;                  // 1.0
      R1 = DM(41, I5);
      F0 = F0 + F1;
      DM(35, I5) = R0;
.GLOBAL wr_uorg_fi_244.;
wr_uorg_fi_244.:
.GLOBAL wr_uorg_fi_242.;
wr_uorg_fi_242.:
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
      IF LT JUMP 0x81e8db;                   // -> wr_uorg_else_248.
      R0 = 0x1;
      DM(38, I5) = R0;
.GLOBAL wr_uorg_else_248.;
wr_uorg_else_248.:
      R0 = DM(38, I5);
      R12 = R12 - R12;                  // 0
      F0 = FLOAT R0 BY R12;
      R1 = DM(35, I5);
      F0 = F1 - F0;
      DM(35, I5) = R0;
      R8 = DM(-53, I5);
      R9 = R8 + R8;
      R8 = R9 + R8;
      R1 = DM(38, I5);
      R8 = R8 + R1;
      R12 = 0x404;
      R0 = R8 * R12 (SSI);
      R12 = -0x6e000000;
      R0 = R12 + R0;
      DM(91, I5) = R0;
      R0 = DM(35, I5);
      R1 = 0x3a83126f;                  // 0.0010000000474974513
      COMP(F0, F1);
      IF LE JUMP 0x81e91b;                   // -> wr_uorg_else_249.
      R8 = DM(91, I5);
      R12 = 0x404;
      R8 = R8 + R12;
      DM(94, I5) = R8;
      I12 = 0x81e912;                        // return address - 1: wr_uorg_rret_250. - 1
      JUMP 0x81ea82;                         // -> wr_uorg_rt_o_cross_y.
.GLOBAL wr_uorg_rret_250.;
wr_uorg_rret_250.:
      R12 = -0x6efffcbc;
      I2 = R12;
      JUMP 0x81e926;                         // -> wr_uorg_fi_251.
.GLOBAL wr_uorg_else_249.;
wr_uorg_else_249.:
      I12 = 0x81e920;                        // return address - 1: wr_uorg_rret_252. - 1
      JUMP 0x81eb1a;                         // -> wr_uorg_rt_o_plain_y.
.GLOBAL wr_uorg_rret_252.;
wr_uorg_rret_252.:
      R12 = -0x6efffcbc;
      I2 = R12;
.GLOBAL wr_uorg_fi_251.;
wr_uorg_fi_251.:
.GLOBAL wr_uorg_else_239.;
wr_uorg_else_239.:
.GLOBAL wr_uorg_else_233.;
wr_uorg_else_233.:
      I12 = DM(-63, I5);
      JUMP (M14, I12);
.GLOBAL wr_uorg_rt_o_cross_x.;
wr_uorg_rt_o_cross_x.:
      DM(-62, I5) = I12;                // the return address, in its own word
      R12 = -0x6efffbb0;
      I1 = R12;
      R8 = DM(37, I5);
      R4 = 0x43800000;                  // 256.0
      R3 = 0x4;
      R5 = DM(91, I5);
      R10 = DM(94, I5);
      R2 = DM(35, I5);
      R6 = DM(36, I5);
      R15 = 0x1f;
      F13 = DM(15, I0);
      F9 = F13 + F8;
      COMP(F9, F4);
      IF GE F9 = F9 - F4;
      R0 = TRUNC F9;
      R13 = R0 * R3 (SSI);
      R7 = R10 + R13;
      I3 = R7;
      R13 = R13 + R5, DM(15, I0) = F9;
      I2 = R13;
      F14 = FLOAT R0;
      NOP;
      F0 = F9 - F14, F12 = DM(0, I3);
      F9 = DM(1, I3);
      F7 = F9 - F12, F13 = DM(0, I2);
      F9 = F0 * F7, F11 = DM(1, I2);
      F7 = F11 - F13;
      LCNTR = R15, DO wr_uorg_hwend_253. UNTIL LCE;
      F9 = F0 * F7, F12 = F9 + F12;
      F1 = F13 + F9, F13 = DM(15, I0);
      F9 = F13 + F8;
      COMP(F9, F4);
      IF GE F9 = F9 - F4;
      R0 = TRUNC F9;
      R13 = R0 * R3 (SSI);
      R7 = R10 + R13;
      I3 = R7;
      R13 = R13 + R5, DM(15, I0) = F9;
      I2 = R13;
      F14 = FLOAT R0, F11 = DM(I1, 2);
      F7 = F12 - F1;
      F7 = F2 * F7, F0 = F9 - F14, F12 = DM(0, I3);
      F1 = F1 + F7, F9 = DM(1, I3);
      F14 = F1 * F6, F7 = F9 - F12, F13 = DM(0, I2);
      F9 = F0 * F7, F1 = F11 + F14, F11 = DM(1, I2);
.GLOBAL wr_uorg_hwend_253.;
wr_uorg_hwend_253.:
      F7 = F11 - F13, DM(-2, I1) = F1;
      F9 = F0 * F7, F12 = F9 + F12;
      F1 = F13 + F9;
      NOP;
      NOP;
      NOP;
      NOP;
      NOP;
      NOP;
      NOP;
      NOP;
      NOP;
      R12 = PASS R12, F11 = DM(I1, 2);
      F7 = F12 - F1;
      F7 = F2 * F7;
      F1 = F1 + F7;
      F14 = F1 * F6;
      F1 = F11 + F14;
      DM(-2, I1) = F1;
      I12 = DM(-62, I5);
      JUMP (M14, I12);
.GLOBAL wr_uorg_rt_o_plain_x.;
wr_uorg_rt_o_plain_x.:
      DM(-61, I5) = I12;                // the return address, in its own word
      R12 = -0x6efffbb0;
      I1 = R12;
      R14 = DM(37, I5);
      R0 = 0x43800000;                  // 256.0
      R4 = 0x4;
      R13 = DM(91, I5);
      R6 = DM(36, I5);
      R15 = 0x1e;
      F8 = DM(15, I0);
      F9 = F8 + F14;
      NOP;
      COMP(F9, F0);
      IF GE F9 = F9 - F0;
      R8 = TRUNC F9;
      F12 = FLOAT R8;
      NOP;
      R2 = R8 * R4 (SSI);
      R7 = R13 + R2;
      F1 = F9 - F12, DM(15, I0) = F9;
      I2 = R7;
      F8 = DM(15, I0);
      F9 = F8 + F14;
      NOP;
      COMP(F9, F0);
      LCNTR = R15, DO wr_uorg_hwend_254. UNTIL LCE;
      IF GE F9 = F9 - F0;
      R8 = TRUNC F9, F10 = DM(1, I2);
      F12 = FLOAT R8, F3 = DM(0, I2);
      F5 = F10 - F3;
      R2 = R8 * R4 (SSI), F10 = DM(I1, 2);
      R7 = R13 + R2;
      F8 = F1 * F5, F1 = F9 - F12, DM(15, I0) = F9;
      I2 = R7;
      F2 = F3 + F8, F8 = DM(15, I0);
      F8 = F2 * F6, F9 = F8 + F14;
      F8 = F10 + F8;
.GLOBAL wr_uorg_hwend_254.;
wr_uorg_hwend_254.:
      COMP(F9, F0), DM(-2, I1) = F8;
      IF GE F9 = F9 - F0;
      R8 = TRUNC F9, F10 = DM(1, I2);
      F12 = FLOAT R8, F3 = DM(0, I2);
      F5 = F10 - F3;
      R2 = R8 * R4 (SSI), F10 = DM(I1, 2);
      R7 = R13 + R2;
      F8 = F1 * F5, F1 = F9 - F12, DM(15, I0) = F9;
      I2 = R7;
      F2 = F3 + F8;
      F8 = F2 * F6;
      F8 = F10 + F8;
      DM(-2, I1) = F8;
      NOP;
      F10 = DM(1, I2);
      F3 = DM(0, I2);
      F5 = F10 - F3;
      R11 = PASS R11, F10 = DM(I1, 2);
      NOP;
      F8 = F1 * F5;
      NOP;
      F2 = F3 + F8;
      F8 = F2 * F6;
      F8 = F10 + F8;
      DM(-2, I1) = F8;
      I12 = DM(-61, I5);
      JUMP (M14, I12);
.GLOBAL wr_uorg_rt_o_out.;
wr_uorg_rt_o_out.:
      DM(-60, I5) = I12;                // the return address, in its own word
      R9 = DM(0x26fc04);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x254a60;
      R12 = R11 + R12;
      I1 = R12;
      R12 = DM(0, I1);
      I3 = R12;
      R12 = -0x6efffbb4;
      I1 = R12;
      R4 = 0x7fffffff;
      R8 = R8 - R8;                     // 0
      R2 = PASS R2, F0 = DM(I1, 2);
      R13 = 0x20;
      LCNTR = R13, DO wr_uorg_hwend_255. UNTIL LCE;
      R9 = R0 AND R4, DM(I3, M6) = F0;
.GLOBAL wr_uorg_hwend_255.;
wr_uorg_hwend_255.:
      R8 = MAX(R8, R9), F0 = DM(I1, 2);
      DM(-51, I5) = R8;
      I12 = DM(-60, I5);
      JUMP (M14, I12);
.GLOBAL wr_uorg_rt_o_cross_y.;
wr_uorg_rt_o_cross_y.:
      DM(-59, I5) = I12;                // the return address, in its own word
      R12 = -0x6efffbb4;
      I1 = R12;
      R8 = DM(37, I5);
      R4 = 0x43800000;                  // 256.0
      R3 = 0x4;
      R5 = DM(91, I5);
      R10 = DM(94, I5);
      R2 = DM(35, I5);
      R6 = DM(36, I5);
      R15 = 0x1f;
      F13 = DM(15, I0);
      F9 = F13 + F8;
      COMP(F9, F4);
      IF GE F9 = F9 - F4;
      R0 = TRUNC F9;
      R13 = R0 * R3 (SSI);
      R7 = R10 + R13;
      I3 = R7;
      R13 = R13 + R5, DM(15, I0) = F9;
      I2 = R13;
      F14 = FLOAT R0;
      NOP;
      F0 = F9 - F14, F12 = DM(0, I3);
      F9 = DM(1, I3);
      F7 = F9 - F12, F13 = DM(0, I2);
      F9 = F0 * F7, F11 = DM(1, I2);
      F7 = F11 - F13;
      LCNTR = R15, DO wr_uorg_hwend_256. UNTIL LCE;
      F9 = F0 * F7, F12 = F9 + F12;
      F1 = F13 + F9, F13 = DM(15, I0);
      F9 = F13 + F8;
      COMP(F9, F4);
      IF GE F9 = F9 - F4;
      R0 = TRUNC F9;
      R13 = R0 * R3 (SSI);
      R7 = R10 + R13;
      I3 = R7;
      R13 = R13 + R5, DM(15, I0) = F9;
      I2 = R13;
      F14 = FLOAT R0, F11 = DM(I1, 2);
      F7 = F12 - F1;
      F7 = F2 * F7, F0 = F9 - F14, F12 = DM(0, I3);
      F1 = F1 + F7, F9 = DM(1, I3);
      F14 = F1 * F6, F7 = F9 - F12, F13 = DM(0, I2);
      F9 = F0 * F7, F1 = F11 + F14, F11 = DM(1, I2);
.GLOBAL wr_uorg_hwend_256.;
wr_uorg_hwend_256.:
      F7 = F11 - F13, DM(-2, I1) = F1;
      F9 = F0 * F7, F12 = F9 + F12;
      F1 = F13 + F9;
      NOP;
      NOP;
      NOP;
      NOP;
      NOP;
      NOP;
      NOP;
      NOP;
      NOP;
      R12 = PASS R12, F11 = DM(I1, 2);
      F7 = F12 - F1;
      F7 = F2 * F7;
      F1 = F1 + F7;
      F14 = F1 * F6;
      F1 = F11 + F14;
      DM(-2, I1) = F1;
      I12 = DM(-59, I5);
      JUMP (M14, I12);
.GLOBAL wr_uorg_rt_o_plain_y.;
wr_uorg_rt_o_plain_y.:
      DM(-58, I5) = I12;                // the return address, in its own word
      R12 = -0x6efffbb4;
      I1 = R12;
      R14 = DM(37, I5);
      R0 = 0x43800000;                  // 256.0
      R4 = 0x4;
      R13 = DM(91, I5);
      R6 = DM(36, I5);
      R15 = 0x1e;
      F8 = DM(15, I0);
      F9 = F8 + F14;
      NOP;
      COMP(F9, F0);
      IF GE F9 = F9 - F0;
      R8 = TRUNC F9;
      F12 = FLOAT R8;
      NOP;
      R2 = R8 * R4 (SSI);
      R7 = R13 + R2;
      F1 = F9 - F12, DM(15, I0) = F9;
      I2 = R7;
      F8 = DM(15, I0);
      F9 = F8 + F14;
      NOP;
      COMP(F9, F0);
      LCNTR = R15, DO wr_uorg_hwend_257. UNTIL LCE;
      IF GE F9 = F9 - F0;
      R8 = TRUNC F9, F10 = DM(1, I2);
      F12 = FLOAT R8, F3 = DM(0, I2);
      F5 = F10 - F3;
      R2 = R8 * R4 (SSI), F10 = DM(I1, 2);
      R7 = R13 + R2;
      F8 = F1 * F5, F1 = F9 - F12, DM(15, I0) = F9;
      I2 = R7;
      F2 = F3 + F8, F8 = DM(15, I0);
      F8 = F2 * F6, F9 = F8 + F14;
      F8 = F10 + F8;
.GLOBAL wr_uorg_hwend_257.;
wr_uorg_hwend_257.:
      COMP(F9, F0), DM(-2, I1) = F8;
      IF GE F9 = F9 - F0;
      R8 = TRUNC F9, F10 = DM(1, I2);
      F12 = FLOAT R8, F3 = DM(0, I2);
      F5 = F10 - F3;
      R2 = R8 * R4 (SSI), F10 = DM(I1, 2);
      R7 = R13 + R2;
      F8 = F1 * F5, F1 = F9 - F12, DM(15, I0) = F9;
      I2 = R7;
      F2 = F3 + F8;
      F8 = F2 * F6;
      F8 = F10 + F8;
      DM(-2, I1) = F8;
      NOP;
      F10 = DM(1, I2);
      F3 = DM(0, I2);
      F5 = F10 - F3;
      R11 = PASS R11, F10 = DM(I1, 2);
      NOP;
      F8 = F1 * F5;
      NOP;
      F2 = F3 + F8;
      F8 = F2 * F6;
      F8 = F10 + F8;
      DM(-2, I1) = F8;
      I12 = DM(-58, I5);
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
      IF EQ JUMP 0x81ebbc;                   // -> wr_uorg_else_258.
      R0 = LSHIFT R0 BY -16;
.GLOBAL wr_uorg_else_258.;
wr_uorg_else_258.:
      R12 = 0xffff;
      R0 = R0 AND R12;
      JUMP (M14, I12);
.GLOBAL wr_uorg_sub_o_exp2.;
wr_uorg_sub_o_exp2.:
      F15 = PASS F0;
      R12 = -0x3d040000;                // -126.0
      COMP(F15, F12);
      IF GE JUMP 0x81ebcf;                   // -> wr_uorg_else_259.
      R15 = R15 - R15;                  // 0.0
      JUMP 0x81ec0e;                         // -> wr_uorg_fi_260.
.GLOBAL wr_uorg_else_259.;
wr_uorg_else_259.:
      R12 = 0x42fe0000;                 // 127.0
      F15 = MIN(F15, F12);
      R13 = TRUNC F15;
      R12 = R12 - R12;                  // 0
      F14 = FLOAT R13 BY R12;
      COMP(F15, F14);
      IF GE JUMP 0x81ebe4;                   // -> wr_uorg_else_261.
      R12 = 0x3f800000;                 // 1.0
      F14 = F14 - F12;
      R12 = 0x1;
      R13 = R13 - R12;
.GLOBAL wr_uorg_else_261.;
wr_uorg_else_261.:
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
.GLOBAL wr_uorg_fi_260.;
wr_uorg_fi_260.:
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
      IF GE JUMP 0x81ec49;                   // -> wr_uorg_else_262.
      R12 = 0x3f800000;                 // 1.0
      F13 = F13 - F12;
.GLOBAL wr_uorg_else_262.;
wr_uorg_else_262.:
      F15 = F15 - F13;
      R12 = 0x3e800000;                 // 0.25
      COMP(F15, F12);
      IF LE JUMP 0x81ec59;                   // -> wr_uorg_else_263.
      R12 = 0x3f000000;                 // 0.5
      F15 = F12 - F15;
      JUMP 0x81ec65;                         // -> wr_uorg_fi_264.
.GLOBAL wr_uorg_else_263.;
wr_uorg_else_263.:
      R12 = -0x41800000;                // -0.25
      COMP(F15, F12);
      IF GE JUMP 0x81ec65;                   // -> wr_uorg_else_265.
      R12 = -0x41000000;                // -0.5
      F15 = F12 - F15;
.GLOBAL wr_uorg_else_265.;
wr_uorg_else_265.:
.GLOBAL wr_uorg_fi_264.;
wr_uorg_fi_264.:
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
      IF GT JUMP 0x81ecd7;                   // -> wr_uorg_else_266.
      R15 = R15 - R15;                  // 0.0
      JUMP 0x81ed49;                         // -> wr_uorg_fi_267.
.GLOBAL wr_uorg_else_266.;
wr_uorg_else_266.:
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
.GLOBAL wr_uorg_fi_267.;
wr_uorg_fi_267.:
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
      IF GE JUMP 0x81ed65;                   // -> wr_uorg_else_268.
      R12 = 0x3f800000;                 // 1.0
      F13 = F13 - F12;
.GLOBAL wr_uorg_else_268.;
wr_uorg_else_268.:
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
      IF LE JUMP 0x81ed84;                   // -> wr_uorg_else_269.
      R12 = 0x3f000000;                 // 0.5
      F15 = F12 - F15;
      JUMP 0x81ed90;                         // -> wr_uorg_fi_270.
.GLOBAL wr_uorg_else_269.;
wr_uorg_else_269.:
      R12 = -0x41800000;                // -0.25
      COMP(F15, F12);
      IF GE JUMP 0x81ed90;                   // -> wr_uorg_else_271.
      R12 = -0x41000000;                // -0.5
      F15 = F12 - F15;
.GLOBAL wr_uorg_else_271.;
wr_uorg_else_271.:
.GLOBAL wr_uorg_fi_270.;
wr_uorg_fi_270.:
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
