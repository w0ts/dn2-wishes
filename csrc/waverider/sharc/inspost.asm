// inspost.asm -- the stereo inserts after the pan, CHOR and WIDE (docs/design/effects/inserts.md). GENERATED
// by scripts/gen_inserts_asm.py from dnfw.inserts.post; do not edit by hand.

.SECTION/PM seg_pmco;

.GLOBAL wr_inpost.;
wr_inpost.:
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
      R8 = EMUCLK;                      // the inserts' time: this pass from here
      DM(0x2de0f0) = R8;
      R9 = DM(0x2de028);
      R8 = R8 - R9;                     // since our voices ..
      R9 = DM(0x2de0ec);
      R8 = R8 - R9;                     // .. the stock's time done before this pass
      R9 = DM(0x2ddff8);
      R8 = R8 + R9;
      R9 = DM(0x2de01c);
      R8 = MIN(R8, R9);
      R9 = DM(0x2ddff8);
      R8 = R8 - R9;                     // held to TAIL - REST_OUT: the output stage is always to come
      R9 = 0x0;
      R8 = MAX(R8, R9);
      R9 = DM(0x2de0e8);
      R9 = PASS R9;
      IF EQ JUMP 0xbd5feb;                   // -> wr_ip_isz_1.
      R9 = R9 + R8;                     // no longer to come
.GLOBAL wr_ip_isz_1.;
wr_ip_isz_1.:
      DM(0x2ddff0) = R9;
      R9 = PASS R9;
      IF EQ JUMP 0xbd6002;                   // -> wr_ip_irz_2.
      R8 = EMUCLK;
      R8 = R9 - R8;                     // the room before this pass's deadline ..
      R9 = DM(0x2de13c);
      R8 = R8 + R9;                     // .. from here, in the frame
      R9 = DM(0x2e1748);
      R8 = MIN(R8, R9);
      DM(0x2e1748) = R8;
.GLOBAL wr_ip_irz_2.;
wr_ip_irz_2.:
      R0 = DM(0x2e3808);
      R0 = PASS R0;
      IF EQ JUMP 0xbd64b9;                   // -> wr_ip_else_3.
      R0 = 0x0;
      DM(0x2e3d90) = R0;
      R0 = 0x10;
      DM(0x2e3d84) = R0;
.GLOBAL wr_ip_slot_4.;
wr_ip_slot_4.:
      R0 = DM(0x2e3d90);
      DM(0x2e3d80) = R0;
      R1 = 0x0;
      DM(0x2e3d94) = R1;
      R0 = DM(0x2e3d80);
      R1 = LSHIFT R0 BY 7;
      R2 = LSHIFT R0 BY 4;
      R12 = 0x200adb00;
      R3 = R12 + R1;
      R12 = PASS R3;
      R3 = R12 + R2;
      I4 = R3;
      R5 = DM(33, I4);
      R6 = 0x3f000000;                  // 0.5
      COMP(F5, F6);
      IF LE JUMP 0xbd60e7;                   // -> wr_ip_else_5.
      R6 = 0x0;                         // 0.0
      DM(33, I4) = R6;
      R0 = DM(0x2e3d80);
      R1 = LSHIFT R0 BY 8;
      R12 = 0x257ee8;
      R1 = R12 + R1;
      I0 = R1;
      I2 = R1;
      R12 = 0x80;
      R1 = R12 + R1;
      I1 = R1;
      I3 = R1;
      R7 = 0x0;                         // 0.0
      R0 = 0x20;
      DM(0x2e3e84) = R0;
.GLOBAL wr_ip_loop_6.;
wr_ip_loop_6.:
      R8 = DM(I0, M6);
      R9 = DM(I1, M6);
      F8 = F8 + F9;
      R10 = 0x0;                        // 0.0
      F10 = F10 - F8;
      F8 = MAX(F8, F10);
      F7 = F7 + F8;
      R0 = DM(0x2e3e84);
      R0 = R0 - 1;
      DM(0x2e3e84) = R0;
      IF NE JUMP 0xbd605c;                   // -> wr_ip_loop_6.
      R12 = 0x3f000000;                 // 0.5
      F7 = F7 * F12;
      R6 = DM(32, I4);
      R12 = 0x3089705f;                 // 9.999999717180685e-10
      F6 = MAX(F6, F12);
      R12 = 0x7ef311c7;
      R8 = R12 - R6;
      F13 = F6 * F8;
      R12 = 0x40000000;                 // 2.0
      F13 = F12 - F13;
      F8 = F8 * F13;
      F13 = F6 * F8;
      F13 = F12 - F13;
      F8 = F8 * F13;
      F13 = F6 * F8;
      F13 = F12 - F13;
      F8 = F8 * F13;
      F7 = F7 * F8;
      R12 = 0x40800000;                 // 4.0
      F7 = MIN(F7, F12);
      R9 = DM(34, I4);
      DM(34, I4) = R7;
      F10 = F7 - F9;
      R12 = 0x3d000000;                 // 0.03125
      F10 = F10 * F12;
      R0 = DM(0x2e3d80);
      R1 = LSHIFT R0 BY 8;
      R12 = 0x257ee8;
      R1 = R12 + R1;
      I0 = R1;
      I2 = R1;
      R12 = 0x80;
      R1 = R12 + R1;
      I1 = R1;
      I3 = R1;
      R1 = DM(0x2e3d80);
      R2 = LSHIFT R1 BY 7;
      R3 = LSHIFT R1 BY 4;
      R12 = 0x200adb00;
      R2 = R12 + R2;
      R12 = PASS R2;
      R2 = R12 + R3;
      I4 = R2;
      R0 = 0x20;
      DM(0x2e3e84) = R0;
.GLOBAL wr_ip_loop_7.;
wr_ip_loop_7.:
      F9 = F9 + F10;
      R5 = DM(I4, M6);
      F5 = F5 * F9, R6 = DM(I0, M6);
      F6 = F6 + F5;
      DM(I2, M6) = F6;
      R6 = DM(I1, M6);
      F6 = F6 - F5;
      DM(I3, M6) = F6;
      R0 = DM(0x2e3e84);
      R0 = R0 - 1;
      DM(0x2e3e84) = R0;
      IF NE JUMP 0xbd60d0;                   // -> wr_ip_loop_7.
      JUMP 0xbd60eb;                         // -> wr_ip_fi_8.
.GLOBAL wr_ip_else_5.;
wr_ip_else_5.:
      R6 = 0x0;                         // 0.0
      DM(34, I4) = R6;
.GLOBAL wr_ip_fi_8.;
wr_ip_fi_8.:
      R0 = DM(0x2e3d80);
      R1 = LSHIFT R0 BY -1;
      R1 = LSHIFT R1 BY 2;
      R12 = 0x257898;
      R2 = R12 + R1;
      I4 = R2;
      R3 = DM(0, I4);
      R12 = 0x1;
      R1 = R0 AND R12;
      R1 = PASS R1;
      IF EQ JUMP 0xbd6108;                   // -> wr_ip_else_9.
      R3 = LSHIFT R3 BY -16;
.GLOBAL wr_ip_else_9.;
wr_ip_else_9.:
      R12 = 0xffff;
      R3 = R3 AND R12;
      DM(0x2e3d88) = R3;
      R5 = 0x0;
      R3 = DM(0x2e3d88);
      R12 = 0xf;
      COMP(R3, R12);
      IF GT JUMP 0xbd6148;                   // -> wr_ip_else_10.
      R0 = DM(0x2e3d88);
      R1 = LSHIFT R0 BY 7;
      R0 = DM(0x2e3d94);
      R0 = LSHIFT R0 BY 5;
      R12 = PASS R1;
      R1 = R12 + R0;
      R12 = 0x2e3000;
      R2 = R12 + R1;
      DM(0x2e3d98) = R2;
      I4 = R2;
      R3 = DM(0, I4);
      R12 = 0xf;
      R5 = R3 AND R12;
      R5 = PASS R5;
      IF NE JUMP 0xbd6148;                   // -> wr_ip_else_11.
      R3 = PASS R3;
      IF EQ JUMP 0xbd6148;                   // -> wr_ip_else_12.
      R5 = LSHIFT R3 BY -4;
      R12 = 0xf;
      R5 = R12 + R5;
.GLOBAL wr_ip_else_12.;
wr_ip_else_12.:
.GLOBAL wr_ip_else_11.;
wr_ip_else_11.:
.GLOBAL wr_ip_else_10.;
wr_ip_else_10.:
      DM(0x2e3d8c) = R5;
      R0 = DM(0x2e3d80);
      R1 = LSHIFT R0 BY 2;
      R12 = 0x2e0e44;
      R1 = R12 + R1;
      I4 = R1;
      R0 = DM(0, I4);
      R0 = LSHIFT R0 BY 7;
      R0 = LSHIFT R0 BY -31;
      R0 = PASS R0;
      IF EQ JUMP 0xbd6169;                   // -> wr_ip_else_13.
      R1 = 0x0;
      DM(0x2e3d8c) = R1;
.GLOBAL wr_ip_else_13.;
wr_ip_else_13.:
      R5 = DM(0x2e3d8c);
      R12 = 0x1e;
      R6 = MIN(R5, R12);
      R7 = 0x1;
      F7 = FLOAT R7 BY R6;
      R7 = TRUNC F7;
      R12 = 0x2030;
      R7 = R7 AND R12;
      R7 = PASS R7;
      IF EQ JUMP 0xbd6491;                   // -> wr_ip_else_14.
      R0 = DM(0x2e3d90);
      R1 = LSHIFT R0 BY 5;
      R12 = 0x2e3a80;
      R2 = R12 + R1;
      DM(0x2e3d9c) = R2;
      R8 = LSHIFT R0 BY 12;
      R9 = LSHIFT R0 BY 4;
      R8 = R8 + R9;
      R12 = -0x7daefff4;
      R1 = R12 + R8;
      DM(0x2e3da0) = R1;
      R12 = 0x200a7440;
      R1 = R12 + R9;
      DM(0x200a7540) = R1;
      R0 = DM(0x2e3d80);
      R1 = LSHIFT R0 BY 8;
      R12 = 0x257ee8;
      R1 = R12 + R1;
      DM(0x2e3da4) = R1;
      R12 = 0x80;
      R1 = R12 + R1;
      DM(0x2e3da8) = R1;
      R5 = DM(0x2e3d8c);
      R6 = 0x5;
      COMP(R5, R6);
      IF NE JUMP 0xbd61d0;                   // -> wr_ip_else_15.
      R2 = DM(0x2e3d98);
      I4 = R2;
      R0 = DM(6, I4);
      R1 = 0x3f;
      COMP(R0, R1);
      IF LE JUMP 0xbd61d0;                   // -> wr_ip_else_16.
      R12 = 0x10;
      R5 = R5 OR R12;
.GLOBAL wr_ip_else_16.;
wr_ip_else_16.:
.GLOBAL wr_ip_else_15.;
wr_ip_else_15.:
      DM(0x2e3e90) = R5;
      R2 = DM(0x2e3d9c);
      I4 = R2;
      R7 = DM(7, I4);
      R6 = DM(6, I4);
      R5 = DM(0x2e3e90);
      R8 = DM(0x2e3d88);
      R9 = 0x0;
      COMP(R7, R5);
      IF EQ JUMP 0xbd61ea;                   // -> wr_ip_else_17.
      R9 = 0x1;
.GLOBAL wr_ip_else_17.;
wr_ip_else_17.:
      COMP(R6, R8);
      IF EQ JUMP 0xbd61f0;                   // -> wr_ip_else_18.
      R9 = 0x1;
.GLOBAL wr_ip_else_18.;
wr_ip_else_18.:
      DM(0x2e3e98) = R9;
      R9 = PASS R9;
      IF EQ JUMP 0xbd6221;                   // -> wr_ip_else_19.
      R2 = DM(0x2e3d9c);
      I4 = R2;
      R9 = 0x0;
      DM(0, I4) = R9;
      DM(1, I4) = R9;
      DM(2, I4) = R9;
      DM(3, I4) = R9;
      DM(4, I4) = R9;
      DM(5, I4) = R9;
      R8 = DM(0x2e3d88);
      R5 = DM(0x2e3e90);
      DM(6, I4) = R8;
      DM(7, I4) = R5;
      R2 = DM(0x200a7540);
      I4 = R2;
      DM(0, I4) = R9;
      DM(1, I4) = R9;
      DM(2, I4) = R9;
      DM(3, I4) = R9;
.GLOBAL wr_ip_else_19.;
wr_ip_else_19.:
      R2 = DM(0x2e3d9c);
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
      R2 = DM(0x2e3d98);
      R12 = 0x4;
      R2 = R12 + R2;
      I4 = R2;
      R2 = 0x2e3dac;
      I1 = R2;
      R9 = 0x0;
      R2 = 0x3c010204;                  // 0.007874015718698502
      R11 = 0x7;
.GLOBAL wr_ip_loop_20.;
wr_ip_loop_20.:
      R8 = DM(I4, M6);
      F8 = FLOAT R8 BY R9;
      F8 = F8 * F2;
      DM(I1, M6) = F8;
      R11 = R11 - 1;
      IF NE JUMP 0xbd6259;                   // -> wr_ip_loop_20.
      R5 = DM(0x2e3d8c);
      R6 = 0x5;
      COMP(R5, R6);
      IF NE JUMP 0xbd6273;                   // -> wr_ip_else_21.
      R1 = 0x125c;
      DM(0x200a7544) = R1;
      JUMP 0xbd6289;                         // -> wr_ip_fi_22.
.GLOBAL wr_ip_else_21.;
wr_ip_else_21.:
      R5 = DM(0x2e3d8c);
      R6 = 0xd;
      COMP(R5, R6);
      IF NE JUMP 0xbd6284;                   // -> wr_ip_else_23.
      R1 = 0x1644;
      DM(0x200a7544) = R1;
      JUMP 0xbd6289;                         // -> wr_ip_fi_24.
.GLOBAL wr_ip_else_23.;
wr_ip_else_23.:
      R1 = 0x2c88;
      DM(0x200a7544) = R1;
.GLOBAL wr_ip_fi_24.;
wr_ip_fi_24.:
.GLOBAL wr_ip_fi_22.;
wr_ip_fi_22.:
      R2 = DM(0x200a7540);
      I4 = R2;
      R3 = DM(2, I4);
      R12 = 0x1;
      COMP(R3, R12);
      IF NE JUMP 0xbd6299;                   // -> wr_ip_else_25.
      DM(0x2e3e98) = R3;
.GLOBAL wr_ip_else_25.;
wr_ip_else_25.:
      R0 = DM(0x2e3e98);
      R0 = PASS R0;
      IF EQ JUMP 0xbd62aa;                   // -> wr_ip_else_26.
      R1 = DM(0x200a7544);
      R12 = 0x2f44;
      R1 = R12 + R1;
      DM(0x200a7544) = R1;
.GLOBAL wr_ip_else_26.;
wr_ip_else_26.:
      R2 = DM(0x2e3da4);
      I0 = R2;
      R0 = DM(0, I0);
      DM(0x200a7550) = R0;
      R1 = DM(31, I0);
      DM(0x200a7554) = R1;
      R2 = DM(0x2e3da8);
      I0 = R2;
      R0 = DM(0, I0);
      DM(0x200a7558) = R0;
      R1 = DM(31, I0);
      DM(0x200a755c) = R1;
      R9 = 0x1;
      R10 = DM(0x2ddff0);
      R10 = PASS R10;
      IF EQ JUMP 0xbd62e3;                   // -> wr_ip_else_27.
      R8 = EMUCLK;
      R9 = DM(0x2de13c);
      R8 = R8 - R9;
      R9 = DM(0x200a7544);
      R8 = R8 + R9;
      R9 = 0x1;
      COMP(R8, R10);
      IF LE JUMP 0xbd62e3;                   // -> wr_ip_else_28.
      R9 = 0x0;
.GLOBAL wr_ip_else_28.;
wr_ip_else_28.:
.GLOBAL wr_ip_else_27.;
wr_ip_else_27.:
      R2 = DM(0x200a7540);
      I4 = R2;
      R3 = DM(2, I4);
      R9 = PASS R9;
      IF EQ JUMP 0xbd6304;                   // -> wr_ip_else_29.
      R0 = 0x0;
      R3 = PASS R3;
      IF EQ JUMP 0xbd6301;                   // -> wr_ip_else_30.
      R12 = 0x1;
      R3 = R3 - R12;
      DM(2, I4) = R3;
      R0 = 0x3;
      R3 = PASS R3;
      IF NE JUMP 0xbd6301;                   // -> wr_ip_else_31.
      R0 = 0x1;
.GLOBAL wr_ip_else_31.;
wr_ip_else_31.:
.GLOBAL wr_ip_else_30.;
wr_ip_else_30.:
      JUMP 0xbd6310;                         // -> wr_ip_fi_32.
.GLOBAL wr_ip_else_29.;
wr_ip_else_29.:
      R0 = 0x3;
      R3 = PASS R3;
      IF NE JUMP 0xbd630c;                   // -> wr_ip_else_33.
      R0 = 0x2;
.GLOBAL wr_ip_else_33.;
wr_ip_else_33.:
      R3 = 0x40;
      DM(2, I4) = R3;
.GLOBAL wr_ip_fi_32.;
wr_ip_fi_32.:
      DM(0x200a7548) = R0;
      R1 = 0x2;
      COMP(R0, R1);
      IF LT JUMP 0xbd635a;                   // -> wr_ip_else_34.
      R1 = 0x3;
      COMP(R0, R1);
      IF NE JUMP 0xbd6339;                   // -> wr_ip_else_35.
      R1 = 0x0;
      R12 = 0xf;
      R9 = MIN(R1, R12);
      R9 = LSHIFT R9 BY 2;
      R12 = 0x2e1700;
      R9 = R12 + R9;
      I4 = R9;
      R8 = DM(0, I4);
      R12 = 0x1;
      R8 = R8 + R12;
      DM(0, I4) = R8;
      JUMP 0xbd635a;                         // -> wr_ip_fi_36.
.GLOBAL wr_ip_else_35.;
wr_ip_else_35.:
      R8 = DM(0x2de0f4);
      R9 = 0x1;
      R8 = R8 + R9;
      DM(0x2de0f4) = R8;
      R1 = DM(0x2e3d8c);
      R12 = 0xf;
      R9 = MIN(R1, R12);
      R9 = LSHIFT R9 BY 2;
      R12 = 0x2e1700;
      R9 = R12 + R9;
      I4 = R9;
      R8 = DM(0, I4);
      R12 = 0x1;
      R8 = R8 + R12;
      DM(0, I4) = R8;
.GLOBAL wr_ip_fi_36.;
wr_ip_fi_36.:
.GLOBAL wr_ip_else_34.;
wr_ip_else_34.:
      R0 = DM(0x200a7548);
      R1 = 0x2;
      COMP(R0, R1);
      IF GE JUMP 0xbd63bd;                   // -> wr_ip_else_37.
      R0 = DM(0x200a7548);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP 0xbd6380;                   // -> wr_ip_else_38.
      R0 = 0x0;
      DM(0x2e3dc8) = R0;
      DM(0x2e3dcc) = R0;
      DM(0x2e3dd0) = R0;
      DM(0x2e3dd4) = R0;
      DM(0x2e3dd8) = R0;
      DM(0x2e3ddc) = R0;
.GLOBAL wr_ip_else_38.;
wr_ip_else_38.:
      R0 = DM(0x2e3e98);
      R0 = PASS R0;
      IF EQ JUMP 0xbd638d;                   // -> wr_ip_else_39.
      I12 = 0xbd638c;                        // return address - 1: wr_ip_ret_40. - 1
      JUMP 0xbd6521;                         // -> wr_ip_sub_ring0.
.GLOBAL wr_ip_ret_40.;
wr_ip_ret_40.:
.GLOBAL wr_ip_else_39.;
wr_ip_else_39.:
      R5 = DM(0x2e3d8c);
      R6 = 0x5;
      COMP(R5, R6);
      IF NE JUMP 0xbd63a1;                   // -> wr_ip_else_41.
      R12 = 0xbd639d;                        // return address - 1: wr_ip_gret_42. - 1
      I12 = R12;
      JUMP 0xbd666c;                         // -> wr_ip_gt_wide_run.
.GLOBAL wr_ip_gret_42.;
wr_ip_gret_42.:
      JUMP 0xbd63bd;                         // -> wr_ip_fi_57.
.GLOBAL wr_ip_else_41.;
wr_ip_else_41.:
      R5 = DM(0x2e3d8c);
      R6 = 0xd;
      COMP(R5, R6);
      IF NE JUMP 0xbd63b5;                   // -> wr_ip_else_58.
      R12 = 0xbd63b1;                        // return address - 1: wr_ip_jret_59. - 1
      I12 = R12;
      JUMP 0xbd666f;                         // -> wr_ip_juno.
.GLOBAL wr_ip_jret_59.;
wr_ip_jret_59.:
      JUMP 0xbd63bd;                         // -> wr_ip_fi_60.
.GLOBAL wr_ip_else_58.;
wr_ip_else_58.:
      R12 = 0xbd63bc;                        // return address - 1: wr_ip_gret_61. - 1
      I12 = R12;
      JUMP 0xbd6669;                         // -> wr_ip_gt_chor_run.
.GLOBAL wr_ip_gret_61.;
wr_ip_gret_61.:
.GLOBAL wr_ip_fi_60.;
wr_ip_fi_60.:
.GLOBAL wr_ip_fi_57.;
wr_ip_fi_57.:
.GLOBAL wr_ip_else_37.;
wr_ip_else_37.:
      R0 = DM(0x2e3da4);
      DM(0x200a754c) = R0;
      R2 = DM(0x200a7540);
      I4 = R2;
      R3 = DM(0x200a7548);
      R1 = 0x2;
      COMP(R3, R1);
      IF LT JUMP 0xbd63eb;                   // -> wr_ip_else_74.
      R1 = 0x2;
      COMP(R3, R1);
      IF NE JUMP 0xbd63df;                   // -> wr_ip_else_75.
      R0 = DM(0, I4);
      I12 = 0xbd63de;                        // return address - 1: wr_ip_ret_76. - 1
      JUMP 0xbd664f;                         // -> wr_ip_sub_ins_ramp.
.GLOBAL wr_ip_ret_76.;
wr_ip_ret_76.:
.GLOBAL wr_ip_else_75.;
wr_ip_else_75.:
      R0 = 0x0;                         // 0.0
      R2 = DM(0x200a7540);
      I4 = R2;
      DM(0, I4) = R0;
      JUMP 0xbd6414;                         // -> wr_ip_fi_77.
.GLOBAL wr_ip_else_74.;
wr_ip_else_74.:
      R1 = 0x1;
      COMP(R3, R1);
      IF NE JUMP 0xbd6402;                   // -> wr_ip_else_78.
      R2 = DM(0x200a754c);
      I0 = R2;
      R1 = DM(0, I0);
      R0 = DM(0x200a7550);
      F0 = F0 - F1;
      I12 = 0xbd6401;                        // return address - 1: wr_ip_ret_79. - 1
      JUMP 0xbd664f;                         // -> wr_ip_sub_ins_ramp.
.GLOBAL wr_ip_ret_79.;
wr_ip_ret_79.:
.GLOBAL wr_ip_else_78.;
wr_ip_else_78.:
      R2 = DM(0x200a754c);
      I0 = R2;
      R0 = DM(31, I0);
      R1 = DM(0x200a7554);
      F0 = F0 - F1;
      R2 = DM(0x200a7540);
      I4 = R2;
      DM(0, I4) = R0;
.GLOBAL wr_ip_fi_77.;
wr_ip_fi_77.:
      R0 = DM(0x2e3da8);
      DM(0x200a754c) = R0;
      R2 = DM(0x200a7540);
      I4 = R2;
      R3 = DM(0x200a7548);
      R1 = 0x2;
      COMP(R3, R1);
      IF LT JUMP 0xbd6442;                   // -> wr_ip_else_80.
      R1 = 0x2;
      COMP(R3, R1);
      IF NE JUMP 0xbd6436;                   // -> wr_ip_else_81.
      R0 = DM(1, I4);
      I12 = 0xbd6435;                        // return address - 1: wr_ip_ret_82. - 1
      JUMP 0xbd664f;                         // -> wr_ip_sub_ins_ramp.
.GLOBAL wr_ip_ret_82.;
wr_ip_ret_82.:
.GLOBAL wr_ip_else_81.;
wr_ip_else_81.:
      R0 = 0x0;                         // 0.0
      R2 = DM(0x200a7540);
      I4 = R2;
      DM(1, I4) = R0;
      JUMP 0xbd646b;                         // -> wr_ip_fi_83.
.GLOBAL wr_ip_else_80.;
wr_ip_else_80.:
      R1 = 0x1;
      COMP(R3, R1);
      IF NE JUMP 0xbd6459;                   // -> wr_ip_else_84.
      R2 = DM(0x200a754c);
      I0 = R2;
      R1 = DM(0, I0);
      R0 = DM(0x200a7558);
      F0 = F0 - F1;
      I12 = 0xbd6458;                        // return address - 1: wr_ip_ret_85. - 1
      JUMP 0xbd664f;                         // -> wr_ip_sub_ins_ramp.
.GLOBAL wr_ip_ret_85.;
wr_ip_ret_85.:
.GLOBAL wr_ip_else_84.;
wr_ip_else_84.:
      R2 = DM(0x200a754c);
      I0 = R2;
      R0 = DM(31, I0);
      R1 = DM(0x200a755c);
      F0 = F0 - F1;
      R2 = DM(0x200a7540);
      I4 = R2;
      DM(1, I4) = R0;
.GLOBAL wr_ip_fi_83.;
wr_ip_fi_83.:
      R2 = DM(0x2e3d9c);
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
      JUMP 0xbd64a2;                         // -> wr_ip_fi_86.
.GLOBAL wr_ip_else_14.;
wr_ip_else_14.:
      R0 = DM(0x2e3d90);
      R1 = LSHIFT R0 BY 5;
      R12 = 0x2e3a9c;
      R2 = R12 + R1;
      I4 = R2;
      R0 = 0x0;
      DM(0, I4) = R0;
.GLOBAL wr_ip_fi_86.;
wr_ip_fi_86.:
      R0 = DM(0x2e3d90);
      R12 = 0x1;
      R0 = R12 + R0;
      DM(0x2e3d90) = R0;
      R0 = DM(0x2e3d84);
      R0 = R0 - R12;
      DM(0x2e3d84) = R0;
      IF NE JUMP 0xbd6013;                   // -> wr_ip_slot_4.
      JUMP 0xbd64cc;                         // -> wr_ip_fi_87.
.GLOBAL wr_ip_else_3.;
wr_ip_else_3.:
      R1 = 0x2e3a9c;
      R0 = 0x0;
      R13 = 0x20;
      R11 = 0x10;
.GLOBAL wr_ip_loop_88.;
wr_ip_loop_88.:
      I4 = R1;
      DM(0, I4) = R0;
      R1 = R13 + R1;
      R11 = R11 - 1;
      IF NE JUMP 0xbd64c2;                   // -> wr_ip_loop_88.
.GLOBAL wr_ip_fi_87.;
wr_ip_fi_87.:
      R8 = EMUCLK;
      R9 = DM(0x2de0f0);
      R8 = R8 - R9;                     // this pass's time
      R9 = DM(0x2de0ec);
      R8 = R8 + R9;
      DM(0x2de0ec) = R8;
      ASTAT = DM(0x2e3e80);
      I0 = DM(0x2e3e68);
      I1 = DM(0x2e3e6c);
      I2 = DM(0x2e3e70);
      I3 = DM(0x2e3e74);
      I4 = DM(0x2e3e78);
      I12 = DM(0x2e3e7c);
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
      JUMP 0x1c1738;                    // the FX sends, entered as the engine called them
.GLOBAL wr_ip_sub_ring0.;
wr_ip_sub_ring0.:
      R1 = DM(0x2e3da0);
      I0 = R1;
      R0 = 0x0;                         // 0.0
      R11 = 0x80;
.GLOBAL wr_ip_loop_96.;
wr_ip_loop_96.:
      DM(I0, M6) = F0;
      DM(I0, M6) = F0;
      DM(I0, M6) = F0;
      DM(I0, M6) = F0;
      DM(I0, M6) = F0;
      DM(I0, M6) = F0;
      DM(I0, M6) = F0;
      DM(I0, M6) = F0;
      R11 = R11 - 1;
      IF NE JUMP 0xbd652a;                   // -> wr_ip_loop_96.
      JUMP (M14, I12);
.GLOBAL wr_ip_sub_exp2.;
wr_ip_sub_exp2.:
      R1 = -0x3d380000;                 // -100.0
      F0 = MAX(F0, F1);
      R1 = TRUNC F0;
      F2 = FLOAT R1;
      COMP(F2, F0);
      IF LE JUMP 0xbd654a;                   // -> wr_ip_else_97.
      R1 = R1 - 1;
      R3 = 0x3f800000;                  // 1.0
      F2 = F2 - F3;
.GLOBAL wr_ip_else_97.;
wr_ip_else_97.:
      F2 = F0 - F2;
      R0 = 0x3af86540;                  // 0.0018951073288917542
      F0 = F0 * F2;
      R3 = 0x3c129325;                  // 0.00894621480256319
      F0 = F0 + F3;
      F0 = F0 * F2;
      R3 = 0x3d64d0e6;                  // 0.055863283574581146
      F0 = F0 + F3;
      F0 = F0 * F2;
      R3 = 0x3e75e776;                  // 0.24014076590538025
      F0 = F0 + F3;
      F0 = F0 * F2;
      R3 = 0x3f317295;                  // 0.6931546330451965
      F0 = F0 + F3;
      F0 = F0 * F2;
      R3 = 0x3f7ffffe;                  // 0.9999998807907104
      F0 = F0 + F3;
      R12 = 0x7f;
      R1 = R12 + R1;
      R1 = LSHIFT R1 BY 23;
      F0 = F0 * F1;
      JUMP (M14, I12);
.GLOBAL wr_ip_sub_recip.;
wr_ip_sub_recip.:
      R1 = 0x7ef311c3;
      R1 = R1 - R0;
      R3 = 0x40000000;                  // 2.0
      F2 = F0 * F1;
      F2 = F3 - F2;
      F1 = F1 * F2;
      F2 = F0 * F1;
      F2 = F3 - F2;
      F1 = F1 * F2;
      F2 = F0 * F1;
      F2 = F3 - F2;
      F1 = F1 * F2;
      F0 = PASS F1;
      JUMP (M14, I12);
.GLOBAL wr_ip_sub_sine.;
wr_ip_sub_sine.:
      R1 = -0x1f;
      F0 = FLOAT R0 BY R1;
      R1 = 0x3f000000;                  // 0.5
      COMP(F0, F1);
      IF LE JUMP 0xbd659f;                   // -> wr_ip_else_98.
      R2 = 0x3f800000;                  // 1.0
      F0 = F2 - F0;
      JUMP 0xbd65ab;                         // -> wr_ip_fi_99.
.GLOBAL wr_ip_else_98.;
wr_ip_else_98.:
      R1 = -0x41000000;                 // -0.5
      COMP(F0, F1);
      IF GE JUMP 0xbd65ab;                   // -> wr_ip_else_100.
      R2 = -0x40800000;                 // -1.0
      F0 = F2 - F0;
.GLOBAL wr_ip_else_100.;
wr_ip_else_100.:
.GLOBAL wr_ip_fi_99.;
wr_ip_fi_99.:
      F2 = F0 * F0;
      R1 = 0x3d9f81e9;                  // 0.0778845027089119
      F1 = F1 * F2;
      R3 = -0x40e6cfad;                 // -0.5983936190605164
      F1 = F1 + F3;
      F1 = F1 * F2;
      R3 = 0x402334b4;                  // 2.5500917434692383
      F1 = F1 + F3;
      F1 = F1 * F2;
      R3 = -0x3f5aa21d;                 // -5.167710781097412
      F1 = F1 + F3;
      F1 = F1 * F2;
      R3 = 0x40490fdb;                  // 3.1415927410125732
      F1 = F1 + F3;
      F0 = F1 * F0;
      JUMP (M14, I12);
.GLOBAL wr_ip_sub_span.;
wr_ip_sub_span.:
      F8 = F0 + F1;
      R12 = 0x42000000;                 // 32.0
      F9 = F1 * F12;
      F9 = F0 + F9;
      F13 = MIN(F8, F9);
      F14 = MAX(F8, F9);
      R13 = TRUNC F13;
      R14 = TRUNC F14;
      R14 = R14 + 1;
      R13 = R13 - 1;
      R14 = LSHIFT R14 BY 2;
      R8 = R15 - R14;
      R12 = 0xc;
      R8 = R8 - R12;
      R13 = LSHIFT R13 BY 2;
      R9 = R15 - R13;
      R12 = 0x7c;
      R9 = R9 + R12;
      R11 = R9 - R8;
      R11 = LSHIFT R11 BY -2;
      R11 = R11 + 1;
      R12 = 0x30;
      R11 = MIN(R11, R12);
      R13 = PASS R6;
      R12 = 0x2e5400;
      I4 = R12;
      R6 = R12 - R8;
      R8 = PASS R8;
      IF GE JUMP 0xbd6632;                   // -> wr_ip_else_101.
      R12 = 0x1000;
      R14 = R8 + R12;
      R14 = R14 + R13;
      I3 = R14;
      R9 = -R8;
      R9 = LSHIFT R9 BY -2;
      R9 = MIN(R9, R11);
      R11 = R11 - R9;
      R8 = LSHIFT R9 BY 2;
      R12 = 0x2e5400;
      R8 = R12 + R8;
      R12 = 0x3;
      R9 = R12 + R9;
      R9 = LSHIFT R9 BY -2;
.GLOBAL wr_ip_loop_102.;
wr_ip_loop_102.:
      R14 = DM(I3, M6);
      DM(I4, M6) = F14;
      R14 = DM(I3, M6);
      DM(I4, M6) = F14;
      R14 = DM(I3, M6);
      DM(I4, M6) = F14;
      R14 = DM(I3, M6);
      DM(I4, M6) = F14;
      R9 = R9 - 1;
      IF NE JUMP 0xbd661f;                   // -> wr_ip_loop_102.
      I3 = R13;
      I4 = R8;
      JUMP 0xbd6636;                         // -> wr_ip_fi_103.
.GLOBAL wr_ip_else_101.;
wr_ip_else_101.:
      R14 = R8 + R13;
      I3 = R14;
.GLOBAL wr_ip_fi_103.;
wr_ip_fi_103.:
      R11 = PASS R11;
      IF EQ JUMP 0xbd664d;                   // -> wr_ip_else_104.
      R12 = 0x3;
      R11 = R12 + R11;
      R11 = LSHIFT R11 BY -2;
.GLOBAL wr_ip_loop_105.;
wr_ip_loop_105.:
      R14 = DM(I3, M6);
      DM(I4, M6) = F14;
      R14 = DM(I3, M6);
      DM(I4, M6) = F14;
      R14 = DM(I3, M6);
      DM(I4, M6) = F14;
      R14 = DM(I3, M6);
      DM(I4, M6) = F14;
      R11 = R11 - 1;
      IF NE JUMP 0xbd6641;                   // -> wr_ip_loop_105.
.GLOBAL wr_ip_else_104.;
wr_ip_else_104.:
      JUMP (M14, I12);
.GLOBAL wr_ip_sub_ins_ramp.;
wr_ip_sub_ins_ramp.:
      R1 = 0x3d000000;                  // 0.03125
      F1 = F0 * F1;
      R2 = DM(0x200a754c);
      I0 = R2;
      I1 = R2;
      R11 = 0x20;
.GLOBAL wr_ip_loop_106.;
wr_ip_loop_106.:
      F0 = F0 - F1, R2 = DM(I0, M6);
      F2 = F2 + F0;
      DM(I1, M6) = F2;
      R11 = R11 - 1;
      IF NE JUMP 0xbd665d;                   // -> wr_ip_loop_106.
      JUMP (M14, I12);
      NOP;                              // (never run: hwrules' BRANCH-WIN, the last subroutine's return is right before the table)
.GLOBAL wr_ip_gtab.;
wr_ip_gtab.:
.GLOBAL wr_ip_gt_chor_run.;
wr_ip_gt_chor_run.:
      JUMP 0xbd6672;                         // -> wr_ip_gnone.
.GLOBAL wr_ip_gt_wide_run.;
wr_ip_gt_wide_run.:
      JUMP 0xbd6672;                         // -> wr_ip_gnone.
.GLOBAL wr_ip_gt_juno_run.;
wr_ip_gt_juno_run.:
.GLOBAL wr_ip_juno.;
wr_ip_juno.:
      JUMP 0xbd6672;                         // -> wr_ip_gnone.
.GLOBAL wr_ip_gnone.;
wr_ip_gnone.:
      JUMP (M14, I12);                  // back to the caller
.wr_inpost..end:
      .type wr_inpost.,STT_FUNC;
