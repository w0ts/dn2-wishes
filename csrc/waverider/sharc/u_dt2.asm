// u_dt2.asm -- the sample engines, the dt2 lamp's unit (dnfw.sampler.dt2lamp). GENERATED with smp.asm by
// scripts/gen_smp_asm.py; do not edit by hand.

.SECTION/PM seg_pmco;

      // ---- the sample engines (the dt2 lamp's unit) ----
.GLOBAL wr_sm_u_dt2_voice.;
wr_sm_u_dt2_voice.:
      R9 = DM(0x2df700);
      R12 = LSHIFT R9 BY 7;
      R11 = 0x2def00;
      R12 = R11 + R12;
      I2 = R12;                         // this slot's state
      R12 = LSHIFT R9 BY 2;
      R11 = 0x200a7100;
      R12 = R11 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      R12 = 0x800;
      COMP(R0, R12);
      IF LT JUMP 0x83c825;                   // -> wr_sm_else_190.
      R0 = 0x0;
      DM(0, I2) = R0;                   // on
      DM(27, I2) = R0;                  // walive
.GLOBAL wr_sm_else_190.;
wr_sm_else_190.:
      R0 = DM(0x200a6e90);
      R0 = LSHIFT R0 BY -16;
      R1 = 0x1;
      R9 = DM(0x2df700);
      R1 = LSHIFT R1 BY R9;
      R0 = R0 AND R1;
      DM(0x2df70c) = R0;
      R9 = DM(0x2df700);
      R12 = LSHIFT R9 BY 4;
      R11 = 0x2e0100;
      R12 = R11 + R12;
      I5 = R12;                         // this slot's latch words
      R12 = LSHIFT R9 BY 7;
      R13 = LSHIFT R9 BY 4;
      R12 = R12 + R13;
      R13 = LSHIFT R9 BY 1;
      R10 = R12 + R13;
      R12 = 0x25c58c;
      R0 = R12 + R10;
      R12 = 0x2;
      R1 = R0 AND R12;
      R12 = -0x4;
      R0 = R0 AND R12;
      I1 = R0;
      R6 = DM(0, I1);
      R1 = PASS R1;
      IF EQ JUMP 0x83c866;                   // -> wr_sm_else_191.
      R6 = LSHIFT R6 BY -16;
.GLOBAL wr_sm_else_191.;
wr_sm_else_191.:
      R12 = 0xffff;
      R6 = R6 AND R12;
      R6 = LSHIFT R6 BY -8;
      R12 = 0x0;
      R6 = R12 + R6;
      R6 = MAX(R6, R12);
      R12 = 0x7f;
      R6 = MIN(R6, R12);
      R12 = 0x25c594;
      R0 = R12 + R10;
      R12 = 0x2;
      R1 = R0 AND R12;
      R12 = -0x4;
      R0 = R0 AND R12;
      I1 = R0;
      R8 = DM(0, I1);
      R1 = PASS R1;
      IF EQ JUMP 0x83c88e;                   // -> wr_sm_else_192.
      R8 = LSHIFT R8 BY -16;
.GLOBAL wr_sm_else_192.;
wr_sm_else_192.:
      R12 = 0xffff;
      R8 = R8 AND R12;
      R12 = 0xff;
      R7 = R8 AND R12;
      R12 = 0xa5;
      COMP(R7, R12);
      IF NE JUMP 0x83c8a6;                   // -> wr_sm_else_193.
      R8 = LSHIFT R8 BY -8;
      R12 = 0x78;
      R8 = MIN(R8, R12);
      JUMP 0x83c8a8;                         // -> wr_sm_fi_194.
.GLOBAL wr_sm_else_193.;
wr_sm_else_193.:
      R8 = 0x18;
.GLOBAL wr_sm_fi_194.;
wr_sm_fi_194.:
      DM(3, I5) = R8;
      R7 = LSHIFT R8 BY 8;
      R6 = R6 OR R7;
      R9 = DM(0x2df700);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x254b14;
      R12 = R11 + R12;
      I1 = R12;
      R7 = DM(0, I1);
      R0 = DM(0x2df70c);
      R0 = PASS R0;
      IF EQ JUMP 0x83c8cf;                   // -> wr_sm_else_195.
      DM(0, I5) = R6;
      DM(1, I5) = R7;
      R8 = 0x0;
      DM(2, I5) = R8;
      JUMP 0x83c90d;                         // -> wr_sm_fi_196.
.GLOBAL wr_sm_else_195.;
wr_sm_else_195.:
      R8 = DM(2, I5);
      R12 = 0x18;
      COMP(R8, R12);
      IF GE JUMP 0x83c90d;                   // -> wr_sm_else_197.
      R8 = R8 + 1;
      DM(2, I5) = R8;
      R0 = DM(0x2df714);
      R1 = 0x0;
      R12 = 0xd;
      COMP(R0, R12);
      IF NE JUMP 0x83c8e7;                   // -> wr_sm_else_198.
      R1 = 0x1;
.GLOBAL wr_sm_else_198.;
wr_sm_else_198.:
      R12 = 0xc;
      COMP(R0, R12);
      IF NE JUMP 0x83c8ef;                   // -> wr_sm_else_199.
      R1 = 0x1;
.GLOBAL wr_sm_else_199.;
wr_sm_else_199.:
      R1 = PASS R1;
      IF EQ JUMP 0x83c90d;                   // -> wr_sm_else_200.
      R0 = DM(0, I2);                   // on
      R0 = PASS R0;
      IF EQ JUMP 0x83c90d;                   // -> wr_sm_else_201.
      R0 = DM(0, I5);
      R1 = DM(1, I5);
      R0 = R0 - R6;
      R1 = R1 - R7;
      R0 = R0 OR R1;
      R0 = PASS R0;
      IF EQ JUMP 0x83c90d;                   // -> wr_sm_else_202.
      R0 = 0x1;
      DM(0x2df70c) = R0;
      DM(0, I5) = R6;
      DM(1, I5) = R7;
.GLOBAL wr_sm_else_202.;
wr_sm_else_202.:
.GLOBAL wr_sm_else_201.;
wr_sm_else_201.:
.GLOBAL wr_sm_else_200.;
wr_sm_else_200.:
.GLOBAL wr_sm_else_197.;
wr_sm_else_197.:
.GLOBAL wr_sm_fi_196.;
wr_sm_fi_196.:
      R9 = DM(0x2df700);
      R12 = LSHIFT R9 BY 7;
      R13 = LSHIFT R9 BY 4;
      R12 = R12 + R13;
      R13 = LSHIFT R9 BY 1;
      R10 = R12 + R13;
      R12 = 0x25c566;
      R0 = R12 + R10;
      R12 = 0x2;
      R1 = R0 AND R12;
      R12 = -0x4;
      R0 = R0 AND R12;
      I1 = R0;
      R4 = DM(0, I1);
      R1 = PASS R1;
      IF EQ JUMP 0x83c933;                   // -> wr_sm_else_203.
      R4 = LSHIFT R4 BY -16;
.GLOBAL wr_sm_else_203.;
wr_sm_else_203.:
      R12 = 0xffff;
      R4 = R4 AND R12;
      R12 = 0x400;
      R4 = MAX(R4, R12);
      R12 = 0x7c00;
      R4 = MIN(R4, R12);
      R12 = -0x4000;
      R4 = R12 + R4;
      F5 = FLOAT R4;
      R12 = 0x39aaaaab;                 // 0.00032552084303461015
      F5 = F5 * F12;
      DM(0x2df720) = R5;
      R12 = 0x25c570;
      R0 = R12 + R10;
      R12 = 0x2;
      R1 = R0 AND R12;
      R12 = -0x4;
      R0 = R0 AND R12;
      I1 = R0;
      R4 = DM(0, I1);
      R1 = PASS R1;
      IF EQ JUMP 0x83c963;                   // -> wr_sm_else_204.
      R4 = LSHIFT R4 BY -16;
.GLOBAL wr_sm_else_204.;
wr_sm_else_204.:
      R12 = 0xffff;
      R4 = R4 AND R12;
      R4 = LSHIFT R4 BY -8;
      R12 = 0x0;
      R4 = R12 + R4;
      R4 = MAX(R4, R12);
      R12 = 0x7f;
      R4 = MIN(R4, R12);
      F5 = FLOAT R4;
      R12 = 0x3c23d70a;                 // 0.009999999776482582
      F5 = F5 * F12;
      DM(0x2df738) = R5;
      R9 = DM(0x2df700);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x254b14;
      R12 = R11 + R12;
      I1 = R12;
      R8 = DM(0, I1);
      R12 = LSHIFT R8 BY -23;
      R13 = 0xff;
      R12 = R12 AND R13;
      COMP(R12, R13);
      IF NE JUMP 0x83c998;                   // -> wr_sm_else_205.
      R8 = 0x0;
.GLOBAL wr_sm_else_205.;
wr_sm_else_205.:
      R8 = PASS R8;
      IF GE JUMP 0x83c99e;                   // -> wr_sm_else_206.
      R8 = 0x0;
.GLOBAL wr_sm_else_206.;
wr_sm_else_206.:
      DM(0x2df7ec) = R8;
      R12 = 0x42700000;                 // 60.0
      F8 = F8 - F12;
      R12 = 0x3daaaaab;                 // 0.0833333358168602
      F8 = F8 * F12;
      R5 = DM(0x2df720);
      F8 = F8 + F5;
      DM(0x2df708) = R8;
      R0 = 0x0;
      DM(0x2df71c) = R0;
      DM(0x2df79c) = R0;
      DM(0x2df7b4) = R0;
      DM(0x2df7f0) = R0;
      R0 = DM(0x2df70c);
      R0 = PASS R0;
      IF EQ JUMP 0x83c9e7;                   // -> wr_sm_else_207.
      R0 = DM(0, I2);                   // on
      R0 = PASS R0;
      IF EQ JUMP 0x83c9e4;                   // -> wr_sm_else_208.
      R0 = DM(0x200a6e90);
      R1 = DM(0x25c4ac);
      R0 = R0 - R1;
      R1 = 0x10000;
      R9 = DM(0x2df700);
      R1 = LSHIFT R1 BY R9;
      R0 = R0 AND R1;
      R0 = PASS R0;
      IF NE JUMP 0x83c9e4;                   // -> wr_sm_else_209.
      R0 = 0x1;
      DM(0x2df71c) = R0;
.GLOBAL wr_sm_else_209.;
wr_sm_else_209.:
.GLOBAL wr_sm_else_208.;
wr_sm_else_208.:
      JUMP 0x83ca17;                         // -> wr_sm_fi_210.
.GLOBAL wr_sm_else_207.;
wr_sm_else_207.:
      R0 = DM(1, I2);                   // mach
      R12 = 0x9;
      COMP(R0, R12);
      IF NE JUMP 0x83ca17;                   // -> wr_sm_else_211.
      R0 = DM(27, I2);                  // walive
      R0 = PASS R0;
      IF EQ JUMP 0x83ca17;                   // -> wr_sm_else_212.
      I12 = 0x83c9fa;                        // return address - 1: wr_sm_ret_213. - 1
      JUMP 0x83e457;                         // -> wr_sm_sub_tempo.
.GLOBAL wr_sm_ret_213.;
wr_sm_ret_213.:
      R4 = DM(20, I2);                  // wacc
      R5 = DM(0x2df7a8);
      R12 = PASS R4;
      R4 = R12 + R5;
      R6 = DM(0x2df7ac);
      COMP(R4, R6);
      IF LT JUMP 0x83ca15;                   // -> wr_sm_else_214.
      R4 = R4 - R6;
      R0 = 0x1;
      DM(0x2df7f0) = R0;
      R0 = DM(0, I2);                   // on
      DM(0x2df71c) = R0;
.GLOBAL wr_sm_else_214.;
wr_sm_else_214.:
      DM(20, I2) = R4;                  // wacc
.GLOBAL wr_sm_else_212.;
wr_sm_else_212.:
.GLOBAL wr_sm_else_211.;
wr_sm_else_211.:
.GLOBAL wr_sm_fi_210.;
wr_sm_fi_210.:
      R0 = 0x2;
      DM(0x2df7b8) = R0;
.GLOBAL wr_sm_loop_215.;
wr_sm_loop_215.:
      R0 = DM(0x2df7b4);
      R1 = DM(0x2df71c);
      R0 = R0 OR R1;
      R0 = PASS R0;
      IF EQ JUMP 0x83dc71;                   // -> wr_sm_else_216.
      R0 = DM(0, I2);                   // on
      R0 = PASS R0;
      IF EQ JUMP 0x83dc47;                   // -> wr_sm_else_217.
      R0 = DM(1, I2);                   // mach
      R12 = 0xc;
      COMP(R0, R12);
      IF EQ JUMP 0x83cb5e;                   // -> wr_sm_else_218.
      R12 = 0x9;
      COMP(R0, R12);
      IF EQ JUMP 0x83cb5e;                   // -> wr_sm_else_219.
      R12 = 0xd;
      COMP(R0, R12);
      IF EQ JUMP 0x83cb5e;                   // -> wr_sm_else_220.
      R9 = DM(0x2df700);
      R12 = LSHIFT R9 BY 7;
      R13 = LSHIFT R9 BY 4;
      R12 = R12 + R13;
      R13 = LSHIFT R9 BY 1;
      R10 = R12 + R13, R6 = DM(9, I2);
      F13 = FLOAT R6;
      R12 = 0x25c568;
      R0 = R12 + R10;
      R12 = 0x2;
      R1 = R0 AND R12;
      R12 = -0x4;
      R0 = R0 AND R12;
      I1 = R0;
      R4 = DM(0, I1);
      R1 = PASS R1;
      IF EQ JUMP 0x83ca6a;                   // -> wr_sm_else_221.
      R4 = LSHIFT R4 BY -16;
.GLOBAL wr_sm_else_221.;
wr_sm_else_221.:
      R12 = 0xffff;
      R4 = R4 AND R12;
      R12 = 0x0;
      R4 = MAX(R4, R12);
      R12 = 0x7800;
      R4 = MIN(R4, R12);
      F14 = FLOAT R4;
      R12 = 0x38088889;                 // 3.255208503105678e-05
      F14 = F14 * F12;
      F14 = F14 * F13;
      R12 = 0x25c58e;
      R0 = R12 + R10;
      R12 = 0x2;
      R1 = R0 AND R12;
      R12 = -0x4;
      R0 = R0 AND R12;
      I1 = R0;
      R4 = DM(0, I1);
      R1 = PASS R1;
      IF EQ JUMP 0x83ca94;                   // -> wr_sm_else_222.
      R4 = LSHIFT R4 BY -16;
.GLOBAL wr_sm_else_222.;
wr_sm_else_222.:
      R12 = 0xffff;
      R4 = R4 AND R12;
      R12 = 0x0;
      R4 = MAX(R4, R12);
      R12 = 0x7800;
      R4 = MIN(R4, R12);
      F15 = FLOAT R4;
      R12 = 0x38088889;                 // 3.255208503105678e-05
      F15 = F15 * F12;
      F15 = F15 * F13;
      R12 = 0x3b010204;                 // 0.0019685039296746254
      F12 = F12 * F13;
      R7 = 0x42000000;                  // 32.0
      F12 = MAX(F12, F7);
      F12 = MIN(F12, F13);
      F15 = MAX(F15, F12);
      F7 = F13 - F12;
      F14 = MIN(F14, F7);
      F15 = F15 + F14;
      R4 = TRUNC F14;
      R5 = TRUNC F15, R6 = DM(9, I2);
      R5 = MIN(R5, R6), DM(4, I2) = R4;
      DM(5, I2) = R5;                   // hi
      R12 = 0x25c58c;
      R0 = R12 + R10;
      R12 = 0x2;
      R1 = R0 AND R12;
      R12 = -0x4;
      R0 = R0 AND R12;
      I1 = R0;
      R7 = DM(0, I1);
      R1 = PASS R1;
      IF EQ JUMP 0x83cada;                   // -> wr_sm_else_223.
      R7 = LSHIFT R7 BY -16;
.GLOBAL wr_sm_else_223.;
wr_sm_else_223.:
      R12 = 0xffff;
      R7 = R7 AND R12;
      R12 = 0x0;
      R7 = MAX(R7, R12);
      R12 = 0x7800;
      R7 = MIN(R7, R12);
      F7 = FLOAT R7;
      R12 = 0x38088889;                 // 3.255208503105678e-05
      F7 = F7 * F12;
      F7 = F7 * F13;
      R6 = TRUNC F7, R4 = DM(4, I2);
      R6 = MAX(R6, R4), R5 = DM(5, I2); // hi
      R12 = -0x1;
      R12 = R12 + R5;
      R6 = MIN(R6, R12);
      DM(6, I2) = R6;                   // loop
      R0 = DM(1, I2);                   // mach
      R12 = 0xa;
      COMP(R0, R12);
      IF NE JUMP 0x83cb06;                   // -> wr_sm_else_224.
      R4 = DM(4, I2);                   // lo
      DM(6, I2) = R4;                   // loop
.GLOBAL wr_sm_else_224.;
wr_sm_else_224.:
      R9 = DM(0x2df700);
      R12 = LSHIFT R9 BY 7;
      R13 = LSHIFT R9 BY 4;
      R12 = R12 + R13;
      R13 = LSHIFT R9 BY 1;
      R10 = R12 + R13;
      R12 = 0x25c586;
      R0 = R12 + R10;
      R12 = 0x2;
      R1 = R0 AND R12;
      R12 = -0x4;
      R0 = R0 AND R12;
      I1 = R0;
      R4 = DM(0, I1);
      R1 = PASS R1;
      IF EQ JUMP 0x83cb2c;                   // -> wr_sm_else_225.
      R4 = LSHIFT R4 BY -16;
.GLOBAL wr_sm_else_225.;
wr_sm_else_225.:
      R12 = 0xffff;
      R4 = R4 AND R12;
      R4 = LSHIFT R4 BY -8;
      R12 = 0x0;
      R4 = R12 + R4;
      R4 = MAX(R4, R12);
      R12 = 0x7f;
      R4 = MIN(R4, R12);
      R4 = LSHIFT R4 BY -5;
      DM(7, I2) = R4;                   // mode
      R4 = DM(4, I2);                   // lo
      DM(12, I2) = R4;                  // low
      R0 = DM(7, I2);                   // mode
      R12 = 0x1;
      COMP(R0, R12);
      IF NE JUMP 0x83cb52;                   // -> wr_sm_else_226.
      R4 = DM(6, I2);                   // loop
      DM(12, I2) = R4;                  // low
.GLOBAL wr_sm_else_226.;
wr_sm_else_226.:
      R4 = DM(4, I2);                   // lo
      R5 = DM(5, I2);                   // hi
      COMP(R4, R5);
      IF LT JUMP 0x83cb5e;                   // -> wr_sm_else_227.
      R0 = 0x0;
      DM(0, I2) = R0;                   // on
.GLOBAL wr_sm_else_227.;
wr_sm_else_227.:
.GLOBAL wr_sm_else_220.;
wr_sm_else_220.:
.GLOBAL wr_sm_else_219.;
wr_sm_else_219.:
.GLOBAL wr_sm_else_218.;
wr_sm_else_218.:
      R0 = DM(0, I2);                   // on
      R0 = PASS R0;
      IF EQ JUMP 0x83dc1a;                   // -> wr_sm_else_228.
      R4 = DM(0x2df708);
      R0 = DM(26, I2);                  // fixed
      R0 = PASS R0;
      IF EQ JUMP 0x83cb70;                   // -> wr_sm_else_229.
      R4 = DM(0x2df720);
.GLOBAL wr_sm_else_229.;
wr_sm_else_229.:
      F15 = PASS F4;
      I12 = 0x83cb77;                        // return address - 1: wr_sm_ret_230. - 1
      JUMP 0x83e6b2;                         // -> wr_sm_sub_exp2.
.GLOBAL wr_sm_ret_230.;
wr_sm_ret_230.:
      F4 = PASS F15, R5 = DM(10, I2);
      F4 = F4 * F5;
      DM(0x2df718) = R4;
      R0 = DM(1, I2);                   // mach
      R12 = 0x9;
      COMP(R0, R12);
      IF LT JUMP 0x83cb93;                   // -> wr_sm_else_231.
      R12 = 0xb;
      COMP(R0, R12);
      IF GT JUMP 0x83cb93;                   // -> wr_sm_else_232.
      I12 = 0x83cb92;                        // return address - 1: wr_sm_ret_233. - 1
      JUMP 0x83e457;                         // -> wr_sm_sub_tempo.
.GLOBAL wr_sm_ret_233.;
wr_sm_ret_233.:
.GLOBAL wr_sm_else_232.;
wr_sm_else_232.:
.GLOBAL wr_sm_else_231.;
wr_sm_else_231.:
      R0 = DM(1, I2);                   // mach
      R12 = 0xb;
      COMP(R0, R12);
      IF NE JUMP 0x83cba1;                   // -> wr_sm_else_234.
      R4 = DM(0x2df794);
      DM(0x2df718) = R4;
.GLOBAL wr_sm_else_234.;
wr_sm_else_234.:
      R0 = DM(0x2df79c);
      R0 = PASS R0;
      IF EQ JUMP 0x83cbe5;                   // -> wr_sm_else_235.
      R1 = 0x1;
      R12 = DM(0x2df700);
      R1 = LSHIFT R1 BY R12;
      R0 = DM(0x301c80);
      R0 = R0 AND R1;
      R0 = PASS R0;
      IF EQ JUMP 0x83cbe5;                   // -> wr_sm_else_236.
      R0 = DM(13, I2);                  // fmt
      R12 = 0x2;
      COMP(R0, R12);
      IF EQ JUMP 0x83cbe5;                   // -> wr_sm_else_237.
      R9 = DM(0x2df700);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x254a60;
      R12 = R11 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      I4 = R0;                          // the slot's buffer
      I0 = 0x31bc30;
      R11 = 0x20;
.GLOBAL wr_sm_loop_238.;
wr_sm_loop_238.:
      R0 = DM(I4, M6);
      DM(I0, M6) = F0;
      R11 = R11 - 1;
      IF NE JUMP 0x83cbd5;                   // -> wr_sm_loop_238.
      R0 = 0x1;
      DM(0x31bcb0) = R0;
      R0 = 0x0;
      DM(0x2df79c) = R0;
.GLOBAL wr_sm_else_237.;
wr_sm_else_237.:
.GLOBAL wr_sm_else_236.;
wr_sm_else_236.:
.GLOBAL wr_sm_else_235.;
wr_sm_else_235.:
      R0 = DM(1, I2);                   // mach
      R12 = 0xa;
      COMP(R0, R12);
      IF NE JUMP 0x83d226;                   // -> wr_sm_else_239.
      R0 = DM(19, I2);                  // seg
      R0 = PASS R0;
      IF GE JUMP 0x83cc13;                   // -> wr_sm_else_240.
      R0 = 0x0;
      DM(19, I2) = R0;                  // seg
      R0 = DM(0x2df700);
      R12 = 0x1;
      R0 = R12 + R0;
      R1 = DM(0x200a17e0);
      COMP(R0, R1);
      IF NE JUMP 0x83cc0a;                   // -> wr_sm_else_241.
      R0 = 0x0;
      DM(0x200a17e0) = R0;
.GLOBAL wr_sm_else_241.;
wr_sm_else_241.:
      R0 = 0x0;
      DM(24, I2) = R0;                  // dg
      R0 = -0x319194d8;                 // -1000000000.0
      DM(20, I2) = R0;                  // wacc
.GLOBAL wr_sm_else_240.;
wr_sm_else_240.:
      I12 = 0x83cc18;                        // return address - 1: wr_sm_ret_242. - 1
      JUMP 0x83e6da;                         // -> wr_sm_sub_st_algo.
.GLOBAL wr_sm_ret_242.;
wr_sm_ret_242.:
      R0 = DM(0x2df738);
      R9 = DM(31, I2);                  // sla
      R9 = LSHIFT R9 BY 1;
      R9 = PASS R9;
      IF GE JUMP 0x83cc29;                   // -> wr_sm_else_243.
      R12 = 0x41000000;                 // 8.0
      F0 = F0 * F12;
.GLOBAL wr_sm_else_243.;
wr_sm_else_243.:
      R9 = DM(31, I2);                  // sla
      R9 = PASS R9;
      IF GE JUMP 0x83cc3b;                   // -> wr_sm_else_244.
      R12 = 0x8000;
      R9 = R9 AND R12;
      R9 = PASS R9;
      IF EQ JUMP 0x83cc3b;                   // -> wr_sm_else_245.
      R12 = 0x417d953a;                 // 15.848932266235352
      F0 = F0 * F12;
.GLOBAL wr_sm_else_245.;
wr_sm_else_245.:
.GLOBAL wr_sm_else_244.;
wr_sm_else_244.:
      DM(0x2df748) = R0;
      R4 = DM(4, I2);                   // lo
      R5 = DM(5, I2);                   // hi
      R6 = R5 - R4;
      DM(0x2e6040) = R6;
      F10 = FLOAT R6;
      R12 = 0x7ef311c7;
      R9 = R12 - R10;
      F13 = F10 * F9;
      R12 = 0x40000000;                 // 2.0
      F13 = F12 - F13;
      F9 = F9 * F13;
      F13 = F10 * F9;
      F13 = F12 - F13;
      F9 = F9 * F13;
      F13 = F10 * F9;
      F13 = F12 - F13;
      F9 = F9 * F13;
      DM(0x2e606c) = R9;
      R12 = -0x1;
      R0 = R12 + R6;
      DM(0x2e6048) = R0;
      R7 = DM(7, I2);                   // mode
      R8 = 0x0;
      R12 = 0x1;
      COMP(R7, R12);
      IF NE JUMP 0x83cc75;                   // -> wr_sm_else_246.
      R8 = PASS R6;
.GLOBAL wr_sm_else_246.;
wr_sm_else_246.:
      R12 = 0x2;
      COMP(R7, R12);
      IF NE JUMP 0x83cc7c;                   // -> wr_sm_else_247.
      R8 = PASS R6;
.GLOBAL wr_sm_else_247.;
wr_sm_else_247.:
      DM(0x2e6044) = R8;
      R0 = 0x4;
      R1 = DM(13, I2);                  // fmt
      R12 = 0x1;
      COMP(R1, R12);
      IF NE JUMP 0x83cc8b;                   // -> wr_sm_else_248.
      R0 = 0x2;
.GLOBAL wr_sm_else_248.;
wr_sm_else_248.:
      R9 = DM(2, I2);                   // pos
      R12 = 0x2;
      COMP(R7, R12);
      IF LT JUMP 0x83cc9b;                   // -> wr_sm_else_249.
      R9 = R9 - R4;
      R1 = -R4;
      R2 = R4 * R0 (SSI);
      JUMP 0x83cca8;                         // -> wr_sm_fi_250.
.GLOBAL wr_sm_else_249.;
wr_sm_else_249.:
      R12 = -0x1;
      R2 = R12 + R5;
      R9 = R2 - R9, R1 = DM(9, I2);
      R1 = R5 - R1;
      R2 = R2 * R0 (SSI);
      R0 = -R0;
.GLOBAL wr_sm_fi_250.;
wr_sm_fi_250.:
      DM(0x2e6054) = R1;
      DM(0x2e604c) = R0;
      R12 = DM(8, I2);                  // base
      R2 = R12 + R2;
      DM(0x2e6050) = R2;
      R9 = MAX(R9, R1);
      DM(0x2e6060) = R9;
      R8 = DM(0x2e6044);
      R1 = DM(0x2e6040);
      R8 = PASS R8;
      IF EQ JUMP 0x83ccd1;                   // -> wr_sm_else_251.
      COMP(R9, R1);
      IF LT JUMP 0x83ccd1;                   // -> wr_sm_else_252.
      I12 = 0x83cccd;                        // return address - 1: wr_sm_ret_253. - 1
      JUMP 0x83e73c;                         // -> wr_sm_sub_place.
.GLOBAL wr_sm_ret_253.;
wr_sm_ret_253.:
      DM(0x2e6060) = R9;
.GLOBAL wr_sm_else_252.;
wr_sm_else_252.:
.GLOBAL wr_sm_else_251.;
wr_sm_else_251.:
      R0 = DM(3, I2);                   // frac
      DM(0x2e6064) = R0;
      R0 = DM(0x2df718);
      R12 = 0x3a83126f;                 // 0.0010000000474974513
      F0 = MAX(F0, F12);
      R12 = 0x41f80000;                 // 31.0
      F0 = MIN(F0, F12);
      F0 = MIN(F0, F10);
      DM(0x2e6058) = R0;
      R0 = DM(0x2df794);
      R12 = 0x3e000000;                 // 0.125
      F0 = MAX(F0, F12);
      R12 = 0x40800000;                 // 4.0
      F0 = MIN(F0, F12);
      DM(0x2e605c) = R0;
      I12 = 0x83ccfd;                        // return address - 1: wr_sm_ret_254. - 1
      JUMP 0x83e76a;                         // -> wr_sm_sub_st_ends.
.GLOBAL wr_sm_ret_254.;
wr_sm_ret_254.:
      R0 = DM(0x2df71c);
      R0 = PASS R0;
      IF NE JUMP 0x83d0e8;                   // -> wr_sm_else_255.
      R15 = 0x0;
      R0 = DM(0x2e6078);
      R0 = PASS R0;
      IF EQ JUMP 0x83cd37;                   // -> wr_sm_else_256.
      I12 = 0x83cd13;                        // return address - 1: wr_sm_ret_257. - 1
      JUMP 0x83e7c5;                         // -> wr_sm_sub_st_scan_at.
.GLOBAL wr_sm_ret_257.;
wr_sm_ret_257.:
      R15 = PASS R15;
      IF EQ JUMP 0x83cd31;                   // -> wr_sm_else_258.
      I12 = 0x83cd1d;                        // return address - 1: wr_sm_ret_259. - 1
      JUMP 0x83e73c;                         // -> wr_sm_sub_place.
.GLOBAL wr_sm_ret_259.;
wr_sm_ret_259.:
      R1 = PASS R10;
      I12 = 0x83cd24;                        // return address - 1: wr_sm_ret_260. - 1
      JUMP 0x83e812;                         // -> wr_sm_sub_places.
.GLOBAL wr_sm_ret_260.;
wr_sm_ret_260.:
      I12 = 0x83cd2a;                        // return address - 1: wr_sm_ret_261. - 1
      JUMP 0x83e866;                         // -> wr_sm_sub_words.
.GLOBAL wr_sm_ret_261.;
wr_sm_ret_261.:
      I12 = 0x83cd30;                        // return address - 1: wr_sm_ret_262. - 1
      JUMP 0x83e91b;                         // -> wr_sm_sub_floats.
.GLOBAL wr_sm_ret_262.;
wr_sm_ret_262.:
.GLOBAL wr_sm_else_258.;
wr_sm_else_258.:
      I12 = 0x83cd36;                        // return address - 1: wr_sm_ret_263. - 1
      JUMP 0x83e98b;                         // -> wr_sm_sub_st_beats.
.GLOBAL wr_sm_ret_263.;
wr_sm_ret_263.:
.GLOBAL wr_sm_else_256.;
wr_sm_else_256.:
      R15 = PASS R15;
      IF NE JUMP 0x83cd41;                   // -> wr_sm_else_264.
      I12 = 0x83cd40;                        // return address - 1: wr_sm_ret_265. - 1
      JUMP 0x83eaf8;                         // -> wr_sm_sub_st_due.
.GLOBAL wr_sm_ret_265.;
wr_sm_ret_265.:
.GLOBAL wr_sm_else_264.;
wr_sm_else_264.:
      R15 = PASS R15;
      IF EQ JUMP 0x83cd6f;                   // -> wr_sm_else_266.
      DM(27, I2) = R13;                 // walive
      R9 = DM(0x2e6060);
      R7 = PASS R9;
      R9 = R9 + R8;
      I12 = 0x83cd51;                        // return address - 1: wr_sm_ret_267. - 1
      JUMP 0x83e73c;                         // -> wr_sm_sub_place.
.GLOBAL wr_sm_ret_267.;
wr_sm_ret_267.:
      DM(0x2e6060) = R9;
      R0 = R9 - R7;
      R1 = DM(0x2e6044);
      R1 = PASS R1;
      IF EQ JUMP 0x83cd5f;                   // -> wr_sm_else_268.
      R0 = PASS R8;
.GLOBAL wr_sm_else_268.;
wr_sm_else_268.:
      DM(24, I2) = R0;                  // dg
      R12 = 0x0;
      F0 = FLOAT R0 BY R12, R1 = DM(16, I2);
      F1 = F1 - F0;
      DM(16, I2) = R1;                  // gp0
      R0 = 0x0;
      DM(15, I2) = R0;                  // ph0
      DM(19, I2) = R0;                  // seg
.GLOBAL wr_sm_else_266.;
wr_sm_else_266.:
      R0 = DM(0x2df700);
      R12 = 0x1;
      R0 = R12 + R0;
      R1 = DM(0x200a17e0);
      COMP(R0, R1);
      IF NE JUMP 0x83ce86;                   // -> wr_sm_else_269.
      R0 = 0x1;
      DM(0x200a17e4) = R0;
      R9 = DM(0x200a17e8);
      R12 = -0x1;
      R9 = R9 + R12;
      R0 = LSHIFT R9 BY 7;
      R12 = 0x200a15c0;
      R12 = R12 + R0;
      I0 = R12;
      I3 = 0x2e5400;
      R13 = 0x20;
      LCNTR = R13, DO wr_sm_hwend_270. UNTIL LCE;
      R0 = DM(I0, M6);
.GLOBAL wr_sm_hwend_270.;
wr_sm_hwend_270.:
      DM(I3, M6) = F0;
      R9 = LSHIFT R9 BY 9;
      R0 = DM(0x200a17ec);
      R9 = R9 + R0;
      R0 = DM(0x200a17f8);
      R9 = R9 + R0;
      I12 = 0x83cdaf;                        // return address - 1: wr_sm_ret_271. - 1
      JUMP 0x83e73c;                         // -> wr_sm_sub_place.
.GLOBAL wr_sm_ret_271.;
wr_sm_ret_271.:
      R1 = 0x1;
      R14 = 0x2e5480;
      R15 = 0x214;
      I12 = 0x83cdbc;                        // return address - 1: wr_sm_ret_272. - 1
      JUMP 0x83e812;                         // -> wr_sm_sub_places.
.GLOBAL wr_sm_ret_272.;
wr_sm_ret_272.:
      I12 = 0x83cdc2;                        // return address - 1: wr_sm_ret_273. - 1
      JUMP 0x83e866;                         // -> wr_sm_sub_words.
.GLOBAL wr_sm_ret_273.;
wr_sm_ret_273.:
      I12 = 0x83cdc8;                        // return address - 1: wr_sm_ret_274. - 1
      JUMP 0x83e91b;                         // -> wr_sm_sub_floats.
.GLOBAL wr_sm_ret_274.;
wr_sm_ret_274.:
      R14 = 0x2e5480;
      R10 = 0x2e5cd0;
      R2 = 0x2e5400;
      R3 = 0x20;
      R7 = 0x0;                         // 0.0
      S3 = R3;
      S7 = R7;
      M3 = 0x10;
      R15 = 0x11;
.GLOBAL wr_sm_loop_275.;
wr_sm_loop_275.:
      I1 = R2;
      I3 = R14;
      I5 = R10;
      BIT SET MODE1 0xA00000;
      NOP;
      F8 = PASS F7, R0 = DM(I1, M6);
      F9 = PASS F7;
      F13 = PASS F7;
      R5 = PASS R5, F4 = DM(I3, M3);
      LCNTR = R3, DO wr_sm_hwend_276. UNTIL LCE;
      F12 = F0 * F4, F9 = F9 + F13, F0 = DM(I1, M6);
      R1 = PASS R4;
.GLOBAL wr_sm_hwend_276.;
wr_sm_hwend_276.:
      F13 = F1 * F4, F8 = F8 + F12, F4 = DM(I3, M3);
      F9 = F9 + F13;
      DM(0, I5) = R8;
      DM(2, I5) = R9;
      BIT CLR MODE1 0xA00000;
      NOP;
      R12 = 0x8;
      R14 = R14 + R12;
      R12 = 0x10;
      R10 = R10 + R12;
      R15 = R15 - 1;
      IF NE JUMP 0x83cdde;                   // -> wr_sm_loop_275.
      R9 = DM(0x200a17e8);
      R9 = R9 + 1;
      DM(0x200a17e8) = R9;
      R12 = 0x3;
      COMP(R9, R12);
      IF GE JUMP 0x83ce32;                   // -> wr_sm_else_277.
      I0 = 0x2e5cd0;
      I3 = 0x200a16c0;
      R13 = 0x44;
      LCNTR = R13, DO wr_sm_hwend_278. UNTIL LCE;
      R0 = DM(I0, M6);
.GLOBAL wr_sm_hwend_278.;
wr_sm_hwend_278.:
      DM(I3, M6) = F0;
      JUMP 0x83ce83;                         // -> wr_sm_fi_279.
.GLOBAL wr_sm_else_277.;
wr_sm_else_277.:
      I0 = 0x200a16c0;
      I3 = 0x2e5cd0;
      R13 = 0x44;
      LCNTR = R13, DO wr_sm_hwend_280. UNTIL LCE;
      R0 = DM(I0, M6);
      R1 = DM(0, I3);
      F1 = F1 + F0;
.GLOBAL wr_sm_hwend_280.;
wr_sm_hwend_280.:
      DM(I3, M6) = F1;
      R0 = 0x0;
      DM(0x2e6030) = R0;
      DM(0x2e6034) = R0;
      DM(0x200a17e0) = R0;
      R14 = 0x0;                        // 0.0
      R10 = DM(0x200a17fc);
      R12 = 0x3a83126f;                 // 0.0010000000474974513
      F11 = F10 * F12;
      R12 = 0x358637bd;                 // 9.999999974752427e-07
      F11 = F11 + F12;
      R8 = 0x11;
      I0 = 0x2e5cd0;
      I3 = 0x2e5cd8;
      M3 = 0x4;
      I12 = 0x83ce71;                        // return address - 1: wr_sm_ret_281. - 1
      JUMP 0x83eb5b;                         // -> wr_sm_sub_pick.
.GLOBAL wr_sm_ret_281.;
wr_sm_ret_281.:
      R9 = TRUNC F13;
      R0 = DM(0x200a17f8);
      R9 = R9 + R0;
      R0 = DM(0x200a17f4);
      R9 = MIN(R9, R0);
      DM(25, I2) = R9;                  // jj
      R0 = 0x1;
      DM(19, I2) = R0;                  // seg
.GLOBAL wr_sm_fi_279.;
wr_sm_fi_279.:
      JUMP 0x83d0e8;                         // -> wr_sm_fi_282.
.GLOBAL wr_sm_else_269.;
wr_sm_else_269.:
      R0 = DM(0x200a17e4);
      R0 = PASS R0;
      IF NE JUMP 0x83d0e8;                   // -> wr_sm_else_283.
      R0 = DM(0x200a17e0);
      R0 = PASS R0;
      IF NE JUMP 0x83d0e8;                   // -> wr_sm_else_284.
      R0 = DM(19, I2);                  // seg
      R0 = PASS R0;
      IF NE JUMP 0x83d0e8;                   // -> wr_sm_else_285.
      R0 = DM(15, I2);                  // ph0
      R12 = 0x100;
      COMP(R0, R12);
      IF LT JUMP 0x83d0e8;                   // -> wr_sm_else_286.
      I12 = 0x83cea7;                        // return address - 1: wr_sm_ret_287. - 1
      JUMP 0x83ebf1;                         // -> wr_sm_sub_st_when.
.GLOBAL wr_sm_ret_287.;
wr_sm_ret_287.:
      R12 = 0x0;                        // 0.0
      F5 = MAX(F5, F12);
      F1 = F7 * F5;
      F1 = F1 + F6;
      R9 = TRUNC F1;
      I12 = 0x83ceb6;                        // return address - 1: wr_sm_ret_288. - 1
      JUMP 0x83e73c;                         // -> wr_sm_sub_place.
.GLOBAL wr_sm_ret_288.;
wr_sm_ret_288.:
      DM(0x200a17ec) = R9;
      F10 = FLOAT R9;
      R4 = DM(0x2e605c);
      F1 = F4 - F7;
      F1 = F1 * F5, R2 = DM(16, I2);
      F2 = F2 + F1;
      R3 = DM(0x2e6044);
      R3 = PASS R3;
      IF EQ JUMP 0x83cedd;                   // -> wr_sm_else_289.
      R0 = DM(0x2e606c);
      F0 = F0 * F2;
      R1 = 0x0;
      R0 = FIX F0 BY R1;
      F0 = FLOAT R0;
      F0 = F0 * F8;
      F2 = F2 - F0, R1 = DM(16, I2);
      F1 = F1 - F0;
      DM(16, I2) = R1;                  // gp0
.GLOBAL wr_sm_else_289.;
wr_sm_else_289.:
      DM(0x2e6068) = R2;
      R12 = 0x44400000;                 // 768.0
      F0 = F2 - F12;
      F1 = F2 + F12;
      R3 = DM(0x2e6044);
      R3 = PASS R3;
      IF NE JUMP 0x83cf23;                   // -> wr_sm_else_290.
      R12 = 0x7ef311c7;
      R9 = R12 - R4;
      F13 = F4 * F9;
      R12 = 0x40000000;                 // 2.0
      F13 = F12 - F13;
      F9 = F9 * F13;
      F13 = F4 * F9;
      F13 = F12 - F13;
      F9 = F9 * F13;
      F13 = F4 * F9;
      F13 = F12 - F13;
      F9 = F9 * F13;
      F11 = F8 - F10;
      F3 = F11 - F2;
      F3 = F3 * F9;
      R12 = 0x43000000;                 // 128.0
      R6 = DM(0x2e6080);
      F6 = F6 + F6;
      F6 = F6 + F12;
      F3 = MIN(F3, F6);
      R12 = 0x0;                        // 0.0
      F3 = MAX(F3, F12);
      F10 = F12 - F10;
      F3 = F3 * F7;
      F11 = F11 - F3;
      F1 = MIN(F1, F11);
      F0 = MAX(F0, F10);
      JUMP 0x83cf26;                         // -> wr_sm_fi_291.
.GLOBAL wr_sm_else_290.;
wr_sm_else_290.:
      R10 = -0x319194d8;                // -1000000000.0
.GLOBAL wr_sm_fi_291.;
wr_sm_fi_291.:
      R3 = DM(0x2e6078);
      R3 = PASS R3;
      IF EQ JUMP 0x83cf33;                   // -> wr_sm_else_292.
      I12 = 0x83cf32;                        // return address - 1: wr_sm_ret_293. - 1
      JUMP 0x83ec50;                         // -> wr_sm_sub_st_bounds.
.GLOBAL wr_sm_ret_293.;
wr_sm_ret_293.:
.GLOBAL wr_sm_else_292.;
wr_sm_else_292.:
      COMP(F1, F0);
      IF GE JUMP 0x83cf40;                   // -> wr_sm_else_294.
      R12 = 0x44400000;                 // 768.0
      F0 = F1 - F12;
      F0 = MAX(F0, F10);
      F1 = MAX(F1, F10);
.GLOBAL wr_sm_else_294.;
wr_sm_else_294.:
      R12 = 0x0;                        // 0.0
      F3 = F12 - F1;
      F3 = MAX(F3, F0);
      R12 = 0x3f800000;                 // 1.0
      COMP(F3, F12);
      IF LE JUMP 0x83d0e0;                   // -> wr_sm_else_295.
      R9 = TRUNC F1;
      DM(0x200a17f4) = R9;
      R2 = TRUNC F0;
      DM(0x200a17f0) = R2;
      F3 = F1 - F0;
      R12 = 0x42000000;                 // 32.0
      COMP(F3, F12);
      IF LT JUMP 0x83d0d7;                   // -> wr_sm_else_296.
      R0 = DM(0x2df700);
      R12 = 0x1;
      R0 = R12 + R0;
      DM(0x200a17e0) = R0;
      R0 = 0x1;
      DM(0x200a17e4) = R0;
      DM(0x200a17e8) = R0;
      R9 = DM(0x200a17ec);
      R1 = 0x10;
      R14 = 0x2e5400;
      R15 = 0x40;
      I12 = 0x83cf81;                        // return address - 1: wr_sm_ret_297. - 1
      JUMP 0x83e812;                         // -> wr_sm_sub_places.
.GLOBAL wr_sm_ret_297.;
wr_sm_ret_297.:
      I12 = 0x83cf87;                        // return address - 1: wr_sm_ret_298. - 1
      JUMP 0x83e866;                         // -> wr_sm_sub_words.
.GLOBAL wr_sm_ret_298.;
wr_sm_ret_298.:
      I12 = 0x83cf8d;                        // return address - 1: wr_sm_ret_299. - 1
      JUMP 0x83e91b;                         // -> wr_sm_sub_floats.
.GLOBAL wr_sm_ret_299.;
wr_sm_ret_299.:
      I0 = 0x2e5400;
      I3 = 0x200a15c0;
      R13 = 0x40;
      LCNTR = R13, DO wr_sm_hwend_300. UNTIL LCE;
      R0 = DM(I0, M6);
.GLOBAL wr_sm_hwend_300.;
wr_sm_hwend_300.:
      DM(I3, M6) = F0;
      R9 = DM(0x200a17ec);
      R0 = DM(0x200a17f0);
      R9 = R9 + R0;
      I12 = 0x83cfab;                        // return address - 1: wr_sm_ret_301. - 1
      JUMP 0x83e73c;                         // -> wr_sm_sub_place.
.GLOBAL wr_sm_ret_301.;
wr_sm_ret_301.:
      R1 = 0x10;
      R14 = 0x2e5500;
      R15 = 0xa0;
      I12 = 0x83cfb8;                        // return address - 1: wr_sm_ret_302. - 1
      JUMP 0x83e812;                         // -> wr_sm_sub_places.
.GLOBAL wr_sm_ret_302.;
wr_sm_ret_302.:
      I12 = 0x83cfbe;                        // return address - 1: wr_sm_ret_303. - 1
      JUMP 0x83e866;                         // -> wr_sm_sub_words.
.GLOBAL wr_sm_ret_303.;
wr_sm_ret_303.:
      I12 = 0x83cfc4;                        // return address - 1: wr_sm_ret_304. - 1
      JUMP 0x83e91b;                         // -> wr_sm_sub_floats.
.GLOBAL wr_sm_ret_304.;
wr_sm_ret_304.:
      I0 = 0x2e5400;
      R8 = 0x0;                         // 0.0
      R13 = 0x40;
      LCNTR = R13, DO wr_sm_hwend_305. UNTIL LCE;
      R0 = DM(I0, M6);
      F1 = F0 * F0;
.GLOBAL wr_sm_hwend_305.;
wr_sm_hwend_305.:
      F8 = F8 + F1;
      DM(0x200a17fc) = R8;
      I0 = 0x2e5500;
      R8 = 0x0;                         // 0.0
      R13 = 0x40;
      LCNTR = R13, DO wr_sm_hwend_306. UNTIL LCE;
      R0 = DM(I0, M6);
      F1 = F0 * F0;
.GLOBAL wr_sm_hwend_306.;
wr_sm_hwend_306.:
      F8 = F8 + F1;
      F9 = PASS F8;
      I0 = 0x2e5500;
      I1 = 0x2e5600;
      I3 = 0x2e5a80;
      R13 = 0x60;
      LCNTR = R13, DO wr_sm_hwend_307. UNTIL LCE;
      R0 = DM(I0, M6);
      F2 = F0 * F0, DM(I3, M6) = F8;
      R1 = DM(I1, M6);
      F3 = F1 * F1;
      F8 = F8 - F2;
      F8 = F8 + F3;
.GLOBAL wr_sm_hwend_307.;
wr_sm_hwend_307.:
      F9 = F9 + F3;
      R10 = DM(0x200a17fc);
      R12 = 0x3a83126f;                 // 0.0010000000474974513
      F11 = F10 * F12;
      R12 = 0x38d1b717;                 // 9.999999747378752e-05
      F9 = F9 * F12;
      F11 = F11 + F9;
      R12 = 0x358637bd;                 // 9.999999974752427e-07
      F11 = F11 + F12;
      DM(0x2e6074) = R11;
      I12 = 0x83d02c;                        // return address - 1: wr_sm_ret_308. - 1
      JUMP 0x83eca9;                         // -> wr_sm_sub_correlate.
.GLOBAL wr_sm_ret_308.;
wr_sm_ret_308.:
      I0 = 0x2e5780;
      I3 = 0x2e5900;
      R13 = 0x30;
      LCNTR = R13, DO wr_sm_hwend_309. UNTIL LCE;
      R0 = DM(I0, M6);
      R1 = DM(I0, M6);
      F0 = F0 + F1;
.GLOBAL wr_sm_hwend_309.;
wr_sm_hwend_309.:
      R0 = PASS R0, DM(I3, 2) = R0;
      I0 = 0x2e5504;
      R12 = 0x2e5500;
      I3 = R12;
      R13 = 0x9f;
      LCNTR = R13, DO wr_sm_hwend_310. UNTIL LCE;
      R0 = DM(I0, M6);
.GLOBAL wr_sm_hwend_310.;
wr_sm_hwend_310.:
      DM(I3, M6) = F0;
      I12 = 0x83d05c;                        // return address - 1: wr_sm_ret_311. - 1
      JUMP 0x83eca9;                         // -> wr_sm_sub_correlate.
.GLOBAL wr_sm_ret_311.;
wr_sm_ret_311.:
      I0 = 0x2e5780;
      I3 = 0x2e5904;
      R13 = 0x30;
      LCNTR = R13, DO wr_sm_hwend_312. UNTIL LCE;
      R0 = DM(I0, M6);
      R1 = DM(I0, M6);
      F0 = F0 + F1;
.GLOBAL wr_sm_hwend_312.;
wr_sm_hwend_312.:
      R0 = PASS R0, DM(I3, 2) = R0;
      R10 = DM(0x200a17fc);
      R12 = 0x358637bd;                 // 9.999999974752427e-07
      F10 = F10 + F12;
      R12 = 0x3b088889;                 // 0.0020833334419876337
      F14 = F10 * F12;
      R0 = DM(0x200a17f0);
      F1 = FLOAT R0;
      R2 = DM(0x2e6068);
      F1 = F1 - F2;
      R12 = 0x3d800000;                 // 0.0625
      F1 = F1 * F12;
      F1 = F1 * F14;
      DM(0x2e6030) = R1;
      F1 = F1 + F14;
      DM(0x2e6034) = R1;
      F14 = F14 + F14;
      R0 = DM(0x200a17f0);
      R9 = DM(0x200a17f4);
      R9 = R9 - R0;
      R9 = LSHIFT R9 BY -5;
      R8 = R9 + 1;
      R12 = 0x30;
      R8 = MIN(R8, R12);
      R11 = DM(0x2e6074);
      I0 = 0x2e5900;
      I3 = 0x2e5a80;
      M3 = 0x2;
      I12 = 0x83d0b5;                        // return address - 1: wr_sm_ret_313. - 1
      JUMP 0x83eb5b;                         // -> wr_sm_sub_pick.
.GLOBAL wr_sm_ret_313.;
wr_sm_ret_313.:
      R9 = TRUNC F13;
      R9 = LSHIFT R9 BY 4;
      R12 = -0x10;
      R9 = R12 + R9;
      R0 = DM(0x200a17f0);
      R9 = R9 + R0;
      R0 = DM(0x2e6044);
      R0 = PASS R0;
      IF NE JUMP 0x83d0d1;                   // -> wr_sm_else_314.
      R1 = DM(0x200a17ec);
      R1 = -R1;
      R9 = MAX(R9, R1);
.GLOBAL wr_sm_else_314.;
wr_sm_else_314.:
      DM(0x200a17f8) = R9;
      JUMP 0x83d0dd;                         // -> wr_sm_fi_315.
.GLOBAL wr_sm_else_296.;
wr_sm_else_296.:
      DM(25, I2) = R9;                  // jj
      R0 = 0x1;
      DM(19, I2) = R0;                  // seg
.GLOBAL wr_sm_fi_315.;
wr_sm_fi_315.:
      JUMP 0x83d0e8;                         // -> wr_sm_fi_316.
.GLOBAL wr_sm_else_295.;
wr_sm_else_295.:
      R9 = 0x0;
      DM(25, I2) = R9;                  // jj
      R0 = 0x1;
      DM(19, I2) = R0;                  // seg
.GLOBAL wr_sm_fi_316.;
wr_sm_fi_316.:
.GLOBAL wr_sm_else_286.;
wr_sm_else_286.:
.GLOBAL wr_sm_else_285.;
wr_sm_else_285.:
.GLOBAL wr_sm_else_284.;
wr_sm_else_284.:
.GLOBAL wr_sm_else_283.;
wr_sm_else_283.:
.GLOBAL wr_sm_fi_282.;
wr_sm_fi_282.:
.GLOBAL wr_sm_else_255.;
wr_sm_else_255.:
      I3 = 0x2e5760;
      R0 = 0x0;                         // 0.0
      R1 = 0x0;                         // 0.0
      R13 = 0x20;
      LCNTR = R13, DO wr_sm_hwend_317. UNTIL LCE;
      DM(I3, M6) = F0;
.GLOBAL wr_sm_hwend_317.;
wr_sm_hwend_317.:
      DM(I3, M6) = F1;
      R15 = 0x3f800000;                 // 1.0
      R13 = 0x0;                        // 0.0
      R0 = DM(24, I2);                  // dg
      R0 = PASS R0;
      IF EQ JUMP 0x83d152;                   // -> wr_sm_else_318.
      R4 = DM(15, I2);                  // ph0
      F4 = FLOAT R4;
      R12 = 0x3f000000;                 // 0.5
      F4 = F4 + F12, R13 = DM(27, I2);
      F15 = F4 * F13;
      R12 = 0x3f800000;                 // 1.0
      F15 = F12 - F15;
      R9 = DM(0x2e6060);
      R0 = DM(24, I2);                  // dg
      R9 = R9 - R0;
      R1 = DM(0x2e6044);
      R1 = PASS R1;
      IF EQ JUMP 0x83d129;                   // -> wr_sm_else_319.
      I12 = 0x83d128;                        // return address - 1: wr_sm_ret_320. - 1
      JUMP 0x83e73c;                         // -> wr_sm_sub_place.
.GLOBAL wr_sm_ret_320.;
wr_sm_ret_320.:
.GLOBAL wr_sm_else_319.;
wr_sm_else_319.:
      R12 = DM(0x2e6054);
      R9 = MAX(R9, R12);
      R12 = 0x0;                        // 0.0
      R13 = DM(27, I2);                 // walive
      F13 = F12 - F13;
      I12 = 0x83d139;                        // return address - 1: wr_sm_ret_321. - 1
      JUMP 0x83ecf2;                         // -> wr_sm_sub_taps.
.GLOBAL wr_sm_ret_321.;
wr_sm_ret_321.:
      I12 = 0x83d13f;                        // return address - 1: wr_sm_ret_322. - 1
      JUMP 0x83e866;                         // -> wr_sm_sub_words.
.GLOBAL wr_sm_ret_322.;
wr_sm_ret_322.:
      I12 = 0x83d145;                        // return address - 1: wr_sm_ret_323. - 1
      JUMP 0x83ed7f;                         // -> wr_sm_sub_products.
.GLOBAL wr_sm_ret_323.;
wr_sm_ret_323.:
      R4 = DM(15, I2);                  // ph0
      F4 = FLOAT R4;
      R12 = 0x3f000000;                 // 0.5
      F4 = F4 + F12, R13 = DM(27, I2);
      F15 = F4 * F13;
.GLOBAL wr_sm_else_318.;
wr_sm_else_318.:
      R9 = DM(0x2e6060);
      I12 = 0x83d15a;                        // return address - 1: wr_sm_ret_324. - 1
      JUMP 0x83ecf2;                         // -> wr_sm_sub_taps.
.GLOBAL wr_sm_ret_324.;
wr_sm_ret_324.:
      I12 = 0x83d160;                        // return address - 1: wr_sm_ret_325. - 1
      JUMP 0x83e866;                         // -> wr_sm_sub_words.
.GLOBAL wr_sm_ret_325.;
wr_sm_ret_325.:
      I12 = 0x83d166;                        // return address - 1: wr_sm_ret_326. - 1
      JUMP 0x83ed7f;                         // -> wr_sm_sub_products.
.GLOBAL wr_sm_ret_326.;
wr_sm_ret_326.:
      R9 = DM(0x2e6030);
      R0 = DM(0x2e6034);
      DM(3, I2) = R0;                   // frac
      R1 = DM(0x2e6040);
      R0 = DM(0x2e6044);
      R0 = PASS R0;
      IF EQ JUMP 0x83d17e;                   // -> wr_sm_else_327.
      COMP(R9, R1);
      IF LT JUMP 0x83d17e;                   // -> wr_sm_else_328.
      R9 = R9 - R1;
.GLOBAL wr_sm_else_328.;
wr_sm_else_328.:
.GLOBAL wr_sm_else_327.;
wr_sm_else_327.:
      R7 = DM(7, I2);                   // mode
      R12 = 0x2;
      COMP(R7, R12);
      IF LT JUMP 0x83d18c;                   // -> wr_sm_else_329.
      R0 = DM(4, I2);                   // lo
      R9 = R9 + R0;
      JUMP 0x83d193;                         // -> wr_sm_fi_330.
.GLOBAL wr_sm_else_329.;
wr_sm_else_329.:
      R8 = DM(5, I2);                   // hi
      R12 = -0x1;
      R8 = R8 + R12;
      R9 = R8 - R9;
.GLOBAL wr_sm_fi_330.;
wr_sm_fi_330.:
      DM(2, I2) = R9;                   // pos
      I12 = 0x83d19a;                        // return address - 1: wr_sm_ret_331. - 1
      JUMP 0x83ee1c;                         // -> wr_sm_sub_st_clock.
.GLOBAL wr_sm_ret_331.;
wr_sm_ret_331.:
      R9 = DM(0x2df700);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x254a60;
      R12 = R11 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      I4 = R0;                          // the slot's buffer
      R2 = DM(0x2df748);
      R6 = 0x20;
      R0 = DM(13, I2);                  // fmt
      R12 = 0x2;
      COMP(R0, R12);
      IF NE JUMP 0x83d1e4;                   // -> wr_sm_else_332.
      S2 = R2;
      S6 = R6;
      R12 = 0x2e5760;
      I0 = R12;
      I3 = R12;
      BIT SET MODE1 0xA00000;
      NOP;
      LCNTR = R6, DO wr_sm_hwend_333. UNTIL LCE;
      R1 = PASS R1, R0 = DM(I0, 2);
      F0 = F0 * F2;
.GLOBAL wr_sm_hwend_333.;
wr_sm_hwend_333.:
      R0 = PASS R0, DM(I3, 2) = R0;
      BIT CLR MODE1 0xA00000;
      NOP;
      R12 = 0x83d1e0;                        // return address - 1: wr_sm_split_back_334. - 1
      DM(0x2df7e8) = R12;
      JUMP 0x83d68c;                         // -> wr_sm_split.
.GLOBAL wr_sm_split_back_334.;
wr_sm_split_back_334.:
      JUMP 0x83d215;                         // -> wr_sm_fi_335.
.GLOBAL wr_sm_else_332.;
wr_sm_else_332.:
      R10 = I4;
      R9 = DM(0x2df79c);
      R9 = PASS R9;
      IF EQ JUMP 0x83d1f0;                   // -> wr_sm_else_336.
      R10 = 0x2e5400;
.GLOBAL wr_sm_else_336.;
wr_sm_else_336.:
      DM(0x2df744) = R10;
      I3 = R10;
      I0 = 0x2e5760;
      LCNTR = R6, DO wr_sm_hwend_337. UNTIL LCE;
      R0 = DM(I0, M6);
      R1 = DM(I0, M6);
      F0 = F0 + F1;
      F0 = F0 * F2;
.GLOBAL wr_sm_hwend_337.;
wr_sm_hwend_337.:
      DM(I3, M6) = F0;
      M4 = 0x1;
      R12 = 0x83d214;                        // return address - 1: wr_sm_tail_back_338. - 1
      DM(0x2df7e8) = R12;
      JUMP 0x83db43;                         // -> wr_sm_tail.
.GLOBAL wr_sm_tail_back_338.;
wr_sm_tail_back_338.:
.GLOBAL wr_sm_fi_335.;
wr_sm_fi_335.:
      R0 = 0x0;
      DM(28, I2) = R0;                  // fin
      R0 = DM(22, I2);                  // fade
      R0 = PASS R0;
      IF EQ JUMP 0x83d223;                   // -> wr_sm_else_339.
      R0 = 0x0;
      DM(0, I2) = R0;                   // on
.GLOBAL wr_sm_else_339.;
wr_sm_else_339.:
      JUMP 0x83dbdc;                         // -> wr_sm_fi_340.
.GLOBAL wr_sm_else_239.;
wr_sm_else_239.:
      R9 = DM(0x2df700);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x254a60;
      R12 = R11 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      I4 = R0;                          // the slot's buffer
      R0 = DM(0, I2);                   // on
      R0 = PASS R0;
      IF EQ JUMP 0x83d2b7;                   // -> wr_sm_else_341.
      R0 = 0x0;
      DM(22, I2) = R0;                  // fade
      R0 = 0x3f800000;                  // 1.0
      DM(23, I2) = R0;                  // fg
      R7 = DM(7, I2);                   // mode
      R12 = 0x3;
      COMP(R7, R12);
      IF NE JUMP 0x83d268;                   // -> wr_sm_else_342.
      R4 = DM(2, I2);                   // pos
      F4 = FLOAT R4, R5 = DM(3, I2);
      F4 = F4 + F5;
      R5 = DM(0x2df718);
      R12 = 0x42800000;                 // 64.0
      F5 = F5 * F12;
      F4 = F4 + F5, R6 = DM(5, I2);
      F6 = FLOAT R6;
      COMP(F4, F6);
      IF LT JUMP 0x83d268;                   // -> wr_sm_else_343.
      R0 = 0x1;
      DM(22, I2) = R0;                  // fade
.GLOBAL wr_sm_else_343.;
wr_sm_else_343.:
.GLOBAL wr_sm_else_342.;
wr_sm_else_342.:
      R7 = PASS R7;
      IF NE JUMP 0x83d286;                   // -> wr_sm_else_344.
      R4 = DM(2, I2);                   // pos
      F4 = FLOAT R4, R5 = DM(3, I2);
      F4 = F4 + F5;
      R5 = DM(0x2df718);
      R12 = 0x42800000;                 // 64.0
      F5 = F5 * F12;
      F4 = F4 - F5, R6 = DM(12, I2);
      F6 = FLOAT R6;
      COMP(F4, F6);
      IF GE JUMP 0x83d286;                   // -> wr_sm_else_345.
      R0 = 0x1;
      DM(22, I2) = R0;                  // fade
.GLOBAL wr_sm_else_345.;
wr_sm_else_345.:
.GLOBAL wr_sm_else_344.;
wr_sm_else_344.:
      R0 = DM(0x2df71c);
      R0 = PASS R0;
      IF EQ JUMP 0x83d291;                   // -> wr_sm_else_346.
      R0 = 0x1;
      DM(22, I2) = R0;                  // fade
.GLOBAL wr_sm_else_346.;
wr_sm_else_346.:
      R4 = DM(4, I2);                   // lo
      R0 = DM(7, I2);                   // mode
      R12 = 0x1;
      COMP(R0, R12);
      IF NE JUMP 0x83d29d;                   // -> wr_sm_else_347.
      R4 = DM(6, I2);                   // loop
.GLOBAL wr_sm_else_347.;
wr_sm_else_347.:
      R12 = 0x2;
      COMP(R0, R12);
      IF NE JUMP 0x83d2a5;                   // -> wr_sm_else_348.
      R4 = DM(6, I2);                   // loop
.GLOBAL wr_sm_else_348.;
wr_sm_else_348.:
      DM(0x2df730) = R4;
      R4 = DM(5, I2);                   // hi
      DM(0x2df734) = R4;
      R0 = DM(0x2df718);
      R12 = 0x3f000000;                 // 0.5
      F0 = F0 * F12;
      DM(0x2df718) = R0;
.GLOBAL wr_sm_else_341.;
wr_sm_else_341.:
      I0 = 0x2e0090;
      R1 = DM(0, I0);
      R0 = DM(0x2df738);
      F0 = F0 * F1, R9 = DM(31, I2);
      R9 = LSHIFT R9 BY 1;
      R9 = PASS R9;
      IF GE JUMP 0x83d2cd;                   // -> wr_sm_else_349.
      R12 = 0x41000000;                 // 8.0
      F0 = F0 * F12;
.GLOBAL wr_sm_else_349.;
wr_sm_else_349.:
      R9 = DM(31, I2);                  // sla
      R9 = PASS R9;
      IF GE JUMP 0x83d2df;                   // -> wr_sm_else_350.
      R12 = 0x8000;
      R9 = R9 AND R12;
      R9 = PASS R9;
      IF EQ JUMP 0x83d2df;                   // -> wr_sm_else_351.
      R12 = 0x417d953a;                 // 15.848932266235352
      F0 = F0 * F12;
.GLOBAL wr_sm_else_351.;
wr_sm_else_351.:
.GLOBAL wr_sm_else_350.;
wr_sm_else_350.:
      DM(0x2df748) = R0;
      R0 = 0x40000002;
      DM(0x2e009c) = R0;
      R0 = 0x0;
      R1 = DM(0x2df718);
      R12 = 0x40000000;                 // 2.0
      COMP(F1, F12);
      IF GE JUMP 0x83d2f6;                   // -> wr_sm_else_352.
      R0 = 0x1;
.GLOBAL wr_sm_else_352.;
wr_sm_else_352.:
      DM(0x2e0098) = R0;
      R9 = DM(0x2df700);
      R5 = LSHIFT R9 BY 5;
      R6 = LSHIFT R9 BY 4;
      R12 = PASS R5;
      R5 = R12 + R6;
      R12 = 0x2dfd80;
      R5 = R12 + R5;
      I5 = R5;
      R0 = DM(13, I2);                  // fmt
      R12 = 0x2;
      COMP(R0, R12);
      IF NE JUMP 0x83d7f2;                   // -> wr_sm_else_353.
      R13 = 0x0;
      R0 = DM(0, I2);                   // on
      R0 = PASS R0;
      IF NE JUMP 0x83d31e;                   // -> wr_sm_else_354.
      R13 = 0x1;
.GLOBAL wr_sm_else_354.;
wr_sm_else_354.:
      R0 = DM(3, I2);                   // frac
      R0 = PASS R0;
      IF GE JUMP 0x83d326;                   // -> wr_sm_else_355.
      R13 = 0x1;
.GLOBAL wr_sm_else_355.;
wr_sm_else_355.:
      R12 = 0x3f800000;
      COMP(R0, R12);
      IF LT JUMP 0x83d32f;                   // -> wr_sm_else_356.
      R13 = 0x1;
.GLOBAL wr_sm_else_356.;
wr_sm_else_356.:
      R0 = DM(0x2df718);
      R0 = PASS R0;
      IF GE JUMP 0x83d338;                   // -> wr_sm_else_357.
      R13 = 0x1;
.GLOBAL wr_sm_else_357.;
wr_sm_else_357.:
      R12 = 0x40820000;
      COMP(R0, R12);
      IF LT JUMP 0x83d341;                   // -> wr_sm_else_358.
      R13 = 0x1;
.GLOBAL wr_sm_else_358.;
wr_sm_else_358.:
      R12 = 0x42800000;                 // 64.0
      F1 = F0 * F12;
      R12 = 0x40000000;                 // 2.0
      F1 = F1 + F12;
      R1 = TRUNC F1, R9 = DM(2, I2);
      R14 = DM(0x2df730);
      R15 = DM(0x2df734);
      R10 = DM(5, I2);                  // hi
      R11 = DM(12, I2);                 // low
      R7 = DM(7, I2);                   // mode
      R12 = 0x2;
      COMP(R7, R12);
      IF LT JUMP 0x83d379;                   // -> wr_sm_else_359.
      COMP(R9, R14);
      IF GE JUMP 0x83d365;                   // -> wr_sm_else_360.
      R13 = 0x1;
.GLOBAL wr_sm_else_360.;
wr_sm_else_360.:
      R12 = 0x5;
      R12 = R12 + R9;
      R12 = R12 + R1;
      COMP(R12, R15);
      IF LT JUMP 0x83d36f;                   // -> wr_sm_else_361.
      R13 = 0x1;
.GLOBAL wr_sm_else_361.;
wr_sm_else_361.:
      COMP(R12, R10);
      IF LT JUMP 0x83d375;                   // -> wr_sm_else_362.
      R13 = 0x1;
.GLOBAL wr_sm_else_362.;
wr_sm_else_362.:
      R2 = PASS R9;
      JUMP 0x83d397;                         // -> wr_sm_fi_363.
.GLOBAL wr_sm_else_359.;
wr_sm_else_359.:
      COMP(R9, R15);
      IF LT JUMP 0x83d37f;                   // -> wr_sm_else_364.
      R13 = 0x1;
.GLOBAL wr_sm_else_364.;
wr_sm_else_364.:
      COMP(R9, R10);
      IF LT JUMP 0x83d385;                   // -> wr_sm_else_365.
      R13 = 0x1;
.GLOBAL wr_sm_else_365.;
wr_sm_else_365.:
      R12 = PASS R9;
      R12 = R12 - R1;
      COMP(R12, R11);
      IF GE JUMP 0x83d38d;                   // -> wr_sm_else_366.
      R13 = 0x1;
.GLOBAL wr_sm_else_366.;
wr_sm_else_366.:
      R3 = 0x5;
      R12 = R12 - R3;
      COMP(R12, R14);
      IF GE JUMP 0x83d396;                   // -> wr_sm_else_367.
      R13 = 0x1;
.GLOBAL wr_sm_else_367.;
wr_sm_else_367.:
      R2 = PASS R12;
.GLOBAL wr_sm_fi_363.;
wr_sm_fi_363.:
      R13 = PASS R13;
      IF EQ JUMP 0x83d3fa;                   // -> wr_sm_else_368.
      R13 = 0x0;
      R0 = DM(0, I2);                   // on
      R0 = PASS R0;
      IF NE JUMP 0x83d3a5;                   // -> wr_sm_else_369.
      R13 = 0x1;
.GLOBAL wr_sm_else_369.;
wr_sm_else_369.:
      R0 = DM(3, I2);                   // frac
      R0 = PASS R0;
      IF GE JUMP 0x83d3ad;                   // -> wr_sm_else_370.
      R13 = 0x1;
.GLOBAL wr_sm_else_370.;
wr_sm_else_370.:
      R12 = 0x3f800000;
      COMP(R0, R12);
      IF LT JUMP 0x83d3b6;                   // -> wr_sm_else_371.
      R13 = 0x1;
.GLOBAL wr_sm_else_371.;
wr_sm_else_371.:
      R0 = DM(0x2df718);
      R0 = PASS R0;
      IF GE JUMP 0x83d3bf;                   // -> wr_sm_else_372.
      R13 = 0x1;
.GLOBAL wr_sm_else_372.;
wr_sm_else_372.:
      R12 = 0x40820000;
      COMP(R0, R12);
      IF LT JUMP 0x83d3c8;                   // -> wr_sm_else_373.
      R13 = 0x1;
.GLOBAL wr_sm_else_373.;
wr_sm_else_373.:
      R12 = 0x42800000;                 // 64.0
      F1 = F0 * F12;
      R12 = 0x40000000;                 // 2.0
      F1 = F1 + F12;
      R1 = TRUNC F1, R7 = DM(7, I2);
      R12 = 0x2;
      COMP(R7, R12);
      IF EQ JUMP 0x83d3dc;                   // -> wr_sm_else_374.
      R13 = 0x1;
.GLOBAL wr_sm_else_374.;
wr_sm_else_374.:
      R2 = DM(2, I2);                   // pos
      R2 = PASS R2;
      IF GE JUMP 0x83d3e4;                   // -> wr_sm_else_375.
      R13 = 0x1;
.GLOBAL wr_sm_else_375.;
wr_sm_else_375.:
      R14 = DM(0x2df730);
      R15 = DM(0x2df734);
      COMP(R2, R15);
      IF LT JUMP 0x83d3f0;                   // -> wr_sm_else_376.
      R13 = 0x1;
.GLOBAL wr_sm_else_376.;
wr_sm_else_376.:
      R9 = R15 - R14;
      R12 = 0x10;
      COMP(R9, R12);
      IF GE JUMP 0x83d3fa;                   // -> wr_sm_else_377.
      R13 = 0x1;
.GLOBAL wr_sm_else_377.;
wr_sm_else_377.:
.GLOBAL wr_sm_else_368.;
wr_sm_else_368.:
      R13 = PASS R13;
      IF NE JUMP 0x83d4b3;                   // -> wr_sm_else_378.
      DM(0x2df744) = R2;
      R10 = DM(8, I2);                  // base
      R14 = DM(0x2df730);
      R15 = DM(0x2df734);
      I0 = 0x2e5860;
      R12 = 0x6;
      R3 = R12 + R1;
      R6 = -0x10000;
      R7 = -0x1f;
      R5 = 0x1;
      S5 = R5;
      S6 = R6;
      S7 = R7;
      R5 = 0x10000;
.GLOBAL wr_sm_piece_379.;
wr_sm_piece_379.:
      R11 = R15 - R2;
      R11 = MIN(R11, R3);
      R3 = R3 - R11;
      R12 = LSHIFT R2 BY 2;
      R12 = R12 + R10;
      I1 = R12;
      S11 = R11;
      BIT SET MODE1 0xA00000;
      NOP;
      R4 = DM(I1, M6);
      LCNTR = R11, DO wr_sm_hwend_380. UNTIL LCE;
      R0 = R4 * R5 (SSI), F4 = DM(I1, M6);
      R0 = R0 AND R6;
      F0 = FLOAT R0 BY R7;
.GLOBAL wr_sm_hwend_380.;
wr_sm_hwend_380.:
      R0 = PASS R0, DM(I0, 2) = R0;
      BIT CLR MODE1 0xA00000;
      NOP;
      R2 = PASS R14;
      R3 = PASS R3;
      IF NE JUMP 0x83d420;                   // -> wr_sm_piece_379.
      R9 = DM(2, I2);                   // pos
      R10 = DM(0x2df744);
      R7 = DM(7, I2);                   // mode
      R8 = -0x2;
      R12 = 0x2;
      COMP(R7, R12);
      IF LT JUMP 0x83d45e;                   // -> wr_sm_else_381.
      R12 = 0x5;
      R10 = R10 - R12;
      R8 = 0x2;
.GLOBAL wr_sm_else_381.;
wr_sm_else_381.:
      DM(0x2df744) = R10;
      R9 = R9 - R10;
      R9 = LSHIFT R9 BY 3;
      R10 = 0x2e5860;
      R9 = R9 + R10;
      I0 = R9;
      R10 = DM(3, I2);                  // frac
      R14 = DM(0x2df718);
      R12 = 0x2e5438;
      I3 = R12;
      M3 = 0x2;
      R2 = 0x40;
      I12 = 0x83d47e;                        // return address - 1: wr_sm_ret_382. - 1
      JUMP 0x83ee62;                         // -> wr_sm_sub_pair_kernel.
.GLOBAL wr_sm_ret_382.;
wr_sm_ret_382.:
      DM(3, I2) = R10;                  // frac
      R9 = I0;
      R10 = 0x2e5860;
      R9 = R9 - R10;
      R12 = -0x3;
      R9 = ASHIFT R9 BY R12;
      R10 = DM(0x2df744);
      R9 = R9 + R10, R7 = DM(7, I2);
      R12 = 0x2;
      COMP(R7, R12);
      IF LT JUMP 0x83d4ae;                   // -> wr_sm_else_383.
      R15 = DM(5, I2);                  // hi
      R14 = DM(6, I2);                  // loop
      R14 = R15 - R14;
      COMP(R9, R15);
      IF LT JUMP 0x83d4ae;                   // -> wr_sm_else_384.
.GLOBAL wr_sm_piece_385.;
wr_sm_piece_385.:
      R9 = R9 - R14;
      R12 = 0x0;
      COMP(R9, R15);
      IF LT JUMP 0x83d4aa;                   // -> wr_sm_else_386.
      R12 = 0x1;
.GLOBAL wr_sm_else_386.;
wr_sm_else_386.:
      R12 = PASS R12;
      IF NE JUMP 0x83d4a1;                   // -> wr_sm_piece_385.
.GLOBAL wr_sm_else_384.;
wr_sm_else_384.:
.GLOBAL wr_sm_else_383.;
wr_sm_else_383.:
      DM(2, I2) = R9;                   // pos
      JUMP 0x83d59d;                         // -> wr_sm_fi_387.
.GLOBAL wr_sm_else_378.;
wr_sm_else_378.:
      I3 = 0x2e5440;
      M3 = 0x0;
      R0 = 0x40;
      DM(0x2df704) = R0;
.GLOBAL wr_sm_loop_388.;
wr_sm_loop_388.:
      R0 = DM(0, I2);                   // on
      R0 = PASS R0;
      IF EQ JUMP 0x83d58f;                   // -> wr_sm_else_389.
      R9 = DM(2, I2);                   // pos
      R14 = DM(0x2df730);
      R15 = DM(0x2df734);
      R6 = R15 - R14, R0 = DM(7, I2);
      R12 = 0x2;
      COMP(R0, R12);
      IF GE JUMP 0x83d4de;                   // -> wr_sm_else_390.
      R12 = -0x5;
      R9 = R9 + R12;
      COMP(R9, R14);
      IF GE JUMP 0x83d4dc;                   // -> wr_sm_else_391.
      R9 = R9 + R6;
.GLOBAL wr_sm_else_391.;
wr_sm_else_391.:
      R9 = MAX(R9, R14);
.GLOBAL wr_sm_else_390.;
wr_sm_else_390.:
      R10 = DM(8, I2);                  // base
      I0 = 0x2e5860;
      R11 = 0x6;
.GLOBAL wr_sm_loop_392.;
wr_sm_loop_392.:
      R12 = LSHIFT R9 BY 2;
      R12 = R12 + R10;
      I1 = R12;
      R1 = DM(0, I1);
      R0 = LSHIFT R1 BY 16;
      R12 = -0x10000;
      R1 = R1 AND R12;
      R12 = -0x1f;
      F0 = FLOAT R0 BY R12;
      F1 = FLOAT R1 BY R12, DM(I0, M6) = F0;
      DM(I0, M6) = F1;
      R12 = 0x1;
      R9 = R9 + R12;
      COMP(R9, R15);
      IF LT JUMP 0x83d504;                   // -> wr_sm_else_393.
      R9 = R9 - R6;
.GLOBAL wr_sm_else_393.;
wr_sm_else_393.:
      R11 = R11 - 1;
      IF NE JUMP 0x83d4e5;                   // -> wr_sm_loop_392.
      R10 = DM(3, I2);                  // frac
      R14 = DM(0x2df718);
      R9 = 0x2e5888;
      I0 = R9;
      R8 = 0x2;
      R2 = 0x1;
      I12 = 0x83d51b;                        // return address - 1: wr_sm_ret_394. - 1
      JUMP 0x83ee62;                         // -> wr_sm_sub_pair_kernel.
.GLOBAL wr_sm_ret_394.;
wr_sm_ret_394.:
      R2 = PASS R2, R1 = DM(I3, 2);
      R2 = DM(3, I2);                   // frac
      R3 = DM(0x2df718);
      F2 = F2 + F3;
      R5 = TRUNC F2;
      F6 = FLOAT R5;
      F2 = F2 - F6;
      DM(3, I2) = R2;                   // frac
      R9 = DM(2, I2);                   // pos
      R7 = DM(7, I2);                   // mode
      R12 = 0x2;
      COMP(R7, R12);
      IF LT JUMP 0x83d563;                   // -> wr_sm_else_395.
      R12 = PASS R9;
      R9 = R12 + R5, R10 = DM(5, I2);
      COMP(R9, R10);
      IF LT JUMP 0x83d55e;                   // -> wr_sm_else_396.
      R7 = DM(7, I2);                   // mode
      R12 = 0x2;
      COMP(R7, R12);
      IF NE JUMP 0x83d557;                   // -> wr_sm_else_397.
      R12 = PASS R9;
      R9 = R12 - R10, R11 = DM(6, I2);
      R12 = PASS R11;
      R9 = R12 + R9;
      R12 = -0x1;
      R12 = R12 + R10;
      R9 = MIN(R9, R12);
      DM(2, I2) = R9;                   // pos
      JUMP 0x83d55b;                         // -> wr_sm_fi_398.
.GLOBAL wr_sm_else_397.;
wr_sm_else_397.:
      R0 = 0x0;
      DM(0, I2) = R0;                   // on
.GLOBAL wr_sm_fi_398.;
wr_sm_fi_398.:
      JUMP 0x83d560;                         // -> wr_sm_fi_399.
.GLOBAL wr_sm_else_396.;
wr_sm_else_396.:
      DM(2, I2) = R9;                   // pos
.GLOBAL wr_sm_fi_399.;
wr_sm_fi_399.:
      JUMP 0x83d58c;                         // -> wr_sm_fi_400.
.GLOBAL wr_sm_else_395.;
wr_sm_else_395.:
      R12 = PASS R9;
      R9 = R12 - R5, R10 = DM(12, I2);
      COMP(R9, R10);
      IF GE JUMP 0x83d58a;                   // -> wr_sm_else_401.
      R7 = DM(7, I2);                   // mode
      R12 = 0x1;
      COMP(R7, R12);
      IF NE JUMP 0x83d583;                   // -> wr_sm_else_402.
      R12 = PASS R10;
      R9 = R12 - R9, R11 = DM(5, I2);
      R12 = -0x1;
      R12 = R12 + R11;
      R9 = R12 - R9;
      R9 = MAX(R9, R10);
      DM(2, I2) = R9;                   // pos
      JUMP 0x83d587;                         // -> wr_sm_fi_403.
.GLOBAL wr_sm_else_402.;
wr_sm_else_402.:
      R0 = 0x0;
      DM(0, I2) = R0;                   // on
.GLOBAL wr_sm_fi_403.;
wr_sm_fi_403.:
      JUMP 0x83d58c;                         // -> wr_sm_fi_404.
.GLOBAL wr_sm_else_401.;
wr_sm_else_401.:
      DM(2, I2) = R9;                   // pos
.GLOBAL wr_sm_fi_404.;
wr_sm_fi_404.:
.GLOBAL wr_sm_fi_400.;
wr_sm_fi_400.:
      JUMP 0x83d593;                         // -> wr_sm_fi_405.
.GLOBAL wr_sm_else_389.;
wr_sm_else_389.:
      R0 = 0x0;
      DM(I3, M6) = F0;
      DM(I3, M6) = F0;
.GLOBAL wr_sm_fi_405.;
wr_sm_fi_405.:
      R0 = DM(0x2df704);
      R0 = R0 - 1;
      DM(0x2df704) = R0;
      IF NE JUMP 0x83d4bd;                   // -> wr_sm_loop_388.
.GLOBAL wr_sm_fi_387.;
wr_sm_fi_387.:
      I0 = 0x2e5400;
      I1 = 0x2e5640;
      I12 = 0x83d5a8;                        // return address - 1: wr_sm_ret_406. - 1
      JUMP 0x83eee1;                         // -> wr_sm_sub_pair__before.
.GLOBAL wr_sm_ret_406.;
wr_sm_ret_406.:
      I0 = 0x2e5404;
      I1 = 0x2e5644;
      R12 = I5;
      R13 = 0x1fe04b80;
      R12 = R12 + R13;
      I5 = R12;
      I12 = 0x83d5bc;                        // return address - 1: wr_sm_ret_407. - 1
      JUMP 0x83eee1;                         // -> wr_sm_sub_pair__before.
.GLOBAL wr_sm_ret_407.;
wr_sm_ret_407.:
      R9 = DM(0x2df700);
      R5 = LSHIFT R9 BY 5;
      R6 = LSHIFT R9 BY 4;
      R12 = PASS R5;
      R5 = R12 + R6;
      R12 = 0x2dfd80;
      R5 = R12 + R5;
      I5 = R5;
      I1 = 0x2e0080;
      R1 = DM(0, I1);
      R5 = DM(1, I1);
      R4 = DM(2, I1);
      R0 = DM(3, I1);
      R2 = DM(0x2df748);
      R12 = 0x3f000000;                 // 0.5
      F2 = F2 * F12;
      R12 = I2;
      DM(0x2e5860) = R12;
      I0 = 0x2e5400;
      I2 = 0x2e5640;
      R12 = 0x2e5760;
      I3 = R12;
      M3 = 0x2;
      M4 = 0x4;
      R6 = 0x20;
      S0 = R0;
      S1 = R1;
      S2 = R2;
      S4 = R4;
      S5 = R5;
      S6 = R6;
      BIT SET MODE1 0xA00000;
      NOP;
      F3 = DM(12, I0);
      F9 = F3 * F4, F7 = DM(16, I0);
      F14 = F7 * F0, F3 = DM(8, I0);
      F11 = DM(I0, M4);
      F10 = F3 * F5, F12 = F9 + F14, F7 = DM(0, I0);
      F3 = DM(4, I2);
      F9 = DM(6, I2);
      F12 = F1 * F7, F8 = F10 + F12, F7 = DM(I2, M3);
      F14 = F3 * F5;
      F12 = F8 + F12, F3 = DM(0, I2);
      F13 = F9 * F1, F15 = DM(-2, I0);
      F12 = F3 * F4, F8 = F11 + F12;
      LCNTR = R6, DO wr_sm_hwend_408. UNTIL LCE;
      F13 = F0 * F7, F8 = F8 - F13, F3 = DM(12, I0);
      F9 = F3 * F4, F8 = F8 - F14, F7 = DM(16, I0);
      F14 = F7 * F0, F3 = DM(8, I0);
      F8 = F8 - F12, F11 = DM(I0, M4);
      F10 = F3 * F5, F12 = F9 + F14, F7 = DM(0, I0);
      F9 = F8 - F13, F3 = DM(4, I2);
      F12 = F1 * F7, F8 = F10 + F12, F7 = DM(I2, M3);
      F14 = F3 * F5, F6 = F9 + F15, DM(4, I2) = F9;
      F8 = F2 * F6, F12 = F8 + F12, F3 = DM(0, I2);
      F13 = F9 * F1, F15 = DM(-2, I0);
.GLOBAL wr_sm_hwend_408.;
wr_sm_hwend_408.:
      F12 = F3 * F4, F8 = F11 + F12, DM(I3, M3) = F8;
      BIT CLR MODE1 0xA00000;
      NOP;
      R12 = DM(0x2e5860);
      I2 = R12;
      I0 = 0x2e5638;
      I1 = 0x2e5758;
      I12 = 0x83d65e;                        // return address - 1: wr_sm_ret_409. - 1
      JUMP 0x83eefe;                         // -> wr_sm_sub_pair__after.
.GLOBAL wr_sm_ret_409.;
wr_sm_ret_409.:
      I0 = 0x2e563c;
      I1 = 0x2e575c;
      R12 = I5;
      R13 = 0x1fe04b80;
      R12 = R12 + R13;
      I5 = R12;
      I12 = 0x83d672;                        // return address - 1: wr_sm_ret_410. - 1
      JUMP 0x83eefe;                         // -> wr_sm_sub_pair__after.
.GLOBAL wr_sm_ret_410.;
wr_sm_ret_410.:
      R9 = DM(0x2df700);
      R5 = LSHIFT R9 BY 5;
      R6 = LSHIFT R9 BY 4;
      R12 = PASS R5;
      R5 = R12 + R6;
      R12 = 0x2dfd80;
      R5 = R12 + R5;
      I5 = R5;
      R12 = 0x83d7ee;                        // return address - 1: wr_sm_split_back_411. - 1
      DM(0x2df7e8) = R12;
.GLOBAL wr_sm_split.;
wr_sm_split.:
      R8 = 0x0;
      R0 = DM(0x2df700);
      R1 = LSHIFT R0 BY -1;
      R1 = LSHIFT R1 BY 2;
      R12 = 0x257898;
      R12 = R12 + R1;
      I1 = R12;
      R9 = DM(0, I1);
      R12 = 0x1;
      R1 = R0 AND R12;
      R1 = PASS R1;
      IF EQ JUMP 0x83d6aa;                   // -> wr_sm_else_412.
      R9 = LSHIFT R9 BY -16;
.GLOBAL wr_sm_else_412.;
wr_sm_else_412.:
      R12 = 0xffff;
      R9 = R9 AND R12;
      R12 = 0xf;
      COMP(R9, R12);
      IF GT JUMP 0x83d6f3;                   // -> wr_sm_else_413.
      R12 = 0x31a880;
      R9 = LSHIFT R9 BY 2;
      R12 = R12 + R9;
      I1 = R12;
      R0 = DM(0, I1);
      R0 = PASS R0;
      IF NE JUMP 0x83d6f3;                   // -> wr_sm_else_414.
      R0 = DM(0x2df700);
      R1 = LSHIFT R0 BY -1;
      R1 = LSHIFT R1 BY 2;
      R12 = 0x25c540;
      R12 = R12 + R1;
      I1 = R12;
      R9 = DM(0, I1);
      R12 = 0x1;
      R1 = R0 AND R12;
      R1 = PASS R1;
      IF EQ JUMP 0x83d6df;                   // -> wr_sm_else_415.
      R9 = LSHIFT R9 BY -16;
.GLOBAL wr_sm_else_415.;
wr_sm_else_415.:
      R12 = 0xffff;
      R9 = R9 AND R12;
      R8 = 0x1;
      R12 = 0x7;
      R13 = 0xb;
      COMP(R9, R12);
      IF LT JUMP 0x83d6f3;                   // -> wr_sm_else_416.
      COMP(R9, R13);
      IF GT JUMP 0x83d6f3;                   // -> wr_sm_else_417.
      R8 = 0x0;
.GLOBAL wr_sm_else_417.;
wr_sm_else_417.:
.GLOBAL wr_sm_else_416.;
wr_sm_else_416.:
.GLOBAL wr_sm_else_414.;
wr_sm_else_414.:
.GLOBAL wr_sm_else_413.;
wr_sm_else_413.:
      R1 = 0x1;
      R12 = DM(0x2df700);
      R1 = LSHIFT R1 BY R12;
      R0 = DM(0x301c80);
      R2 = R0 AND R1;
      R8 = R8 OR R2;
      R8 = PASS R8;
      IF EQ JUMP 0x83d72e;                   // -> wr_sm_else_418.
      R0 = R0 OR R1;
      DM(0x301c80) = R0;
      R9 = DM(0x2df700);
      R9 = LSHIFT R9 BY 7;
      R12 = 0x200e8800;
      R12 = R12 + R9;
      I3 = R12;
      R9 = DM(0x2df79c);
      R9 = PASS R9;
      IF EQ JUMP 0x83d72b;                   // -> wr_sm_else_419.
      R2 = PASS R2;
      IF NE JUMP 0x83d72b;                   // -> wr_sm_else_420.
      R12 = I4;
      I0 = R12;
      R11 = 0x20;
.GLOBAL wr_sm_loop_421.;
wr_sm_loop_421.:
      R0 = DM(I0, M6);
      DM(I3, M6) = F0;
      R11 = R11 - 1;
      IF NE JUMP 0x83d725;                   // -> wr_sm_loop_421.
.GLOBAL wr_sm_else_420.;
wr_sm_else_420.:
.GLOBAL wr_sm_else_419.;
wr_sm_else_419.:
      JUMP 0x83d744;                         // -> wr_sm_fi_422.
.GLOBAL wr_sm_else_418.;
wr_sm_else_418.:
      R12 = 0x2e5760;
      I0 = R12;
      I3 = R12;
      R10 = 0x3f000000;                 // 0.5
      R9 = 0x20;
.GLOBAL wr_sm_loop_423.;
wr_sm_loop_423.:
      R0 = DM(I0, M6);
      R1 = DM(I0, M6);
      F0 = F0 + F1;
      F0 = F0 * F10;
      DM(I3, M6) = F0;
      DM(I3, M6) = F0;
      R9 = R9 - 1;
      IF NE JUMP 0x83d73a;                   // -> wr_sm_loop_423.
.GLOBAL wr_sm_fi_422.;
wr_sm_fi_422.:
      R9 = DM(0x2df700);
      R9 = LSHIFT R9 BY 7;
      R12 = 0x200e8800;
      R12 = R12 + R9;
      I3 = R12;
      I0 = 0x2e5760;
      R9 = DM(28, I2);                  // fin
      R10 = DM(22, I2);                 // fade
      R9 = R9 OR R10;
      R9 = PASS R9;
      IF EQ JUMP 0x83d7b2;                   // -> wr_sm_else_424.
      R9 = DM(22, I2);                  // fade
      R9 = PASS R9;
      IF EQ JUMP 0x83d77d;                   // -> wr_sm_else_425.
      R12 = 0x2e5760;
      I0 = R12;
      I3 = R12;
      R10 = DM(23, I2);                 // fg
      R4 = PASS R10;
      R13 = -0x42fbdef8;                // -0.032258063554763794
      R2 = 0x10;
      I12 = 0x83d776;                        // return address - 1: wr_sm_ret_426. - 1
      JUMP 0x83ef18;                         // -> wr_sm_sub_pair_ramp.
.GLOBAL wr_sm_ret_426.;
wr_sm_ret_426.:
      R12 = 0x0;                        // 0.0
      F10 = MAX(F10, F12);
      DM(23, I2) = R10;                 // fg
.GLOBAL wr_sm_else_425.;
wr_sm_else_425.:
      R9 = DM(28, I2);                  // fin
      R9 = PASS R9;
      IF EQ JUMP 0x83d79f;                   // -> wr_sm_else_427.
      R12 = 0x2e5760;
      I0 = R12;
      I3 = R12;
      R10 = DM(29, I2);                 // fig
      R4 = PASS R10;
      R13 = 0x3d042108;                 // 0.032258063554763794
      R2 = 0x10;
      I12 = 0x83d797;                        // return address - 1: wr_sm_ret_428. - 1
      JUMP 0x83ef18;                         // -> wr_sm_sub_pair_ramp.
.GLOBAL wr_sm_ret_428.;
wr_sm_ret_428.:
      R12 = 0x3f800000;                 // 1.0
      F10 = MIN(F10, F12);
      DM(29, I2) = R10;                 // fig
.GLOBAL wr_sm_else_427.;
wr_sm_else_427.:
      R12 = 0x2e5760;
      I0 = R12;
      I3 = R12;
      R9 = DM(0x2df700);
      R9 = LSHIFT R9 BY 7;
      R12 = 0x200e8800;
      R12 = R12 + R9;
      I3 = R12;
.GLOBAL wr_sm_else_424.;
wr_sm_else_424.:
      R9 = DM(0x2df79c);
      R9 = PASS R9;
      IF NE JUMP 0x83d7cd;                   // -> wr_sm_else_429.
      R12 = 0x20;
      LCNTR = R12, DO wr_sm_hwend_430. UNTIL LCE;
      R0 = DM(I0, M6);
      R1 = DM(I0, M6);
      DM(I4, M6) = F0;
.GLOBAL wr_sm_hwend_430.;
wr_sm_hwend_430.:
      DM(I3, M6) = F1;
      JUMP 0x83d7e7;                         // -> wr_sm_fi_431.
.GLOBAL wr_sm_else_429.;
wr_sm_else_429.:
      R2 = 0x20;
      LCNTR = R2, DO wr_sm_hwend_432. UNTIL LCE;
      R0 = DM(I0, M6);
      R12 = DM(0, I4);
      F8 = F0 + F12, F1 = DM(I0, M6);
      R13 = DM(0, I3);
      F9 = F1 + F13;
      DM(I4, M6) = F8;
.GLOBAL wr_sm_hwend_432.;
wr_sm_hwend_432.:
      DM(I3, M6) = F9;
.GLOBAL wr_sm_fi_431.;
wr_sm_fi_431.:
      R12 = DM(0x2df7e8);
      I12 = R12;
      JUMP (M14, I12);
      NOP;
.GLOBAL wr_sm_split_back_411.;
wr_sm_split_back_411.:
      JUMP 0x83dbce;                         // -> wr_sm_fi_433.
.GLOBAL wr_sm_else_353.;
wr_sm_else_353.:
      R13 = 0x0;
      R0 = DM(0, I2);                   // on
      R0 = PASS R0;
      IF NE JUMP 0x83d7fc;                   // -> wr_sm_else_434.
      R13 = 0x1;
.GLOBAL wr_sm_else_434.;
wr_sm_else_434.:
      R0 = DM(3, I2);                   // frac
      R0 = PASS R0;
      IF GE JUMP 0x83d804;                   // -> wr_sm_else_435.
      R13 = 0x1;
.GLOBAL wr_sm_else_435.;
wr_sm_else_435.:
      R12 = 0x3f800000;
      COMP(R0, R12);
      IF LT JUMP 0x83d80d;                   // -> wr_sm_else_436.
      R13 = 0x1;
.GLOBAL wr_sm_else_436.;
wr_sm_else_436.:
      R0 = DM(0x2df718);
      R0 = PASS R0;
      IF GE JUMP 0x83d816;                   // -> wr_sm_else_437.
      R13 = 0x1;
.GLOBAL wr_sm_else_437.;
wr_sm_else_437.:
      R12 = 0x412b8000;
      COMP(R0, R12);
      IF LT JUMP 0x83d81f;                   // -> wr_sm_else_438.
      R13 = 0x1;
.GLOBAL wr_sm_else_438.;
wr_sm_else_438.:
      R12 = 0x42800000;                 // 64.0
      F1 = F0 * F12;
      R12 = 0x40000000;                 // 2.0
      F1 = F1 + F12;
      R1 = TRUNC F1, R9 = DM(2, I2);
      R14 = DM(0x2df730);
      R15 = DM(0x2df734);
      R10 = DM(5, I2);                  // hi
      R11 = DM(12, I2);                 // low
      R7 = DM(7, I2);                   // mode
      R12 = 0x2;
      COMP(R7, R12);
      IF LT JUMP 0x83d857;                   // -> wr_sm_else_439.
      COMP(R9, R14);
      IF GE JUMP 0x83d843;                   // -> wr_sm_else_440.
      R13 = 0x1;
.GLOBAL wr_sm_else_440.;
wr_sm_else_440.:
      R12 = 0x5;
      R12 = R12 + R9;
      R12 = R12 + R1;
      COMP(R12, R15);
      IF LT JUMP 0x83d84d;                   // -> wr_sm_else_441.
      R13 = 0x1;
.GLOBAL wr_sm_else_441.;
wr_sm_else_441.:
      COMP(R12, R10);
      IF LT JUMP 0x83d853;                   // -> wr_sm_else_442.
      R13 = 0x1;
.GLOBAL wr_sm_else_442.;
wr_sm_else_442.:
      R2 = PASS R9;
      JUMP 0x83d875;                         // -> wr_sm_fi_443.
.GLOBAL wr_sm_else_439.;
wr_sm_else_439.:
      COMP(R9, R15);
      IF LT JUMP 0x83d85d;                   // -> wr_sm_else_444.
      R13 = 0x1;
.GLOBAL wr_sm_else_444.;
wr_sm_else_444.:
      COMP(R9, R10);
      IF LT JUMP 0x83d863;                   // -> wr_sm_else_445.
      R13 = 0x1;
.GLOBAL wr_sm_else_445.;
wr_sm_else_445.:
      R12 = PASS R9;
      R12 = R12 - R1;
      COMP(R12, R11);
      IF GE JUMP 0x83d86b;                   // -> wr_sm_else_446.
      R13 = 0x1;
.GLOBAL wr_sm_else_446.;
wr_sm_else_446.:
      R3 = 0x5;
      R12 = R12 - R3;
      COMP(R12, R14);
      IF GE JUMP 0x83d874;                   // -> wr_sm_else_447.
      R13 = 0x1;
.GLOBAL wr_sm_else_447.;
wr_sm_else_447.:
      R2 = PASS R12;
.GLOBAL wr_sm_fi_443.;
wr_sm_fi_443.:
      R13 = PASS R13;
      IF EQ JUMP 0x83d8d8;                   // -> wr_sm_else_448.
      R13 = 0x0;
      R0 = DM(0, I2);                   // on
      R0 = PASS R0;
      IF NE JUMP 0x83d883;                   // -> wr_sm_else_449.
      R13 = 0x1;
.GLOBAL wr_sm_else_449.;
wr_sm_else_449.:
      R0 = DM(3, I2);                   // frac
      R0 = PASS R0;
      IF GE JUMP 0x83d88b;                   // -> wr_sm_else_450.
      R13 = 0x1;
.GLOBAL wr_sm_else_450.;
wr_sm_else_450.:
      R12 = 0x3f800000;
      COMP(R0, R12);
      IF LT JUMP 0x83d894;                   // -> wr_sm_else_451.
      R13 = 0x1;
.GLOBAL wr_sm_else_451.;
wr_sm_else_451.:
      R0 = DM(0x2df718);
      R0 = PASS R0;
      IF GE JUMP 0x83d89d;                   // -> wr_sm_else_452.
      R13 = 0x1;
.GLOBAL wr_sm_else_452.;
wr_sm_else_452.:
      R12 = 0x412b8000;
      COMP(R0, R12);
      IF LT JUMP 0x83d8a6;                   // -> wr_sm_else_453.
      R13 = 0x1;
.GLOBAL wr_sm_else_453.;
wr_sm_else_453.:
      R12 = 0x42800000;                 // 64.0
      F1 = F0 * F12;
      R12 = 0x40000000;                 // 2.0
      F1 = F1 + F12;
      R1 = TRUNC F1, R7 = DM(7, I2);
      R12 = 0x2;
      COMP(R7, R12);
      IF EQ JUMP 0x83d8ba;                   // -> wr_sm_else_454.
      R13 = 0x1;
.GLOBAL wr_sm_else_454.;
wr_sm_else_454.:
      R2 = DM(2, I2);                   // pos
      R2 = PASS R2;
      IF GE JUMP 0x83d8c2;                   // -> wr_sm_else_455.
      R13 = 0x1;
.GLOBAL wr_sm_else_455.;
wr_sm_else_455.:
      R14 = DM(0x2df730);
      R15 = DM(0x2df734);
      COMP(R2, R15);
      IF LT JUMP 0x83d8ce;                   // -> wr_sm_else_456.
      R13 = 0x1;
.GLOBAL wr_sm_else_456.;
wr_sm_else_456.:
      R9 = R15 - R14;
      R12 = 0x10;
      COMP(R9, R12);
      IF GE JUMP 0x83d8d8;                   // -> wr_sm_else_457.
      R13 = 0x1;
.GLOBAL wr_sm_else_457.;
wr_sm_else_457.:
.GLOBAL wr_sm_else_448.;
wr_sm_else_448.:
      R13 = PASS R13;
      IF NE JUMP 0x83da22;                   // -> wr_sm_else_458.
      DM(0x2df744) = R2;
      R10 = DM(8, I2);                  // base
      R14 = DM(0x2df730);
      R15 = DM(0x2df734);
      I0 = 0x2e55c0;
      R12 = 0x6;
      R3 = R12 + R1;
      R5 = 0x10000;
      R6 = -0x10000;
      R7 = -0x1f;
.GLOBAL wr_sm_piece_459.;
wr_sm_piece_459.:
      R11 = R15 - R2;
      R11 = MIN(R11, R3);
      R3 = R3 - R11, R8 = DM(13, I2);
      R8 = PASS R8;
      IF EQ JUMP 0x83d952;                   // -> wr_sm_else_460.
      R12 = LSHIFT R2 BY 1;
      R12 = R10 + R12;
      R8 = 0x2;
      R9 = R12 AND R8;
      R8 = -0x4;
      R12 = R12 AND R8;
      I1 = R12;
      R13 = I0;
      DM(0x2df740) = R13;
      R8 = LSHIFT R11 BY 2;
      R8 = R13 + R8;
      DM(0x2df73c) = R8;
      R8 = LSHIFT R9 BY 1;
      R13 = R13 - R8;
      R8 = 0x4;
      R4 = R13 - R8;
      R9 = LSHIFT R9 BY -1;
      R9 = R9 + R11;
      R9 = R9 + 1;
      R12 = LSHIFT R9 BY -1;
      R13 = DM(-1, I0);
      I0 = R4;
      F9 = DM(0, I0);
      R4 = DM(I1, M6);
      LCNTR = R12, DO wr_sm_hwend_461. UNTIL LCE;
      R0 = R4 * R5 (SSI), DM(I0, M6) = F9;
      R8 = R4 AND R6, R4 = DM(I1, M6);
      F0 = FLOAT R0 BY R7;
.GLOBAL wr_sm_hwend_461.;
wr_sm_hwend_461.:
      F9 = FLOAT R8 BY R7, DM(I0, M6) = F0;
      DM(I0, M6) = F9;
      R9 = DM(0x2df740);
      I0 = R9;
      DM(-1, I0) = R13;
      R8 = DM(0x2df73c);
      I0 = R8;
      JUMP 0x83d95f;                         // -> wr_sm_fi_462.
.GLOBAL wr_sm_else_460.;
wr_sm_else_460.:
      R12 = LSHIFT R2 BY 2;
      R12 = R10 + R12;
      I1 = R12;
.GLOBAL wr_sm_loop_463.;
wr_sm_loop_463.:
      R0 = DM(I1, M6);
      DM(I0, M6) = F0;
      R11 = R11 - 1;
      IF NE JUMP 0x83d959;                   // -> wr_sm_loop_463.
.GLOBAL wr_sm_fi_462.;
wr_sm_fi_462.:
      R2 = PASS R14;
      R3 = PASS R3;
      IF NE JUMP 0x83d8f6;                   // -> wr_sm_piece_459.
      R9 = DM(2, I2);                   // pos
      R10 = DM(0x2df744);
      R7 = DM(7, I2);                   // mode
      R8 = -0x1;
      R12 = 0x2;
      COMP(R7, R12);
      IF LT JUMP 0x83d978;                   // -> wr_sm_else_464.
      R12 = 0x5;
      R10 = R10 - R12;
      R8 = 0x1;
.GLOBAL wr_sm_else_464.;
wr_sm_else_464.:
      DM(0x2df744) = R10;
      R9 = R9 - R10;
      R9 = LSHIFT R9 BY 2;
      R10 = 0x2e55c0;
      R9 = R9 + R10;
      I0 = R9;
      R10 = DM(3, I2);                  // frac
      R14 = DM(0x2df718);
      I3 = 0x2e541c;
      R9 = 0x43800000;
      R5 = 0x18;
      R13 = 0x300000;
      R4 = 0x47000000;
      R15 = -0xf;
      R0 = 0x38000000;
      R2 = 0x40;
      F7 = F10 * F9;
      R7 = TRUNC F7;
      R7 = R7 * R5 (SSI);
      R6 = R13 + R7;
      I1 = R6;
      LCNTR = R2, DO wr_sm_hwend_465. UNTIL LCE;
      F11 = F2 * F4, F10 = F10 + F14, F6 = DM(-3, I0);
      R7 = TRUNC F10, F1 = DM(-4, I0);
      R12 = R7 * R8 (SSI), F3 = DM(-5, I0);
      F12 = FLOAT R7, M4 = R12;
      R11 = TRUNC F11, F7 = DM(I1, M6);
      F12 = F3 * F7, F10 = F10 - F12, F7 = DM(I1, M6);
      F11 = F1 * F7, F1 = FLOAT R11 BY R15, F3 = DM(I1, M6);
      F7 = F10 * F9;
      F12 = F3 * F6, F11 = F11 + F12, F3 = DM(I1, M6);
      R7 = TRUNC F7, F6 = DM(-2, I0);
      F11 = F3 * F6, F12 = F11 + F12, F3 = DM(-1, I0);
      R7 = R7 * R5 (SSI), F6 = DM(I1, M6);
      F11 = F3 * F6, F12 = F11 + F12, F3 = DM(I0, M4);
      R6 = R13 + R7, F7 = DM(I1, M6);
      F12 = F3 * F7, F11 = F11 + F12;
      F7 = F2 - F1, I1 = R6;
      IF LT F1 = F1 - F0;
.GLOBAL wr_sm_hwend_465.;
wr_sm_hwend_465.:
      F2 = F11 + F12, DM(I3, M6) = F1;
      F11 = F2 * F4;
      R11 = TRUNC F11;
      F1 = FLOAT R11 BY R15;
      F7 = F2 - F1;
      IF LT F1 = F1 - F0;
      DM(I3, M6) = F1;
      DM(3, I2) = R10;                  // frac
      R9 = I0;
      R10 = 0x2e55c0;
      R9 = R9 - R10;
      R12 = -0x2;
      R9 = ASHIFT R9 BY R12;
      R10 = DM(0x2df744);
      R9 = R9 + R10, R7 = DM(7, I2);
      R12 = 0x2;
      COMP(R7, R12);
      IF LT JUMP 0x83da1d;                   // -> wr_sm_else_466.
      R15 = DM(5, I2);                  // hi
      R14 = DM(6, I2);                  // loop
      R14 = R15 - R14;
      COMP(R9, R15);
      IF LT JUMP 0x83da1d;                   // -> wr_sm_else_467.
.GLOBAL wr_sm_piece_468.;
wr_sm_piece_468.:
      R9 = R9 - R14;
      R12 = 0x0;
      COMP(R9, R15);
      IF LT JUMP 0x83da19;                   // -> wr_sm_else_469.
      R12 = 0x1;
.GLOBAL wr_sm_else_469.;
wr_sm_else_469.:
      R12 = PASS R12;
      IF NE JUMP 0x83da10;                   // -> wr_sm_piece_468.
.GLOBAL wr_sm_else_467.;
wr_sm_else_467.:
.GLOBAL wr_sm_else_466.;
wr_sm_else_466.:
      DM(2, I2) = R9;                   // pos
      JUMP 0x83dab4;                         // -> wr_sm_fi_470.
.GLOBAL wr_sm_else_458.;
wr_sm_else_458.:
      I0 = 0x2e5420;
      R0 = 0x40;
      DM(0x2df704) = R0;
.GLOBAL wr_sm_loop_471.;
wr_sm_loop_471.:
      R0 = DM(0, I2);                   // on
      R0 = PASS R0;
      IF EQ JUMP 0x83daa7;                   // -> wr_sm_else_472.
      I12 = 0x83da35;                        // return address - 1: wr_sm_ret_473. - 1
      JUMP 0x83ef3e;                         // -> wr_sm_sub_tick.
.GLOBAL wr_sm_ret_473.;
wr_sm_ret_473.:
      DM(I0, M6) = F7;
      R2 = DM(3, I2);                   // frac
      R3 = DM(0x2df718);
      F2 = F2 + F3;
      R5 = TRUNC F2;
      F6 = FLOAT R5;
      F2 = F2 - F6;
      DM(3, I2) = R2;                   // frac
      R9 = DM(2, I2);                   // pos
      R7 = DM(7, I2);                   // mode
      R12 = 0x2;
      COMP(R7, R12);
      IF LT JUMP 0x83da7b;                   // -> wr_sm_else_474.
      R12 = PASS R9;
      R9 = R12 + R5, R10 = DM(5, I2);
      COMP(R9, R10);
      IF LT JUMP 0x83da76;                   // -> wr_sm_else_475.
      R7 = DM(7, I2);                   // mode
      R12 = 0x2;
      COMP(R7, R12);
      IF NE JUMP 0x83da6f;                   // -> wr_sm_else_476.
      R12 = PASS R9;
      R9 = R12 - R10, R11 = DM(6, I2);
      R12 = PASS R11;
      R9 = R12 + R9;
      R12 = -0x1;
      R12 = R12 + R10;
      R9 = MIN(R9, R12);
      DM(2, I2) = R9;                   // pos
      JUMP 0x83da73;                         // -> wr_sm_fi_477.
.GLOBAL wr_sm_else_476.;
wr_sm_else_476.:
      R0 = 0x0;
      DM(0, I2) = R0;                   // on
.GLOBAL wr_sm_fi_477.;
wr_sm_fi_477.:
      JUMP 0x83da78;                         // -> wr_sm_fi_478.
.GLOBAL wr_sm_else_475.;
wr_sm_else_475.:
      DM(2, I2) = R9;                   // pos
.GLOBAL wr_sm_fi_478.;
wr_sm_fi_478.:
      JUMP 0x83daa4;                         // -> wr_sm_fi_479.
.GLOBAL wr_sm_else_474.;
wr_sm_else_474.:
      R12 = PASS R9;
      R9 = R12 - R5, R10 = DM(12, I2);
      COMP(R9, R10);
      IF GE JUMP 0x83daa2;                   // -> wr_sm_else_480.
      R7 = DM(7, I2);                   // mode
      R12 = 0x1;
      COMP(R7, R12);
      IF NE JUMP 0x83da9b;                   // -> wr_sm_else_481.
      R12 = PASS R10;
      R9 = R12 - R9, R11 = DM(5, I2);
      R12 = -0x1;
      R12 = R12 + R11;
      R9 = R12 - R9;
      R9 = MAX(R9, R10);
      DM(2, I2) = R9;                   // pos
      JUMP 0x83da9f;                         // -> wr_sm_fi_482.
.GLOBAL wr_sm_else_481.;
wr_sm_else_481.:
      R0 = 0x0;
      DM(0, I2) = R0;                   // on
.GLOBAL wr_sm_fi_482.;
wr_sm_fi_482.:
      JUMP 0x83daa4;                         // -> wr_sm_fi_483.
.GLOBAL wr_sm_else_480.;
wr_sm_else_480.:
      DM(2, I2) = R9;                   // pos
.GLOBAL wr_sm_fi_483.;
wr_sm_fi_483.:
.GLOBAL wr_sm_fi_479.;
wr_sm_fi_479.:
      JUMP 0x83daaa;                         // -> wr_sm_fi_484.
.GLOBAL wr_sm_else_472.;
wr_sm_else_472.:
      R0 = 0x0;                         // 0.0
      DM(I0, M6) = F0;
.GLOBAL wr_sm_fi_484.;
wr_sm_fi_484.:
      R0 = DM(0x2df704);
      R0 = R0 - 1;
      DM(0x2df704) = R0;
      IF NE JUMP 0x83da2a;                   // -> wr_sm_loop_471.
.GLOBAL wr_sm_fi_470.;
wr_sm_fi_470.:
      I0 = 0x2e5400;
      I1 = 0x2e5520;
      R12 = I5;
      R13 = 0xc;
      R12 = R12 + R13;
      I3 = R12;
      R13 = 0x4;
.GLOBAL wr_sm_loop_485.;
wr_sm_loop_485.:
      R1 = DM(8, I3);
      R2 = DM(4, I3);
      R0 = DM(I3, M7);
      DM(I0, M6) = F0;
      DM(I0, M6) = F1;
      DM(I1, M6) = F2;
      R13 = R13 - 1;
      IF NE JUMP 0x83dac3;                   // -> wr_sm_loop_485.
      R10 = I4;
      R9 = DM(0x2df79c);
      R9 = PASS R9;
      IF EQ JUMP 0x83dadb;                   // -> wr_sm_else_486.
      R10 = 0x2e5400;
.GLOBAL wr_sm_else_486.;
wr_sm_else_486.:
      DM(0x2df744) = R10;
      I3 = R10;
      I1 = 0x2e0080;
      R1 = DM(0, I1);
      R5 = DM(1, I1);
      R0 = DM(2, I1);
      R3 = DM(3, I1);
      R8 = DM(0x2df748);
      R4 = 0x3f000000;                  // 0.5
      I0 = 0x2e5400;
      I1 = 0x2e5520;
      M4 = 0x2;
      F7 = DM(8, I0);
      F11 = F3 * F7, F7 = DM(6, I0);
      F15 = F0 * F7, F2 = DM(4, I0);
      F7 = DM(1, I1);
      F15 = F2 * F5, F11 = F11 + F15, F6 = DM(2, I0);
      F13 = F0 * F7, F10 = DM(2, I1);
      F7 = DM(3, I1);
      F11 = F1 * F6, F12 = F11 + F15, F6 = DM(I1, M6);
      F15 = DM(I0, M4);
      F11 = F11 + F12;
      F9 = DM(-1, I0);
      F14 = F1 * F7, F11 = F11 + F15;
      R2 = 0x20;
      LCNTR = R2, DO wr_sm_hwend_487. UNTIL LCE;
      F12 = F10 * F5, F7 = DM(8, I0);
      F11 = F3 * F7, F10 = F11 - F14, F7 = DM(6, I0);
      F15 = F0 * F7, F10 = F10 - F12, F2 = DM(4, I0);
      F12 = F3 * F6, F10 = F10 - F13, F7 = DM(1, I1);
      F15 = F2 * F5, F11 = F11 + F15, F6 = DM(2, I0);
      F13 = F0 * F7, F7 = F10 - F12, F10 = DM(2, I1);
      F11 = F1 * F6, F12 = F11 + F15, F6 = DM(I1, M6);
      F2 = F7 + F9, F15 = DM(I0, M4);
      F9 = F2 * F4, F11 = F11 + F12, DM(2, I1) = F7;
      F12 = F9 * F8, F9 = DM(-1, I0);
.GLOBAL wr_sm_hwend_487.;
wr_sm_hwend_487.:
      F14 = F1 * F7, F11 = F11 + F15, DM(I3, M6) = F12;
      M4 = 0x1;
      R12 = 0x83dbb5;                        // return address - 1: wr_sm_tail_back_488. - 1
      DM(0x2df7e8) = R12;
.GLOBAL wr_sm_tail.;
wr_sm_tail.:
      R9 = DM(22, I2);                  // fade
      R9 = PASS R9;
      IF EQ JUMP 0x83db64;                   // -> wr_sm_else_489.
      R12 = DM(0x2df744);
      I0 = R12;
      I3 = R12;
      R10 = DM(23, I2);                 // fg
      R4 = PASS R10;
      R13 = -0x42fbdef8;                // -0.032258063554763794
      R2 = 0x10;
      I12 = 0x83db5d;                        // return address - 1: wr_sm_ret_490. - 1
      JUMP 0x83f453;                         // -> wr_sm_sub_ramp.
.GLOBAL wr_sm_ret_490.;
wr_sm_ret_490.:
      R12 = 0x0;                        // 0.0
      F10 = MAX(F10, F12);
      DM(23, I2) = R10;                 // fg
.GLOBAL wr_sm_else_489.;
wr_sm_else_489.:
      R9 = DM(28, I2);                  // fin
      R9 = PASS R9;
      IF EQ JUMP 0x83db86;                   // -> wr_sm_else_491.
      R12 = DM(0x2df744);
      I0 = R12;
      I3 = R12;
      R10 = DM(29, I2);                 // fig
      R4 = PASS R10;
      R13 = 0x3d042108;                 // 0.032258063554763794
      R2 = 0x10;
      I12 = 0x83db7e;                        // return address - 1: wr_sm_ret_492. - 1
      JUMP 0x83f453;                         // -> wr_sm_sub_ramp.
.GLOBAL wr_sm_ret_492.;
wr_sm_ret_492.:
      R12 = 0x3f800000;                 // 1.0
      F10 = MIN(F10, F12);
      DM(29, I2) = R10;                 // fig
.GLOBAL wr_sm_else_491.;
wr_sm_else_491.:
      R9 = DM(0x2df79c);
      R9 = PASS R9;
      IF EQ JUMP 0x83dbae;                   // -> wr_sm_else_493.
      I0 = 0x2e5400;
      R12 = I4;
      I3 = R12;
      R2 = 0x10;
      F0 = DM(I0, M4);
      F12 = DM(0, I3);
      LCNTR = R2, DO wr_sm_hwend_494. UNTIL LCE;
      F9 = F0 + F12, F0 = DM(I0, M4);
      DM(I3, M6) = F9;
      F12 = DM(0, I3);
      F9 = F0 + F12, F0 = DM(I0, M4);
      DM(I3, M6) = F9;
.GLOBAL wr_sm_hwend_494.;
wr_sm_hwend_494.:
      F12 = DM(0, I3);
.GLOBAL wr_sm_else_493.;
wr_sm_else_493.:
      R12 = DM(0x2df7e8);
      I12 = R12;
      JUMP (M14, I12);
      NOP;
.GLOBAL wr_sm_tail_back_488.;
wr_sm_tail_back_488.:
      I0 = 0x2e551c;
      I1 = 0x2e55ac;
      R12 = I5;
      I3 = R12;
      R13 = 0x4;
.GLOBAL wr_sm_loop_495.;
wr_sm_loop_495.:
      R1 = DM(I0, M7);
      R0 = DM(I0, M7);
      R2 = DM(I1, M7);
      DM(8, I3) = R1;
      DM(4, I3) = R2;
      DM(I3, M6) = F0;
      R13 = R13 - 1;
      IF NE JUMP 0x83dbc2;                   // -> wr_sm_loop_495.
.GLOBAL wr_sm_fi_433.;
wr_sm_fi_433.:
      R0 = 0x0;
      DM(28, I2) = R0;                  // fin
      R0 = DM(22, I2);                  // fade
      R0 = PASS R0;
      IF EQ JUMP 0x83dbdc;                   // -> wr_sm_else_496.
      R0 = 0x0;
      DM(0, I2) = R0;                   // on
.GLOBAL wr_sm_else_496.;
wr_sm_else_496.:
.GLOBAL wr_sm_fi_340.;
wr_sm_fi_340.:
      R0 = DM(0x31bcb0);
      R0 = PASS R0;
      IF EQ JUMP 0x83dc17;                   // -> wr_sm_else_497.
      R9 = DM(0x2df700);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x254a60;
      R12 = R11 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      I4 = R0;                          // the slot's buffer
      R9 = DM(0x2df700);
      R9 = LSHIFT R9 BY 7;
      R12 = 0x200e8800;
      R12 = R12 + R9;
      I3 = R12;
      I0 = 0x31bc30;
      R11 = 0x20;
.GLOBAL wr_sm_loop_498.;
wr_sm_loop_498.:
      R0 = DM(0, I4);
      R1 = DM(I0, M6);
      F1 = F1 + F0, R2 = DM(0, I3);
      F2 = F2 + F0;
      DM(I4, M6) = F1;
      DM(I3, M6) = F2;
      R11 = R11 - 1;
      IF NE JUMP 0x83dc05;                   // -> wr_sm_loop_498.
      R0 = 0x0;
      DM(0x31bcb0) = R0;
.GLOBAL wr_sm_else_497.;
wr_sm_else_497.:
      JUMP 0x83dc44;                         // -> wr_sm_fi_499.
.GLOBAL wr_sm_else_228.;
wr_sm_else_228.:
      R0 = DM(0x2df79c);
      R0 = PASS R0;
      IF NE JUMP 0x83dc44;                   // -> wr_sm_else_500.
      R9 = DM(0x2df700);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x254a60;
      R12 = R11 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      I4 = R0;                          // the slot's buffer
      R6 = 0x0;
      R0 = 0x20;
      DM(0x2df704) = R0;
.GLOBAL wr_sm_loop_501.;
wr_sm_loop_501.:
      DM(I4, M6) = F6;
      R0 = DM(0x2df704);
      R0 = R0 - 1;
      DM(0x2df704) = R0;
      IF NE JUMP 0x83dc39;                   // -> wr_sm_loop_501.
.GLOBAL wr_sm_else_500.;
wr_sm_else_500.:
.GLOBAL wr_sm_fi_499.;
wr_sm_fi_499.:
      JUMP 0x83dc71;                         // -> wr_sm_fi_502.
.GLOBAL wr_sm_else_217.;
wr_sm_else_217.:
      R0 = DM(0x2df79c);
      R0 = PASS R0;
      IF NE JUMP 0x83dc71;                   // -> wr_sm_else_503.
      R9 = DM(0x2df700);
      R12 = LSHIFT R9 BY 2;
      R11 = 0x254a60;
      R12 = R11 + R12;
      I1 = R12;
      R0 = DM(0, I1);
      I4 = R0;                          // the slot's buffer
      R6 = 0x0;
      R0 = 0x20;
      DM(0x2df704) = R0;
.GLOBAL wr_sm_loop_504.;
wr_sm_loop_504.:
      DM(I4, M6) = F6;
      R0 = DM(0x2df704);
      R0 = R0 - 1;
      DM(0x2df704) = R0;
      IF NE JUMP 0x83dc66;                   // -> wr_sm_loop_504.
.GLOBAL wr_sm_else_503.;
wr_sm_else_503.:
.GLOBAL wr_sm_fi_502.;
wr_sm_fi_502.:
.GLOBAL wr_sm_else_216.;
wr_sm_else_216.:
      R0 = DM(0x2df7b4);
      R0 = PASS R0;
      IF NE JUMP 0x83e445;                   // -> wr_sm_else_505.
      R0 = DM(0x2df70c);
      R0 = PASS R0;
      IF EQ JUMP 0x83e30f;                   // -> wr_sm_else_506.
      R9 = DM(0x2df700);
      R5 = LSHIFT R9 BY 5;
      R6 = LSHIFT R9 BY 4;
      R12 = PASS R5;
      R5 = R12 + R6;
      R12 = 0x2dfd80;
      R5 = R12 + R5;
      I5 = R5;
      R0 = 0x0;
      DM(0, I5) = R0;
      DM(1, I5) = R0;
      DM(2, I5) = R0;
      DM(3, I5) = R0;
      DM(4, I5) = R0;
      DM(5, I5) = R0;
      DM(6, I5) = R0;
      DM(7, I5) = R0;
      DM(8, I5) = R0;
      DM(9, I5) = R0;
      DM(10, I5) = R0;
      DM(11, I5) = R0;
      R12 = I5;
      R13 = 0x1fe04b80;
      R12 = R12 + R13;
      I5 = R12;
      DM(0, I5) = R0;
      DM(1, I5) = R0;
      DM(2, I5) = R0;
      DM(3, I5) = R0;
      DM(4, I5) = R0;
      DM(5, I5) = R0;
      DM(6, I5) = R0;
      DM(7, I5) = R0;
      DM(8, I5) = R0;
      DM(9, I5) = R0;
      DM(10, I5) = R0;
      DM(11, I5) = R0;
      R13 = -0x1fe04b80;
      R12 = I5;
      R12 = R12 + R13;
      I5 = R12;
      DM(0, I2) = R0;                   // on
      DM(26, I2) = R0;                  // fixed
      R0 = DM(0x2df714);
      R12 = 0x11;
      COMP(R0, R12);
      IF NE JUMP 0x83dce3;                   // -> wr_sm_else_507.
      R0 = 0x8;
.GLOBAL wr_sm_else_507.;
wr_sm_else_507.:
      DM(1, I2) = R0;                   // mach
      R9 = DM(0x2df700);
      R12 = LSHIFT R9 BY 7;
      R13 = LSHIFT R9 BY 4;
      R12 = R12 + R13;
      R13 = LSHIFT R9 BY 1;
      R10 = R12 + R13;
      R12 = 0x25c58a;
      R0 = R12 + R10;
      R12 = 0x2;
      R1 = R0 AND R12;
      R12 = -0x4;
      R0 = R0 AND R12;
      I1 = R0;
      R4 = DM(0, I1);
      R1 = PASS R1;
      IF EQ JUMP 0x83dd0b;                   // -> wr_sm_else_508.
      R4 = LSHIFT R4 BY -16;
.GLOBAL wr_sm_else_508.;
wr_sm_else_508.:
      R12 = 0xffff;
      R4 = R4 AND R12;
      R4 = LSHIFT R4 BY -8;
      R12 = 0x0;
      R4 = R12 + R4;
      R4 = MAX(R4, R12);
      R12 = 0x90;
      R4 = MIN(R4, R12);
      DM(0x2df728) = R4;
      R12 = 0x25c586;
      R0 = R12 + R10;
      R12 = 0x2;
      R1 = R0 AND R12;
      R12 = -0x4;
      R0 = R0 AND R12;
      I1 = R0;
      R4 = DM(0, I1);
      R1 = PASS R1;
      IF EQ JUMP 0x83dd36;                   // -> wr_sm_else_509.
      R4 = LSHIFT R4 BY -16;
.GLOBAL wr_sm_else_509.;
wr_sm_else_509.:
      R12 = 0xffff;
      R4 = R4 AND R12;
      R4 = LSHIFT R4 BY -8;
      R12 = 0x0;
      R4 = R12 + R4;
      R4 = MAX(R4, R12);
      R12 = 0x7f;
      R4 = MIN(R4, R12);
      R4 = LSHIFT R4 BY -5;
      DM(7, I2) = R4;                   // mode
      R0 = DM(-0x7c000000);
      R12 = 0x31504d53;
      COMP(R0, R12);
      IF NE JUMP 0x83e30f;                   // -> wr_sm_else_510.
      R12 = 0x25c58a;
      R0 = R12 + R10;
      R12 = 0x2;
      R1 = R0 AND R12;
      R12 = -0x4;
      R0 = R0 AND R12;
      I1 = R0;
      R4 = DM(0, I1);
      R1 = PASS R1;
      IF EQ JUMP 0x83dd6d;                   // -> wr_sm_else_511.
      R4 = LSHIFT R4 BY -16;
.GLOBAL wr_sm_else_511.;
wr_sm_else_511.:
      R12 = 0xffff;
      R4 = R4 AND R12;
      R12 = 0xff;
      R4 = R4 AND R12;
      R12 = 0x20;
      R4 = R12 + R4;
      R4 = LSHIFT R4 BY -6;
      R12 = 0x3;
      R4 = MIN(R4, R12);
      R12 = 0x0;
      DM(0x2df748) = R12;
      R4 = PASS R4;
      IF EQ JUMP 0x83dd97;                   // -> wr_sm_else_512.
      R12 = -0x1;
      R4 = R12 + R4;
      R4 = LSHIFT R4 BY 17;
      R12 = 0x7f00000;
      R4 = R12 + R4;
      DM(0x2df748) = R4;
.GLOBAL wr_sm_else_512.;
wr_sm_else_512.:
      R0 = DM(-0x7bfffffc);
      R4 = DM(0x2df728);
      R12 = -0x1;
      R4 = R12 + R4;
      DM(0x2df728) = R4;
      R12 = 0x7b;
      COMP(R4, R12);
      IF LT JUMP 0x83ddac;                   // -> wr_sm_else_513.
      R0 = 0x90;
.GLOBAL wr_sm_else_513.;
wr_sm_else_513.:
      R4 = DM(0x2df748);
      R4 = PASS R4;
      IF EQ JUMP 0x83ddca;                   // -> wr_sm_else_514.
      R12 = -0x7c000000;
      R4 = R12 + R4;
      I1 = R4;
      R0 = DM(0, I1);
      R12 = 0x42504d53;
      COMP(R0, R12);
      IF NE JUMP 0x83ddc8;                   // -> wr_sm_else_515.
      R0 = DM(1, I1);
      JUMP 0x83ddca;                         // -> wr_sm_fi_516.
.GLOBAL wr_sm_else_515.;
wr_sm_else_515.:
      R0 = -0x1;
.GLOBAL wr_sm_fi_516.;
wr_sm_fi_516.:
.GLOBAL wr_sm_else_514.;
wr_sm_else_514.:
      R4 = DM(0x2df728);
      COMP(R4, R0);
      IF GE JUMP 0x83e30f;                   // -> wr_sm_else_517.
      R4 = DM(0x2df728);
      R4 = PASS R4;
      IF LT JUMP 0x83e30f;                   // -> wr_sm_else_518.
      R4 = DM(0x2df728);
      R13 = 0x0;
      R12 = 0x80;
      COMP(R4, R12);
      IF LT JUMP 0x83de18;                   // -> wr_sm_else_519.
      R12 = -0x80;
      R4 = R12 + R4;
      R5 = LSHIFT R4 BY 3;
      R4 = LSHIFT R4 BY 2;
      R12 = PASS R5;
      R4 = R12 + R4;
      R12 = -0x7bfff1f0;
      R4 = R12 + R4;
      I1 = R4;
      R5 = DM(0, I1);
      R6 = DM(1, I1);
      R13 = DM(2, I1);
      R8 = 0x20000;
      R8 = R13 AND R8;
      R12 = 0x8000;
      R11 = R13 AND R12;
      R12 = 0x7fff;
      R13 = R13 AND R12;
      R12 = 0x1;
      R13 = MAX(R13, R12);
      R13 = R13 OR R11;
      R7 = 0x3f800000;                  // 1.0
      R12 = 0x1;
      R8 = R8 OR R12;
      JUMP 0x83de2f;                         // -> wr_sm_fi_520.
.GLOBAL wr_sm_else_519.;
wr_sm_else_519.:
      R4 = LSHIFT R4 BY 4;
      R12 = -0x7bfffff8;
      R4 = R12 + R4;
      R12 = DM(0x2df748);
      R4 = R12 + R4;
      I1 = R4;
      R5 = DM(0, I1);
      R6 = DM(1, I1);
      R7 = DM(2, I1);
      R8 = DM(3, I1);
.GLOBAL wr_sm_fi_520.;
wr_sm_fi_520.:
      DM(8, I2) = R5;                   // base
      DM(9, I2) = R6;                   // frames
      DM(10, I2) = R7;                  // rate
      DM(0x2df73c) = R13;
      R13 = 0x0;
      R12 = -0x7c000000;
      R10 = R5 - R12;
      R12 = 0x1000;
      COMP(R10, R12);
      IF GE JUMP 0x83de47;                   // -> wr_sm_else_521.
      R13 = 0x1;
.GLOBAL wr_sm_else_521.;
wr_sm_else_521.:
      R12 = 0x19000000;
      COMP(R10, R12);
      IF LT JUMP 0x83de50;                   // -> wr_sm_else_522.
      R13 = 0x1;
.GLOBAL wr_sm_else_522.;
wr_sm_else_522.:
      R6 = PASS R6;
      IF GT JUMP 0x83de56;                   // -> wr_sm_else_523.
      R13 = 0x1;
.GLOBAL wr_sm_else_523.;
wr_sm_else_523.:
      R12 = 0x6400000;
      COMP(R6, R12);
      IF LE JUMP 0x83de5f;                   // -> wr_sm_else_524.
      R13 = 0x1;
.GLOBAL wr_sm_else_524.;
wr_sm_else_524.:
      R11 = LSHIFT R6 BY 1;
      R12 = 0xff;
      R9 = R8 AND R12;
      R9 = PASS R9;
      IF NE JUMP 0x83de6d;                   // -> wr_sm_else_525.
      R11 = LSHIFT R11 BY 1;
.GLOBAL wr_sm_else_525.;
wr_sm_else_525.:
      R12 = 0x2;
      COMP(R9, R12);
      IF NE JUMP 0x83de76;                   // -> wr_sm_else_526.
      R11 = LSHIFT R11 BY 1;
.GLOBAL wr_sm_else_526.;
wr_sm_else_526.:
      COMP(R9, R12);
      IF LE JUMP 0x83de7c;                   // -> wr_sm_else_527.
      R13 = 0x1;
.GLOBAL wr_sm_else_527.;
wr_sm_else_527.:
      R11 = R10 + R11;
      R12 = 0x19000000;
      COMP(R11, R12);
      IF LE JUMP 0x83de87;                   // -> wr_sm_else_528.
      R13 = 0x1;
.GLOBAL wr_sm_else_528.;
wr_sm_else_528.:
      R13 = PASS R13;
      IF EQ JUMP 0x83de91;                   // -> wr_sm_else_529.
      R5 = 0x0;
      R6 = 0x0;
      R8 = 0x0;
.GLOBAL wr_sm_else_529.;
wr_sm_else_529.:
      DM(8, I2) = R5;                   // base
      DM(9, I2) = R6;                   // frames
      R9 = LSHIFT R8 BY -8;
      R12 = 0xff;
      R9 = R9 AND R12;
      DM(30, I2) = R9;                  // nsl
      R9 = LSHIFT R8 BY -16;
      R12 = 0x1;
      R9 = R9 AND R12;
      R9 = PASS R9;
      IF EQ JUMP 0x83dec5;                   // -> wr_sm_else_530.
      R4 = DM(0x2df728);
      R5 = LSHIFT R4 BY 9;
      R4 = LSHIFT R4 BY 8;
      R12 = PASS R5;
      R4 = R12 + R4;
      R12 = -0x74020000;
      R9 = R12 + R4;
      R4 = DM(0x2df748);
      R4 = PASS R4;
      IF EQ JUMP 0x83dec5;                   // -> wr_sm_else_531.
      R12 = -0x7fdd000;
      R4 = R12 + R4;
      R9 = R9 + R4;
.GLOBAL wr_sm_else_531.;
wr_sm_else_531.:
.GLOBAL wr_sm_else_530.;
wr_sm_else_530.:
      R13 = DM(0x2df73c);
      R13 = PASS R13;
      IF EQ JUMP 0x83ded5;                   // -> wr_sm_else_532.
      R12 = -0x80000000;
      R9 = R13 OR R12;
      R12 = 0x0;
      DM(30, I2) = R12;                 // nsl
.GLOBAL wr_sm_else_532.;
wr_sm_else_532.:
      R12 = LSHIFT R8 BY 14;
      R12 = PASS R12;
      IF GE JUMP 0x83dee0;                   // -> wr_sm_else_533.
      R12 = 0x40000000;
      R9 = R9 OR R12;
.GLOBAL wr_sm_else_533.;
wr_sm_else_533.:
      DM(31, I2) = R9;                  // sla
      R12 = 0xff;
      R8 = R8 AND R12;
      DM(13, I2) = R8;                  // fmt
      R9 = DM(0x2df700);
      R12 = LSHIFT R9 BY 7;
      R13 = LSHIFT R9 BY 4;
      R12 = R12 + R13;
      R13 = LSHIFT R9 BY 1;
      R10 = R12 + R13, R6 = DM(9, I2);
      F13 = FLOAT R6;
      R0 = DM(0x2df714);
      R12 = 0xc;
      COMP(R0, R12);
      IF NE JUMP 0x83e01d;                   // -> wr_sm_else_534.
      R12 = 0x25c568;
      R0 = R12 + R10;
      R12 = 0x2;
      R1 = R0 AND R12;
      R12 = -0x4;
      R0 = R0 AND R12;
      I1 = R0;
      R4 = DM(0, I1);
      R1 = PASS R1;
      IF EQ JUMP 0x83df19;                   // -> wr_sm_else_535.
      R4 = LSHIFT R4 BY -16;
.GLOBAL wr_sm_else_535.;
wr_sm_else_535.:
      R12 = 0xffff;
      R4 = R4 AND R12;
      R4 = LSHIFT R4 BY -8;
      R12 = 0x0;
      R4 = R12 + R4;
      R4 = MAX(R4, R12);
      R12 = 0x78;
      R4 = MIN(R4, R12);
      R5 = 0x0;
      R12 = 0x18;
      COMP(R4, R12);
      IF LT JUMP 0x83df36;                   // -> wr_sm_else_536.
      R12 = 0x1;
      R5 = R12 + R5;
.GLOBAL wr_sm_else_536.;
wr_sm_else_536.:
      R12 = 0x30;
      COMP(R4, R12);
      IF LT JUMP 0x83df40;                   // -> wr_sm_else_537.
      R12 = 0x1;
      R5 = R12 + R5;
.GLOBAL wr_sm_else_537.;
wr_sm_else_537.:
      R12 = 0x48;
      COMP(R4, R12);
      IF LT JUMP 0x83df4a;                   // -> wr_sm_else_538.
      R12 = 0x1;
      R5 = R12 + R5;
.GLOBAL wr_sm_else_538.;
wr_sm_else_538.:
      R12 = 0x60;
      COMP(R4, R12);
      IF LT JUMP 0x83df54;                   // -> wr_sm_else_539.
      R12 = 0x1;
      R5 = R12 + R5;
.GLOBAL wr_sm_else_539.;
wr_sm_else_539.:
      R6 = 0x4;
      R6 = LSHIFT R6 BY R5;
      R12 = -0x2;
      R7 = R12 - R5;
      R9 = DM(0x2df700);
      R12 = LSHIFT R9 BY 7;
      R13 = LSHIFT R9 BY 4;
      R12 = R12 + R13;
      R13 = LSHIFT R9 BY 1;
      R10 = R12 + R13;
      R12 = 0x25c58c;
      R0 = R12 + R10;
      R12 = 0x2;
      R1 = R0 AND R12;
      R12 = -0x4;
      R0 = R0 AND R12;
      I1 = R0;
      R4 = DM(0, I1);
      R1 = PASS R1;
      IF EQ JUMP 0x83df82;                   // -> wr_sm_else_540.
      R4 = LSHIFT R4 BY -16;
.GLOBAL wr_sm_else_540.;
wr_sm_else_540.:
      R12 = 0xffff;
      R4 = R4 AND R12;
      R4 = LSHIFT R4 BY -8;
      R12 = 0x0;
      R4 = R12 + R4;
      R4 = MAX(R4, R12);
      R12 = 0x7f;
      R4 = MIN(R4, R12);
      R12 = 0x7f;
      COMP(R4, R12);
      IF NE JUMP 0x83df9b;                   // -> wr_sm_else_541.
      R4 = 0x80;
.GLOBAL wr_sm_else_541.;
wr_sm_else_541.:
      R4 = LSHIFT R4 BY -1;
      R0 = 0x0;
      DM(26, I2) = R0;                  // fixed
      R4 = PASS R4;
      IF NE JUMP 0x83dfc6;                   // -> wr_sm_else_542.
      R0 = 0x1;
      DM(26, I2) = R0;                  // fixed
      R9 = DM(0x2df700);
      R12 = LSHIFT R9 BY 4;
      R11 = 0x2e0100;
      R12 = R11 + R12;
      I1 = R12;
      R9 = DM(3, I1);
      R5 = DM(0x2df7ec);
      R4 = TRUNC F5;
      R4 = R4 - R9;
      R12 = -0x1;
      R12 = R12 + R6;
      R4 = R4 AND R12;
      JUMP 0x83dfcc;                         // -> wr_sm_fi_543.
.GLOBAL wr_sm_else_542.;
wr_sm_else_542.:
      R4 = MIN(R4, R6);
      R12 = -0x1;
      R4 = R12 + R4;
.GLOBAL wr_sm_fi_543.;
wr_sm_fi_543.:
      R12 = 0x25c592;
      R0 = R12 + R10;
      R12 = 0x2;
      R1 = R0 AND R12;
      R12 = -0x4;
      R0 = R0 AND R12;
      I1 = R0;
      R5 = DM(0, I1);
      R1 = PASS R1;
      IF EQ JUMP 0x83dfe3;                   // -> wr_sm_else_544.
      R5 = LSHIFT R5 BY -16;
.GLOBAL wr_sm_else_544.;
wr_sm_else_544.:
      R12 = 0xffff;
      R5 = R5 AND R12;
      R5 = LSHIFT R5 BY -8;
      R12 = 0x0;
      R5 = R12 + R5;
      R5 = MAX(R5, R12);
      R12 = 0x7f;
      R5 = MIN(R5, R12);
      R5 = LSHIFT R5 BY -1;
      R12 = R4 + 1;
      R5 = R12 + R5;
      R5 = MIN(R5, R6);
      R12 = -0x1;
      R12 = R12 + R6, R9 = DM(9, I2);
      R8 = R9 AND R12;
      R9 = LSHIFT R9 BY R7;
      R12 = R4 * R8 (SSI);
      R12 = LSHIFT R12 BY R7;
      R4 = R4 * R9 (SSI);
      R4 = R12 + R4;
      R12 = R5 * R8 (SSI);
      R12 = LSHIFT R12 BY R7;
      R5 = R5 * R9 (SSI);
      R5 = R12 + R5, DM(4, I2) = R4;
      DM(6, I2) = R4;                   // loop
      DM(5, I2) = R5;                   // hi
      JUMP 0x83e268;                         // -> wr_sm_fi_545.
.GLOBAL wr_sm_else_534.;
wr_sm_else_534.:
      R0 = DM(0x2df714);
      R12 = 0x9;
      COMP(R0, R12);
      IF NE JUMP 0x83e033;                   // -> wr_sm_else_546.
      R4 = 0x0;
      DM(4, I2) = R4;                   // lo
      DM(6, I2) = R4;                   // loop
      R5 = DM(9, I2);                   // frames
      DM(5, I2) = R5;                   // hi
      JUMP 0x83e268;                         // -> wr_sm_fi_547.
.GLOBAL wr_sm_else_546.;
wr_sm_else_546.:
      R0 = DM(0x2df714);
      R12 = 0xd;
      COMP(R0, R12);
      IF NE JUMP 0x83e1b5;                   // -> wr_sm_else_548.
      R4 = 0x0;
      DM(4, I2) = R4;                   // lo
      DM(6, I2) = R4;                   // loop
      R5 = DM(9, I2);                   // frames
      DM(5, I2) = R5;                   // hi
      R6 = DM(30, I2);                  // nsl
      R6 = PASS R6;
      IF LE JUMP 0x83e1b2;                   // -> wr_sm_else_549.
      R12 = 0x25c58c;
      R0 = R12 + R10;
      R12 = 0x2;
      R1 = R0 AND R12;
      R12 = -0x4;
      R0 = R0 AND R12;
      I1 = R0;
      R4 = DM(0, I1);
      R1 = PASS R1;
      IF EQ JUMP 0x83e063;                   // -> wr_sm_else_550.
      R4 = LSHIFT R4 BY -16;
.GLOBAL wr_sm_else_550.;
wr_sm_else_550.:
      R12 = 0xffff;
      R4 = R4 AND R12;
      R4 = LSHIFT R4 BY -8;
      R12 = 0x0;
      R4 = R12 + R4;
      R4 = MAX(R4, R12);
      R12 = 0x7f;
      R4 = MIN(R4, R12);
      R12 = 0x7f;
      COMP(R4, R12);
      IF NE JUMP 0x83e07c;                   // -> wr_sm_else_551.
      R4 = 0x80;
.GLOBAL wr_sm_else_551.;
wr_sm_else_551.:
      R4 = LSHIFT R4 BY -1;
      R6 = DM(30, I2);                  // nsl
      R4 = PASS R4;
      IF NE JUMP 0x83e0df;                   // -> wr_sm_else_552.
      R0 = 0x1;
      DM(26, I2) = R0;                  // fixed
      R9 = DM(0x2df700);
      R12 = LSHIFT R9 BY 4;
      R11 = 0x2e0100;
      R12 = R11 + R12;
      I1 = R12;
      R9 = DM(3, I1);
      R5 = DM(0x2df7ec);
      R4 = TRUNC F5;
      R4 = R4 - R9;
      F2 = FLOAT R4;
      F3 = FLOAT R6;
      R12 = 0x7ef311c7;
      R5 = R12 - R3;
      F13 = F3 * F5;
      R12 = 0x40000000;                 // 2.0
      F13 = F12 - F13;
      F5 = F5 * F13;
      F13 = F3 * F5;
      F13 = F12 - F13;
      F5 = F5 * F13;
      F13 = F3 * F5;
      F13 = F12 - F13;
      F5 = F5 * F13;
      F2 = F2 * F5;
      R7 = TRUNC F2;
      F2 = FLOAT R7;
      F2 = F2 * F3;
      R7 = TRUNC F2;
      R12 = PASS R4;
      R4 = R12 - R7, R6 = DM(30, I2);
      R12 = 0x0;
      COMP(R4, R12);
      IF GE JUMP 0x83e0ce;                   // -> wr_sm_else_553.
      R12 = PASS R4;
      R4 = R12 + R6;
.GLOBAL wr_sm_else_553.;
wr_sm_else_553.:
      COMP(R4, R6);
      IF LT JUMP 0x83e0d5;                   // -> wr_sm_else_554.
      R12 = PASS R4;
      R4 = R12 - R6;
.GLOBAL wr_sm_else_554.;
wr_sm_else_554.:
      COMP(R4, R12);
      IF GE JUMP 0x83e0dc;                   // -> wr_sm_else_555.
      R12 = PASS R4;
      R4 = R12 + R6;
.GLOBAL wr_sm_else_555.;
wr_sm_else_555.:
      JUMP 0x83e0e5;                         // -> wr_sm_fi_556.
.GLOBAL wr_sm_else_552.;
wr_sm_else_552.:
      R4 = MIN(R4, R6);
      R12 = -0x1;
      R4 = R12 + R4;
.GLOBAL wr_sm_fi_556.;
wr_sm_fi_556.:
      DM(0x2df72c) = R4;
      R9 = DM(0x2df700);
      R12 = LSHIFT R9 BY 7;
      R13 = LSHIFT R9 BY 4;
      R12 = R12 + R13;
      R13 = LSHIFT R9 BY 1;
      R10 = R12 + R13;
      R12 = 0x25c592;
      R0 = R12 + R10;
      R12 = 0x2;
      R1 = R0 AND R12;
      R12 = -0x4;
      R0 = R0 AND R12;
      I1 = R0;
      R5 = DM(0, I1);
      R1 = PASS R1;
      IF EQ JUMP 0x83e10e;                   // -> wr_sm_else_557.
      R5 = LSHIFT R5 BY -16;
.GLOBAL wr_sm_else_557.;
wr_sm_else_557.:
      R12 = 0xffff;
      R5 = R5 AND R12;
      R5 = LSHIFT R5 BY -8;
      R12 = 0x0;
      R5 = R12 + R5;
      R5 = MAX(R5, R12);
      R12 = 0x7f;
      R5 = MIN(R5, R12);
      R5 = LSHIFT R5 BY -1;
      R4 = DM(0x2df72c);
      R12 = PASS R4;
      R5 = R12 + R5, R6 = DM(30, I2);
      R12 = -0x1;
      R12 = R12 + R6;
      R5 = MIN(R5, R12);
      DM(0x2df730) = R5;
      R6 = DM(9, I2);                   // frames
      R8 = DM(13, I2);                  // fmt
      R7 = LSHIFT R6 BY 2;
      R12 = 0x1;
      COMP(R8, R12);
      IF NE JUMP 0x83e141;                   // -> wr_sm_else_558.
      R7 = LSHIFT R6 BY 1;
.GLOBAL wr_sm_else_558.;
wr_sm_else_558.:
      R12 = 0x3;
      R7 = R12 + R7;
      R12 = -0x4;
      R7 = R7 AND R12, R9 = DM(8, I2);
      R7 = R9 + R7, R9 = DM(31, I2);
      R9 = PASS R9;
      IF EQ JUMP 0x83e152;                   // -> wr_sm_else_559.
      R7 = PASS R9;
.GLOBAL wr_sm_else_559.;
wr_sm_else_559.:
      DM(0x2df734) = R7;
      R4 = DM(0x2df72c);
      R5 = LSHIFT R4 BY 3;
      R4 = LSHIFT R4 BY 2;
      R12 = PASS R5;
      R4 = R12 + R4;
      R5 = DM(0x2df734);
      R12 = PASS R5;
      R4 = R12 + R4;
      I1 = R4;
      R0 = DM(0, I1);
      R12 = 0x0;
      R0 = MAX(R0, R12), R6 = DM(9, I2);
      R0 = MIN(R0, R6);
      DM(4, I2) = R0;                   // lo
      R4 = DM(0x2df730);
      R5 = LSHIFT R4 BY 3;
      R4 = LSHIFT R4 BY 2;
      R12 = PASS R5;
      R4 = R12 + R4;
      R5 = DM(0x2df734);
      R12 = PASS R5;
      R4 = R12 + R4;
      I1 = R4;
      R0 = DM(1, I1);
      R6 = DM(9, I2);                   // frames
      R0 = MIN(R0, R6);
      DM(5, I2) = R0;                   // hi
      R4 = DM(0x2df72c);
      R5 = LSHIFT R4 BY 3;
      R4 = LSHIFT R4 BY 2;
      R12 = PASS R5;
      R4 = R12 + R4;
      R5 = DM(0x2df734);
      R12 = PASS R5;
      R4 = R12 + R4;
      I1 = R4;
      R0 = DM(2, I1);
      R4 = DM(4, I2);                   // lo
      R0 = MAX(R0, R4), R5 = DM(5, I2); // hi
      R12 = -0x1;
      R12 = R12 + R5;
      R0 = MIN(R0, R12);
      DM(6, I2) = R0;                   // loop
.GLOBAL wr_sm_else_549.;
wr_sm_else_549.:
      JUMP 0x83e268;                         // -> wr_sm_fi_560.
.GLOBAL wr_sm_else_548.;
wr_sm_else_548.:
      R12 = 0x25c568;
      R0 = R12 + R10;
      R12 = 0x2;
      R1 = R0 AND R12;
      R12 = -0x4;
      R0 = R0 AND R12;
      I1 = R0;
      R4 = DM(0, I1);
      R1 = PASS R1;
      IF EQ JUMP 0x83e1cc;                   // -> wr_sm_else_561.
      R4 = LSHIFT R4 BY -16;
.GLOBAL wr_sm_else_561.;
wr_sm_else_561.:
      R12 = 0xffff;
      R4 = R4 AND R12;
      R12 = 0x0;
      R4 = MAX(R4, R12);
      R12 = 0x7800;
      R4 = MIN(R4, R12);
      F14 = FLOAT R4;
      R12 = 0x38088889;                 // 3.255208503105678e-05
      F14 = F14 * F12;
      F14 = F14 * F13;
      R12 = 0x25c58e;
      R0 = R12 + R10;
      R12 = 0x2;
      R1 = R0 AND R12;
      R12 = -0x4;
      R0 = R0 AND R12;
      I1 = R0;
      R4 = DM(0, I1);
      R1 = PASS R1;
      IF EQ JUMP 0x83e1f6;                   // -> wr_sm_else_562.
      R4 = LSHIFT R4 BY -16;
.GLOBAL wr_sm_else_562.;
wr_sm_else_562.:
      R12 = 0xffff;
      R4 = R4 AND R12;
      R12 = 0x0;
      R4 = MAX(R4, R12);
      R12 = 0x7800;
      R4 = MIN(R4, R12);
      F15 = FLOAT R4;
      R12 = 0x38088889;                 // 3.255208503105678e-05
      F15 = F15 * F12;
      F15 = F15 * F13;
      R12 = 0x3b010204;                 // 0.0019685039296746254
      F12 = F12 * F13;
      R7 = 0x42000000;                  // 32.0
      F12 = MAX(F12, F7);
      F12 = MIN(F12, F13);
      F15 = MAX(F15, F12);
      F7 = F13 - F12;
      F14 = MIN(F14, F7);
      F15 = F15 + F14;
      R4 = TRUNC F14;
      R5 = TRUNC F15, R6 = DM(9, I2);
      R5 = MIN(R5, R6), DM(4, I2) = R4;
      DM(5, I2) = R5;                   // hi
      R12 = 0x25c58c;
      R0 = R12 + R10;
      R12 = 0x2;
      R1 = R0 AND R12;
      R12 = -0x4;
      R0 = R0 AND R12;
      I1 = R0;
      R7 = DM(0, I1);
      R1 = PASS R1;
      IF EQ JUMP 0x83e23c;                   // -> wr_sm_else_563.
      R7 = LSHIFT R7 BY -16;
.GLOBAL wr_sm_else_563.;
wr_sm_else_563.:
      R12 = 0xffff;
      R7 = R7 AND R12;
      R12 = 0x0;
      R7 = MAX(R7, R12);
      R12 = 0x7800;
      R7 = MIN(R7, R12);
      F7 = FLOAT R7;
      R12 = 0x38088889;                 // 3.255208503105678e-05
      F7 = F7 * F12;
      F7 = F7 * F13;
      R6 = TRUNC F7, R4 = DM(4, I2);
      R6 = MAX(R6, R4), R5 = DM(5, I2); // hi
      R12 = -0x1;
      R12 = R12 + R5;
      R6 = MIN(R6, R12);
      DM(6, I2) = R6;                   // loop
      R0 = DM(1, I2);                   // mach
      R12 = 0xa;
      COMP(R0, R12);
      IF NE JUMP 0x83e268;                   // -> wr_sm_else_564.
      R4 = DM(4, I2);                   // lo
      DM(6, I2) = R4;                   // loop
.GLOBAL wr_sm_else_564.;
wr_sm_else_564.:
.GLOBAL wr_sm_fi_560.;
wr_sm_fi_560.:
.GLOBAL wr_sm_fi_547.;
wr_sm_fi_547.:
.GLOBAL wr_sm_fi_545.;
wr_sm_fi_545.:
      R4 = DM(4, I2);                   // lo
      R5 = DM(5, I2);                   // hi
      COMP(R4, R5);
      IF GE JUMP 0x83e30f;                   // -> wr_sm_else_565.
      R0 = DM(7, I2);                   // mode
      R12 = 0x2;
      COMP(R0, R12);
      IF LT JUMP 0x83e27f;                   // -> wr_sm_else_566.
      R4 = DM(4, I2);                   // lo
      DM(2, I2) = R4;                   // pos
      JUMP 0x83e287;                         // -> wr_sm_fi_567.
.GLOBAL wr_sm_else_566.;
wr_sm_else_566.:
      R5 = DM(5, I2);                   // hi
      R12 = -0x1;
      R5 = R12 + R5;
      DM(2, I2) = R5;                   // pos
.GLOBAL wr_sm_fi_567.;
wr_sm_fi_567.:
      R4 = DM(4, I2);                   // lo
      DM(12, I2) = R4;                  // low
      R0 = DM(7, I2);                   // mode
      R12 = 0x1;
      COMP(R0, R12);
      IF NE JUMP 0x83e297;                   // -> wr_sm_else_568.
      R4 = DM(6, I2);                   // loop
      DM(12, I2) = R4;                  // low
.GLOBAL wr_sm_else_568.;
wr_sm_else_568.:
      R0 = 0x0;                         // 0.0
      DM(3, I2) = R0;                   // frac
      DM(16, I2) = R0;                  // gp0
      R0 = 0x3f800000;                  // 1.0
      DM(18, I2) = R0;                  // gp1
      R0 = 0x0;
      DM(15, I2) = R0;                  // ph0
      DM(20, I2) = R0;                  // wacc
      R0 = -0x1;
      DM(19, I2) = R0;                  // seg
      R0 = 0x1;
      DM(0, I2) = R0;                   // on
      R0 = DM(0x2df714);
      R12 = 0x9;
      COMP(R0, R12);
      IF NE JUMP 0x83e2c4;                   // -> wr_sm_else_569.
      R0 = 0x1;
      DM(27, I2) = R0;                  // walive
      DM(0x2df7f0) = R0;
      R0 = 0x0;
      DM(0, I2) = R0;                   // on
.GLOBAL wr_sm_else_569.;
wr_sm_else_569.:
      R0 = 0x0;                         // 0.0
      DM(29, I2) = R0;                  // fig
      R0 = 0x1;
      DM(28, I2) = R0;                  // fin
      R0 = DM(0x2df714);
      R12 = 0x8;
      COMP(R0, R12);
      IF NE JUMP 0x83e30f;                   // -> wr_sm_else_570.
      R9 = DM(0x2df700);
      R12 = LSHIFT R9 BY 7;
      R13 = LSHIFT R9 BY 4;
      R12 = R12 + R13;
      R13 = LSHIFT R9 BY 1;
      R10 = R12 + R13;
      R12 = 0x25c568;
      R0 = R12 + R10;
      R12 = 0x2;
      R1 = R0 AND R12;
      R12 = -0x4;
      R0 = R0 AND R12;
      I1 = R0;
      R4 = DM(0, I1);
      R1 = PASS R1;
      IF EQ JUMP 0x83e2fb;                   // -> wr_sm_else_571.
      R4 = LSHIFT R4 BY -16;
.GLOBAL wr_sm_else_571.;
wr_sm_else_571.:
      R12 = 0xffff;
      R4 = R4 AND R12;
      R12 = 0x0;
      R4 = MAX(R4, R12);
      R12 = 0x7800;
      R4 = MIN(R4, R12);
      R4 = PASS R4;
      IF NE JUMP 0x83e30f;                   // -> wr_sm_else_572.
      R0 = 0x0;
      DM(28, I2) = R0;                  // fin
.GLOBAL wr_sm_else_572.;
wr_sm_else_572.:
.GLOBAL wr_sm_else_570.;
wr_sm_else_570.:
.GLOBAL wr_sm_else_565.;
wr_sm_else_565.:
.GLOBAL wr_sm_else_518.;
wr_sm_else_518.:
.GLOBAL wr_sm_else_517.;
wr_sm_else_517.:
.GLOBAL wr_sm_else_510.;
wr_sm_else_510.:
.GLOBAL wr_sm_else_506.;
wr_sm_else_506.:
      R0 = DM(0x2df7f0);
      R0 = PASS R0;
      IF EQ JUMP 0x83e43a;                   // -> wr_sm_else_573.
      R0 = 0x0;
      DM(0x2df7f0) = R0;
      I12 = 0x83e320;                        // return address - 1: wr_sm_ret_574. - 1
      JUMP 0x83e457;                         // -> wr_sm_sub_tempo.
.GLOBAL wr_sm_ret_574.;
wr_sm_ret_574.:
      R9 = DM(0x2df798);
      R7 = DM(19, I2);                  // seg
      R6 = DM(0x2df7a4);
      R7 = PASS R7;
      IF GE JUMP 0x83e33a;                   // -> wr_sm_else_575.
      R7 = 0x0;
      R9 = PASS R9;
      IF GE JUMP 0x83e337;                   // -> wr_sm_else_576.
      R12 = -0x1;
      R7 = R12 + R6;
.GLOBAL wr_sm_else_576.;
wr_sm_else_576.:
      JUMP 0x83e33d;                         // -> wr_sm_fi_577.
.GLOBAL wr_sm_else_575.;
wr_sm_else_575.:
      R12 = PASS R7;
      R7 = R12 + R9;
.GLOBAL wr_sm_fi_577.;
wr_sm_fi_577.:
      R8 = 0x0;
      COMP(R7, R6);
      IF LT JUMP 0x83e345;                   // -> wr_sm_else_578.
      R8 = 0x1;
.GLOBAL wr_sm_else_578.;
wr_sm_else_578.:
      R7 = PASS R7;
      IF GE JUMP 0x83e34b;                   // -> wr_sm_else_579.
      R8 = 0x1;
.GLOBAL wr_sm_else_579.;
wr_sm_else_579.:
      R0 = 0x1;
      DM(0x2df72c) = R0;
      R8 = PASS R8;
      IF EQ JUMP 0x83e386;                   // -> wr_sm_else_580.
      R0 = DM(0x2df724);
      R12 = 0x1;
      COMP(R0, R12);
      IF NE JUMP 0x83e36a;                   // -> wr_sm_else_581.
      R7 = 0x0;
      R9 = PASS R9;
      IF GE JUMP 0x83e367;                   // -> wr_sm_else_582.
      R12 = -0x1;
      R7 = R12 + R6;
.GLOBAL wr_sm_else_582.;
wr_sm_else_582.:
      JUMP 0x83e386;                         // -> wr_sm_fi_583.
.GLOBAL wr_sm_else_581.;
wr_sm_else_581.:
      R12 = 0x2;
      COMP(R0, R12);
      IF NE JUMP 0x83e37d;                   // -> wr_sm_else_584.
      R7 = 0x0;
      R9 = PASS R9;
      IF GE JUMP 0x83e37a;                   // -> wr_sm_else_585.
      R12 = -0x1;
      R7 = R12 + R6;
.GLOBAL wr_sm_else_585.;
wr_sm_else_585.:
      JUMP 0x83e386;                         // -> wr_sm_fi_586.
.GLOBAL wr_sm_else_584.;
wr_sm_else_584.:
      R0 = 0x0;
      DM(0x2df72c) = R0;
      DM(27, I2) = R0;                  // walive
      R7 = 0x0;
.GLOBAL wr_sm_fi_586.;
wr_sm_fi_586.:
.GLOBAL wr_sm_fi_583.;
wr_sm_fi_583.:
.GLOBAL wr_sm_else_580.;
wr_sm_else_580.:
      R0 = DM(0x2df72c);
      R0 = PASS R0;
      IF EQ JUMP 0x83e43a;                   // -> wr_sm_else_587.
      DM(19, I2) = R7;                  // seg
      R6 = DM(0x2df7a4);
      F3 = FLOAT R6;
      R12 = 0x7ef311c7;
      R2 = R12 - R3;
      F13 = F3 * F2;
      R12 = 0x40000000;                 // 2.0
      F13 = F12 - F13;
      F2 = F2 * F13;
      F13 = F3 * F2;
      F13 = F12 - F13;
      F2 = F2 * F13;
      F13 = F3 * F2;
      F13 = F12 - F13;
      F2 = F2 * F13, R6 = DM(9, I2);
      F4 = FLOAT R6;
      F4 = F4 * F2;
      F3 = FLOAT R7;
      F3 = F3 * F4;
      F5 = F3 + F4;
      R4 = TRUNC F3;
      R5 = TRUNC F5, R6 = DM(9, I2);
      R5 = MIN(R5, R6);
      R12 = R4 + 1;
      R5 = MAX(R5, R12);
      R5 = MIN(R5, R6), DM(4, I2) = R4;
      DM(6, I2) = R4;                   // loop
      DM(12, I2) = R4;                  // low
      DM(5, I2) = R5;                   // hi
      R0 = DM(0x2df7a0);
      DM(7, I2) = R0;                   // mode
      R12 = 0x2;
      COMP(R0, R12);
      IF GE JUMP 0x83e3d7;                   // -> wr_sm_else_588.
      R12 = -0x1;
      R4 = R12 + R5;
.GLOBAL wr_sm_else_588.;
wr_sm_else_588.:
      DM(2, I2) = R4;                   // pos
      R0 = 0x0;                         // 0.0
      DM(3, I2) = R0;                   // frac
      R0 = 0x1;
      DM(0, I2) = R0;                   // on
      DM(28, I2) = R0;                  // fin
      R0 = 0x0;                         // 0.0
      DM(29, I2) = R0;                  // fig
      R9 = DM(0x2df700);
      R5 = LSHIFT R9 BY 5;
      R6 = LSHIFT R9 BY 4;
      R12 = PASS R5;
      R5 = R12 + R6;
      R12 = 0x2dfd80;
      R5 = R12 + R5;
      I5 = R5;
      DM(0, I5) = R0;
      DM(1, I5) = R0;
      DM(2, I5) = R0;
      DM(3, I5) = R0;
      DM(4, I5) = R0;
      DM(5, I5) = R0;
      DM(6, I5) = R0;
      DM(7, I5) = R0;
      DM(8, I5) = R0;
      DM(9, I5) = R0;
      DM(10, I5) = R0;
      DM(11, I5) = R0;
      R12 = I5;
      R13 = 0x1fe04b80;
      R12 = R12 + R13;
      I5 = R12;
      DM(0, I5) = R0;
      DM(1, I5) = R0;
      DM(2, I5) = R0;
      DM(3, I5) = R0;
      DM(4, I5) = R0;
      DM(5, I5) = R0;
      DM(6, I5) = R0;
      DM(7, I5) = R0;
      DM(8, I5) = R0;
      DM(9, I5) = R0;
      DM(10, I5) = R0;
      DM(11, I5) = R0;
      R13 = -0x1fe04b80;
      R12 = I5;
      R12 = R12 + R13;
      I5 = R12;
.GLOBAL wr_sm_else_587.;
wr_sm_else_587.:
.GLOBAL wr_sm_else_573.;
wr_sm_else_573.:
      R0 = DM(0x2df71c);
      DM(0x2df79c) = R0;
      R0 = 0x0;
      DM(0x2df71c) = R0;
.GLOBAL wr_sm_else_505.;
wr_sm_else_505.:
      R0 = 0x1;
      DM(0x2df7b4) = R0;
      R0 = DM(0x2df7b8);
      R0 = R0 - 1;
      DM(0x2df7b8) = R0;
      IF NE JUMP 0x83ca1c;                   // -> wr_sm_loop_215.
      JUMP 0xbdd9ce;                         // -> wr_sm_dt2_back.
.GLOBAL wr_sm_sub_tempo.;
wr_sm_sub_tempo.:
      R9 = DM(0x2df700);
      R12 = LSHIFT R9 BY 7;
      R13 = LSHIFT R9 BY 4;
      R12 = R12 + R13;
      R13 = LSHIFT R9 BY 1;
      R10 = R12 + R13;
      R12 = 0x25c56e;
      R0 = R12 + R10;
      R12 = 0x2;
      R1 = R0 AND R12;
      R12 = -0x4;
      R0 = R0 AND R12;
      I1 = R0;
      R4 = DM(0, I1);
      R1 = PASS R1;
      IF EQ JUMP 0x83e47d;                   // -> wr_sm_else_611.
      R4 = LSHIFT R4 BY -16;
.GLOBAL wr_sm_else_611.;
wr_sm_else_611.:
      R12 = 0xffff;
      R4 = R4 AND R12;
      R4 = LSHIFT R4 BY -8;
      R12 = 0x0;
      R4 = R12 + R4;
      R4 = MAX(R4, R12);
      R12 = 0x64;
      R4 = MIN(R4, R12);
      R5 = 0x0;
      R12 = 0xd;
      COMP(R4, R12);
      IF LT JUMP 0x83e49a;                   // -> wr_sm_else_612.
      R12 = 0x1;
      R5 = R12 + R5;
.GLOBAL wr_sm_else_612.;
wr_sm_else_612.:
      R12 = 0x26;
      COMP(R4, R12);
      IF LT JUMP 0x83e4a4;                   // -> wr_sm_else_613.
      R12 = 0x1;
      R5 = R12 + R5;
.GLOBAL wr_sm_else_613.;
wr_sm_else_613.:
      R12 = 0x3f;
      COMP(R4, R12);
      IF LT JUMP 0x83e4ae;                   // -> wr_sm_else_614.
      R12 = 0x1;
      R5 = R12 + R5;
.GLOBAL wr_sm_else_614.;
wr_sm_else_614.:
      R12 = 0x25c56e;
      R0 = R12 + R10;
      R12 = 0x2;
      R1 = R0 AND R12;
      R12 = -0x4;
      R0 = R0 AND R12;
      I1 = R0;
      R6 = DM(0, I1);
      R1 = PASS R1;
      IF EQ JUMP 0x83e4c5;                   // -> wr_sm_else_615.
      R6 = LSHIFT R6 BY -16;
.GLOBAL wr_sm_else_615.;
wr_sm_else_615.:
      R12 = 0xffff;
      R6 = R6 AND R12, R0 = DM(1, I2);
      R12 = 0x3;
      COMP(R5, R12);
      IF NE JUMP 0x83e4ea;                   // -> wr_sm_else_616.
      R12 = 0x9;
      COMP(R0, R12);
      IF EQ JUMP 0x83e4ea;                   // -> wr_sm_else_617.
      R12 = 0xff;
      R6 = R6 AND R12;
      R12 = 0xa5;
      COMP(R6, R12);
      IF NE JUMP 0x83e4e2;                   // -> wr_sm_else_618.
      R5 = 0x4;
.GLOBAL wr_sm_else_618.;
wr_sm_else_618.:
      R12 = 0x5b;
      COMP(R6, R12);
      IF NE JUMP 0x83e4ea;                   // -> wr_sm_else_619.
      R5 = 0x5;
.GLOBAL wr_sm_else_619.;
wr_sm_else_619.:
.GLOBAL wr_sm_else_617.;
wr_sm_else_617.:
.GLOBAL wr_sm_else_616.;
wr_sm_else_616.:
      DM(0x2df730) = R5;
      R8 = 0x1;
      F8 = FLOAT R8 BY R5;
      R12 = 0x4ea4cb80;                 // 1382400000.0
      F8 = F8 * F12, R11 = DM(31, I2);
      R11 = PASS R11;
      IF GE JUMP 0x83e504;                   // -> wr_sm_else_620.
      R12 = 0x7fff;
      R11 = R11 AND R12;
      F8 = FLOAT R11;
      R12 = 0x4ca4cb80;                 // 86400000.0
      F8 = F8 * F12;
.GLOBAL wr_sm_else_620.;
wr_sm_else_620.:
      R10 = 0x0;
      R12 = 0x25c564;
      R0 = R12 + R10;
      R12 = 0x2;
      R1 = R0 AND R12;
      R12 = -0x4;
      R0 = R0 AND R12;
      I1 = R0;
      R6 = DM(0, I1);
      R1 = PASS R1;
      IF EQ JUMP 0x83e51d;                   // -> wr_sm_else_621.
      R6 = LSHIFT R6 BY -16;
.GLOBAL wr_sm_else_621.;
wr_sm_else_621.:
      R12 = 0xffff;
      R6 = R6 AND R12;
      R6 = PASS R6;
      IF NE JUMP 0x83e527;                   // -> wr_sm_else_622.
      R6 = 0x3840;
.GLOBAL wr_sm_else_622.;
wr_sm_else_622.:
      F7 = FLOAT R6;
      DM(0x2df7a8) = R6;
      R12 = 0x7ef311c7;
      R9 = R12 - R7;
      F13 = F7 * F9;
      R12 = 0x40000000;                 // 2.0
      F13 = F12 - F13;
      F9 = F9 * F13;
      F13 = F7 * F9;
      F13 = F12 - F13;
      F9 = F9 * F13;
      F13 = F7 * F9;
      F13 = F12 - F13;
      F9 = F9 * F13;
      F8 = F8 * F9;
      R12 = 0x7ef311c7;
      R9 = R12 - R8;
      F13 = F8 * F9;
      R12 = 0x40000000;                 // 2.0
      F13 = F12 - F13;
      F9 = F9 * F13;
      F13 = F8 * F9;
      F13 = F12 - F13;
      F9 = F9 * F13;
      F13 = F8 * F9;
      F13 = F12 - F13;
      F9 = F9 * F13, R4 = DM(5, I2);
      R5 = DM(4, I2);                   // lo
      R0 = DM(1, I2);                   // mach
      R12 = 0x9;
      COMP(R0, R12);
      IF NE JUMP 0x83e56b;                   // -> wr_sm_else_623.
      R4 = DM(9, I2);                   // frames
      R5 = 0x0;
.GLOBAL wr_sm_else_623.;
wr_sm_else_623.:
      R12 = PASS R4;
      R4 = R12 - R5;
      F6 = FLOAT R4;
      F6 = F6 * F9;
      DM(0x2df794) = R6;
      R9 = DM(0x2df700);
      R12 = LSHIFT R9 BY 7;
      R13 = LSHIFT R9 BY 4;
      R12 = R12 + R13;
      R13 = LSHIFT R9 BY 1;
      R10 = R12 + R13;
      R12 = 0x25c586;
      R0 = R12 + R10;
      R12 = 0x2;
      R1 = R0 AND R12;
      R12 = -0x4;
      R0 = R0 AND R12;
      I1 = R0;
      R0 = DM(0, I1);
      R1 = PASS R1;
      IF EQ JUMP 0x83e59a;                   // -> wr_sm_else_624.
      R0 = LSHIFT R0 BY -16;
.GLOBAL wr_sm_else_624.;
wr_sm_else_624.:
      R12 = 0xffff;
      R0 = R0 AND R12;
      R0 = LSHIFT R0 BY -8;
      R12 = 0x0;
      R0 = R12 + R0;
      R0 = MAX(R0, R12);
      R12 = 0x7f;
      R0 = MIN(R0, R12);
      R0 = LSHIFT R0 BY -5;
      DM(0x2df724) = R0;
      R1 = 0x1;
      R12 = 0x2;
      COMP(R0, R12);
      IF GE JUMP 0x83e5bb;                   // -> wr_sm_else_625.
      R1 = -0x1;
.GLOBAL wr_sm_else_625.;
wr_sm_else_625.:
      DM(0x2df798) = R1;
      R9 = DM(0x2df700);
      R12 = LSHIFT R9 BY 7;
      R13 = LSHIFT R9 BY 4;
      R12 = R12 + R13;
      R13 = LSHIFT R9 BY 1;
      R10 = R12 + R13;
      R12 = 0x25c572;
      R0 = R12 + R10;
      R12 = 0x2;
      R1 = R0 AND R12;
      R12 = -0x4;
      R0 = R0 AND R12;
      I1 = R0;
      R4 = DM(0, I1);
      R1 = PASS R1;
      IF EQ JUMP 0x83e5e4;                   // -> wr_sm_else_626.
      R4 = LSHIFT R4 BY -16;
.GLOBAL wr_sm_else_626.;
wr_sm_else_626.:
      R12 = 0xffff;
      R4 = R4 AND R12;
      R4 = LSHIFT R4 BY -8;
      R12 = -0x4;
      R4 = R12 + R4;
      R12 = 0x0;
      R4 = MAX(R4, R12);
      R12 = 0x78;
      R4 = MIN(R4, R12);
      R5 = DM(0x2df730);
      R12 = 0x5;
      R5 = R12 + R5;
      R12 = 0x28;
      COMP(R4, R12);
      IF LT JUMP 0x83e608;                   // -> wr_sm_else_627.
      R12 = -0x1;
      R5 = R12 + R5;
.GLOBAL wr_sm_else_627.;
wr_sm_else_627.:
      R12 = 0x50;
      COMP(R4, R12);
      IF LT JUMP 0x83e612;                   // -> wr_sm_else_628.
      R12 = -0x1;
      R5 = R12 + R5;
.GLOBAL wr_sm_else_628.;
wr_sm_else_628.:
      R6 = 0x1;
      R6 = LSHIFT R6 BY R5;
      DM(0x2df7a4) = R6;
      R6 = 0x5265c00;
      R12 = 0x4;
      COMP(R5, R12);
      IF LT JUMP 0x83e625;                   // -> wr_sm_else_629.
      R6 = LSHIFT R6 BY -1;
.GLOBAL wr_sm_else_629.;
wr_sm_else_629.:
      R12 = 0x5;
      COMP(R5, R12);
      IF LT JUMP 0x83e62e;                   // -> wr_sm_else_630.
      R6 = LSHIFT R6 BY -1;
.GLOBAL wr_sm_else_630.;
wr_sm_else_630.:
      R12 = 0x6;
      COMP(R5, R12);
      IF LT JUMP 0x83e637;                   // -> wr_sm_else_631.
      R6 = LSHIFT R6 BY -1;
.GLOBAL wr_sm_else_631.;
wr_sm_else_631.:
      R12 = 0x7;
      COMP(R5, R12);
      IF LT JUMP 0x83e640;                   // -> wr_sm_else_632.
      R6 = LSHIFT R6 BY -1;
.GLOBAL wr_sm_else_632.;
wr_sm_else_632.:
      R12 = 0x8;
      COMP(R5, R12);
      IF LT JUMP 0x83e649;                   // -> wr_sm_else_633.
      R6 = LSHIFT R6 BY -1;
.GLOBAL wr_sm_else_633.;
wr_sm_else_633.:
      DM(0x2df7ac) = R6;
      R6 = DM(0x2df7a8);
      R6 = LSHIFT R6 BY 4;
      R4 = DM(0x2df730);
      R12 = 0x1;
      COMP(R4, R12);
      IF LT JUMP 0x83e65e;                   // -> wr_sm_else_634.
      R6 = LSHIFT R6 BY -1;
.GLOBAL wr_sm_else_634.;
wr_sm_else_634.:
      R12 = 0x2;
      COMP(R4, R12);
      IF LT JUMP 0x83e667;                   // -> wr_sm_else_635.
      R6 = LSHIFT R6 BY -1;
.GLOBAL wr_sm_else_635.;
wr_sm_else_635.:
      R12 = 0x3;
      COMP(R4, R12);
      IF LT JUMP 0x83e670;                   // -> wr_sm_else_636.
      R6 = LSHIFT R6 BY -1;
.GLOBAL wr_sm_else_636.;
wr_sm_else_636.:
      DM(0x2df7a8) = R6;
      R9 = DM(0x2df700);
      R12 = LSHIFT R9 BY 7;
      R13 = LSHIFT R9 BY 4;
      R12 = R12 + R13;
      R13 = LSHIFT R9 BY 1;
      R10 = R12 + R13;
      R12 = 0x25c588;
      R0 = R12 + R10;
      R12 = 0x2;
      R1 = R0 AND R12;
      R12 = -0x4;
      R0 = R0 AND R12;
      I1 = R0;
      R4 = DM(0, I1);
      R1 = PASS R1;
      IF EQ JUMP 0x83e699;                   // -> wr_sm_else_637.
      R4 = LSHIFT R4 BY -16;
.GLOBAL wr_sm_else_637.;
wr_sm_else_637.:
      R12 = 0xffff;
      R4 = R4 AND R12;
      R4 = LSHIFT R4 BY -8;
      R12 = 0x0;
      R4 = R12 + R4;
      R4 = MAX(R4, R12);
      R12 = 0x7f;
      R4 = MIN(R4, R12);
      R4 = LSHIFT R4 BY -5;
      DM(0x2df7a0) = R4;
      JUMP (M14, I12);
.GLOBAL wr_sm_sub_exp2.;
wr_sm_sub_exp2.:
      R12 = 0x41800000;                 // 16.0
      F15 = F15 + F12;
      F15 = F15 * F12;
      R12 = 0x0;
      F15 = MAX(F15, F12);
      R12 = 0x43ffffdf;                 // 511.9989929199219
      F15 = MIN(F15, F12);
      R0 = TRUNC F15;
      F1 = FLOAT R0;
      R0 = LSHIFT R0 BY 2;
      R12 = 0x2e0640;
      R0 = R12 + R0;
      I1 = R0;
      F1 = F15 - F1, R2 = DM(0, I1);
      R3 = DM(1, I1);
      F3 = F3 - F2;
      F3 = F1 * F3;
      F15 = F2 + F3;
      JUMP (M14, I12);
.GLOBAL wr_sm_sub_st_algo.;
wr_sm_sub_st_algo.:
      R9 = DM(0x2df700);
      R12 = LSHIFT R9 BY 7;
      R13 = LSHIFT R9 BY 4;
      R12 = R12 + R13;
      R13 = LSHIFT R9 BY 1;
      R10 = R12 + R13;
      R12 = 0x25c594;
      R0 = R12 + R10;
      R12 = 0x2;
      R1 = R0 AND R12;
      R12 = -0x4;
      R0 = R0 AND R12;
      I1 = R0;
      R8 = DM(0, I1);
      R1 = PASS R1;
      IF EQ JUMP 0x83e700;                   // -> wr_sm_else_638.
      R8 = LSHIFT R8 BY -16;
.GLOBAL wr_sm_else_638.;
wr_sm_else_638.:
      R12 = 0xffff;
      R8 = R8 AND R12;
      R5 = 0x0;
      R6 = 0x45000000;                  // 2048.0
      R7 = 0x44800000;                  // 1024.0
      R9 = 0x3a800000;                  // 0.0009765625
      R12 = 0x25b;
      COMP(R8, R12);
      IF NE JUMP 0x83e71e;                   // -> wr_sm_else_639.
      R6 = 0x45200000;                  // 2560.0
      R7 = 0x45000000;                  // 2048.0
      R9 = 0x3a000000;                  // 0.00048828125
.GLOBAL wr_sm_else_639.;
wr_sm_else_639.:
      R12 = 0x15b;
      COMP(R8, R12);
      IF NE JUMP 0x83e729;                   // -> wr_sm_else_640.
      R5 = 0x1;
      JUMP 0x83e72e;                         // -> wr_sm_fi_641.
.GLOBAL wr_sm_else_640.;
wr_sm_else_640.:
      R0 = -0x40800000;                 // -1.0
      DM(20, I2) = R0;                  // wacc
.GLOBAL wr_sm_fi_641.;
wr_sm_fi_641.:
      DM(0x2e6078) = R5;
      DM(0x2e607c) = R6;
      DM(0x2e6080) = R7;
      DM(0x2e6084) = R9;
      JUMP (M14, I12);
.GLOBAL wr_sm_sub_place.;
wr_sm_sub_place.:
      R1 = DM(0x2e6040);
      R0 = DM(0x2e6044);
      R0 = PASS R0;
      IF EQ JUMP 0x83e75e;                   // -> wr_sm_else_642.
      F0 = FLOAT R9;
      R12 = DM(0x2e606c);
      F0 = F0 * F12;
      R0 = TRUNC F0;
      R0 = R0 * R1 (SSI);
      R9 = R9 - R0;
      R9 = PASS R9;
      IF GE JUMP 0x83e756;                   // -> wr_sm_else_643.
      R9 = R9 + R1;
.GLOBAL wr_sm_else_643.;
wr_sm_else_643.:
      COMP(R9, R1);
      IF LT JUMP 0x83e75b;                   // -> wr_sm_else_644.
      R9 = R9 - R1;
.GLOBAL wr_sm_else_644.;
wr_sm_else_644.:
      JUMP 0x83e768;                         // -> wr_sm_fi_645.
.GLOBAL wr_sm_else_642.;
wr_sm_else_642.:
      R12 = DM(0x2e6054);
      R9 = MAX(R9, R12);
      R12 = DM(0x2e6048);
      R9 = MIN(R9, R12);
.GLOBAL wr_sm_fi_645.;
wr_sm_fi_645.:
      JUMP (M14, I12);
.GLOBAL wr_sm_sub_st_ends.;
wr_sm_sub_st_ends.:
      R0 = 0x3f800000;                  // 1.0
      DM(23, I2) = R0;                  // fg
      R0 = DM(0x2df71c);
      DM(22, I2) = R0;                  // fade
      R0 = 0x0;
      DM(0x2e6070) = R0;
      R0 = DM(0x2e6044);
      R0 = PASS R0;
      IF NE JUMP 0x83e7c3;                   // -> wr_sm_else_646.
      R8 = DM(0x2e6060);
      R12 = 0x0;
      F8 = FLOAT R8 BY R12;
      R0 = DM(0x2e6064);
      F8 = F8 + F0;
      R6 = DM(0x2e6040);
      F6 = FLOAT R6 BY R12;
      R1 = DM(0x2e6058);
      R2 = 0x42800000;                  // 64.0
      F3 = F1 * F2;
      F3 = F3 + F8;
      COMP(F3, F6);
      IF LT JUMP 0x83e7a1;                   // -> wr_sm_else_647.
      R0 = 0x1;
      DM(22, I2) = R0;                  // fade
.GLOBAL wr_sm_else_647.;
wr_sm_else_647.:
      R0 = DM(16, I2);                  // gp0
      F3 = F8 + F0;
      R0 = DM(0x2e605c);
      F0 = F0 * F2;
      F3 = F3 + F0;
      COMP(F3, F6);
      IF LT JUMP 0x83e7b2;                   // -> wr_sm_else_648.
      R0 = 0x1;
      DM(22, I2) = R0;                  // fade
.GLOBAL wr_sm_else_648.;
wr_sm_else_648.:
      R4 = DM(0x2e6080);
      F2 = F4 + F2;
      F3 = F1 * F2;
      F3 = F3 + F8;
      COMP(F3, F6);
      IF LT JUMP 0x83e7c3;                   // -> wr_sm_else_649.
      R0 = 0x1;
      DM(0x2e6070) = R0;
.GLOBAL wr_sm_else_649.;
wr_sm_else_649.:
.GLOBAL wr_sm_else_646.;
wr_sm_else_646.:
      JUMP (M14, I12);
.GLOBAL wr_sm_sub_st_scan_at.;
wr_sm_sub_st_scan_at.:
      R0 = DM(20, I2);                  // wacc
      F0 = PASS F0;
      IF GE JUMP 0x83e7d9;                   // -> wr_sm_else_650.
      R1 = 0x4e6e6b28;                  // 1000000000.0
      DM(14, I2) = R1;                  // spos
      DM(11, I2) = R1;                  // last
      DM(17, I2) = R0;                  // ph1
      R1 = 0x0;                         // 0.0
      DM(18, I2) = R1;                  // gp1
.GLOBAL wr_sm_else_650.;
wr_sm_else_650.:
      R15 = 0x0;
      R14 = 0x2e5400;
      R4 = DM(18, I2);                  // gp1
      R5 = DM(11, I2);                  // last
      R0 = DM(16, I2);                  // gp0
      F0 = F0 + F4;
      R1 = DM(0x2e6064);
      F0 = F0 + F1;
      R9 = TRUNC F0;
      R0 = DM(0x2e6060);
      R9 = R9 + R0;
      R10 = 0x4;
      R0 = DM(0x2e605c);
      R12 = 0x40000000;                 // 2.0
      COMP(F0, F12);
      IF LE JUMP 0x83e7fd;                   // -> wr_sm_else_651.
      R10 = 0x8;
.GLOBAL wr_sm_else_651.;
wr_sm_else_651.:
      DM(0x2e6088) = R10;
      R12 = 0x45800000;                 // 4096.0
      R6 = 0x4cbebc20;                  // 100000000.0
      COMP(F4, F12);
      IF GT JUMP 0x83e810;                   // -> wr_sm_else_652.
      COMP(F5, F6);
      IF LE JUMP 0x83e810;                   // -> wr_sm_else_653.
      R15 = 0x20;
.GLOBAL wr_sm_else_653.;
wr_sm_else_653.:
.GLOBAL wr_sm_else_652.;
wr_sm_else_652.:
      JUMP (M14, I12);
.GLOBAL wr_sm_sub_places.;
wr_sm_sub_places.:
      R2 = DM(0x2e6040);
      R3 = DM(0x2e6044);
      R6 = DM(0x2e6048);
      R5 = DM(0x2e604c);
      R7 = DM(0x2e6050);
      R4 = LSHIFT R1 BY 1;
      R8 = LSHIFT R15 BY -1;
      S1 = R1;
      S2 = R2;
      S3 = R3;
      S4 = R4;
      S5 = R5;
      S6 = R6;
      S7 = R7;
      S8 = R8;
      S9 = R9;
      R1 = 0x0;
      I3 = R14;
      BIT SET MODE1 0xA00000;
      NOP;
      R9 = R9 + R1;
      LCNTR = R8, DO wr_sm_hwend_654. UNTIL LCE;
      COMP(R9, R2);
      IF GE R9 = R9 - R3;
      R12 = MIN(R9, R6);
      R12 = R12 * R5 (SSI);
      R12 = R12 + R7;
.GLOBAL wr_sm_hwend_654.;
wr_sm_hwend_654.:
      R9 = R9 + R4, DM(I3, 2) = F12;
      BIT CLR MODE1 0xA00000;
      NOP;
      I0 = R14;
      R13 = LSHIFT R15 BY -2;
      M3 = 0x1;
      M0 = -0x3;
      JUMP (M14, I12);
.GLOBAL wr_sm_sub_words.;
wr_sm_sub_words.:
      R0 = DM(13, I2);                  // fmt
      R12 = -0x4;
      R6 = 0x10;
      R4 = 0x0;
      R1 = 0x1;
      COMP(R0, R1);
      IF NE JUMP 0x83e8e6;                   // -> wr_sm_else_655.
      LCNTR = R13, DO wr_sm_hwend_656. UNTIL LCE;
      R0 = DM(I0, M6);
      R2 = PASS R2, R1 = DM(I0, M3);
      R2 = DM(I0, M6);
      R4 = PASS R4, R3 = DM(I0, M0);
      R8 = R0 AND R12;
      I1 = R8;
      R9 = R1 AND R12;
      I3 = R9;
      R10 = R2 AND R12;
      I4 = R10;
      R11 = R3 AND R12;
      I5 = R11;
      R8 = DM(0, I1);
      R9 = DM(0, I3);
      R10 = DM(0, I4);
      R11 = DM(0, I5);
      R0 = LSHIFT R0 BY 3;
      R0 = R0 AND R6;
      R0 = R4 - R0;
      R8 = LSHIFT R8 BY R0;
      R1 = LSHIFT R1 BY 3;
      R1 = R1 AND R6;
      R1 = R4 - R1;
      R9 = LSHIFT R9 BY R1;
      R2 = LSHIFT R2 BY 3;
      R2 = R2 AND R6;
      R2 = R4 - R2;
      R10 = LSHIFT R10 BY R2;
      R3 = LSHIFT R3 BY 3;
      R3 = R3 AND R6;
      R3 = R4 - R3;
      R11 = LSHIFT R11 BY R3;
      DM(I0, M6) = R8;
      R10 = PASS R10, DM(I0, M3) = R9;
      DM(I0, M6) = R10;
.GLOBAL wr_sm_hwend_656.;
wr_sm_hwend_656.:
      R12 = PASS R12, DM(I0, M3) = R11;
      JUMP 0x83e919;                         // -> wr_sm_fi_657.
.GLOBAL wr_sm_else_655.;
wr_sm_else_655.:
      LCNTR = R13, DO wr_sm_hwend_658. UNTIL LCE;
      R0 = DM(I0, M6);
      R2 = PASS R2, R1 = DM(I0, M3);
      R2 = DM(I0, M6);
      R4 = PASS R4, R3 = DM(I0, M0);
      I1 = R0;
      I3 = R1;
      I4 = R2;
      I5 = R3;
      R8 = DM(0, I1);
      R9 = DM(0, I3);
      R10 = DM(0, I4);
      R11 = DM(0, I5);
      DM(I0, M6) = R8;
      R10 = PASS R10, DM(I0, M3) = R9;
      DM(I0, M6) = R10;
.GLOBAL wr_sm_hwend_658.;
wr_sm_hwend_658.:
      R12 = PASS R12, DM(I0, M3) = R11;
.GLOBAL wr_sm_fi_657.;
wr_sm_fi_657.:
      JUMP (M14, I12);
.GLOBAL wr_sm_sub_floats.;
wr_sm_sub_floats.:
      R5 = 0x10000;
      R6 = -0x10000;
      R7 = -0x1f;
      R8 = LSHIFT R15 BY -1;
      R0 = DM(13, I2);                  // fmt
      R0 = PASS R0;
      IF EQ JUMP 0x83e989;                   // -> wr_sm_else_659.
      R12 = 0x2;
      COMP(R0, R12);
      IF NE JUMP 0x83e963;                   // -> wr_sm_else_660.
      R7 = -0x20;
      S5 = R5;
      S6 = R6;
      S7 = R7;
      S8 = R8;
      I0 = R14;
      I3 = R14;
      BIT SET MODE1 0xA00000;
      NOP;
      LCNTR = R8, DO wr_sm_hwend_661. UNTIL LCE;
      R1 = PASS R1, R0 = DM(I0, 2);
      R2 = R0 * R5 (SSI);
      R3 = R0 AND R6;
      F2 = FLOAT R2 BY R7;
      F3 = FLOAT R3 BY R7;
      F2 = F2 + F3;
.GLOBAL wr_sm_hwend_661.;
wr_sm_hwend_661.:
      R2 = PASS R2, DM(I3, 2) = R2;
      BIT CLR MODE1 0xA00000;
      NOP;
      JUMP 0x83e986;                         // -> wr_sm_fi_662.
.GLOBAL wr_sm_else_660.;
wr_sm_else_660.:
      S5 = R5;
      S6 = R6;
      S7 = R7;
      S8 = R8;
      I0 = R14;
      I3 = R14;
      BIT SET MODE1 0xA00000;
      NOP;
      LCNTR = R8, DO wr_sm_hwend_663. UNTIL LCE;
      R1 = PASS R1, R0 = DM(I0, 2);
      R2 = R0 * R5 (SSI);
      F2 = FLOAT R2 BY R7;
.GLOBAL wr_sm_hwend_663.;
wr_sm_hwend_663.:
      R2 = PASS R2, DM(I3, 2) = R2;
      BIT CLR MODE1 0xA00000;
      NOP;
.GLOBAL wr_sm_fi_662.;
wr_sm_fi_662.:
      JUMP 0x83e989;                         // -> wr_sm_fi_664.
.GLOBAL wr_sm_else_659.;
wr_sm_else_659.:
.GLOBAL wr_sm_fi_664.;
wr_sm_fi_664.:
      JUMP (M14, I12);
.GLOBAL wr_sm_sub_st_beats.;
wr_sm_sub_st_beats.:
      R15 = PASS R15;
      IF EQ JUMP 0x83ea69;                   // -> wr_sm_else_665.
      I0 = R14;
      R5 = 0x0;                         // 0.0
      R6 = 0x0;                         // 0.0
      R1 = DM(I0, M6);
      R12 = 0x1f;
      LCNTR = R12, DO wr_sm_hwend_666. UNTIL LCE;
      R0 = DM(I0, M6);
      F2 = F0 - F1;
      F2 = ABS F2;
      F5 = MAX(F5, F2);
      F3 = ABS F0;
      F6 = MAX(F6, F3);
.GLOBAL wr_sm_hwend_666.;
wr_sm_hwend_666.:
      F1 = PASS F0;
      R7 = DM(20, I2);                  // wacc
      R8 = DM(21, I2);                  // rel
      F7 = PASS F7;
      IF GE JUMP 0x83e9bd;                   // -> wr_sm_else_667.
      F7 = PASS F5;
      F8 = PASS F6;
.GLOBAL wr_sm_else_667.;
wr_sm_else_667.:
      R15 = 0x0;
      R12 = 0x40000000;                 // 2.0
      F9 = F8 * F12;
      R12 = 0x3ca3d70a;                 // 0.019999999552965164
      F9 = F9 + F12;
      COMP(F6, F9);
      IF LE JUMP 0x83e9d2;                   // -> wr_sm_else_668.
      R15 = 0x1;
      R3 = 0x0;                         // 0.0
      F4 = PASS F6;
.GLOBAL wr_sm_else_668.;
wr_sm_else_668.:
      R12 = 0x40000000;                 // 2.0
      F9 = F7 * F12;
      R12 = 0x3c23d70a;                 // 0.009999999776482582
      F9 = F9 + F12;
      COMP(F5, F9);
      IF LE JUMP 0x83e9e6;                   // -> wr_sm_else_669.
      R15 = 0x1;
      R3 = 0x3f800000;                  // 1.0
      F4 = PASS F5;
.GLOBAL wr_sm_else_669.;
wr_sm_else_669.:
      R9 = DM(14, I2);                  // spos
      R12 = 0x4cbebc20;                 // 100000000.0
      COMP(F9, F12);
      IF LE JUMP 0x83e9f1;                   // -> wr_sm_else_670.
      R9 = DM(17, I2);                  // ph1
.GLOBAL wr_sm_else_670.;
wr_sm_else_670.:
      R11 = DM(18, I2);                 // gp1
      F9 = F11 - F9;
      R12 = 0x45160000;                 // 2400.0
      COMP(F9, F12);
      IF GT JUMP 0x83e9fe;                   // -> wr_sm_else_671.
      R15 = 0x0;
.GLOBAL wr_sm_else_671.;
wr_sm_else_671.:
      R10 = DM(0x2e6088);
      F10 = FLOAT R10;
      R12 = 0x7c;
      R14 = R14 + R12;
      I0 = R14;
      R14 = 0x0;
      R15 = PASS R15;
      IF EQ JUMP 0x83ea52;                   // -> wr_sm_else_672.
      R12 = 0x3e99999a;                 // 0.30000001192092896
      F4 = F4 * F12;
      R9 = 0x41f80000;                  // 31.0
      F13 = PASS F9;
      R15 = 0x3f800000;                 // 1.0
      R1 = PASS R1, R0 = DM(I0, -1);
      R12 = 0x1f;
      LCNTR = R12, DO wr_sm_hwend_673. UNTIL LCE;
      R2 = PASS R2, R1 = DM(I0, -1);
      F2 = F1 * F3;
      F2 = F0 - F2;
      F2 = ABS F2;
      F2 = F2 - F4;
      IF GT F13 = PASS F9;
      F0 = PASS F1;
.GLOBAL wr_sm_hwend_673.;
wr_sm_hwend_673.:
      F9 = F9 - F15;
      F13 = F13 * F10;
      F13 = F13 + F11;
      R12 = 0x41c00000;                 // 24.0
      F13 = F13 - F12, R0 = DM(14, I2);
      R12 = 0x4cbebc20;                 // 100000000.0
      COMP(F0, F12);
      IF LE JUMP 0x83ea50;                   // -> wr_sm_else_674.
      DM(14, I2) = R13;                 // spos
      R14 = 0x1;
      JUMP 0x83ea52;                         // -> wr_sm_fi_675.
.GLOBAL wr_sm_else_674.;
wr_sm_else_674.:
      DM(11, I2) = R13;                 // last
.GLOBAL wr_sm_fi_675.;
wr_sm_fi_675.:
.GLOBAL wr_sm_else_672.;
wr_sm_else_672.:
      R12 = 0x3f6e147b;                 // 0.9300000071525574
      F7 = F7 * F12;
      F7 = MAX(F7, F5);
      F8 = F8 * F12, DM(20, I2) = R7;   // wacc
      F8 = MAX(F8, F6);
      DM(21, I2) = R8;                  // rel
      R12 = 0x41f80000;                 // 31.0
      F10 = F10 * F12;
      F10 = F10 + F11;
      DM(18, I2) = R10;                 // gp1
      JUMP 0x83ea6b;                         // -> wr_sm_fi_676.
.GLOBAL wr_sm_else_665.;
wr_sm_else_665.:
      R14 = 0x0;
.GLOBAL wr_sm_fi_676.;
wr_sm_fi_676.:
      R4 = DM(14, I2);                  // spos
      F4 = PASS F4;
      IF GT JUMP 0x83ea7f;                   // -> wr_sm_else_677.
      DM(17, I2) = R4;                  // ph1
      R4 = DM(11, I2);                  // last
      DM(14, I2) = R4;                  // spos
      R1 = 0x4e6e6b28;                  // 1000000000.0
      DM(11, I2) = R1;                  // last
      R14 = 0x1;
.GLOBAL wr_sm_else_677.;
wr_sm_else_677.:
      R15 = 0x0;
      R7 = DM(0x2e605c);
      R12 = 0x43200000;                 // 160.0
      F5 = F7 * F12;
      R12 = 0x42400000;                 // 48.0
      F6 = F7 * F12, R0 = DM(24, I2);
      R0 = PASS R0;
      IF NE JUMP 0x83eadb;                   // -> wr_sm_else_678.
      COMP(F4, F5);
      IF GE JUMP 0x83eadb;                   // -> wr_sm_else_679.
      COMP(F4, F6);
      IF LT JUMP 0x83eadb;                   // -> wr_sm_else_680.
      R12 = 0x7ef311c7;
      R5 = R12 - R7;
      F13 = F7 * F5;
      R12 = 0x40000000;                 // 2.0
      F13 = F12 - F13;
      F5 = F5 * F13;
      F13 = F7 * F5;
      F13 = F12 - F13;
      F5 = F5 * F13;
      F13 = F7 * F5;
      F13 = F12 - F13;
      F5 = F5 * F13;
      F5 = F5 * F4;
      R1 = DM(0x2e6058);
      F1 = F1 * F5, R0 = DM(16, I2);
      F0 = F0 + F4;
      F0 = F0 - F1;
      R1 = 0x0;
      R8 = FIX F0 BY R1;
      R13 = 0x3c000000;                 // 0.0078125
      R12 = 0x43000000;                 // 128.0
      COMP(F5, F12);
      IF GE JUMP 0x83eacc;                   // -> wr_sm_else_681.
      R13 = 0x3d000000;                 // 0.03125
.GLOBAL wr_sm_else_681.;
wr_sm_else_681.:
      R0 = MAX(R8, R1);
      R1 = R1 - R8;
      R0 = MAX(R0, R1);
      R12 = 0x1;
      COMP(R0, R12);
      IF LE JUMP 0x83eadb;                   // -> wr_sm_else_682.
      R15 = 0x1;
      R14 = 0x1;
.GLOBAL wr_sm_else_682.;
wr_sm_else_682.:
.GLOBAL wr_sm_else_680.;
wr_sm_else_680.:
.GLOBAL wr_sm_else_679.;
wr_sm_else_679.:
.GLOBAL wr_sm_else_678.;
wr_sm_else_678.:
      R14 = PASS R14;
      IF EQ JUMP 0x83eaf6;                   // -> wr_sm_else_683.
      R0 = 0x0;
      DM(19, I2) = R0;                  // seg
      R0 = DM(0x2df700);
      R12 = 0x1;
      R0 = R12 + R0;
      R1 = DM(0x200a17e0);
      COMP(R0, R1);
      IF NE JUMP 0x83eaf6;                   // -> wr_sm_else_684.
      R0 = 0x0;
      DM(0x200a17e0) = R0;
.GLOBAL wr_sm_else_684.;
wr_sm_else_684.:
.GLOBAL wr_sm_else_683.;
wr_sm_else_683.:
      JUMP (M14, I12);
.GLOBAL wr_sm_sub_st_due.;
wr_sm_sub_st_due.:
      R15 = 0x0;
      R8 = DM(25, I2);                  // jj
      R4 = DM(15, I2);                  // ph0
      R12 = 0x0;
      F4 = FLOAT R4 BY R12, R0 = DM(19, I2);
      R1 = DM(24, I2);                  // dg
      R7 = DM(0x2e6080);
      R13 = DM(0x2e6084);
      R0 = PASS R0;
      IF LE JUMP 0x83eb59;                   // -> wr_sm_else_685.
      COMP(F4, F7);
      IF LT JUMP 0x83eb59;                   // -> wr_sm_else_686.
      R1 = PASS R1;
      IF NE JUMP 0x83eb59;                   // -> wr_sm_else_687.
      R5 = DM(0x2e6070);
      R6 = DM(0x2e607c);
      COMP(F4, F6);
      IF LT JUMP 0x83eb23;                   // -> wr_sm_else_688.
      R5 = 0x1;
.GLOBAL wr_sm_else_688.;
wr_sm_else_688.:
      R0 = DM(0x2e6078);
      R0 = PASS R0;
      IF EQ JUMP 0x83eb53;                   // -> wr_sm_else_689.
      R4 = DM(14, I2);                  // spos
      R0 = DM(16, I2);                  // gp0
      F0 = F0 + F4;
      R7 = DM(0x2e6080);
      R12 = 0x42800000;                 // 64.0
      F1 = F7 + F12;
      R6 = DM(0x2e6058);
      F1 = F1 * F6;
      COMP(F0, F1);
      IF GT JUMP 0x83eb41;                   // -> wr_sm_else_690.
      R5 = 0x1;
.GLOBAL wr_sm_else_690.;
wr_sm_else_690.:
      R12 = 0x43200000;                 // 160.0
      F7 = F7 + F12;
      R6 = DM(0x2e605c);
      F7 = F7 * F6;
      COMP(F4, F7);
      IF GE JUMP 0x83eb53;                   // -> wr_sm_else_691.
      R8 = PASS R8;
      IF EQ JUMP 0x83eb53;                   // -> wr_sm_else_692.
      R5 = 0x0;
.GLOBAL wr_sm_else_692.;
wr_sm_else_692.:
.GLOBAL wr_sm_else_691.;
wr_sm_else_691.:
.GLOBAL wr_sm_else_689.;
wr_sm_else_689.:
      R5 = PASS R5;
      IF EQ JUMP 0x83eb59;                   // -> wr_sm_else_693.
      R15 = 0x1;
.GLOBAL wr_sm_else_693.;
wr_sm_else_693.:
.GLOBAL wr_sm_else_687.;
wr_sm_else_687.:
.GLOBAL wr_sm_else_686.;
wr_sm_else_686.:
.GLOBAL wr_sm_else_685.;
wr_sm_else_685.:
      JUMP (M14, I12);
.GLOBAL wr_sm_sub_pick.;
wr_sm_sub_pick.:
      R9 = 0x3f800000;                  // 1.0
      S9 = R9;
      R9 = 0x0;                         // 0.0
      R1 = 0x40000000;                  // 2.0
      R5 = 0x3f800000;                  // 1.0
      R7 = -0x2c972b5b;                 // -999999995904.0
      R13 = 0x0;                        // 0.0
      S1 = R1;
      S5 = R5;
      S7 = R7;
      S8 = R8;
      S11 = R11;
      S13 = R13;
      S14 = R14;
      R12 = 0x2e6030;
      I4 = R12;
      BIT SET MODE1 0xA00000;
      NOP;
      R10 = DM(0, I4);
      LCNTR = R8, DO wr_sm_hwend_694. UNTIL LCE;
      R1 = PASS R1, F0 = DM(I0, M3);
      F2 = ABS F0;
      F2 = F0 * F2;
      R5 = PASS R5, F4 = DM(I3, M3);
      F4 = F4 + F11;
      F3 = ABS F10;
      F3 = F3 * F4;
      F2 = F2 - F3;
      F6 = F2 * F5;
      F12 = F7 * F4;
      F15 = F6 - F12;
      IF GT F7 = PASS F2;
      F15 = F6 - F12;
      IF GT F5 = PASS F4;
      F15 = F6 - F12;
      IF GT F13 = PASS F9;
      F9 = F9 + F1;
.GLOBAL wr_sm_hwend_694.;
wr_sm_hwend_694.:
      F10 = F10 + F14;
      DM(0, I4) = R13;
      DM(2, I4) = R7;
      BIT CLR MODE1 0xA00000;
      NOP;
      R12 = 0x2e5400;
      I3 = R12;
      BIT SET MODE1 0xA00000;
      NOP;
      DM(0, I3) = R5;
      BIT CLR MODE1 0xA00000;
      NOP;
      R4 = DM(0x2e5404);
      R13 = DM(0x2e6030);
      R3 = DM(0x2e6034);
      R6 = DM(0x2e6038);
      R7 = DM(0x2e603c);
      F0 = F7 * F5;
      F1 = F6 * F4;
      COMP(F0, F1);
      IF LE JUMP 0x83ebef;                   // -> wr_sm_else_695.
      F13 = PASS F3;
.GLOBAL wr_sm_else_695.;
wr_sm_else_695.:
      JUMP (M14, I12);
.GLOBAL wr_sm_sub_st_when.;
wr_sm_sub_st_when.:
      R0 = DM(15, I2);                  // ph0
      F0 = FLOAT R0;
      R5 = DM(0x2e607c);
      F5 = F5 - F0;
      R6 = DM(0x2e6060);
      F6 = FLOAT R6;
      R0 = DM(0x2e6064);
      F6 = F6 + F0;
      R7 = DM(0x2e6058);
      R8 = DM(0x2e6040);
      F8 = FLOAT R8;
      R12 = 0x7ef311c7;
      R9 = R12 - R7;
      F13 = F7 * F9;
      R12 = 0x40000000;                 // 2.0
      F13 = F12 - F13;
      F9 = F9 * F13;
      F13 = F7 * F9;
      F13 = F12 - F13;
      F9 = F9 * F13;
      F13 = F7 * F9;
      F13 = F12 - F13;
      F9 = F9 * F13;
      R4 = DM(0x2e6080);
      R12 = 0x42800000;                 // 64.0
      F4 = F4 + F12;
      R3 = DM(0x2e6044);
      R3 = PASS R3;
      IF NE JUMP 0x83ec35;                   // -> wr_sm_else_696.
      F1 = F8 - F6;
      F1 = F1 * F9;
      F1 = F1 - F4;
      F5 = MIN(F5, F1);
.GLOBAL wr_sm_else_696.;
wr_sm_else_696.:
      R3 = DM(0x2e6078);
      R3 = PASS R3;
      IF EQ JUMP 0x83ec4e;                   // -> wr_sm_else_697.
      R0 = DM(14, I2);                  // spos
      R1 = DM(16, I2);                  // gp0
      F1 = F1 + F0;
      R3 = DM(0x2e605c);
      F3 = F3 * F1;
      F0 = F0 * F7;
      COMP(F3, F0);
      IF GE JUMP 0x83ec4e;                   // -> wr_sm_else_698.
      F1 = F1 * F9;
      F1 = F1 - F4;
      F5 = MIN(F5, F1);
.GLOBAL wr_sm_else_698.;
wr_sm_else_698.:
.GLOBAL wr_sm_else_697.;
wr_sm_else_697.:
      JUMP (M14, I12);
.GLOBAL wr_sm_sub_st_bounds.;
wr_sm_sub_st_bounds.:
      R3 = DM(17, I2);                  // ph1
      R4 = DM(14, I2);                  // spos
      R6 = DM(11, I2);                  // last
      R9 = DM(0x2e605c);
      R8 = DM(0x2e6080);
      F8 = F8 + F5;
      F8 = F8 * F9;
      COMP(F4, F8);
      IF GT JUMP 0x83ec6f;                   // -> wr_sm_else_699.
      F3 = PASS F4;
      F4 = PASS F6;
      COMP(F4, F8);
      IF GT JUMP 0x83ec6f;                   // -> wr_sm_else_700.
      F3 = PASS F4;
      R4 = 0x4e6e6b28;                  // 1000000000.0
.GLOBAL wr_sm_else_700.;
wr_sm_else_700.:
.GLOBAL wr_sm_else_699.;
wr_sm_else_699.:
      F11 = F9 * F5;
      F11 = F2 - F11;
      F3 = F3 + F11;
      R12 = 0x44700000;                 // 960.0
      F3 = F3 + F12;
      R12 = 0x43c00000;                 // 384.0
      F12 = F12 + F2;
      F3 = MIN(F3, F12);
      F0 = MAX(F0, F3);
      R12 = 0x7ef311c7;
      R8 = R12 - R9;
      F13 = F9 * F8;
      R12 = 0x40000000;                 // 2.0
      F13 = F12 - F13;
      F8 = F8 * F13;
      F13 = F9 * F8;
      F13 = F12 - F13;
      F8 = F8 * F13;
      F13 = F9 * F8;
      F13 = F12 - F13;
      F8 = F8 * F13;
      F8 = F8 * F4;
      F8 = F8 - F5;
      R12 = 0x0;                        // 0.0
      F8 = MAX(F8, F12);
      R12 = 0x454c0000;                 // 3264.0
      F8 = MIN(F8, F12);
      F8 = F8 * F7;
      F4 = F4 + F11;
      F4 = F4 - F8;
      F1 = MIN(F1, F4);
      JUMP (M14, I12);
.GLOBAL wr_sm_sub_correlate.;
wr_sm_sub_correlate.:
      R14 = 0x2e5500;
      R10 = 0x2e5780;
      R2 = 0x2e5400;
      R3 = 0x10;
      R7 = 0x0;                         // 0.0
      S3 = R3;
      S7 = R7;
      M3 = 0x2;
      R15 = 0x18;
.GLOBAL wr_sm_loop_701.;
wr_sm_loop_701.:
      I0 = R2;
      I3 = R14;
      I5 = R10;
      BIT SET MODE1 0xA00000;
      NOP;
      F8 = PASS F7, R0 = DM(I0, 2);
      F9 = PASS F7, R4 = DM(I3, 2);
      F13 = PASS F7;
      LCNTR = R3, DO wr_sm_hwend_702. UNTIL LCE;
      F12 = F0 * F4, F9 = F9 + F13, F5 = DM(I3, M3);
      F13 = F0 * F5, F8 = F8 + F12, F0 = DM(I0, M3);
      F12 = F0 * F5, F9 = F9 + F13, F4 = DM(I3, M3);
.GLOBAL wr_sm_hwend_702.;
wr_sm_hwend_702.:
      F13 = F0 * F4, F8 = F8 + F12, F0 = DM(I0, M3);
      F9 = F9 + F13;
      DM(0, I5) = R8;
      DM(2, I5) = R9;
      BIT CLR MODE1 0xA00000;
      NOP;
      R12 = 0x10;
      R14 = R14 + R12;
      R10 = R10 + R12;
      R15 = R15 - 1;
      IF NE JUMP 0x83ecbe;                   // -> wr_sm_loop_701.
      JUMP (M14, I12);
.GLOBAL wr_sm_sub_taps.;
wr_sm_sub_taps.:
      R2 = DM(0x2e6040);
      R3 = DM(0x2e6044);
      R6 = DM(0x2e6048);
      R5 = DM(0x2e604c);
      R7 = DM(0x2e6050);
      R10 = DM(0x2e6064);
      R14 = DM(0x2e6058);
      R4 = 0x3f800000;                  // 1.0
      S4 = R4;
      R4 = -0x40800000;                 // -1.0
      R8 = 0x0;                         // 0.0
      S8 = R8;
      R8 = 0x3f800000;                  // 1.0
      R1 = 0x1;
      S1 = R1;
      R1 = 0x0;
      R11 = 0x20;
      S2 = R2;
      S3 = R3;
      S5 = R5;
      S6 = R6;
      S7 = R7;
      S9 = R9;
      S10 = R10;
      S11 = R11;
      S13 = R13;
      S14 = R14;
      S15 = R15;
      R12 = 0x2e5860;
      I3 = R12;
      I0 = R12;
      BIT SET MODE1 0xA00000;
      NOP;
      R9 = R9 + R1;
      LCNTR = R11, DO wr_sm_hwend_703. UNTIL LCE;
      COMP(R9, R2);
      IF GE R9 = R9 - R3;
      R12 = MIN(R9, R6);
      R12 = R12 * R5 (SSI);
      R12 = R12 + R7;
      F1 = F10 * F4, DM(I3, 2) = F12;
      F1 = F8 + F1;
      F1 = F1 * F15;
      F10 = F10 + F14, DM(I3, 2) = F1;
      R0 = TRUNC F10;
      F1 = FLOAT R0;
      F10 = F10 - F1;
      R9 = R9 + R0;
.GLOBAL wr_sm_hwend_703.;
wr_sm_hwend_703.:
      F15 = F15 + F13;
      BIT CLR MODE1 0xA00000;
      NOP;
      DM(0x2e6030) = R9;
      DM(0x2e6034) = R10;
      R13 = 0x10;
      M3 = 0x3;
      M0 = -0x5;
      JUMP (M14, I12);
.GLOBAL wr_sm_sub_products.;
wr_sm_sub_products.:
      R6 = -0x10000;
      R7 = -0x1f;
      R11 = 0x20;
      R5 = 0x1;
      S5 = R5;
      S6 = R6;
      S7 = R7;
      S11 = R11;
      R5 = 0x10000;
      I3 = 0x2e5760;
      R12 = 0x2e5860;
      I0 = R12;
      I1 = R12;
      R0 = DM(13, I2);                  // fmt
      R0 = PASS R0;
      IF EQ JUMP 0x83ee00;                   // -> wr_sm_else_704.
      R12 = 0x2;
      COMP(R0, R12);
      IF NE JUMP 0x83edde;                   // -> wr_sm_else_705.
      BIT SET MODE1 0xA00000;
      NOP;
      LCNTR = R11, DO wr_sm_hwend_706. UNTIL LCE;
      R0 = DM(I1, M6);
      R1 = DM(I1, M6);
      R2 = R0 * R5 (SSI);
      R2 = R2 AND R6, R4 = DM(I1, M6);
      F2 = FLOAT R2 BY R7, R8 = DM(I1, M6);
      R9 = R1 * R5 (SSI);
      R9 = R9 AND R6;
      F9 = FLOAT R9 BY R7;
      F2 = F2 * F4;
      F9 = F9 * F8;
      F2 = F2 + F9, R3 = DM(0, I3);
      F3 = F3 + F2;
.GLOBAL wr_sm_hwend_706.;
wr_sm_hwend_706.:
      R3 = PASS R3, DM(I3, 2) = R3;
      BIT CLR MODE1 0xA00000;
      NOP;
      JUMP 0x83edfd;                         // -> wr_sm_fi_707.
.GLOBAL wr_sm_else_705.;
wr_sm_else_705.:
      S5 = R5;
      BIT SET MODE1 0xA00000;
      NOP;
      LCNTR = R11, DO wr_sm_hwend_708. UNTIL LCE;
      R1 = PASS R1, R0 = DM(I0, 2);
      R2 = R0 * R5 (SSI);
      F2 = FLOAT R2 BY R7, R4 = DM(I0, 2);
      F2 = F2 * F4, R3 = DM(0, I3);
      F3 = F3 + F2;
.GLOBAL wr_sm_hwend_708.;
wr_sm_hwend_708.:
      R3 = PASS R3, DM(I3, 2) = R3;
      BIT CLR MODE1 0xA00000;
      NOP;
.GLOBAL wr_sm_fi_707.;
wr_sm_fi_707.:
      JUMP 0x83ee1a;                         // -> wr_sm_fi_709.
.GLOBAL wr_sm_else_704.;
wr_sm_else_704.:
      BIT SET MODE1 0xA00000;
      NOP;
      LCNTR = R11, DO wr_sm_hwend_710. UNTIL LCE;
      R1 = PASS R1, R0 = DM(I0, 2);
      R5 = PASS R5, R4 = DM(I0, 2);
      F2 = F0 * F4, R3 = DM(0, I3);
      F3 = F3 + F2;
.GLOBAL wr_sm_hwend_710.;
wr_sm_hwend_710.:
      R3 = PASS R3, DM(I3, 2) = R3;
      BIT CLR MODE1 0xA00000;
      NOP;
.GLOBAL wr_sm_fi_709.;
wr_sm_fi_709.:
      JUMP (M14, I12);
.GLOBAL wr_sm_sub_st_clock.;
wr_sm_sub_st_clock.:
      R4 = DM(15, I2);                  // ph0
      R12 = 0x20;
      R4 = R12 + R4;
      DM(15, I2) = R4;                  // ph0
      F4 = FLOAT R4, R0 = DM(27, I2);
      F4 = F4 * F0;
      R12 = 0x3f800000;                 // 1.0
      COMP(F4, F12);
      IF LT JUMP 0x83ee33;                   // -> wr_sm_else_711.
      R0 = 0x0;
      DM(24, I2) = R0;                  // dg
.GLOBAL wr_sm_else_711.;
wr_sm_else_711.:
      R4 = DM(0x2e605c);
      R1 = DM(0x2e6058);
      F0 = F4 - F1;
      R12 = 0x42000000;                 // 32.0
      F0 = F0 * F12, R1 = DM(16, I2);
      F1 = F1 + F0;
      DM(16, I2) = R1;                  // gp0
      R0 = DM(0x2e6078);
      R0 = PASS R0;
      IF EQ JUMP 0x83ee60;                   // -> wr_sm_else_712.
      F4 = F4 * F12, R1 = DM(14, I2);
      F1 = F1 - F4;
      DM(14, I2) = R1;                  // spos
      R1 = DM(11, I2);                  // last
      F1 = F1 - F4;
      DM(11, I2) = R1;                  // last
      R1 = DM(17, I2);                  // ph1
      F1 = F1 - F4;
      DM(17, I2) = R1;                  // ph1
      R1 = DM(18, I2);                  // gp1
      F1 = F1 - F4;
      DM(18, I2) = R1;                  // gp1
.GLOBAL wr_sm_else_712.;
wr_sm_else_712.:
      JUMP (M14, I12);
.GLOBAL wr_sm_sub_pair_kernel.;
wr_sm_sub_pair_kernel.:
      R9 = 0x43800000;
      R5 = 0x18;
      R13 = 0x300000;
      R4 = 0x47000000;
      R15 = -0xf;
      R0 = 0x38000000;
      S0 = R0;
      S2 = R2;
      S4 = R4;
      S5 = R5;
      S8 = R8;
      S9 = R9;
      S10 = R10;
      S13 = R13;
      S14 = R14;
      S15 = R15;
      BIT SET MODE1 0xA00000;
      NOP;
      F7 = F10 * F9;
      R7 = TRUNC F7;
      R7 = R7 * R5 (SSI);
      R6 = R13 + R7;
      I1 = R6;
      LCNTR = R2, DO wr_sm_hwend_713. UNTIL LCE;
      F11 = F2 * F4, F10 = F10 + F14, F6 = DM(-6, I0);
      R7 = TRUNC F10, F1 = DM(-8, I0);
      R12 = R7 * R8 (SSI), F3 = DM(-10, I0);
      F12 = FLOAT R7, M4 = R12;
      R11 = TRUNC F11, F7 = DM(I1, M6);
      F12 = F3 * F7, F10 = F10 - F12, F7 = DM(I1, M6);
      F11 = F1 * F7, F1 = FLOAT R11 BY R15, F3 = DM(I1, M6);
      F7 = F10 * F9;
      F12 = F3 * F6, F11 = F11 + F12, F3 = DM(I1, M6);
      R7 = TRUNC F7, F6 = DM(-4, I0);
      F11 = F3 * F6, F12 = F11 + F12, F3 = DM(-2, I0);
      R7 = R7 * R5 (SSI), F6 = DM(I1, M6);
      F11 = F3 * F6, F12 = F11 + F12, F3 = DM(I0, M4);
      R6 = R13 + R7, F7 = DM(I1, M6);
      F12 = F3 * F7, F11 = F11 + F12;
      F7 = F2 - F1, I1 = R6;
      IF LT F1 = F1 - F0;
.GLOBAL wr_sm_hwend_713.;
wr_sm_hwend_713.:
      F2 = F11 + F12, DM(I3, M3) = F1;
      F11 = F2 * F4;
      R11 = TRUNC F11;
      F1 = FLOAT R11 BY R15;
      F7 = F2 - F1;
      IF LT F1 = F1 - F0;
      R2 = PASS R2, DM(I3, M3) = F1;
      BIT CLR MODE1 0xA00000;
      NOP;
      JUMP (M14, I12);
.GLOBAL wr_sm_sub_pair__before.;
wr_sm_sub_pair__before.:
      R12 = I5;
      R13 = 0xc;
      R12 = R12 + R13;
      I3 = R12;
      R13 = 0x4;
.GLOBAL wr_sm_loop_714.;
wr_sm_loop_714.:
      R1 = DM(8, I3);
      R2 = DM(4, I3);
      R0 = DM(I3, M7);
      R0 = PASS R0, DM(I0, 2) = R0;
      R1 = PASS R1, DM(I0, 2) = R1;
      R2 = PASS R2, DM(I1, 2) = R2;
      R13 = R13 - 1;
      IF NE JUMP 0x83eeea;                   // -> wr_sm_loop_714.
      JUMP (M14, I12);
.GLOBAL wr_sm_sub_pair__after.;
wr_sm_sub_pair__after.:
      R12 = I5;
      I3 = R12;
      R13 = 0x4;
.GLOBAL wr_sm_loop_715.;
wr_sm_loop_715.:
      R2 = PASS R2, R1 = DM(I0, -2);
      R1 = PASS R1, R0 = DM(I0, -2);
      R3 = PASS R3, R2 = DM(I1, -2);
      DM(8, I3) = R1;
      DM(4, I3) = R2;
      DM(I3, M6) = F0;
      R13 = R13 - 1;
      IF NE JUMP 0x83ef04;                   // -> wr_sm_loop_715.
      JUMP (M14, I12);
.GLOBAL wr_sm_sub_pair_ramp.;
wr_sm_sub_pair_ramp.:
      M3 = 0x2;
      M4 = 0x2;
      S2 = R2;
      S4 = R4;
      S10 = R10;
      S13 = R13;
      BIT SET MODE1 0xA00000;
      NOP;
      F0 = DM(I0, M4);
      LCNTR = R2, DO wr_sm_hwend_716. UNTIL LCE;
      F1 = F0 * F4, F10 = F10 + F13, F0 = DM(I0, M4);
      R4 = PASS R10, DM(I3, M3) = F1;
      F1 = F0 * F4, F10 = F10 + F13, F0 = DM(I0, M4);
.GLOBAL wr_sm_hwend_716.;
wr_sm_hwend_716.:
      R4 = PASS R10, DM(I3, M3) = F1;
      BIT CLR MODE1 0xA00000;
      NOP;
      JUMP (M14, I12);
.GLOBAL wr_sm_sub_tick.;
wr_sm_sub_tick.:
      R2 = DM(3, I2);                   // frac
      R12 = 0x43800000;                 // 256.0
      F2 = F2 * F12;
      R3 = TRUNC F2;
      R12 = 0xff;
      R3 = MIN(R3, R12);
      R12 = 0x0;
      R3 = MAX(R3, R12);
      R5 = LSHIFT R3 BY 4;
      R3 = LSHIFT R3 BY 3;
      R12 = PASS R5;
      R3 = R12 + R3;
      R12 = 0x300000;
      R3 = R12 + R3;
      I3 = R3;
      R7 = 0x0;                         // 0.0
      R9 = DM(2, I2);                   // pos
      R10 = DM(8, I2);                  // base
      R14 = DM(0x2df730);
      R15 = DM(0x2df734);
      R12 = PASS R15;
      R6 = R12 - R14, R0 = DM(7, I2);
      R12 = 0x2;
      R11 = 0x0;
      COMP(R0, R12);
      IF GE JUMP 0x83ef78;                   // -> wr_sm_else_717.
      R11 = -0x5;
.GLOBAL wr_sm_else_717.;
wr_sm_else_717.:
      R11 = R11 + R9;
      R13 = 0x0;
      COMP(R11, R14);
      IF GE JUMP 0x83ef81;                   // -> wr_sm_else_718.
      R13 = 0x1;
.GLOBAL wr_sm_else_718.;
wr_sm_else_718.:
      R12 = 0x5;
      R12 = R12 + R11;
      COMP(R12, R15);
      IF LT JUMP 0x83ef8a;                   // -> wr_sm_else_719.
      R13 = 0x1;
.GLOBAL wr_sm_else_719.;
wr_sm_else_719.:
      R13 = PASS R13;
      IF NE JUMP 0x83f146;                   // -> wr_sm_else_720.
      R8 = DM(13, I2);                  // fmt
      R8 = PASS R8;
      IF EQ JUMP 0x83f094;                   // -> wr_sm_else_721.
      R12 = LSHIFT R11 BY 1;
      R12 = R10 + R12;
      R13 = 0x2;
      R13 = R12 AND R13;
      R14 = -0x4;
      R12 = R12 AND R14;
      R9 = DM(0x2e0098);
      R9 = PASS R9;
      IF EQ JUMP 0x83f025;                   // -> wr_sm_else_722.
      R9 = DM(0x2e009c);
      R15 = R12 - R9;
      R9 = 0x50;
      R9 = R9 - R15;
      R2 = MIN(R15, R9);
      R2 = PASS R2;
      IF GE JUMP 0x83f01c;                   // -> wr_sm_else_723.
      DM(0x2e009c) = R12;
      I1 = R12;
      R0 = DM(I1, M6);
      DM(0x2e00a0) = R0;
      R0 = DM(I1, M6);
      DM(0x2e00a4) = R0;
      R0 = DM(I1, M6);
      DM(0x2e00a8) = R0;
      R0 = DM(I1, M6);
      DM(0x2e00ac) = R0;
      R0 = DM(I1, M6);
      DM(0x2e00b0) = R0;
      R0 = DM(I1, M6);
      DM(0x2e00b4) = R0;
      R0 = DM(I1, M6);
      DM(0x2e00b8) = R0;
      R0 = DM(I1, M6);
      DM(0x2e00bc) = R0;
      R0 = DM(I1, M6);
      DM(0x2e00c0) = R0;
      R0 = DM(I1, M6);
      DM(0x2e00c4) = R0;
      R0 = DM(I1, M6);
      DM(0x2e00c8) = R0;
      R0 = DM(I1, M6);
      DM(0x2e00cc) = R0;
      R0 = DM(I1, M6);
      DM(0x2e00d0) = R0;
      R0 = DM(I1, M6);
      DM(0x2e00d4) = R0;
      R0 = DM(I1, M6);
      DM(0x2e00d8) = R0;
      R0 = DM(I1, M6);
      DM(0x2e00dc) = R0;
      R0 = DM(I1, M6);
      DM(0x2e00e0) = R0;
      R0 = DM(I1, M6);
      DM(0x2e00e4) = R0;
      R0 = DM(I1, M6);
      DM(0x2e00e8) = R0;
      R0 = DM(I1, M6);
      DM(0x2e00ec) = R0;
      R0 = DM(I1, M6);
      DM(0x2e00f0) = R0;
      R0 = DM(I1, M6);
      DM(0x2e00f4) = R0;
      R0 = DM(I1, M6);
      DM(0x2e00f8) = R0;
      R0 = DM(I1, M6);
      DM(0x2e00fc) = R0;
      R15 = 0x0;
.GLOBAL wr_sm_else_723.;
wr_sm_else_723.:
      R9 = 0x2e00a0;
      R15 = R15 + R9;
      I1 = R15;
      JUMP 0x83f027;                         // -> wr_sm_fi_724.
.GLOBAL wr_sm_else_722.;
wr_sm_else_722.:
      I1 = R12;
.GLOBAL wr_sm_fi_724.;
wr_sm_fi_724.:
      R0 = DM(I1, M6);
      R1 = DM(I1, M6);
      R2 = DM(I1, M6);
      R3 = DM(I1, M6);
      R8 = -0x1f;
      R14 = -0x10000;
      R13 = PASS R13;
      IF NE JUMP 0x83f064;                   // -> wr_sm_else_725.
      R5 = LSHIFT R0 BY 16;
      F5 = FLOAT R5 BY R8, R6 = DM(0, I3);
      F5 = F5 * F6;
      F7 = F7 + F5;
      R5 = R0 AND R14;
      F5 = FLOAT R5 BY R8, R6 = DM(1, I3);
      F5 = F5 * F6;
      F7 = F7 + F5;
      R5 = LSHIFT R1 BY 16;
      F5 = FLOAT R5 BY R8, R6 = DM(2, I3);
      F5 = F5 * F6;
      F7 = F7 + F5;
      R5 = R1 AND R14;
      F5 = FLOAT R5 BY R8, R6 = DM(3, I3);
      F5 = F5 * F6;
      F7 = F7 + F5;
      R5 = LSHIFT R2 BY 16;
      F5 = FLOAT R5 BY R8, R6 = DM(4, I3);
      F5 = F5 * F6;
      F7 = F7 + F5;
      R5 = R2 AND R14;
      F5 = FLOAT R5 BY R8, R6 = DM(5, I3);
      F5 = F5 * F6;
      F7 = F7 + F5;
      JUMP 0x83f091;                         // -> wr_sm_fi_726.
.GLOBAL wr_sm_else_725.;
wr_sm_else_725.:
      R5 = R0 AND R14;
      F5 = FLOAT R5 BY R8, R6 = DM(0, I3);
      F5 = F5 * F6;
      F7 = F7 + F5;
      R5 = LSHIFT R1 BY 16;
      F5 = FLOAT R5 BY R8, R6 = DM(1, I3);
      F5 = F5 * F6;
      F7 = F7 + F5;
      R5 = R1 AND R14;
      F5 = FLOAT R5 BY R8, R6 = DM(2, I3);
      F5 = F5 * F6;
      F7 = F7 + F5;
      R5 = LSHIFT R2 BY 16;
      F5 = FLOAT R5 BY R8, R6 = DM(3, I3);
      F5 = F5 * F6;
      F7 = F7 + F5;
      R5 = R2 AND R14;
      F5 = FLOAT R5 BY R8, R6 = DM(4, I3);
      F5 = F5 * F6;
      F7 = F7 + F5;
      R5 = LSHIFT R3 BY 16;
      F5 = FLOAT R5 BY R8, R6 = DM(5, I3);
      F5 = F5 * F6;
      F7 = F7 + F5;
.GLOBAL wr_sm_fi_726.;
wr_sm_fi_726.:
      JUMP 0x83f143;                         // -> wr_sm_fi_727.
.GLOBAL wr_sm_else_721.;
wr_sm_else_721.:
      R12 = LSHIFT R11 BY 2;
      R12 = R10 + R12;
      R9 = DM(0x2e0098);
      R9 = PASS R9;
      IF EQ JUMP 0x83f11e;                   // -> wr_sm_else_728.
      R9 = DM(0x2e009c);
      R15 = R12 - R9;
      R9 = 0x48;
      R9 = R9 - R15;
      R2 = MIN(R15, R9);
      R2 = PASS R2;
      IF GE JUMP 0x83f115;                   // -> wr_sm_else_729.
      DM(0x2e009c) = R12;
      I1 = R12;
      R0 = DM(I1, M6);
      DM(0x2e00a0) = R0;
      R0 = DM(I1, M6);
      DM(0x2e00a4) = R0;
      R0 = DM(I1, M6);
      DM(0x2e00a8) = R0;
      R0 = DM(I1, M6);
      DM(0x2e00ac) = R0;
      R0 = DM(I1, M6);
      DM(0x2e00b0) = R0;
      R0 = DM(I1, M6);
      DM(0x2e00b4) = R0;
      R0 = DM(I1, M6);
      DM(0x2e00b8) = R0;
      R0 = DM(I1, M6);
      DM(0x2e00bc) = R0;
      R0 = DM(I1, M6);
      DM(0x2e00c0) = R0;
      R0 = DM(I1, M6);
      DM(0x2e00c4) = R0;
      R0 = DM(I1, M6);
      DM(0x2e00c8) = R0;
      R0 = DM(I1, M6);
      DM(0x2e00cc) = R0;
      R0 = DM(I1, M6);
      DM(0x2e00d0) = R0;
      R0 = DM(I1, M6);
      DM(0x2e00d4) = R0;
      R0 = DM(I1, M6);
      DM(0x2e00d8) = R0;
      R0 = DM(I1, M6);
      DM(0x2e00dc) = R0;
      R0 = DM(I1, M6);
      DM(0x2e00e0) = R0;
      R0 = DM(I1, M6);
      DM(0x2e00e4) = R0;
      R0 = DM(I1, M6);
      DM(0x2e00e8) = R0;
      R0 = DM(I1, M6);
      DM(0x2e00ec) = R0;
      R0 = DM(I1, M6);
      DM(0x2e00f0) = R0;
      R0 = DM(I1, M6);
      DM(0x2e00f4) = R0;
      R0 = DM(I1, M6);
      DM(0x2e00f8) = R0;
      R0 = DM(I1, M6);
      DM(0x2e00fc) = R0;
      R15 = 0x0;
.GLOBAL wr_sm_else_729.;
wr_sm_else_729.:
      R9 = 0x2e00a0;
      R15 = R15 + R9;
      I1 = R15;
      JUMP 0x83f120;                         // -> wr_sm_fi_730.
.GLOBAL wr_sm_else_728.;
wr_sm_else_728.:
      I1 = R12;
.GLOBAL wr_sm_fi_730.;
wr_sm_fi_730.:
      R5 = DM(I1, M6);
      R6 = DM(0, I3);
      F5 = F5 * F6;
      F7 = F7 + F5, R5 = DM(I1, M6);
      R6 = DM(1, I3);
      F5 = F5 * F6;
      F7 = F7 + F5, R5 = DM(I1, M6);
      R6 = DM(2, I3);
      F5 = F5 * F6;
      F7 = F7 + F5, R5 = DM(I1, M6);
      R6 = DM(3, I3);
      F5 = F5 * F6;
      F7 = F7 + F5, R5 = DM(I1, M6);
      R6 = DM(4, I3);
      F5 = F5 * F6;
      F7 = F7 + F5, R5 = DM(I1, M6);
      R6 = DM(5, I3);
      F5 = F5 * F6;
      F7 = F7 + F5;
.GLOBAL wr_sm_fi_727.;
wr_sm_fi_727.:
      JUMP 0x83f43d;                         // -> wr_sm_fi_731.
.GLOBAL wr_sm_else_720.;
wr_sm_else_720.:
      R0 = DM(7, I2);                   // mode
      R12 = 0x2;
      COMP(R0, R12);
      IF LT JUMP 0x83f2c2;                   // -> wr_sm_else_732.
      R8 = DM(13, I2);                  // fmt
      R8 = PASS R8;
      IF EQ JUMP 0x83f176;                   // -> wr_sm_else_733.
      R12 = LSHIFT R9 BY 1;
      R13 = PASS R10;
      R13 = R13 + R12;
      R12 = -0x4;
      R12 = R13 AND R12;
      I1 = R12;
      R0 = DM(0, I1);
      R12 = 0x2;
      R13 = R13 AND R12;
      R13 = PASS R13;
      IF NE JUMP 0x83f16b;                   // -> wr_sm_else_734.
      R0 = LSHIFT R0 BY 16;
.GLOBAL wr_sm_else_734.;
wr_sm_else_734.:
      R12 = -0x10000;
      R0 = R0 AND R12;
      R12 = -0x1f;
      F0 = FLOAT R0 BY R12;
      JUMP 0x83f180;                         // -> wr_sm_fi_735.
.GLOBAL wr_sm_else_733.;
wr_sm_else_733.:
      R12 = LSHIFT R9 BY 2;
      R13 = PASS R10;
      R12 = R13 + R12;
      I1 = R12;
      R0 = DM(0, I1);
.GLOBAL wr_sm_fi_735.;
wr_sm_fi_735.:
      R1 = DM(0, I3);
      F0 = F0 * F1;
      F7 = F7 + F0;
      R12 = 0x1;
      R9 = R12 + R9;
      COMP(R9, R15);
      IF LT JUMP 0x83f18d;                   // -> wr_sm_else_736.
      R9 = R9 - R6;
.GLOBAL wr_sm_else_736.;
wr_sm_else_736.:
      R8 = DM(13, I2);                  // fmt
      R8 = PASS R8;
      IF EQ JUMP 0x83f1b5;                   // -> wr_sm_else_737.
      R12 = LSHIFT R9 BY 1;
      R13 = PASS R10;
      R13 = R13 + R12;
      R12 = -0x4;
      R12 = R13 AND R12;
      I1 = R12;
      R0 = DM(0, I1);
      R12 = 0x2;
      R13 = R13 AND R12;
      R13 = PASS R13;
      IF NE JUMP 0x83f1aa;                   // -> wr_sm_else_738.
      R0 = LSHIFT R0 BY 16;
.GLOBAL wr_sm_else_738.;
wr_sm_else_738.:
      R12 = -0x10000;
      R0 = R0 AND R12;
      R12 = -0x1f;
      F0 = FLOAT R0 BY R12;
      JUMP 0x83f1bf;                         // -> wr_sm_fi_739.
.GLOBAL wr_sm_else_737.;
wr_sm_else_737.:
      R12 = LSHIFT R9 BY 2;
      R13 = PASS R10;
      R12 = R13 + R12;
      I1 = R12;
      R0 = DM(0, I1);
.GLOBAL wr_sm_fi_739.;
wr_sm_fi_739.:
      R1 = DM(1, I3);
      F0 = F0 * F1;
      F7 = F7 + F0;
      R12 = 0x1;
      R9 = R12 + R9;
      COMP(R9, R15);
      IF LT JUMP 0x83f1cc;                   // -> wr_sm_else_740.
      R9 = R9 - R6;
.GLOBAL wr_sm_else_740.;
wr_sm_else_740.:
      R8 = DM(13, I2);                  // fmt
      R8 = PASS R8;
      IF EQ JUMP 0x83f1f4;                   // -> wr_sm_else_741.
      R12 = LSHIFT R9 BY 1;
      R13 = PASS R10;
      R13 = R13 + R12;
      R12 = -0x4;
      R12 = R13 AND R12;
      I1 = R12;
      R0 = DM(0, I1);
      R12 = 0x2;
      R13 = R13 AND R12;
      R13 = PASS R13;
      IF NE JUMP 0x83f1e9;                   // -> wr_sm_else_742.
      R0 = LSHIFT R0 BY 16;
.GLOBAL wr_sm_else_742.;
wr_sm_else_742.:
      R12 = -0x10000;
      R0 = R0 AND R12;
      R12 = -0x1f;
      F0 = FLOAT R0 BY R12;
      JUMP 0x83f1fe;                         // -> wr_sm_fi_743.
.GLOBAL wr_sm_else_741.;
wr_sm_else_741.:
      R12 = LSHIFT R9 BY 2;
      R13 = PASS R10;
      R12 = R13 + R12;
      I1 = R12;
      R0 = DM(0, I1);
.GLOBAL wr_sm_fi_743.;
wr_sm_fi_743.:
      R1 = DM(2, I3);
      F0 = F0 * F1;
      F7 = F7 + F0;
      R12 = 0x1;
      R9 = R12 + R9;
      COMP(R9, R15);
      IF LT JUMP 0x83f20b;                   // -> wr_sm_else_744.
      R9 = R9 - R6;
.GLOBAL wr_sm_else_744.;
wr_sm_else_744.:
      R8 = DM(13, I2);                  // fmt
      R8 = PASS R8;
      IF EQ JUMP 0x83f233;                   // -> wr_sm_else_745.
      R12 = LSHIFT R9 BY 1;
      R13 = PASS R10;
      R13 = R13 + R12;
      R12 = -0x4;
      R12 = R13 AND R12;
      I1 = R12;
      R0 = DM(0, I1);
      R12 = 0x2;
      R13 = R13 AND R12;
      R13 = PASS R13;
      IF NE JUMP 0x83f228;                   // -> wr_sm_else_746.
      R0 = LSHIFT R0 BY 16;
.GLOBAL wr_sm_else_746.;
wr_sm_else_746.:
      R12 = -0x10000;
      R0 = R0 AND R12;
      R12 = -0x1f;
      F0 = FLOAT R0 BY R12;
      JUMP 0x83f23d;                         // -> wr_sm_fi_747.
.GLOBAL wr_sm_else_745.;
wr_sm_else_745.:
      R12 = LSHIFT R9 BY 2;
      R13 = PASS R10;
      R12 = R13 + R12;
      I1 = R12;
      R0 = DM(0, I1);
.GLOBAL wr_sm_fi_747.;
wr_sm_fi_747.:
      R1 = DM(3, I3);
      F0 = F0 * F1;
      F7 = F7 + F0;
      R12 = 0x1;
      R9 = R12 + R9;
      COMP(R9, R15);
      IF LT JUMP 0x83f24a;                   // -> wr_sm_else_748.
      R9 = R9 - R6;
.GLOBAL wr_sm_else_748.;
wr_sm_else_748.:
      R8 = DM(13, I2);                  // fmt
      R8 = PASS R8;
      IF EQ JUMP 0x83f272;                   // -> wr_sm_else_749.
      R12 = LSHIFT R9 BY 1;
      R13 = PASS R10;
      R13 = R13 + R12;
      R12 = -0x4;
      R12 = R13 AND R12;
      I1 = R12;
      R0 = DM(0, I1);
      R12 = 0x2;
      R13 = R13 AND R12;
      R13 = PASS R13;
      IF NE JUMP 0x83f267;                   // -> wr_sm_else_750.
      R0 = LSHIFT R0 BY 16;
.GLOBAL wr_sm_else_750.;
wr_sm_else_750.:
      R12 = -0x10000;
      R0 = R0 AND R12;
      R12 = -0x1f;
      F0 = FLOAT R0 BY R12;
      JUMP 0x83f27c;                         // -> wr_sm_fi_751.
.GLOBAL wr_sm_else_749.;
wr_sm_else_749.:
      R12 = LSHIFT R9 BY 2;
      R13 = PASS R10;
      R12 = R13 + R12;
      I1 = R12;
      R0 = DM(0, I1);
.GLOBAL wr_sm_fi_751.;
wr_sm_fi_751.:
      R1 = DM(4, I3);
      F0 = F0 * F1;
      F7 = F7 + F0;
      R12 = 0x1;
      R9 = R12 + R9;
      COMP(R9, R15);
      IF LT JUMP 0x83f289;                   // -> wr_sm_else_752.
      R9 = R9 - R6;
.GLOBAL wr_sm_else_752.;
wr_sm_else_752.:
      R8 = DM(13, I2);                  // fmt
      R8 = PASS R8;
      IF EQ JUMP 0x83f2b1;                   // -> wr_sm_else_753.
      R12 = LSHIFT R9 BY 1;
      R13 = PASS R10;
      R13 = R13 + R12;
      R12 = -0x4;
      R12 = R13 AND R12;
      I1 = R12;
      R0 = DM(0, I1);
      R12 = 0x2;
      R13 = R13 AND R12;
      R13 = PASS R13;
      IF NE JUMP 0x83f2a6;                   // -> wr_sm_else_754.
      R0 = LSHIFT R0 BY 16;
.GLOBAL wr_sm_else_754.;
wr_sm_else_754.:
      R12 = -0x10000;
      R0 = R0 AND R12;
      R12 = -0x1f;
      F0 = FLOAT R0 BY R12;
      JUMP 0x83f2bb;                         // -> wr_sm_fi_755.
.GLOBAL wr_sm_else_753.;
wr_sm_else_753.:
      R12 = LSHIFT R9 BY 2;
      R13 = PASS R10;
      R12 = R13 + R12;
      I1 = R12;
      R0 = DM(0, I1);
.GLOBAL wr_sm_fi_755.;
wr_sm_fi_755.:
      R1 = DM(5, I3);
      F0 = F0 * F1;
      F7 = F7 + F0;
      JUMP 0x83f43d;                         // -> wr_sm_fi_756.
.GLOBAL wr_sm_else_732.;
wr_sm_else_732.:
      R8 = DM(13, I2);                  // fmt
      R8 = PASS R8;
      IF EQ JUMP 0x83f2ea;                   // -> wr_sm_else_757.
      R12 = LSHIFT R9 BY 1;
      R13 = PASS R10;
      R13 = R13 + R12;
      R12 = -0x4;
      R12 = R13 AND R12;
      I1 = R12;
      R0 = DM(0, I1);
      R12 = 0x2;
      R13 = R13 AND R12;
      R13 = PASS R13;
      IF NE JUMP 0x83f2df;                   // -> wr_sm_else_758.
      R0 = LSHIFT R0 BY 16;
.GLOBAL wr_sm_else_758.;
wr_sm_else_758.:
      R12 = -0x10000;
      R0 = R0 AND R12;
      R12 = -0x1f;
      F0 = FLOAT R0 BY R12;
      JUMP 0x83f2f4;                         // -> wr_sm_fi_759.
.GLOBAL wr_sm_else_757.;
wr_sm_else_757.:
      R12 = LSHIFT R9 BY 2;
      R13 = PASS R10;
      R12 = R13 + R12;
      I1 = R12;
      R0 = DM(0, I1);
.GLOBAL wr_sm_fi_759.;
wr_sm_fi_759.:
      R1 = DM(5, I3);
      F0 = F0 * F1;
      F7 = F7 + F0;
      R12 = -0x1;
      R9 = R12 + R9;
      COMP(R9, R14);
      IF GE JUMP 0x83f303;                   // -> wr_sm_else_760.
      R12 = PASS R9;
      R9 = R12 + R6;
.GLOBAL wr_sm_else_760.;
wr_sm_else_760.:
      R8 = DM(13, I2);                  // fmt
      R8 = PASS R8;
      IF EQ JUMP 0x83f32b;                   // -> wr_sm_else_761.
      R12 = LSHIFT R9 BY 1;
      R13 = PASS R10;
      R13 = R13 + R12;
      R12 = -0x4;
      R12 = R13 AND R12;
      I1 = R12;
      R0 = DM(0, I1);
      R12 = 0x2;
      R13 = R13 AND R12;
      R13 = PASS R13;
      IF NE JUMP 0x83f320;                   // -> wr_sm_else_762.
      R0 = LSHIFT R0 BY 16;
.GLOBAL wr_sm_else_762.;
wr_sm_else_762.:
      R12 = -0x10000;
      R0 = R0 AND R12;
      R12 = -0x1f;
      F0 = FLOAT R0 BY R12;
      JUMP 0x83f335;                         // -> wr_sm_fi_763.
.GLOBAL wr_sm_else_761.;
wr_sm_else_761.:
      R12 = LSHIFT R9 BY 2;
      R13 = PASS R10;
      R12 = R13 + R12;
      I1 = R12;
      R0 = DM(0, I1);
.GLOBAL wr_sm_fi_763.;
wr_sm_fi_763.:
      R1 = DM(4, I3);
      F0 = F0 * F1;
      F7 = F7 + F0;
      R12 = -0x1;
      R9 = R12 + R9;
      COMP(R9, R14);
      IF GE JUMP 0x83f344;                   // -> wr_sm_else_764.
      R12 = PASS R9;
      R9 = R12 + R6;
.GLOBAL wr_sm_else_764.;
wr_sm_else_764.:
      R8 = DM(13, I2);                  // fmt
      R8 = PASS R8;
      IF EQ JUMP 0x83f36c;                   // -> wr_sm_else_765.
      R12 = LSHIFT R9 BY 1;
      R13 = PASS R10;
      R13 = R13 + R12;
      R12 = -0x4;
      R12 = R13 AND R12;
      I1 = R12;
      R0 = DM(0, I1);
      R12 = 0x2;
      R13 = R13 AND R12;
      R13 = PASS R13;
      IF NE JUMP 0x83f361;                   // -> wr_sm_else_766.
      R0 = LSHIFT R0 BY 16;
.GLOBAL wr_sm_else_766.;
wr_sm_else_766.:
      R12 = -0x10000;
      R0 = R0 AND R12;
      R12 = -0x1f;
      F0 = FLOAT R0 BY R12;
      JUMP 0x83f376;                         // -> wr_sm_fi_767.
.GLOBAL wr_sm_else_765.;
wr_sm_else_765.:
      R12 = LSHIFT R9 BY 2;
      R13 = PASS R10;
      R12 = R13 + R12;
      I1 = R12;
      R0 = DM(0, I1);
.GLOBAL wr_sm_fi_767.;
wr_sm_fi_767.:
      R1 = DM(3, I3);
      F0 = F0 * F1;
      F7 = F7 + F0;
      R12 = -0x1;
      R9 = R12 + R9;
      COMP(R9, R14);
      IF GE JUMP 0x83f385;                   // -> wr_sm_else_768.
      R12 = PASS R9;
      R9 = R12 + R6;
.GLOBAL wr_sm_else_768.;
wr_sm_else_768.:
      R8 = DM(13, I2);                  // fmt
      R8 = PASS R8;
      IF EQ JUMP 0x83f3ad;                   // -> wr_sm_else_769.
      R12 = LSHIFT R9 BY 1;
      R13 = PASS R10;
      R13 = R13 + R12;
      R12 = -0x4;
      R12 = R13 AND R12;
      I1 = R12;
      R0 = DM(0, I1);
      R12 = 0x2;
      R13 = R13 AND R12;
      R13 = PASS R13;
      IF NE JUMP 0x83f3a2;                   // -> wr_sm_else_770.
      R0 = LSHIFT R0 BY 16;
.GLOBAL wr_sm_else_770.;
wr_sm_else_770.:
      R12 = -0x10000;
      R0 = R0 AND R12;
      R12 = -0x1f;
      F0 = FLOAT R0 BY R12;
      JUMP 0x83f3b7;                         // -> wr_sm_fi_771.
.GLOBAL wr_sm_else_769.;
wr_sm_else_769.:
      R12 = LSHIFT R9 BY 2;
      R13 = PASS R10;
      R12 = R13 + R12;
      I1 = R12;
      R0 = DM(0, I1);
.GLOBAL wr_sm_fi_771.;
wr_sm_fi_771.:
      R1 = DM(2, I3);
      F0 = F0 * F1;
      F7 = F7 + F0;
      R12 = -0x1;
      R9 = R12 + R9;
      COMP(R9, R14);
      IF GE JUMP 0x83f3c6;                   // -> wr_sm_else_772.
      R12 = PASS R9;
      R9 = R12 + R6;
.GLOBAL wr_sm_else_772.;
wr_sm_else_772.:
      R8 = DM(13, I2);                  // fmt
      R8 = PASS R8;
      IF EQ JUMP 0x83f3ee;                   // -> wr_sm_else_773.
      R12 = LSHIFT R9 BY 1;
      R13 = PASS R10;
      R13 = R13 + R12;
      R12 = -0x4;
      R12 = R13 AND R12;
      I1 = R12;
      R0 = DM(0, I1);
      R12 = 0x2;
      R13 = R13 AND R12;
      R13 = PASS R13;
      IF NE JUMP 0x83f3e3;                   // -> wr_sm_else_774.
      R0 = LSHIFT R0 BY 16;
.GLOBAL wr_sm_else_774.;
wr_sm_else_774.:
      R12 = -0x10000;
      R0 = R0 AND R12;
      R12 = -0x1f;
      F0 = FLOAT R0 BY R12;
      JUMP 0x83f3f8;                         // -> wr_sm_fi_775.
.GLOBAL wr_sm_else_773.;
wr_sm_else_773.:
      R12 = LSHIFT R9 BY 2;
      R13 = PASS R10;
      R12 = R13 + R12;
      I1 = R12;
      R0 = DM(0, I1);
.GLOBAL wr_sm_fi_775.;
wr_sm_fi_775.:
      R1 = DM(1, I3);
      F0 = F0 * F1;
      F7 = F7 + F0;
      R12 = -0x1;
      R9 = R12 + R9;
      COMP(R9, R14);
      IF GE JUMP 0x83f407;                   // -> wr_sm_else_776.
      R12 = PASS R9;
      R9 = R12 + R6;
.GLOBAL wr_sm_else_776.;
wr_sm_else_776.:
      R8 = DM(13, I2);                  // fmt
      R8 = PASS R8;
      IF EQ JUMP 0x83f42f;                   // -> wr_sm_else_777.
      R12 = LSHIFT R9 BY 1;
      R13 = PASS R10;
      R13 = R13 + R12;
      R12 = -0x4;
      R12 = R13 AND R12;
      I1 = R12;
      R0 = DM(0, I1);
      R12 = 0x2;
      R13 = R13 AND R12;
      R13 = PASS R13;
      IF NE JUMP 0x83f424;                   // -> wr_sm_else_778.
      R0 = LSHIFT R0 BY 16;
.GLOBAL wr_sm_else_778.;
wr_sm_else_778.:
      R12 = -0x10000;
      R0 = R0 AND R12;
      R12 = -0x1f;
      F0 = FLOAT R0 BY R12;
      JUMP 0x83f439;                         // -> wr_sm_fi_779.
.GLOBAL wr_sm_else_777.;
wr_sm_else_777.:
      R12 = LSHIFT R9 BY 2;
      R13 = PASS R10;
      R12 = R13 + R12;
      I1 = R12;
      R0 = DM(0, I1);
.GLOBAL wr_sm_fi_779.;
wr_sm_fi_779.:
      R1 = DM(0, I3);
      F0 = F0 * F1;
      F7 = F7 + F0;
.GLOBAL wr_sm_fi_756.;
wr_sm_fi_756.:
.GLOBAL wr_sm_fi_731.;
wr_sm_fi_731.:
      R12 = 0x47000000;                 // 32768.0
      F7 = F7 * F12;
      R0 = TRUNC F7;
      F1 = FLOAT R0;
      COMP(F7, F1);
      IF GE JUMP 0x83f44d;                   // -> wr_sm_else_780.
      R12 = -0x1;
      R0 = R12 + R0;
.GLOBAL wr_sm_else_780.;
wr_sm_else_780.:
      R12 = -0xf;
      F7 = FLOAT R0 BY R12;
      JUMP (M14, I12);
.GLOBAL wr_sm_sub_ramp.;
wr_sm_sub_ramp.:
      F0 = DM(I0, M4);
      LCNTR = R2, DO wr_sm_hwend_781. UNTIL LCE;
      F1 = F0 * F4, F10 = F10 + F13, F0 = DM(I0, M4);
      R4 = PASS R10, DM(I3, M6) = F1;
      F1 = F0 * F4, F10 = F10 + F13, F0 = DM(I0, M4);
.GLOBAL wr_sm_hwend_781.;
wr_sm_hwend_781.:
      R4 = PASS R10, DM(I3, M6) = F1;
      JUMP (M14, I12);
