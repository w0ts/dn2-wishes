.SECTION/PM seg_pmco;

.GLOBAL wr_vc.;
wr_vc.:
      R0 = 0x20;
      COMP(R9, R0);
      IF NE JUMP 0xbf3929;                   // -> wr_vc_stock.
      R0 = 0x804ad980;                  // the combs' delays, COMB_SPACING apart
      R2 = 0x8200;
      I4 = 0x253620;
      M4 = 0x12;
      R12 = 0x7;
      LCNTR = R12, DO wr_vc_hwend_1. UNTIL LCE;
      R0 = R0 + R2, DM(I4, M4) = R0;
.GLOBAL wr_vc_hwend_1.;
wr_vc_hwend_1.:
      R0 = R0 + R2, DM(I4, M4) = R0;
      DM(0, I4) = R0;                   // voice 14's
      R0 = 0x81f75780;
      DM(0x253a58) = R0;                // voice 15's, a place of ours
      I1 = 0x254aa4;
      I2 = 0x200e76d8;
      I3 = 0x254ad4;
      I5 = 0x301e00;
      I0 = 0x301dc0;
      M4 = 0x48;
      R10 = DM(0x301c80);               // the stereo voices
      R14 = 0x301ca0;
      R15 = 0xfefefefe;
      R13 = 0x7;
      R12 = 0xfffffff8;
      R11 = 0x0;
      R9 = 0x0;
      R7 = 0x0;
.GLOBAL wr_vc_group_4.;
wr_vc_group_4.:
      R4 = DM(4, I1);                   // four voices' routing bytes
      R6 = DM(8, I1);
      R5 = DM(I1, M6);
      R0 = R4 OR R5;
      R0 = R0 OR R6;
      R0 = R0 AND R15;
      IF EQ JUMP 0xbf26e4;                   // -> wr_vc_plain_6.
      R8 = R6 - R6;
      R1 = PASS R6;
      R3 = LSHIFT R1 BY -4;
      R1 = R1 OR R3;
      R3 = LSHIFT R1 BY -2;
      R1 = R1 OR R3;
      R3 = LSHIFT R1 BY -1;
      R1 = R1 OR R3;
      R3 = 0x1010101;
      R1 = R1 AND R3;
      R1 = LSHIFT R1 BY 5;
      R8 = R8 OR R1;
      R3 = 0x1010101;
      R6 = R6 XOR R3;
      R1 = PASS R6;
      R3 = LSHIFT R1 BY -4;
      R1 = R1 OR R3;
      R3 = LSHIFT R1 BY -2;
      R1 = R1 OR R3;
      R3 = LSHIFT R1 BY -1;
      R1 = R1 OR R3;
      R3 = 0x1010101;
      R1 = R1 AND R3;
      R1 = R1 XOR R3;                   // 1 where the byte is 1
      R1 = LSHIFT R1 BY 2;
      R8 = R8 OR R1;
      R1 = PASS R4;
      R3 = LSHIFT R1 BY -4;
      R1 = R1 OR R3;
      R3 = LSHIFT R1 BY -2;
      R1 = R1 OR R3;
      R3 = LSHIFT R1 BY -1;
      R1 = R1 OR R3;
      R3 = 0x1010101;
      R1 = R1 AND R3;
      R1 = LSHIFT R1 BY 3;
      R8 = R8 OR R1;
      R3 = 0x1010101;
      R4 = R4 XOR R3;
      R1 = PASS R4;
      R3 = LSHIFT R1 BY -4;
      R1 = R1 OR R3;
      R3 = LSHIFT R1 BY -2;
      R1 = R1 OR R3;
      R3 = LSHIFT R1 BY -1;
      R1 = R1 OR R3;
      R3 = 0x1010101;
      R1 = R1 AND R3;
      R1 = R1 XOR R3;                   // 1 where the byte is 1
      R8 = R8 OR R1;
      R1 = PASS R5;
      R3 = LSHIFT R1 BY -4;
      R1 = R1 OR R3;
      R3 = LSHIFT R1 BY -2;
      R1 = R1 OR R3;
      R3 = LSHIFT R1 BY -1;
      R1 = R1 OR R3;
      R3 = 0x1010101;
      R1 = R1 AND R3;
      R1 = LSHIFT R1 BY 4;
      R8 = R8 OR R1;
      R3 = 0x1010101;
      R5 = R5 XOR R3;
      R1 = PASS R5;
      R3 = LSHIFT R1 BY -4;
      R1 = R1 OR R3;
      R3 = LSHIFT R1 BY -2;
      R1 = R1 OR R3;
      R3 = LSHIFT R1 BY -1;
      R1 = R1 OR R3;
      R3 = 0x1010101;
      R1 = R1 AND R3;
      R1 = R1 XOR R3;                   // 1 where the byte is 1
      R1 = LSHIFT R1 BY 1;
      R8 = R8 OR R1;
      R6 = PASS R8;
      JUMP 0xbf26f1;                         // -> wr_vc_voice_5.
.GLOBAL wr_vc_plain_6.;
wr_vc_plain_6.:
      R5 = LSHIFT R5 BY 1;
      R4 = R4 OR R5;
      R6 = LSHIFT R6 BY 2;
      R4 = R4 OR R6;
      R5 = LSHIFT R4 BY 3;
      R6 = R4 OR R5;
.GLOBAL wr_vc_voice_5.;
wr_vc_voice_5.:
      R8 = DM(I3, M6);                  // the filter's type
      R0 = R8 AND R12;
      IF NE R8 = R13;
      R1 = FEXT R6 BY 0:8;
      R6 = LSHIFT R6 BY -8;
      R3 = LSHIFT R1 BY 16;
      R3 = R3 OR R7;
      R0 = LSHIFT R8 BY 24;
      R3 = R3 OR R0;
      R3 = BSET R3 BY 14;
      R0 = FEXT R10 BY 0:1;
      R10 = LSHIFT R10 BY -1;
      R0 = PASS R0;
      IF NE JUMP 0xbf2745;                   // -> wr_vc_stereo_7.
      DM(I2, M4) = R11;                 // mono: a right side starts again from the left's state
      R0 = FEXT R1 BY 0:3;
      R2 = FEXT R1 BY 3:3;
      COMP(R0, R2);
      IF NE JUMP 0xbf2755;                   // -> wr_vc_alone_8.
      R0 = LSHIFT R0 BY 5;
      R2 = LSHIFT R8 BY 2;
      R0 = R2 + R0;
      R0 = R14 + R0;
      I4 = R0;                          // the place of its routing and type
      R4 = DM(0, I4);
      R4 = PASS R4;
      IF NE JUMP 0xbf2736;                   // -> wr_vc_pair_9.
      DM(0, I4) = R3;                   // it waits there
      DM(I0, M6) = R0;
      R9 = R9 + 1;
      JUMP 0xbf2761;                         // -> wr_vc_next_10.
.GLOBAL wr_vc_pair_9.;
wr_vc_pair_9.:
      DM(0, I4) = R11;
      R9 = R9 - 1;
      R1 = LSHIFT R7 BY 8;
      R1 = R1 OR R4;
      R2 = LSHIFT R8 BY 28;
      R1 = R1 OR R2;
      DM(I5, M6) = R1;
      JUMP 0xbf2761;                         // -> wr_vc_next_10.
.GLOBAL wr_vc_stereo_7.;
wr_vc_stereo_7.:
      R0 = DM(I2, M4);                  // (to the next voice's)
      R1 = LSHIFT R7 BY 8;
      R1 = R1 OR R3;
      R2 = LSHIFT R8 BY 28;
      R1 = R1 OR R2;
      R1 = BSET R1 BY 12;
      DM(I5, M6) = R1;
      JUMP 0xbf2761;                         // -> wr_vc_next_10.
.GLOBAL wr_vc_alone_8.;
wr_vc_alone_8.:
      R1 = LSHIFT R7 BY 8;
      R1 = R1 OR R3;
      R2 = LSHIFT R8 BY 28;
      R1 = R1 OR R2;
      R1 = BSET R1 BY 13;
      DM(I5, M6) = R1;
.GLOBAL wr_vc_next_10.;
wr_vc_next_10.:
      R7 = R7 + 1;
      R0 = FEXT R7 BY 0:2;
      R0 = PASS R0;
      IF NE JUMP 0xbf26f1;                   // -> wr_vc_voice_5.
      R0 = 0x10;
      COMP(R7, R0);
      IF LT JUMP 0xbf2648;                   // -> wr_vc_group_4.
      R9 = PASS R9;
      IF EQ JUMP 0xbf27cf;                   // -> wr_vc_matched_15.
      I0 = 0x301dc0;
      R14 = 0x301da0;
.GLOBAL wr_vc_place_11.;
wr_vc_place_11.:
      R0 = DM(I0, M6);
      I4 = R0;
      R4 = DM(0, I4);
      R4 = PASS R4;
      IF EQ JUMP 0xbf2779;                   // -> wr_vc_place_11.
      DM(0, I4) = R11;
      R0 = FEXT R4 BY 16:3;
      R0 = LSHIFT R0 BY 2;
      R0 = R14 + R0;
      I4 = R0;                          // its routing's
      R3 = DM(0, I4);
      R3 = PASS R3;
      IF EQ JUMP 0xbf27a8;                   // -> wr_vc_hold_12.
      DM(0, I4) = R11;
      R1 = FEXT R4 BY 0:4;
      R0 = FEXT R4 BY 24:3;
      R1 = LSHIFT R1 BY 8;
      R1 = R1 OR R3;
      R2 = LSHIFT R0 BY 28;
      R1 = R1 OR R2;
      DM(I5, M6) = R1;
      JUMP 0xbf27aa;                         // -> wr_vc_skip_16.
.GLOBAL wr_vc_hold_12.;
wr_vc_hold_12.:
      DM(0, I4) = R4;
.GLOBAL wr_vc_skip_16.;
wr_vc_skip_16.:
      R9 = R9 - 1;
      IF NE JUMP 0xbf2779;                   // -> wr_vc_place_11.
      I4 = R14;
      R9 = 0x8;
.GLOBAL wr_vc_self_13.;
wr_vc_self_13.:
      R3 = DM(I4, M6);
      R3 = PASS R3;
      IF EQ JUMP 0xbf27cb;                   // -> wr_vc_none_14.
      DM(-1, I4) = R11;
      R1 = FEXT R3 BY 0:4;
      R0 = FEXT R3 BY 24:3;
      R1 = LSHIFT R1 BY 8;
      R1 = R1 OR R3;
      R2 = LSHIFT R0 BY 28;
      R1 = R1 OR R2;
      R1 = BSET R1 BY 13;
      DM(I5, M6) = R1;
.GLOBAL wr_vc_none_14.;
wr_vc_none_14.:
      R9 = R9 - 1;
      IF NE JUMP 0xbf27b2;                   // -> wr_vc_self_13.
.GLOBAL wr_vc_matched_15.;
wr_vc_matched_15.:
      DM(I5, M6) = R11;
      I0 = 0x301b30;
      R0 = M0;
      DM(-36, I0) = R0;
      R0 = M1;
      DM(-35, I0) = R0;
      R0 = M2;
      DM(-34, I0) = R0;
      R0 = M3;
      DM(-33, I0) = R0;
      R0 = 0x301e00;
.GLOBAL wr_vc_job_2.;
wr_vc_job_2.:
      I4 = R0;
      R4 = DM(I4, M6);
      R0 = I4;
      DM(-43, I0) = R0;
      R4 = PASS R4;
      IF EQ JUMP 0xbf3911;                   // -> wr_vc_jobs_3.
      DM(-44, I0) = R4;
      R0 = FEXT R4 BY 24:3;
      DM(-38, I0) = R0;
      R0 = FEXT R4 BY 28:3;
      DM(-37, I0) = R0;
      R7 = FEXT R4 BY 0:4;
      R8 = FEXT R4 BY 8:4;
      R5 = 0x54;
      R6 = 0x200a7580;
      R3 = 0x254a60;
      R0 = R7 * R5 (SSI);
      R0 = R6 + R0;
      DM(-42, I0) = R0;
      I1 = R0;
      R2 = LSHIFT R7 BY 2;
      R2 = R3 + R2;
      I4 = R2;
      R2 = DM(0, I4);
      DM(-40, I0) = R2;
      R0 = R8 * R5 (SSI);
      R0 = R6 + R0;
      DM(-41, I0) = R0;
      I5 = R0;
      R2 = LSHIFT R8 BY 2;
      R2 = R3 + R2;
      I4 = R2;
      R2 = DM(0, I4);
      DM(-39, I0) = R2;
      R0 = FEXT R4 BY 12:1;
      R0 = PASS R0;
      IF EQ JUMP 0xbf29fa;                   // -> wr_vc_mono_17.
      R0 = I1;                          // stereo: the right side's words and block
      R2 = 0x540;
      R0 = R2 + R0;
      DM(-41, I0) = R0;
      R0 = LSHIFT R7 BY 7;
      R2 = 0x200e8800;
      R0 = R2 + R0;
      DM(-39, I0) = R0;
      R0 = 0x120;
      R0 = R7 * R0 (SSI);
      R2 = 0x200e7600;
      R0 = R0 + R2;
      I5 = R0;
      R0 = 0x2c;
      R0 = R7 * R0 (SSI);
      R2 = 0x2547a0;
      R0 = R0 + R2;
      I0 = R0;
      R0 = I5;
      R2 = 0xe0;
      R0 = R0 + R2;
      I2 = R0;
      R0 = DM(0, I0);
      DM(0, I2) = R0;
      R0 = DM(1, I0);
      DM(1, I2) = R0;
      R0 = DM(2, I0);
      DM(2, I2) = R0;
      R0 = DM(3, I0);
      DM(3, I2) = R0;
      R0 = DM(4, I0);
      DM(4, I2) = R0;
      R0 = DM(5, I0);
      DM(5, I2) = R0;
      R0 = DM(6, I0);
      DM(6, I2) = R0;
      R0 = DM(7, I0);
      DM(7, I2) = R0;
      R0 = DM(8, I0);
      DM(8, I2) = R0;
      R0 = DM(9, I0);
      DM(9, I2) = R0;
      R0 = DM(10, I0);
      DM(10, I2) = R0;
      R0 = FEXT R7 BY 0:2;              // the byte in its word
      R2 = R7 - R0;
      R1 = 0x254b94;
      R2 = R1 + R2;
      I4 = R2;
      R0 = LSHIFT R0 BY 3;
      R0 = -R0;
      R3 = DM(4, I4);
      R3 = LSHIFT R3 BY R0;
      R3 = FEXT R3 BY 0:8;
      R4 = DM(8, I4);
      R4 = LSHIFT R4 BY R0;
      R4 = FEXT R4 BY 0:8;
      R5 = DM(0, I4);
      R5 = LSHIFT R5 BY R0;
      R5 = FEXT R5 BY 0:8;
      R6 = DM(-60, I4);
      R6 = LSHIFT R6 BY R0;
      R6 = FEXT R6 BY 0:8;
      DM(67, I5) = R3;
      DM(68, I5) = R4;
      DM(69, I5) = R5;
      R10 = R10 - R10;
      R0 = DM(54, I5);
      R0 = PASS R0;
      IF NE JUMP 0xbf28d0;                   // -> wr_vc_was_18.
      R10 = 0x1;
.GLOBAL wr_vc_was_18.;
wr_vc_was_18.:
      R1 = R10;
      R0 = DM(67, I5);                  // a note starts
      R0 = PASS R0;
      IF EQ JUMP 0xbf28db;                   // -> wr_vc_still_19.
      R0 = DM(61, I5);                  // on a voice that still sounds
      R1 = R1 OR R0;
.GLOBAL wr_vc_still_19.;
wr_vc_still_19.:
      R0 = LSHIFT R7 BY 2;
      R2 = 0x254ad4;
      R2 = R2 + R0;
      I4 = R2;
      R3 = DM(0, I4);                   // the filter's type
      R0 = DM(55, I5);
      DM(55, I5) = R6;
      R6 = R6 XOR R0;
      R6 = R6 OR R1;                    // rate reduction starts again
      R0 = DM(54, I5);
      DM(54, I5) = R3;
      R10 = R0 XOR R3;
      R4 = 0x2;
      R4 = R0 OR R4;
      R2 = 0x6;
      R4 = R4 - R2;                     // 0: a comb ran on this side in the last block
      R10 = R10 OR R1;                  // the filter: another type, or all
      R0 = R6 OR R10;
      IF EQ JUMP 0xbf29f5;                   // -> wr_vc_same_20.
      R6 = PASS R6;
      IF EQ JUMP 0xbf2918;                   // -> wr_vc_on_21.
      I0 = DM(3, I1);                   // SRR: the left's state
      I2 = DM(339, I1);                 // the right's
      R0 = DM(1, I0);
      DM(1, I2) = R0;
      R0 = DM(2, I0);
      DM(2, I2) = R0;
      R0 = DM(3, I0);
      DM(3, I2) = R0;
      R0 = DM(4, I0);
      DM(4, I2) = R0;
.GLOBAL wr_vc_on_21.;
wr_vc_on_21.:
      R1 = PASS R1;
      IF EQ JUMP 0xbf2942;                   // -> wr_vc_typed_22.
      I0 = DM(2, I1);                   // DC: the left's state
      I2 = DM(338, I1);                 // the right's
      R0 = DM(21, I0);
      DM(21, I2) = R0;
      R0 = DM(22, I0);
      DM(22, I2) = R0;
      R0 = DM(23, I0);
      DM(23, I2) = R0;
      R0 = DM(24, I0);
      DM(24, I2) = R0;
      R0 = DM(25, I0);
      DM(25, I2) = R0;
      I0 = DM(4, I1);                   // BW: the left's state
      I2 = DM(340, I1);                 // the right's
      R0 = DM(6, I0);
      DM(6, I2) = R0;
      R0 = DM(7, I0);
      DM(7, I2) = R0;
.GLOBAL wr_vc_typed_22.;
wr_vc_typed_22.:
      R10 = PASS R10;
      IF EQ JUMP 0xbf29f5;                   // -> wr_vc_same_20.
      R0 = 0x1;
      COMP(R3, R0);
      IF EQ JUMP 0xbf294f;                   // -> wr_vc_hit_25.
      JUMP 0xbf295f;                         // -> wr_vc_t_24.
.GLOBAL wr_vc_hit_25.;
wr_vc_hit_25.:
      I0 = DM(5, I1);                   // 1: the left's state
      I2 = DM(341, I1);                 // the right's
      R0 = DM(3, I0);
      DM(3, I2) = R0;
      R0 = DM(4, I0);
      DM(4, I2) = R0;
      JUMP 0xbf29f5;                         // -> wr_vc_typed_23.
.GLOBAL wr_vc_t_24.;
wr_vc_t_24.:
      R0 = 0x2;
      COMP(R3, R0);
      IF EQ JUMP 0xbf2968;                   // -> wr_vc_hit_27.
      JUMP 0xbf2978;                         // -> wr_vc_t_26.
.GLOBAL wr_vc_hit_27.;
wr_vc_hit_27.:
      I0 = DM(6, I1);                   // 2: the left's state
      I2 = DM(342, I1);                 // the right's
      R0 = DM(10, I0);
      DM(10, I2) = R0;
      R0 = DM(11, I0);
      DM(11, I2) = R0;
      JUMP 0xbf29f5;                         // -> wr_vc_typed_23.
.GLOBAL wr_vc_t_26.;
wr_vc_t_26.:
      R0 = 0x3;
      COMP(R3, R0);
      IF EQ JUMP 0xbf2981;                   // -> wr_vc_hit_29.
      JUMP 0xbf299d;                         // -> wr_vc_t_28.
.GLOBAL wr_vc_hit_29.;
wr_vc_hit_29.:
      I0 = DM(7, I1);                   // 3: the left's state
      I2 = DM(343, I1);                 // the right's
      R0 = DM(5, I0);
      DM(5, I2) = R0;
      R0 = DM(9, I0);
      DM(9, I2) = R0;
      R0 = DM(10, I0);
      DM(10, I2) = R0;
      R0 = DM(11, I0);
      DM(11, I2) = R0;
      R0 = DM(12, I0);
      DM(12, I2) = R0;
      JUMP 0xbf29f5;                         // -> wr_vc_typed_23.
.GLOBAL wr_vc_t_28.;
wr_vc_t_28.:
      R0 = 0x4;
      COMP(R3, R0);
      IF EQ JUMP 0xbf29ac;                   // -> wr_vc_hit_31.
      R0 = 0x6;
      COMP(R3, R0);
      IF EQ JUMP 0xbf29ac;                   // -> wr_vc_hit_31.
      JUMP 0xbf29dc;                         // -> wr_vc_t_30.
.GLOBAL wr_vc_hit_31.;
wr_vc_hit_31.:
      I0 = DM(8, I1);                   // 4: the left's state
      I2 = DM(344, I1);                 // the right's
      R2 = DM(13, I2);
      R0 = DM(0, I0);
      DM(0, I2) = R0;
      R0 = DM(13, I0);
      DM(13, I2) = R0;
      R0 = DM(14, I0);
      DM(14, I2) = R0;
      R0 = DM(17, I0);
      DM(17, I2) = R0;
      R1 = PASS R1;
      IF EQ JUMP 0xbf29d3;                   // -> wr_vc_kept_32.
      R0 = 0x0;
      DM(0, I2) = R0;
      R0 = 0x0;
      DM(14, I2) = R0;
      R0 = 0x1;
      DM(17, I2) = R0;
.GLOBAL wr_vc_kept_32.;
wr_vc_kept_32.:
      R4 = PASS R4;
      IF NE JUMP 0xbf29d9;                   // -> wr_vc_new_33.
      DM(13, I2) = R2;
.GLOBAL wr_vc_new_33.;
wr_vc_new_33.:
      JUMP 0xbf29f5;                         // -> wr_vc_typed_23.
.GLOBAL wr_vc_t_30.;
wr_vc_t_30.:
      R0 = 0x5;
      COMP(R3, R0);
      IF EQ JUMP 0xbf29e5;                   // -> wr_vc_hit_35.
      JUMP 0xbf29f5;                         // -> wr_vc_t_34.
.GLOBAL wr_vc_hit_35.;
wr_vc_hit_35.:
      I0 = DM(9, I1);                   // 5: the left's state
      I2 = DM(345, I1);                 // the right's
      R0 = DM(9, I0);
      DM(9, I2) = R0;
      R0 = DM(10, I0);
      DM(10, I2) = R0;
      JUMP 0xbf29f5;                         // -> wr_vc_typed_23.
.GLOBAL wr_vc_t_34.;
wr_vc_t_34.:
.GLOBAL wr_vc_typed_23.;
wr_vc_typed_23.:
.GLOBAL wr_vc_same_20.;
wr_vc_same_20.:
      I0 = 0x301b30;
      I5 = DM(-41, I0);
.GLOBAL wr_vc_mono_17.;
wr_vc_mono_17.:
      I2 = DM(0, I1);
      I4 = DM(20, I5);
      R4 = DM(0, I2);
      R8 = DM(0, I4);
      R1 = R1 - R1;
      F0 = MAX(F4, F8);
      COMP(F0, F1);
      IF LE JUMP 0xbf2b4c;                   // -> wr_vc_off_37.
      F0 = MIN(F4, F8);
      COMP(F0, F1);
      IF LE JUMP 0xbf2aef;                   // -> wr_vc_single_36.
      I2 = DM(-40, I0);
      I3 = DM(-39, I0);
      I4 = 0x301b70;
      R10 = 0x20;
      LCNTR = R10, DO wr_vc_hwend_39. UNTIL LCE;
      R4 = DM(I2, M6);
      R5 = DM(I3, M6);
      DM(I4, M6) = R4;
.GLOBAL wr_vc_hwend_39.;
wr_vc_hwend_39.:
      DM(I4, M6) = R5;
      I2 = DM(0, I1);
      I3 = DM(0, I5);
      I4 = DM(20, I5);
      R0 = DM(0, I2);
      S0 = DM(0, I4);
      BIT SET MODE1 0x200000;
      NOP;
      R1 = 0x0;
      F0 = MAX(F0, F1);
      R1 = 0x3f800000;
      F0 = MIN(F0, F1);
      R1 = 0x42fe0000;
      F2 = F0 * F1;
      R3 = TRUNC F2;
      F1 = FLOAT R3;
      F2 = F2 - F1;                     // between two words of the table
      R4 = LSHIFT R3 BY 2;
      R3 = R3 + 1;
      R1 = 0x7f;
      R3 = MIN(R3, R1);
      R5 = LSHIFT R3 BY 2;
      R7 = 0x26e7c8;
      R4 = R7 + R4;
      R5 = R7 + R5;
      BIT CLR MODE1 0x200000;
      NOP;
      I4 = R4;
      I2 = S4;
      R4 = DM(0, I4);
      S4 = DM(0, I2);
      I4 = R5;
      I2 = S5;
      R5 = DM(0, I4);
      S5 = DM(0, I2);
      I2 = 0x301b70;
      I3 = 0x301b70;
      M4 = 0x2;
      BIT SET MODE1 0x200000;
      NOP;
      R1 = 0x3f800000;
      F3 = F1 - F2;
      F3 = F3 * F4;
      F2 = F2 * F5;
      F2 = F2 + F3;                     // the bits
      R3 = TRUNC F2;
      F4 = FLOAT R3;
      F2 = F2 - F4;                     // how much of one bit more
      F5 = F1 - F2;
      R6 = -R3;
      F4 = SCALB F2 BY R6;              // that x 2^-n: x 2 x 2^-(n + 1)
      R6 = R6 + 1;
      F5 = SCALB F5 BY R6;
      DM(-32, I0) = R5;                 // wa
      R7 = 0x3f000000;
      DM(-22, I0) = R7;                 // half
      R8 = 0x1;
      R9 = LSHIFT R8 BY R3;
      R9 = R9 - R8;
      F9 = FLOAT R9;                    // steps
      F9 = F9 * F7;
      DM(-24, I0) = R9;                 // la
      R3 = R3 + 1;
      R10 = LSHIFT R8 BY R3;
      R10 = R10 - R8;
      F10 = FLOAT R10;                  // steps
      F10 = F10 * F7;
      DM(-20, I0) = R10;                // lb
      R12 = 0x3f800000;
      R11 = 0x3fcade01;
      DM(-26, I0) = R11;                // gain
      R0 = DM(I2, M4);                  // the first sample's half
      F0 = CLIP F0 BY F12;
      F0 = F0 + F12;
      F1 = F0 * F9;
      F1 = F1 + F7;
      R1 = TRUNC F1;
      F2 = FLOAT R1;
      F1 = F0 * F10;
      F1 = F1 + F7;
      R1 = TRUNC F1;
      F3 = FLOAT R1;
      LCNTR = 0x20, DO wr_vc_hwend_40. UNTIL LCE;
      F9 = F3 * F4, R1 = DM(I2, M4);
      F8 = CLIP F1 BY F12, R6 = DM(-32, I0);
      F15 = F2 * F6, F1 = F8 + F12, R5 = DM(-24, I0);
      F8 = F1 * F5, F9 = F9 + F15, R7 = DM(-20, I0);
      F9 = F1 * F7, F5 = F9 - F12, R14 = DM(-22, I0);
      F13 = F9 + F14, R1 = DM(-26, I0);
      F10 = F1 * F5, F9 = F8 + F14;
      R1 = TRUNC F9, DM(I3, M4) = R10;
      F2 = FLOAT R1;
      R14 = TRUNC F13;
.GLOBAL wr_vc_hwend_40.;
wr_vc_hwend_40.:
      F3 = FLOAT R14;
      BIT CLR MODE1 0x200000;
      NOP;
      JUMP 0xbf2b67;                         // -> wr_vc_done_38.
.GLOBAL wr_vc_single_36.;
wr_vc_single_36.:
      I4 = DM(0, I1);
      R4 = I4;
      R0 = DM(0, I4);
      R1 = R1 - R1;
      COMP(F0, F1);
      IF LE JUMP 0xbf2b0a;                   // -> wr_vc_off_41.
      R8 = DM(-40, I0);
      R12 = R8;
      R9 = 0x20;
      DM(I7, M7) = R0;
      DM(I7, M7) = R9;
      CJUMP 0xb8251b (DB);              // stock's C
      DM(I7, M7) = R2;
      DM(I7, M7) = 0xbf2b07;                 // return address - 1: wr_vc_cret_42. - 1
.GLOBAL wr_vc_cret_42.;
wr_vc_cret_42.:
      R0 = DM(I7, M6);
      R0 = DM(I7, M6);
.GLOBAL wr_vc_off_41.;
wr_vc_off_41.:
      R0 = DM(-44, I0);
      R0 = FEXT R0 BY 13:1;
      R0 = PASS R0;
      IF NE JUMP 0xbf2b2e;                   // -> wr_vc_skip_43.
      I4 = DM(0, I5);
      R4 = I4;
      R0 = DM(0, I4);
      R1 = R1 - R1;
      COMP(F0, F1);
      IF LE JUMP 0xbf2b2e;                   // -> wr_vc_off_44.
      R8 = DM(-39, I0);
      R12 = R8;
      R9 = 0x20;
      DM(I7, M7) = R0;
      DM(I7, M7) = R9;
      CJUMP 0xb8251b (DB);              // stock's C
      DM(I7, M7) = R2;
      DM(I7, M7) = 0xbf2b2b;                 // return address - 1: wr_vc_cret_45. - 1
.GLOBAL wr_vc_cret_45.;
wr_vc_cret_45.:
      R0 = DM(I7, M6);
      R0 = DM(I7, M6);
.GLOBAL wr_vc_off_44.;
wr_vc_off_44.:
.GLOBAL wr_vc_skip_43.;
wr_vc_skip_43.:
      I2 = DM(-40, I0);
      I3 = DM(-39, I0);
      I4 = 0x301b70;
      R0 = 0x3fcade01;
      R10 = 0x20;
      LCNTR = R10, DO wr_vc_hwend_46. UNTIL LCE;
      R4 = DM(I2, M6);
      F8 = F0 * F4, R5 = DM(I3, M6);
      F12 = F0 * F5, DM(I4, M6) = R8;
.GLOBAL wr_vc_hwend_46.;
wr_vc_hwend_46.:
      DM(I4, M6) = R12;
      JUMP 0xbf2b67;                         // -> wr_vc_done_38.
.GLOBAL wr_vc_off_37.;
wr_vc_off_37.:
      I2 = DM(-40, I0);
      I3 = DM(-39, I0);
      I4 = 0x301b70;
      R0 = 0x3fcade01;
      R10 = 0x20;
      LCNTR = R10, DO wr_vc_hwend_47. UNTIL LCE;
      R4 = DM(I2, M6);
      F8 = F0 * F4, R5 = DM(I3, M6);
      F12 = F0 * F5, DM(I4, M6) = R8;
.GLOBAL wr_vc_hwend_47.;
wr_vc_hwend_47.:
      DM(I4, M6) = R12;
.GLOBAL wr_vc_done_38.;
wr_vc_done_38.:
      R0 = DM(-44, I0);
      R0 = FEXT R0 BY 19:1;
      R0 = PASS R0;
      IF NE JUMP 0xbf2c10;                   // -> wr_vc_skip_48.
      I2 = DM(1, I1);
      I4 = DM(12, I5);
      R5 = DM(0, I2);
      S5 = DM(0, I4);
      R7 = DM(1, I2);
      S7 = DM(1, I4);
      R8 = DM(2, I2);
      S8 = DM(2, I4);
      R9 = DM(5, I2);
      S9 = DM(5, I4);
      R3 = DM(12, I2);
      S3 = DM(12, I4);
      BIT SET MODE1 0x200000;
      NOP;
      F5 = MAX(F5, F7);
      R0 = 0x3f800000;
      R7 = 0x3d000000;
      R10 = 0x0;
      F5 = MIN(F5, F0);                 // the drive to reach
      F8 = MAX(F8, F10);
      F8 = MIN(F8, F0);                 // the mix to reach
      F1 = F5 - F9;
      F1 = F7 * F1;
      F4 = F8 - F3;
      F4 = F7 * F4;
      DM(-28, I0) = R1;                 // dg
      DM(-30, I0) = R4;                 // dm
      DM(-26, I0) = R0;                 // one
      BIT CLR MODE1 0x200000;
      NOP;
      DM(4, I2) = R9;
      DM(4, I4) = S9;
      DM(5, I2) = R5;
      DM(5, I4) = S5;
      DM(6, I2) = R1;
      DM(6, I4) = S1;
      DM(11, I2) = R3;
      DM(11, I4) = S3;
      DM(12, I2) = R8;
      DM(12, I4) = S8;
      DM(13, I2) = R4;
      DM(13, I4) = S4;
      I2 = 0x301b70;
      I3 = 0x301b70;
      M4 = 0x2;
      BIT SET MODE1 0x200000;
      NOP;
      R11 = 0x40000000;
      R5 = DM(I2, M4);
      DM(-22, I0) = R5;                 // x1
      F6 = F5 * F9;
      F6 = CLIP F6 BY F0;
      F10 = ABS F6;
      F10 = F11 - F10;
      F6 = F6 * F10;
      F10 = ABS F6;
      F10 = F11 - F10;
      F6 = F6 * F10;
      F2 = F9 + F1;
      LCNTR = 0x20, DO wr_vc_hwend_49. UNTIL LCE;
      F13 = ABS F6, R5 = DM(I2, M4);
      F10 = F2 * F5, F0 = F11 - F13, R14 = DM(-26, I0);
      F4 = CLIP F10 BY F14, R9 = DM(-28, I0);
      F13 = ABS F4, R12 = DM(-30, I0);
      F10 = F0 * F6, F0 = F11 - F13, R14 = DM(-22, I0);
      F0 = F0 * F4, F7 = F10 - F14, DM(-22, I0) = R5;
      F13 = ABS F0;
      F8 = F3 * F7, F4 = F11 - F13;
      F6 = F0 * F4, F8 = F8 + F14;
      F3 = F3 + F12, DM(I3, M4) = R8;
.GLOBAL wr_vc_hwend_49.;
wr_vc_hwend_49.:
      F2 = F2 + F9;
      BIT CLR MODE1 0x200000;
      NOP;
.GLOBAL wr_vc_skip_48.;
wr_vc_skip_48.:
      I2 = DM(2, I1);
      I3 = DM(2, I5);
      R2 = DM(21, I2);
      S2 = DM(21, I3);
      R0 = DM(22, I2);
      S0 = DM(22, I3);
      R1 = DM(23, I2);
      S1 = DM(23, I3);
      R4 = DM(24, I2);
      S4 = DM(24, I3);
      R5 = DM(25, I2);
      S5 = DM(25, I3);
      R3 = DM(78, I0);                  // the last sample in
      DM(24, I2) = R3;
      R3 = DM(79, I0);                  // the last sample in
      DM(24, I3) = R3;
      I2 = 0x301b70;
      I3 = 0x301b70;
      M4 = 0x2;
      BIT SET MODE1 0x200000;
      NOP;
      DM(-32, I0) = R1;                 // c2
      R3 = DM(I2, M4);
      F4 = F4 * F0;
      F10 = F3 * F2;
      F10 = F4 + F10;
      F11 = F3 * F0;
      F15 = F5 * F1;
      LCNTR = 0x20, DO wr_vc_hwend_50. UNTIL LCE;
      F5 = F10 - F15, R4 = DM(I2, M4);
      F14 = F4 * F2, DM(I3, M4) = R5;
      F11 = F0 * F4, F10 = F11 + F14, R3 = DM(-32, I0);
.GLOBAL wr_vc_hwend_50.;
wr_vc_hwend_50.:
      F15 = F5 * F3;
      BIT CLR MODE1 0x200000;
      NOP;
      I2 = DM(2, I1);
      I3 = DM(2, I5);
      R0 = DM(78, I0);                  // the last sample out
      DM(25, I2) = R0;
      R0 = DM(79, I0);                  // the last sample out
      DM(25, I3) = R0;
      R0 = DM(-44, I0);
      R0 = FEXT R0 BY 20:1;
      R0 = PASS R0;
      IF NE JUMP 0xbf2db9;                   // -> wr_vc_skip_51.
      I2 = DM(3, I1);
      I4 = DM(19, I5);
      R4 = DM(0, I2);
      R8 = DM(0, I4);
      R1 = R1 - R1;
      F0 = MAX(F4, F8);
      COMP(F0, F1);
      IF LE JUMP 0xbf2db9;                   // -> wr_vc_off_53.
      F0 = MIN(F4, F8);
      COMP(F0, F1);
      IF LE JUMP 0xbf2d47;                   // -> wr_vc_single_52.
      I2 = DM(3, I1);
      I3 = DM(3, I5);
      I4 = DM(19, I5);
      R0 = DM(0, I2);
      S0 = DM(0, I4);
      BIT SET MODE1 0x200000;
      NOP;
      R1 = 0x0;
      F0 = MAX(F0, F1);
      R1 = 0x3f800000;
      F0 = MIN(F0, F1);
      R1 = 0x42fe0000;
      F2 = F0 * F1;
      R2 = TRUNC F2;
      R4 = LSHIFT R2 BY 2;
      R7 = 0x26e9c8;
      R4 = R7 + R4;
      BIT CLR MODE1 0x200000;
      NOP;
      I4 = R4;
      I2 = S4;
      R4 = DM(0, I4);
      S4 = DM(0, I2);
      I2 = DM(3, I1);
      I3 = DM(3, I5);
      R5 = DM(1, I2);
      S5 = DM(1, I3);
      R6 = DM(2, I2);
      S6 = DM(2, I3);
      R9 = DM(3, I2);
      S9 = DM(3, I3);
      R10 = DM(4, I2);
      S10 = DM(4, I3);
      I2 = 0x301b70;
      I3 = 0x301b68;
      M4 = 0x2;
      BIT SET MODE1 0x200000;
      NOP;
      R15 = TRUNC F4;
      F3 = FLOAT R15;
      F2 = F4 - F3;
      R1 = 0x3f800000;
      F3 = F1 - F2;
      R13 = 0x1;
      R1 = R13 + R15;
      R14 = R1 + R13;                   // the two periods
      R0 = R1 - R9;
      R0 = MAX(R0, R13);
      R0 = R13 + R0;
      R9 = PASS R9;
      IF EQ R0 = PASS R13;              // it takes the block's first sample
      R7 = R14 - R10;
      R7 = MAX(R7, R13);
      R7 = R13 + R7;
      R10 = PASS R10;
      IF EQ R7 = PASS R13;              // it takes the block's first sample
      R8 = 0x0;
      R12 = 0x0;
      LCNTR = 0x20, DO wr_vc_hwend_55. UNTIL LCE;
      R0 = R0 - R13, R4 = DM(I2, M4);
      IF EQ R0 = PASS R1, R5 = R4;
      R7 = R7 - R13;
      IF EQ R7 = PASS R14, R6 = R4;
      F8 = F3 * F5, F9 = F8 + F12;
.GLOBAL wr_vc_hwend_55.;
wr_vc_hwend_55.:
      F12 = F2 * F6, DM(I3, M4) = R9;
      F9 = F8 + F12;
      DM(I3, M4) = R9;
      R4 = 0x0;
      R9 = R1 - R0;
      R9 = R9 + R13;
      COMP(R13, R0);
      IF EQ R9 = PASS R4;
      R10 = R14 - R7;
      R10 = R10 + R13;
      COMP(R13, R7);
      IF EQ R10 = PASS R4;
      BIT CLR MODE1 0x200000;
      NOP;
      I2 = DM(3, I1);
      I3 = DM(3, I5);
      DM(1, I2) = R5;
      DM(1, I3) = S5;
      DM(2, I2) = R6;
      DM(2, I3) = S6;
      DM(3, I2) = R9;
      DM(3, I3) = S9;
      DM(4, I2) = R10;
      DM(4, I3) = S10;
      JUMP 0xbf2db9;                         // -> wr_vc_done_54.
.GLOBAL wr_vc_single_52.;
wr_vc_single_52.:
      I2 = DM(-40, I0);
      I3 = DM(-39, I0);
      I4 = 0x301b70;
      R10 = 0x20;
      LCNTR = R10, DO wr_vc_hwend_56. UNTIL LCE;
      R4 = DM(I4, M6);
      R5 = DM(I4, M6);
      DM(I2, M6) = R4;
.GLOBAL wr_vc_hwend_56.;
wr_vc_hwend_56.:
      DM(I3, M6) = R5;
      I4 = DM(3, I1);
      R4 = I4;
      R0 = DM(0, I4);
      R1 = R1 - R1;
      COMP(F0, F1);
      IF LE JUMP 0xbf2d7a;                   // -> wr_vc_off_57.
      R8 = DM(-40, I0);
      R12 = R8;
      R9 = 0x20;
      DM(I7, M7) = R0;
      DM(I7, M7) = R9;
      CJUMP 0xb8265b (DB);              // stock's C
      DM(I7, M7) = R2;
      DM(I7, M7) = 0xbf2d77;                 // return address - 1: wr_vc_cret_58. - 1
.GLOBAL wr_vc_cret_58.;
wr_vc_cret_58.:
      R0 = DM(I7, M6);
      R0 = DM(I7, M6);
.GLOBAL wr_vc_off_57.;
wr_vc_off_57.:
      R0 = DM(-44, I0);
      R0 = FEXT R0 BY 13:1;
      R0 = PASS R0;
      IF NE JUMP 0xbf2d9e;                   // -> wr_vc_skip_59.
      I4 = DM(3, I5);
      R4 = I4;
      R0 = DM(0, I4);
      R1 = R1 - R1;
      COMP(F0, F1);
      IF LE JUMP 0xbf2d9e;                   // -> wr_vc_off_60.
      R8 = DM(-39, I0);
      R12 = R8;
      R9 = 0x20;
      DM(I7, M7) = R0;
      DM(I7, M7) = R9;
      CJUMP 0xb8265b (DB);              // stock's C
      DM(I7, M7) = R2;
      DM(I7, M7) = 0xbf2d9b;                 // return address - 1: wr_vc_cret_61. - 1
.GLOBAL wr_vc_cret_61.;
wr_vc_cret_61.:
      R0 = DM(I7, M6);
      R0 = DM(I7, M6);
.GLOBAL wr_vc_off_60.;
wr_vc_off_60.:
.GLOBAL wr_vc_skip_59.;
wr_vc_skip_59.:
      I2 = DM(-40, I0);
      I3 = DM(-39, I0);
      I4 = 0x301b70;
      R10 = 0x20;
      LCNTR = R10, DO wr_vc_hwend_62. UNTIL LCE;
      R4 = DM(I2, M6);
      R5 = DM(I3, M6);
      DM(I4, M6) = R4;
.GLOBAL wr_vc_hwend_62.;
wr_vc_hwend_62.:
      DM(I4, M6) = R5;
      JUMP 0xbf2db9;                         // -> wr_vc_done_54.
.GLOBAL wr_vc_off_53.;
wr_vc_off_53.:
.GLOBAL wr_vc_done_54.;
wr_vc_done_54.:
.GLOBAL wr_vc_skip_51.;
wr_vc_skip_51.:
      R0 = DM(-44, I0);
      R0 = FEXT R0 BY 21:1;
      R0 = PASS R0;
      IF NE JUMP 0xbf2e16;                   // -> wr_vc_skip_63.
      I2 = DM(4, I1);
      I3 = DM(4, I5);
      I4 = DM(13, I5);
      R2 = DM(2, I2);
      S2 = DM(2, I4);
      R3 = DM(3, I2);
      S3 = DM(3, I4);
      R0 = DM(4, I2);
      S0 = DM(4, I4);
      R5 = DM(5, I2);
      S5 = DM(5, I4);
      R4 = DM(6, I2);
      S4 = DM(6, I3);
      R7 = DM(7, I2);
      S7 = DM(7, I3);
      I2 = 0x301b70;
      I3 = 0x301b70;
      M4 = 0x2;
      BIT SET MODE1 0x200000;
      NOP;
      F11 = F4 * F5;
      LCNTR = 0x20, DO wr_vc_hwend_64. UNTIL LCE;
      F8 = F4 * F2, R6 = DM(I2, M4);
      F14 = F6 * F3;
      F10 = F0 * F7, F4 = F8 - F14;
      F9 = F4 * F5;
      F15 = F9 - F11;
      F7 = F15 + F10;
.GLOBAL wr_vc_hwend_64.;
wr_vc_hwend_64.:
      R11 = PASS R9, DM(I3, M4) = R7;
      BIT CLR MODE1 0x200000;
      NOP;
      I2 = DM(4, I1);
      I3 = DM(4, I5);
      DM(6, I2) = R4;
      DM(6, I3) = S4;
      DM(7, I2) = R7;
      DM(7, I3) = S7;
.GLOBAL wr_vc_skip_63.;
wr_vc_skip_63.:
      R5 = DM(-38, I0);
      R8 = DM(-37, I0);
      COMP(R5, R8);
      IF NE JUMP 0xbf356b;                   // -> wr_vc_apart_66.
      R0 = 0x1;
      COMP(R5, R0);
      IF NE JUMP 0xbf2ec4;                   // -> wr_vc_pf1_70.
      I2 = DM(5, I1);
      I3 = DM(5, I5);
      I4 = DM(14, I5);
      R0 = DM(5, I2);
      S0 = DM(5, I4);
      R4 = DM(6, I2);
      S4 = DM(6, I4);
      R3 = DM(7, I2);
      S3 = DM(7, I4);
      R5 = DM(12, I2);
      S5 = DM(12, I4);
      R6 = DM(14, I2);
      S6 = DM(14, I4);
      R2 = DM(26, I2);
      S2 = DM(26, I4);
      R7 = DM(28, I2);
      S7 = DM(28, I4);
      R8 = DM(33, I2);
      S8 = DM(33, I4);
      R9 = DM(35, I2);
      S9 = DM(35, I4);
      R1 = DM(40, I2);
      S1 = DM(40, I4);
      R10 = DM(42, I2);
      S10 = DM(42, I4);
      R12 = DM(3, I2);
      S12 = DM(3, I3);
      R15 = DM(4, I2);
      S15 = DM(4, I3);
      I2 = 0x301b70;
      I3 = 0x301b70;
      M4 = 0x2;
      BIT SET MODE1 0x200000;
      NOP;
      DM(-28, I0) = R0;                 // f
      DM(-30, I0) = R4;                 // g
      DM(-20, I0) = R6;                 // ddry
      DM(-26, I0) = R7;                 // dlp
      DM(-12, I0) = R8;                 // bp
      DM(-24, I0) = R9;                 // dbp
      DM(-22, I0) = R10;                // dhp
      LCNTR = 0x20, DO wr_vc_hwend_71. UNTIL LCE;
      F14 = F12 * F3, R0 = DM(I2, M4);
      F11 = F0 - F14, R7 = DM(-30, I0);
      F11 = F0 * F5, F0 = F11 - F15, R6 = DM(-28, I0);
      F4 = F7 * F0, R10 = DM(-12, I0);
      F8 = F6 * F4, R9 = DM(-20, I0);
      F13 = F1 * F4, F0 = F8 + F12, R14 = DM(-24, I0);
      F14 = F0 * F6, F6 = F10 + F14, R4 = DM(-26, I0);
      F7 = F14 + F15, DM(-12, I0) = R6;
      F6 = F2 * F7;
      F10 = F10 * F0;
      F10 = F6 + F10, R6 = DM(-22, I0);
      F13 = F10 + F13;
      F11 = F13 + F11;
      F15 = F14 + F7, DM(I3, M4) = R11;
      F12 = F8 + F0;
      F5 = F5 + F9;
      F2 = F2 + F4;
.GLOBAL wr_vc_hwend_71.;
wr_vc_hwend_71.:
      F1 = F1 + F6;
      BIT CLR MODE1 0x200000;
      NOP;
      I2 = DM(5, I1);
      I3 = DM(5, I5);
      DM(3, I2) = R12;
      DM(3, I3) = S12;
      DM(4, I2) = R15;
      DM(4, I3) = S15;
      JUMP 0xbf3691;                         // -> wr_vc_filtered_65.
.GLOBAL wr_vc_pf1_70.;
wr_vc_pf1_70.:
      R0 = 0x2;
      COMP(R5, R0);
      IF NE JUMP 0xbf2fce;                   // -> wr_vc_pf2_72.
      I2 = DM(6, I1);
      I3 = DM(6, I5);
      I4 = DM(15, I5);
      R3 = DM(14, I2);
      S3 = DM(14, I4);
      R6 = DM(21, I2);
      S6 = DM(21, I4);
      R8 = DM(28, I2);
      S8 = DM(28, I4);
      R9 = DM(35, I2);
      S9 = DM(35, I4);
      R10 = DM(42, I2);
      S10 = DM(42, I4);
      R11 = DM(49, I2);
      S11 = DM(49, I4);
      R12 = DM(54, I2);
      S12 = DM(54, I4);
      R15 = DM(56, I2);
      S15 = DM(56, I4);
      R1 = DM(63, I2);
      S1 = DM(63, I4);
      R0 = DM(68, I2);
      S0 = DM(68, I4);
      R4 = DM(70, I2);
      S4 = DM(70, I4);
      R13 = DM(11, I2);
      S13 = DM(11, I3);
      BIT SET MODE1 0x200000;
      NOP;
      DM(-30, I0) = R6;                 // dc1
      DM(-28, I0) = R8;                 // dc2
      DM(-24, I0) = R10;                // dc4
      DM(-22, I0) = R11;                // dc5
      DM(2, I0) = R12;                  // c6
      DM(-20, I0) = R15;                // dc6
      DM(-18, I0) = R1;                 // dc7
      DM(10, I0) = R13;                 // q
      R2 = 0x40800000;
      F3 = F3 * F2;
      DM(-32, I0) = R3;                 // dc0
      R2 = 0x40800000;
      F9 = F9 * F2;
      DM(-26, I0) = R9;                 // dc3
      R2 = 0x3f000000;
      F0 = F0 * F2;
      DM(6, I0) = R0;                   // c8
      R2 = 0x3f000000;
      F4 = F4 * F2;
      DM(-16, I0) = R4;                 // dc8
      R3 = 0x3e000000;
      DM(-14, I0) = R3;                 // eighth
      R3 = 0x40800000;
      DM(-12, I0) = R3;                 // four
      BIT CLR MODE1 0x200000;
      NOP;
      R1 = DM(12, I2);
      S1 = DM(12, I4);
      R0 = DM(19, I2);
      S0 = DM(19, I4);
      R4 = DM(26, I2);
      S4 = DM(26, I4);
      R13 = DM(33, I2);
      S13 = DM(33, I4);
      R2 = DM(40, I2);
      S2 = DM(40, I4);
      R5 = DM(47, I2);
      S5 = DM(47, I4);
      R14 = DM(61, I2);
      S14 = DM(61, I4);
      R7 = DM(10, I2);
      S7 = DM(10, I3);
      I2 = 0x301b70;
      I3 = 0x301b70;
      M4 = 0x2;
      BIT SET MODE1 0x200000;
      NOP;
      R3 = 0x40800000;
      F1 = F1 * F3;
      R3 = 0x40800000;
      F13 = F13 * F3;
      LCNTR = 0x20, DO wr_vc_hwend_73. UNTIL LCE;
      F9 = F2 * F7, R6 = DM(I2, M4);
      F12 = F6 * F13, R8 = DM(2, I0);
      F9 = F1 * F6, F11 = F9 - F12, R3 = DM(10, I0);
      F10 = F6 * F8, R15 = DM(-20, I0);
      F12 = F0 * F7, F15 = F8 + F15, R8 = DM(-22, I0);
      F12 = F3 * F5, F9 = F9 + F12, DM(12, I0) = R11;
      F12 = F3 * F4, F11 = F11 + F12, DM(14, I0) = R9;
      F3 = F14 * F3, DM(10, I0) = R11;
      F11 = F3 + F10, DM(2, I0) = R15;
      F3 = F6 - F11, R15 = DM(-24, I0);
      F6 = F6 + F11, R10 = DM(6, I0);
      F11 = F10 * F3, R3 = DM(-14, I0);
      F12 = F3 * F6, F7 = F9 - F12, R9 = DM(-18, I0);
      F14 = F14 + F9, R9 = DM(-32, I0);
      F1 = F1 + F9, R9 = DM(-28, I0);
      F6 = F11 + F12, R12 = DM(-16, I0);
      F2 = F2 + F15, R3 = DM(-12, I0);
      F6 = F3 * F6, F11 = F10 + F12, R10 = DM(-30, I0);
      F0 = F0 + F10, DM(6, I0) = R11;
      F5 = F5 + F8, DM(I3, M4) = R6;
      F4 = F4 + F9, R11 = DM(-26, I0);
.GLOBAL wr_vc_hwend_73.;
wr_vc_hwend_73.:
      F13 = F13 + F11;
      BIT CLR MODE1 0x200000;
      NOP;
      I2 = DM(6, I1);
      I3 = DM(6, I5);
      DM(10, I2) = R7;
      DM(10, I3) = S7;
      R0 = DM(10, I0);
      DM(11, I2) = R0;                  // q
      R0 = DM(11, I0);
      DM(11, I3) = R0;                  // q
      JUMP 0xbf3691;                         // -> wr_vc_filtered_65.
.GLOBAL wr_vc_pf2_72.;
wr_vc_pf2_72.:
      R0 = 0x3;
      COMP(R5, R0);
      IF NE JUMP 0xbf31e9;                   // -> wr_vc_pf3_74.
      I2 = DM(7, I1);
      I3 = DM(7, I5);
      I4 = DM(16, I5);
      R0 = DM(0, I2);
      S0 = DM(0, I4);
      R4 = DM(25, I2);
      S4 = DM(25, I4);
      R1 = DM(1, I2);
      S1 = DM(1, I4);
      R5 = DM(18, I2);
      S5 = DM(18, I4);
      R2 = DM(2, I2);
      S2 = DM(2, I4);
      R6 = DM(32, I2);
      S6 = DM(32, I4);
      BIT SET MODE1 0x200000;
      NOP;
      R12 = 0x3d000000;
      F8 = F0 - F4;
      F8 = F12 * F8;
      DM(-32, I0) = R8;
      DM(-12, I0) = R4;
      F9 = F1 - F5;
      F9 = F12 * F9;
      DM(-30, I0) = R9;
      DM(-10, I0) = R5;
      R13 = 0x3e800000;
      F2 = F2 * F13;
      F10 = F2 - F6;
      F10 = F12 * F10;
      DM(-28, I0) = R10;
      DM(-8, I0) = R6;
      BIT CLR MODE1 0x200000;
      NOP;
      DM(24, I2) = R4;
      DM(24, I4) = S4;
      DM(25, I2) = R0;
      DM(25, I4) = S0;
      DM(26, I2) = R8;
      DM(26, I4) = S8;
      DM(17, I2) = R5;
      DM(17, I4) = S5;
      DM(18, I2) = R1;
      DM(18, I4) = S1;
      DM(19, I2) = R9;
      DM(19, I4) = S9;
      DM(31, I2) = R6;
      DM(31, I4) = S6;
      DM(32, I2) = R2;
      DM(32, I4) = S2;
      DM(33, I2) = R10;
      DM(33, I4) = S10;
      R0 = DM(3, I2);
      S0 = DM(3, I4);
      R4 = DM(39, I2);
      S4 = DM(39, I4);
      R1 = DM(4, I2);
      S1 = DM(4, I4);
      R5 = DM(46, I2);
      S5 = DM(46, I4);
      R2 = DM(14, I2);
      S2 = DM(14, I4);
      R6 = DM(53, I2);
      S6 = DM(53, I4);
      BIT SET MODE1 0x200000;
      NOP;
      R12 = 0x3d000000;
      F8 = F0 - F4;
      F8 = F12 * F8;
      DM(-24, I0) = R8;
      DM(-4, I0) = R4;
      F9 = F1 - F5;
      F9 = F12 * F9;
      DM(-26, I0) = R9;
      DM(-6, I0) = R5;
      R13 = 0xbe000000;
      F2 = F2 * F13;
      F10 = F2 - F6;
      F10 = F12 * F10;
      DM(-18, I0) = R10;
      DM(-2, I0) = R6;
      BIT CLR MODE1 0x200000;
      NOP;
      DM(38, I2) = R4;
      DM(38, I4) = S4;
      DM(39, I2) = R0;
      DM(39, I4) = S0;
      DM(40, I2) = R8;
      DM(40, I4) = S8;
      DM(45, I2) = R5;
      DM(45, I4) = S5;
      DM(46, I2) = R1;
      DM(46, I4) = S1;
      DM(47, I2) = R9;
      DM(47, I4) = S9;
      DM(52, I2) = R6;
      DM(52, I4) = S6;
      DM(53, I2) = R2;
      DM(53, I4) = S2;
      DM(54, I2) = R10;
      DM(54, I4) = S10;
      R0 = DM(5, I2);
      S0 = DM(5, I3);
      R1 = DM(9, I2);
      S1 = DM(9, I3);
      R2 = DM(10, I2);
      S2 = DM(10, I3);
      R3 = DM(11, I2);
      S3 = DM(11, I3);
      R4 = DM(12, I2);
      S4 = DM(12, I3);
      I2 = 0x301b70;
      I3 = 0x301b70;
      M4 = 0x2;
      I4 = 0x26b3a8;
      I5 = 0x26b3ac;
      BIT SET MODE1 0x200000;
      NOP;
      DM(0, I0) = R0;                   // u
      DM(2, I0) = R1;                   // p0
      DM(4, I0) = R2;                   // p1
      DM(6, I0) = R3;                   // p2
      DM(8, I0) = R4;                   // p3
      R0 = 0x3f800000;
      DM(-22, I0) = R0;                 // one
      R0 = 0x40800000;
      DM(-20, I0) = R0;                 // four
      R0 = 0x3f000000;
      DM(-16, I0) = R0;                 // half
      R0 = 0x447fc000;
      DM(-14, I0) = R0;                 // last
      R5 = DM(-12, I0);                 // a
      R1 = DM(-10, I0);                 // g
      LCNTR = 0x20, DO wr_vc_hwend_75. UNTIL LCE;
      R6 = DM(2, I0);
      F14 = F5 * F6, R4 = DM(0, I0);
      F8 = F1 * F4, R7 = DM(4, I0);
      F9 = F1 * F6, F6 = F8 - F14, R4 = DM(6, I0);
      F12 = F1 * F6, R0 = DM(I2, M4);
      F13 = F1 * F7, F10 = F9 + F12, R3 = DM(8, I0);
      F15 = F5 * F7, R6 = DM(-8, I0);
      F12 = F1 * F4, F7 = F10 - F15, R11 = DM(-4, I0);
      F10 = F1 * F7, R7 = DM(-6, I0);
      F10 = F3 * F5, F2 = F10 + F13, R3 = DM(-22, I0);
      F4 = F5 * F4, R3 = DM(-2, I0);
      F2 = F2 - F4, R3 = DM(-22, I0);
      F2 = F1 * F2, R3 = DM(-2, I0);
      F0 = F6 * F0, R3 = DM(-22, I0);
      F2 = F12 + F2, R3 = DM(-2, I0);
      F2 = F2 - F10, R3 = DM(-22, I0);
      F3 = F11 * F0, R7 = DM(-2, I0);
      F3 = F2 + F3, R2 = DM(-6, I0);
      F3 = F2 * F3, R7 = DM(-22, I0);
      F3 = CLIP F3 BY F7, R2 = DM(-2, I0);
      F7 = F2 * F3, R11 = DM(-6, I0);
      R2 = DM(-4, I0);
      R11 = DM(-16, I0);
      F7 = F7 + F11, R11 = DM(-6, I0);
      R11 = DM(-14, I0);
      F11 = F7 * F11, R7 = DM(-6, I0);
      R7 = TRUNC F11, R2 = DM(-22, I0);
      F2 = FLOAT R7, R6 = DM(-4, I0);
      F2 = F11 - F2, R11 = DM(-8, I0);
      BIT CLR MODE1 0x200000;
      M3 = R7;
      R11 = S7;
      M2 = R11;
      R6 = DM(M3, I4);
      R11 = DM(M2, I4);
      S6 = R11;
      R11 = DM(M3, I5);
      R7 = DM(M2, I5);
      S11 = R7;
      BIT SET MODE1 0x200000;
      NOP;
      F11 = F2 * F11, R7 = DM(-8, I0);
      R7 = DM(-22, I0);
      F2 = F7 - F2, DM(10, I0) = R6;
      F6 = F2 * F6, R2 = DM(-8, I0);
      F11 = F6 + F11, R6 = DM(-4, I0);
      F11 = F0 + F11, R0 = DM(-6, I0);
      F7 = CLIP F11 BY F7, R11 = DM(-2, I0);
      F11 = F1 * F7, DM(12, I0) = R3;
      F8 = F8 + F11, R11 = DM(-2, I0);
      F8 = F8 - F14, DM(0, I0) = R7;
      F14 = F1 * F8, DM(2, I0) = R8;
      F9 = F9 + F14, R14 = DM(-30, I0);
      F7 = F9 - F15, R8 = DM(-32, I0);
      F9 = F1 * F7, DM(4, I0) = R7;
      F9 = F13 + F9, R7 = DM(-20, I0);
      F4 = F9 - F4, R9 = DM(-28, I0);
      F13 = F1 * F4, DM(6, I0) = R4;
      F15 = F12 + F13, R12 = DM(-18, I0);
      F13 = F3 * F7, F7 = F11 + F12, R12 = DM(-24, I0);
      F3 = F15 - F10, DM(-2, I0) = R7;
      F5 = F5 + F8, DM(I3, M4) = R13;
      F11 = F6 + F12, DM(8, I0) = R3;
      F1 = F1 + F14, DM(-4, I0) = R11;
      F14 = F2 + F9, R11 = DM(-26, I0);
      F6 = F0 + F11, DM(-8, I0) = R14;
.GLOBAL wr_vc_hwend_75.;
wr_vc_hwend_75.:
      DM(-6, I0) = R6;
      BIT CLR MODE1 0x200000;
      NOP;
      I5 = DM(-41, I0);                 // (the table line's)
      I2 = DM(7, I1);
      I3 = DM(7, I5);
      R0 = DM(0, I0);
      DM(5, I2) = R0;                   // u
      R0 = DM(1, I0);
      DM(5, I3) = R0;                   // u
      R0 = DM(2, I0);
      DM(9, I2) = R0;                   // p0
      R0 = DM(3, I0);
      DM(9, I3) = R0;                   // p0
      R0 = DM(4, I0);
      DM(10, I2) = R0;                  // p1
      R0 = DM(5, I0);
      DM(10, I3) = R0;                  // p1
      R0 = DM(6, I0);
      DM(11, I2) = R0;                  // p2
      R0 = DM(7, I0);
      DM(11, I3) = R0;                  // p2
      R0 = DM(8, I0);
      DM(12, I2) = R0;                  // p3
      R0 = DM(9, I0);
      DM(12, I3) = R0;                  // p3
      JUMP 0xbf3691;                         // -> wr_vc_filtered_65.
.GLOBAL wr_vc_pf3_74.;
wr_vc_pf3_74.:
      R0 = 0x6;
      COMP(R5, R0);
      IF EQ JUMP 0xbf31f5;                   // -> wr_vc_comb_68.
      R0 = 0x4;
      COMP(R5, R0);
      IF NE JUMP 0xbf3495;                   // -> wr_vc_pf4_76.
.GLOBAL wr_vc_comb_68.;
wr_vc_comb_68.:
      I2 = DM(8, I1);
      I3 = DM(8, I5);
      I4 = DM(18, I5);
      R1 = DM(2, I2);
      S1 = DM(2, I4);
      R2 = DM(10, I2);
      S2 = DM(10, I4);
      R3 = DM(4, I2);
      S3 = DM(4, I4);
      R4 = DM(15, I2);
      S4 = DM(15, I4);
      R6 = DM(0, I2);
      S6 = DM(0, I3);
      R7 = DM(13, I2);
      S7 = DM(13, I3);
      R8 = DM(14, I2);
      S8 = DM(14, I3);
      R10 = DM(17, I2);
      S10 = DM(17, I3);
      R9 = DM(16, I2);
      S9 = DM(16, I3);
      BIT SET MODE1 0x200000;
      NOP;
      R5 = 0x3d000000;
      F11 = F2 - F3;
      F11 = F5 * F11;
      R12 = 0x3f800000;
      R13 = 0x0;
      R14 = 0x20;
      DM(-18, I0) = R1;                 // k
      DM(-10, I0) = R3;                 // g
      DM(2, I0) = R4;                   // new
      DM(-32, I0) = R5;                 // dxf
      DM(8, I0) = R9;                   // ring
      DM(-16, I0) = R11;                // dg
      DM(-22, I0) = R12;                // one
      DM(-14, I0) = R13;                // xf
      DM(12, I0) = R14;                 // left
      DM(-12, I0) = R6;                 // s
      DM(4, I0) = R7;                   // old
      DM(6, I0) = R8;                   // pos
      DM(10, I0) = R10;                 // fresh
      BIT CLR MODE1 0x200000;
      NOP;
      DM(3, I2) = R3;
      DM(3, I4) = S3;
      DM(4, I2) = R2;
      DM(4, I4) = S2;
      DM(5, I2) = R11;
      DM(5, I4) = S11;
      BIT SET MODE1 0x200000;
      NOP;
      R4 = DM(6, I0);                   // pos
      F4 = FLOAT R4;
      R5 = DM(2, I0);                   // new
      F4 = F4 - F5;
      R2 = 0x0;
      R3 = 0x46000000;
      COMP(F4, F2);
      IF LT F4 = F4 + F3;
      R7 = DM(-22, I0);                 // one
      R5 = TRUNC F4;
      F6 = FLOAT R5;
      F6 = F4 - F6;
      DM(2, I0) = R5;                   // new
      DM(-30, I0) = R6;                 // fn
      F6 = F7 - F6;
      DM(-26, I0) = R6;                 // gn
      R4 = DM(4, I0);                   // old
      R5 = TRUNC F4;
      F6 = FLOAT R5;
      F6 = F4 - F6;
      DM(4, I0) = R5;                   // old
      DM(-28, I0) = R6;                 // fo
      F6 = F7 - F6;
      DM(-24, I0) = R6;                 // go
      BIT CLR MODE1 0x200000;
      NOP;
      I2 = 0x301b70;
      I3 = 0x301b70;
      M4 = 0x2;
.GLOBAL wr_vc_piece_77.;
wr_vc_piece_77.:
      BIT SET MODE1 0x200000;
      NOP;
      R0 = DM(2, I0);                   // new
      R1 = DM(4, I0);                   // old
      R2 = DM(6, I0);                   // pos
      R15 = 0x1fff;
      R14 = 0x1;
      R13 = 0x0;
      R3 = R0 + R14;
      R3 = R3 AND R15;                  // the second word
      R4 = R1 + R14;
      R4 = R4 AND R15;                  // the second word
      R8 = R15 - R0;
      R9 = R15 - R1;
      R8 = MIN(R8, R9);
      R8 = MAX(R8, R14);                // to the end of the delay (its last word alone)
      R9 = R15 - R2;
      R9 = R9 + R14;
      R8 = MIN(R8, R9);
      R11 = R13 - R14;
      R10 = PASS R11;
      COMP(R2, R0);
      IF LE R10 = PASS R13;             // nothing written there
      COMP(R2, R3);
      IF LE R10 = PASS R13;             // nothing written there
      R12 = DM(10, I0);                 // fresh
      R12 = PASS R12;
      IF EQ R10 = PASS R11;             // (since the last clear)
      DM(-20, I0) = R10;                // mask
      R11 = PASS R13;
      COMP(R3, R2);
      IF EQ R11 = PASS R14;             // it reads the word it writes
      COMP(R4, R2);
      IF EQ R11 = PASS R14;             // it reads the word it writes
      R12 = DM(8, I0);                  // ring
      R9 = R4;
      R4 = R2 - R3;
      R4 = R4 - R14;
      R2 = R9 - R3;
      R5 = LSHIFT R0 BY 2;
      R5 = R12 + R5;
      R6 = LSHIFT R3 BY 2;
      R6 = R12 + R6;
      R7 = LSHIFT R1 BY 2;
      R7 = R12 + R7;
      R9 = LSHIFT R9 BY 2;
      R9 = R12 + R9;
      R3 = R2;
      R14 = 0x4;
      R10 = R6 + R14;
      BIT CLR MODE1 0x200000;
      NOP;
      R12 = S8;
      R8 = MIN(R8, R12);
      R12 = DM(12, I0);                 // left
      R8 = MIN(R8, R12);
      R12 = R12 - R8;
      DM(12, I0) = R12;                 // left
      S8 = R8;
      R12 = S11;
      R11 = R11 OR R12;
      S11 = R11;
      I4 = R5;
      I5 = S5;
      R5 = DM(0, I4);
      R0 = DM(0, I5);
      S5 = R0;
      I4 = R6;
      I5 = S6;
      R6 = DM(0, I4);
      R0 = DM(0, I5);
      S6 = R0;
      I4 = R7;
      I5 = S7;
      R7 = DM(0, I4);
      R0 = DM(0, I5);
      S7 = R0;
      I4 = R9;
      I5 = S9;
      R9 = DM(0, I4);
      R0 = DM(0, I5);
      S9 = R0;
      I4 = R10;
      I5 = S10;
      M0 = R3;
      M2 = S3;
      M1 = R4;
      M3 = S4;
      BIT SET MODE1 0x200000;
      NOP;
      R15 = 0x1fff;
      R0 = DM(2, I0);                   // new
      R0 = R8 + R0;
      R0 = R0 AND R15;
      DM(2, I0) = R0;                   // new
      R0 = DM(4, I0);                   // old
      R0 = R8 + R0;
      R0 = R0 AND R15;
      DM(4, I0) = R0;                   // old
      R0 = DM(6, I0);                   // pos
      R1 = DM(10, I0);                  // fresh
      R0 = R8 + R0;
      R2 = 0x0;
      COMP(R15, R0);
      IF LT R1 = PASS R2;               // the delay is full
      R0 = R0 AND R15;
      DM(6, I0) = R0;                   // pos
      DM(10, I0) = R1;                  // fresh
      DM(-8, I0) = R6;                  // bn
      DM(-6, I0) = R9;                  // bo
      R11 = PASS R11;
      IF NE JUMP 0xbf33e3;                   // -> wr_vc_near_78.
      R0 = DM(-26, I0);                 // gn
      F0 = F0 * F5;
      DM(-4, I0) = R0;                  // pn
      R0 = DM(-24, I0);                 // go
      F0 = F0 * F7;
      DM(-2, I0) = R0;                  // po
      R1 = R8;
      R7 = DM(-8, I0);                  // bn
      R6 = DM(-6, I0);                  // bo
      R0 = DM(-28, I0);                 // fo
      R5 = DM(-10, I0);                 // g
      R9 = DM(-22, I0);                 // one
      R10 = DM(-4, I0);                 // pn
      R14 = DM(-2, I0);                 // po
      R15 = DM(-12, I0);                // s
      R12 = DM(-14, I0);                // xf
      LCNTR = R1, DO wr_vc_hwend_80. UNTIL LCE;
      F8 = F0 * F6, F4 = F9 - F12, R2 = DM(-30, I0);
      F13 = F2 * F7, F1 = F8 + F14, R11 = DM(-20, I0);
      F13 = F1 * F4, F3 = F10 + F13, R4 = DM(-18, I0);
      F8 = F12 * F3, R3 = DM(I2, M4);
      F1 = F8 + F13, R2 = DM(-24, I0);
      R8 = R1 AND R11, R1 = DM(-26, I0);
      F10 = F1 * F7, F1 = F8 - F15, R8 = DM(-32, I0);
      F8 = F1 * F4, F12 = F8 + F12, R13 = DM(-16, I0);
      F14 = F2 * F6, F2 = F8 + F15;
      F11 = F5 * F2;
      F11 = F11 + F3;
      F11 = CLIP F11 BY F9;
      BIT CLR MODE1 0x200000;
      NOP;
      DM(M1, I4) = R11;
      DM(M3, I5) = S11;
      R6 = DM(M0, I4);
      S6 = DM(M2, I5);
      R7 = DM(I4, M6);
      S7 = DM(I5, M6);
      BIT SET MODE1 0x200000;
      NOP;
      F15 = F8 + F2, DM(I3, M4) = R11;
.GLOBAL wr_vc_hwend_80.;
wr_vc_hwend_80.:
      F5 = F5 + F13;
      DM(-12, I0) = R15;                // s
      DM(-10, I0) = R5;                 // g
      DM(-14, I0) = R12;                // xf
      JUMP 0xbf345d;                         // -> wr_vc_ran_79.
.GLOBAL wr_vc_near_78.;
wr_vc_near_78.:
      DM(-4, I0) = R5;                  // pn
      DM(-2, I0) = R7;                  // po
      R0 = R8;
      R4 = DM(-8, I0);                  // bn
      R1 = DM(-6, I0);                  // bo
      R7 = DM(-28, I0);                 // fo
      R5 = DM(-10, I0);                 // g
      R9 = DM(-22, I0);                 // one
      R3 = DM(-4, I0);                  // pn
      R2 = DM(-2, I0);                  // po
      R12 = DM(-12, I0);                // s
      R14 = DM(-14, I0);                // xf
      LCNTR = R0, DO wr_vc_hwend_81. UNTIL LCE;
      F10 = F1 * F7, F6 = F9 - F14, R15 = DM(-26, I0);
      F15 = F3 * F15, R11 = DM(-24, I0);
      F13 = F2 * F11, R0 = DM(-30, I0);
      F10 = F0 * F4, F0 = F10 + F13, DM(0, I0) = R6;
      F10 = F0 * F6, F0 = F10 + F15, R15 = DM(-20, I0);
      F13 = F14 * F0, R6 = DM(-18, I0);
      F8 = F13 + F10, R11 = DM(I2, M4);
      R8 = R8 AND R15, R10 = DM(-32, I0);
      F0 = F8 - F12, R15 = DM(-16, I0);
      F10 = F0 * F6, F14 = F10 + F14;
      F0 = F10 + F12;
      F13 = F5 * F0;
      F8 = F13 + F11;
      F8 = CLIP F8 BY F9;
      BIT CLR MODE1 0x200000;
      NOP;
      DM(M1, I4) = R8;
      DM(M3, I5) = S8;
      R1 = DM(M0, I4);
      S1 = DM(M2, I5);
      R4 = DM(I4, M7);
      S4 = DM(I5, M7);
      R2 = DM(M0, I4);
      S2 = DM(M2, I5);
      R3 = DM(I4, M4);
      S3 = DM(I5, M4);
      BIT SET MODE1 0x200000;
      NOP;
      F12 = F10 + F0, DM(I3, M4) = R8;
.GLOBAL wr_vc_hwend_81.;
wr_vc_hwend_81.:
      F5 = F5 + F15;
      DM(-12, I0) = R12;                // s
      DM(-10, I0) = R5;                 // g
      DM(-14, I0) = R14;                // xf
.GLOBAL wr_vc_ran_79.;
wr_vc_ran_79.:
      BIT CLR MODE1 0x200000;
      NOP;
      R0 = DM(12, I0);                  // left
      R0 = PASS R0;
      IF NE JUMP 0xbf329b;                   // -> wr_vc_piece_77.
      I5 = DM(-41, I0);
      BIT SET MODE1 0x200000;
      NOP;
      R0 = DM(2, I0);                   // new
      R1 = DM(-30, I0);                 // fn
      F7 = FLOAT R0;
      F7 = F7 + F1;
      R6 = DM(-12, I0);                 // s
      R8 = DM(6, I0);                   // pos
      R10 = DM(10, I0);                 // fresh
      BIT CLR MODE1 0x200000;
      NOP;
      I2 = DM(8, I1);
      I3 = DM(8, I5);
      DM(0, I2) = R6;
      DM(0, I3) = S6;
      DM(13, I2) = R7;
      DM(13, I3) = S7;
      DM(14, I2) = R8;
      DM(14, I3) = S8;
      DM(17, I2) = R10;
      DM(17, I3) = S10;
      JUMP 0xbf3691;                         // -> wr_vc_filtered_65.
.GLOBAL wr_vc_pf4_76.;
wr_vc_pf4_76.:
      R0 = 0x5;
      COMP(R5, R0);
      IF NE JUMP 0xbf355f;                   // -> wr_vc_pf5_82.
      I2 = DM(11, I1);                  // the crossfade's words
      I4 = DM(11, I5);
      R0 = DM(0, I2);
      S0 = DM(0, I4);
      R7 = DM(2, I2);
      S7 = DM(2, I4);
      R8 = DM(7, I2);
      S8 = DM(7, I4);
      R9 = DM(9, I2);
      S9 = DM(9, I4);
      BIT SET MODE1 0x200000;
      NOP;
      DM(0, I0) = R0;                   // a
      DM(-20, I0) = R7;                 // da
      DM(2, I0) = R8;                   // b
      DM(-18, I0) = R9;                 // db
      BIT CLR MODE1 0x200000;
      NOP;
      I2 = DM(9, I1);
      I3 = DM(9, I5);
      I4 = DM(17, I5);
      R13 = DM(11, I2);
      S13 = DM(11, I4);
      R0 = DM(13, I2);
      S0 = DM(13, I4);
      R10 = DM(18, I2);
      S10 = DM(18, I4);
      R7 = DM(20, I2);
      S7 = DM(20, I4);
      R2 = DM(25, I2);
      S2 = DM(25, I4);
      R8 = DM(27, I2);
      S8 = DM(27, I4);
      R4 = DM(32, I2);
      S4 = DM(32, I4);
      R9 = DM(34, I2);
      S9 = DM(34, I4);
      R5 = DM(39, I2);
      S5 = DM(39, I4);
      R11 = DM(41, I2);
      S11 = DM(41, I4);
      R3 = DM(46, I2);
      S3 = DM(46, I4);
      R12 = DM(48, I2);
      S12 = DM(48, I4);
      R1 = DM(9, I2);
      S1 = DM(9, I3);
      R6 = DM(10, I2);
      S6 = DM(10, I3);
      I2 = 0x301b70;
      I3 = 0x301b70;
      M4 = 0x2;
      BIT SET MODE1 0x200000;
      NOP;
      DM(-32, I0) = R0;                 // dc0
      DM(-30, I0) = R7;                 // dc1
      DM(-28, I0) = R8;                 // dc2
      F4 = -F4;
      F9 = -F9;
      DM(-26, I0) = R9;                 // dc3
      DM(-24, I0) = R11;                // dc4
      DM(-22, I0) = R12;                // dc5
      LCNTR = 0x20, DO wr_vc_hwend_83. UNTIL LCE;
      F14 = F1 * F10, R0 = DM(I2, M4);
      F11 = F13 * F0, R7 = DM(2, I0);
      F15 = F2 * F6, F11 = F11 + F14, R14 = DM(-30, I0);
      F12 = F1 * F5, F1 = F11 - F15, R11 = DM(-24, I0);
      F8 = F0 * F7, F10 = F10 + F14, R14 = DM(0, I0);
      F15 = F14 * F1, R9 = DM(-20, I0);
      F8 = F0 * F4, F15 = F8 + F15, R0 = DM(-32, I0);
      F12 = F3 * F6, F8 = F8 + F12, DM(I3, M4) = R15;
      F6 = F8 + F12, R15 = DM(-26, I0);
      F4 = F4 + F15, R12 = DM(-22, I0);
      F3 = F3 + F12, R12 = DM(-18, I0);
      F8 = F7 + F12, R15 = DM(-28, I0);
      F2 = F2 + F15, DM(2, I0) = R8;
      F7 = F14 + F9;
      F5 = F5 + F11, DM(0, I0) = R7;
.GLOBAL wr_vc_hwend_83.;
wr_vc_hwend_83.:
      F13 = F13 + F0;
      BIT CLR MODE1 0x200000;
      NOP;
      I2 = DM(9, I1);
      I3 = DM(9, I5);
      DM(9, I2) = R1;
      DM(9, I3) = S1;
      DM(10, I2) = R6;
      DM(10, I3) = S6;
      JUMP 0xbf3691;                         // -> wr_vc_filtered_65.
.GLOBAL wr_vc_pf5_82.;
wr_vc_pf5_82.:
      R0 = 0x0;
      COMP(R5, R0);
      IF EQ JUMP 0xbf3691;                   // -> wr_vc_filtered_65.
      R0 = 0x7;
      COMP(R5, R0);
      IF EQ JUMP 0xbf3691;                   // -> wr_vc_filtered_65.
.GLOBAL wr_vc_apart_66.;
wr_vc_apart_66.:
      R0 = R5 XOR R8;                   // COMB - and COMB +: the one pair of numbers with 4 in both and 2 in one
      R1 = 0x2;
      COMP(R0, R1);
      IF NE JUMP 0xbf357b;                   // -> wr_vc_other_69.
      R0 = R5 AND R8;
      R1 = 0x4;
      COMP(R0, R1);
      IF EQ JUMP 0xbf31f5;                   // -> wr_vc_comb_68.
.GLOBAL wr_vc_other_69.;
wr_vc_other_69.:
      I2 = DM(-40, I0);
      I3 = DM(-39, I0);
      I4 = 0x301b70;
      R10 = 0x20;
      LCNTR = R10, DO wr_vc_hwend_84. UNTIL LCE;
      R4 = DM(I4, M6);
      R5 = DM(I4, M6);
      DM(I2, M6) = R4;
.GLOBAL wr_vc_hwend_84.;
wr_vc_hwend_84.:
      DM(I3, M6) = R5;
      R7 = R7 - R7;                     // the lane (a stage keeps R5 R7 R9 R14)
      R9 = 0x20;
      R14 = DM(-40, I0);
      R5 = DM(-38, I0);
.GLOBAL wr_vc_side_67.;
wr_vc_side_67.:
      R0 = 0x1;
      COMP(R5, R0);
      IF NE JUMP 0xbf35b2;                   // -> wr_vc_f1_86.
      R4 = DM(5, I1);                   // filter type 1: the lane's state
      R8 = R14;
      R12 = R14;
      DM(I7, M7) = R0;
      DM(I7, M7) = R9;
      CJUMP 0xb82342 (DB);              // stock's C
      DM(I7, M7) = R2;
      DM(I7, M7) = 0xbf35ac;                 // return address - 1: wr_vc_cret_87. - 1
.GLOBAL wr_vc_cret_87.;
wr_vc_cret_87.:
      R0 = DM(I7, M6);
      R0 = DM(I7, M6);
      JUMP 0xbf365f;                         // -> wr_vc_fdone_85.
.GLOBAL wr_vc_f1_86.;
wr_vc_f1_86.:
      R0 = 0x2;
      COMP(R5, R0);
      IF NE JUMP 0xbf35ca;                   // -> wr_vc_f2_88.
      R4 = DM(6, I1);                   // filter type 2: the lane's state
      R8 = R14;
      R12 = R14;
      DM(I7, M7) = R0;
      DM(I7, M7) = R9;
      CJUMP 0xb81a16 (DB);              // stock's C
      DM(I7, M7) = R2;
      DM(I7, M7) = 0xbf35c4;                 // return address - 1: wr_vc_cret_89. - 1
.GLOBAL wr_vc_cret_89.;
wr_vc_cret_89.:
      R0 = DM(I7, M6);
      R0 = DM(I7, M6);
      JUMP 0xbf365f;                         // -> wr_vc_fdone_85.
.GLOBAL wr_vc_f2_88.;
wr_vc_f2_88.:
      R0 = 0x3;
      COMP(R5, R0);
      IF NE JUMP 0xbf35e2;                   // -> wr_vc_f3_90.
      R4 = DM(7, I1);                   // filter type 3: the lane's state
      R8 = R14;
      R12 = R14;
      DM(I7, M7) = R0;
      DM(I7, M7) = R9;
      CJUMP 0xb80f2e (DB);              // stock's C
      DM(I7, M7) = R2;
      DM(I7, M7) = 0xbf35dc;                 // return address - 1: wr_vc_cret_91. - 1
.GLOBAL wr_vc_cret_91.;
wr_vc_cret_91.:
      R0 = DM(I7, M6);
      R0 = DM(I7, M6);
      JUMP 0xbf365f;                         // -> wr_vc_fdone_85.
.GLOBAL wr_vc_f3_90.;
wr_vc_f3_90.:
      R0 = 0x4;
      COMP(R5, R0);
      IF NE JUMP 0xbf35fa;                   // -> wr_vc_f4_92.
      R4 = DM(8, I1);                   // filter type 4: the lane's state
      R8 = R14;
      R12 = R14;
      DM(I7, M7) = R0;
      DM(I7, M7) = R9;
      CJUMP 0xb806f5 (DB);              // stock's C
      DM(I7, M7) = R2;
      DM(I7, M7) = 0xbf35f4;                 // return address - 1: wr_vc_cret_93. - 1
.GLOBAL wr_vc_cret_93.;
wr_vc_cret_93.:
      R0 = DM(I7, M6);
      R0 = DM(I7, M6);
      JUMP 0xbf365f;                         // -> wr_vc_fdone_85.
.GLOBAL wr_vc_f4_92.;
wr_vc_f4_92.:
      R0 = 0x5;
      COMP(R5, R0);
      IF NE JUMP 0xbf3647;                   // -> wr_vc_f5_94.
      R12 = DM(0x254aa0);               // the filters' scratch block
      R4 = DM(9, I1);                   // LEGACY: the lane's state
      R8 = R14;
      DM(I7, M7) = R0;
      DM(I7, M7) = R9;
      CJUMP 0xb81526 (DB);              // stock's C
      DM(I7, M7) = R2;
      DM(I7, M7) = 0xbf360e;                 // return address - 1: wr_vc_cret_95. - 1
.GLOBAL wr_vc_cret_95.;
wr_vc_cret_95.:
      R0 = DM(I7, M6);
      R0 = DM(I7, M6);
      R0 = DM(11, I1);
      I0 = R0;                          // the crossfade's words
      R0 = DM(0x254aa0);
      I2 = R0;
      I3 = R14;
      I4 = R14;
      R12 = DM(2, I0);
      R0 = DM(9, I0);
      R2 = DM(0, I0);
      R8 = DM(7, I0);
      F1 = F0 + F8;
      R4 = DM(I2, M6);
      F4 = F2 * F4, R3 = DM(I3, M6);
      F8 = F8 * F3;
      R10 = 0x1f;
      LCNTR = R10, DO wr_vc_hwend_96. UNTIL LCE;
      F8 = F4 + F8, R4 = DM(I3, M6);
      F2 = F12 + F2, DM(I4, M6) = R8;
      F8 = F1 * F4, R4 = DM(I2, M6);
      F4 = F2 * F4;
.GLOBAL wr_vc_hwend_96.;
wr_vc_hwend_96.:
      F1 = F0 + F1;
      F2 = F4 + F8;
      DM(I4, M6) = R2;
      JUMP 0xbf365f;                         // -> wr_vc_fdone_85.
.GLOBAL wr_vc_f5_94.;
wr_vc_f5_94.:
      R0 = 0x6;
      COMP(R5, R0);
      IF NE JUMP 0xbf365f;                   // -> wr_vc_f6_97.
      R4 = DM(10, I1);                  // filter type 6: the lane's state
      R8 = R14;
      R12 = R14;
      DM(I7, M7) = R0;
      DM(I7, M7) = R9;
      CJUMP 0xb806f5 (DB);              // stock's C
      DM(I7, M7) = R2;
      DM(I7, M7) = 0xbf3659;                 // return address - 1: wr_vc_cret_98. - 1
.GLOBAL wr_vc_cret_98.;
wr_vc_cret_98.:
      R0 = DM(I7, M6);
      R0 = DM(I7, M6);
      JUMP 0xbf365f;                         // -> wr_vc_fdone_85.
.GLOBAL wr_vc_f6_97.;
wr_vc_f6_97.:
.GLOBAL wr_vc_fdone_85.;
wr_vc_fdone_85.:
      I0 = 0x301b30;
      R7 = PASS R7;
      IF NE JUMP 0xbf3677;                   // -> wr_vc_last_99.
      R7 = 0x1;
      I1 = DM(-41, I0);
      R14 = DM(-39, I0);
      R5 = DM(-37, I0);
      R0 = DM(-44, I0);
      R0 = FEXT R0 BY 13:1;
      R0 = PASS R0;
      IF EQ JUMP 0xbf359a;                   // -> wr_vc_side_67.
.GLOBAL wr_vc_last_99.;
wr_vc_last_99.:
      I1 = DM(-42, I0);
      I2 = DM(-40, I0);
      I3 = DM(-39, I0);
      I4 = 0x301b70;
      R10 = 0x20;
      LCNTR = R10, DO wr_vc_hwend_100. UNTIL LCE;
      R4 = DM(I2, M6);
      R5 = DM(I3, M6);
      DM(I4, M6) = R4;
.GLOBAL wr_vc_hwend_100.;
wr_vc_hwend_100.:
      DM(I4, M6) = R5;
.GLOBAL wr_vc_filtered_65.;
wr_vc_filtered_65.:
      R0 = DM(-44, I0);
      R0 = FEXT R0 BY 16:1;
      R0 = PASS R0;
      IF EQ JUMP 0xbf3749;                   // -> wr_vc_skip_101.
      I2 = DM(1, I1);
      I4 = DM(12, I5);
      R4 = DM(0, I2);
      S4 = DM(0, I4);
      R7 = DM(1, I2);
      S7 = DM(1, I4);
      R8 = DM(2, I2);
      S8 = DM(2, I4);
      R9 = DM(5, I2);
      S9 = DM(5, I4);
      R6 = DM(12, I2);
      S6 = DM(12, I4);
      BIT SET MODE1 0x200000;
      NOP;
      F4 = MAX(F4, F7);
      R0 = 0x3f800000;
      R7 = 0x3d000000;
      R10 = 0x0;
      F4 = MIN(F4, F0);                 // the drive to reach
      F8 = MAX(F8, F10);
      F8 = MIN(F8, F0);                 // the mix to reach
      F1 = F4 - F9;
      F1 = F7 * F1;
      F3 = F8 - F6;
      F3 = F7 * F3;
      DM(-24, I0) = R1;                 // dg
      DM(-30, I0) = R3;                 // dm
      DM(-22, I0) = R0;                 // one
      BIT CLR MODE1 0x200000;
      NOP;
      DM(4, I2) = R9;
      DM(4, I4) = S9;
      DM(5, I2) = R4;
      DM(5, I4) = S4;
      DM(6, I2) = R1;
      DM(6, I4) = S1;
      DM(11, I2) = R6;
      DM(11, I4) = S6;
      DM(12, I2) = R8;
      DM(12, I4) = S8;
      DM(13, I2) = R3;
      DM(13, I4) = S3;
      I2 = 0x301b70;
      I3 = 0x301b70;
      M4 = 0x2;
      BIT SET MODE1 0x200000;
      NOP;
      R11 = 0x40000000;
      R4 = DM(I2, M4);
      R10 = 0x3d800000;
      DM(-28, I0) = R10;                // down
      R2 = 0x41800000;
      F4 = F4 * F2;
      DM(-18, I0) = R4;                 // x1
      F5 = F4 * F9;
      F5 = CLIP F5 BY F0;
      F10 = ABS F5;
      F10 = F11 - F10;
      F5 = F5 * F10;
      F10 = ABS F5;
      F10 = F11 - F10;
      F5 = F5 * F10;
      F13 = F9 + F1;
      LCNTR = 0x20, DO wr_vc_hwend_102. UNTIL LCE;
      F15 = ABS F5, R7 = DM(I2, M4);
      F0 = F2 * F7, F3 = F11 - F15, R10 = DM(-22, I0);
      F4 = F0 * F13, R14 = DM(-18, I0);
      F4 = CLIP F4 BY F10, DM(-18, I0) = R0;
      F15 = ABS F4, R8 = DM(-30, I0);
      F10 = F3 * F5, F3 = F11 - F15, R9 = DM(-24, I0);
      F4 = F3 * F4, F1 = F10 - F14, R0 = DM(-28, I0);
      F9 = F1 * F6, F13 = F9 + F13;
      F12 = ABS F4;
      F1 = F11 - F12;
      F5 = F1 * F4, F7 = F9 + F14;
      F12 = F7 * F0;
.GLOBAL wr_vc_hwend_102.;
wr_vc_hwend_102.:
      F6 = F6 + F8, DM(I3, M4) = R12;
      BIT CLR MODE1 0x200000;
      NOP;
.GLOBAL wr_vc_skip_101.;
wr_vc_skip_101.:
      R0 = DM(-44, I0);
      R0 = FEXT R0 BY 17:1;
      R0 = PASS R0;
      IF EQ JUMP 0xbf3897;                   // -> wr_vc_skip_103.
      I2 = DM(3, I1);
      I4 = DM(19, I5);
      R4 = DM(0, I2);
      R8 = DM(0, I4);
      R1 = R1 - R1;
      F0 = MAX(F4, F8);
      COMP(F0, F1);
      IF LE JUMP 0xbf3897;                   // -> wr_vc_off_105.
      F0 = MIN(F4, F8);
      COMP(F0, F1);
      IF LE JUMP 0xbf3825;                   // -> wr_vc_single_104.
      I2 = DM(3, I1);
      I3 = DM(3, I5);
      I4 = DM(19, I5);
      R0 = DM(0, I2);
      S0 = DM(0, I4);
      BIT SET MODE1 0x200000;
      NOP;
      R1 = 0x0;
      F0 = MAX(F0, F1);
      R1 = 0x3f800000;
      F0 = MIN(F0, F1);
      R1 = 0x42fe0000;
      F2 = F0 * F1;
      R2 = TRUNC F2;
      R4 = LSHIFT R2 BY 2;
      R7 = 0x26e9c8;
      R4 = R7 + R4;
      BIT CLR MODE1 0x200000;
      NOP;
      I4 = R4;
      I2 = S4;
      R4 = DM(0, I4);
      S4 = DM(0, I2);
      I2 = DM(3, I1);
      I3 = DM(3, I5);
      R5 = DM(1, I2);
      S5 = DM(1, I3);
      R6 = DM(2, I2);
      S6 = DM(2, I3);
      R9 = DM(3, I2);
      S9 = DM(3, I3);
      R10 = DM(4, I2);
      S10 = DM(4, I3);
      I2 = 0x301b70;
      I3 = 0x301b68;
      M4 = 0x2;
      BIT SET MODE1 0x200000;
      NOP;
      R15 = TRUNC F4;
      F3 = FLOAT R15;
      F2 = F4 - F3;
      R1 = 0x3f800000;
      F3 = F1 - F2;
      R13 = 0x1;
      R1 = R13 + R15;
      R14 = R1 + R13;                   // the two periods
      R0 = R1 - R9;
      R0 = MAX(R0, R13);
      R0 = R13 + R0;
      R9 = PASS R9;
      IF EQ R0 = PASS R13;              // it takes the block's first sample
      R7 = R14 - R10;
      R7 = MAX(R7, R13);
      R7 = R13 + R7;
      R10 = PASS R10;
      IF EQ R7 = PASS R13;              // it takes the block's first sample
      R8 = 0x0;
      R12 = 0x0;
      LCNTR = 0x20, DO wr_vc_hwend_107. UNTIL LCE;
      R0 = R0 - R13, R4 = DM(I2, M4);
      IF EQ R0 = PASS R1, R5 = R4;
      R7 = R7 - R13;
      IF EQ R7 = PASS R14, R6 = R4;
      F8 = F3 * F5, F9 = F8 + F12;
.GLOBAL wr_vc_hwend_107.;
wr_vc_hwend_107.:
      F12 = F2 * F6, DM(I3, M4) = R9;
      F9 = F8 + F12;
      DM(I3, M4) = R9;
      R4 = 0x0;
      R9 = R1 - R0;
      R9 = R9 + R13;
      COMP(R13, R0);
      IF EQ R9 = PASS R4;
      R10 = R14 - R7;
      R10 = R10 + R13;
      COMP(R13, R7);
      IF EQ R10 = PASS R4;
      BIT CLR MODE1 0x200000;
      NOP;
      I2 = DM(3, I1);
      I3 = DM(3, I5);
      DM(1, I2) = R5;
      DM(1, I3) = S5;
      DM(2, I2) = R6;
      DM(2, I3) = S6;
      DM(3, I2) = R9;
      DM(3, I3) = S9;
      DM(4, I2) = R10;
      DM(4, I3) = S10;
      JUMP 0xbf3897;                         // -> wr_vc_done_106.
.GLOBAL wr_vc_single_104.;
wr_vc_single_104.:
      I2 = DM(-40, I0);
      I3 = DM(-39, I0);
      I4 = 0x301b70;
      R10 = 0x20;
      LCNTR = R10, DO wr_vc_hwend_108. UNTIL LCE;
      R4 = DM(I4, M6);
      R5 = DM(I4, M6);
      DM(I2, M6) = R4;
.GLOBAL wr_vc_hwend_108.;
wr_vc_hwend_108.:
      DM(I3, M6) = R5;
      I4 = DM(3, I1);
      R4 = I4;
      R0 = DM(0, I4);
      R1 = R1 - R1;
      COMP(F0, F1);
      IF LE JUMP 0xbf3858;                   // -> wr_vc_off_109.
      R8 = DM(-40, I0);
      R12 = R8;
      R9 = 0x20;
      DM(I7, M7) = R0;
      DM(I7, M7) = R9;
      CJUMP 0xb8265b (DB);              // stock's C
      DM(I7, M7) = R2;
      DM(I7, M7) = 0xbf3855;                 // return address - 1: wr_vc_cret_110. - 1
.GLOBAL wr_vc_cret_110.;
wr_vc_cret_110.:
      R0 = DM(I7, M6);
      R0 = DM(I7, M6);
.GLOBAL wr_vc_off_109.;
wr_vc_off_109.:
      R0 = DM(-44, I0);
      R0 = FEXT R0 BY 13:1;
      R0 = PASS R0;
      IF NE JUMP 0xbf387c;                   // -> wr_vc_skip_111.
      I4 = DM(3, I5);
      R4 = I4;
      R0 = DM(0, I4);
      R1 = R1 - R1;
      COMP(F0, F1);
      IF LE JUMP 0xbf387c;                   // -> wr_vc_off_112.
      R8 = DM(-39, I0);
      R12 = R8;
      R9 = 0x20;
      DM(I7, M7) = R0;
      DM(I7, M7) = R9;
      CJUMP 0xb8265b (DB);              // stock's C
      DM(I7, M7) = R2;
      DM(I7, M7) = 0xbf3879;                 // return address - 1: wr_vc_cret_113. - 1
.GLOBAL wr_vc_cret_113.;
wr_vc_cret_113.:
      R0 = DM(I7, M6);
      R0 = DM(I7, M6);
.GLOBAL wr_vc_off_112.;
wr_vc_off_112.:
.GLOBAL wr_vc_skip_111.;
wr_vc_skip_111.:
      I2 = DM(-40, I0);
      I3 = DM(-39, I0);
      I4 = 0x301b70;
      R10 = 0x20;
      LCNTR = R10, DO wr_vc_hwend_114. UNTIL LCE;
      R4 = DM(I2, M6);
      R5 = DM(I3, M6);
      DM(I4, M6) = R4;
.GLOBAL wr_vc_hwend_114.;
wr_vc_hwend_114.:
      DM(I4, M6) = R5;
      JUMP 0xbf3897;                         // -> wr_vc_done_106.
.GLOBAL wr_vc_off_105.;
wr_vc_off_105.:
.GLOBAL wr_vc_done_106.;
wr_vc_done_106.:
.GLOBAL wr_vc_skip_103.;
wr_vc_skip_103.:
      R0 = DM(-44, I0);
      R0 = FEXT R0 BY 18:1;
      R0 = PASS R0;
      IF EQ JUMP 0xbf38f4;                   // -> wr_vc_skip_115.
      I2 = DM(4, I1);
      I3 = DM(4, I5);
      I4 = DM(13, I5);
      R2 = DM(2, I2);
      S2 = DM(2, I4);
      R3 = DM(3, I2);
      S3 = DM(3, I4);
      R0 = DM(4, I2);
      S0 = DM(4, I4);
      R5 = DM(5, I2);
      S5 = DM(5, I4);
      R4 = DM(6, I2);
      S4 = DM(6, I3);
      R7 = DM(7, I2);
      S7 = DM(7, I3);
      I2 = 0x301b70;
      I3 = 0x301b70;
      M4 = 0x2;
      BIT SET MODE1 0x200000;
      NOP;
      F11 = F4 * F5;
      LCNTR = 0x20, DO wr_vc_hwend_116. UNTIL LCE;
      F8 = F4 * F2, R6 = DM(I2, M4);
      F14 = F6 * F3;
      F10 = F0 * F7, F4 = F8 - F14;
      F9 = F4 * F5;
      F15 = F9 - F11;
      F7 = F15 + F10;
.GLOBAL wr_vc_hwend_116.;
wr_vc_hwend_116.:
      R11 = PASS R9, DM(I3, M4) = R7;
      BIT CLR MODE1 0x200000;
      NOP;
      I2 = DM(4, I1);
      I3 = DM(4, I5);
      DM(6, I2) = R4;
      DM(6, I3) = S4;
      DM(7, I2) = R7;
      DM(7, I3) = S7;
.GLOBAL wr_vc_skip_115.;
wr_vc_skip_115.:
      I2 = DM(-40, I0);
      I3 = DM(-39, I0);
      I4 = 0x301b70;
      R10 = 0x20;
      LCNTR = R10, DO wr_vc_hwend_117. UNTIL LCE;
      R4 = DM(I4, M6);
      R5 = DM(I4, M6);
      DM(I2, M6) = R4;
.GLOBAL wr_vc_hwend_117.;
wr_vc_hwend_117.:
      DM(I3, M6) = R5;
      R0 = DM(-43, I0);
      JUMP 0xbf27e6;                         // -> wr_vc_job_2.
.GLOBAL wr_vc_jobs_3.;
wr_vc_jobs_3.:
      R0 = DM(-36, I0);
      M0 = R0;
      R0 = DM(-35, I0);
      M1 = R0;
      R0 = DM(-34, I0);
      M2 = R0;
      R0 = DM(-33, I0);
      M3 = R0;
      R9 = 0x20;
      R11 = R11 - R11;
      R13 = 0x10;
      JUMP 0x1c99b2;                    // the chain, before its amp (R9 R11 R13 I9 as it left them)
.GLOBAL wr_vc_stock.;
wr_vc_stock.:
      I5 = DM(-24, I6);                 // the instructions the JUMP took the place of
      R10 = DM(-34, I6);                // the instructions the JUMP took the place of
      JUMP 0x1c944c;                    // stock's chain
.GLOBAL wr_vt.;
wr_vt.:
      R0 = DM(0x301c80);
      R0 = PASS R0;
      IF EQ JUMP 0xbf3a38;                   // -> wr_vt_out.
      R7 = R7 - R7;
      R9 = 0x20;
.GLOBAL wr_vt_voice.;
wr_vt_voice.:
      R0 = DM(0x301c80);
      R2 = -R7;
      R0 = LSHIFT R0 BY R2;
      R0 = FEXT R0 BY 0:1;
      R0 = PASS R0;
      IF EQ JUMP 0xbf3a2f;                   // -> wr_vt_next.
      R0 = 0x120;
      R0 = R7 * R0 (SSI);
      R2 = 0x200e7600;
      R0 = R0 + R2;
      I5 = R0;
      R0 = LSHIFT R7 BY 7;
      R14 = 0x200e8800;
      R14 = R14 + R0;                   // the right block
      R0 = I5;
      R4 = 0xe0;
      R4 = R0 + R4;
      R2 = DM(67, I5);
      R1 = DM(68, I5);
      R8 = R14;
      R12 = R14;
      DM(I7, M7) = R0;
      DM(I7, M7) = R9;
      DM(I7, M7) = R1;
      DM(I7, M7) = R2;
      CJUMP 0xb80345 (DB);              // stock's C
      DM(I7, M7) = R2;
      DM(I7, M7) = 0xbf3971;                 // return address - 1: wr_vc_cret_118. - 1
.GLOBAL wr_vc_cret_118.;
wr_vc_cret_118.:
      R0 = DM(I7, M6);
      R0 = DM(I7, M6);
      R0 = DM(I7, M6);
      R0 = DM(I7, M6);
      R0 = 0x1c;
      R0 = R7 * R0 (SSI);
      R2 = 0x254bf4;
      R0 = R0 + R2;
      I0 = R0;
      R12 = DM(2, I0);
      R0 = DM(0, I0);
      I4 = R14;
      I2 = R14;
      S12 = R12;
      F3 = F0 + F12;
      S0 = R3;
      M4 = 0x2;
      R10 = 0xf;
      BIT SET MODE1 0x200000;
      NOP;
      F8 = F0 + F12, R4 = DM(I4, M4);
      F5 = F0 * F4, F0 = F8 + F12;
      LCNTR = R10, DO wr_vc_hwend_119. UNTIL LCE;
      F8 = F0 + F12, R4 = DM(I4, M4);
.GLOBAL wr_vc_hwend_119.;
wr_vc_hwend_119.:
      F5 = F0 * F4, F0 = F8 + F12, DM(I2, M4) = R5;
      DM(I2, M4) = R5;
      BIT CLR MODE1 0x200000;
      NOP;
      R0 = DM(69, I5);
      R0 = PASS R0;
      IF EQ JUMP 0xbf39ed;                   // -> wr_vc_flat_120.
      R0 = 0x2c;
      R0 = R7 * R0 (SSI);
      R2 = 0x2547b4;
      R0 = R0 + R2;
      I0 = R0;
      R0 = DM(0, I0);
      R0 = PASS R0;
      IF EQ JUMP 0xbf39ed;                   // -> wr_vc_flat_120.
      R0 = 0x3f800000;
      R12 = 0xbd042108;
      I4 = R14;
      I2 = R14;
      S12 = R12;
      F3 = F0 + F12;
      S0 = R3;
      M4 = 0x2;
      R10 = 0xf;
      BIT SET MODE1 0x200000;
      NOP;
      F8 = F0 + F12, R4 = DM(I4, M4);
      F5 = F0 * F4, F0 = F8 + F12;
      LCNTR = R10, DO wr_vc_hwend_121. UNTIL LCE;
      F8 = F0 + F12, R4 = DM(I4, M4);
.GLOBAL wr_vc_hwend_121.;
wr_vc_hwend_121.:
      F5 = F0 * F4, F0 = F8 + F12, DM(I2, M4) = R5;
      DM(I2, M4) = R5;
      BIT CLR MODE1 0x200000;
      NOP;
.GLOBAL wr_vc_flat_120.;
wr_vc_flat_120.:
      R0 = 0x1c;
      R0 = R7 * R0 (SSI);
      R2 = 0x254f74;
      R0 = R0 + R2;
      I0 = R0;
      R0 = DM(-30, I6);
      I4 = R0;
      R2 = DM(3, I4);
      R0 = LSHIFT R7 BY 3;
      R2 = R2 + R0;
      I4 = R2;
      R2 = DM(1, I4);                   // the voice's right output
      I2 = R2;
      I4 = R14;
      R12 = DM(2, I0);
      R0 = DM(0, I0);
      S12 = R12;
      F3 = F0 + F12;
      S0 = R3;
      M4 = 0x2;
      R10 = 0xf;
      BIT SET MODE1 0x200000;
      NOP;
      F8 = F0 + F12, R4 = DM(I4, M4);
      F5 = F0 * F4, F0 = F8 + F12;
      LCNTR = R10, DO wr_vc_hwend_122. UNTIL LCE;
      F8 = F0 + F12, R4 = DM(I4, M4);
.GLOBAL wr_vc_hwend_122.;
wr_vc_hwend_122.:
      F5 = F0 * F4, F0 = F8 + F12, DM(I2, M4) = R5;
      DM(I2, M4) = R5;
      BIT CLR MODE1 0x200000;
      NOP;
.GLOBAL wr_vt_next.;
wr_vt_next.:
      R7 = R7 + 1;
      R0 = 0x10;
      COMP(R7, R0);
      IF LT JUMP 0xbf393a;                   // -> wr_vt_voice.
      I12 = DM(M7, I6);
.GLOBAL wr_vt_out.;
wr_vt_out.:
      M0 = DM(-57, I6);                 // the instructions the JUMP took the place of
      M1 = DM(-56, I6);                 // the instructions the JUMP took the place of
      JUMP 0x1c9b37;                    // the chain's end
.GLOBAL wr_vp.;
wr_vp.:
      R0 = 0x20;
      COMP(R9, R0);
      IF NE JUMP 0xbf3a9f;                   // -> wr_vp_stock.
      R5 = 0x254db4;
      R6 = 0x1c;
      I1 = I3;
      R7 = 0x10;
      M4 = 0x2;
.GLOBAL wr_vp_voice.;
wr_vp_voice.:
      R8 = DM(I1, M6);
      R0 = DM(I5, M6);
      I2 = R0;
      R0 = DM(I5, M6);
      I3 = R0;
      I0 = R5;
      R1 = DM(0, I0);                   // the left gain, its step
      R12 = DM(2, I0);
      R2 = DM(112, I0);                 // the right one's
      R13 = DM(114, I0);
      I0 = R8;                          // the voice's block
      S12 = R12;
      F3 = F1 + F12;
      S1 = R3;
      S13 = R13;
      F3 = F2 + F13;
      S2 = R3;
      R3 = 0xf;                         // (the loop's sums use R8 and R10)
      BIT SET MODE1 0x200000;
      NOP;
      R4 = DM(I0, M4);
      F8 = F1 + F12;
      F14 = F1 * F4, F1 = F8 + F12, R15 = DM(0, I0);
      F10 = F2 + F13, DM(I2, M4) = R14;
      F11 = F2 * F4, F2 = F10 + F13, R4 = DM(I0, M4);
      LCNTR = R3, DO wr_vc_hwend_123. UNTIL LCE;
      F8 = F1 + F12, DM(I3, M4) = R11;
      F14 = F1 * F4, F1 = F8 + F12, R15 = DM(0, I0);
      F10 = F2 + F13, DM(I2, M4) = R14;
.GLOBAL wr_vc_hwend_123.;
wr_vc_hwend_123.:
      F11 = F2 * F4, F2 = F10 + F13, R4 = DM(I0, M4);
      DM(I3, M4) = R11;
      BIT CLR MODE1 0x200000;
      NOP;
      R5 = R5 + R6;
      R7 = R7 - 1;
      IF NE JUMP 0xbf3a50;                   // -> wr_vp_voice.
      JUMP 0x1c9b33;                    // after stock's pan
.GLOBAL wr_vp_stock.;
wr_vp_stock.:
      R0 = I4;
      R2 = 0x354;
      R0 = R2 + R0;
      I4 = R0;                          // the instruction the JUMP took the place of
      JUMP 0x1c9ae7;                    // stock's pan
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
      NOP;
      NOP;
      NOP;
.wr_vc..end:
      .type wr_vc.,STT_FUNC;
