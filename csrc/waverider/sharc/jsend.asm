// jsend.asm -- JUNO in the stock chorus's slot on the FX bus (docs/design/effects/inserts.md "The chorus send"). GENERATED
// by scripts/gen_inserts_asm.py from dnfw.inserts.jsend; do not edit by hand.

.SECTION/PM seg_pmco;

.GLOBAL wr_jsend.;
wr_jsend.:
      DM(0x2e3de8) = R0;
      DM(0x2e3dec) = R1;
      DM(0x2e3df0) = R2;
      DM(0x2e3df4) = R3;
      DM(0x2e3df8) = R4;
      DM(0x2e3dfc) = R5;
      DM(0x2e3e00) = R6;
      DM(0x2e3e04) = R7;
      DM(0x2e3e08) = R8;
      DM(0x2e3e0c) = R9;
      DM(0x2e3e10) = R10;
      DM(0x2e3e14) = R11;
      DM(0x2e3e18) = R12;
      DM(0x2e3e1c) = R13;
      DM(0x2e3e20) = R14;
      DM(0x2e3e24) = R15;
      DM(0x2e3e28) = I0;
      DM(0x2e3e2c) = I1;
      DM(0x2e3e30) = I2;
      DM(0x2e3e34) = I3;
      DM(0x2e3e38) = I4;
      DM(0x2e3e3c) = I12;
      DM(0x2e3e40) = ASTAT;
      R0 = DM(-0x7bfff104);
      R1 = 0x1;
      COMP(R0, R1);
      IF EQ JUMP 0xbd0c63;                   // -> wr_js_else_1.
      R2 = -0x7dab0000;
      I4 = R2;
      R9 = 0x0;
      DM(6, I4) = R9;
      I12 = 0xbd0c5c;                        // return address - 1: wr_js_ret_2. - 1
      JUMP 0xbd0d8f;                         // -> wr_js_sub_restore.
.GLOBAL wr_js_ret_2.;
wr_js_ret_2.:
      I12 = DM(0x2e3e3c);
      JUMP 0xb84d5c;                    // the stock chorus, entered as the bus called it
.GLOBAL wr_js_else_1.;
wr_js_else_1.:
      R2 = -0x7dab0000;
      I4 = R2;
      R0 = DM(6, I4);
      R1 = 0x1;
      COMP(R0, R1);
      IF EQ JUMP 0xbd0ce0;                   // -> wr_js_else_3.
      R2 = -0x7dab0000;
      I4 = R2;
      R9 = 0x0;
      DM(0, I4) = R9;
      DM(1, I4) = R9;
      DM(2, I4) = R9;
      DM(3, I4) = R9;
      DM(4, I4) = R9;
      DM(5, I4) = R9;
      R9 = 0x1;
      DM(6, I4) = R9;
      R1 = -0x7daaffb4;
      I0 = R1;
      R0 = 0x0;                         // 0.0
      R11 = 0x40;
.GLOBAL wr_js_loop_4.;
wr_js_loop_4.:
      DM(I0, M6) = F0;
      DM(I0, M6) = F0;
      DM(I0, M6) = F0;
      DM(I0, M6) = F0;
      DM(I0, M6) = F0;
      DM(I0, M6) = F0;
      DM(I0, M6) = F0;
      DM(I0, M6) = F0;
      DM(I0, M6) = F0;
      DM(I0, M6) = F0;
      DM(I0, M6) = F0;
      DM(I0, M6) = F0;
      DM(I0, M6) = F0;
      DM(I0, M6) = F0;
      DM(I0, M6) = F0;
      DM(I0, M6) = F0;
      R11 = R11 - 1;
      IF NE JUMP 0xbd0c90;                   // -> wr_js_loop_4.
      R1 = -0x7fba6c74;
      I0 = R1;
      R11 = 0x44;
.GLOBAL wr_js_loop_5.;
wr_js_loop_5.:
      DM(I0, M6) = F0;
      DM(I0, M6) = F0;
      DM(I0, M6) = F0;
      DM(I0, M6) = F0;
      DM(I0, M6) = F0;
      DM(I0, M6) = F0;
      DM(I0, M6) = F0;
      DM(I0, M6) = F0;
      DM(I0, M6) = F0;
      DM(I0, M6) = F0;
      DM(I0, M6) = F0;
      DM(I0, M6) = F0;
      DM(I0, M6) = F0;
      DM(I0, M6) = F0;
      DM(I0, M6) = F0;
      DM(I0, M6) = F0;
      R11 = R11 - 1;
      IF NE JUMP 0xbd0cab;                   // -> wr_js_loop_5.
      R1 = -0x7fba5ae8;
      I0 = R1;
      DM(I0, M6) = F0;
      DM(I0, M6) = F0;
      R1 = -0x7fba5a78;
      I0 = R1;
      DM(I0, M6) = F0;
      DM(I0, M6) = F0;
      R13 = -0x7fba5a54;
      R14 = 0x24;
      R11 = 0x6;
.GLOBAL wr_js_loop_6.;
wr_js_loop_6.:
      I0 = R13;
      DM(I0, M6) = F0;
      DM(I0, M6) = F0;
      DM(I0, M6) = F0;
      R13 = R13 + R14, DM(I0, M6) = F0;
      R11 = R11 - 1;
      IF NE JUMP 0xbd0cd4;                   // -> wr_js_loop_6.
.GLOBAL wr_js_else_3.;
wr_js_else_3.:
      R2 = -0x7dab0000;
      I4 = R2;
      R8 = DM(0, I4);
      DM(0x2e3d88) = R8;
      R8 = DM(1, I4);
      DM(0x2e3d8c) = R8;
      R8 = DM(2, I4);
      DM(0x2e3d90) = R8;
      R8 = DM(3, I4);
      DM(0x2e3d94) = R8;
      R8 = DM(4, I4);
      DM(0x2e3d98) = R8;
      R8 = DM(5, I4);
      DM(0x2e3d9c) = R8;
      R13 = DM(0x2e3e18);
      I4 = R13;
      R14 = DM(1, I4);
      I4 = R14;
      R15 = DM(0, I4);
      I0 = R15;
      R15 = DM(1, I4);
      I1 = R15;
      R13 = DM(0x2e3e18);
      I4 = R13;
      R14 = DM(3, I4);
      I4 = R14;
      R15 = DM(0, I4);
      DM(0x2e3d64) = R15;
      I2 = R15;
      R15 = DM(1, I4);
      DM(0x2e3d68) = R15;
      I3 = R15;
      R11 = 0x20;
.GLOBAL wr_js_loop_7.;
wr_js_loop_7.:
      R8 = DM(I0, M6);
      DM(I2, M6) = F8;
      R9 = DM(I1, M6);
      DM(I3, M6) = F9;
      R11 = R11 - 1;
      IF NE JUMP 0xbd0d2d;                   // -> wr_js_loop_7.
      R0 = -0x7daaffb4;
      DM(0x2e3d60) = R0;
      R0 = DM(0x25ce84);
      R0 = LSHIFT R0 BY -16;
      R12 = 0xffff;
      R0 = R0 AND R12;
      F0 = FLOAT R0;
      R1 = 0x38010204;                  // 3.075787390116602e-05
      F0 = F0 * F1;
      DM(0x2e3d6c) = R0;
      R0 = DM(0x25ce88);
      R0 = R0 AND R12;
      F0 = FLOAT R0;
      F0 = F0 * F1;
      DM(0x2e3d70) = R0;
      R12 = 0xbd0d5f;                        // return address - 1: wr_js_jret_8. - 1
      I12 = R12;
      JUMP 0xbd88e0;                    // JUNO's one copy (inspost.asm wr_ip_juno.)
.GLOBAL wr_js_jret_8.;
wr_js_jret_8.:
      R2 = -0x7dab0000;
      I4 = R2;
      R8 = DM(0x2e3d88);
      DM(0, I4) = R8;
      R8 = DM(0x2e3d8c);
      DM(1, I4) = R8;
      R8 = DM(0x2e3d90);
      DM(2, I4) = R8;
      R8 = DM(0x2e3d94);
      DM(3, I4) = R8;
      R8 = DM(0x2e3d98);
      DM(4, I4) = R8;
      R8 = DM(0x2e3d9c);
      DM(5, I4) = R8;
      I12 = 0xbd0d88;                        // return address - 1: wr_js_ret_9. - 1
      JUMP 0xbd0d8f;                         // -> wr_js_sub_restore.
.GLOBAL wr_js_ret_9.;
wr_js_ret_9.:
      I12 = DM(M7, I6);
      JUMP (M14, I12) (DB);
      RFRAME;
      NOP;
.GLOBAL wr_js_sub_restore.;
wr_js_sub_restore.:
      ASTAT = DM(0x2e3e40);
      I0 = DM(0x2e3e28);
      I1 = DM(0x2e3e2c);
      I2 = DM(0x2e3e30);
      I3 = DM(0x2e3e34);
      I4 = DM(0x2e3e38);
      R0 = DM(0x2e3de8);
      R1 = DM(0x2e3dec);
      R2 = DM(0x2e3df0);
      R3 = DM(0x2e3df4);
      R4 = DM(0x2e3df8);
      R5 = DM(0x2e3dfc);
      R6 = DM(0x2e3e00);
      R7 = DM(0x2e3e04);
      R8 = DM(0x2e3e08);
      R9 = DM(0x2e3e0c);
      R10 = DM(0x2e3e10);
      R11 = DM(0x2e3e14);
      R12 = DM(0x2e3e18);
      R13 = DM(0x2e3e1c);
      R14 = DM(0x2e3e20);
      R15 = DM(0x2e3e24);
      JUMP (M14, I12);
.wr_jsend..end:
      .type wr_jsend.,STT_FUNC;
