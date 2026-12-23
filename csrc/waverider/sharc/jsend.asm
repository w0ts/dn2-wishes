// jsend.asm -- JUNO in the stock chorus's slot on the FX bus (docs/design/effects/inserts.md "The chorus send"). GENERATED
// by scripts/gen_inserts_asm.py from dnfw.inserts.jsend; do not edit by hand.

.SECTION/PM seg_pmco;

.GLOBAL wr_jsend.;
wr_jsend.:
      DM(0x2e3e28) = R0;
      DM(0x2e3e2c) = R1;
      DM(0x2e3e30) = R2;
      DM(0x2e3e34) = R3;
      DM(0x2e3e38) = R4;
      DM(0x2e3e3c) = R5;
      DM(0x2e3e40) = R6;
      DM(0x2e3e44) = R7;
      DM(0x2e3e48) = R8;
      DM(0x2e3e4c) = R9;
      DM(0x2e3e50) = R10;
      DM(0x2e3e54) = R11;
      DM(0x2e3e58) = R12;
      DM(0x2e3e5c) = R13;
      DM(0x2e3e60) = R14;
      DM(0x2e3e64) = R15;
      DM(0x2e3e68) = I0;
      DM(0x2e3e6c) = I1;
      DM(0x2e3e70) = I2;
      DM(0x2e3e74) = I3;
      DM(0x2e3e78) = I4;
      DM(0x2e3e7c) = I12;
      DM(0x2e3e80) = ASTAT;
      R0 = DM(-0x7bfff104);
      R1 = 0x1;
      COMP(R0, R1);
      IF EQ JUMP 0xbda8e3;                   // -> wr_js_else_1.
      R2 = -0x7dab0000;
      I4 = R2;
      R9 = 0x0;
      DM(6, I4) = R9;
      I12 = 0xbda8dc;                        // return address - 1: wr_js_ret_2. - 1
      JUMP 0xbdaa36;                         // -> wr_js_sub_restore.
.GLOBAL wr_js_ret_2.;
wr_js_ret_2.:
      I12 = DM(0x2e3e7c);
      JUMP 0xb84d5c;                    // the stock chorus, entered as the bus called it
.GLOBAL wr_js_else_1.;
wr_js_else_1.:
      R9 = 0x0;
      R0 = DM(0x200accdc);
      R1 = 0x667000bd;
      COMP(R0, R1);
      IF EQ JUMP 0xbda8f1;                   // -> wr_js_else_3.
      R9 = 0x1;
.GLOBAL wr_js_else_3.;
wr_js_else_3.:
      R9 = PASS R9;
      IF NE JUMP 0xbda90a;                   // -> wr_js_else_4.
      R2 = -0x7dab0000;
      I4 = R2;
      R9 = 0x0;
      DM(6, I4) = R9;
      I12 = 0xbda903;                        // return address - 1: wr_js_ret_5. - 1
      JUMP 0xbdaa36;                         // -> wr_js_sub_restore.
.GLOBAL wr_js_ret_5.;
wr_js_ret_5.:
      I12 = DM(0x2e3e7c);
      JUMP 0xb84d5c;                    // the stock chorus, entered as the bus called it
.GLOBAL wr_js_else_4.;
wr_js_else_4.:
      R2 = -0x7dab0000;
      I4 = R2;
      R0 = DM(6, I4);
      R1 = 0x1;
      COMP(R0, R1);
      IF EQ JUMP 0xbda987;                   // -> wr_js_else_6.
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
.GLOBAL wr_js_loop_7.;
wr_js_loop_7.:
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
      IF NE JUMP 0xbda937;                   // -> wr_js_loop_7.
      R1 = -0x7fba6c74;
      I0 = R1;
      R11 = 0x44;
.GLOBAL wr_js_loop_8.;
wr_js_loop_8.:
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
      IF NE JUMP 0xbda952;                   // -> wr_js_loop_8.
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
.GLOBAL wr_js_loop_9.;
wr_js_loop_9.:
      I0 = R13;
      DM(I0, M6) = F0;
      DM(I0, M6) = F0;
      DM(I0, M6) = F0;
      R13 = R13 + R14, DM(I0, M6) = F0;
      R11 = R11 - 1;
      IF NE JUMP 0xbda97b;                   // -> wr_js_loop_9.
.GLOBAL wr_js_else_6.;
wr_js_else_6.:
      R2 = -0x7dab0000;
      I4 = R2;
      R8 = DM(0, I4);
      DM(0x2e3dc8) = R8;
      R8 = DM(1, I4);
      DM(0x2e3dcc) = R8;
      R8 = DM(2, I4);
      DM(0x2e3dd0) = R8;
      R8 = DM(3, I4);
      DM(0x2e3dd4) = R8;
      R8 = DM(4, I4);
      DM(0x2e3dd8) = R8;
      R8 = DM(5, I4);
      DM(0x2e3ddc) = R8;
      R13 = DM(0x2e3e58);
      I4 = R13;
      R14 = DM(1, I4);
      I4 = R14;
      R15 = DM(0, I4);
      I0 = R15;
      R15 = DM(1, I4);
      I1 = R15;
      R13 = DM(0x2e3e58);
      I4 = R13;
      R14 = DM(3, I4);
      I4 = R14;
      R15 = DM(0, I4);
      DM(0x2e3da4) = R15;
      I2 = R15;
      R15 = DM(1, I4);
      DM(0x2e3da8) = R15;
      I3 = R15;
      R11 = 0x20;
.GLOBAL wr_js_loop_10.;
wr_js_loop_10.:
      R8 = DM(I0, M6);
      DM(I2, M6) = F8;
      R9 = DM(I1, M6);
      DM(I3, M6) = F9;
      R11 = R11 - 1;
      IF NE JUMP 0xbda9d4;                   // -> wr_js_loop_10.
      R0 = -0x7daaffb4;
      DM(0x2e3da0) = R0;
      R0 = DM(0x25ce84);
      R0 = LSHIFT R0 BY -16;
      R12 = 0xffff;
      R0 = R0 AND R12;
      F0 = FLOAT R0;
      R1 = 0x38010204;                  // 3.075787390116602e-05
      F0 = F0 * F1;
      DM(0x2e3dac) = R0;
      R0 = DM(0x25ce88);
      R0 = R0 AND R12;
      F0 = FLOAT R0;
      F0 = F0 * F1;
      DM(0x2e3db0) = R0;
      R12 = 0xbdaa06;                        // return address - 1: wr_js_jret_11. - 1
      I12 = R12;
      JUMP 0xbd666d;                    // JUNO's one copy (inspost.asm wr_ip_juno.)
.GLOBAL wr_js_jret_11.;
wr_js_jret_11.:
      R2 = -0x7dab0000;
      I4 = R2;
      R8 = DM(0x2e3dc8);
      DM(0, I4) = R8;
      R8 = DM(0x2e3dcc);
      DM(1, I4) = R8;
      R8 = DM(0x2e3dd0);
      DM(2, I4) = R8;
      R8 = DM(0x2e3dd4);
      DM(3, I4) = R8;
      R8 = DM(0x2e3dd8);
      DM(4, I4) = R8;
      R8 = DM(0x2e3ddc);
      DM(5, I4) = R8;
      I12 = 0xbdaa2f;                        // return address - 1: wr_js_ret_12. - 1
      JUMP 0xbdaa36;                         // -> wr_js_sub_restore.
.GLOBAL wr_js_ret_12.;
wr_js_ret_12.:
      I12 = DM(M7, I6);
      JUMP (M14, I12) (DB);
      RFRAME;
      NOP;
.GLOBAL wr_js_sub_restore.;
wr_js_sub_restore.:
      ASTAT = DM(0x2e3e80);
      I0 = DM(0x2e3e68);
      I1 = DM(0x2e3e6c);
      I2 = DM(0x2e3e70);
      I3 = DM(0x2e3e74);
      I4 = DM(0x2e3e78);
      R0 = DM(0x2e3e28);
      R1 = DM(0x2e3e2c);
      R2 = DM(0x2e3e30);
      R3 = DM(0x2e3e34);
      R4 = DM(0x2e3e38);
      R5 = DM(0x2e3e3c);
      R6 = DM(0x2e3e40);
      R7 = DM(0x2e3e44);
      R8 = DM(0x2e3e48);
      R9 = DM(0x2e3e4c);
      R10 = DM(0x2e3e50);
      R11 = DM(0x2e3e54);
      R12 = DM(0x2e3e58);
      R13 = DM(0x2e3e5c);
      R14 = DM(0x2e3e60);
      R15 = DM(0x2e3e64);
      JUMP (M14, I12);
.wr_jsend..end:
      .type wr_jsend.,STT_FUNC;
