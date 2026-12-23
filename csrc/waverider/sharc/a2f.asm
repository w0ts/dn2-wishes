// a2f.asm -- ANALOG 2's filters as filter machines (dnfw.engines.analog2.filters). GENERATED from
// dnfw.engines.analog2.filters.program; do not edit by hand.

.SECTION/PM seg_pmco;

.GLOBAL wr_a2f.;
wr_a2f.:
      R0 = 0x0;
      DM(0x2dda00) = R0;
      R0 = 0x8;
      DM(0x2dda04) = R0;
      R1 = 0xffff;
      R3 = 0x1;
      R9 = 0x33;
      R10 = 0x36;
      R11 = 0x39;
      R13 = 0x5;
      R14 = 0x6;
      R15 = 0x0;
.GLOBAL wr_a2f_ml_1.;
wr_a2f_ml_1.:
      R0 = DM(0x2dda00);
      R12 = 0x25c520;
      R2 = R12 + R0;
      I4 = R2;
      R4 = DM(0, I4);
      R5 = DM(8, I4);
      R6 = R4 AND R1;
      R7 = R5 AND R1;
      R8 = R15 + R15;
      COMP(R6, R9);
      IF EQ R8 = R8 + R3;
      COMP(R6, R10);
      IF EQ R8 = R8 + R3;
      COMP(R6, R11);
      IF EQ R8 = R8 + R3;
      COMP(R7, R13);
      IF GT R8 = R8 - R8;
      R12 = R14 - R7;
      COMP(R8, R15);
      IF NE R5 = R12 + R5;
      R6 = LSHIFT R4 BY -16;
      R7 = LSHIFT R5 BY -16;
      R8 = R15 + R15;
      COMP(R6, R9);
      IF EQ R8 = R8 + R3;
      COMP(R6, R10);
      IF EQ R8 = R8 + R3;
      COMP(R6, R11);
      IF EQ R8 = R8 + R3;
      COMP(R7, R13);
      IF GT R8 = R8 - R8;
      R12 = R14 - R7;
      R12 = LSHIFT R12 BY 16;
      COMP(R8, R15);
      IF NE R5 = R12 + R5;
      DM(8, I4) = R5;
      R8 = DM(0x2dda00);
      R12 = 0x4;
      R0 = R8 + R12;
      DM(0x2dda00) = R0;
      R0 = DM(0x2dda04);
      R12 = 0x1;
      R0 = R0 - R12;
      DM(0x2dda04) = R0;
      IF NE JUMP 0xbd671b;                   // -> wr_a2f_ml_1.
      R0 = 0x0;
      DM(0x2dda00) = R0;
      R0 = 0x10;
      DM(0x2dda04) = R0;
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
      IF EQ JUMP 0xbd67ae;                   // -> wr_a2f_isz_2.
      R9 = R9 + R8;                     // no longer to come
.GLOBAL wr_a2f_isz_2.;
wr_a2f_isz_2.:
      DM(0x2ddff0) = R9;
      R9 = PASS R9;
      IF EQ JUMP 0xbd67c5;                   // -> wr_a2f_irz_3.
      R8 = EMUCLK;
      R8 = R9 - R8;                     // the room before this pass's deadline ..
      R9 = DM(0x2de13c);
      R8 = R8 + R9;                     // .. from here, in the frame
      R9 = DM(0x2e1740);
      R8 = MIN(R8, R9);
      DM(0x2e1740) = R8;
.GLOBAL wr_a2f_irz_3.;
wr_a2f_irz_3.:
      R0 = 0x0;
      DM(0x2dda00) = R0;
      R0 = 0x10;
      DM(0x2dda04) = R0;
.GLOBAL wr_a2f_ml_4.;
wr_a2f_ml_4.:
      R0 = DM(0x2dda00);
      R1 = LSHIFT R0 BY 6;
      R12 = 0x2dd600;
      R1 = R12 + R1;
      DM(0x2dda0c) = R1;
      R0 = DM(0x2dda00);
      R1 = LSHIFT R0 BY -1;
      R1 = LSHIFT R1 BY 2;
      R12 = 0x257898;
      R2 = R12 + R1;
      I4 = R2;
      R3 = DM(0, I4);
      R12 = 0x1;
      R1 = R0 AND R12;
      R1 = PASS R1;
      IF EQ JUMP 0xbd67fa;                   // -> wr_a2f_else_5.
      R3 = LSHIFT R3 BY -16;
.GLOBAL wr_a2f_else_5.;
wr_a2f_else_5.:
      R12 = 0xffff;
      R3 = R3 AND R12;
      DM(0x2dda08) = R3;
      R5 = 0x0;
      R12 = 0xf;
      COMP(R3, R12);
      IF GT JUMP 0xbd683d;                   // -> wr_a2f_else_6.
      R0 = DM(0x2dda00);
      R1 = LSHIFT R0 BY -1;
      R1 = LSHIFT R1 BY 2;
      R12 = 0x25c540;
      R2 = R12 + R1;
      I4 = R2;
      R4 = DM(0, I4);
      R12 = 0x1;
      R1 = R0 AND R12;
      R1 = PASS R1;
      IF EQ JUMP 0xbd6826;                   // -> wr_a2f_else_7.
      R4 = LSHIFT R4 BY -16;
.GLOBAL wr_a2f_else_7.;
wr_a2f_else_7.:
      R12 = 0xffff;
      R4 = R4 AND R12;
      R12 = 0x7;
      R4 = R4 - R12;
      R6 = 0x0;
      COMP(R4, R6);
      IF LT JUMP 0xbd683d;                   // -> wr_a2f_else_8.
      R6 = 0x4;
      R12 = 0x1;
      COMP(R4, R6);
      IF GT JUMP 0xbd683d;                   // -> wr_a2f_else_9.
      R5 = R12 + R4;
.GLOBAL wr_a2f_else_9.;
wr_a2f_else_9.:
.GLOBAL wr_a2f_else_8.;
wr_a2f_else_8.:
.GLOBAL wr_a2f_else_6.;
wr_a2f_else_6.:
      R0 = DM(0x2dda0c);
      I2 = R0;
      R5 = PASS R5;
      IF NE JUMP 0xbd684d;                   // -> wr_a2f_else_10.
      R0 = 0x0;
      DM(12, I2) = R0;
      JUMP 0xbd68ed;                         // -> wr_a2f_fi_11.
.GLOBAL wr_a2f_else_10.;
wr_a2f_else_10.:
      DM(0x2dda50) = R5;
      R6 = DM(12, I2);
      R7 = DM(13, I2);
      R8 = DM(0x2dda08);
      R9 = 0x0;
      COMP(R6, R5);
      IF EQ JUMP 0xbd685f;                   // -> wr_a2f_else_12.
      R9 = 0x1;
.GLOBAL wr_a2f_else_12.;
wr_a2f_else_12.:
      COMP(R7, R8);
      IF EQ JUMP 0xbd6865;                   // -> wr_a2f_else_13.
      R9 = 0x1;
.GLOBAL wr_a2f_else_13.;
wr_a2f_else_13.:
      R9 = PASS R9;
      IF EQ JUMP 0xbd6883;                   // -> wr_a2f_else_14.
      R0 = DM(0x2dda0c);
      I3 = R0;
      R8 = 0x0;
      R11 = 0x10;
.GLOBAL wr_a2f_loop_15.;
wr_a2f_loop_15.:
      DM(I3, M6) = F8;
      R11 = R11 - 1;
      IF NE JUMP 0xbd6872;                   // -> wr_a2f_loop_15.
      R8 = -0x40800000;                 // -1.0
      DM(4, I2) = R8;
      DM(12, I2) = R5;
      R8 = DM(0x2dda08);
      DM(13, I2) = R8;
.GLOBAL wr_a2f_else_14.;
wr_a2f_else_14.:
      R8 = DM(0x2dda50);
      R10 = 0x0;
      R9 = 0x4;
      R12 = 0x2ee0;
      COMP(R8, R9);
      IF EQ R10 = R12 + R10;
      DM(0x2dda78) = R10;
      R10 = DM(0x2ddff0);
      R10 = PASS R10;
      IF EQ JUMP 0xbd68b4;                   // -> wr_a2f_a2go_16.
      R8 = EMUCLK;
      R9 = DM(0x2de13c);
      R8 = R8 - R9;                     // into the frame
      R9 = DM(0x2dda78);
      R8 = R8 + R9;                     // and this model's bound
      COMP(R8, R10);
      IF LE JUMP 0xbd68b4;                   // -> wr_a2f_a2go_16.
      R8 = DM(0x2de0f4);
      R9 = 0x1;
      R8 = R8 + R9;
      DM(0x2de0f4) = R8;
      JUMP 0xbd68ed;                         // -> wr_a2f_a2done_17.
.GLOBAL wr_a2f_a2go_16.;
wr_a2f_a2go_16.:
      R8 = DM(0x2dda50);
      R12 = -0x1;
      R8 = R8 + R12;
      DM(0x2dda98) = R8;
      R0 = DM(0x2dda00);
      R12 = 0x234;
      R8 = R0 * R12 (SSI);
      R12 = 0x2554b8;
      R8 = R12 + R8;
      DM(0x2dda10) = R8;
      R0 = DM(0x2dda00);
      R1 = LSHIFT R0 BY 2;
      R12 = 0x254a60;
      R1 = R12 + R1;
      I1 = R1;
      R0 = DM(0, I1);
      DM(0x2dda24) = R0;
      I12 = 0xbd68e3;                        // return address - 1: wr_a2f_sret_18. - 1
      JUMP 0xbd6966;                         // -> wr_a2f_slot.
.GLOBAL wr_a2f_sret_18.;
wr_a2f_sret_18.:
      R8 = DM(0x2dda7c);
      R9 = 0x1;
      R8 = R8 + R9;
      DM(0x2dda7c) = R8;
.GLOBAL wr_a2f_a2done_17.;
wr_a2f_a2done_17.:
.GLOBAL wr_a2f_fi_11.;
wr_a2f_fi_11.:
      R0 = DM(0x2de0f8);
      R0 = PASS R0;
      IF EQ JUMP 0xbd6907;                   // -> wr_a2f_else_19.
      R1 = 0x1;
      R12 = DM(0x2dda08);
      R1 = LSHIFT R1 BY R12;
      R12 = DM(0x2ddfe8);
      R1 = R1 OR R12;
      DM(0x2ddfe8) = R1;
      R1 = 0x0;
      DM(0x2de0f8) = R1;
.GLOBAL wr_a2f_else_19.;
wr_a2f_else_19.:
      R8 = DM(0x2dda00);
      R9 = 0x1;
      R8 = R8 + R9;
      DM(0x2dda00) = R8;
      R0 = DM(0x2dda04);
      R12 = 0x1;
      R0 = R0 - R12;
      DM(0x2dda04) = R0;
      IF NE JUMP 0xbd67cf;                   // -> wr_a2f_ml_4.
      R8 = EMUCLK;
      R9 = DM(0x2de0f0);
      R8 = R8 - R9;                     // this pass's time
      R9 = DM(0x2de0ec);
      R8 = R8 + R9;
      DM(0x2de0ec) = R8;
      JUMP 0xbc4200;                    // ping.asm's wr_ping, or FILTER 2's wr_f2cap, which JUMPs on to it
.GLOBAL wr_a2f_half.;
wr_a2f_half.:
      DM(0x2dddfc) = I12;
      R0 = DM(0x2dda98);
      R1 = 0x0;
      COMP(R0, R1);
      IF EQ JUMP 0xbd6957;                   // -> wr_a2f_gt_svf_run.
      R1 = 0x1;
      COMP(R0, R1);
      IF EQ JUMP 0xbd695a;                   // -> wr_a2f_gt_ladr_run.
      R1 = 0x2;
      COMP(R0, R1);
      IF EQ JUMP 0xbd695d;                   // -> wr_a2f_gt_ota_run.
      R1 = 0x3;
      COMP(R0, R1);
      IF EQ JUMP 0xbd6960;                   // -> wr_a2f_gt_diod_run.
      R1 = 0x4;
      COMP(R0, R1);
      IF EQ JUMP 0xbd6963;                   // -> wr_a2f_gt_ms20_run.
.GLOBAL wr_a2f_gnone.;
wr_a2f_gnone.:
      I12 = DM(0x2dddfc);
      NOP;
      JUMP (M14, I12);                  // back to the caller
      NOP;                              // (never run: hwrules' BRANCH-WIN, a return right before the table)
.GLOBAL wr_a2f_gtab.;
wr_a2f_gtab.:
.GLOBAL wr_a2f_gt_svf_run.;
wr_a2f_gt_svf_run.:
      JUMP 0xbd6950;                         // -> wr_a2f_gnone.
.GLOBAL wr_a2f_gt_ladr_run.;
wr_a2f_gt_ladr_run.:
      JUMP 0xbd6950;                         // -> wr_a2f_gnone.
.GLOBAL wr_a2f_gt_ota_run.;
wr_a2f_gt_ota_run.:
      JUMP 0xbd6950;                         // -> wr_a2f_gnone.
.GLOBAL wr_a2f_gt_diod_run.;
wr_a2f_gt_diod_run.:
      JUMP 0xbd6950;                         // -> wr_a2f_gnone.
.GLOBAL wr_a2f_gt_ms20_run.;
wr_a2f_gt_ms20_run.:
      JUMP 0xbd6950;                         // -> wr_a2f_gnone.
.GLOBAL wr_a2f_slot.;
wr_a2f_slot.:
      DM(0x2dddf8) = I12;
      R0 = 0x0;
      DM(0x2dda60) = R0;
      R8 = DM(0x2dda10);
      I4 = R8;
      R5 = DM(115, I4);
      R12 = 0x43000000;                 // 128.0
      F5 = F5 * F12;
      R12 = 0x0;                        // 0.0
      F5 = MAX(F5, F12);
      R12 = 0x42fe0000;                 // 127.0
      F5 = MIN(F5, F12);
      DM(0x2dda54) = R5;
      R5 = DM(116, I4);
      R12 = 0x43000000;                 // 128.0
      F5 = F5 * F12;
      R12 = 0x0;                        // 0.0
      F5 = MAX(F5, F12);
      R12 = 0x42fe0000;                 // 127.0
      F5 = MIN(F5, F12);
      DM(0x2dda58) = R5;
      R5 = DM(114, I4);
      R12 = 0x0;                        // 0.0
      F5 = MAX(F5, F12);
      R12 = 0x3f800000;                 // 1.0
      F5 = MIN(F5, F12);
      R12 = 0x40a00000;                 // 5.0
      F5 = F5 * F12;
      R5 = TRUNC F5;
      R12 = 0x4;
      R5 = MIN(R5, R12);
      DM(0x2dda5c) = R5;
      R5 = DM(129, I4);
      R12 = 0x3f000000;                 // 0.5
      F5 = F5 - F12;
      R12 = 0x43283aef;                 // 168.23020935058594
      F5 = F5 * F12;
      DM(0x2dda20) = R5;
      R5 = DM(130, I4);
      R12 = 0x0;                        // 0.0
      F5 = MAX(F5, F12);
      R12 = 0x40000000;                 // 2.0
      F5 = MIN(F5, F12);
      R0 = DM(0x2dda00);
      R1 = LSHIFT R0 BY 2;
      R12 = 0x254b14;
      R1 = R12 + R1;
      I1 = R1;
      R6 = DM(0, I1);
      R7 = LSHIFT R6 BY -23;
      R12 = 0xff;
      R7 = R7 AND R12;
      COMP(R7, R12);
      IF NE JUMP 0xbd69ea;                   // -> wr_a2f_else_20.
      R6 = 0x0;
      JUMP 0xbd69f0;                         // -> wr_a2f_fi_21.
.GLOBAL wr_a2f_else_20.;
wr_a2f_else_20.:
      R6 = PASS R6;
      IF GE JUMP 0xbd69f0;                   // -> wr_a2f_else_22.
      R6 = 0x0;
.GLOBAL wr_a2f_else_22.;
wr_a2f_else_22.:
.GLOBAL wr_a2f_fi_21.;
wr_a2f_fi_21.:
      R12 = 0x42700000;                 // 60.0
      F6 = F6 - F12;
      F5 = F5 * F6;
      R12 = 0x3f9589b8;                 // 1.1682653427124023
      F5 = F5 * F12;
      DM(0x2dda1c) = R5;
      R0 = DM(124, I4);
      R12 = 0x0;                        // 0.0
      F0 = MAX(F0, F12);
      R12 = 0x3f800000;                 // 1.0
      F0 = MIN(F0, F12);
      R1 = -0x3ec08c26;                 // -11.965784072875977
      F0 = F0 * F1;
      R1 = 0x3fedfaf7;                  // 1.859221339225769
      F0 = F1 + F0;
      I12 = 0xbd6a16;                        // return address - 1: wr_a2f_ret_23. - 1
      JUMP 0xbd6c11;                         // -> wr_a2f_sub_exp2.
.GLOBAL wr_a2f_ret_23.;
wr_a2f_ret_23.:
      DM(0x2dda48) = R0;
      R0 = DM(125, I4);
      R12 = 0x0;                        // 0.0
      F0 = MAX(F0, F12);
      R12 = 0x3f800000;                 // 1.0
      F0 = MIN(F0, F12);
      R1 = -0x3ebb6588;                 // -12.287712097167969
      F0 = F0 * F1;
      I12 = 0xbd6a2f;                        // return address - 1: wr_a2f_ret_24. - 1
      JUMP 0xbd6c11;                         // -> wr_a2f_sub_exp2.
.GLOBAL wr_a2f_ret_24.;
wr_a2f_ret_24.:
      R1 = -0x4065e735;                 // -1.2038816213607788
      F0 = F0 * F1;
      I12 = 0xbd6a39;                        // return address - 1: wr_a2f_ret_25. - 1
      JUMP 0xbd6c11;                         // -> wr_a2f_sub_exp2.
.GLOBAL wr_a2f_ret_25.;
wr_a2f_ret_25.:
      DM(0x2dda4c) = R0;
      R0 = DM(123, I4);
      R12 = 0x0;                        // 0.0
      F0 = MAX(F0, F12);
      R12 = 0x3f800000;                 // 1.0
      F0 = MIN(F0, F12);
      R12 = 0x42fe0000;                 // 127.0
      F0 = F0 * F12;
      R0 = TRUNC F0;
      R1 = LSHIFT R0 BY 2;
      R12 = 0x26b180;
      R1 = R12 + R1;
      I1 = R1;
      R0 = DM(0, I1);
      DM(0x2dda30) = R0;
      R0 = DM(0x2dda0c);
      I2 = R0;
      R0 = DM(0x25c4ac);
      R0 = LSHIFT R0 BY -16;
      R2 = DM(0x2dda00);
      R1 = 0x1;
      R1 = LSHIFT R1 BY R2;
      R0 = R0 AND R1;
      R0 = PASS R0;
      IF EQ JUMP 0xbd6a7e;                   // -> wr_a2f_else_26.
      R0 = 0x1;
      DM(11, I2) = R0;
      R0 = DM(0x2dda30);
      DM(5, I2) = R0;
.GLOBAL wr_a2f_else_26.;
wr_a2f_else_26.:
      R1 = DM(10, I2);
      R5 = DM(5, I2);
      R2 = DM(11, I2);
      R3 = DM(0x2dda48);
      R4 = DM(0x2dda4c);
      R5 = PASS R5;
      IF LE JUMP 0xbd6a94;                   // -> wr_a2f_else_27.
      R12 = 0x10;
      R5 = R5 - R12;
      JUMP 0xbd6aa8;                         // -> wr_a2f_fi_28.
.GLOBAL wr_a2f_else_27.;
wr_a2f_else_27.:
      R2 = PASS R2;
      IF EQ JUMP 0xbd6aa7;                   // -> wr_a2f_else_29.
      F1 = F1 + F3;
      R12 = 0x3f800000;                 // 1.0
      COMP(F1, F12);
      IF LT JUMP 0xbd6aa4;                   // -> wr_a2f_else_30.
      F1 = PASS F12;
      R2 = 0x0;
.GLOBAL wr_a2f_else_30.;
wr_a2f_else_30.:
      JUMP 0xbd6aa8;                         // -> wr_a2f_fi_31.
.GLOBAL wr_a2f_else_29.;
wr_a2f_else_29.:
      F1 = F1 * F4;
.GLOBAL wr_a2f_fi_31.;
wr_a2f_fi_31.:
.GLOBAL wr_a2f_fi_28.;
wr_a2f_fi_28.:
      DM(0x2dda14) = R1;
      R5 = PASS R5;
      IF LE JUMP 0xbd6ab5;                   // -> wr_a2f_else_32.
      R12 = 0x10;
      R5 = R5 - R12;
      JUMP 0xbd6ac9;                         // -> wr_a2f_fi_33.
.GLOBAL wr_a2f_else_32.;
wr_a2f_else_32.:
      R2 = PASS R2;
      IF EQ JUMP 0xbd6ac8;                   // -> wr_a2f_else_34.
      F1 = F1 + F3;
      R12 = 0x3f800000;                 // 1.0
      COMP(F1, F12);
      IF LT JUMP 0xbd6ac5;                   // -> wr_a2f_else_35.
      F1 = PASS F12;
      R2 = 0x0;
.GLOBAL wr_a2f_else_35.;
wr_a2f_else_35.:
      JUMP 0xbd6ac9;                         // -> wr_a2f_fi_36.
.GLOBAL wr_a2f_else_34.;
wr_a2f_else_34.:
      F1 = F1 * F4;
.GLOBAL wr_a2f_fi_36.;
wr_a2f_fi_36.:
.GLOBAL wr_a2f_fi_33.;
wr_a2f_fi_33.:
      DM(0x2dda18) = R1;
      R12 = 0x0;
      R5 = MAX(R5, R12);
      R0 = DM(0x2dda0c);
      I2 = R0;
      DM(10, I2) = R1;
      DM(5, I2) = R5;
      DM(11, I2) = R2;
      R0 = 0x2dda54;
      DM(0x2dda28) = R0;
      R8 = DM(0x2dda28);
      I1 = R8;
      R7 = DM(0, I1);
      R6 = DM(0x2dda1c);
      F7 = F7 + F6;
      R5 = DM(0x2dda20);
      R6 = DM(0x2dda14);
      F5 = F5 * F6;
      F5 = F7 + F5;
      R12 = 0x0;                        // 0.0
      F5 = MAX(F5, F12);
      R12 = 0x42fe0000;                 // 127.0
      F5 = MIN(F5, F12);
      DM(0x2dda40) = R5;
      R5 = DM(0x2dda20);
      R6 = DM(0x2dda18);
      F5 = F5 * F6;
      F5 = F7 + F5;
      R12 = 0x0;                        // 0.0
      F5 = MAX(F5, F12);
      R12 = 0x42fe0000;                 // 127.0
      F5 = MIN(F5, F12);
      DM(0x2dda44) = R5;
      R8 = DM(0x2dda28);
      I1 = R8;
      R0 = DM(1, I1);
      DM(0x2dda90) = R0;
      R0 = DM(2, I1);
      DM(0x2dda94) = R0;
      R0 = DM(3, I1);
      R8 = DM(0x2dda0c);
      R8 = R8 + R0;
      DM(0x2ddaa0) = R8;
      I2 = R8;
      R0 = DM(4, I2);
      R5 = DM(0x2dda44);
      R12 = 0x0;                        // 0.0
      COMP(F0, F12);
      IF GE JUMP 0xbd6b3d;                   // -> wr_a2f_else_37.
      F0 = PASS F5;
.GLOBAL wr_a2f_else_37.;
wr_a2f_else_37.:
      DM(0x2dda34) = R0;
      DM(4, I2) = R5;
      R9 = 0x0;
      R8 = DM(0x2ddaa0);
      I3 = R8;
      R12 = 0x7fffffff;
      R0 = DM(I3, M6);
      R0 = R0 AND R12;
      R9 = MAX(R9, R0), R0 = DM(I3, M6);
      R0 = R0 AND R12;
      R9 = MAX(R9, R0), R0 = DM(I3, M6);
      R0 = R0 AND R12;
      R9 = MAX(R9, R0), R0 = DM(I3, M6);
      R0 = R0 AND R12;
      R9 = MAX(R9, R0);
      R12 = 0x461c4000;
      COMP(R9, R12);
      IF LT JUMP 0xbd6b6d;                   // -> wr_a2f_else_38.
      R0 = 0x0;
      DM(0, I2) = R0;
      DM(1, I2) = R0;
      DM(2, I2) = R0;
      DM(3, I2) = R0;
.GLOBAL wr_a2f_else_38.;
wr_a2f_else_38.:
      R0 = DM(0x2dda98);
      R1 = 0x0;
      COMP(R0, R1);
      IF NE JUMP 0xbd6b82;                   // -> wr_a2f_else_39.
      R15 = DM(0x2dda34);
      I12 = 0xbd6b7e;                        // return address - 1: wr_a2f_ret_40. - 1
      JUMP 0xbd6c4b;                         // -> wr_a2f_sub_a2g.
.GLOBAL wr_a2f_ret_40.;
wr_a2f_ret_40.:
      DM(0x2dda34) = R15;
.GLOBAL wr_a2f_else_39.;
wr_a2f_else_39.:
      R15 = DM(0x2dda40);
      I12 = 0xbd6b8a;                        // return address - 1: wr_a2f_ret_41. - 1
      JUMP 0xbd6c4b;                         // -> wr_a2f_sub_a2g.
.GLOBAL wr_a2f_ret_41.;
wr_a2f_ret_41.:
      DM(0x2dda38) = R15;
      R15 = DM(0x2dda44);
      I12 = 0xbd6b96;                        // return address - 1: wr_a2f_ret_42. - 1
      JUMP 0xbd6c4b;                         // -> wr_a2f_sub_a2g.
.GLOBAL wr_a2f_ret_42.;
wr_a2f_ret_42.:
      DM(0x2dda3c) = R15;
      R0 = DM(0x2dda24);
      DM(0x2dda9c) = R0;
      R0 = 0x2;
      DM(0x2dda2c) = R0;
      R8 = DM(0x2ddaa0);
      I3 = R8;
      R9 = 0x0;
      R0 = DM(I3, M6);
      R9 = R9 OR R0, R0 = DM(I3, M6);
      R9 = R9 OR R0, R0 = DM(I3, M6);
      R9 = R9 OR R0, R0 = DM(I3, M6);
      R9 = R9 OR R0;
      R8 = DM(0x2dda24);
      I3 = R8;
      R0 = DM(I3, M6);
      R12 = 0xf;
      LCNTR = R12, DO wr_a2f_hwend_43. UNTIL LCE;
      R9 = R9 OR R0, R0 = DM(I3, M6);
.GLOBAL wr_a2f_hwend_43.;
wr_a2f_hwend_43.:
      R9 = R9 OR R0, R0 = DM(I3, M6);
      R9 = R9 OR R0, R0 = DM(I3, M6);
      R9 = R9 OR R0;
      DM(0x2dda84) = R9;
.GLOBAL wr_a2f_ml_44.;
wr_a2f_ml_44.:
      R0 = DM(0x2dda34);
      DM(0x2dda88) = R0;
      R0 = DM(0x2dda38);
      DM(0x2dda8c) = R0;
      R0 = DM(0x2dda84);
      R0 = PASS R0;
      IF EQ JUMP 0xbd6bea;                   // -> wr_a2f_else_45.
      R12 = 0xbd6be9;                        // return address - 1: wr_a2f_hret_46. - 1
      I12 = R12;
      JUMP 0xbd692c;                         // -> wr_a2f_half.
.GLOBAL wr_a2f_hret_46.;
wr_a2f_hret_46.:
.GLOBAL wr_a2f_else_45.;
wr_a2f_else_45.:
      R0 = DM(0x2dda38);
      DM(0x2dda34) = R0;
      R0 = DM(0x2dda3c);
      DM(0x2dda38) = R0;
      R8 = DM(0x2dda9c);
      R9 = 0x40;
      R8 = R8 + R9;
      DM(0x2dda9c) = R8;
      R0 = DM(0x2dda2c);
      R12 = 0x1;
      R0 = R0 - R12;
      DM(0x2dda2c) = R0;
      IF NE JUMP 0xbd6bcf;                   // -> wr_a2f_ml_44.
      I12 = DM(0x2dddf8);
      NOP;
      JUMP (M14, I12);
.GLOBAL wr_a2f_sub_exp2.;
wr_a2f_sub_exp2.:
      R1 = -0x3d380000;                 // -100.0
      F0 = MAX(F0, F1);
      R1 = TRUNC F0;
      F2 = FLOAT R1;
      COMP(F2, F0);
      IF LE JUMP 0xbd6c23;                   // -> wr_a2f_else_47.
      R1 = R1 - 1;
      R3 = 0x3f800000;                  // 1.0
      F2 = F2 - F3;
.GLOBAL wr_a2f_else_47.;
wr_a2f_else_47.:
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
.GLOBAL wr_a2f_sub_a2g.;
wr_a2f_sub_a2g.:
      R12 = 0x0;                        // 0.0
      F15 = MAX(F15, F12);
      R12 = 0x42fe0000;                 // 127.0
      F15 = MIN(F15, F12);
      R12 = 0x3d9215e5;                 // 0.07133082300424576
      F15 = F15 * F12;
      R14 = TRUNC F15;
      F13 = FLOAT R14;
      F15 = F15 - F13;
      R13 = 0x3af86540;                 // 0.0018951073288917542
      F13 = F13 * F15;
      R12 = 0x3c129325;                 // 0.00894621480256319
      F13 = F13 + F12;
      F13 = F13 * F15;
      R12 = 0x3d64d0e6;                 // 0.055863283574581146
      F13 = F13 + F12;
      F13 = F13 * F15;
      R12 = 0x3e75e776;                 // 0.24014076590538025
      F13 = F13 + F12;
      F13 = F13 * F15;
      R12 = 0x3f317295;                 // 0.6931546330451965
      F13 = F13 + F12;
      F13 = F13 * F15;
      R12 = 0x3f7ffffe;                 // 0.9999998807907104
      F13 = F13 + F12;
      R12 = 0x7f;
      R14 = R12 + R14;
      R14 = LSHIFT R14 BY 23;
      F13 = F13 * F14;
      R12 = 0x3a8c0f39;                 // 0.0010685689048841596
      F13 = F13 * F12;
      R12 = 0x3f34f4ab;                 // 0.7068583369255066
      F13 = MIN(F13, F12);
      F14 = F13 * F13;
      R15 = 0x3c8a86cf;                 // 0.01690998487174511
      F15 = F15 * F14;
      R12 = 0x3c8a76de;                 // 0.016902383416891098
      F15 = F15 + F12;
      F15 = F15 * F14;
      R12 = 0x3d6268bc;                 // 0.05527566373348236
      F15 = F15 + F12;
      F15 = F15 * F14;
      R12 = 0x3e0861d0;                 // 0.13318562507629395
      F15 = F15 + F12;
      F15 = F15 * F14;
      R12 = 0x3eaaab68;                 // 0.33333897590637207
      F15 = F15 + F12;
      F15 = F15 * F14;
      R12 = 0x3f800000;                 // 1.0
      F15 = F15 + F12;
      F15 = F13 * F15;
      F14 = F15 * F15;
      F14 = F12 - F14;
      F15 = F15 + F15;
      R12 = 0x7ef311c7;
      R13 = R12 - R14;
      F12 = F14 * F13;
      F12 = F13 * F12;
      F13 = F13 + F13;
      F13 = F13 - F12;
      F12 = F14 * F13;
      F12 = F13 * F12;
      F13 = F13 + F13;
      F13 = F13 - F12;
      F12 = F14 * F13;
      F12 = F13 * F12;
      F13 = F13 + F13;
      F13 = F13 - F12;
      F15 = F15 * F13;
      JUMP (M14, I12);
.wr_a2f..end:
      .type wr_a2f.,STT_FUNC;
