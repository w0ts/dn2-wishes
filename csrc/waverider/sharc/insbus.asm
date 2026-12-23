// insbus.asm -- the bus inserts FDN8 and XDLY per track (docs/design/effects/inserts.md). GENERATED
// by scripts/gen_inserts_asm.py from dnfw.inserts.bus; do not edit by hand.

.SECTION/PM seg_pmco;

.GLOBAL wr_inbus.;
wr_inbus.:
      DM(0x2e5744) = R0;
      DM(0x2e5748) = R1;
      DM(0x2e574c) = R2;
      DM(0x2e5750) = R3;
      DM(0x2e5754) = R4;
      DM(0x2e5758) = R5;
      DM(0x2e575c) = R6;
      DM(0x2e5760) = R7;
      DM(0x2e5764) = R8;
      DM(0x2e5768) = R9;
      DM(0x2e576c) = R10;
      DM(0x2e5770) = R11;
      DM(0x2e5774) = R12;
      DM(0x2e5778) = R13;
      DM(0x2e577c) = R14;
      DM(0x2e5780) = R15;
      DM(0x2e5784) = I0;
      DM(0x2e5788) = I1;
      DM(0x2e578c) = I2;
      DM(0x2e5790) = I3;
      DM(0x2e5794) = I4;
      DM(0x2e5798) = I12;
      DM(0x2e579c) = ASTAT;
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
      IF EQ JUMP 0xbde26b;                   // -> wr_ib_isz_1.
      R9 = R9 + R8;                     // no longer to come
.GLOBAL wr_ib_isz_1.;
wr_ib_isz_1.:
      DM(0x2ddff0) = R9;
      R9 = PASS R9;
      IF EQ JUMP 0xbde282;                   // -> wr_ib_irz_2.
      R8 = EMUCLK;
      R8 = R9 - R8;                     // the room before this pass's deadline ..
      R9 = DM(0x2de13c);
      R8 = R8 + R9;                     // .. from here, in the frame
      R9 = DM(0x2e174c);
      R8 = MIN(R8, R9);
      DM(0x2e174c) = R8;
.GLOBAL wr_ib_irz_2.;
wr_ib_irz_2.:
      R0 = DM(0x200bd4e0);
      R0 = R0 - 1;
      DM(0x200bd4e0) = R0;
      R0 = DM(0x2e380c);
      R0 = PASS R0;
      IF EQ JUMP 0xbde884;                   // -> wr_ib_else_3.
      R0 = 0x0;
      DM(0x2e54c0) = R0;
      R0 = 0x2e54d0;
      DM(0x2e54c4) = R0;
      R0 = 0x0;
      DM(0x2e54c8) = R0;
      R0 = 0x2e54d8;
      DM(0x2e54cc) = R0;
      R0 = 0x2e54e0;
      DM(0x2e54d0) = R0;
      R0 = 0x2e5560;
      DM(0x2e54d4) = R0;
      R0 = 0x2e55e0;
      DM(0x2e54d8) = R0;
      R0 = 0x2e5660;
      DM(0x2e54dc) = R0;
      R0 = 0x0;
      DM(0x2e5718) = R0;
      DM(0x2e571c) = R0;
      DM(0x2e5700) = R0;
      R0 = 0x10;
      DM(0x2e3888) = R0;
.GLOBAL wr_ib_trk_4.;
wr_ib_trk_4.:
      R0 = DM(0x2e5700);
      R1 = LSHIFT R0 BY -2;
      DM(0x2e5704) = R1;
      R0 = DM(0x2e5700);
      R1 = LSHIFT R0 BY 5;
      R12 = 0x2e3000;
      R2 = R12 + R1;
      DM(0x2e570c) = R2;
      I4 = R2;
      R3 = DM(0, I4);
      R12 = 0xf;
      R5 = R3 AND R12;
      DM(0x2e5710) = R5;
      R3 = LSHIFT R3 BY -4;
      DM(0x2e5714) = R3;
      R0 = 0x0;
      DM(0x2e5740) = R0;
      R5 = DM(0x2e5710);
      R6 = 0x7;
      R7 = 0x8;
      COMP(R5, R6);
      IF NE JUMP 0xbde337;                   // -> wr_ib_else_5.
      R3 = DM(0x2e5714);
      R12 = 0x8;
      COMP(R3, R12);
      IF GE JUMP 0xbde334;                   // -> wr_ib_else_6.
      R9 = 0x0;
      R0 = DM(0x200aa08c);
      R1 = 0x504800bd;
      COMP(R0, R1);
      IF EQ JUMP 0xbde31d;                   // -> wr_ib_else_7.
      R9 = 0x1;
.GLOBAL wr_ib_else_7.;
wr_ib_else_7.:
      R9 = PASS R9;
      IF EQ JUMP 0xbde334;                   // -> wr_ib_else_8.
      R0 = 0x1;
      DM(0x2e5740) = R0;
      R0 = DM(0x2e5714);
      R0 = LSHIFT R0 BY 4;
      R12 = 0x200bde00;
      R1 = R12 + R0;
      DM(0x2e5738) = R1;
.GLOBAL wr_ib_else_8.;
wr_ib_else_8.:
.GLOBAL wr_ib_else_6.;
wr_ib_else_6.:
      JUMP 0xbde373;                         // -> wr_ib_fi_9.
.GLOBAL wr_ib_else_5.;
wr_ib_else_5.:
      R5 = DM(0x2e5710);
      R7 = 0x8;
      COMP(R5, R7);
      IF NE JUMP 0xbde373;                   // -> wr_ib_else_10.
      R3 = DM(0x2e5714);
      R12 = 0x4;
      COMP(R3, R12);
      IF GE JUMP 0xbde373;                   // -> wr_ib_else_11.
      R9 = 0x0;
      R0 = DM(0x200a318c);
      R1 = 0x18c800bd;
      COMP(R0, R1);
      IF EQ JUMP 0xbde357;                   // -> wr_ib_else_12.
      R9 = 0x1;
.GLOBAL wr_ib_else_12.;
wr_ib_else_12.:
      R9 = PASS R9;
      IF EQ JUMP 0xbde373;                   // -> wr_ib_else_13.
      R1 = 0x4a9c;
      DM(0x2e5734) = R1;
      R0 = 0x2;
      DM(0x2e5740) = R0;
      R0 = DM(0x2e5714);
      R0 = LSHIFT R0 BY 4;
      R12 = 0x200bde80;
      R1 = R12 + R0;
      DM(0x2e5738) = R1;
.GLOBAL wr_ib_else_13.;
wr_ib_else_13.:
.GLOBAL wr_ib_else_11.;
wr_ib_else_11.:
.GLOBAL wr_ib_else_10.;
wr_ib_else_10.:
.GLOBAL wr_ib_fi_9.;
wr_ib_fi_9.:
      R0 = DM(0x2e5740);
      R0 = PASS R0;
      IF EQ JUMP 0xbde822;                   // -> wr_ib_else_14.
      R0 = DM(0x2e5738);
      I4 = R0;
      R3 = DM(2, I4);
      R0 = LSHIFT R0 BY -2;
      R12 = 0x1808dd30;
      R0 = R12 + R0;
      I4 = R0;
      R1 = DM(0x200bd4e0);
      R2 = DM(0, I4);
      DM(0, I4) = R1;
      R2 = R2 - 1;
      COMP(R2, R1);
      IF EQ JUMP 0xbde399;                   // -> wr_ib_else_15.
      R3 = 0x1;
.GLOBAL wr_ib_else_15.;
wr_ib_else_15.:
      R3 = PASS R3;
      IF EQ JUMP 0xbde3a1;                   // -> wr_ib_else_16.
      R0 = 0x0;
      DM(-12, I4) = R0;
.GLOBAL wr_ib_else_16.;
wr_ib_else_16.:
      R0 = DM(0x2e5740);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP 0xbde3f3;                   // -> wr_ib_else_17.
      R0 = DM(0x2e5714);
      R12 = 0x184;
      R0 = R0 * R12 (SSI);
      R12 = 0x2e4050;
      R0 = R12 + R0;
      DM(0x2e5720) = R0;
      R2 = DM(0x2e5720);
      I4 = R2;
      R0 = DM(2, I4);
      R1 = 0x4844;
      R0 = PASS R0;
      IF EQ JUMP 0xbde3c9;                   // -> wr_ib_else_18.
      R1 = 0x101d0;
.GLOBAL wr_ib_else_18.;
wr_ib_else_18.:
      DM(0x2e5734) = R1;
      R0 = DM(0x2e5714);
      R0 = LSHIFT R0 BY 2;
      R12 = 0x200bd480;
      R0 = R12 + R0;
      I4 = R0;
      R8 = DM(0x2e5700);
      R12 = 0x1;
      R1 = R8 + R12;
      R2 = DM(0x2e5710);
      R2 = LSHIFT R2 BY 8;
      R1 = R1 OR R2;
      R3 = DM(0, I4);
      COMP(R1, R3);
      IF EQ JUMP 0xbde3f3;                   // -> wr_ib_else_19.
      R1 = 0x101d0;
      DM(0x2e5734) = R1;
.GLOBAL wr_ib_else_19.;
wr_ib_else_19.:
.GLOBAL wr_ib_else_17.;
wr_ib_else_17.:
      R0 = DM(0x2e5704);
      R1 = LSHIFT R0 BY 8;
      R12 = 0x258f68;
      R1 = R12 + R1;
      DM(0x2e5724) = R1;
      R12 = 0x80;
      R1 = R12 + R1;
      DM(0x2e5728) = R1;
      R9 = 0x1;
      R10 = DM(0x2ddff0);
      R10 = PASS R10;
      IF EQ JUMP 0xbde423;                   // -> wr_ib_else_20.
      R8 = EMUCLK;
      R9 = DM(0x2de13c);
      R8 = R8 - R9;
      R9 = DM(0x2e5734);
      R8 = R8 + R9;
      R9 = 0x1;
      COMP(R8, R10);
      IF LE JUMP 0xbde423;                   // -> wr_ib_else_21.
      R9 = 0x0;
.GLOBAL wr_ib_else_21.;
wr_ib_else_21.:
.GLOBAL wr_ib_else_20.;
wr_ib_else_20.:
      R2 = DM(0x2e5738);
      I4 = R2;
      R3 = DM(2, I4);
      R9 = PASS R9;
      IF EQ JUMP 0xbde444;                   // -> wr_ib_else_22.
      R0 = 0x0;
      R3 = PASS R3;
      IF EQ JUMP 0xbde441;                   // -> wr_ib_else_23.
      R12 = 0x1;
      R3 = R3 - R12;
      DM(2, I4) = R3;
      R0 = 0x3;
      R3 = PASS R3;
      IF NE JUMP 0xbde441;                   // -> wr_ib_else_24.
      R0 = 0x1;
.GLOBAL wr_ib_else_24.;
wr_ib_else_24.:
.GLOBAL wr_ib_else_23.;
wr_ib_else_23.:
      JUMP 0xbde45e;                         // -> wr_ib_fi_25.
.GLOBAL wr_ib_else_22.;
wr_ib_else_22.:
      R0 = 0x3;
      R3 = PASS R3;
      IF NE JUMP 0xbde45a;                   // -> wr_ib_else_26.
      R0 = 0x2;
      R1 = DM(0x2de010);
      R1 = LSHIFT R1 BY -4;
      R1 = R10 + R1;
      COMP(R8, R1);
      IF GT JUMP 0xbde45a;                   // -> wr_ib_else_27.
      R0 = 0x4;
.GLOBAL wr_ib_else_27.;
wr_ib_else_27.:
.GLOBAL wr_ib_else_26.;
wr_ib_else_26.:
      R3 = 0x40;
      DM(2, I4) = R3;
.GLOBAL wr_ib_fi_25.;
wr_ib_fi_25.:
      DM(0x2e573c) = R0;
      R1 = 0x2;
      COMP(R0, R1);
      IF LT JUMP 0xbde4a8;                   // -> wr_ib_else_28.
      R1 = 0x3;
      COMP(R0, R1);
      IF NE JUMP 0xbde487;                   // -> wr_ib_else_29.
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
      JUMP 0xbde4a8;                         // -> wr_ib_fi_30.
.GLOBAL wr_ib_else_29.;
wr_ib_else_29.:
      R8 = DM(0x2de0f4);
      R9 = 0x1;
      R8 = R8 + R9;
      DM(0x2de0f4) = R8;
      R1 = DM(0x2e5710);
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
.GLOBAL wr_ib_fi_30.;
wr_ib_fi_30.:
.GLOBAL wr_ib_else_28.;
wr_ib_else_28.:
      R0 = DM(0x2e573c);
      R1 = 0x4;
      COMP(R0, R1);
      IF NE JUMP 0xbde4b3;                   // -> wr_ib_else_31.
      R0 = 0x0;
.GLOBAL wr_ib_else_31.;
wr_ib_else_31.:
      R1 = 0x2;
      COMP(R0, R1);
      IF GE JUMP 0xbde822;                   // -> wr_ib_else_32.
      R0 = DM(0x2e5740);
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP 0xbde631;                   // -> wr_ib_else_33.
      R0 = DM(0x2e5718);
      R0 = PASS R0;
      IF NE JUMP 0xbde506;                   // -> wr_ib_else_34.
      R0 = 0x2e6400;
      I0 = R0;
      R0 = 0x2e57a0;
      I1 = R0;
      R11 = 0xc;
      I12 = 0xbde4da;                        // return address - 1: wr_ib_ret_35. - 1
      JUMP 0xbde94c;                         // -> wr_ib_sub_copy8.
.GLOBAL wr_ib_ret_35.;
wr_ib_ret_35.:
      R0 = DM(I0, M6);
      DM(I1, M6) = F0;
      R0 = 0x2e672c;
      I0 = R0;
      R0 = 0x2e5924;
      I1 = R0;
      R11 = 0x8;
      I12 = 0xbde4ee;                        // return address - 1: wr_ib_ret_36. - 1
      JUMP 0xbde94c;                         // -> wr_ib_sub_copy8.
.GLOBAL wr_ib_ret_36.;
wr_ib_ret_36.:
      R0 = 0x2e6a2c;
      I0 = R0;
      R0 = 0x2e672c;
      I1 = R0;
      R11 = 0x8;
      I12 = 0xbde500;                        // return address - 1: wr_ib_ret_37. - 1
      JUMP 0xbde94c;                         // -> wr_ib_sub_copy8.
.GLOBAL wr_ib_ret_37.;
wr_ib_ret_37.:
      R0 = 0x1;
      DM(0x2e5718) = R0;
.GLOBAL wr_ib_else_34.;
wr_ib_else_34.:
      R0 = DM(0x2e5714);
      R12 = 0x184;
      R0 = R0 * R12 (SSI);
      R12 = 0x2e4050;
      R0 = R12 + R0;
      DM(0x2e5720) = R0;
      R0 = DM(0x2e5720);
      I0 = R0;
      R0 = 0x2e6400;
      I1 = R0;
      R11 = 0xc;
      I12 = 0xbde526;                        // return address - 1: wr_ib_ret_38. - 1
      JUMP 0xbde94c;                         // -> wr_ib_sub_copy8.
.GLOBAL wr_ib_ret_38.;
wr_ib_ret_38.:
      R0 = DM(I0, M6);
      DM(I1, M6) = F0;
      R0 = DM(0x2e5714);
      R0 = LSHIFT R0 BY 2;
      R12 = 0x200bd480;
      R0 = R12 + R0;
      I4 = R0;
      R8 = DM(0x2e5700);
      R12 = 0x1;
      R1 = R8 + R12;
      R2 = DM(0x2e5710);
      R2 = LSHIFT R2 BY 8;
      R1 = R1 OR R2;
      R3 = DM(0, I4);
      COMP(R1, R3);
      IF EQ JUMP 0xbde597;                   // -> wr_ib_else_39.
      DM(0, I4) = R1;
      R0 = 0x2e6400;
      I0 = R0;
      R0 = 0x0;
      R11 = 0x61;
.GLOBAL wr_ib_loop_40.;
wr_ib_loop_40.:
      DM(I0, M6) = F0;
      R11 = R11 - 1;
      IF NE JUMP 0xbde555;                   // -> wr_ib_loop_40.
      R0 = DM(0x2e5714);
      R0 = LSHIFT R0 BY 19;
      R12 = -0x7d800000;
      R0 = R12 + R0;
      DM(0x2e6400) = R0;
      R0 = 0x0;
      DM(0x2e6440) = R0;
      R0 = -0x61c88647;
      DM(0x2e6444) = R0;
      R0 = 0x3c6ef372;
      DM(0x2e6448) = R0;
      R0 = -0x255992d5;
      DM(0x2e644c) = R0;
      R0 = 0x78dde6e4;
      DM(0x2e6450) = R0;
      R0 = 0x1715609d;
      DM(0x2e6454) = R0;
      R0 = -0x4ab325aa;
      DM(0x2e6458) = R0;
      R0 = 0x5384540f;
      DM(0x2e645c) = R0;
.GLOBAL wr_ib_else_39.;
wr_ib_else_39.:
      R2 = DM(0x2e570c);
      I4 = R2;
      R8 = DM(2, I4);
      F8 = FLOAT R8;
      R9 = 0x3c010204;                  // 0.007874015718698502
      F8 = F8 * F9;
      DM(0x2e56e0) = R8;
      R8 = DM(3, I4);
      F8 = FLOAT R8;
      R9 = 0x3c010204;                  // 0.007874015718698502
      F8 = F8 * F9;
      DM(0x2e56e4) = R8;
      R8 = DM(4, I4);
      F8 = FLOAT R8;
      R9 = 0x3c010204;                  // 0.007874015718698502
      F8 = F8 * F9;
      DM(0x2e56e8) = R8;
      R8 = DM(5, I4);
      F8 = FLOAT R8;
      R9 = 0x3c010204;                  // 0.007874015718698502
      F8 = F8 * F9;
      DM(0x2e56ec) = R8;
      R8 = DM(6, I4);
      F8 = FLOAT R8;
      R9 = 0x3c010204;                  // 0.007874015718698502
      F8 = F8 * F9;
      DM(0x2e56f0) = R8;
      R8 = DM(7, I4);
      F8 = FLOAT R8;
      R9 = 0x3c010204;                  // 0.007874015718698502
      F8 = F8 * F9;
      DM(0x2e56f4) = R8;
      R8 = DM(1, I4);
      F8 = FLOAT R8;
      R9 = 0x3c010204;                  // 0.007874015718698502
      F8 = F8 * F9;
      DM(0x2e572c) = R8;
      R0 = 0x2e56e0;
      DM(0x2e6594) = R0;
      R0 = 0x2e54c0;
      DM(0x2e6590) = R0;
      R0 = 0x1;
      DM(0x2e6584) = R0;
      R0 = DM(0x2e5724);
      DM(0x2e54d0) = R0;
      R0 = DM(0x2e5728);
      DM(0x2e54d4) = R0;
      R12 = 0xbde60d;                        // return address - 1: wr_ib_eret_41. - 1
      I12 = R12;
      JUMP 0xbd5000;                    // the engine, MODE 1 (it returns with JUMP (M14, I12))
.GLOBAL wr_ib_eret_41.;
wr_ib_eret_41.:
      R0 = 0x2e54e0;
      DM(0x2e54d0) = R0;
      R0 = 0x2e5560;
      DM(0x2e54d4) = R0;
      R0 = 0x2e6400;
      I0 = R0;
      R0 = DM(0x2e5720);
      I1 = R0;
      R11 = 0xc;
      I12 = 0xbde62b;                        // return address - 1: wr_ib_ret_42. - 1
      JUMP 0xbde94c;                         // -> wr_ib_sub_copy8.
.GLOBAL wr_ib_ret_42.;
wr_ib_ret_42.:
      R0 = DM(I0, M6);
      DM(I1, M6) = F0;
      JUMP 0xbde76c;                         // -> wr_ib_fi_43.
.GLOBAL wr_ib_else_33.;
wr_ib_else_33.:
      R0 = DM(0x2e571c);
      R0 = PASS R0;
      IF NE JUMP 0xbde655;                   // -> wr_ib_else_44.
      R0 = 0x2e6e00;
      I0 = R0;
      R0 = 0x2e5a24;
      I1 = R0;
      R11 = 0x4;
      I12 = 0xbde649;                        // return address - 1: wr_ib_ret_45. - 1
      JUMP 0xbde94c;                         // -> wr_ib_sub_copy8.
.GLOBAL wr_ib_ret_45.;
wr_ib_ret_45.:
      R0 = DM(I0, M6);
      DM(I1, M6) = F0;
      R0 = DM(I0, M6);
      DM(I1, M6) = F0;
      R0 = DM(I0, M6);
      DM(I1, M6) = F0;
      R0 = 0x1;
      DM(0x2e571c) = R0;
.GLOBAL wr_ib_else_44.;
wr_ib_else_44.:
      R0 = DM(0x2e5714);
      R12 = 0x8c;
      R0 = R0 * R12 (SSI);
      R12 = 0x2e1750;
      R0 = R12 + R0;
      DM(0x2e5720) = R0;
      R0 = DM(0x2e5720);
      I0 = R0;
      R0 = 0x2e6e00;
      I1 = R0;
      R11 = 0x4;
      I12 = 0xbde675;                        // return address - 1: wr_ib_ret_46. - 1
      JUMP 0xbde94c;                         // -> wr_ib_sub_copy8.
.GLOBAL wr_ib_ret_46.;
wr_ib_ret_46.:
      R0 = DM(I0, M6);
      DM(I1, M6) = F0;
      R0 = DM(I0, M6);
      DM(I1, M6) = F0;
      R0 = DM(I0, M6);
      DM(I1, M6) = F0;
      R0 = DM(0x2e5714);
      R0 = LSHIFT R0 BY 2;
      R12 = 0x200bd4a0;
      R0 = R12 + R0;
      I4 = R0;
      R8 = DM(0x2e5700);
      R12 = 0x1;
      R1 = R8 + R12;
      R2 = DM(0x2e5710);
      R2 = LSHIFT R2 BY 8;
      R1 = R1 OR R2;
      R3 = DM(0, I4);
      COMP(R1, R3);
      IF EQ JUMP 0xbde6c3;                   // -> wr_ib_else_47.
      DM(0, I4) = R1;
      R0 = 0x2e6e00;
      I0 = R0;
      R0 = 0x0;
      R11 = 0x23;
.GLOBAL wr_ib_loop_48.;
wr_ib_loop_48.:
      DM(I0, M6) = F0;
      R11 = R11 - 1;
      IF NE JUMP 0xbde6a8;                   // -> wr_ib_loop_48.
      R0 = DM(0x2e5714);
      R0 = LSHIFT R0 BY 22;
      R12 = -0x7d000000;
      R0 = R12 + R0;
      DM(0x2e6e00) = R0;
      R12 = 0x200000;
      R0 = R12 + R0;
      DM(0x2e6e04) = R0;
.GLOBAL wr_ib_else_47.;
wr_ib_else_47.:
      R2 = DM(0x2e570c);
      I4 = R2;
      R8 = DM(2, I4);
      F8 = FLOAT R8;
      R9 = 0x3c010204;                  // 0.007874015718698502
      F8 = F8 * F9;
      DM(0x2e56e0) = R8;
      R8 = 0x0;                         // 0.0
      DM(0x2e56e4) = R8;
      R8 = DM(3, I4);
      F8 = FLOAT R8;
      R9 = 0x3c000000;                  // 0.0078125
      F8 = F8 * F9;
      DM(0x2e56e8) = R8;
      R8 = DM(4, I4);
      F8 = FLOAT R8;
      R9 = 0x3c000000;                  // 0.0078125
      F8 = F8 * F9;
      DM(0x2e56ec) = R8;
      R8 = DM(5, I4);
      F8 = FLOAT R8;
      R9 = 0x3c010204;                  // 0.007874015718698502
      F8 = F8 * F9;
      DM(0x2e56f0) = R8;
      R8 = DM(6, I4);
      F8 = FLOAT R8;
      R9 = 0x3c010204;                  // 0.007874015718698502
      F8 = F8 * F9;
      DM(0x2e56f4) = R8;
      R8 = DM(1, I4);
      F8 = FLOAT R8;
      R9 = 0x3c010204;                  // 0.007874015718698502
      F8 = F8 * F9;
      DM(0x2e572c) = R8;
      R0 = 0x2e56e0;
      DM(0x2e6e1c) = R0;
      R0 = 0x2e54c0;
      DM(0x2e6e20) = R0;
      R0 = 0x1;
      DM(0x2e6e08) = R0;
      R0 = DM(0x2e5724);
      I0 = R0;
      R0 = 0x2e54e0;
      I1 = R0;
      R2 = 0x3d90fdbc;                  // 0.07079645991325378
      R11 = 0x20;
.GLOBAL wr_ib_loop_49.;
wr_ib_loop_49.:
      R0 = DM(I0, M6);
      F0 = F0 * F2;
      DM(I1, M6) = F0;
      R11 = R11 - 1;
      IF NE JUMP 0xbde72f;                   // -> wr_ib_loop_49.
      R0 = DM(0x2e5728);
      I0 = R0;
      R0 = 0x2e5560;
      I1 = R0;
      R2 = 0x3d90fdbc;                  // 0.07079645991325378
      R11 = 0x20;
.GLOBAL wr_ib_loop_50.;
wr_ib_loop_50.:
      R0 = DM(I0, M6);
      F0 = F0 * F2;
      DM(I1, M6) = F0;
      R11 = R11 - 1;
      IF NE JUMP 0xbde745;                   // -> wr_ib_loop_50.
      R12 = 0xbde753;                        // return address - 1: wr_ib_eret_51. - 1
      I12 = R12;
      JUMP 0xbd1880;                    // the engine, MODE 1 (it returns with JUMP (M14, I12))
.GLOBAL wr_ib_eret_51.;
wr_ib_eret_51.:
      R0 = 0x2e6e00;
      I0 = R0;
      R0 = DM(0x2e5720);
      I1 = R0;
      R11 = 0x4;
      I12 = 0xbde765;                        // return address - 1: wr_ib_ret_52. - 1
      JUMP 0xbde94c;                         // -> wr_ib_sub_copy8.
.GLOBAL wr_ib_ret_52.;
wr_ib_ret_52.:
      R0 = DM(I0, M6);
      DM(I1, M6) = F0;
      R0 = DM(I0, M6);
      DM(I1, M6) = F0;
      R0 = DM(I0, M6);
      DM(I1, M6) = F0;
.GLOBAL wr_ib_fi_43.;
wr_ib_fi_43.:
      R8 = 0x3f800000;                  // 1.0
      R7 = 0x0;                         // 0.0
      R13 = DM(0x2e573c);
      R12 = 0x1;
      COMP(R13, R12);
      IF NE JUMP 0xbde780;                   // -> wr_ib_else_53.
      R8 = 0x3d000000;                  // 0.03125
      R7 = 0x3d000000;                  // 0.03125
.GLOBAL wr_ib_else_53.;
wr_ib_else_53.:
      R12 = 0x4;
      COMP(R13, R12);
      IF NE JUMP 0xbde78c;                   // -> wr_ib_else_54.
      R8 = 0x3f780000;                  // 0.96875
      R7 = -0x43000000;                 // -0.03125
.GLOBAL wr_ib_else_54.;
wr_ib_else_54.:
      F7 = PASS F7;
      IF NE JUMP 0xbde7da;                   // -> wr_ib_else_55.
      R0 = DM(0x2e5724);
      I0 = R0;
      I1 = R0;
      R0 = 0x2e55e0;
      I2 = R0;
      R4 = 0x41620000;                  // 14.125
      R5 = DM(0x2e572c);
      F6 = PASS F8;
      F3 = F5 * F6;
      R11 = 0x20;
.GLOBAL wr_ib_loop_56.;
wr_ib_loop_56.:
      R0 = DM(I0, M6);
      R1 = DM(I2, M6);
      F1 = F1 * F4;
      F1 = F1 - F0;
      F1 = F1 * F3;
      F0 = F0 + F1;
      DM(I1, M6) = F0;
      R11 = R11 - 1;
      IF NE JUMP 0xbde7a9;                   // -> wr_ib_loop_56.
      R0 = DM(0x2e5728);
      I0 = R0;
      I1 = R0;
      R0 = 0x2e5660;
      I2 = R0;
      R4 = 0x41620000;                  // 14.125
      R5 = DM(0x2e572c);
      F6 = PASS F8;
      F3 = F5 * F6;
      R11 = 0x20;
.GLOBAL wr_ib_loop_57.;
wr_ib_loop_57.:
      R0 = DM(I0, M6);
      R1 = DM(I2, M6);
      F1 = F1 * F4;
      F1 = F1 - F0;
      F1 = F1 * F3;
      F0 = F0 + F1;
      DM(I1, M6) = F0;
      R11 = R11 - 1;
      IF NE JUMP 0xbde7cc;                   // -> wr_ib_loop_57.
      JUMP 0xbde822;                         // -> wr_ib_fi_58.
.GLOBAL wr_ib_else_55.;
wr_ib_else_55.:
      R0 = DM(0x2e5724);
      I0 = R0;
      I1 = R0;
      R0 = 0x2e55e0;
      I2 = R0;
      R4 = 0x41620000;                  // 14.125
      R5 = DM(0x2e572c);
      F6 = PASS F8;
      R11 = 0x20;
.GLOBAL wr_ib_loop_59.;
wr_ib_loop_59.:
      R0 = DM(I0, M6);
      R1 = DM(I2, M6);
      F1 = F1 * F4;
      F1 = F1 - F0;
      F3 = F5 * F6;
      F6 = F6 + F7;
      F1 = F1 * F3;
      F0 = F0 + F1;
      DM(I1, M6) = F0;
      R11 = R11 - 1;
      IF NE JUMP 0xbde7f0;                   // -> wr_ib_loop_59.
      R0 = DM(0x2e5728);
      I0 = R0;
      I1 = R0;
      R0 = 0x2e5660;
      I2 = R0;
      R4 = 0x41620000;                  // 14.125
      R5 = DM(0x2e572c);
      F6 = PASS F8;
      R11 = 0x20;
.GLOBAL wr_ib_loop_60.;
wr_ib_loop_60.:
      R0 = DM(I0, M6);
      R1 = DM(I2, M6);
      F1 = F1 * F4;
      F1 = F1 - F0;
      F3 = F5 * F6;
      F6 = F6 + F7;
      F1 = F1 * F3;
      F0 = F0 + F1;
      DM(I1, M6) = F0;
      R11 = R11 - 1;
      IF NE JUMP 0xbde814;                   // -> wr_ib_loop_60.
.GLOBAL wr_ib_fi_58.;
wr_ib_fi_58.:
.GLOBAL wr_ib_else_32.;
wr_ib_else_32.:
.GLOBAL wr_ib_else_14.;
wr_ib_else_14.:
      R0 = DM(0x2e5700);
      R12 = 0x4;
      R0 = R12 + R0;
      DM(0x2e5700) = R0;
      R0 = DM(0x2e3888);
      R12 = 0x1;
      R0 = R0 - R12;
      DM(0x2e3888) = R0;
      IF NE JUMP 0xbde2ce;                   // -> wr_ib_trk_4.
      R0 = DM(0x2e5718);
      R0 = PASS R0;
      IF EQ JUMP 0xbde865;                   // -> wr_ib_else_61.
      R0 = 0x2e57a0;
      I0 = R0;
      R0 = 0x2e6400;
      I1 = R0;
      R11 = 0xc;
      I12 = 0xbde850;                        // return address - 1: wr_ib_ret_62. - 1
      JUMP 0xbde94c;                         // -> wr_ib_sub_copy8.
.GLOBAL wr_ib_ret_62.;
wr_ib_ret_62.:
      R0 = DM(I0, M6);
      DM(I1, M6) = F0;
      R0 = 0x2e5924;
      I0 = R0;
      R0 = 0x2e672c;
      I1 = R0;
      R11 = 0x8;
      I12 = 0xbde864;                        // return address - 1: wr_ib_ret_63. - 1
      JUMP 0xbde94c;                         // -> wr_ib_sub_copy8.
.GLOBAL wr_ib_ret_63.;
wr_ib_ret_63.:
.GLOBAL wr_ib_else_61.;
wr_ib_else_61.:
      R0 = DM(0x2e571c);
      R0 = PASS R0;
      IF EQ JUMP 0xbde884;                   // -> wr_ib_else_64.
      R0 = 0x2e5a24;
      I0 = R0;
      R0 = 0x2e6e00;
      I1 = R0;
      R11 = 0x4;
      I12 = 0xbde87d;                        // return address - 1: wr_ib_ret_65. - 1
      JUMP 0xbde94c;                         // -> wr_ib_sub_copy8.
.GLOBAL wr_ib_ret_65.;
wr_ib_ret_65.:
      R0 = DM(I0, M6);
      DM(I1, M6) = F0;
      R0 = DM(I0, M6);
      DM(I1, M6) = F0;
      R0 = DM(I0, M6);
      DM(I1, M6) = F0;
.GLOBAL wr_ib_else_64.;
wr_ib_else_64.:
.GLOBAL wr_ib_else_3.;
wr_ib_else_3.:
      R0 = DM(-0x7bfff0fc);
      R12 = 0xc;
      COMP(R0, R12);
      IF NE JUMP 0xbde8aa;                   // -> wr_ib_else_66.
      R1 = DM(-0x7bfff0f8);
      R12 = -0x10000;
      R2 = R1 AND R12;
      R12 = -0x3f100000;
      R2 = R2 XOR R12;
      R3 = DM(-0x7bfff0ec);
      R3 = R3 XOR R1;
      R3 = R3 + 1;
      R2 = R2 OR R3;
      R2 = PASS R2;
      IF NE JUMP 0xbde8aa;                   // -> wr_ib_else_67.
      R12 = 0xffff;
      R1 = R1 AND R12;
      DM(0x200bd4e4) = R1;
.GLOBAL wr_ib_else_67.;
wr_ib_else_67.:
.GLOBAL wr_ib_else_66.;
wr_ib_else_66.:
      R0 = DM(0x200bd4e4);
      R1 = DM(0x257aa8);
      R0 = R0 AND R1;
      R0 = PASS R0;
      IF EQ JUMP 0xbde8f1;                   // -> wr_ib_else_68.
      R1 = 0x258f68;
      R4 = 0x0;
      R13 = 0x1;
      R14 = 0x100;
      R5 = 0x0;
      R11 = 0x10;
.GLOBAL wr_ib_loop_69.;
wr_ib_loop_69.:
      R2 = R0 AND R13;
      R2 = PASS R2;
      IF EQ JUMP 0xbde8e8;                   // -> wr_ib_else_70.
      R4 = PASS R4;
      IF NE JUMP 0xbde8d0;                   // -> wr_ib_else_71.
      R4 = PASS R1;
      JUMP 0xbde8e8;                         // -> wr_ib_fi_72.
.GLOBAL wr_ib_else_71.;
wr_ib_else_71.:
      I0 = R4;
      I2 = R4;
      I1 = R1;
      R10 = 0x20;
.GLOBAL wr_ib_loop_73.;
wr_ib_loop_73.:
      R6 = DM(I0, M6);
      R7 = DM(0, I1);
      F6 = F6 + F7;
      DM(I2, M6) = F6;
      DM(I1, M6) = F5;
      R6 = DM(I0, M6);
      R7 = DM(0, I1);
      F6 = F6 + F7;
      DM(I2, M6) = F6;
      DM(I1, M6) = F5;
      R10 = R10 - 1;
      IF NE JUMP 0xbde8d8;                   // -> wr_ib_loop_73.
.GLOBAL wr_ib_fi_72.;
wr_ib_fi_72.:
.GLOBAL wr_ib_else_70.;
wr_ib_else_70.:
      R0 = LSHIFT R0 BY -1;
      R1 = R14 + R1;
      R11 = R11 - 1;
      IF NE JUMP 0xbde8c2;                   // -> wr_ib_loop_69.
.GLOBAL wr_ib_else_68.;
wr_ib_else_68.:
      R8 = EMUCLK;
      DM(0x2ddff4) = R8;
      R9 = DM(0x2de0f0);
      R8 = R8 - R9;                     // this pass's time
      R9 = DM(0x2de0ec);
      R8 = R8 + R9;
      DM(0x2de0ec) = R8;
      ASTAT = DM(0x2e579c);
      I0 = DM(0x2e5784);
      I1 = DM(0x2e5788);
      I2 = DM(0x2e578c);
      I3 = DM(0x2e5790);
      I4 = DM(0x2e5794);
      I12 = DM(0x2e5798);
      R0 = DM(0x2e5744);
      R1 = DM(0x2e5748);
      R2 = DM(0x2e574c);
      R3 = DM(0x2e5750);
      R4 = DM(0x2e5754);
      R5 = DM(0x2e5758);
      R6 = DM(0x2e575c);
      R7 = DM(0x2e5760);
      R8 = DM(0x2e5764);
      R9 = DM(0x2e5768);
      R10 = DM(0x2e576c);
      R11 = DM(0x2e5770);
      R12 = DM(0x2e5774);
      R13 = DM(0x2e5778);
      R14 = DM(0x2e577c);
      R15 = DM(0x2e5780);
      R2 = DM(0x257980);                // the routing's instruction the JUMP took the place of
      JUMP 0x1c1ff2;                    // back into the routing: it sums the tracks' blocks into the main bus next
.GLOBAL wr_ib_sub_copy8.;
wr_ib_sub_copy8.:
.GLOBAL wr_ib_loop_74.;
wr_ib_loop_74.:
      R0 = DM(I0, M6);
      DM(I1, M6) = F0;
      R0 = DM(I0, M6);
      DM(I1, M6) = F0;
      R0 = DM(I0, M6);
      DM(I1, M6) = F0;
      R0 = DM(I0, M6);
      DM(I1, M6) = F0;
      R0 = DM(I0, M6);
      DM(I1, M6) = F0;
      R0 = DM(I0, M6);
      DM(I1, M6) = F0;
      R0 = DM(I0, M6);
      DM(I1, M6) = F0;
      R0 = DM(I0, M6);
      DM(I1, M6) = F0;
      R11 = R11 - 1;
      IF NE JUMP 0xbde94c;                   // -> wr_ib_loop_74.
      JUMP (M14, I12);
.wr_inbus..end:
      .type wr_inbus.,STT_FUNC;
