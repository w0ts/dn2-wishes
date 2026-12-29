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
      JUMP 0x84030d;                         // -> wr_sm_sub_tempo.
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
      IF EQ JUMP 0x83fb27;                   // -> wr_sm_else_216.
      R0 = DM(0, I2);                   // on
      R0 = PASS R0;
      IF EQ JUMP 0x83fafd;                   // -> wr_sm_else_217.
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
      IF EQ JUMP 0x83fad0;                   // -> wr_sm_else_228.
      R4 = DM(0x2df708);
      R0 = DM(26, I2);                  // fixed
      R0 = PASS R0;
      IF EQ JUMP 0x83cb70;                   // -> wr_sm_else_229.
      R4 = DM(0x2df720);
.GLOBAL wr_sm_else_229.;
wr_sm_else_229.:
      F15 = PASS F4;
      I12 = 0x83cb77;                        // return address - 1: wr_sm_ret_230. - 1
      JUMP 0x840568;                         // -> wr_sm_sub_exp2.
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
      JUMP 0x84030d;                         // -> wr_sm_sub_tempo.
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
      IF NE JUMP 0x83f0dc;                   // -> wr_sm_else_239.
      R0 = DM(19, I2);                  // seg
      R0 = PASS R0;
      IF GE JUMP 0x83cc13;                   // -> wr_sm_else_240.
      R0 = 0x0;
      DM(19, I2) = R0;                  // seg
      R0 = DM(0x2df700);
      R12 = 0x1;
      R0 = R12 + R0;
      R1 = DM(0x200a17c0);
      COMP(R0, R1);
      IF NE JUMP 0x83cc0a;                   // -> wr_sm_else_241.
      R0 = 0x0;
      DM(0x200a17c0) = R0;
.GLOBAL wr_sm_else_241.;
wr_sm_else_241.:
      R0 = 0x0;
      DM(24, I2) = R0;                  // dg
      R0 = -0x319194d8;                 // -1000000000.0
      DM(20, I2) = R0;                  // wacc
.GLOBAL wr_sm_else_240.;
wr_sm_else_240.:
      I12 = 0x83cc18;                        // return address - 1: wr_sm_ret_242. - 1
      JUMP 0x840590;                         // -> wr_sm_sub_st_algo.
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
      JUMP 0x840603;                         // -> wr_sm_sub_place.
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
      JUMP 0x840631;                         // -> wr_sm_sub_st_ends.
.GLOBAL wr_sm_ret_254.;
wr_sm_ret_254.:
      R0 = DM(0x2df71c);
      R0 = PASS R0;
      IF NE JUMP 0x83d416;                   // -> wr_sm_else_255.
      R15 = 0x0;
      R0 = DM(0x2e6078);
      R0 = PASS R0;
      IF EQ JUMP 0x83cd6c;                   // -> wr_sm_else_256.
      R13 = DM(0x2df700);
      R13 = LSHIFT R13 BY 8;
      R12 = -0x6fffeee4;
      R12 = R12 + R13;
      I1 = R12;
      R0 = DM(0, I1);
      R12 = DM(0x2e604c);
      R12 = PASS R12;
      IF GT JUMP 0x83cd25;                   // -> wr_sm_else_257.
      R0 = 0x0;
.GLOBAL wr_sm_else_257.;
wr_sm_else_257.:
      R12 = DM(0x2e6078);
      R13 = 0x2;
      COMP(R12, R13);
      IF GE JUMP 0x83cd30;                   // -> wr_sm_else_258.
      R0 = 0x0;
.GLOBAL wr_sm_else_258.;
wr_sm_else_258.:
      R0 = PASS R0;
      IF EQ JUMP 0x83cd36;                   // -> wr_sm_else_259.
      R0 = 0x1;
.GLOBAL wr_sm_else_259.;
wr_sm_else_259.:
      R0 = PASS R0;
      IF EQ JUMP 0x83cd43;                   // -> wr_sm_else_260.
      I12 = 0x83cd3f;                        // return address - 1: wr_sm_ret_261. - 1
      JUMP 0x84068c;                         // -> wr_sm_sub_st_hits_attacks.
.GLOBAL wr_sm_ret_261.;
wr_sm_ret_261.:
      JUMP 0x83cd66;                         // -> wr_sm_fi_262.
.GLOBAL wr_sm_else_260.;
wr_sm_else_260.:
      I12 = 0x83cd48;                        // return address - 1: wr_sm_ret_263. - 1
      JUMP 0x8407bc;                         // -> wr_sm_sub_st_scan_at.
.GLOBAL wr_sm_ret_263.;
wr_sm_ret_263.:
      R15 = PASS R15;
      IF EQ JUMP 0x83cd66;                   // -> wr_sm_else_264.
      I12 = 0x83cd52;                        // return address - 1: wr_sm_ret_265. - 1
      JUMP 0x840603;                         // -> wr_sm_sub_place.
.GLOBAL wr_sm_ret_265.;
wr_sm_ret_265.:
      R1 = PASS R10;
      I12 = 0x83cd59;                        // return address - 1: wr_sm_ret_266. - 1
      JUMP 0x840809;                         // -> wr_sm_sub_places.
.GLOBAL wr_sm_ret_266.;
wr_sm_ret_266.:
      I12 = 0x83cd5f;                        // return address - 1: wr_sm_ret_267. - 1
      JUMP 0x84085d;                         // -> wr_sm_sub_words.
.GLOBAL wr_sm_ret_267.;
wr_sm_ret_267.:
      I12 = 0x83cd65;                        // return address - 1: wr_sm_ret_268. - 1
      JUMP 0x840912;                         // -> wr_sm_sub_floats.
.GLOBAL wr_sm_ret_268.;
wr_sm_ret_268.:
.GLOBAL wr_sm_else_264.;
wr_sm_else_264.:
.GLOBAL wr_sm_fi_262.;
wr_sm_fi_262.:
      I12 = 0x83cd6b;                        // return address - 1: wr_sm_ret_269. - 1
      JUMP 0x840982;                         // -> wr_sm_sub_st_beats.
.GLOBAL wr_sm_ret_269.;
wr_sm_ret_269.:
.GLOBAL wr_sm_else_256.;
wr_sm_else_256.:
      R15 = PASS R15;
      IF NE JUMP 0x83d038;                   // -> wr_sm_else_270.
      R13 = DM(0x2df700);
      R13 = LSHIFT R13 BY 8;
      R12 = -0x6fffeee4;
      R12 = R12 + R13;
      I1 = R12;
      R0 = DM(0, I1);
      R12 = DM(0x2e604c);
      R12 = PASS R12;
      IF GT JUMP 0x83cd87;                   // -> wr_sm_else_271.
      R0 = 0x0;
.GLOBAL wr_sm_else_271.;
wr_sm_else_271.:
      R12 = DM(0x2e6078);
      R13 = 0x2;
      COMP(R12, R13);
      IF GE JUMP 0x83cd92;                   // -> wr_sm_else_272.
      R0 = 0x0;
.GLOBAL wr_sm_else_272.;
wr_sm_else_272.:
      R0 = PASS R0;
      IF EQ JUMP 0x83cd98;                   // -> wr_sm_else_273.
      R0 = 0x1;
.GLOBAL wr_sm_else_273.;
wr_sm_else_273.:
      R12 = DM(0x2e6078);
      R13 = 0x3;
      COMP(R12, R13);
      IF EQ JUMP 0x83cda3;                   // -> wr_sm_else_274.
      R0 = 0x0;
.GLOBAL wr_sm_else_274.;
wr_sm_else_274.:
      R0 = PASS R0;
      IF EQ JUMP 0x83d032;                   // -> wr_sm_else_275.
      R0 = 0x0;
      DM(19, I2) = R0;                  // seg
      R0 = DM(0x2df700);
      R12 = 0x1;
      R0 = R12 + R0;
      R1 = DM(0x200a17c0);
      COMP(R0, R1);
      IF NE JUMP 0x83cdbe;                   // -> wr_sm_else_276.
      R0 = 0x0;
      DM(0x200a17c0) = R0;
.GLOBAL wr_sm_else_276.;
wr_sm_else_276.:
      R15 = 0x0;
      R0 = DM(24, I2);                  // dg
      R0 = PASS R0;
      IF NE JUMP 0x83d02f;                   // -> wr_sm_else_277.
      R1 = DM(17, I2);                  // ph1
      R2 = DM(0x2e605c);
      R12 = -0x3b800000;                // -1024.0
      F2 = F2 * F12;
      COMP(F1, F2);
      IF GT JUMP 0x83d02f;                   // -> wr_sm_else_278.
      I5 = 0x2e5f00;
      R13 = DM(0x2df700);
      R13 = LSHIFT R13 BY 8;
      R12 = -0x6fffeee4;
      R12 = R12 + R13;
      I1 = R12;
      R11 = DM(0, I1);
      I0 = R11;
      R0 = DM(5, I0);
      R10 = DM(4, I0);
      R3 = DM(0, I0);
      R14 = 0x45960000;                 // 4800.0
      R12 = 0x4;
      COMP(R0, R12);
      IF LE JUMP 0x83cdf8;                   // -> wr_sm_else_279.
      R14 = 0x45160000;                 // 2400.0
.GLOBAL wr_sm_else_279.;
wr_sm_else_279.:
      DM(3, I5) = R14;
      R3 = LSHIFT R3 BY -6;
      R3 = R3 + 1;
      F3 = FLOAT R3;
      R12 = 0x3b800000;                 // 0.00390625
      F3 = F3 - F12;
      DM(4, I5) = R3;
      R0 = DM(0x2e6060);
      F4 = FLOAT R0;
      R1 = DM(0x2e6064);
      F4 = F4 + F1, R5 = DM(16, I2);
      F5 = F4 + F5;
      R0 = DM(0x2e6044);
      R0 = PASS R0;
      IF EQ JUMP 0x83ce34;                   // -> wr_sm_else_280.
      R6 = DM(0x2e6040);
      F6 = FLOAT R6;
      R12 = DM(0x2e606c);
      F0 = F5 * F12;
      R0 = TRUNC F0;
      F0 = FLOAT R0;
      F0 = F0 * F6;
      F5 = F5 - F0;
      R12 = 0x0;                        // 0.0
      COMP(F5, F12);
      IF GE JUMP 0x83ce31;                   // -> wr_sm_else_281.
      F5 = F5 + F6;
.GLOBAL wr_sm_else_281.;
wr_sm_else_281.:
      JUMP 0x83ce3f;                         // -> wr_sm_fi_282.
.GLOBAL wr_sm_else_280.;
wr_sm_else_280.:
      R12 = 0x0;                        // 0.0
      F5 = MAX(F5, F12);
      R6 = DM(0x2e6048);
      F6 = FLOAT R6;
      F5 = MIN(F5, F6);
.GLOBAL wr_sm_fi_282.;
wr_sm_fi_282.:
      DM(0, I5) = R4;
      DM(1, I5) = R5;
      R6 = DM(4, I2);                   // lo
      F6 = FLOAT R6;
      R0 = DM(1, I5);
      F0 = F0 + F6;
      R2 = DM(4, I5);
      R12 = 0x3c800000;                 // 0.015625
      F0 = F0 * F12;
      R12 = 0x0;                        // 0.0
      F0 = MAX(F0, F12);
      F0 = MIN(F0, F2);
      R3 = TRUNC F0;
      F1 = FLOAT R3;
      F0 = F0 - F1;
      R3 = LSHIFT R3 BY 2;
      R3 = R10 + R3;
      I0 = R3;
      R2 = DM(0, I0);
      R3 = DM(1, I0);
      R3 = R3 - R2;
      F3 = FLOAT R3;
      F1 = FLOAT R2;
      F3 = F3 * F0;
      F1 = F1 + F3;
      DM(2, I5) = R1;
      R0 = DM(0, I5);
      F0 = F0 + F6;
      R2 = DM(4, I5);
      R12 = 0x3c800000;                 // 0.015625
      F0 = F0 * F12;
      R12 = 0x0;                        // 0.0
      F0 = MAX(F0, F12);
      F0 = MIN(F0, F2);
      R3 = TRUNC F0;
      F1 = FLOAT R3;
      F0 = F0 - F1;
      R3 = LSHIFT R3 BY 2;
      R3 = R10 + R3;
      I0 = R3;
      R2 = DM(0, I0);
      R3 = DM(1, I0);
      R3 = R3 - R2;
      F3 = FLOAT R3;
      F1 = FLOAT R2;
      F3 = F3 * F0;
      F1 = F1 + F3;
      R3 = DM(2, I5);
      F3 = F1 - F3;
      F3 = ABS F3;
      R12 = 0x43000000;                 // 128.0
      COMP(F3, F12);
      IF LE JUMP 0x83cea4;                   // -> wr_sm_else_283.
      R15 = 0x1;
.GLOBAL wr_sm_else_283.;
wr_sm_else_283.:
      R4 = DM(0, I5);
      R5 = DM(1, I5);
      F0 = F5 - F4;
      F0 = ABS F0;
      R1 = DM(3, I5);
      COMP(F0, F1);
      IF LE JUMP 0x83ceb4;                   // -> wr_sm_else_284.
      R15 = 0x1;
.GLOBAL wr_sm_else_284.;
wr_sm_else_284.:
      R0 = DM(0x2e6044);
      R0 = PASS R0;
      IF NE JUMP 0x83cedd;                   // -> wr_sm_else_285.
      R6 = DM(0x2e6048);
      F6 = FLOAT R6;
      R12 = 0x42400000;                 // 48.0
      F0 = F4 + F12;
      R12 = 0x43400000;                 // 192.0
      F1 = F6 - F12;
      R12 = 0x3f800000;                 // 1.0
      F2 = F5 + F12;
      COMP(F0, F6);
      IF LT JUMP 0x83cedd;                   // -> wr_sm_else_286.
      COMP(F5, F1);
      IF GE JUMP 0x83cedd;                   // -> wr_sm_else_287.
      COMP(F4, F2);
      IF LE JUMP 0x83cedd;                   // -> wr_sm_else_288.
      R15 = 0x1;
.GLOBAL wr_sm_else_288.;
wr_sm_else_288.:
.GLOBAL wr_sm_else_287.;
wr_sm_else_287.:
.GLOBAL wr_sm_else_286.;
wr_sm_else_286.:
.GLOBAL wr_sm_else_285.;
wr_sm_else_285.:
      R0 = DM(14, I2);                  // spos
      R1 = DM(0x2e605c);
      R12 = 0x43200000;                 // 160.0
      F1 = F1 * F12;
      R12 = 0x4cbebc20;                 // 100000000.0
      COMP(F0, F12);
      IF GE JUMP 0x83cefd;                   // -> wr_sm_else_289.
      COMP(F0, F1);
      IF LE JUMP 0x83cefd;                   // -> wr_sm_else_290.
      R1 = DM(16, I2);                  // gp0
      F0 = F0 + F1;
      R12 = 0x43000000;                 // 128.0
      COMP(F0, F12);
      IF GT JUMP 0x83cefd;                   // -> wr_sm_else_291.
      R15 = 0x1;
.GLOBAL wr_sm_else_291.;
wr_sm_else_291.:
.GLOBAL wr_sm_else_290.;
wr_sm_else_290.:
.GLOBAL wr_sm_else_289.;
wr_sm_else_289.:
      R15 = PASS R15;
      IF EQ JUMP 0x83d02f;                   // -> wr_sm_else_292.
      R4 = DM(0, I5);
      R5 = DM(1, I5);
      F5 = F5 - F4, R0 = DM(14, I2);
      R12 = 0x4cbebc20;                 // 100000000.0
      COMP(F0, F12);
      IF GE JUMP 0x83cf18;                   // -> wr_sm_else_293.
      R1 = DM(16, I2);                  // gp0
      F0 = F0 + F1;
      R12 = 0x44a60000;                 // 1328.0
      F0 = F0 - F12;
      F5 = MIN(F5, F0);
.GLOBAL wr_sm_else_293.;
wr_sm_else_293.:
      R12 = 0x0;                        // 0.0
      F0 = F12 - F4;
      F5 = MAX(F5, F0);
      R1 = 0x0;
      R0 = FIX F5 BY R1;
      F5 = FLOAT R0;
      DM(5, I5) = R5;
      R6 = DM(4, I2);                   // lo
      F6 = FLOAT R6;
      R0 = DM(1, I5);
      F0 = F0 + F6;
      R1 = DM(2, I5);
      R12 = 0x43000000;                 // 128.0
      F1 = F1 + F12;
      R7 = DM(3, I5);
      R11 = DM(4, I5);
      R11 = TRUNC F11;
      R11 = R11 + 1;
      R12 = 0x3c800000;                 // 0.015625
      F2 = F0 * F12;
      R9 = TRUNC F2;
      R9 = R9 + 1;
      F2 = F0 + F7;
      R12 = 0x3c800000;                 // 0.015625
      F2 = F2 * F12;
      R13 = TRUNC F2;
      R13 = R13 + 1;
      R13 = MIN(R13, R11);
      R13 = R13 - R9;
      R12 = 0x1;
      R13 = R13 + R12;
      F6 = PASS F7;
      R14 = 0x0;
      R13 = PASS R13;
      IF LE JUMP 0x83cf77;                   // -> wr_sm_else_294.
      R3 = LSHIFT R9 BY 2;
      R3 = R10 + R3;
      I0 = R3;
.GLOBAL wr_sm_loop_295.;
wr_sm_loop_295.:
      R14 = PASS R14;
      IF NE JUMP 0x83cf73;                   // -> wr_sm_else_296.
      R3 = DM(I0, M6);
      F3 = FLOAT R3;
      COMP(F3, F1);
      IF LT JUMP 0x83cf70;                   // -> wr_sm_else_297.
      R14 = 0x1;
      JUMP 0x83cf73;                         // -> wr_sm_fi_298.
.GLOBAL wr_sm_else_297.;
wr_sm_else_297.:
      R12 = 0x1;
      R9 = R9 + R12;
.GLOBAL wr_sm_fi_298.;
wr_sm_fi_298.:
.GLOBAL wr_sm_else_296.;
wr_sm_else_296.:
      R13 = R13 - 1;
      IF NE JUMP 0x83cf60;                   // -> wr_sm_loop_295.
.GLOBAL wr_sm_else_294.;
wr_sm_else_294.:
      R14 = PASS R14;
      IF EQ JUMP 0x83cfb8;                   // -> wr_sm_else_299.
      R3 = LSHIFT R9 BY 2;
      R3 = R10 + R3;
      I0 = R3;
      R2 = DM(-1, I0);
      R3 = DM(0, I0);
      R3 = R3 - R2;
      F3 = FLOAT R3;
      F2 = FLOAT R2;
      F2 = F1 - F2;
      R12 = 0x7ef311c7;
      R6 = R12 - R3;
      F13 = F3 * F6;
      R12 = 0x40000000;                 // 2.0
      F13 = F12 - F13;
      F6 = F6 * F13;
      F13 = F3 * F6;
      F13 = F12 - F13;
      F6 = F6 * F13;
      F13 = F3 * F6;
      F13 = F12 - F13;
      F6 = F6 * F13;
      F6 = F6 * F2;
      R12 = -0x1;
      R3 = R9 + R12;
      F3 = FLOAT R3;
      F6 = F6 + F3;
      R12 = 0x42800000;                 // 64.0
      F6 = F6 * F12;
      F6 = F6 - F0;
      R12 = 0x42400000;                 // 48.0
      F6 = MAX(F6, F12);
      F6 = MIN(F6, F7);
.GLOBAL wr_sm_else_299.;
wr_sm_else_299.:
      R7 = DM(0x2e6058);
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
      F6 = F6 * F9, R0 = DM(14, I2);
      R12 = 0x4cbebc20;                 // 100000000.0
      COMP(F0, F12);
      IF GE JUMP 0x83d00b;                   // -> wr_sm_else_300.
      R0 = DM(14, I2);                  // spos
      R7 = DM(0x2e605c);
      R12 = 0x7ef311c7;
      R1 = R12 - R7;
      F13 = F7 * F1;
      R12 = 0x40000000;                 // 2.0
      F13 = F12 - F13;
      F1 = F1 * F13;
      F13 = F7 * F1;
      F13 = F12 - F13;
      F1 = F1 * F13;
      F13 = F7 * F1;
      F13 = F12 - F13;
      F1 = F1 * F13;
      F1 = F1 * F0;
      R12 = 0x43200000;                 // 160.0
      F1 = F1 - F12;
      F6 = MIN(F6, F1), R1 = DM(16, I2);
      F0 = F0 + F1;
      R1 = DM(5, I5);
      F0 = F0 - F1;
      F0 = F0 * F9;
      R12 = 0x43000000;                 // 128.0
      F0 = F0 - F12;
      F6 = MIN(F6, F0);
.GLOBAL wr_sm_else_300.;
wr_sm_else_300.:
      R12 = 0x42000000;                 // 32.0
      COMP(F6, F12);
      IF GE JUMP 0x83d014;                   // -> wr_sm_else_301.
      R15 = 0x0;
.GLOBAL wr_sm_else_301.;
wr_sm_else_301.:
      R12 = 0x7ef311c7;
      R13 = R12 - R6;
      F14 = F6 * F13;
      R12 = 0x40000000;                 // 2.0
      F14 = F12 - F14;
      F13 = F13 * F14;
      F14 = F6 * F13;
      F14 = F12 - F14;
      F13 = F13 * F14;
      F14 = F6 * F13;
      F14 = F12 - F14;
      F13 = F13 * F14;
      R8 = DM(5, I5);
      R8 = TRUNC F8;
.GLOBAL wr_sm_else_292.;
wr_sm_else_292.:
.GLOBAL wr_sm_else_278.;
wr_sm_else_278.:
.GLOBAL wr_sm_else_277.;
wr_sm_else_277.:
      JUMP 0x83d038;                         // -> wr_sm_fi_302.
.GLOBAL wr_sm_else_275.;
wr_sm_else_275.:
      I12 = 0x83d037;                        // return address - 1: wr_sm_ret_303. - 1
      JUMP 0x840aef;                         // -> wr_sm_sub_st_due.
.GLOBAL wr_sm_ret_303.;
wr_sm_ret_303.:
.GLOBAL wr_sm_fi_302.;
wr_sm_fi_302.:
.GLOBAL wr_sm_else_270.;
wr_sm_else_270.:
      R15 = PASS R15;
      IF EQ JUMP 0x83d066;                   // -> wr_sm_else_304.
      DM(27, I2) = R13;                 // walive
      R9 = DM(0x2e6060);
      R7 = PASS R9;
      R9 = R9 + R8;
      I12 = 0x83d048;                        // return address - 1: wr_sm_ret_305. - 1
      JUMP 0x840603;                         // -> wr_sm_sub_place.
.GLOBAL wr_sm_ret_305.;
wr_sm_ret_305.:
      DM(0x2e6060) = R9;
      R0 = R9 - R7;
      R1 = DM(0x2e6044);
      R1 = PASS R1;
      IF EQ JUMP 0x83d056;                   // -> wr_sm_else_306.
      R0 = PASS R8;
.GLOBAL wr_sm_else_306.;
wr_sm_else_306.:
      DM(24, I2) = R0;                  // dg
      R12 = 0x0;
      F0 = FLOAT R0 BY R12, R1 = DM(16, I2);
      F1 = F1 - F0;
      DM(16, I2) = R1;                  // gp0
      R0 = 0x0;
      DM(15, I2) = R0;                  // ph0
      DM(19, I2) = R0;                  // seg
.GLOBAL wr_sm_else_304.;
wr_sm_else_304.:
      R13 = DM(0x2df700);
      R13 = LSHIFT R13 BY 8;
      R12 = -0x6fffeee4;
      R12 = R12 + R13;
      I1 = R12;
      R0 = DM(0, I1);
      R12 = DM(0x2e604c);
      R12 = PASS R12;
      IF GT JUMP 0x83d07d;                   // -> wr_sm_else_307.
      R0 = 0x0;
.GLOBAL wr_sm_else_307.;
wr_sm_else_307.:
      R12 = DM(0x2e6078);
      R13 = 0x2;
      COMP(R12, R13);
      IF GE JUMP 0x83d088;                   // -> wr_sm_else_308.
      R0 = 0x0;
.GLOBAL wr_sm_else_308.;
wr_sm_else_308.:
      R0 = PASS R0;
      IF EQ JUMP 0x83d08e;                   // -> wr_sm_else_309.
      R0 = 0x1;
.GLOBAL wr_sm_else_309.;
wr_sm_else_309.:
      R12 = DM(0x2e6078);
      R13 = 0x3;
      COMP(R12, R13);
      IF EQ JUMP 0x83d099;                   // -> wr_sm_else_310.
      R0 = 0x0;
.GLOBAL wr_sm_else_310.;
wr_sm_else_310.:
      R0 = PASS R0;
      IF NE JUMP 0x83d416;                   // -> wr_sm_else_311.
      R0 = DM(0x2df700);
      R12 = 0x1;
      R0 = R12 + R0;
      R1 = DM(0x200a17c0);
      COMP(R0, R1);
      IF NE JUMP 0x83d1b4;                   // -> wr_sm_else_312.
      R0 = 0x1;
      DM(0x200a17c4) = R0;
      R9 = DM(0x200a17c8);
      R12 = -0x1;
      R9 = R9 + R12;
      R0 = LSHIFT R9 BY 7;
      R12 = 0x200a15a0;
      R12 = R12 + R0;
      I0 = R12;
      I3 = 0x2e5400;
      R13 = 0x20;
      LCNTR = R13, DO wr_sm_hwend_313. UNTIL LCE;
      R0 = DM(I0, M6);
.GLOBAL wr_sm_hwend_313.;
wr_sm_hwend_313.:
      DM(I3, M6) = F0;
      R9 = LSHIFT R9 BY 9;
      R0 = DM(0x200a17cc);
      R9 = R9 + R0;
      R0 = DM(0x200a17d8);
      R9 = R9 + R0;
      I12 = 0x83d0dd;                        // return address - 1: wr_sm_ret_314. - 1
      JUMP 0x840603;                         // -> wr_sm_sub_place.
.GLOBAL wr_sm_ret_314.;
wr_sm_ret_314.:
      R1 = 0x1;
      R14 = 0x2e5480;
      R15 = 0x214;
      I12 = 0x83d0ea;                        // return address - 1: wr_sm_ret_315. - 1
      JUMP 0x840809;                         // -> wr_sm_sub_places.
.GLOBAL wr_sm_ret_315.;
wr_sm_ret_315.:
      I12 = 0x83d0f0;                        // return address - 1: wr_sm_ret_316. - 1
      JUMP 0x84085d;                         // -> wr_sm_sub_words.
.GLOBAL wr_sm_ret_316.;
wr_sm_ret_316.:
      I12 = 0x83d0f6;                        // return address - 1: wr_sm_ret_317. - 1
      JUMP 0x840912;                         // -> wr_sm_sub_floats.
.GLOBAL wr_sm_ret_317.;
wr_sm_ret_317.:
      R14 = 0x2e5480;
      R10 = 0x2e5cd0;
      R2 = 0x2e5400;
      R3 = 0x20;
      R7 = 0x0;                         // 0.0
      S3 = R3;
      S7 = R7;
      M3 = 0x10;
      R15 = 0x11;
.GLOBAL wr_sm_loop_318.;
wr_sm_loop_318.:
      I1 = R2;
      I3 = R14;
      I5 = R10;
      BIT SET MODE1 0xA00000;
      NOP;
      F8 = PASS F7, R0 = DM(I1, M6);
      F9 = PASS F7;
      F13 = PASS F7;
      R5 = PASS R5, F4 = DM(I3, M3);
      LCNTR = R3, DO wr_sm_hwend_319. UNTIL LCE;
      F12 = F0 * F4, F9 = F9 + F13, F0 = DM(I1, M6);
      R1 = PASS R4;
.GLOBAL wr_sm_hwend_319.;
wr_sm_hwend_319.:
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
      IF NE JUMP 0x83d10c;                   // -> wr_sm_loop_318.
      R9 = DM(0x200a17c8);
      R9 = R9 + 1;
      DM(0x200a17c8) = R9;
      R12 = 0x3;
      COMP(R9, R12);
      IF GE JUMP 0x83d160;                   // -> wr_sm_else_320.
      I0 = 0x2e5cd0;
      I3 = 0x200a16a0;
      R13 = 0x44;
      LCNTR = R13, DO wr_sm_hwend_321. UNTIL LCE;
      R0 = DM(I0, M6);
.GLOBAL wr_sm_hwend_321.;
wr_sm_hwend_321.:
      DM(I3, M6) = F0;
      JUMP 0x83d1b1;                         // -> wr_sm_fi_322.
.GLOBAL wr_sm_else_320.;
wr_sm_else_320.:
      I0 = 0x200a16a0;
      I3 = 0x2e5cd0;
      R13 = 0x44;
      LCNTR = R13, DO wr_sm_hwend_323. UNTIL LCE;
      R0 = DM(I0, M6);
      R1 = DM(0, I3);
      F1 = F1 + F0;
.GLOBAL wr_sm_hwend_323.;
wr_sm_hwend_323.:
      DM(I3, M6) = F1;
      R0 = 0x0;
      DM(0x2e6030) = R0;
      DM(0x2e6034) = R0;
      DM(0x200a17c0) = R0;
      R14 = 0x0;                        // 0.0
      R10 = DM(0x200a17dc);
      R12 = 0x3a83126f;                 // 0.0010000000474974513
      F11 = F10 * F12;
      R12 = 0x358637bd;                 // 9.999999974752427e-07
      F11 = F11 + F12;
      R8 = 0x11;
      I0 = 0x2e5cd0;
      I3 = 0x2e5cd8;
      M3 = 0x4;
      I12 = 0x83d19f;                        // return address - 1: wr_sm_ret_324. - 1
      JUMP 0x840b52;                         // -> wr_sm_sub_pick.
.GLOBAL wr_sm_ret_324.;
wr_sm_ret_324.:
      R9 = TRUNC F13;
      R0 = DM(0x200a17d8);
      R9 = R9 + R0;
      R0 = DM(0x200a17d4);
      R9 = MIN(R9, R0);
      DM(25, I2) = R9;                  // jj
      R0 = 0x1;
      DM(19, I2) = R0;                  // seg
.GLOBAL wr_sm_fi_322.;
wr_sm_fi_322.:
      JUMP 0x83d416;                         // -> wr_sm_fi_325.
.GLOBAL wr_sm_else_312.;
wr_sm_else_312.:
      R0 = DM(0x200a17c4);
      R0 = PASS R0;
      IF NE JUMP 0x83d416;                   // -> wr_sm_else_326.
      R0 = DM(0x200a17c0);
      R0 = PASS R0;
      IF NE JUMP 0x83d416;                   // -> wr_sm_else_327.
      R0 = DM(19, I2);                  // seg
      R0 = PASS R0;
      IF NE JUMP 0x83d416;                   // -> wr_sm_else_328.
      R0 = DM(15, I2);                  // ph0
      R12 = 0x100;
      COMP(R0, R12);
      IF LT JUMP 0x83d416;                   // -> wr_sm_else_329.
      I12 = 0x83d1d5;                        // return address - 1: wr_sm_ret_330. - 1
      JUMP 0x840be8;                         // -> wr_sm_sub_st_when.
.GLOBAL wr_sm_ret_330.;
wr_sm_ret_330.:
      R12 = 0x0;                        // 0.0
      F5 = MAX(F5, F12);
      F1 = F7 * F5;
      F1 = F1 + F6;
      R9 = TRUNC F1;
      I12 = 0x83d1e4;                        // return address - 1: wr_sm_ret_331. - 1
      JUMP 0x840603;                         // -> wr_sm_sub_place.
.GLOBAL wr_sm_ret_331.;
wr_sm_ret_331.:
      DM(0x200a17cc) = R9;
      F10 = FLOAT R9;
      R4 = DM(0x2e605c);
      F1 = F4 - F7;
      F1 = F1 * F5, R2 = DM(16, I2);
      F2 = F2 + F1;
      R3 = DM(0x2e6044);
      R3 = PASS R3;
      IF EQ JUMP 0x83d20b;                   // -> wr_sm_else_332.
      R0 = DM(0x2e606c);
      F0 = F0 * F2;
      R1 = 0x0;
      R0 = FIX F0 BY R1;
      F0 = FLOAT R0;
      F0 = F0 * F8;
      F2 = F2 - F0, R1 = DM(16, I2);
      F1 = F1 - F0;
      DM(16, I2) = R1;                  // gp0
.GLOBAL wr_sm_else_332.;
wr_sm_else_332.:
      DM(0x2e6068) = R2;
      R12 = 0x44400000;                 // 768.0
      F0 = F2 - F12;
      F1 = F2 + F12;
      R3 = DM(0x2e6044);
      R3 = PASS R3;
      IF NE JUMP 0x83d251;                   // -> wr_sm_else_333.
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
      JUMP 0x83d254;                         // -> wr_sm_fi_334.
.GLOBAL wr_sm_else_333.;
wr_sm_else_333.:
      R10 = -0x319194d8;                // -1000000000.0
.GLOBAL wr_sm_fi_334.;
wr_sm_fi_334.:
      R3 = DM(0x2e6078);
      R3 = PASS R3;
      IF EQ JUMP 0x83d261;                   // -> wr_sm_else_335.
      I12 = 0x83d260;                        // return address - 1: wr_sm_ret_336. - 1
      JUMP 0x840c47;                         // -> wr_sm_sub_st_bounds.
.GLOBAL wr_sm_ret_336.;
wr_sm_ret_336.:
.GLOBAL wr_sm_else_335.;
wr_sm_else_335.:
      COMP(F1, F0);
      IF GE JUMP 0x83d26e;                   // -> wr_sm_else_337.
      R12 = 0x44400000;                 // 768.0
      F0 = F1 - F12;
      F0 = MAX(F0, F10);
      F1 = MAX(F1, F10);
.GLOBAL wr_sm_else_337.;
wr_sm_else_337.:
      R12 = 0x0;                        // 0.0
      F3 = F12 - F1;
      F3 = MAX(F3, F0);
      R12 = 0x3f800000;                 // 1.0
      COMP(F3, F12);
      IF LE JUMP 0x83d40e;                   // -> wr_sm_else_338.
      R9 = TRUNC F1;
      DM(0x200a17d4) = R9;
      R2 = TRUNC F0;
      DM(0x200a17d0) = R2;
      F3 = F1 - F0;
      R12 = 0x42000000;                 // 32.0
      COMP(F3, F12);
      IF LT JUMP 0x83d405;                   // -> wr_sm_else_339.
      R0 = DM(0x2df700);
      R12 = 0x1;
      R0 = R12 + R0;
      DM(0x200a17c0) = R0;
      R0 = 0x1;
      DM(0x200a17c4) = R0;
      DM(0x200a17c8) = R0;
      R9 = DM(0x200a17cc);
      R1 = 0x10;
      R14 = 0x2e5400;
      R15 = 0x40;
      I12 = 0x83d2af;                        // return address - 1: wr_sm_ret_340. - 1
      JUMP 0x840809;                         // -> wr_sm_sub_places.
.GLOBAL wr_sm_ret_340.;
wr_sm_ret_340.:
      I12 = 0x83d2b5;                        // return address - 1: wr_sm_ret_341. - 1
      JUMP 0x84085d;                         // -> wr_sm_sub_words.
.GLOBAL wr_sm_ret_341.;
wr_sm_ret_341.:
      I12 = 0x83d2bb;                        // return address - 1: wr_sm_ret_342. - 1
      JUMP 0x840912;                         // -> wr_sm_sub_floats.
.GLOBAL wr_sm_ret_342.;
wr_sm_ret_342.:
      I0 = 0x2e5400;
      I3 = 0x200a15a0;
      R13 = 0x40;
      LCNTR = R13, DO wr_sm_hwend_343. UNTIL LCE;
      R0 = DM(I0, M6);
.GLOBAL wr_sm_hwend_343.;
wr_sm_hwend_343.:
      DM(I3, M6) = F0;
      R9 = DM(0x200a17cc);
      R0 = DM(0x200a17d0);
      R9 = R9 + R0;
      I12 = 0x83d2d9;                        // return address - 1: wr_sm_ret_344. - 1
      JUMP 0x840603;                         // -> wr_sm_sub_place.
.GLOBAL wr_sm_ret_344.;
wr_sm_ret_344.:
      R1 = 0x10;
      R14 = 0x2e5500;
      R15 = 0xa0;
      I12 = 0x83d2e6;                        // return address - 1: wr_sm_ret_345. - 1
      JUMP 0x840809;                         // -> wr_sm_sub_places.
.GLOBAL wr_sm_ret_345.;
wr_sm_ret_345.:
      I12 = 0x83d2ec;                        // return address - 1: wr_sm_ret_346. - 1
      JUMP 0x84085d;                         // -> wr_sm_sub_words.
.GLOBAL wr_sm_ret_346.;
wr_sm_ret_346.:
      I12 = 0x83d2f2;                        // return address - 1: wr_sm_ret_347. - 1
      JUMP 0x840912;                         // -> wr_sm_sub_floats.
.GLOBAL wr_sm_ret_347.;
wr_sm_ret_347.:
      I0 = 0x2e5400;
      R8 = 0x0;                         // 0.0
      R13 = 0x40;
      LCNTR = R13, DO wr_sm_hwend_348. UNTIL LCE;
      R0 = DM(I0, M6);
      F1 = F0 * F0;
.GLOBAL wr_sm_hwend_348.;
wr_sm_hwend_348.:
      F8 = F8 + F1;
      DM(0x200a17dc) = R8;
      I0 = 0x2e5500;
      R8 = 0x0;                         // 0.0
      R13 = 0x40;
      LCNTR = R13, DO wr_sm_hwend_349. UNTIL LCE;
      R0 = DM(I0, M6);
      F1 = F0 * F0;
.GLOBAL wr_sm_hwend_349.;
wr_sm_hwend_349.:
      F8 = F8 + F1;
      F9 = PASS F8;
      I0 = 0x2e5500;
      I1 = 0x2e5600;
      I3 = 0x2e5a80;
      R13 = 0x60;
      LCNTR = R13, DO wr_sm_hwend_350. UNTIL LCE;
      R0 = DM(I0, M6);
      F2 = F0 * F0, DM(I3, M6) = F8;
      R1 = DM(I1, M6);
      F3 = F1 * F1;
      F8 = F8 - F2;
      F8 = F8 + F3;
.GLOBAL wr_sm_hwend_350.;
wr_sm_hwend_350.:
      F9 = F9 + F3;
      R10 = DM(0x200a17dc);
      R12 = 0x3a83126f;                 // 0.0010000000474974513
      F11 = F10 * F12;
      R12 = 0x38d1b717;                 // 9.999999747378752e-05
      F9 = F9 * F12;
      F11 = F11 + F9;
      R12 = 0x358637bd;                 // 9.999999974752427e-07
      F11 = F11 + F12;
      DM(0x2e6074) = R11;
      I12 = 0x83d35a;                        // return address - 1: wr_sm_ret_351. - 1
      JUMP 0x840ca0;                         // -> wr_sm_sub_correlate.
.GLOBAL wr_sm_ret_351.;
wr_sm_ret_351.:
      I0 = 0x2e5780;
      I3 = 0x2e5900;
      R13 = 0x30;
      LCNTR = R13, DO wr_sm_hwend_352. UNTIL LCE;
      R0 = DM(I0, M6);
      R1 = DM(I0, M6);
      F0 = F0 + F1;
.GLOBAL wr_sm_hwend_352.;
wr_sm_hwend_352.:
      R0 = PASS R0, DM(I3, 2) = R0;
      I0 = 0x2e5504;
      R12 = 0x2e5500;
      I3 = R12;
      R13 = 0x9f;
      LCNTR = R13, DO wr_sm_hwend_353. UNTIL LCE;
      R0 = DM(I0, M6);
.GLOBAL wr_sm_hwend_353.;
wr_sm_hwend_353.:
      DM(I3, M6) = F0;
      I12 = 0x83d38a;                        // return address - 1: wr_sm_ret_354. - 1
      JUMP 0x840ca0;                         // -> wr_sm_sub_correlate.
.GLOBAL wr_sm_ret_354.;
wr_sm_ret_354.:
      I0 = 0x2e5780;
      I3 = 0x2e5904;
      R13 = 0x30;
      LCNTR = R13, DO wr_sm_hwend_355. UNTIL LCE;
      R0 = DM(I0, M6);
      R1 = DM(I0, M6);
      F0 = F0 + F1;
.GLOBAL wr_sm_hwend_355.;
wr_sm_hwend_355.:
      R0 = PASS R0, DM(I3, 2) = R0;
      R10 = DM(0x200a17dc);
      R12 = 0x358637bd;                 // 9.999999974752427e-07
      F10 = F10 + F12;
      R12 = 0x3b088889;                 // 0.0020833334419876337
      F14 = F10 * F12;
      R0 = DM(0x200a17d0);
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
      R0 = DM(0x200a17d0);
      R9 = DM(0x200a17d4);
      R9 = R9 - R0;
      R9 = LSHIFT R9 BY -5;
      R8 = R9 + 1;
      R12 = 0x30;
      R8 = MIN(R8, R12);
      R11 = DM(0x2e6074);
      I0 = 0x2e5900;
      I3 = 0x2e5a80;
      M3 = 0x2;
      I12 = 0x83d3e3;                        // return address - 1: wr_sm_ret_356. - 1
      JUMP 0x840b52;                         // -> wr_sm_sub_pick.
.GLOBAL wr_sm_ret_356.;
wr_sm_ret_356.:
      R9 = TRUNC F13;
      R9 = LSHIFT R9 BY 4;
      R12 = -0x10;
      R9 = R12 + R9;
      R0 = DM(0x200a17d0);
      R9 = R9 + R0;
      R0 = DM(0x2e6044);
      R0 = PASS R0;
      IF NE JUMP 0x83d3ff;                   // -> wr_sm_else_357.
      R1 = DM(0x200a17cc);
      R1 = -R1;
      R9 = MAX(R9, R1);
.GLOBAL wr_sm_else_357.;
wr_sm_else_357.:
      DM(0x200a17d8) = R9;
      JUMP 0x83d40b;                         // -> wr_sm_fi_358.
.GLOBAL wr_sm_else_339.;
wr_sm_else_339.:
      DM(25, I2) = R9;                  // jj
      R0 = 0x1;
      DM(19, I2) = R0;                  // seg
.GLOBAL wr_sm_fi_358.;
wr_sm_fi_358.:
      JUMP 0x83d416;                         // -> wr_sm_fi_359.
.GLOBAL wr_sm_else_338.;
wr_sm_else_338.:
      R9 = 0x0;
      DM(25, I2) = R9;                  // jj
      R0 = 0x1;
      DM(19, I2) = R0;                  // seg
.GLOBAL wr_sm_fi_359.;
wr_sm_fi_359.:
.GLOBAL wr_sm_else_329.;
wr_sm_else_329.:
.GLOBAL wr_sm_else_328.;
wr_sm_else_328.:
.GLOBAL wr_sm_else_327.;
wr_sm_else_327.:
.GLOBAL wr_sm_else_326.;
wr_sm_else_326.:
.GLOBAL wr_sm_fi_325.;
wr_sm_fi_325.:
.GLOBAL wr_sm_else_311.;
wr_sm_else_311.:
.GLOBAL wr_sm_else_255.;
wr_sm_else_255.:
      I3 = 0x2e5760;
      R0 = 0x0;                         // 0.0
      R1 = 0x0;                         // 0.0
      R13 = 0x20;
      LCNTR = R13, DO wr_sm_hwend_360. UNTIL LCE;
      DM(I3, M6) = F0;
.GLOBAL wr_sm_hwend_360.;
wr_sm_hwend_360.:
      DM(I3, M6) = F1;
      R15 = 0x3f800000;                 // 1.0
      R13 = 0x0;                        // 0.0
      R0 = DM(24, I2);                  // dg
      R0 = PASS R0;
      IF EQ JUMP 0x83d480;                   // -> wr_sm_else_361.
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
      IF EQ JUMP 0x83d457;                   // -> wr_sm_else_362.
      I12 = 0x83d456;                        // return address - 1: wr_sm_ret_363. - 1
      JUMP 0x840603;                         // -> wr_sm_sub_place.
.GLOBAL wr_sm_ret_363.;
wr_sm_ret_363.:
.GLOBAL wr_sm_else_362.;
wr_sm_else_362.:
      R12 = DM(0x2e6054);
      R9 = MAX(R9, R12);
      R12 = 0x0;                        // 0.0
      R13 = DM(27, I2);                 // walive
      F13 = F12 - F13;
      I12 = 0x83d467;                        // return address - 1: wr_sm_ret_364. - 1
      JUMP 0x840ce9;                         // -> wr_sm_sub_taps.
.GLOBAL wr_sm_ret_364.;
wr_sm_ret_364.:
      I12 = 0x83d46d;                        // return address - 1: wr_sm_ret_365. - 1
      JUMP 0x84085d;                         // -> wr_sm_sub_words.
.GLOBAL wr_sm_ret_365.;
wr_sm_ret_365.:
      I12 = 0x83d473;                        // return address - 1: wr_sm_ret_366. - 1
      JUMP 0x840d76;                         // -> wr_sm_sub_products.
.GLOBAL wr_sm_ret_366.;
wr_sm_ret_366.:
      R4 = DM(15, I2);                  // ph0
      F4 = FLOAT R4;
      R12 = 0x3f000000;                 // 0.5
      F4 = F4 + F12, R13 = DM(27, I2);
      F15 = F4 * F13;
.GLOBAL wr_sm_else_361.;
wr_sm_else_361.:
      R9 = DM(0x2e6060);
      I12 = 0x83d488;                        // return address - 1: wr_sm_ret_367. - 1
      JUMP 0x840ce9;                         // -> wr_sm_sub_taps.
.GLOBAL wr_sm_ret_367.;
wr_sm_ret_367.:
      I12 = 0x83d48e;                        // return address - 1: wr_sm_ret_368. - 1
      JUMP 0x84085d;                         // -> wr_sm_sub_words.
.GLOBAL wr_sm_ret_368.;
wr_sm_ret_368.:
      I12 = 0x83d494;                        // return address - 1: wr_sm_ret_369. - 1
      JUMP 0x840d76;                         // -> wr_sm_sub_products.
.GLOBAL wr_sm_ret_369.;
wr_sm_ret_369.:
      R9 = DM(0x2e6030);
      R0 = DM(0x2e6034);
      DM(3, I2) = R0;                   // frac
      R1 = DM(0x2e6040);
      R0 = DM(0x2e6044);
      R0 = PASS R0;
      IF EQ JUMP 0x83d4ac;                   // -> wr_sm_else_370.
      COMP(R9, R1);
      IF LT JUMP 0x83d4ac;                   // -> wr_sm_else_371.
      R9 = R9 - R1;
.GLOBAL wr_sm_else_371.;
wr_sm_else_371.:
.GLOBAL wr_sm_else_370.;
wr_sm_else_370.:
      R7 = DM(7, I2);                   // mode
      R12 = 0x2;
      COMP(R7, R12);
      IF LT JUMP 0x83d4ba;                   // -> wr_sm_else_372.
      R0 = DM(4, I2);                   // lo
      R9 = R9 + R0;
      JUMP 0x83d4c1;                         // -> wr_sm_fi_373.
.GLOBAL wr_sm_else_372.;
wr_sm_else_372.:
      R8 = DM(5, I2);                   // hi
      R12 = -0x1;
      R8 = R8 + R12;
      R9 = R8 - R9;
.GLOBAL wr_sm_fi_373.;
wr_sm_fi_373.:
      DM(2, I2) = R9;                   // pos
      I12 = 0x83d4c8;                        // return address - 1: wr_sm_ret_374. - 1
      JUMP 0x840e13;                         // -> wr_sm_sub_st_clock.
.GLOBAL wr_sm_ret_374.;
wr_sm_ret_374.:
      R13 = DM(0x2df700);
      R13 = LSHIFT R13 BY 8;
      R12 = -0x6fffeee4;
      R12 = R12 + R13;
      I1 = R12;
      R4 = DM(0, I1);
      R12 = DM(0x2e604c);
      R12 = PASS R12;
      IF GT JUMP 0x83d4e0;                   // -> wr_sm_else_375.
      R4 = 0x0;
.GLOBAL wr_sm_else_375.;
wr_sm_else_375.:
      R4 = PASS R4;
      IF EQ JUMP 0x83d4e6;                   // -> wr_sm_else_376.
      R4 = 0x1;
.GLOBAL wr_sm_else_376.;
wr_sm_else_376.:
      R5 = 0x0;
      R12 = DM(0x2e6078);
      R13 = 0x2;
      COMP(R12, R13);
      IF NE JUMP 0x83d4f2;                   // -> wr_sm_else_377.
      R5 = PASS R4;
.GLOBAL wr_sm_else_377.;
wr_sm_else_377.:
      R6 = DM(57, I1);
      DM(56, I1) = R6;
      R12 = 0x3d800000;                 // 0.0625
      F7 = F6 - F12;
      R5 = PASS R5;
      IF EQ JUMP 0x83d501;                   // -> wr_sm_else_378.
      F7 = F6 + F12;
.GLOBAL wr_sm_else_378.;
wr_sm_else_378.:
      R12 = 0x0;                        // 0.0
      F7 = MAX(F7, F12);
      R12 = 0x3f800000;                 // 1.0
      F7 = MIN(F7, F12);
      DM(57, I1) = R7;
      R3 = 0x0;
      R5 = PASS R5;
      IF EQ JUMP 0x83d514;                   // -> wr_sm_else_379.
      R3 = 0x1;
.GLOBAL wr_sm_else_379.;
wr_sm_else_379.:
      R12 = 0x0;                        // 0.0
      COMP(F6, F12);
      IF LE JUMP 0x83d51c;                   // -> wr_sm_else_380.
      R3 = 0x1;
.GLOBAL wr_sm_else_380.;
wr_sm_else_380.:
      R4 = PASS R4;
      IF NE JUMP 0x83d522;                   // -> wr_sm_else_381.
      R3 = 0x0;
.GLOBAL wr_sm_else_381.;
wr_sm_else_381.:
      R3 = PASS R3;
      IF EQ JUMP 0x83de3b;                   // -> wr_sm_else_382.
      R15 = 0x0;
      R0 = DM(56, I1);
      R1 = DM(57, I1);
      R12 = 0x3f800000;                 // 1.0
      COMP(F0, F12);
      IF GE JUMP 0x83d535;                   // -> wr_sm_else_383.
      R15 = 0x1;
.GLOBAL wr_sm_else_383.;
wr_sm_else_383.:
      COMP(F1, F12);
      IF GE JUMP 0x83d53b;                   // -> wr_sm_else_384.
      R15 = 0x1;
.GLOBAL wr_sm_else_384.;
wr_sm_else_384.:
      R15 = PASS R15;
      IF EQ JUMP 0x83d551;                   // -> wr_sm_else_385.
      R12 = 0x2e5760;
      I0 = R12;
      R13 = 0x6a0;
      R12 = R12 + R13;
      I3 = R12;
      R12 = 0x40;
.GLOBAL wr_sm_loop_386.;
wr_sm_loop_386.:
      R0 = DM(I0, M6);
      DM(I3, M6) = F0;
      R12 = R12 - 1;
      IF NE JUMP 0x83d54b;                   // -> wr_sm_loop_386.
.GLOBAL wr_sm_else_385.;
wr_sm_else_385.:
      R0 = DM(18, I1);
      R12 = 0x1;
      R0 = R12 + R0;
      DM(18, I1) = R0;
      R9 = DM(3, I1);
      R12 = DM(4, I2);                  // lo
      R9 = R12 + R9, R11 = DM(0, I1);
      I0 = R11;
      R13 = DM(1, I0);
      R14 = DM(3, I0);
      R15 = DM(0, I0);
      R10 = DM(4, I1);
      COMP(R10, R13);
      IF LT JUMP 0x83d570;                   // -> wr_sm_else_387.
      R10 = 0x0;
.GLOBAL wr_sm_else_387.;
wr_sm_else_387.:
      R12 = LSHIFT R10 BY 4;
      R12 = R12 + R14;
      I3 = R12;
      R0 = DM(0, I3);
      COMP(R9, R0);
      IF GE JUMP 0x83d57e;                   // -> wr_sm_else_388.
      R10 = 0x0;
.GLOBAL wr_sm_else_388.;
wr_sm_else_388.:
      R12 = 0x1;
      R8 = R12 + R10;
      COMP(R8, R13);
      IF GE JUMP 0x83d593;                   // -> wr_sm_else_389.
      R12 = LSHIFT R8 BY 4;
      R12 = R12 + R14;
      I3 = R12;
      R0 = DM(0, I3);
      COMP(R0, R9);
      IF GT JUMP 0x83d593;                   // -> wr_sm_else_390.
      R10 = PASS R8;
.GLOBAL wr_sm_else_390.;
wr_sm_else_390.:
.GLOBAL wr_sm_else_389.;
wr_sm_else_389.:
      R12 = 0x1;
      R8 = R12 + R10;
      COMP(R8, R13);
      IF GE JUMP 0x83d5a8;                   // -> wr_sm_else_391.
      R12 = LSHIFT R8 BY 4;
      R12 = R12 + R14;
      I3 = R12;
      R0 = DM(0, I3);
      COMP(R0, R9);
      IF GT JUMP 0x83d5a8;                   // -> wr_sm_else_392.
      R10 = PASS R8;
.GLOBAL wr_sm_else_392.;
wr_sm_else_392.:
.GLOBAL wr_sm_else_391.;
wr_sm_else_391.:
      DM(4, I1) = R10;
      R12 = LSHIFT R10 BY 4;
      R12 = R12 + R14;
      I3 = R12;
      R0 = DM(0, I3);
      R1 = DM(1, I3);
      R3 = PASS R15, R2 = DM(2, I3);
      R12 = 0x1;
      R8 = R12 + R10;
      COMP(R8, R13);
      IF GE JUMP 0x83d5c1;                   // -> wr_sm_else_393.
      R3 = DM(4, I3);
.GLOBAL wr_sm_else_393.;
wr_sm_else_393.:
      DM(13, I1) = R2;
      DM(6, I1) = R3;
      R4 = LSHIFT R1 BY -31;
      R4 = R3 - R0, DM(8, I1) = R4;
      R4 = LSHIFT R4 BY -1;
      R12 = 0x7fffffff;
      R5 = R1 AND R12;
      R5 = MIN(R5, R4);
      R8 = PASS R0;
      R8 = R8 + R5;
      DM(5, I1) = R8;
      R12 = 0x80;
      R6 = R12 + R3;
      R6 = MIN(R6, R15);
      R6 = R6 - R8;
      R12 = 0x1;
      R6 = MAX(R6, R12);
      DM(7, I1) = R6;
      R7 = LSHIFT R6 BY -1;
      R12 = 0x100;
      R7 = MAX(R7, R12);
      R12 = 0xb40;
      R7 = MIN(R7, R12);
      DM(9, I1) = R7;
      R0 = LSHIFT R7 BY -2;
      F1 = FLOAT R7, DM(11, I1) = R0;
      R12 = 0x7ef311c7;
      R0 = R12 - R1;
      F2 = F1 * F0;
      R12 = 0x40000000;                 // 2.0
      F2 = F12 - F2;
      F0 = F0 * F2;
      F2 = F1 * F0;
      F2 = F12 - F2;
      F0 = F0 * F2;
      F2 = F1 * F0;
      F2 = F12 - F2;
      F0 = F0 * F2;
      DM(10, I1) = R0;
      R7 = 0x1;
      R0 = DM(8, I1);
      R0 = PASS R0;
      IF EQ JUMP 0x83d61c;                   // -> wr_sm_else_394.
      R7 = 0x0;
.GLOBAL wr_sm_else_394.;
wr_sm_else_394.:
      R0 = DM(0x2e605c);
      R1 = DM(0x2e6058);
      COMP(F0, F1);
      IF LT JUMP 0x83d628;                   // -> wr_sm_else_395.
      R7 = 0x0;
.GLOBAL wr_sm_else_395.;
wr_sm_else_395.:
      R8 = DM(0x2e6060);
      R2 = DM(4, I2);                   // lo
      R8 = R8 + R2, R2 = DM(5, I1);
      COMP(R8, R2);
      IF GE JUMP 0x83d636;                   // -> wr_sm_else_396.
      R7 = 0x0;
.GLOBAL wr_sm_else_396.;
wr_sm_else_396.:
      R3 = DM(6, I1);
      F3 = FLOAT R3;
      R12 = 0x42900000;                 // 72.0
      F3 = F3 + F12;
      R12 = 0x43200000;                 // 160.0
      F4 = F12 * F0;
      F3 = F3 - F4, R9 = DM(3, I1);
      R12 = DM(4, I2);                  // lo
      R9 = R12 + R9;
      F5 = FLOAT R9;
      COMP(F5, F3);
      IF LT JUMP 0x83d652;                   // -> wr_sm_else_397.
      R7 = 0x0;
.GLOBAL wr_sm_else_397.;
wr_sm_else_397.:
      R0 = DM(14, I1);
      DM(15, I1) = R0;
      R7 = PASS R7;
      IF EQ JUMP 0x83d666;                   // -> wr_sm_else_398.
      R12 = 0x3daaaaab;                 // 0.0833333358168602
      F0 = F0 + F12;
      R12 = 0x3f800000;                 // 1.0
      F0 = MIN(F0, F12);
      JUMP 0x83d66e;                         // -> wr_sm_fi_399.
.GLOBAL wr_sm_else_398.;
wr_sm_else_398.:
      R12 = 0x3e800000;                 // 0.25
      F0 = F0 - F12;
      R12 = 0x0;                        // 0.0
      F0 = MAX(F0, F12);
.GLOBAL wr_sm_fi_399.;
wr_sm_fi_399.:
      DM(14, I1) = R0;
      R0 = DM(15, I1);
      R1 = DM(14, I1);
      F0 = F0 + F1;
      R12 = 0x0;                        // 0.0
      COMP(F0, F12);
      IF LE JUMP 0x83db10;                   // -> wr_sm_else_400.
      R2 = 0x0;
      R1 = DM(35, I1);
      R1 = PASS R1;
      IF LT JUMP 0x83d685;                   // -> wr_sm_else_401.
      R2 = 0x1;
.GLOBAL wr_sm_else_401.;
wr_sm_else_401.:
      R1 = DM(36, I1);
      R1 = PASS R1;
      IF LT JUMP 0x83d68d;                   // -> wr_sm_else_402.
      R2 = 0x1;
.GLOBAL wr_sm_else_402.;
wr_sm_else_402.:
      R1 = DM(37, I1);
      R1 = PASS R1;
      IF LT JUMP 0x83d695;                   // -> wr_sm_else_403.
      R2 = 0x1;
.GLOBAL wr_sm_else_403.;
wr_sm_else_403.:
      R1 = DM(38, I1);
      R1 = PASS R1;
      IF LT JUMP 0x83d69d;                   // -> wr_sm_else_404.
      R2 = 0x1;
.GLOBAL wr_sm_else_404.;
wr_sm_else_404.:
      R2 = PASS R2;
      IF NE JUMP 0x83d70c;                   // -> wr_sm_else_405.
      I12 = 0x83d6a6;                        // return address - 1: wr_sm_ret_406. - 1
      JUMP 0x840e59;                         // -> wr_sm_sub_hg_place.
.GLOBAL wr_sm_ret_406.;
wr_sm_ret_406.:
      R0 = DM(11, I1);
      R1 = 0x0;
      R0 = R0 * R1 (SSI);
      DM(35, I1) = R0;
      F0 = FLOAT R0;
      R1 = DM(0x2e6058);
      F0 = F0 * F1;
      F2 = FLOAT R11;
      F0 = F0 + F2;
      DM(31, I1) = R0;
      I12 = 0x83d6bf;                        // return address - 1: wr_sm_ret_407. - 1
      JUMP 0x840e59;                         // -> wr_sm_sub_hg_place.
.GLOBAL wr_sm_ret_407.;
wr_sm_ret_407.:
      R0 = DM(11, I1);
      R1 = 0x1;
      R0 = R0 * R1 (SSI);
      DM(36, I1) = R0;
      F0 = FLOAT R0;
      R1 = DM(0x2e6058);
      F0 = F0 * F1;
      F2 = FLOAT R11;
      F0 = F0 + F2;
      DM(32, I1) = R0;
      I12 = 0x83d6d8;                        // return address - 1: wr_sm_ret_408. - 1
      JUMP 0x840e59;                         // -> wr_sm_sub_hg_place.
.GLOBAL wr_sm_ret_408.;
wr_sm_ret_408.:
      R0 = DM(11, I1);
      R1 = 0x2;
      R0 = R0 * R1 (SSI);
      DM(37, I1) = R0;
      F0 = FLOAT R0;
      R1 = DM(0x2e6058);
      F0 = F0 * F1;
      F2 = FLOAT R11;
      F0 = F0 + F2;
      DM(33, I1) = R0;
      I12 = 0x83d6f1;                        // return address - 1: wr_sm_ret_409. - 1
      JUMP 0x840e59;                         // -> wr_sm_sub_hg_place.
.GLOBAL wr_sm_ret_409.;
wr_sm_ret_409.:
      R0 = DM(11, I1);
      R1 = 0x3;
      R0 = R0 * R1 (SSI);
      DM(38, I1) = R0;
      F0 = FLOAT R0;
      R1 = DM(0x2e6058);
      F0 = F0 * F1;
      F2 = FLOAT R11;
      F0 = F0 + F2;
      DM(34, I1) = R0;
      R0 = DM(11, I1);
      DM(16, I1) = R0;
      JUMP 0x83d7dd;                         // -> wr_sm_fi_410.
.GLOBAL wr_sm_else_405.;
wr_sm_else_405.:
      R8 = DM(16, I1);
      R12 = -0x20;
      R8 = R8 + R12;
      DM(16, I1) = R8;
      R8 = PASS R8;
      IF GT JUMP 0x83d7dd;                   // -> wr_sm_else_411.
      R0 = 0x0;
      R1 = DM(35, I1);
      R0 = PASS R0;
      IF NE JUMP 0x83d73e;                   // -> wr_sm_else_412.
      R1 = PASS R1;
      IF GE JUMP 0x83d73e;                   // -> wr_sm_else_413.
      I12 = 0x83d728;                        // return address - 1: wr_sm_ret_414. - 1
      JUMP 0x840e59;                         // -> wr_sm_sub_hg_place.
.GLOBAL wr_sm_ret_414.;
wr_sm_ret_414.:
      R0 = DM(11, I1);
      R1 = 0x0;
      R0 = R0 * R1 (SSI);
      DM(35, I1) = R0;
      F0 = FLOAT R0;
      R1 = DM(0x2e6058);
      F0 = F0 * F1;
      F2 = FLOAT R11;
      F0 = F0 + F2;
      DM(31, I1) = R0;
      R0 = 0x1;
.GLOBAL wr_sm_else_413.;
wr_sm_else_413.:
.GLOBAL wr_sm_else_412.;
wr_sm_else_412.:
      R1 = DM(36, I1);
      R0 = PASS R0;
      IF NE JUMP 0x83d763;                   // -> wr_sm_else_415.
      R1 = PASS R1;
      IF GE JUMP 0x83d763;                   // -> wr_sm_else_416.
      I12 = 0x83d74d;                        // return address - 1: wr_sm_ret_417. - 1
      JUMP 0x840e59;                         // -> wr_sm_sub_hg_place.
.GLOBAL wr_sm_ret_417.;
wr_sm_ret_417.:
      R0 = DM(11, I1);
      R1 = 0x0;
      R0 = R0 * R1 (SSI);
      DM(36, I1) = R0;
      F0 = FLOAT R0;
      R1 = DM(0x2e6058);
      F0 = F0 * F1;
      F2 = FLOAT R11;
      F0 = F0 + F2;
      DM(32, I1) = R0;
      R0 = 0x1;
.GLOBAL wr_sm_else_416.;
wr_sm_else_416.:
.GLOBAL wr_sm_else_415.;
wr_sm_else_415.:
      R1 = DM(37, I1);
      R0 = PASS R0;
      IF NE JUMP 0x83d788;                   // -> wr_sm_else_418.
      R1 = PASS R1;
      IF GE JUMP 0x83d788;                   // -> wr_sm_else_419.
      I12 = 0x83d772;                        // return address - 1: wr_sm_ret_420. - 1
      JUMP 0x840e59;                         // -> wr_sm_sub_hg_place.
.GLOBAL wr_sm_ret_420.;
wr_sm_ret_420.:
      R0 = DM(11, I1);
      R1 = 0x0;
      R0 = R0 * R1 (SSI);
      DM(37, I1) = R0;
      F0 = FLOAT R0;
      R1 = DM(0x2e6058);
      F0 = F0 * F1;
      F2 = FLOAT R11;
      F0 = F0 + F2;
      DM(33, I1) = R0;
      R0 = 0x1;
.GLOBAL wr_sm_else_419.;
wr_sm_else_419.:
.GLOBAL wr_sm_else_418.;
wr_sm_else_418.:
      R1 = DM(38, I1);
      R0 = PASS R0;
      IF NE JUMP 0x83d7ad;                   // -> wr_sm_else_421.
      R1 = PASS R1;
      IF GE JUMP 0x83d7ad;                   // -> wr_sm_else_422.
      I12 = 0x83d797;                        // return address - 1: wr_sm_ret_423. - 1
      JUMP 0x840e59;                         // -> wr_sm_sub_hg_place.
.GLOBAL wr_sm_ret_423.;
wr_sm_ret_423.:
      R0 = DM(11, I1);
      R1 = 0x0;
      R0 = R0 * R1 (SSI);
      DM(38, I1) = R0;
      F0 = FLOAT R0;
      R1 = DM(0x2e6058);
      F0 = F0 * F1;
      F2 = FLOAT R11;
      F0 = F0 + F2;
      DM(34, I1) = R0;
      R0 = 0x1;
.GLOBAL wr_sm_else_422.;
wr_sm_else_422.:
.GLOBAL wr_sm_else_421.;
wr_sm_else_421.:
      R0 = PASS R0;
      IF EQ JUMP 0x83d7dd;                   // -> wr_sm_else_424.
      R0 = DM(17, I1);
      R12 = 0x19660d;
      R0 = R0 * R12 (SSI);
      R12 = 0x3c6ef35f;
      R0 = R12 + R0;
      DM(17, I1) = R0;
      R1 = LSHIFT R0 BY -8;
      R12 = 0xffff;
      R1 = R1 AND R12;
      R12 = -0x10;
      F1 = FLOAT R1 BY R12;
      R12 = 0x3f4ccccd;                 // 0.800000011920929
      F1 = F1 * F12;
      R12 = 0x3f19999a;                 // 0.6000000238418579
      F1 = F1 + F12, R2 = DM(11, I1);
      F2 = FLOAT R2;
      F1 = F1 * F2;
      R1 = TRUNC F1, R8 = DM(16, I1);
      R8 = R8 + R1;
      DM(16, I1) = R8;
.GLOBAL wr_sm_else_424.;
wr_sm_else_424.:
.GLOBAL wr_sm_else_411.;
wr_sm_else_411.:
.GLOBAL wr_sm_fi_410.;
wr_sm_fi_410.:
      R0 = DM(15, I1);
      R1 = DM(14, I1);
      R12 = 0x3f800000;                 // 1.0
      F2 = F12 - F0;
      F9 = F0 - F1;
      R12 = 0x3d000000;                 // 0.03125
      F9 = F9 * F12;
      R12 = 0x2e5760;
      I0 = R12;
      I3 = R12;
      R13 = 0x20;
.GLOBAL wr_sm_loop_425.;
wr_sm_loop_425.:
      R0 = DM(I0, M6);
      F0 = F0 * F2, R1 = DM(I0, M6);
      F1 = F1 * F2, DM(I3, M6) = F0;
      F2 = F2 + F9, DM(I3, M6) = F1;
      R13 = R13 - 1;
      IF NE JUMP 0x83d7f5;                   // -> wr_sm_loop_425.
      R5 = 0x0;                         // 0.0
      R6 = DM(10, I1);
      R0 = DM(35, I1);
      R0 = PASS R0;
      IF LT JUMP 0x83d834;                   // -> wr_sm_else_426.
      F1 = FLOAT R0;
      F1 = F1 * F6;
      R12 = 0x3f000000;                 // 0.5
      F1 = F1 - F12;
      R12 = 0x40490fdb;                 // 3.1415927410125732
      F1 = F1 * F12;
      F3 = F1 * F1;
      R2 = 0x37d00d01;                  // 2.4801587642286904e-05
      F2 = F2 * F3;
      R12 = -0x4549f49f;                // -0.0013888889225199819
      F2 = F2 + F12;
      F2 = F2 * F3;
      R12 = 0x3d2aaaab;                 // 0.0416666679084301
      F2 = F2 + F12;
      F2 = F2 * F3;
      R12 = -0x41000000;                // -0.5
      F2 = F2 + F12;
      F2 = F2 * F3;
      R12 = 0x3f800000;                 // 1.0
      F2 = F2 + F12;
      F2 = F2 * F2;
      F2 = F2 * F2;
      F5 = F5 + F2;
.GLOBAL wr_sm_else_426.;
wr_sm_else_426.:
      R0 = DM(36, I1);
      R0 = PASS R0;
      IF LT JUMP 0x83d861;                   // -> wr_sm_else_427.
      F1 = FLOAT R0;
      F1 = F1 * F6;
      R12 = 0x3f000000;                 // 0.5
      F1 = F1 - F12;
      R12 = 0x40490fdb;                 // 3.1415927410125732
      F1 = F1 * F12;
      F3 = F1 * F1;
      R2 = 0x37d00d01;                  // 2.4801587642286904e-05
      F2 = F2 * F3;
      R12 = -0x4549f49f;                // -0.0013888889225199819
      F2 = F2 + F12;
      F2 = F2 * F3;
      R12 = 0x3d2aaaab;                 // 0.0416666679084301
      F2 = F2 + F12;
      F2 = F2 * F3;
      R12 = -0x41000000;                // -0.5
      F2 = F2 + F12;
      F2 = F2 * F3;
      R12 = 0x3f800000;                 // 1.0
      F2 = F2 + F12;
      F2 = F2 * F2;
      F2 = F2 * F2;
      F5 = F5 + F2;
.GLOBAL wr_sm_else_427.;
wr_sm_else_427.:
      R0 = DM(37, I1);
      R0 = PASS R0;
      IF LT JUMP 0x83d88e;                   // -> wr_sm_else_428.
      F1 = FLOAT R0;
      F1 = F1 * F6;
      R12 = 0x3f000000;                 // 0.5
      F1 = F1 - F12;
      R12 = 0x40490fdb;                 // 3.1415927410125732
      F1 = F1 * F12;
      F3 = F1 * F1;
      R2 = 0x37d00d01;                  // 2.4801587642286904e-05
      F2 = F2 * F3;
      R12 = -0x4549f49f;                // -0.0013888889225199819
      F2 = F2 + F12;
      F2 = F2 * F3;
      R12 = 0x3d2aaaab;                 // 0.0416666679084301
      F2 = F2 + F12;
      F2 = F2 * F3;
      R12 = -0x41000000;                // -0.5
      F2 = F2 + F12;
      F2 = F2 * F3;
      R12 = 0x3f800000;                 // 1.0
      F2 = F2 + F12;
      F2 = F2 * F2;
      F2 = F2 * F2;
      F5 = F5 + F2;
.GLOBAL wr_sm_else_428.;
wr_sm_else_428.:
      R0 = DM(38, I1);
      R0 = PASS R0;
      IF LT JUMP 0x83d8bb;                   // -> wr_sm_else_429.
      F1 = FLOAT R0;
      F1 = F1 * F6;
      R12 = 0x3f000000;                 // 0.5
      F1 = F1 - F12;
      R12 = 0x40490fdb;                 // 3.1415927410125732
      F1 = F1 * F12;
      F3 = F1 * F1;
      R2 = 0x37d00d01;                  // 2.4801587642286904e-05
      F2 = F2 * F3;
      R12 = -0x4549f49f;                // -0.0013888889225199819
      F2 = F2 + F12;
      F2 = F2 * F3;
      R12 = 0x3d2aaaab;                 // 0.0416666679084301
      F2 = F2 + F12;
      F2 = F2 * F3;
      R12 = -0x41000000;                // -0.5
      F2 = F2 + F12;
      F2 = F2 * F3;
      R12 = 0x3f800000;                 // 1.0
      F2 = F2 + F12;
      F2 = F2 * F2;
      F2 = F2 * F2;
      F5 = F5 + F2;
.GLOBAL wr_sm_else_429.;
wr_sm_else_429.:
      R12 = 0x3a83126f;                 // 0.0010000000474974513
      F5 = MAX(F5, F12);
      R0 = LSHIFT R5 BY -1;
      R12 = 0x5f3759df;
      R0 = R12 - R0;
      F1 = F0 * F0;
      F1 = F1 * F5;
      R12 = 0x3f000000;                 // 0.5
      F1 = F1 * F12;
      R12 = 0x3fc00000;                 // 1.5
      F1 = F12 - F1;
      F0 = F0 * F1;
      F1 = F0 * F0;
      F1 = F1 * F5;
      R12 = 0x3f000000;                 // 0.5
      F1 = F1 * F12;
      R12 = 0x3fc00000;                 // 1.5
      F1 = F12 - F1;
      F0 = F0 * F1;
      F1 = F0 * F0;
      F1 = F1 * F5;
      R12 = 0x3f000000;                 // 0.5
      F1 = F1 * F12;
      R12 = 0x3fc00000;                 // 1.5
      F1 = F12 - F1;
      F0 = F0 * F1;
      DM(19, I1) = R0;
      R0 = DM(35, I1);
      R0 = PASS R0;
      IF LT JUMP 0x83d978;                   // -> wr_sm_else_430.
      R6 = DM(10, I1);
      F1 = FLOAT R0, R7 = DM(19, I1);
      F1 = F1 * F6;
      R12 = 0x3f000000;                 // 0.5
      F1 = F1 - F12;
      R12 = 0x40490fdb;                 // 3.1415927410125732
      F1 = F1 * F12;
      F3 = F1 * F1;
      R2 = 0x37d00d01;                  // 2.4801587642286904e-05
      F2 = F2 * F3;
      R12 = -0x4549f49f;                // -0.0013888889225199819
      F2 = F2 + F12;
      F2 = F2 * F3;
      R12 = 0x3d2aaaab;                 // 0.0416666679084301
      F2 = F2 + F12;
      F2 = F2 * F3;
      R12 = -0x41000000;                // -0.5
      F2 = F2 + F12;
      F2 = F2 * F3;
      R12 = 0x3f800000;                 // 1.0
      F2 = F2 + F12;
      F2 = F2 * F2, R3 = DM(15, I1);
      F2 = F2 * F3;
      F2 = F2 * F7;
      R0 = DM(35, I1);
      R12 = 0x20;
      R0 = R12 + R0;
      F1 = FLOAT R0;
      F1 = F1 * F6;
      R12 = 0x3f800000;                 // 1.0
      F1 = MIN(F1, F12);
      R12 = 0x3f000000;                 // 0.5
      F1 = F1 - F12;
      R12 = 0x40490fdb;                 // 3.1415927410125732
      F1 = F1 * F12;
      F3 = F1 * F1;
      R9 = 0x37d00d01;                  // 2.4801587642286904e-05
      F9 = F9 * F3;
      R12 = -0x4549f49f;                // -0.0013888889225199819
      F9 = F9 + F12;
      F9 = F9 * F3;
      R12 = 0x3d2aaaab;                 // 0.0416666679084301
      F9 = F9 + F12;
      F9 = F9 * F3;
      R12 = -0x41000000;                // -0.5
      F9 = F9 + F12;
      F9 = F9 * F3;
      R12 = 0x3f800000;                 // 1.0
      F9 = F9 + F12;
      F9 = F9 * F9, R3 = DM(14, I1);
      F9 = F9 * F3;
      F9 = F9 * F7;
      F9 = F9 - F2;
      R12 = 0x3d000000;                 // 0.03125
      F9 = F9 * F12, R4 = DM(31, I1);
      R10 = DM(0x2e6058);
      I12 = 0x83d966;                        // return address - 1: wr_sm_ret_431. - 1
      JUMP 0x840f12;                         // -> wr_sm_sub_hg_read.
.GLOBAL wr_sm_ret_431.;
wr_sm_ret_431.:
      DM(31, I1) = R4;
      R0 = DM(35, I1);
      R12 = 0x20;
      R0 = R12 + R0, R1 = DM(9, I1);
      COMP(R0, R1);
      IF LT JUMP 0x83d976;                   // -> wr_sm_else_432.
      R0 = -0x1;
.GLOBAL wr_sm_else_432.;
wr_sm_else_432.:
      DM(35, I1) = R0;
.GLOBAL wr_sm_else_430.;
wr_sm_else_430.:
      R0 = DM(36, I1);
      R0 = PASS R0;
      IF LT JUMP 0x83d9ff;                   // -> wr_sm_else_433.
      R6 = DM(10, I1);
      F1 = FLOAT R0, R7 = DM(19, I1);
      F1 = F1 * F6;
      R12 = 0x3f000000;                 // 0.5
      F1 = F1 - F12;
      R12 = 0x40490fdb;                 // 3.1415927410125732
      F1 = F1 * F12;
      F3 = F1 * F1;
      R2 = 0x37d00d01;                  // 2.4801587642286904e-05
      F2 = F2 * F3;
      R12 = -0x4549f49f;                // -0.0013888889225199819
      F2 = F2 + F12;
      F2 = F2 * F3;
      R12 = 0x3d2aaaab;                 // 0.0416666679084301
      F2 = F2 + F12;
      F2 = F2 * F3;
      R12 = -0x41000000;                // -0.5
      F2 = F2 + F12;
      F2 = F2 * F3;
      R12 = 0x3f800000;                 // 1.0
      F2 = F2 + F12;
      F2 = F2 * F2, R3 = DM(15, I1);
      F2 = F2 * F3;
      F2 = F2 * F7;
      R0 = DM(36, I1);
      R12 = 0x20;
      R0 = R12 + R0;
      F1 = FLOAT R0;
      F1 = F1 * F6;
      R12 = 0x3f800000;                 // 1.0
      F1 = MIN(F1, F12);
      R12 = 0x3f000000;                 // 0.5
      F1 = F1 - F12;
      R12 = 0x40490fdb;                 // 3.1415927410125732
      F1 = F1 * F12;
      F3 = F1 * F1;
      R9 = 0x37d00d01;                  // 2.4801587642286904e-05
      F9 = F9 * F3;
      R12 = -0x4549f49f;                // -0.0013888889225199819
      F9 = F9 + F12;
      F9 = F9 * F3;
      R12 = 0x3d2aaaab;                 // 0.0416666679084301
      F9 = F9 + F12;
      F9 = F9 * F3;
      R12 = -0x41000000;                // -0.5
      F9 = F9 + F12;
      F9 = F9 * F3;
      R12 = 0x3f800000;                 // 1.0
      F9 = F9 + F12;
      F9 = F9 * F9, R3 = DM(14, I1);
      F9 = F9 * F3;
      F9 = F9 * F7;
      F9 = F9 - F2;
      R12 = 0x3d000000;                 // 0.03125
      F9 = F9 * F12;
      R4 = DM(32, I1);
      R10 = DM(0x2e6058);
      I12 = 0x83d9ed;                        // return address - 1: wr_sm_ret_434. - 1
      JUMP 0x840f12;                         // -> wr_sm_sub_hg_read.
.GLOBAL wr_sm_ret_434.;
wr_sm_ret_434.:
      DM(32, I1) = R4;
      R0 = DM(36, I1);
      R12 = 0x20;
      R0 = R12 + R0, R1 = DM(9, I1);
      COMP(R0, R1);
      IF LT JUMP 0x83d9fd;                   // -> wr_sm_else_435.
      R0 = -0x1;
.GLOBAL wr_sm_else_435.;
wr_sm_else_435.:
      DM(36, I1) = R0;
.GLOBAL wr_sm_else_433.;
wr_sm_else_433.:
      R0 = DM(37, I1);
      R0 = PASS R0;
      IF LT JUMP 0x83da86;                   // -> wr_sm_else_436.
      R6 = DM(10, I1);
      F1 = FLOAT R0, R7 = DM(19, I1);
      F1 = F1 * F6;
      R12 = 0x3f000000;                 // 0.5
      F1 = F1 - F12;
      R12 = 0x40490fdb;                 // 3.1415927410125732
      F1 = F1 * F12;
      F3 = F1 * F1;
      R2 = 0x37d00d01;                  // 2.4801587642286904e-05
      F2 = F2 * F3;
      R12 = -0x4549f49f;                // -0.0013888889225199819
      F2 = F2 + F12;
      F2 = F2 * F3;
      R12 = 0x3d2aaaab;                 // 0.0416666679084301
      F2 = F2 + F12;
      F2 = F2 * F3;
      R12 = -0x41000000;                // -0.5
      F2 = F2 + F12;
      F2 = F2 * F3;
      R12 = 0x3f800000;                 // 1.0
      F2 = F2 + F12;
      F2 = F2 * F2, R3 = DM(15, I1);
      F2 = F2 * F3;
      F2 = F2 * F7;
      R0 = DM(37, I1);
      R12 = 0x20;
      R0 = R12 + R0;
      F1 = FLOAT R0;
      F1 = F1 * F6;
      R12 = 0x3f800000;                 // 1.0
      F1 = MIN(F1, F12);
      R12 = 0x3f000000;                 // 0.5
      F1 = F1 - F12;
      R12 = 0x40490fdb;                 // 3.1415927410125732
      F1 = F1 * F12;
      F3 = F1 * F1;
      R9 = 0x37d00d01;                  // 2.4801587642286904e-05
      F9 = F9 * F3;
      R12 = -0x4549f49f;                // -0.0013888889225199819
      F9 = F9 + F12;
      F9 = F9 * F3;
      R12 = 0x3d2aaaab;                 // 0.0416666679084301
      F9 = F9 + F12;
      F9 = F9 * F3;
      R12 = -0x41000000;                // -0.5
      F9 = F9 + F12;
      F9 = F9 * F3;
      R12 = 0x3f800000;                 // 1.0
      F9 = F9 + F12;
      F9 = F9 * F9, R3 = DM(14, I1);
      F9 = F9 * F3;
      F9 = F9 * F7;
      F9 = F9 - F2;
      R12 = 0x3d000000;                 // 0.03125
      F9 = F9 * F12;
      R4 = DM(33, I1);
      R10 = DM(0x2e6058);
      I12 = 0x83da74;                        // return address - 1: wr_sm_ret_437. - 1
      JUMP 0x840f12;                         // -> wr_sm_sub_hg_read.
.GLOBAL wr_sm_ret_437.;
wr_sm_ret_437.:
      DM(33, I1) = R4;
      R0 = DM(37, I1);
      R12 = 0x20;
      R0 = R12 + R0, R1 = DM(9, I1);
      COMP(R0, R1);
      IF LT JUMP 0x83da84;                   // -> wr_sm_else_438.
      R0 = -0x1;
.GLOBAL wr_sm_else_438.;
wr_sm_else_438.:
      DM(37, I1) = R0;
.GLOBAL wr_sm_else_436.;
wr_sm_else_436.:
      R0 = DM(38, I1);
      R0 = PASS R0;
      IF LT JUMP 0x83db0d;                   // -> wr_sm_else_439.
      R6 = DM(10, I1);
      F1 = FLOAT R0, R7 = DM(19, I1);
      F1 = F1 * F6;
      R12 = 0x3f000000;                 // 0.5
      F1 = F1 - F12;
      R12 = 0x40490fdb;                 // 3.1415927410125732
      F1 = F1 * F12;
      F3 = F1 * F1;
      R2 = 0x37d00d01;                  // 2.4801587642286904e-05
      F2 = F2 * F3;
      R12 = -0x4549f49f;                // -0.0013888889225199819
      F2 = F2 + F12;
      F2 = F2 * F3;
      R12 = 0x3d2aaaab;                 // 0.0416666679084301
      F2 = F2 + F12;
      F2 = F2 * F3;
      R12 = -0x41000000;                // -0.5
      F2 = F2 + F12;
      F2 = F2 * F3;
      R12 = 0x3f800000;                 // 1.0
      F2 = F2 + F12;
      F2 = F2 * F2, R3 = DM(15, I1);
      F2 = F2 * F3;
      F2 = F2 * F7;
      R0 = DM(38, I1);
      R12 = 0x20;
      R0 = R12 + R0;
      F1 = FLOAT R0;
      F1 = F1 * F6;
      R12 = 0x3f800000;                 // 1.0
      F1 = MIN(F1, F12);
      R12 = 0x3f000000;                 // 0.5
      F1 = F1 - F12;
      R12 = 0x40490fdb;                 // 3.1415927410125732
      F1 = F1 * F12;
      F3 = F1 * F1;
      R9 = 0x37d00d01;                  // 2.4801587642286904e-05
      F9 = F9 * F3;
      R12 = -0x4549f49f;                // -0.0013888889225199819
      F9 = F9 + F12;
      F9 = F9 * F3;
      R12 = 0x3d2aaaab;                 // 0.0416666679084301
      F9 = F9 + F12;
      F9 = F9 * F3;
      R12 = -0x41000000;                // -0.5
      F9 = F9 + F12;
      F9 = F9 * F3;
      R12 = 0x3f800000;                 // 1.0
      F9 = F9 + F12;
      F9 = F9 * F9, R3 = DM(14, I1);
      F9 = F9 * F3;
      F9 = F9 * F7;
      F9 = F9 - F2;
      R12 = 0x3d000000;                 // 0.03125
      F9 = F9 * F12;
      R4 = DM(34, I1);
      R10 = DM(0x2e6058);
      I12 = 0x83dafb;                        // return address - 1: wr_sm_ret_440. - 1
      JUMP 0x840f12;                         // -> wr_sm_sub_hg_read.
.GLOBAL wr_sm_ret_440.;
wr_sm_ret_440.:
      DM(34, I1) = R4;
      R0 = DM(38, I1);
      R12 = 0x20;
      R0 = R12 + R0, R1 = DM(9, I1);
      COMP(R0, R1);
      IF LT JUMP 0x83db0b;                   // -> wr_sm_else_441.
      R0 = -0x1;
.GLOBAL wr_sm_else_441.;
wr_sm_else_441.:
      DM(38, I1) = R0;
.GLOBAL wr_sm_else_439.;
wr_sm_else_439.:
      JUMP 0x83db1e;                         // -> wr_sm_fi_442.
.GLOBAL wr_sm_else_400.;
wr_sm_else_400.:
      R0 = -0x1;
      DM(35, I1) = R0;
      DM(36, I1) = R0;
      DM(37, I1) = R0;
      DM(38, I1) = R0;
      R0 = 0x0;
      DM(16, I1) = R0;
.GLOBAL wr_sm_fi_442.;
wr_sm_fi_442.:
      R7 = 0x1;
      R0 = DM(0x2e605c);
      R1 = DM(0x2e6058);
      COMP(F0, F1);
      IF LT JUMP 0x83db2c;                   // -> wr_sm_else_443.
      R7 = 0x0;
.GLOBAL wr_sm_else_443.;
wr_sm_else_443.:
      R9 = DM(3, I1);
      R12 = DM(4, I2);                  // lo
      R9 = R12 + R9, R2 = DM(5, I1);
      COMP(R9, R2);
      IF GE JUMP 0x83db39;                   // -> wr_sm_else_444.
      R7 = 0x0;
.GLOBAL wr_sm_else_444.;
wr_sm_else_444.:
      R0 = DM(20, I1);
      DM(58, I1) = R0;
      R0 = DM(21, I1);
      DM(59, I1) = R0;
      R0 = DM(22, I1);
      DM(60, I1) = R0;
      R0 = 0x3f800000;                  // 1.0
      DM(20, I1) = R0;
      DM(21, I1) = R0;
      DM(22, I1) = R0;
      R7 = PASS R7;
      IF EQ JUMP 0x83dc3d;                   // -> wr_sm_else_445.
      R11 = DM(0, I1);
      I0 = R11;
      F0 = FLOAT R9, R3 = DM(2, I0);
      R12 = 0x3caaaaab;                 // 0.02083333395421505
      F0 = F0 * F12;
      R0 = TRUNC F0;
      R12 = -0x1;
      R3 = R12 + R3;
      R0 = MIN(R0, R3);
      R0 = LSHIFT R0 BY 2;
      R0 = R11 + R0;
      R12 = 0x20;
      R0 = R12 + R0;
      I0 = R0;
      R4 = DM(0, I0);
      R5 = DM(13, I1);
      R0 = LSHIFT R4 BY 0;
      R1 = LSHIFT R5 BY 0;
      R12 = 0x3ff;
      R0 = R0 AND R12;
      R1 = R1 AND R12;
      R0 = R0 - R1;
      R12 = 0x0;
      R0 = MIN(R0, R12);
      R12 = -0x280;
      R0 = MAX(R0, R12);
      F0 = FLOAT R0;
      R12 = 0x3bcc1969;                 // 0.006228615064173937
      F0 = F0 * F12;
      R12 = 0x41800000;                 // 16.0
      F0 = F0 + F12;
      R2 = TRUNC F0;
      F1 = FLOAT R2;
      F0 = F0 - F1;
      R6 = 0x3c1d953c;                  // 0.00961809977889061
      F6 = F6 * F0;
      R12 = 0x3d635844;                 // 0.055504098534584045
      F6 = F6 + F12;
      F6 = F6 * F0;
      R12 = 0x3e75fdf0;                 // 0.24022650718688965
      F6 = F6 + F12;
      F6 = F6 * F0;
      R12 = 0x3f317218;                 // 0.6931471824645996
      F6 = F6 + F12;
      F6 = F6 * F0;
      R12 = 0x3f800000;                 // 1.0
      F6 = F6 + F12;
      R12 = 0x6f;
      R2 = R12 + R2;
      R2 = LSHIFT R2 BY 23;
      F6 = F6 * F2;
      DM(20, I1) = R6;
      R0 = LSHIFT R4 BY -10;
      R1 = LSHIFT R5 BY -10;
      R12 = 0x3ff;
      R0 = R0 AND R12;
      R1 = R1 AND R12;
      R0 = R0 - R1;
      R12 = 0x0;
      R0 = MIN(R0, R12);
      R12 = -0x280;
      R0 = MAX(R0, R12);
      F0 = FLOAT R0;
      R12 = 0x3bcc1969;                 // 0.006228615064173937
      F0 = F0 * F12;
      R12 = 0x41800000;                 // 16.0
      F0 = F0 + F12;
      R2 = TRUNC F0;
      F1 = FLOAT R2;
      F0 = F0 - F1;
      R6 = 0x3c1d953c;                  // 0.00961809977889061
      F6 = F6 * F0;
      R12 = 0x3d635844;                 // 0.055504098534584045
      F6 = F6 + F12;
      F6 = F6 * F0;
      R12 = 0x3e75fdf0;                 // 0.24022650718688965
      F6 = F6 + F12;
      F6 = F6 * F0;
      R12 = 0x3f317218;                 // 0.6931471824645996
      F6 = F6 + F12;
      F6 = F6 * F0;
      R12 = 0x3f800000;                 // 1.0
      F6 = F6 + F12;
      R12 = 0x6f;
      R2 = R12 + R2;
      R2 = LSHIFT R2 BY 23;
      F6 = F6 * F2;
      DM(21, I1) = R6;
      R0 = LSHIFT R4 BY -20;
      R1 = LSHIFT R5 BY -20;
      R12 = 0x3ff;
      R0 = R0 AND R12;
      R1 = R1 AND R12;
      R0 = R0 - R1;
      R12 = 0x0;
      R0 = MIN(R0, R12);
      R12 = -0x280;
      R0 = MAX(R0, R12);
      F0 = FLOAT R0;
      R12 = 0x3bcc1969;                 // 0.006228615064173937
      F0 = F0 * F12;
      R12 = 0x41800000;                 // 16.0
      F0 = F0 + F12;
      R2 = TRUNC F0;
      F1 = FLOAT R2;
      F0 = F0 - F1;
      R6 = 0x3c1d953c;                  // 0.00961809977889061
      F6 = F6 * F0;
      R12 = 0x3d635844;                 // 0.055504098534584045
      F6 = F6 + F12;
      F6 = F6 * F0;
      R12 = 0x3e75fdf0;                 // 0.24022650718688965
      F6 = F6 + F12;
      F6 = F6 * F0;
      R12 = 0x3f317218;                 // 0.6931471824645996
      F6 = F6 + F12;
      F6 = F6 * F0;
      R12 = 0x3f800000;                 // 1.0
      F6 = F6 + F12;
      R12 = 0x6f;
      R2 = R12 + R2;
      R2 = LSHIFT R2 BY 23;
      F6 = F6 * F2;
      DM(22, I1) = R6;
.GLOBAL wr_sm_else_445.;
wr_sm_else_445.:
      R0 = DM(20, I1);
      R1 = DM(21, I1);
      F0 = F0 - F1, R2 = DM(22, I1);
      F2 = F2 - F1, DM(20, I1) = R0;
      DM(22, I1) = R2;
      R0 = DM(13, I2);                  // fmt
      R12 = 0x2;
      COMP(R0, R12);
      IF NE JUMP 0x83dd64;                   // -> wr_sm_else_446.
      R3 = DM(23, I1);
      R4 = DM(24, I1);
      R5 = DM(25, I1);
      R6 = DM(26, I1);
      I0 = 0x2e5760;
      I3 = 0x2e5860;
      I4 = 0x2e58e0;
      R7 = 0x39306536;                  // 0.00016822371981106699
      R8 = -0x4004bd10;                 // -1.9629802703857422
      R9 = 0x3f76b1f9;                  // 0.9636531472206116
      R10 = 0x3f4b0df9;                 // 0.7931819558143616
      R11 = -0x403a7af7;                // -1.543122410774231
      R13 = 0x3f212dd1;                 // 0.6296053528785706
      R12 = 0x20;
.GLOBAL wr_sm_loop_447.;
wr_sm_loop_447.:
      R1 = PASS R1, R0 = DM(I0, 2);
      F1 = F7 * F0;
      F2 = F1 + F3;
      F14 = F1 + F1;
      F15 = F8 * F2;
      F14 = F14 - F15;
      F3 = F14 + F4;
      F15 = F9 * F2;
      F4 = F1 - F15, DM(I3, M6) = F2;
      F1 = F10 * F0;
      F2 = F1 + F5;
      F14 = F1 + F1;
      F15 = F11 * F2;
      F14 = F6 - F14;
      F5 = F14 - F15;
      F15 = F13 * F2;
      F6 = F1 - F15;
      DM(I4, M6) = F2;
      R12 = R12 - 1;
      IF NE JUMP 0x83dc76;                   // -> wr_sm_loop_447.
      DM(23, I1) = R3;
      DM(24, I1) = R4;
      DM(25, I1) = R5;
      DM(26, I1) = R6;
      R5 = DM(59, I1);
      R8 = DM(21, I1);
      F8 = F8 - F5;
      R12 = 0x3d000000;                 // 0.03125
      F8 = F8 * F12;
      R6 = DM(58, I1);
      R9 = DM(20, I1);
      F9 = F9 - F6;
      F9 = F9 * F12;
      R7 = DM(60, I1);
      R10 = DM(22, I1);
      F10 = F10 - F7;
      F10 = F10 * F12;
      I0 = 0x2e5760;
      I3 = 0x2e5860;
      I4 = 0x2e58e0;
      R13 = 0x20;
.GLOBAL wr_sm_loop_448.;
wr_sm_loop_448.:
      F5 = F5 + F8;
      F6 = F6 + F9;
      F7 = F7 + F10, R0 = DM(0, I0);
      R1 = DM(I3, M6);
      R2 = DM(I4, M6);
      F0 = F0 * F5;
      F1 = F1 * F6;
      F2 = F2 * F7;
      F0 = F0 + F1;
      F0 = F0 + F2;
      R0 = PASS R0, DM(I0, 2) = R0;
      R13 = R13 - 1;
      IF NE JUMP 0x83dcc6;                   // -> wr_sm_loop_448.
      R3 = DM(27, I1);
      R4 = DM(28, I1);
      R5 = DM(29, I1);
      R6 = DM(30, I1);
      I0 = 0x2e5764;
      I3 = 0x2e5860;
      I4 = 0x2e58e0;
      R7 = 0x39306536;                  // 0.00016822371981106699
      R8 = -0x4004bd10;                 // -1.9629802703857422
      R9 = 0x3f76b1f9;                  // 0.9636531472206116
      R10 = 0x3f4b0df9;                 // 0.7931819558143616
      R11 = -0x403a7af7;                // -1.543122410774231
      R13 = 0x3f212dd1;                 // 0.6296053528785706
      R12 = 0x20;
.GLOBAL wr_sm_loop_449.;
wr_sm_loop_449.:
      R1 = PASS R1, R0 = DM(I0, 2);
      F1 = F7 * F0;
      F2 = F1 + F3;
      F14 = F1 + F1;
      F15 = F8 * F2;
      F14 = F14 - F15;
      F3 = F14 + F4;
      F15 = F9 * F2;
      F4 = F1 - F15, DM(I3, M6) = F2;
      F1 = F10 * F0;
      F2 = F1 + F5;
      F14 = F1 + F1;
      F15 = F11 * F2;
      F14 = F6 - F14;
      F5 = F14 - F15;
      F15 = F13 * F2;
      F6 = F1 - F15;
      DM(I4, M6) = F2;
      R12 = R12 - 1;
      IF NE JUMP 0x83dcfe;                   // -> wr_sm_loop_449.
      DM(27, I1) = R3;
      DM(28, I1) = R4;
      DM(29, I1) = R5;
      DM(30, I1) = R6;
      R5 = DM(59, I1);
      R8 = DM(21, I1);
      F8 = F8 - F5;
      R12 = 0x3d000000;                 // 0.03125
      F8 = F8 * F12;
      R6 = DM(58, I1);
      R9 = DM(20, I1);
      F9 = F9 - F6;
      F9 = F9 * F12;
      R7 = DM(60, I1);
      R10 = DM(22, I1);
      F10 = F10 - F7;
      F10 = F10 * F12;
      I0 = 0x2e5764;
      I3 = 0x2e5860;
      I4 = 0x2e58e0;
      R13 = 0x20;
.GLOBAL wr_sm_loop_450.;
wr_sm_loop_450.:
      F5 = F5 + F8;
      F6 = F6 + F9;
      F7 = F7 + F10, R0 = DM(0, I0);
      R1 = DM(I3, M6);
      R2 = DM(I4, M6);
      F0 = F0 * F5;
      F1 = F1 * F6;
      F2 = F2 * F7;
      F0 = F0 + F1;
      F0 = F0 + F2;
      R0 = PASS R0, DM(I0, 2) = R0;
      R13 = R13 - 1;
      IF NE JUMP 0x83dd4e;                   // -> wr_sm_loop_450.
      JUMP 0x83ddf7;                         // -> wr_sm_fi_451.
.GLOBAL wr_sm_else_446.;
wr_sm_else_446.:
      R3 = DM(23, I1);
      R4 = DM(24, I1);
      R5 = DM(25, I1);
      R6 = DM(26, I1);
      I0 = 0x2e5760;
      I3 = 0x2e5860;
      I4 = 0x2e58e0;
      R7 = 0x39306536;                  // 0.00016822371981106699
      R8 = -0x4004bd10;                 // -1.9629802703857422
      R9 = 0x3f76b1f9;                  // 0.9636531472206116
      R10 = 0x3f4b0df9;                 // 0.7931819558143616
      R11 = -0x403a7af7;                // -1.543122410774231
      R13 = 0x3f212dd1;                 // 0.6296053528785706
      R12 = 0x20;
.GLOBAL wr_sm_loop_452.;
wr_sm_loop_452.:
      R0 = DM(0, I0);
      R1 = DM(1, I0);
      F0 = F0 + F1;
      DM(0, I0) = R0;
      R1 = 0x0;
      DM(1, I0) = R1;
      R2 = PASS R2, R1 = DM(I0, 2);
      F1 = F7 * F0;
      F2 = F1 + F3;
      F14 = F1 + F1;
      F15 = F8 * F2;
      F14 = F14 - F15;
      F3 = F14 + F4;
      F15 = F9 * F2;
      F4 = F1 - F15, DM(I3, M6) = F2;
      F1 = F10 * F0;
      F2 = F1 + F5;
      F14 = F1 + F1;
      F15 = F11 * F2;
      F14 = F6 - F14;
      F5 = F14 - F15;
      F15 = F13 * F2;
      F6 = F1 - F15;
      DM(I4, M6) = F2;
      R12 = R12 - 1;
      IF NE JUMP 0x83dd89;                   // -> wr_sm_loop_452.
      DM(23, I1) = R3;
      DM(24, I1) = R4;
      DM(25, I1) = R5;
      DM(26, I1) = R6;
      R5 = DM(59, I1);
      R8 = DM(21, I1);
      F8 = F8 - F5;
      R12 = 0x3d000000;                 // 0.03125
      F8 = F8 * F12;
      R6 = DM(58, I1);
      R9 = DM(20, I1);
      F9 = F9 - F6;
      F9 = F9 * F12;
      R7 = DM(60, I1);
      R10 = DM(22, I1);
      F10 = F10 - F7;
      F10 = F10 * F12;
      I0 = 0x2e5760;
      I3 = 0x2e5860;
      I4 = 0x2e58e0;
      R13 = 0x20;
.GLOBAL wr_sm_loop_453.;
wr_sm_loop_453.:
      F5 = F5 + F8;
      F6 = F6 + F9;
      F7 = F7 + F10, R0 = DM(0, I0);
      R1 = DM(I3, M6);
      R2 = DM(I4, M6);
      F0 = F0 * F5;
      F1 = F1 * F6;
      F2 = F2 * F7;
      F0 = F0 + F1;
      F0 = F0 + F2;
      R0 = PASS R0, DM(I0, 2) = R0;
      R13 = R13 - 1;
      IF NE JUMP 0x83dde4;                   // -> wr_sm_loop_453.
.GLOBAL wr_sm_fi_451.;
wr_sm_fi_451.:
      R15 = 0x0;
      R0 = DM(56, I1);
      R1 = DM(57, I1);
      R12 = 0x3f800000;                 // 1.0
      COMP(F0, F12);
      IF GE JUMP 0x83de06;                   // -> wr_sm_else_454.
      R15 = 0x1;
.GLOBAL wr_sm_else_454.;
wr_sm_else_454.:
      COMP(F1, F12);
      IF GE JUMP 0x83de0c;                   // -> wr_sm_else_455.
      R15 = 0x1;
.GLOBAL wr_sm_else_455.;
wr_sm_else_455.:
      R15 = PASS R15;
      IF EQ JUMP 0x83de38;                   // -> wr_sm_else_456.
      R8 = DM(56, I1);
      R9 = DM(57, I1);
      F9 = F9 - F8;
      R12 = 0x3d000000;                 // 0.03125
      F9 = F9 * F12;
      R12 = 0x2e5760;
      I0 = R12;
      R13 = 0x6a0;
      R12 = R12 + R13;
      I3 = R12;
      R13 = 0x20;
.GLOBAL wr_sm_loop_457.;
wr_sm_loop_457.:
      F8 = F8 + F9, R0 = DM(0, I0);
      R1 = DM(I3, M6);
      F0 = F0 - F1;
      F0 = F0 * F8;
      F0 = F0 + F1;
      DM(I0, M6) = F0;
      R0 = DM(0, I0);
      R1 = DM(I3, M6);
      F0 = F0 - F1;
      F0 = F0 * F8;
      F0 = F0 + F1;
      DM(I0, M6) = F0;
      R13 = R13 - 1;
      IF NE JUMP 0x83de25;                   // -> wr_sm_loop_457.
.GLOBAL wr_sm_else_456.;
wr_sm_else_456.:
      JUMP 0x83de51;                         // -> wr_sm_fi_458.
.GLOBAL wr_sm_else_382.;
wr_sm_else_382.:
      R0 = 0x0;                         // 0.0
      DM(14, I1) = R0;
      DM(15, I1) = R0;
      DM(57, I1) = R0;
      R0 = -0x1;
      DM(35, I1) = R0;
      DM(36, I1) = R0;
      DM(37, I1) = R0;
      DM(38, I1) = R0;
      R0 = 0x0;
      DM(16, I1) = R0;
.GLOBAL wr_sm_fi_458.;
wr_sm_fi_458.:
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
      IF NE JUMP 0x83de9a;                   // -> wr_sm_else_459.
      S2 = R2;
      S6 = R6;
      R12 = 0x2e5760;
      I0 = R12;
      I3 = R12;
      BIT SET MODE1 0xA00000;
      NOP;
      LCNTR = R6, DO wr_sm_hwend_460. UNTIL LCE;
      R1 = PASS R1, R0 = DM(I0, 2);
      F0 = F0 * F2;
.GLOBAL wr_sm_hwend_460.;
wr_sm_hwend_460.:
      R0 = PASS R0, DM(I3, 2) = R0;
      BIT CLR MODE1 0xA00000;
      NOP;
      R12 = 0x83de96;                        // return address - 1: wr_sm_split_back_461. - 1
      DM(0x2df7e8) = R12;
      JUMP 0x83f542;                         // -> wr_sm_split.
.GLOBAL wr_sm_split_back_461.;
wr_sm_split_back_461.:
      JUMP 0x83decb;                         // -> wr_sm_fi_462.
.GLOBAL wr_sm_else_459.;
wr_sm_else_459.:
      R10 = I4;
      R9 = DM(0x2df79c);
      R9 = PASS R9;
      IF EQ JUMP 0x83dea6;                   // -> wr_sm_else_463.
      R10 = 0x2e5400;
.GLOBAL wr_sm_else_463.;
wr_sm_else_463.:
      DM(0x2df744) = R10;
      I3 = R10;
      I0 = 0x2e5760;
      LCNTR = R6, DO wr_sm_hwend_464. UNTIL LCE;
      R0 = DM(I0, M6);
      R1 = DM(I0, M6);
      F0 = F0 + F1;
      F0 = F0 * F2;
.GLOBAL wr_sm_hwend_464.;
wr_sm_hwend_464.:
      DM(I3, M6) = F0;
      M4 = 0x1;
      R12 = 0x83deca;                        // return address - 1: wr_sm_tail_back_465. - 1
      DM(0x2df7e8) = R12;
      JUMP 0x83f9f9;                         // -> wr_sm_tail.
.GLOBAL wr_sm_tail_back_465.;
wr_sm_tail_back_465.:
.GLOBAL wr_sm_fi_462.;
wr_sm_fi_462.:
      R0 = DM(0x2e6078);
      R12 = 0x2;
      COMP(R0, R12);
      IF LT JUMP 0x83f0cb;                   // -> wr_sm_else_466.
      I5 = -0x70000000;
      R13 = DM(8, I2);                  // base
      I0 = R13;
      R14 = DM(0, I0);
      R0 = DM(9, I2);                   // frames
      R1 = LSHIFT R0 BY -2;
      R1 = LSHIFT R1 BY 2;
      R13 = R13 + R1;
      I0 = R13;
      R1 = DM(0, I0);
      R14 = R14 XOR R1, R13 = DM(8, I2);
      R1 = LSHIFT R0 BY -1;
      R1 = LSHIFT R1 BY 2;
      R12 = 0x4;
      R1 = R1 - R12;
      R13 = R13 + R1;
      I0 = R13;
      R1 = DM(0, I0);
      R1 = LSHIFT R1 BY 1;
      R14 = R14 XOR R1;
      DM(962, I5) = R14;
      R15 = 0x0;
      I1 = -0x6ffff0e4;
      R11 = 0x10;
.GLOBAL wr_sm_loop_467.;
wr_sm_loop_467.:
      R0 = DM(6, I1);
      R0 = PASS R0;
      IF EQ JUMP 0x83df2e;                   // -> wr_sm_else_468.
      R8 = 0x0;
      R9 = DM(8, I2);                   // base
      R10 = DM(0, I1);
      R9 = R9 XOR R10;
      R8 = R8 OR R9, R9 = DM(9, I2);
      R10 = DM(1, I1);
      R9 = R9 XOR R10;
      R8 = R8 OR R9, R9 = DM(13, I2);
      R10 = DM(2, I1);
      R9 = R9 XOR R10;
      R8 = R8 OR R9, R10 = DM(3, I1);
      R9 = R14 XOR R10;
      R8 = R8 OR R9;
      R8 = PASS R8;
      IF NE JUMP 0x83df2e;                   // -> wr_sm_else_469.
      R15 = I1;
.GLOBAL wr_sm_else_469.;
wr_sm_else_469.:
.GLOBAL wr_sm_else_468.;
wr_sm_else_468.:
      R12 = I1;
      R10 = 0x20;
      R12 = R12 + R10;
      I1 = R12;
      R11 = R11 - 1;
      IF NE JUMP 0x83df09;                   // -> wr_sm_loop_467.
      DM(961, I5) = R15;
      R10 = DM(961, I5);
      R10 = PASS R10;
      IF EQ JUMP 0x83df50;                   // -> wr_sm_else_470.
      R8 = DM(959, I5);
      R12 = 0x1;
      R8 = R8 + R12;
      DM(959, I5) = R8;
      I0 = R10;
      DM(6, I0) = R8;
.GLOBAL wr_sm_else_470.;
wr_sm_else_470.:
      R0 = DM(0x200a17e0);
      R0 = PASS R0;
      IF NE JUMP 0x83f04b;                   // -> wr_sm_else_471.
      R0 = 0x1;
      DM(0x200a17e0) = R0;
      R0 = DM(0, I5);
      R10 = DM(961, I5);
      R0 = PASS R0;
      IF NE JUMP 0x83e1de;                   // -> wr_sm_else_472.
      R10 = PASS R10;
      IF NE JUMP 0x83e1db;                   // -> wr_sm_else_473.
      R8 = DM(9, I2);                   // frames
      F0 = FLOAT R8;
      R12 = 0x3caaaaab;                 // 0.02083333395421505
      F0 = F0 * F12;
      R9 = TRUNC F0;
      R12 = 0x30;
      R1 = R9 * R12 (SSI);
      R13 = 0x1;
      COMP(R1, R8);
      IF GT R9 = R9 - R13;
      R1 = R9 * R12 (SSI);
      R1 = R12 + R1;
      R12 = 0x1;
      COMP(R1, R8);
      IF LE R9 = R12 + R9;
      R10 = LSHIFT R9 BY 3;
      R8 = DM(9, I2);                   // frames
      F0 = FLOAT R8;
      R12 = 0x39da740e;                 // 0.00041666667675599456
      F0 = F0 * F12;
      R9 = TRUNC F0;
      R12 = 0x960;
      R1 = R9 * R12 (SSI);
      R13 = 0x1;
      COMP(R1, R8);
      IF GT R9 = R9 - R13;
      R1 = R9 * R12 (SSI);
      R1 = R12 + R1;
      R12 = 0x1;
      COMP(R1, R8);
      IF LE R9 = R12 + R9;
      R12 = 0x2;
      R9 = R9 + R12;
      R12 = 0x14;
      R9 = R9 * R12 (SSI);
      R10 = R10 + R9;
      R12 = 0x28;
      R10 = R10 + R12, R8 = DM(9, I2);
      R8 = LSHIFT R8 BY -6;
      R8 = LSHIFT R8 BY 2;
      R10 = R10 + R8;
      DM(964, I5) = R10;
      R0 = 0x0;
      DM(965, I5) = R0;
      DM(966, I5) = R0;
      R14 = 0x0;
      I1 = -0x6ffff0e4;
      R11 = 0x10;
.GLOBAL wr_sm_loop_474.;
wr_sm_loop_474.:
      R0 = DM(6, I1);
      R0 = PASS R0;
      IF NE JUMP 0x83dfd6;                   // -> wr_sm_else_475.
      R14 = I1;
.GLOBAL wr_sm_else_475.;
wr_sm_else_475.:
      R12 = I1;
      R10 = 0x20;
      R12 = R12 + R10;
      I1 = R12;
      R11 = R11 - 1;
      IF NE JUMP 0x83dfce;                   // -> wr_sm_loop_474.
      DM(966, I5) = R14;
      R8 = -0x6f000000;
      R0 = DM(965, I5);
      R0 = PASS R0;
      IF NE JUMP 0x83e02d;                   // -> wr_sm_else_476.
      R9 = DM(964, I5);
      R9 = R8 + R9;
      R12 = -0x6ef00004;
      R13 = 0x4;
      R12 = R12 + R13;
      COMP(R9, R12);
      IF GT JUMP 0x83e02d;                   // -> wr_sm_else_477.
      R13 = 0x0;
      I1 = -0x6ffff0e4;
      R11 = 0x10;
.GLOBAL wr_sm_loop_478.;
wr_sm_loop_478.:
      R0 = DM(6, I1);
      R0 = PASS R0;
      IF EQ JUMP 0x83e01b;                   // -> wr_sm_else_479.
      R1 = DM(4, I1);
      R12 = PASS R1, R2 = DM(5, I1);
      R2 = R12 + R2;
      COMP(R8, R2);
      IF GE JUMP 0x83e01b;                   // -> wr_sm_else_480.
      COMP(R1, R9);
      IF GE JUMP 0x83e01b;                   // -> wr_sm_else_481.
      R13 = 0x1;
.GLOBAL wr_sm_else_481.;
wr_sm_else_481.:
.GLOBAL wr_sm_else_480.;
wr_sm_else_480.:
.GLOBAL wr_sm_else_479.;
wr_sm_else_479.:
      R12 = I1;
      R10 = 0x20;
      R12 = R12 + R10;
      I1 = R12;
      R11 = R11 - 1;
      IF NE JUMP 0x83e004;                   // -> wr_sm_loop_478.
      R13 = PASS R13;
      IF NE JUMP 0x83e02d;                   // -> wr_sm_else_482.
      DM(965, I5) = R8;
.GLOBAL wr_sm_else_482.;
wr_sm_else_482.:
.GLOBAL wr_sm_else_477.;
wr_sm_else_477.:
.GLOBAL wr_sm_else_476.;
wr_sm_else_476.:
      R0 = 0x0;
      DM(960, I5) = R0;
      R0 = 0x10;
      DM(13, I5) = R0;
.GLOBAL wr_sm_loop_483.;
wr_sm_loop_483.:
      R8 = DM(960, I5);
      R12 = 0x20;
      R8 = R8 * R12 (SSI);
      R12 = -0x6ffff0e4;
      R12 = R12 + R8;
      I0 = R12;
      R0 = DM(6, I0);
      R0 = PASS R0;
      IF EQ JUMP 0x83e094;                   // -> wr_sm_else_484.
      R8 = DM(4, I0);
      R9 = DM(5, I0);
      R8 = R8 + R9;
      R0 = DM(965, I5);
      R0 = PASS R0;
      IF NE JUMP 0x83e094;                   // -> wr_sm_else_485.
      R9 = DM(964, I5);
      R9 = R8 + R9;
      R12 = -0x6ef00004;
      R13 = 0x4;
      R12 = R12 + R13;
      COMP(R9, R12);
      IF GT JUMP 0x83e094;                   // -> wr_sm_else_486.
      R13 = 0x0;
      I1 = -0x6ffff0e4;
      R11 = 0x10;
.GLOBAL wr_sm_loop_487.;
wr_sm_loop_487.:
      R0 = DM(6, I1);
      R0 = PASS R0;
      IF EQ JUMP 0x83e082;                   // -> wr_sm_else_488.
      R1 = DM(4, I1);
      R12 = PASS R1, R2 = DM(5, I1);
      R2 = R12 + R2;
      COMP(R8, R2);
      IF GE JUMP 0x83e082;                   // -> wr_sm_else_489.
      COMP(R1, R9);
      IF GE JUMP 0x83e082;                   // -> wr_sm_else_490.
      R13 = 0x1;
.GLOBAL wr_sm_else_490.;
wr_sm_else_490.:
.GLOBAL wr_sm_else_489.;
wr_sm_else_489.:
.GLOBAL wr_sm_else_488.;
wr_sm_else_488.:
      R12 = I1;
      R10 = 0x20;
      R12 = R12 + R10;
      I1 = R12;
      R11 = R11 - 1;
      IF NE JUMP 0x83e06b;                   // -> wr_sm_loop_487.
      R13 = PASS R13;
      IF NE JUMP 0x83e094;                   // -> wr_sm_else_491.
      DM(965, I5) = R8;
.GLOBAL wr_sm_else_491.;
wr_sm_else_491.:
.GLOBAL wr_sm_else_486.;
wr_sm_else_486.:
.GLOBAL wr_sm_else_485.;
wr_sm_else_485.:
.GLOBAL wr_sm_else_484.;
wr_sm_else_484.:
      R8 = DM(960, I5);
      R12 = 0x1;
      R8 = R8 + R12;
      DM(960, I5) = R8;
      R0 = DM(13, I5);
      R0 = R0 - 1;
      DM(13, I5) = R0;
      IF NE JUMP 0x83e036;                   // -> wr_sm_loop_483.
      R9 = DM(964, I5);
      R12 = 0x100000;
      COMP(R9, R12);
      IF GT JUMP 0x83e1db;                   // -> wr_sm_else_492.
      R0 = DM(965, I5);
      R1 = DM(966, I5);
      R0 = PASS R0;
      IF EQ JUMP 0x83e1ad;                   // -> wr_sm_else_493.
      R1 = PASS R1;
      IF EQ JUMP 0x83e17c;                   // -> wr_sm_else_494.
      R10 = DM(966, I5);
      I1 = R10;
      R0 = DM(8, I2);                   // base
      DM(0, I1) = R0;
      DM(1, I5) = R0;
      R0 = DM(9, I2);                   // frames
      DM(1, I1) = R0;
      DM(2, I5) = R0;
      R0 = DM(13, I2);                  // fmt
      DM(2, I1) = R0;
      DM(3, I5) = R0;
      R0 = DM(962, I5);
      DM(3, I1) = R0;
      R0 = DM(965, I5);
      DM(4, I1) = R0;
      DM(4, I5) = R0;
      R0 = DM(964, I5);
      DM(5, I1) = R0;
      R0 = 0x0;
      DM(7, I1) = R0;
      R8 = DM(959, I5);
      R8 = R8 + 1;
      DM(959, I5) = R8;
      I0 = R10;
      DM(6, I0) = R8;
      DM(963, I5) = R10;
      I0 = -0x6fffffec;
      R12 = 0x3ba;
.GLOBAL wr_sm_loop_495.;
wr_sm_loop_495.:
      DM(I0, M6) = F0;
      R12 = R12 - 1;
      IF NE JUMP 0x83e0fc;                   // -> wr_sm_loop_495.
      R8 = DM(2, I5);
      F0 = FLOAT R8;
      R12 = 0x3caaaaab;                 // 0.02083333395421505
      F0 = F0 * F12;
      R9 = TRUNC F0;
      R12 = 0x30;
      R1 = R9 * R12 (SSI);
      R13 = 0x1;
      COMP(R1, R8);
      IF GT R9 = R9 - R13;
      R1 = R9 * R12 (SSI);
      R1 = R12 + R1;
      R12 = 0x1;
      COMP(R1, R8);
      IF LE R9 = R12 + R9;
      DM(7, I5) = R9;
      R0 = -0x960;
      DM(12, I5) = R0;
      R12 = DM(4, I5);
      I3 = R12;
      R0 = 0x0;
      DM(0, I3) = R0;
      DM(1, I3) = R0;
      DM(2, I3) = R0;
      DM(3, I3) = R0;
      DM(4, I3) = R0;
      DM(5, I3) = R0;
      DM(6, I3) = R0;
      DM(7, I3) = R0;
      DM(0, I3) = R8;
      DM(2, I3) = R9;
      R8 = DM(2, I5);
      F0 = FLOAT R8;
      R12 = 0x39da740e;                 // 0.00041666667675599456
      F0 = F0 * F12;
      R9 = TRUNC F0;
      R12 = 0x960;
      R1 = R9 * R12 (SSI);
      R13 = 0x1;
      COMP(R1, R8);
      IF GT R9 = R9 - R13;
      R1 = R9 * R12 (SSI);
      R1 = R12 + R1;
      R12 = 0x1;
      COMP(R1, R8);
      IF LE R9 = R12 + R9;
      R12 = 0x2;
      R9 = R9 + R12;
      R12 = 0x14;
      R9 = R9 * R12 (SSI);
      R10 = DM(7, I5);
      R10 = LSHIFT R10 BY 3;
      R10 = R10 + R9;
      R12 = 0x20;
      R10 = R10 + R12;
      R8 = DM(4, I5);
      R10 = R10 + R8;
      DM(4, I3) = R10;
      DM(81, I5) = R10;
      R0 = 0x1;
      DM(0, I5) = R0;
      JUMP 0x83e1aa;                         // -> wr_sm_fi_496.
.GLOBAL wr_sm_else_494.;
wr_sm_else_494.:
      R14 = 0x0;
      R13 = 0x7fffffff;
      I1 = -0x6ffff0e4;
      R11 = 0x10;
.GLOBAL wr_sm_loop_497.;
wr_sm_loop_497.:
      R0 = DM(6, I1);
      R0 = PASS R0;
      IF EQ JUMP 0x83e193;                   // -> wr_sm_else_498.
      COMP(R0, R13);
      IF GE JUMP 0x83e193;                   // -> wr_sm_else_499.
      R13 = PASS R0;
      R14 = I1;
.GLOBAL wr_sm_else_499.;
wr_sm_else_499.:
.GLOBAL wr_sm_else_498.;
wr_sm_else_498.:
      R12 = I1;
      R10 = 0x20;
      R12 = R12 + R10;
      I1 = R12;
      R11 = R11 - 1;
      IF NE JUMP 0x83e186;                   // -> wr_sm_loop_497.
      R14 = PASS R14;
      IF EQ JUMP 0x83e1aa;                   // -> wr_sm_else_500.
      I1 = R14;
      R0 = 0x0;
      DM(6, I1) = R0;
      DM(7, I1) = R0;
.GLOBAL wr_sm_else_500.;
wr_sm_else_500.:
.GLOBAL wr_sm_fi_496.;
wr_sm_fi_496.:
      JUMP 0x83e1db;                         // -> wr_sm_fi_501.
.GLOBAL wr_sm_else_493.;
wr_sm_else_493.:
      R14 = 0x0;
      R13 = 0x7fffffff;
      I1 = -0x6ffff0e4;
      R11 = 0x10;
.GLOBAL wr_sm_loop_502.;
wr_sm_loop_502.:
      R0 = DM(6, I1);
      R0 = PASS R0;
      IF EQ JUMP 0x83e1c4;                   // -> wr_sm_else_503.
      COMP(R0, R13);
      IF GE JUMP 0x83e1c4;                   // -> wr_sm_else_504.
      R13 = PASS R0;
      R14 = I1;
.GLOBAL wr_sm_else_504.;
wr_sm_else_504.:
.GLOBAL wr_sm_else_503.;
wr_sm_else_503.:
      R12 = I1;
      R10 = 0x20;
      R12 = R12 + R10;
      I1 = R12;
      R11 = R11 - 1;
      IF NE JUMP 0x83e1b7;                   // -> wr_sm_loop_502.
      R14 = PASS R14;
      IF EQ JUMP 0x83e1db;                   // -> wr_sm_else_505.
      I1 = R14;
      R0 = 0x0;
      DM(6, I1) = R0;
      DM(7, I1) = R0;
.GLOBAL wr_sm_else_505.;
wr_sm_else_505.:
.GLOBAL wr_sm_fi_501.;
wr_sm_fi_501.:
.GLOBAL wr_sm_else_492.;
wr_sm_else_492.:
.GLOBAL wr_sm_else_473.;
wr_sm_else_473.:
      JUMP 0x83f04b;                         // -> wr_sm_fi_506.
.GLOBAL wr_sm_else_472.;
wr_sm_else_472.:
      R0 = DM(0, I5);
      R12 = 0x1;
      COMP(R0, R12);
      IF NE JUMP 0x83e87b;                   // -> wr_sm_else_507.
      R8 = DM(2, I5);
      R9 = DM(5, I5);
      R15 = R8 - R9;
      R12 = 0x60;
      R15 = MIN(R15, R12);
      R15 = PASS R15;
      IF LE JUMP 0x83e795;                   // -> wr_sm_else_508.
      I3 = 0x2e5400;
      R0 = 0x0;                         // 0.0
      R13 = 0x60;
.GLOBAL wr_sm_loop_509.;
wr_sm_loop_509.:
      DM(I3, M6) = F0;
      R13 = R13 - 1;
      IF NE JUMP 0x83e1fb;                   // -> wr_sm_loop_509.
      I3 = 0x2e5400;
      R8 = DM(1, I5);
      R9 = DM(5, I5);
      R1 = DM(3, I5);
      R11 = -0x10000;
      R12 = 0x2;
      COMP(R1, R12);
      IF NE JUMP 0x83e22e;                   // -> wr_sm_else_510.
      R9 = LSHIFT R9 BY 2;
      R8 = R8 + R9;
      I0 = R8;
      R14 = -0x20;
      R12 = PASS R15;
.GLOBAL wr_sm_loop_511.;
wr_sm_loop_511.:
      R0 = DM(I0, M6);
      R2 = LSHIFT R0 BY 16;
      R3 = R0 AND R11;
      F2 = FLOAT R2 BY R14;
      F3 = FLOAT R3 BY R14;
      F2 = F2 + F3;
      DM(I3, M6) = F2;
      R12 = R12 - 1;
      IF NE JUMP 0x83e21b;                   // -> wr_sm_loop_511.
      JUMP 0x83e261;                         // -> wr_sm_fi_512.
.GLOBAL wr_sm_else_510.;
wr_sm_else_510.:
      R12 = 0x1;
      COMP(R1, R12);
      IF NE JUMP 0x83e254;                   // -> wr_sm_else_513.
      R9 = LSHIFT R9 BY 1;
      R8 = R8 + R9;
      I0 = R8;
      R14 = -0x1f;
      R13 = PASS R15;
      R13 = R13 + 1;
      R12 = LSHIFT R13 BY -1;
.GLOBAL wr_sm_loop_514.;
wr_sm_loop_514.:
      R0 = DM(I0, M6);
      R2 = LSHIFT R0 BY 16;
      R3 = R0 AND R11;
      F2 = FLOAT R2 BY R14;
      F3 = FLOAT R3 BY R14, DM(I3, M6) = F2;
      DM(I3, M6) = F3;
      R12 = R12 - 1;
      IF NE JUMP 0x83e241;                   // -> wr_sm_loop_514.
      JUMP 0x83e261;                         // -> wr_sm_fi_515.
.GLOBAL wr_sm_else_513.;
wr_sm_else_513.:
      R9 = LSHIFT R9 BY 2;
      R8 = R8 + R9;
      I0 = R8;
      R12 = PASS R15;
.GLOBAL wr_sm_loop_516.;
wr_sm_loop_516.:
      R2 = DM(I0, M6);
      DM(I3, M6) = F2;
      R12 = R12 - 1;
      IF NE JUMP 0x83e25b;                   // -> wr_sm_loop_516.
.GLOBAL wr_sm_fi_515.;
wr_sm_fi_515.:
.GLOBAL wr_sm_fi_512.;
wr_sm_fi_512.:
      R12 = 0x60;
      R13 = R12 - R15;
      R13 = PASS R13;
      IF LE JUMP 0x83e27a;                   // -> wr_sm_else_517.
      R12 = 0x2e5400;
      R14 = LSHIFT R15 BY 2;
      R12 = R12 + R14;
      I3 = R12;
      R0 = 0x0;                         // 0.0
      R12 = PASS R13;
.GLOBAL wr_sm_loop_518.;
wr_sm_loop_518.:
      DM(I3, M6) = F0;
      R12 = R12 - 1;
      IF NE JUMP 0x83e275;                   // -> wr_sm_loop_518.
.GLOBAL wr_sm_else_517.;
wr_sm_else_517.:
      I3 = 0x2e5400;
      R0 = DM(5, I5);
      R0 = PASS R0;
      IF NE JUMP 0x83e2a8;                   // -> wr_sm_else_519.
      R4 = DM(I3, M6);
      F5 = PASS F4, R6 = DM(I3, M6);
      F7 = F6 - F4;
      R12 = 0x3f000000;                 // 0.5
      F7 = F7 * F12;
      R12 = 0x40a00000;                 // 5.0
      F8 = F4 * F12;
      F8 = F8 + F6;
      R12 = 0x3e2aaaab;                 // 0.1666666716337204
      F8 = F8 * F12;
      R9 = 0x2;
      R10 = -0x1;
      R11 = 0x1;
      R0 = 0x1;
      DM(79, I5) = R0;
      R12 = 0x2;
      R15 = R15 - R12;
      JUMP 0x83e2c0;                         // -> wr_sm_fi_520.
.GLOBAL wr_sm_else_519.;
wr_sm_else_519.:
      R4 = DM(70, I5);
      R5 = DM(71, I5);
      R6 = DM(72, I5);
      R7 = DM(73, I5);
      R8 = DM(74, I5);
      R9 = DM(75, I5);
      R10 = DM(76, I5);
      R11 = DM(77, I5);
.GLOBAL wr_sm_fi_520.;
wr_sm_fi_520.:
      R13 = PASS R15;
      R13 = PASS R13;
      IF LE JUMP 0x83e316;                   // -> wr_sm_else_521.
.GLOBAL wr_sm_loop_522.;
wr_sm_loop_522.:
      R0 = DM(I3, M6);
      F1 = F0 - F5;
      R12 = 0x3f000000;                 // 0.5
      F1 = F1 * F12;
      R10 = PASS R10;
      IF GE JUMP 0x83e2ef;                   // -> wr_sm_else_523.
      R12 = 0x2;
      R3 = R9 - R12;
      COMP(R3, R11);
      IF LT JUMP 0x83e2ef;                   // -> wr_sm_else_524.
      F2 = F4 + F6;
      R12 = 0x40800000;                 // 4.0
      F14 = F5 * F12;
      F2 = F2 + F14;
      R12 = 0x3e2aaaab;                 // 0.1666666716337204
      F2 = F2 * F12;
      F2 = F2 - F8;
      F2 = ABS F2;
      R12 = 0x3a83126f;                 // 0.0010000000474974513
      COMP(F2, F12);
      IF LE JUMP 0x83e2ef;                   // -> wr_sm_else_525.
      R10 = PASS R3;
.GLOBAL wr_sm_else_525.;
wr_sm_else_525.:
.GLOBAL wr_sm_else_524.;
wr_sm_else_524.:
.GLOBAL wr_sm_else_523.;
wr_sm_else_523.:
      R3 = R7 XOR R1;
      R3 = PASS R3;
      IF GE JUMP 0x83e307;                   // -> wr_sm_else_526.
      DM(0x2e5a00) = R0;
      DM(0x2e5a04) = R1;
      I12 = 0x83e300;                        // return address - 1: wr_sm_ret_527. - 1
      JUMP 0x840fba;                         // -> wr_sm_sub_hk_cand.
.GLOBAL wr_sm_ret_527.;
wr_sm_ret_527.:
      R0 = DM(0x2e5a00);
      R1 = DM(0x2e5a04);
.GLOBAL wr_sm_else_526.;
wr_sm_else_526.:
      F4 = PASS F5;
      F5 = PASS F6;
      F6 = PASS F0;
      F7 = PASS F1;
      R12 = 0x1;
      R9 = R9 + R12;
      R13 = R13 - 1;
      IF NE JUMP 0x83e2c5;                   // -> wr_sm_loop_522.
.GLOBAL wr_sm_else_521.;
wr_sm_else_521.:
      DM(70, I5) = R4;
      DM(71, I5) = R5;
      DM(72, I5) = R6;
      DM(73, I5) = R7;
      DM(74, I5) = R8;
      DM(75, I5) = R9;
      DM(76, I5) = R10;
      DM(77, I5) = R11;
      R4 = 0x3ca79a06;                  // 0.020459186285734177
      R5 = 0x3d279a06;                  // 0.04091837257146835
      R6 = 0x3ca79a06;                  // 0.020459186285734177
      R7 = 0x3fbae87c;                  // 1.4602198600769043
      R8 = -0x40f53bc6;                 // -0.542056679725647
      R2 = DM(15, I5);
      R3 = DM(16, I5);
      I0 = 0x2e5400;
      I3 = 0x2e5580;
      R12 = 0x60;
.GLOBAL wr_sm_loop_528.;
wr_sm_loop_528.:
      R0 = DM(I0, M6);
      F1 = F4 * F0;
      F1 = F1 + F2;
      F9 = F5 * F0;
      F10 = F7 * F1;
      F2 = F9 + F10;
      F2 = F2 + F3;
      F9 = F6 * F0;
      F10 = F8 * F1;
      F3 = F9 + F10, DM(I3, M6) = F1;
      R12 = R12 - 1;
      IF NE JUMP 0x83e349;                   // -> wr_sm_loop_528.
      DM(15, I5) = R2;
      DM(16, I5) = R3;
      R4 = 0x3cc1905d;                  // 0.02362840808928013
      R5 = 0x3d41905d;                  // 0.04725681617856026
      R6 = 0x3cc1905d;                  // 0.02362840808928013
      R7 = 0x3fd7dc70;                  // 1.6864147186279297
      R8 = -0x40b81515;                 // -0.7809283137321472
      R2 = DM(17, I5);
      R3 = DM(18, I5);
      R12 = 0x2e5580;
      I0 = R12;
      I3 = R12;
      R12 = 0x60;
.GLOBAL wr_sm_loop_529.;
wr_sm_loop_529.:
      R0 = DM(I0, M6);
      F1 = F4 * F0;
      F1 = F1 + F2;
      F9 = F5 * F0;
      F10 = F7 * F1;
      F2 = F9 + F10;
      F2 = F2 + F3;
      F9 = F6 * F0;
      F10 = F8 * F1;
      F3 = F9 + F10, DM(I3, M6) = F1;
      R12 = R12 - 1;
      IF NE JUMP 0x83e37f;                   // -> wr_sm_loop_529.
      DM(17, I5) = R2;
      DM(18, I5) = R3;
      R4 = 0x3f12eb51;                  // 0.5739031434059143
      R5 = -0x406d14af;                 // -1.1478062868118286
      R6 = 0x3f12eb51;                  // 0.5739031434059143
      R7 = 0x3f81fd65;                  // 1.0155454874038696
      R8 = -0x41709b0e;                 // -0.2800670266151428
      R2 = DM(19, I5);
      R3 = DM(20, I5);
      I0 = 0x2e5400;
      I3 = 0x2e5700;
      R12 = 0x60;
.GLOBAL wr_sm_loop_530.;
wr_sm_loop_530.:
      R0 = DM(I0, M6);
      F1 = F4 * F0;
      F1 = F1 + F2;
      F9 = F5 * F0;
      F10 = F7 * F1;
      F2 = F9 + F10;
      F2 = F2 + F3;
      F9 = F6 * F0;
      F10 = F8 * F1;
      F3 = F9 + F10, DM(I3, M6) = F1;
      R12 = R12 - 1;
      IF NE JUMP 0x83e3b4;                   // -> wr_sm_loop_530.
      DM(19, I5) = R2;
      DM(20, I5) = R3;
      R4 = 0x3f3a2d45;                  // 0.727253258228302
      R5 = -0x4045d2bb;                 // -1.454506516456604
      R6 = 0x3f3a2d45;                  // 0.727253258228302
      R7 = 0x3fa4b94d;                  // 1.2869049310684204
      R8 = -0x40e0bd86;                 // -0.6221081018447876
      R2 = DM(21, I5);
      R3 = DM(22, I5);
      R12 = 0x2e5700;
      I0 = R12;
      I3 = R12;
      R12 = 0x60;
.GLOBAL wr_sm_loop_531.;
wr_sm_loop_531.:
      R0 = DM(I0, M6);
      F1 = F4 * F0;
      F1 = F1 + F2;
      F9 = F5 * F0;
      F10 = F7 * F1;
      F2 = F9 + F10;
      F2 = F2 + F3;
      F9 = F6 * F0;
      F10 = F8 * F1;
      F3 = F9 + F10, DM(I3, M6) = F1;
      R12 = R12 - 1;
      IF NE JUMP 0x83e3ea;                   // -> wr_sm_loop_531.
      DM(21, I5) = R2;
      DM(22, I5) = R3;
      I0 = 0x2e5580;
      I3 = 0x2e5880;
      R12 = 0x18;
.GLOBAL wr_sm_loop_532.;
wr_sm_loop_532.:
      R1 = PASS R1, R0 = DM(I0, 4);
      DM(I3, M6) = F0;
      R12 = R12 - 1;
      IF NE JUMP 0x83e40c;                   // -> wr_sm_loop_532.
      R4 = 0x3abc5f0d;                  // 0.0014371589059010148
      R5 = 0x3b3c5f0d;                  // 0.0028743178118020296
      R6 = 0x3abc5f0d;                  // 0.0014371589059010148
      R7 = 0x3fedf63e;                  // 1.8590772151947021
      R8 = -0x40a29ac7;                 // -0.8648257851600647
      R2 = DM(23, I5);
      R3 = DM(24, I5);
      I0 = 0x2e5880;
      I3 = 0x2e58e0;
      R12 = 0x18;
.GLOBAL wr_sm_loop_533.;
wr_sm_loop_533.:
      R0 = DM(I0, M6);
      F1 = F4 * F0;
      F1 = F1 + F2;
      F9 = F5 * F0;
      F10 = F7 * F1;
      F2 = F9 + F10;
      F2 = F2 + F3;
      F9 = F6 * F0;
      F10 = F8 * F1;
      F3 = F9 + F10, DM(I3, M6) = F1;
      R12 = R12 - 1;
      IF NE JUMP 0x83e42f;                   // -> wr_sm_loop_533.
      DM(23, I5) = R2;
      DM(24, I5) = R3;
      R4 = 0x3ac422f8;                  // 0.0014964034780859947
      R5 = 0x3b4422f8;                  // 0.0029928069561719894
      R6 = 0x3ac422f8;                  // 0.0014964034780859947
      R7 = 0x3ff7c580;                  // 1.9357147216796875
      R8 = -0x408eecba;                 // -0.9417003393173218
      R2 = DM(25, I5);
      R3 = DM(26, I5);
      R12 = 0x2e58e0;
      I0 = R12;
      I3 = R12;
      R12 = 0x18;
.GLOBAL wr_sm_loop_534.;
wr_sm_loop_534.:
      R0 = DM(I0, M6);
      F1 = F4 * F0;
      F1 = F1 + F2;
      F9 = F5 * F0;
      F10 = F7 * F1;
      F2 = F9 + F10;
      F2 = F2 + F3;
      F9 = F6 * F0;
      F10 = F8 * F1;
      F3 = F9 + F10, DM(I3, M6) = F1;
      R12 = R12 - 1;
      IF NE JUMP 0x83e465;                   // -> wr_sm_loop_534.
      DM(25, I5) = R2;
      DM(26, I5) = R3;
      R4 = 0x3f6e546d;                  // 0.9309757351875305
      R5 = -0x4011ab93;                 // -1.861951470375061
      R6 = 0x3f6e546d;                  // 0.9309757351875305
      R7 = 0x3fedf63e;                  // 1.8590772151947021
      R8 = -0x40a29ac7;                 // -0.8648257851600647
      R2 = DM(27, I5);
      R3 = DM(28, I5);
      I0 = 0x2e5880;
      I3 = 0x2e5940;
      R12 = 0x18;
.GLOBAL wr_sm_loop_535.;
wr_sm_loop_535.:
      R0 = DM(I0, M6);
      F1 = F4 * F0;
      F1 = F1 + F2;
      F9 = F5 * F0;
      F10 = F7 * F1;
      F2 = F9 + F10;
      F2 = F2 + F3;
      F9 = F6 * F0;
      F10 = F8 * F1;
      F3 = F9 + F10, DM(I3, M6) = F1;
      R12 = R12 - 1;
      IF NE JUMP 0x83e49a;                   // -> wr_sm_loop_535.
      DM(27, I5) = R2;
      DM(28, I5) = R3;
      R4 = 0x3f782791;                  // 0.9693537354469299
      R5 = -0x4007d86f;                 // -1.9387074708938599
      R6 = 0x3f782791;                  // 0.9693537354469299
      R7 = 0x3ff7c580;                  // 1.9357147216796875
      R8 = -0x408eecba;                 // -0.9417003393173218
      R2 = DM(29, I5);
      R3 = DM(30, I5);
      R12 = 0x2e5940;
      I0 = R12;
      I3 = R12;
      R12 = 0x18;
.GLOBAL wr_sm_loop_536.;
wr_sm_loop_536.:
      R0 = DM(I0, M6);
      F1 = F4 * F0;
      F1 = F1 + F2;
      F9 = F5 * F0;
      F10 = F7 * F1;
      F2 = F9 + F10;
      F2 = F2 + F3;
      F9 = F6 * F0;
      F10 = F8 * F1;
      F3 = F9 + F10, DM(I3, M6) = F1;
      R12 = R12 - 1;
      IF NE JUMP 0x83e4d0;                   // -> wr_sm_loop_536.
      DM(29, I5) = R2;
      DM(30, I5) = R3;
      R4 = 0x3b2726e5;                  // 0.0025505360681563616
      R5 = 0x3ba726e5;                  // 0.005101072136312723
      R6 = 0x3b2726e5;                  // 0.0025505360681563616
      R7 = 0x3fed1328;                  // 1.852147102355957
      R8 = -0x40a33d15;                 // -0.8623492121696472
      R2 = DM(31, I5);
      R3 = DM(32, I5);
      I0 = 0x2e5880;
      I3 = 0x2e59a0;
      R12 = 0x18;
.GLOBAL wr_sm_loop_537.;
wr_sm_loop_537.:
      R0 = DM(I0, M6);
      F1 = F4 * F0;
      F1 = F1 + F2;
      F9 = F5 * F0;
      F10 = F7 * F1;
      F2 = F9 + F10;
      F2 = F2 + F3;
      F9 = F6 * F0;
      F10 = F8 * F1;
      F3 = F9 + F10, DM(I3, M6) = F1;
      R12 = R12 - 1;
      IF NE JUMP 0x83e505;                   // -> wr_sm_loop_537.
      DM(31, I5) = R2;
      DM(32, I5) = R3;
      R0 = 0x0;
      DM(14, I5) = R0;
      R0 = 0x2;
      DM(13, I5) = R0;
.GLOBAL wr_sm_loop_538.;
wr_sm_loop_538.:
      R8 = DM(6, I5);
      R9 = DM(7, I5);
      COMP(R8, R9);
      IF GE JUMP 0x83e77c;                   // -> wr_sm_else_539.
      R8 = DM(14, I5);
      R12 = 0xc0;
      R9 = R8 * R12 (SSI);
      R12 = 0x2e5400;
      R12 = R12 + R9;
      I0 = R12;
      R12 = 0x2e5580;
      R12 = R12 + R9;
      I1 = R12;
      R12 = 0x2e5700;
      R12 = R12 + R9;
      I3 = R12;
      R8 = 0x0;                         // 0.0
      R9 = 0x0;                         // 0.0
      R10 = 0x0;                        // 0.0
      R11 = 0x0;                        // 0.0
      R12 = 0x30;
.GLOBAL wr_sm_loop_540.;
wr_sm_loop_540.:
      R0 = DM(I0, M6);
      R1 = DM(I1, M6);
      F3 = F0 * F0, R2 = DM(I3, M6);
      F8 = F8 + F3;
      F3 = F2 * F2;
      F9 = F9 + F3;
      F3 = F0 - F1;
      F3 = F3 * F3;
      F10 = F10 + F3;
      F3 = ABS F0;
      F11 = MAX(F11, F3);
      R12 = R12 - 1;
      IF NE JUMP 0x83e551;                   // -> wr_sm_loop_540.
      DM(33, I5) = R8;
      DM(34, I5) = R9;
      DM(35, I5) = R10;
      R8 = DM(14, I5);
      R12 = 0x30;
      R10 = R8 * R12 (SSI);
      R12 = 0x2e58e0;
      R12 = R12 + R10;
      I0 = R12;
      R12 = 0x2e5940;
      R12 = R12 + R10;
      I1 = R12;
      R12 = 0x2e59a0;
      R12 = R12 + R10;
      I2 = R12;
      R12 = 0x2e5880;
      R12 = R12 + R10;
      I3 = R12;
      R5 = 0x0;                         // 0.0
      R6 = 0x0;                         // 0.0
      R7 = 0x0;                         // 0.0
      R9 = 0x0;                         // 0.0
      R12 = 0xc;
.GLOBAL wr_sm_loop_541.;
wr_sm_loop_541.:
      R0 = DM(I0, M6);
      R1 = DM(I1, M6);
      R2 = DM(I2, M6);
      F4 = F0 * F0, R3 = DM(I3, M6);
      F5 = F5 + F4;
      F4 = F1 * F1;
      F6 = F6 + F4;
      F4 = F2 * F2;
      F7 = F7 + F4;
      F4 = F3 - F2;
      F4 = F4 * F4;
      F9 = F9 + F4;
      R12 = R12 - 1;
      IF NE JUMP 0x83e594;                   // -> wr_sm_loop_541.
      R12 = 0x40800000;                 // 4.0
      F5 = F5 * F12;
      DM(36, I5) = R5;
      F6 = F6 * F12;
      DM(37, I5) = R6;
      F7 = F7 * F12;
      DM(38, I5) = R7;
      F9 = F9 * F12;
      DM(39, I5) = R9;
      I0 = -0x6ffffd78;
      R0 = 0x0;                         // 0.0
      R12 = 0x15;
.GLOBAL wr_sm_loop_542.;
wr_sm_loop_542.:
      R1 = DM(I0, M6);
      F0 = F0 + F1;
      R12 = R12 - 1;
      IF NE JUMP 0x83e5bf;                   // -> wr_sm_loop_542.
      R12 = 0x3e430c31;                 // 0.190476194024086
      F0 = F0 * F12;
      R12 = 0x3c23d70a;                 // 0.009999999776482582
      F0 = F0 + F12;
      COMP(F11, F0);
      IF LE JUMP 0x83e614;                   // -> wr_sm_else_543.
      R8 = DM(6, I5);
      R9 = DM(12, I5);
      R9 = R8 - R9;
      R12 = 0x32;
      R10 = DM(8, I5);
      R10 = PASS R10;
      IF NE JUMP 0x83e5f9;                   // -> wr_sm_else_544.
      DM(12, I5) = R8;
      R13 = DM(4, I5);
      R14 = DM(7, I5);
      R14 = LSHIFT R14 BY 3;
      R13 = R13 + R14;
      R14 = LSHIFT R10 BY 2;
      R13 = R13 + R14;
      I0 = R13;
      DM(8, I0) = R8;
      R12 = 0x1;
      R10 = R10 + R12;
      DM(8, I5) = R10;
      JUMP 0x83e614;                         // -> wr_sm_fi_545.
.GLOBAL wr_sm_else_544.;
wr_sm_else_544.:
      COMP(R9, R12);
      IF LE JUMP 0x83e614;                   // -> wr_sm_else_546.
      DM(12, I5) = R8;
      R13 = DM(4, I5);
      R14 = DM(7, I5);
      R14 = LSHIFT R14 BY 3;
      R13 = R13 + R14;
      R14 = LSHIFT R10 BY 2;
      R13 = R13 + R14;
      I0 = R13;
      DM(8, I0) = R8;
      R12 = 0x1;
      R10 = R10 + R12;
      DM(8, I5) = R10;
.GLOBAL wr_sm_else_546.;
wr_sm_else_546.:
.GLOBAL wr_sm_fi_545.;
wr_sm_fi_545.:
.GLOBAL wr_sm_else_543.;
wr_sm_else_543.:
      R8 = DM(11, I5);
      R9 = LSHIFT R8 BY 2;
      R12 = -0x6ffffd78;
      R12 = R12 + R9;
      I0 = R12;
      DM(0, I0) = R11;
      R8 = R8 + 1;
      R12 = 0x15;
      COMP(R8, R12);
      IF GE R8 = R8 - R12;
      DM(11, I5) = R8;
      R8 = DM(9, I5);
      R12 = 0x10;
      R9 = R8 * R12 (SSI);
      R12 = -0x6ffffeb8;
      R12 = R12 + R9;
      I0 = R12;
      R0 = DM(36, I5);
      DM(0, I0) = R0;
      R0 = DM(37, I5);
      DM(1, I0) = R0;
      R0 = DM(34, I5);
      DM(2, I0) = R0;
      R0 = DM(33, I5);
      DM(3, I0) = R0;
      R8 = R8 + 1;
      R12 = 0x5;
      COMP(R8, R12);
      IF GE R8 = R8 - R12;
      DM(9, I5) = R8;
      R8 = DM(10, I5);
      R12 = 0xc;
      R9 = R8 * R12 (SSI);
      R12 = -0x6ffffe68;
      R12 = R12 + R9;
      I0 = R12;
      R0 = DM(38, I5);
      DM(0, I0) = R0;
      R0 = DM(39, I5);
      DM(1, I0) = R0;
      R0 = DM(35, I5);
      DM(2, I0) = R0;
      R8 = R8 + 1;
      R12 = 0x14;
      COMP(R8, R12);
      IF GE R8 = R8 - R12;
      DM(10, I5) = R8;
      R15 = 0x0;
      I0 = -0x6ffffe68;
      R0 = 0x0;                         // 0.0
      R12 = 0x14;
.GLOBAL wr_sm_loop_547.;
wr_sm_loop_547.:
      R2 = PASS R2, R1 = DM(I0, 3);
      F0 = F0 + F1;
      R12 = R12 - 1;
      IF NE JUMP 0x83e679;                   // -> wr_sm_loop_547.
      R12 = 0x3a888889;                 // 0.0010416667209938169
      F0 = F0 * F12;
      I12 = 0x83e68a;                        // return address - 1: wr_sm_ret_548. - 1
      JUMP 0x8410d7;                         // -> wr_sm_sub_hb_level.
.GLOBAL wr_sm_ret_548.;
wr_sm_ret_548.:
      R0 = LSHIFT R0 BY 0;
      R15 = R15 OR R0;
      I0 = -0x6ffffe64;
      R0 = 0x0;                         // 0.0
      R12 = 0x14;
.GLOBAL wr_sm_loop_549.;
wr_sm_loop_549.:
      R2 = PASS R2, R1 = DM(I0, 3);
      F0 = F0 + F1;
      R12 = R12 - 1;
      IF NE JUMP 0x83e696;                   // -> wr_sm_loop_549.
      R12 = 0x3a888889;                 // 0.0010416667209938169
      F0 = F0 * F12;
      I12 = 0x83e6a7;                        // return address - 1: wr_sm_ret_550. - 1
      JUMP 0x8410d7;                         // -> wr_sm_sub_hb_level.
.GLOBAL wr_sm_ret_550.;
wr_sm_ret_550.:
      R0 = LSHIFT R0 BY 10;
      R15 = R15 OR R0;
      I0 = -0x6ffffe60;
      R0 = 0x0;                         // 0.0
      R12 = 0x14;
.GLOBAL wr_sm_loop_551.;
wr_sm_loop_551.:
      R2 = PASS R2, R1 = DM(I0, 3);
      F0 = F0 + F1;
      R12 = R12 - 1;
      IF NE JUMP 0x83e6b3;                   // -> wr_sm_loop_551.
      R12 = 0x3a888889;                 // 0.0010416667209938169
      F0 = F0 * F12;
      I12 = 0x83e6c4;                        // return address - 1: wr_sm_ret_552. - 1
      JUMP 0x8410d7;                         // -> wr_sm_sub_hb_level.
.GLOBAL wr_sm_ret_552.;
wr_sm_ret_552.:
      R0 = LSHIFT R0 BY 20;
      R15 = R15 OR R0;
      R8 = DM(4, I5);
      R9 = DM(6, I5);
      R9 = LSHIFT R9 BY 2;
      R8 = R8 + R9;
      I3 = R8;
      DM(8, I3) = R15;
      R15 = 0x0;
      I0 = -0x6ffffeb8;
      R0 = 0x0;                         // 0.0
      R12 = 0x5;
.GLOBAL wr_sm_loop_553.;
wr_sm_loop_553.:
      R2 = PASS R2, R1 = DM(I0, 4);
      F0 = F0 + F1;
      R12 = R12 - 1;
      IF NE JUMP 0x83e6de;                   // -> wr_sm_loop_553.
      R12 = 0x3b888889;                 // 0.004166666883975267
      F0 = F0 * F12;
      I12 = 0x83e6ef;                        // return address - 1: wr_sm_ret_554. - 1
      JUMP 0x8410d7;                         // -> wr_sm_sub_hb_level.
.GLOBAL wr_sm_ret_554.;
wr_sm_ret_554.:
      R0 = LSHIFT R0 BY -2;
      R1 = DM(40, I5);
      R1 = MAX(R1, R0);
      DM(40, I5) = R1;
      R0 = LSHIFT R0 BY 0;
      R15 = R15 OR R0;
      I0 = -0x6ffffeb4;
      R0 = 0x0;                         // 0.0
      R12 = 0x5;
.GLOBAL wr_sm_loop_555.;
wr_sm_loop_555.:
      R2 = PASS R2, R1 = DM(I0, 4);
      F0 = F0 + F1;
      R12 = R12 - 1;
      IF NE JUMP 0x83e704;                   // -> wr_sm_loop_555.
      R12 = 0x3b888889;                 // 0.004166666883975267
      F0 = F0 * F12;
      I12 = 0x83e715;                        // return address - 1: wr_sm_ret_556. - 1
      JUMP 0x8410d7;                         // -> wr_sm_sub_hb_level.
.GLOBAL wr_sm_ret_556.;
wr_sm_ret_556.:
      R0 = LSHIFT R0 BY -2;
      R1 = DM(41, I5);
      R1 = MAX(R1, R0);
      DM(41, I5) = R1;
      R0 = LSHIFT R0 BY 8;
      R15 = R15 OR R0;
      I0 = -0x6ffffeb0;
      R0 = 0x0;                         // 0.0
      R12 = 0x5;
.GLOBAL wr_sm_loop_557.;
wr_sm_loop_557.:
      R2 = PASS R2, R1 = DM(I0, 4);
      F0 = F0 + F1;
      R12 = R12 - 1;
      IF NE JUMP 0x83e72a;                   // -> wr_sm_loop_557.
      R12 = 0x3b888889;                 // 0.004166666883975267
      F0 = F0 * F12;
      I12 = 0x83e73b;                        // return address - 1: wr_sm_ret_558. - 1
      JUMP 0x8410d7;                         // -> wr_sm_sub_hb_level.
.GLOBAL wr_sm_ret_558.;
wr_sm_ret_558.:
      R0 = LSHIFT R0 BY -2;
      R1 = DM(42, I5);
      R1 = MAX(R1, R0);
      DM(42, I5) = R1;
      R0 = LSHIFT R0 BY 16;
      R15 = R15 OR R0;
      I0 = -0x6ffffeac;
      R0 = 0x0;                         // 0.0
      R12 = 0x5;
.GLOBAL wr_sm_loop_559.;
wr_sm_loop_559.:
      R2 = PASS R2, R1 = DM(I0, 4);
      F0 = F0 + F1;
      R12 = R12 - 1;
      IF NE JUMP 0x83e750;                   // -> wr_sm_loop_559.
      R12 = 0x3b888889;                 // 0.004166666883975267
      F0 = F0 * F12;
      I12 = 0x83e761;                        // return address - 1: wr_sm_ret_560. - 1
      JUMP 0x8410d7;                         // -> wr_sm_sub_hb_level.
.GLOBAL wr_sm_ret_560.;
wr_sm_ret_560.:
      R0 = LSHIFT R0 BY -2;
      R0 = LSHIFT R0 BY 24;
      R15 = R15 OR R0;
      R8 = DM(7, I5);
      R8 = LSHIFT R8 BY 2;
      R9 = I3;
      R8 = R8 + R9;
      I3 = R8;
      DM(8, I3) = R15;
      R8 = DM(6, I5);
      R12 = 0x1;
      R8 = R8 + R12;
      DM(6, I5) = R8;
.GLOBAL wr_sm_else_539.;
wr_sm_else_539.:
      R8 = DM(14, I5);
      R12 = 0x1;
      R8 = R8 + R12;
      DM(14, I5) = R8;
      R0 = DM(13, I5);
      R0 = R0 - 1;
      DM(13, I5) = R0;
      IF NE JUMP 0x83e527;                   // -> wr_sm_loop_538.
      R8 = DM(5, I5);
      R12 = 0x60;
      R8 = R8 + R12;
      DM(5, I5) = R8;
      JUMP 0x83e878;                         // -> wr_sm_fi_561.
.GLOBAL wr_sm_else_508.;
wr_sm_else_508.:
      R4 = DM(70, I5);
      R5 = DM(71, I5);
      R6 = DM(72, I5);
      R7 = DM(73, I5);
      R8 = DM(74, I5);
      R9 = DM(75, I5);
      R10 = DM(76, I5);
      R11 = DM(77, I5);
      F0 = PASS F6;
      F1 = F0 - F5;
      R12 = 0x3f000000;                 // 0.5
      F1 = F1 * F12;
      R10 = PASS R10;
      IF GE JUMP 0x83e7d8;                   // -> wr_sm_else_562.
      R12 = 0x2;
      R3 = R9 - R12;
      COMP(R3, R11);
      IF LT JUMP 0x83e7d8;                   // -> wr_sm_else_563.
      F2 = F4 + F6;
      R12 = 0x40800000;                 // 4.0
      F14 = F5 * F12;
      F2 = F2 + F14;
      R12 = 0x3e2aaaab;                 // 0.1666666716337204
      F2 = F2 * F12;
      F2 = F2 - F8;
      F2 = ABS F2;
      R12 = 0x3a83126f;                 // 0.0010000000474974513
      COMP(F2, F12);
      IF LE JUMP 0x83e7d8;                   // -> wr_sm_else_564.
      R10 = PASS R3;
.GLOBAL wr_sm_else_564.;
wr_sm_else_564.:
.GLOBAL wr_sm_else_563.;
wr_sm_else_563.:
.GLOBAL wr_sm_else_562.;
wr_sm_else_562.:
      R3 = R7 XOR R1;
      R3 = PASS R3;
      IF GE JUMP 0x83e7f0;                   // -> wr_sm_else_565.
      DM(0x2e5a00) = R0;
      DM(0x2e5a04) = R1;
      I12 = 0x83e7e9;                        // return address - 1: wr_sm_ret_566. - 1
      JUMP 0x840fba;                         // -> wr_sm_sub_hk_cand.
.GLOBAL wr_sm_ret_566.;
wr_sm_ret_566.:
      R0 = DM(0x2e5a00);
      R1 = DM(0x2e5a04);
.GLOBAL wr_sm_else_565.;
wr_sm_else_565.:
      F4 = PASS F5;
      F5 = PASS F6;
      F6 = PASS F0;
      F7 = PASS F1;
      R12 = 0x1;
      R9 = R9 + R12;
      R8 = DM(2, I5);
      R0 = R8 - R12;
      F2 = FLOAT R0;
      R3 = DM(78, I5);
      COMP(F2, F3);
      IF GT JUMP 0x83e80d;                   // -> wr_sm_else_567.
      R12 = 0x3f800000;                 // 1.0
      F2 = F3 + F12;
.GLOBAL wr_sm_else_567.;
wr_sm_else_567.:
      R12 = 0x3c800000;                 // 0.015625
      F0 = F2 * F12;
      R14 = TRUNC F0;
      F15 = FLOAT R14;
      R12 = 0x1;
      COMP(F15, F0);
      IF GE JUMP 0x83e81d;                   // -> wr_sm_else_568.
      R14 = R14 + R12;
.GLOBAL wr_sm_else_568.;
wr_sm_else_568.:
      R0 = DM(80, I5);
      R15 = R14 - R0;
      R15 = PASS R15;
      IF LE JUMP 0x83e83b;                   // -> wr_sm_else_569.
      DM(80, I5) = R14;
      R0 = DM(81, I5);
      I0 = R0;
      R14 = DM(79, I5);
.GLOBAL wr_sm_loop_570.;
wr_sm_loop_570.:
      DM(I0, M6) = F14;
      R15 = R15 - 1;
      IF NE JUMP 0x83e831;                   // -> wr_sm_loop_570.
      R0 = I0;
      DM(81, I5) = R0;
.GLOBAL wr_sm_else_569.;
wr_sm_else_569.:
      R0 = DM(79, I5);
      R0 = R0 + 1;
      DM(79, I5) = R0;
      R8 = DM(2, I5);
      R8 = LSHIFT R8 BY -6;
      R12 = 0x2;
      R8 = R8 + R12;
      R0 = DM(80, I5);
      R15 = R8 - R0;
      R15 = PASS R15;
      IF LE JUMP 0x83e868;                   // -> wr_sm_else_571.
      DM(80, I5) = R8;
      R0 = DM(81, I5);
      I0 = R0;
      R14 = DM(79, I5);
.GLOBAL wr_sm_loop_572.;
wr_sm_loop_572.:
      DM(I0, M6) = F14;
      R15 = R15 - 1;
      IF NE JUMP 0x83e85e;                   // -> wr_sm_loop_572.
      R0 = I0;
      DM(81, I5) = R0;
.GLOBAL wr_sm_else_571.;
wr_sm_else_571.:
      R12 = DM(4, I5);
      I3 = R12;
      R0 = DM(8, I5);
      DM(5, I3) = R0;
      R0 = 0x0;
      DM(6, I5) = R0;
      R0 = 0x2;
      DM(0, I5) = R0;
.GLOBAL wr_sm_fi_561.;
wr_sm_fi_561.:
      JUMP 0x83f036;                         // -> wr_sm_fi_573.
.GLOBAL wr_sm_else_507.;
wr_sm_else_507.:
      R12 = 0x2;
      COMP(R0, R12);
      IF NE JUMP 0x83ea9b;                   // -> wr_sm_else_574.
      R0 = DM(44, I5);
      R0 = PASS R0;
      IF NE JUMP 0x83e8d6;                   // -> wr_sm_else_575.
      R0 = 0x1;
      DM(44, I5) = R0;
      R0 = -0x40000000;
      DM(45, I5) = R0;
      R0 = -0x960;
      DM(46, I5) = R0;
      DM(47, I5) = R0;
      DM(48, I5) = R0;
      R8 = DM(2, I5);
      F0 = FLOAT R8;
      R12 = 0x39da740e;                 // 0.00041666667675599456
      F0 = F0 * F12;
      R9 = TRUNC F0;
      R12 = 0x960;
      R1 = R9 * R12 (SSI);
      R13 = 0x1;
      COMP(R1, R8);
      IF GT R9 = R9 - R13;
      R1 = R9 * R12 (SSI);
      R1 = R12 + R1;
      R12 = 0x1;
      COMP(R1, R8);
      IF LE R9 = R12 + R9;
      R12 = 0x2;
      R9 = R9 + R12;
      R9 = LSHIFT R9 BY 2;
      R8 = DM(7, I5);
      R8 = LSHIFT R8 BY 3;
      R9 = R9 + R8;
      R12 = 0x20;
      R9 = R9 + R12;
      R8 = DM(4, I5);
      R9 = R9 + R8;
      DM(52, I5) = R9;
      I0 = R9;
      R0 = 0x0;
      DM(0, I0) = R0;
      DM(1, I0) = R0;
      DM(2, I0) = R0;
      DM(3, I0) = R0;
.GLOBAL wr_sm_else_575.;
wr_sm_else_575.:
      R0 = 0x50;
      DM(13, I5) = R0;
.GLOBAL wr_sm_loop_576.;
wr_sm_loop_576.:
      R8 = DM(6, I5);
      R9 = DM(7, I5);
      COMP(R8, R9);
      IF GE JUMP 0x83ea72;                   // -> wr_sm_else_577.
      R9 = DM(43, I5);
      R10 = DM(8, I5);
      COMP(R9, R10);
      IF GE JUMP 0x83e91a;                   // -> wr_sm_else_578.
      R11 = DM(4, I5);
      R12 = DM(7, I5);
      R12 = LSHIFT R12 BY 2;
      R11 = R11 + R12;
      R12 = 0x20;
      R11 = R11 + R12;
      R13 = DM(7, I5);
      R13 = LSHIFT R13 BY 2;
      R11 = R11 + R13;
      R12 = LSHIFT R9 BY 2;
      R12 = R12 + R11;
      I0 = R12;
      R13 = DM(0, I0);
      R8 = DM(6, I5);
      COMP(R13, R8);
      IF NE JUMP 0x83e91a;                   // -> wr_sm_else_579.
      R8 = DM(43, I5);
      R8 = R8 + 1;
      DM(43, I5) = R8;
      R8 = DM(6, I5);
      R12 = 0x30;
      R8 = R8 * R12 (SSI);
      I12 = 0x83e919;                        // return address - 1: wr_sm_ret_580. - 1
      JUMP 0x84110d;                         // -> wr_sm_sub_hb_offer.
.GLOBAL wr_sm_ret_580.;
wr_sm_ret_580.:
.GLOBAL wr_sm_else_579.;
wr_sm_else_579.:
.GLOBAL wr_sm_else_578.;
wr_sm_else_578.:
      R8 = DM(6, I5);
      R9 = 0x23;
      COMP(R8, R9);
      IF LT JUMP 0x83ea6b;                   // -> wr_sm_else_581.
      R8 = DM(6, I5);
      R9 = 0x23;
      COMP(R8, R9);
      IF NE JUMP 0x83e95b;                   // -> wr_sm_else_582.
      R11 = DM(4, I5);
      R12 = DM(7, I5);
      R12 = LSHIFT R12 BY 2;
      R11 = R11 + R12;
      R12 = 0x20;
      R11 = R11 + R12;
      I0 = R11;
      R13 = 0x0;
      R14 = 0x0;
      R15 = 0x0;
      R12 = 0x1e;
.GLOBAL wr_sm_loop_583.;
wr_sm_loop_583.:
      R1 = DM(I0, M6);
      R2 = LSHIFT R1 BY 0;
      R11 = 0xff;
      R2 = R2 AND R11;
      R13 = R13 + R2;
      R2 = LSHIFT R1 BY -8;
      R2 = R2 AND R11;
      R14 = R14 + R2;
      R2 = LSHIFT R1 BY -16;
      R2 = R2 AND R11;
      R15 = R15 + R2;
      R12 = R12 - 1;
      IF NE JUMP 0x83e93f;                   // -> wr_sm_loop_583.
      DM(49, I5) = R13;
      DM(50, I5) = R14;
      DM(51, I5) = R15;
.GLOBAL wr_sm_else_582.;
wr_sm_else_582.:
      R11 = DM(4, I5);
      R12 = DM(7, I5);
      R12 = LSHIFT R12 BY 2;
      R11 = R11 + R12;
      R12 = 0x20;
      R11 = R11 + R12;
      R8 = DM(6, I5);
      R12 = LSHIFT R8 BY 2;
      R12 = R12 + R11;
      I0 = R12;
      R1 = DM(0, I0);
      DM(53, I5) = R1;
      R4 = DM(53, I5);
      R2 = LSHIFT R4 BY 0;
      R12 = 0xff;
      R2 = R2 AND R12;
      R3 = 0x1c;
      R3 = R2 - R3;
      R4 = 0x1e;
      R3 = R3 * R4 (SSI);
      R4 = DM(49, I5);
      COMP(R3, R4);
      IF LE JUMP 0x83e9aa;                   // -> wr_sm_else_584.
      R4 = DM(40, I5);
      R5 = 0x24;
      R4 = R4 - R5;
      COMP(R2, R4);
      IF LE JUMP 0x83e9aa;                   // -> wr_sm_else_585.
      R8 = DM(6, I5);
      R8 = R8 + 1;
      R12 = 0x30;
      R8 = R8 * R12 (SSI);
      R4 = DM(46, I5);
      R4 = R8 - R4;
      R5 = 0x960;
      COMP(R4, R5);
      IF LT JUMP 0x83e9aa;                   // -> wr_sm_else_586.
      DM(46, I5) = R8;
      I12 = 0x83e9a9;                        // return address - 1: wr_sm_ret_587. - 1
      JUMP 0x84110d;                         // -> wr_sm_sub_hb_offer.
.GLOBAL wr_sm_ret_587.;
wr_sm_ret_587.:
.GLOBAL wr_sm_else_586.;
wr_sm_else_586.:
.GLOBAL wr_sm_else_585.;
wr_sm_else_585.:
.GLOBAL wr_sm_else_584.;
wr_sm_else_584.:
      R4 = DM(53, I5);
      R2 = LSHIFT R4 BY -8;
      R12 = 0xff;
      R2 = R2 AND R12;
      R3 = 0x1c;
      R3 = R2 - R3;
      R4 = 0x1e;
      R3 = R3 * R4 (SSI);
      R4 = DM(50, I5);
      COMP(R3, R4);
      IF LE JUMP 0x83e9e2;                   // -> wr_sm_else_588.
      R4 = DM(41, I5);
      R5 = 0x24;
      R4 = R4 - R5;
      COMP(R2, R4);
      IF LE JUMP 0x83e9e2;                   // -> wr_sm_else_589.
      R8 = DM(6, I5);
      R8 = R8 + 1;
      R12 = 0x30;
      R8 = R8 * R12 (SSI);
      R4 = DM(47, I5);
      R4 = R8 - R4;
      R5 = 0x960;
      COMP(R4, R5);
      IF LT JUMP 0x83e9e2;                   // -> wr_sm_else_590.
      DM(47, I5) = R8;
      I12 = 0x83e9e1;                        // return address - 1: wr_sm_ret_591. - 1
      JUMP 0x84110d;                         // -> wr_sm_sub_hb_offer.
.GLOBAL wr_sm_ret_591.;
wr_sm_ret_591.:
.GLOBAL wr_sm_else_590.;
wr_sm_else_590.:
.GLOBAL wr_sm_else_589.;
wr_sm_else_589.:
.GLOBAL wr_sm_else_588.;
wr_sm_else_588.:
      R4 = DM(53, I5);
      R2 = LSHIFT R4 BY -16;
      R12 = 0xff;
      R2 = R2 AND R12;
      R3 = 0x1c;
      R3 = R2 - R3;
      R4 = 0x1e;
      R3 = R3 * R4 (SSI);
      R4 = DM(51, I5);
      COMP(R3, R4);
      IF LE JUMP 0x83ea1a;                   // -> wr_sm_else_592.
      R4 = DM(42, I5);
      R5 = 0x24;
      R4 = R4 - R5;
      COMP(R2, R4);
      IF LE JUMP 0x83ea1a;                   // -> wr_sm_else_593.
      R8 = DM(6, I5);
      R8 = R8 + 1;
      R12 = 0x30;
      R8 = R8 * R12 (SSI);
      R4 = DM(48, I5);
      R4 = R8 - R4;
      R5 = 0x960;
      COMP(R4, R5);
      IF LT JUMP 0x83ea1a;                   // -> wr_sm_else_594.
      DM(48, I5) = R8;
      I12 = 0x83ea19;                        // return address - 1: wr_sm_ret_595. - 1
      JUMP 0x84110d;                         // -> wr_sm_sub_hb_offer.
.GLOBAL wr_sm_ret_595.;
wr_sm_ret_595.:
.GLOBAL wr_sm_else_594.;
wr_sm_else_594.:
.GLOBAL wr_sm_else_593.;
wr_sm_else_593.:
.GLOBAL wr_sm_else_592.;
wr_sm_else_592.:
      R11 = DM(4, I5);
      R12 = DM(7, I5);
      R12 = LSHIFT R12 BY 2;
      R11 = R11 + R12;
      R12 = 0x20;
      R11 = R11 + R12;
      R8 = DM(6, I5);
      R12 = 0x5;
      R9 = R8 - R12;
      R12 = LSHIFT R9 BY 2;
      R12 = R12 + R11;
      I0 = R12;
      R1 = DM(0, I0);
      R12 = 0x23;
      R9 = R8 - R12;
      R12 = LSHIFT R9 BY 2;
      R12 = R12 + R11;
      I0 = R12;
      R2 = DM(0, I0);
      R3 = LSHIFT R1 BY 0;
      R12 = 0xff;
      R3 = R3 AND R12;
      R4 = LSHIFT R2 BY 0;
      R4 = R4 AND R12;
      R13 = DM(49, I5);
      R13 = R13 + R3;
      R13 = R13 - R4;
      DM(49, I5) = R13;
      R3 = LSHIFT R1 BY -8;
      R3 = R3 AND R12;
      R4 = LSHIFT R2 BY -8;
      R4 = R4 AND R12;
      R13 = DM(50, I5);
      R13 = R13 + R3;
      R13 = R13 - R4;
      DM(50, I5) = R13;
      R3 = LSHIFT R1 BY -16;
      R3 = R3 AND R12;
      R4 = LSHIFT R2 BY -16;
      R4 = R4 AND R12;
      R13 = DM(51, I5);
      R13 = R13 + R3;
      R13 = R13 - R4;
      DM(51, I5) = R13;
.GLOBAL wr_sm_else_581.;
wr_sm_else_581.:
      R8 = DM(6, I5);
      R12 = 0x1;
      R8 = R8 + R12;
      DM(6, I5) = R8;
.GLOBAL wr_sm_else_577.;
wr_sm_else_577.:
      R0 = DM(13, I5);
      R0 = R0 - 1;
      DM(13, I5) = R0;
      IF NE JUMP 0x83e8da;                   // -> wr_sm_loop_576.
      R8 = DM(6, I5);
      R9 = DM(7, I5);
      COMP(R8, R9);
      IF LT JUMP 0x83ea98;                   // -> wr_sm_else_596.
      R12 = DM(4, I5);
      I3 = R12;
      R0 = DM(44, I5);
      DM(1, I3) = R0;
      R0 = DM(52, I5);
      DM(3, I3) = R0;
      R0 = 0x0;
      DM(54, I5) = R0;
      DM(55, I5) = R0;
      R0 = 0x3;
      DM(0, I5) = R0;
.GLOBAL wr_sm_else_596.;
wr_sm_else_596.:
      JUMP 0x83f036;                         // -> wr_sm_fi_597.
.GLOBAL wr_sm_else_574.;
wr_sm_else_574.:
      R12 = 0x3;
      COMP(R0, R12);
      IF NE JUMP 0x83f036;                   // -> wr_sm_else_598.
      R8 = DM(54, I5);
      R9 = DM(44, I5);
      COMP(R8, R9);
      IF GE JUMP 0x83f032;                   // -> wr_sm_else_599.
      R0 = DM(55, I5);
      R12 = 0x0;
      COMP(R0, R12);
      IF NE JUMP 0x83ec76;                   // -> wr_sm_else_600.
      R10 = DM(54, I5);
      R12 = LSHIFT R10 BY 4;
      R10 = DM(52, I5);
      R10 = R10 + R12;
      I1 = R10;
      R8 = DM(0, I1);
      DM(56, I5) = R8;
      R14 = DM(2, I5);
      DM(57, I5) = R14;
      R9 = DM(54, I5);
      R11 = DM(44, I5);
      R12 = 0x1;
      R11 = R11 - R12;
      COMP(R9, R11);
      IF GE JUMP 0x83ead2;                   // -> wr_sm_else_601.
      R14 = DM(4, I1);
      DM(57, I5) = R14;
.GLOBAL wr_sm_else_601.;
wr_sm_else_601.:
      F0 = FLOAT R8;
      R12 = 0x3caaaaab;                 // 0.02083333395421505
      F0 = F0 * F12;
      R15 = TRUNC F0;
      R12 = 0x30;
      R1 = R15 * R12 (SSI);
      R13 = 0x1;
      COMP(R1, R8);
      IF GT R15 = R15 - R13;
      R1 = R15 * R12 (SSI);
      R1 = R12 + R1;
      R12 = 0x1;
      COMP(R1, R8);
      IF LE R15 = R12 + R15;
      DM(58, I5) = R15;
      R8 = DM(56, I5);
      R12 = 0x780;
      R8 = R8 + R12;
      F0 = FLOAT R8;
      R12 = 0x3caaaaab;                 // 0.02083333395421505
      F0 = F0 * F12;
      R14 = TRUNC F0;
      R12 = 0x30;
      R1 = R14 * R12 (SSI);
      R13 = 0x1;
      COMP(R1, R8);
      IF GT R14 = R14 - R13;
      R1 = R14 * R12 (SSI);
      R1 = R12 + R1;
      R12 = 0x1;
      COMP(R1, R8);
      IF LE R14 = R12 + R14;
      R12 = DM(7, I5);
      R14 = MIN(R14, R12);
      R12 = 0x1;
      R14 = R14 + R12;
      R12 = DM(7, I5);
      R14 = MIN(R14, R12);
      R15 = DM(58, I5);
      R12 = 0x14;
      R9 = R15 + R12;
      R9 = MIN(R9, R14);
      R9 = R9 - R15;
      R11 = DM(4, I5);
      R12 = DM(7, I5);
      R12 = LSHIFT R12 BY 2;
      R11 = R11 + R12;
      R12 = 0x20;
      R11 = R11 + R12;
      R12 = LSHIFT R15 BY 2;
      R11 = R11 + R12;
      I0 = R11;
      R13 = -0x1;
      R14 = 0x0;
      R15 = 0x0;
.GLOBAL wr_sm_loop_602.;
wr_sm_loop_602.:
      R1 = DM(I0, M6);
      R1 = LSHIFT R1 BY -24;
      COMP(R1, R13);
      IF LE JUMP 0x83eb46;                   // -> wr_sm_else_603.
      R13 = PASS R1;
      R14 = PASS R15;
.GLOBAL wr_sm_else_603.;
wr_sm_else_603.:
      R10 = 0x1;
      R15 = R15 + R10;
      R9 = R9 - 1;
      IF NE JUMP 0x83eb3c;                   // -> wr_sm_loop_602.
      DM(63, I5) = R14;
      R12 = 0x12;
      R13 = R13 - R12;
      DM(66, I5) = R13;
      R8 = DM(56, I5);
      R12 = 0x780;
      R8 = R8 + R12;
      F0 = FLOAT R8;
      R12 = 0x3caaaaab;                 // 0.02083333395421505
      F0 = F0 * F12;
      R14 = TRUNC F0;
      R12 = 0x30;
      R1 = R14 * R12 (SSI);
      R13 = 0x1;
      COMP(R1, R8);
      IF GT R14 = R14 - R13;
      R1 = R14 * R12 (SSI);
      R1 = R12 + R1;
      R12 = 0x1;
      COMP(R1, R8);
      IF LE R14 = R12 + R14;
      R12 = DM(7, I5);
      R14 = MIN(R14, R12);
      R12 = 0x1;
      R14 = R14 + R12;
      R12 = DM(7, I5);
      R14 = MIN(R14, R12);
      R15 = DM(58, I5);
      R8 = DM(63, I5);
      R15 = R15 + R8;
      R9 = R14 - R15;
      R11 = DM(4, I5);
      R12 = DM(7, I5);
      R12 = LSHIFT R12 BY 2;
      R11 = R11 + R12;
      R12 = 0x20;
      R11 = R11 + R12;
      R12 = LSHIFT R15 BY 2;
      R11 = R11 + R12;
      I0 = R11;
      R15 = DM(63, I5);
      R13 = DM(66, I5);
      R14 = 0x30;
      R10 = 0x0;
      R11 = 0x780;
.GLOBAL wr_sm_loop_604.;
wr_sm_loop_604.:
      R1 = DM(I0, M6);
      R1 = LSHIFT R1 BY -24;
      R10 = PASS R10;
      IF NE JUMP 0x83ebb4;                   // -> wr_sm_else_605.
      COMP(R1, R13);
      IF GE JUMP 0x83ebb4;                   // -> wr_sm_else_606.
      R10 = 0x1;
      R11 = R15 * R14 (SSI);
.GLOBAL wr_sm_else_606.;
wr_sm_else_606.:
.GLOBAL wr_sm_else_605.;
wr_sm_else_605.:
      R2 = 0x1;
      R15 = R15 + R2;
      R9 = R9 - 1;
      IF NE JUMP 0x83eba4;                   // -> wr_sm_loop_604.
      R12 = 0x3c0;
      R11 = MAX(R11, R12);
      R12 = 0x780;
      R11 = MIN(R11, R12);
      R8 = DM(57, I5);
      R9 = DM(56, I5);
      R8 = R8 - R9;
      R8 = LSHIFT R8 BY -1;
      R11 = MIN(R11, R8);
      DM(59, I5) = R11;
      R8 = DM(56, I5);
      R12 = 0xb40;
      R8 = R8 + R12;
      F0 = FLOAT R8;
      R12 = 0x3caaaaab;                 // 0.02083333395421505
      F0 = F0 * F12;
      R14 = TRUNC F0;
      R12 = 0x30;
      R1 = R14 * R12 (SSI);
      R13 = 0x1;
      COMP(R1, R8);
      IF GT R14 = R14 - R13;
      R1 = R14 * R12 (SSI);
      R1 = R12 + R1;
      R12 = 0x1;
      COMP(R1, R8);
      IF LE R14 = R12 + R14;
      R12 = DM(7, I5);
      R14 = MIN(R14, R12);
      R15 = DM(58, I5);
      R9 = R14 - R15;
      R11 = DM(4, I5);
      R12 = 0x20;
      R11 = R11 + R12;
      R12 = LSHIFT R15 BY 2;
      R11 = R11 + R12;
      I0 = R11;
      R10 = 0x3ff;
      R13 = 0x0;
      R14 = 0x0;
      R15 = 0x0;
.GLOBAL wr_sm_loop_607.;
wr_sm_loop_607.:
      R1 = DM(I0, M6);
      R2 = LSHIFT R1 BY 0;
      R2 = R2 AND R10;
      R13 = MAX(R13, R2);
      R2 = LSHIFT R1 BY -10;
      R2 = R2 AND R10;
      R14 = MAX(R14, R2);
      R2 = LSHIFT R1 BY -20;
      R2 = R2 AND R10;
      R15 = MAX(R15, R2);
      R9 = R9 - 1;
      IF NE JUMP 0x83ec0b;                   // -> wr_sm_loop_607.
      R14 = LSHIFT R14 BY 10;
      R15 = LSHIFT R15 BY 20;
      R13 = R13 OR R14;
      R13 = R13 OR R15;
      R10 = DM(54, I5);
      R12 = LSHIFT R10 BY 4;
      R10 = DM(52, I5);
      R10 = R10 + R12;
      I1 = R10;
      DM(2, I1) = R13;
      R0 = DM(59, I5);
      DM(1, I1) = R0;
      R8 = DM(56, I5);
      R9 = DM(59, I5);
      R8 = R8 + R9;
      DM(5, I5) = R8;
      R12 = 0xc00;
      R9 = R8 + R12;
      R10 = DM(57, I5);
      R9 = MIN(R9, R10);
      DM(60, I5) = R9;
      R10 = R9 - R8;
      R10 = LSHIFT R10 BY -2;
      DM(61, I5) = R10;
      R11 = LSHIFT R10 BY -1;
      R12 = 0x12c;
      R11 = MIN(R11, R12);
      DM(62, I5) = R11;
      R12 = 0x18;
      COMP(R11, R12);
      IF LE JUMP 0x83ec6c;                   // -> wr_sm_else_608.
      R0 = 0x0;
      DM(63, I5) = R0;
      R0 = 0x1;
      DM(55, I5) = R0;
      JUMP 0x83ec73;                         // -> wr_sm_fi_609.
.GLOBAL wr_sm_else_608.;
wr_sm_else_608.:
      R8 = DM(54, I5);
      R12 = 0x1;
      R8 = R8 + R12;
      DM(54, I5) = R8;
.GLOBAL wr_sm_fi_609.;
wr_sm_fi_609.:
      JUMP 0x83f02f;                         // -> wr_sm_fi_610.
.GLOBAL wr_sm_else_600.;
wr_sm_else_600.:
      R12 = 0x1;
      COMP(R0, R12);
      IF NE JUMP 0x83ed5f;                   // -> wr_sm_else_611.
      R0 = 0x10;
      DM(13, I5) = R0;
.GLOBAL wr_sm_loop_612.;
wr_sm_loop_612.:
      R8 = DM(5, I5);
      R9 = DM(60, I5);
      COMP(R8, R9);
      IF GE JUMP 0x83ed48;                   // -> wr_sm_else_613.
      R8 = DM(5, I5);
      R9 = DM(60, I5);
      R15 = R9 - R8;
      R12 = 0x60;
      R15 = MIN(R15, R12);
      I3 = 0x2e5400;
      R0 = 0x0;                         // 0.0
      R13 = 0x60;
.GLOBAL wr_sm_loop_614.;
wr_sm_loop_614.:
      DM(I3, M6) = F0;
      R13 = R13 - 1;
      IF NE JUMP 0x83ec99;                   // -> wr_sm_loop_614.
      I3 = 0x2e5400;
      R8 = DM(1, I5);
      R9 = DM(5, I5);
      R1 = DM(3, I5);
      R11 = -0x10000;
      R12 = 0x2;
      COMP(R1, R12);
      IF NE JUMP 0x83eccc;                   // -> wr_sm_else_615.
      R9 = LSHIFT R9 BY 2;
      R8 = R8 + R9;
      I0 = R8;
      R14 = -0x20;
      R12 = PASS R15;
.GLOBAL wr_sm_loop_616.;
wr_sm_loop_616.:
      R0 = DM(I0, M6);
      R2 = LSHIFT R0 BY 16;
      R3 = R0 AND R11;
      F2 = FLOAT R2 BY R14;
      F3 = FLOAT R3 BY R14;
      F2 = F2 + F3;
      DM(I3, M6) = F2;
      R12 = R12 - 1;
      IF NE JUMP 0x83ecb9;                   // -> wr_sm_loop_616.
      JUMP 0x83ecff;                         // -> wr_sm_fi_617.
.GLOBAL wr_sm_else_615.;
wr_sm_else_615.:
      R12 = 0x1;
      COMP(R1, R12);
      IF NE JUMP 0x83ecf2;                   // -> wr_sm_else_618.
      R9 = LSHIFT R9 BY 1;
      R8 = R8 + R9;
      I0 = R8;
      R14 = -0x1f;
      R13 = PASS R15;
      R13 = R13 + 1;
      R12 = LSHIFT R13 BY -1;
.GLOBAL wr_sm_loop_619.;
wr_sm_loop_619.:
      R0 = DM(I0, M6);
      R2 = LSHIFT R0 BY 16;
      R3 = R0 AND R11;
      F2 = FLOAT R2 BY R14;
      F3 = FLOAT R3 BY R14, DM(I3, M6) = F2;
      DM(I3, M6) = F3;
      R12 = R12 - 1;
      IF NE JUMP 0x83ecdf;                   // -> wr_sm_loop_619.
      JUMP 0x83ecff;                         // -> wr_sm_fi_620.
.GLOBAL wr_sm_else_618.;
wr_sm_else_618.:
      R9 = LSHIFT R9 BY 2;
      R8 = R8 + R9;
      I0 = R8;
      R12 = PASS R15;
.GLOBAL wr_sm_loop_621.;
wr_sm_loop_621.:
      R2 = DM(I0, M6);
      DM(I3, M6) = F2;
      R12 = R12 - 1;
      IF NE JUMP 0x83ecf9;                   // -> wr_sm_loop_621.
.GLOBAL wr_sm_fi_620.;
wr_sm_fi_620.:
.GLOBAL wr_sm_fi_617.;
wr_sm_fi_617.:
      R12 = 0x60;
      R13 = R12 - R15;
      R13 = PASS R13;
      IF LE JUMP 0x83ed18;                   // -> wr_sm_else_622.
      R12 = 0x2e5400;
      R14 = LSHIFT R15 BY 2;
      R12 = R12 + R14;
      I3 = R12;
      R0 = 0x0;                         // 0.0
      R12 = PASS R13;
.GLOBAL wr_sm_loop_623.;
wr_sm_loop_623.:
      DM(I3, M6) = F0;
      R12 = R12 - 1;
      IF NE JUMP 0x83ed13;                   // -> wr_sm_loop_623.
.GLOBAL wr_sm_else_622.;
wr_sm_else_622.:
      I0 = 0x2e5400;
      R8 = DM(63, I5);
      R9 = LSHIFT R8 BY 2;
      R12 = -0x6ffffd24;
      R12 = R12 + R9;
      I3 = R12;
      R5 = 0x3e800000;                  // 0.25
      R12 = 0x18;
.GLOBAL wr_sm_loop_624.;
wr_sm_loop_624.:
      R0 = DM(I0, M6);
      R1 = DM(I0, M6);
      F0 = F0 + F1, R1 = DM(I0, M6);
      F0 = F0 + F1, R1 = DM(I0, M6);
      F0 = F0 + F1;
      F0 = F0 * F5;
      DM(I3, M6) = F0;
      R12 = R12 - 1;
      IF NE JUMP 0x83ed2b;                   // -> wr_sm_loop_624.
      R8 = DM(63, I5);
      R12 = 0x18;
      R8 = R8 + R12;
      DM(63, I5) = R8;
      R8 = DM(5, I5);
      R12 = 0x60;
      R8 = R8 + R12;
      DM(5, I5) = R8;
.GLOBAL wr_sm_else_613.;
wr_sm_else_613.:
      R0 = DM(13, I5);
      R0 = R0 - 1;
      DM(13, I5) = R0;
      IF NE JUMP 0x83ec80;                   // -> wr_sm_loop_612.
      R8 = DM(5, I5);
      R9 = DM(60, I5);
      COMP(R8, R9);
      IF LT JUMP 0x83ed5c;                   // -> wr_sm_else_625.
      R0 = 0x2;
      DM(55, I5) = R0;
.GLOBAL wr_sm_else_625.;
wr_sm_else_625.:
      JUMP 0x83f02f;                         // -> wr_sm_fi_626.
.GLOBAL wr_sm_else_611.;
wr_sm_else_611.:
      R12 = 0x2;
      COMP(R0, R12);
      IF NE JUMP 0x83ee08;                   // -> wr_sm_else_627.
      I0 = -0x6ffffd24;
      R9 = 0x0;                         // 0.0
      R13 = DM(61, I5);
.GLOBAL wr_sm_loop_628.;
wr_sm_loop_628.:
      R1 = DM(I0, M6);
      F9 = F9 + F1;
      R13 = R13 - 1;
      IF NE JUMP 0x83ed6c;                   // -> wr_sm_loop_628.
      R8 = DM(61, I5);
      F1 = FLOAT R8;
      R12 = 0x7ef311c7;
      R2 = R12 - R1;
      F3 = F1 * F2;
      R12 = 0x40000000;                 // 2.0
      F3 = F12 - F3;
      F2 = F2 * F3;
      F3 = F1 * F2;
      F3 = F12 - F3;
      F2 = F2 * F3;
      F3 = F1 * F2;
      F3 = F12 - F3;
      F2 = F2 * F3;
      F9 = F9 * F2;
      R12 = -0x6ffffd24;
      I0 = R12;
      I3 = R12;
      R13 = DM(61, I5);
.GLOBAL wr_sm_loop_629.;
wr_sm_loop_629.:
      R1 = DM(I0, M6);
      F1 = F1 - F9;
      DM(I3, M6) = F1;
      R13 = R13 - 1;
      IF NE JUMP 0x83ed97;                   // -> wr_sm_loop_629.
      R1 = 0x0;                         // 0.0
      R13 = 0x8;
.GLOBAL wr_sm_loop_630.;
wr_sm_loop_630.:
      DM(I3, M6) = F1;
      R13 = R13 - 1;
      IF NE JUMP 0x83eda2;                   // -> wr_sm_loop_630.
      R10 = DM(61, I5);
      R12 = 0x3;
      R10 = R10 + R12;
      R14 = LSHIFT R10 BY -2;
      R12 = -0x6ffffd24;
      I0 = R12;
      I1 = R12;
      I12 = 0x83edbb;                        // return address - 1: wr_sm_ret_631. - 1
      JUMP 0x84113e;                         // -> wr_sm_sub_hb_dot.
.GLOBAL wr_sm_ret_631.;
wr_sm_ret_631.:
      DM(64, I5) = R9;
      DM(65, I5) = R9;
      R14 = 0x6;
      R12 = -0x6ffffd24;
      I0 = R12;
      I1 = R12;
      I12 = 0x83edd0;                        // return address - 1: wr_sm_ret_632. - 1
      JUMP 0x84113e;                         // -> wr_sm_sub_hb_dot.
.GLOBAL wr_sm_ret_632.;
wr_sm_ret_632.:
      R11 = DM(65, I5);
      F11 = F11 - F9;
      DM(65, I5) = R11;
      R10 = DM(61, I5);
      R12 = 0x18;
      R10 = R10 - R12;
      R10 = LSHIFT R10 BY 2;
      R12 = -0x6ffffd24;
      R12 = R12 + R10;
      I0 = R12;
      I1 = R12;
      R14 = 0x6;
      I12 = 0x83edef;                        // return address - 1: wr_sm_ret_633. - 1
      JUMP 0x84113e;                         // -> wr_sm_sub_hb_dot.
.GLOBAL wr_sm_ret_633.;
wr_sm_ret_633.:
      R10 = DM(64, I5);
      F10 = F10 - F9;
      DM(64, I5) = R10;
      R0 = 0x18;
      DM(63, I5) = R0;
      R0 = -0xeb60d36;                  // -1.0000000150474662e+30
      DM(66, I5) = R0;
      R0 = 0x3;
      DM(55, I5) = R0;
      JUMP 0x83f02f;                         // -> wr_sm_fi_634.
.GLOBAL wr_sm_else_627.;
wr_sm_else_627.:
      R12 = 0x3;
      COMP(R0, R12);
      IF NE JUMP 0x83eee7;                   // -> wr_sm_else_635.
      I0 = -0x6ffffd24;
      I3 = 0x2e5400;
      R12 = 0xc2;
.GLOBAL wr_sm_loop_636.;
wr_sm_loop_636.:
      R0 = DM(I0, M6);
      DM(I3, M6) = F0;
      R0 = DM(I0, M6);
      DM(I3, M6) = F0;
      R0 = DM(I0, M6);
      DM(I3, M6) = F0;
      R0 = DM(I0, M6);
      DM(I3, M6) = F0;
      R12 = R12 - 1;
      IF NE JUMP 0x83ee16;                   // -> wr_sm_loop_636.
      R0 = 0x5;
      DM(13, I5) = R0;
.GLOBAL wr_sm_loop_637.;
wr_sm_loop_637.:
      R8 = DM(63, I5);
      R9 = DM(62, I5);
      COMP(R8, R9);
      IF GE JUMP 0x83eed0;                   // -> wr_sm_else_638.
      R9 = DM(63, I5);
      R10 = DM(61, I5);
      R10 = R10 - R9;
      R12 = 0x3;
      R10 = R10 + R12;
      R14 = LSHIFT R10 BY -2;
      R12 = 0x2e5400;
      I0 = R12;
      R11 = LSHIFT R9 BY 2;
      R12 = R12 + R11;
      I1 = R12;
      I12 = 0x83ee49;                        // return address - 1: wr_sm_ret_639. - 1
      JUMP 0x84113e;                         // -> wr_sm_sub_hb_dot.
.GLOBAL wr_sm_ret_639.;
wr_sm_ret_639.:
      R10 = DM(64, I5);
      R11 = DM(65, I5);
      F2 = ABS F9;
      F2 = F2 * F9;
      F3 = F10 * F11;
      R12 = 0x2b8cbccc;                 // 9.999999960041972e-13
      F3 = F3 + F12;
      R12 = 0x7ef311c7;
      R4 = R12 - R3;
      F5 = F3 * F4;
      R12 = 0x40000000;                 // 2.0
      F5 = F12 - F5;
      F4 = F4 * F5;
      F5 = F3 * F4;
      F5 = F12 - F5;
      F4 = F4 * F5;
      F5 = F3 * F4;
      F5 = F12 - F5;
      F4 = F4 * F5;
      F1 = F2 * F4;
      R6 = DM(66, I5);
      COMP(F1, F6);
      IF LT JUMP 0x83ee87;                   // -> wr_sm_else_640.
      DM(66, I5) = R1;
      R8 = DM(63, I5);
      DM(67, I5) = R8;
      DM(68, I5) = R10;
      DM(69, I5) = R11;
.GLOBAL wr_sm_else_640.;
wr_sm_else_640.:
      R8 = DM(61, I5);
      R9 = DM(63, I5);
      R13 = R8 - R9;
      R13 = R13 - 1;
      R14 = -0x6ffffd24;
      R12 = LSHIFT R13 BY 2;
      R12 = R12 + R14;
      I0 = R12;
      R2 = DM(0, I0);
      F2 = F2 * F2;
      R13 = R13 - 1;
      R12 = LSHIFT R13 BY 2;
      R12 = R12 + R14;
      I0 = R12;
      R3 = DM(0, I0);
      F3 = F3 * F3;
      R10 = DM(64, I5);
      F10 = F10 - F2;
      F10 = F10 - F3;
      DM(64, I5) = R10;
      R13 = DM(63, I5);
      R12 = LSHIFT R13 BY 2;
      R12 = R12 + R14;
      I0 = R12;
      R2 = DM(0, I0);
      F2 = F2 * F2;
      R13 = R13 + 1;
      R12 = LSHIFT R13 BY 2;
      R12 = R12 + R14;
      I0 = R12;
      R3 = DM(0, I0);
      F3 = F3 * F3;
      R10 = DM(65, I5);
      F10 = F10 - F2;
      F10 = F10 - F3;
      DM(65, I5) = R10;
      R8 = DM(63, I5);
      R12 = 0x2;
      R8 = R8 + R12;
      DM(63, I5) = R8;
.GLOBAL wr_sm_else_638.;
wr_sm_else_638.:
      R0 = DM(13, I5);
      R0 = R0 - 1;
      DM(13, I5) = R0;
      IF NE JUMP 0x83ee26;                   // -> wr_sm_loop_637.
      R8 = DM(63, I5);
      R9 = DM(62, I5);
      COMP(R8, R9);
      IF LT JUMP 0x83eee4;                   // -> wr_sm_else_641.
      R0 = 0x4;
      DM(55, I5) = R0;
.GLOBAL wr_sm_else_641.;
wr_sm_else_641.:
      JUMP 0x83f02f;                         // -> wr_sm_fi_642.
.GLOBAL wr_sm_else_635.;
wr_sm_else_635.:
      I0 = -0x6ffffd24;
      I3 = 0x2e5400;
      R12 = 0xc2;
.GLOBAL wr_sm_loop_643.;
wr_sm_loop_643.:
      R0 = DM(I0, M6);
      DM(I3, M6) = F0;
      R0 = DM(I0, M6);
      DM(I3, M6) = F0;
      R0 = DM(I0, M6);
      DM(I3, M6) = F0;
      R0 = DM(I0, M6);
      DM(I3, M6) = F0;
      R12 = R12 - 1;
      IF NE JUMP 0x83eeef;                   // -> wr_sm_loop_643.
      R8 = DM(67, I5);
      R9 = 0x19;
      COMP(R8, R9);
      IF LT JUMP 0x83ef80;                   // -> wr_sm_else_644.
      R8 = DM(61, I5);
      R9 = DM(67, I5);
      R13 = R8 - R9;
      R14 = -0x6ffffd24;
      R12 = LSHIFT R13 BY 2;
      R12 = R12 + R14;
      I0 = R12;
      R2 = DM(0, I0);
      F2 = F2 * F2;
      R10 = DM(68, I5);
      F10 = F10 + F2;
      R13 = DM(67, I5);
      R13 = R13 - 1;
      R12 = LSHIFT R13 BY 2;
      R12 = R12 + R14;
      I0 = R12;
      R2 = DM(0, I0);
      F2 = F2 * F2;
      R11 = DM(69, I5);
      F11 = F11 + F2;
      DM(64, I5) = R10;
      DM(65, I5) = R11;
      R9 = DM(67, I5);
      R9 = R9 - 1;
      R10 = DM(61, I5);
      R10 = R10 - R9;
      R12 = 0x3;
      R10 = R10 + R12;
      R14 = LSHIFT R10 BY -2;
      R12 = 0x2e5400;
      I0 = R12;
      R11 = LSHIFT R9 BY 2;
      R12 = R12 + R11;
      I1 = R12;
      I12 = 0x83ef4f;                        // return address - 1: wr_sm_ret_645. - 1
      JUMP 0x84113e;                         // -> wr_sm_sub_hb_dot.
.GLOBAL wr_sm_ret_645.;
wr_sm_ret_645.:
      R10 = DM(64, I5);
      R11 = DM(65, I5);
      F2 = ABS F9;
      F2 = F2 * F9;
      F3 = F10 * F11;
      R12 = 0x2b8cbccc;                 // 9.999999960041972e-13
      F3 = F3 + F12;
      R12 = 0x7ef311c7;
      R4 = R12 - R3;
      F5 = F3 * F4;
      R12 = 0x40000000;                 // 2.0
      F5 = F12 - F5;
      F4 = F4 * F5;
      F5 = F3 * F4;
      F5 = F12 - F5;
      F4 = F4 * F5;
      F5 = F3 * F4;
      F5 = F12 - F5;
      F4 = F4 * F5;
      F1 = F2 * F4;
      R6 = DM(66, I5);
      F6 = MAX(F6, F1);
      DM(66, I5) = R6;
.GLOBAL wr_sm_else_644.;
wr_sm_else_644.:
      R8 = DM(67, I5);
      R12 = 0x1;
      R8 = R8 + R12;
      R9 = DM(62, I5);
      COMP(R8, R9);
      IF GE JUMP 0x83f008;                   // -> wr_sm_else_646.
      R8 = DM(61, I5);
      R9 = DM(67, I5);
      R13 = R8 - R9;
      R13 = R13 - 1;
      R14 = -0x6ffffd24;
      R12 = LSHIFT R13 BY 2;
      R12 = R12 + R14;
      I0 = R12;
      R2 = DM(0, I0);
      F2 = F2 * F2;
      R10 = DM(68, I5);
      F10 = F10 - F2;
      R13 = DM(67, I5);
      R12 = LSHIFT R13 BY 2;
      R12 = R12 + R14;
      I0 = R12;
      R2 = DM(0, I0);
      F2 = F2 * F2;
      R11 = DM(69, I5);
      F11 = F11 - F2;
      DM(64, I5) = R10;
      DM(65, I5) = R11;
      R9 = DM(67, I5);
      R9 = R9 + 1;
      R10 = DM(61, I5);
      R10 = R10 - R9;
      R12 = 0x3;
      R10 = R10 + R12;
      R14 = LSHIFT R10 BY -2;
      R12 = 0x2e5400;
      I0 = R12;
      R11 = LSHIFT R9 BY 2;
      R12 = R12 + R11;
      I1 = R12;
      I12 = 0x83efd7;                        // return address - 1: wr_sm_ret_647. - 1
      JUMP 0x84113e;                         // -> wr_sm_sub_hb_dot.
.GLOBAL wr_sm_ret_647.;
wr_sm_ret_647.:
      R10 = DM(64, I5);
      R11 = DM(65, I5);
      F2 = ABS F9;
      F2 = F2 * F9;
      F3 = F10 * F11;
      R12 = 0x2b8cbccc;                 // 9.999999960041972e-13
      F3 = F3 + F12;
      R12 = 0x7ef311c7;
      R4 = R12 - R3;
      F5 = F3 * F4;
      R12 = 0x40000000;                 // 2.0
      F5 = F12 - F5;
      F4 = F4 * F5;
      F5 = F3 * F4;
      F5 = F12 - F5;
      F4 = F4 * F5;
      F5 = F3 * F4;
      F5 = F12 - F5;
      F4 = F4 * F5;
      F1 = F2 * F4;
      R6 = DM(66, I5);
      F6 = MAX(F6, F1);
      DM(66, I5) = R6;
.GLOBAL wr_sm_else_646.;
wr_sm_else_646.:
      R1 = DM(66, I5);
      R2 = 0x3eb851ec;                  // 0.36000001430511475
      COMP(F1, F2);
      IF LT JUMP 0x83f024;                   // -> wr_sm_else_648.
      R10 = DM(54, I5);
      R12 = LSHIFT R10 BY 4;
      R10 = DM(52, I5);
      R10 = R10 + R12;
      I1 = R10;
      R0 = DM(1, I1);
      R12 = -0x80000000;
      R0 = R0 OR R12;
      DM(1, I1) = R0;
.GLOBAL wr_sm_else_648.;
wr_sm_else_648.:
      R0 = 0x0;
      DM(55, I5) = R0;
      R8 = DM(54, I5);
      R12 = 0x1;
      R8 = R8 + R12;
      DM(54, I5) = R8;
.GLOBAL wr_sm_fi_642.;
wr_sm_fi_642.:
.GLOBAL wr_sm_fi_634.;
wr_sm_fi_634.:
.GLOBAL wr_sm_fi_626.;
wr_sm_fi_626.:
.GLOBAL wr_sm_fi_610.;
wr_sm_fi_610.:
      JUMP 0x83f036;                         // -> wr_sm_fi_649.
.GLOBAL wr_sm_else_599.;
wr_sm_else_599.:
      R0 = 0x4;
      DM(0, I5) = R0;
.GLOBAL wr_sm_fi_649.;
wr_sm_fi_649.:
.GLOBAL wr_sm_else_598.;
wr_sm_else_598.:
.GLOBAL wr_sm_fi_597.;
wr_sm_fi_597.:
.GLOBAL wr_sm_fi_573.;
wr_sm_fi_573.:
      R0 = DM(0, I5);
      R12 = 0x4;
      COMP(R0, R12);
      IF NE JUMP 0x83f04b;                   // -> wr_sm_else_650.
      R10 = DM(963, I5);
      I1 = R10;
      R0 = 0x1;
      DM(7, I1) = R0;
      R0 = 0x0;
      DM(0, I5) = R0;
.GLOBAL wr_sm_else_650.;
wr_sm_else_650.:
.GLOBAL wr_sm_fi_506.;
wr_sm_fi_506.:
.GLOBAL wr_sm_else_471.;
wr_sm_else_471.:
      R10 = DM(961, I5);
      R0 = 0x0;
      R10 = PASS R10;
      IF EQ JUMP 0x83f05e;                   // -> wr_sm_else_651.
      I1 = R10;
      R1 = DM(7, I1);
      R1 = PASS R1;
      IF EQ JUMP 0x83f05e;                   // -> wr_sm_else_652.
      R0 = DM(4, I1);
.GLOBAL wr_sm_else_652.;
wr_sm_else_652.:
.GLOBAL wr_sm_else_651.;
wr_sm_else_651.:
      R13 = DM(0x2df700);
      R13 = LSHIFT R13 BY 8;
      R12 = -0x6fffeee4;
      R12 = R12 + R13;
      I1 = R12;
      DM(0, I1) = R0;
      R1 = DM(1, I1);
      COMP(R0, R1);
      IF EQ JUMP 0x83f0cb;                   // -> wr_sm_else_653.
      DM(1, I1) = R0;
      R0 = 0x1;
      DM(2, I1) = R0;
      R0 = 0x0;
      DM(4, I1) = R0;
      DM(16, I1) = R0;
      DM(18, I1) = R0;
      DM(55, I1) = R0;
      DM(14, I1) = R0;
      DM(15, I1) = R0;
      DM(20, I1) = R0;
      DM(22, I1) = R0;
      DM(23, I1) = R0;
      DM(24, I1) = R0;
      DM(25, I1) = R0;
      DM(26, I1) = R0;
      DM(27, I1) = R0;
      DM(28, I1) = R0;
      DM(29, I1) = R0;
      DM(30, I1) = R0;
      R0 = 0x3f800000;                  // 1.0
      DM(21, I1) = R0;
      R0 = -0x1;
      DM(35, I1) = R0;
      DM(36, I1) = R0;
      DM(37, I1) = R0;
      DM(38, I1) = R0;
      R0 = -0xf4240;
      DM(47, I1) = R0;
      DM(48, I1) = R0;
      DM(49, I1) = R0;
      DM(50, I1) = R0;
      DM(51, I1) = R0;
      DM(52, I1) = R0;
      DM(53, I1) = R0;
      DM(54, I1) = R0;
      R0 = DM(0x2df700);
      R12 = -0x61c88647;
      R0 = R0 * R12 (SSI);
      R12 = 0x2545f491;
      R0 = R12 + R0;
      DM(17, I1) = R0;
.GLOBAL wr_sm_else_653.;
wr_sm_else_653.:
.GLOBAL wr_sm_else_466.;
wr_sm_else_466.:
      R0 = 0x0;
      DM(28, I2) = R0;                  // fin
      R0 = DM(22, I2);                  // fade
      R0 = PASS R0;
      IF EQ JUMP 0x83f0d9;                   // -> wr_sm_else_654.
      R0 = 0x0;
      DM(0, I2) = R0;                   // on
.GLOBAL wr_sm_else_654.;
wr_sm_else_654.:
      JUMP 0x83fa92;                         // -> wr_sm_fi_655.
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
      IF EQ JUMP 0x83f16d;                   // -> wr_sm_else_656.
      R0 = 0x0;
      DM(22, I2) = R0;                  // fade
      R0 = 0x3f800000;                  // 1.0
      DM(23, I2) = R0;                  // fg
      R7 = DM(7, I2);                   // mode
      R12 = 0x3;
      COMP(R7, R12);
      IF NE JUMP 0x83f11e;                   // -> wr_sm_else_657.
      R4 = DM(2, I2);                   // pos
      F4 = FLOAT R4, R5 = DM(3, I2);
      F4 = F4 + F5;
      R5 = DM(0x2df718);
      R12 = 0x42800000;                 // 64.0
      F5 = F5 * F12;
      F4 = F4 + F5, R6 = DM(5, I2);
      F6 = FLOAT R6;
      COMP(F4, F6);
      IF LT JUMP 0x83f11e;                   // -> wr_sm_else_658.
      R0 = 0x1;
      DM(22, I2) = R0;                  // fade
.GLOBAL wr_sm_else_658.;
wr_sm_else_658.:
.GLOBAL wr_sm_else_657.;
wr_sm_else_657.:
      R7 = PASS R7;
      IF NE JUMP 0x83f13c;                   // -> wr_sm_else_659.
      R4 = DM(2, I2);                   // pos
      F4 = FLOAT R4, R5 = DM(3, I2);
      F4 = F4 + F5;
      R5 = DM(0x2df718);
      R12 = 0x42800000;                 // 64.0
      F5 = F5 * F12;
      F4 = F4 - F5, R6 = DM(12, I2);
      F6 = FLOAT R6;
      COMP(F4, F6);
      IF GE JUMP 0x83f13c;                   // -> wr_sm_else_660.
      R0 = 0x1;
      DM(22, I2) = R0;                  // fade
.GLOBAL wr_sm_else_660.;
wr_sm_else_660.:
.GLOBAL wr_sm_else_659.;
wr_sm_else_659.:
      R0 = DM(0x2df71c);
      R0 = PASS R0;
      IF EQ JUMP 0x83f147;                   // -> wr_sm_else_661.
      R0 = 0x1;
      DM(22, I2) = R0;                  // fade
.GLOBAL wr_sm_else_661.;
wr_sm_else_661.:
      R4 = DM(4, I2);                   // lo
      R0 = DM(7, I2);                   // mode
      R12 = 0x1;
      COMP(R0, R12);
      IF NE JUMP 0x83f153;                   // -> wr_sm_else_662.
      R4 = DM(6, I2);                   // loop
.GLOBAL wr_sm_else_662.;
wr_sm_else_662.:
      R12 = 0x2;
      COMP(R0, R12);
      IF NE JUMP 0x83f15b;                   // -> wr_sm_else_663.
      R4 = DM(6, I2);                   // loop
.GLOBAL wr_sm_else_663.;
wr_sm_else_663.:
      DM(0x2df730) = R4;
      R4 = DM(5, I2);                   // hi
      DM(0x2df734) = R4;
      R0 = DM(0x2df718);
      R12 = 0x3f000000;                 // 0.5
      F0 = F0 * F12;
      DM(0x2df718) = R0;
.GLOBAL wr_sm_else_656.;
wr_sm_else_656.:
      I0 = 0x2e0090;
      R1 = DM(0, I0);
      R0 = DM(0x2df738);
      F0 = F0 * F1, R9 = DM(31, I2);
      R9 = LSHIFT R9 BY 1;
      R9 = PASS R9;
      IF GE JUMP 0x83f183;                   // -> wr_sm_else_664.
      R12 = 0x41000000;                 // 8.0
      F0 = F0 * F12;
.GLOBAL wr_sm_else_664.;
wr_sm_else_664.:
      R9 = DM(31, I2);                  // sla
      R9 = PASS R9;
      IF GE JUMP 0x83f195;                   // -> wr_sm_else_665.
      R12 = 0x8000;
      R9 = R9 AND R12;
      R9 = PASS R9;
      IF EQ JUMP 0x83f195;                   // -> wr_sm_else_666.
      R12 = 0x417d953a;                 // 15.848932266235352
      F0 = F0 * F12;
.GLOBAL wr_sm_else_666.;
wr_sm_else_666.:
.GLOBAL wr_sm_else_665.;
wr_sm_else_665.:
      DM(0x2df748) = R0;
      R0 = 0x40000002;
      DM(0x2e009c) = R0;
      R0 = 0x0;
      R1 = DM(0x2df718);
      R12 = 0x40000000;                 // 2.0
      COMP(F1, F12);
      IF GE JUMP 0x83f1ac;                   // -> wr_sm_else_667.
      R0 = 0x1;
.GLOBAL wr_sm_else_667.;
wr_sm_else_667.:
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
      IF NE JUMP 0x83f6a8;                   // -> wr_sm_else_668.
      R13 = 0x0;
      R0 = DM(0, I2);                   // on
      R0 = PASS R0;
      IF NE JUMP 0x83f1d4;                   // -> wr_sm_else_669.
      R13 = 0x1;
.GLOBAL wr_sm_else_669.;
wr_sm_else_669.:
      R0 = DM(3, I2);                   // frac
      R0 = PASS R0;
      IF GE JUMP 0x83f1dc;                   // -> wr_sm_else_670.
      R13 = 0x1;
.GLOBAL wr_sm_else_670.;
wr_sm_else_670.:
      R12 = 0x3f800000;
      COMP(R0, R12);
      IF LT JUMP 0x83f1e5;                   // -> wr_sm_else_671.
      R13 = 0x1;
.GLOBAL wr_sm_else_671.;
wr_sm_else_671.:
      R0 = DM(0x2df718);
      R0 = PASS R0;
      IF GE JUMP 0x83f1ee;                   // -> wr_sm_else_672.
      R13 = 0x1;
.GLOBAL wr_sm_else_672.;
wr_sm_else_672.:
      R12 = 0x40820000;
      COMP(R0, R12);
      IF LT JUMP 0x83f1f7;                   // -> wr_sm_else_673.
      R13 = 0x1;
.GLOBAL wr_sm_else_673.;
wr_sm_else_673.:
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
      IF LT JUMP 0x83f22f;                   // -> wr_sm_else_674.
      COMP(R9, R14);
      IF GE JUMP 0x83f21b;                   // -> wr_sm_else_675.
      R13 = 0x1;
.GLOBAL wr_sm_else_675.;
wr_sm_else_675.:
      R12 = 0x5;
      R12 = R12 + R9;
      R12 = R12 + R1;
      COMP(R12, R15);
      IF LT JUMP 0x83f225;                   // -> wr_sm_else_676.
      R13 = 0x1;
.GLOBAL wr_sm_else_676.;
wr_sm_else_676.:
      COMP(R12, R10);
      IF LT JUMP 0x83f22b;                   // -> wr_sm_else_677.
      R13 = 0x1;
.GLOBAL wr_sm_else_677.;
wr_sm_else_677.:
      R2 = PASS R9;
      JUMP 0x83f24d;                         // -> wr_sm_fi_678.
.GLOBAL wr_sm_else_674.;
wr_sm_else_674.:
      COMP(R9, R15);
      IF LT JUMP 0x83f235;                   // -> wr_sm_else_679.
      R13 = 0x1;
.GLOBAL wr_sm_else_679.;
wr_sm_else_679.:
      COMP(R9, R10);
      IF LT JUMP 0x83f23b;                   // -> wr_sm_else_680.
      R13 = 0x1;
.GLOBAL wr_sm_else_680.;
wr_sm_else_680.:
      R12 = PASS R9;
      R12 = R12 - R1;
      COMP(R12, R11);
      IF GE JUMP 0x83f243;                   // -> wr_sm_else_681.
      R13 = 0x1;
.GLOBAL wr_sm_else_681.;
wr_sm_else_681.:
      R3 = 0x5;
      R12 = R12 - R3;
      COMP(R12, R14);
      IF GE JUMP 0x83f24c;                   // -> wr_sm_else_682.
      R13 = 0x1;
.GLOBAL wr_sm_else_682.;
wr_sm_else_682.:
      R2 = PASS R12;
.GLOBAL wr_sm_fi_678.;
wr_sm_fi_678.:
      R13 = PASS R13;
      IF EQ JUMP 0x83f2b0;                   // -> wr_sm_else_683.
      R13 = 0x0;
      R0 = DM(0, I2);                   // on
      R0 = PASS R0;
      IF NE JUMP 0x83f25b;                   // -> wr_sm_else_684.
      R13 = 0x1;
.GLOBAL wr_sm_else_684.;
wr_sm_else_684.:
      R0 = DM(3, I2);                   // frac
      R0 = PASS R0;
      IF GE JUMP 0x83f263;                   // -> wr_sm_else_685.
      R13 = 0x1;
.GLOBAL wr_sm_else_685.;
wr_sm_else_685.:
      R12 = 0x3f800000;
      COMP(R0, R12);
      IF LT JUMP 0x83f26c;                   // -> wr_sm_else_686.
      R13 = 0x1;
.GLOBAL wr_sm_else_686.;
wr_sm_else_686.:
      R0 = DM(0x2df718);
      R0 = PASS R0;
      IF GE JUMP 0x83f275;                   // -> wr_sm_else_687.
      R13 = 0x1;
.GLOBAL wr_sm_else_687.;
wr_sm_else_687.:
      R12 = 0x40820000;
      COMP(R0, R12);
      IF LT JUMP 0x83f27e;                   // -> wr_sm_else_688.
      R13 = 0x1;
.GLOBAL wr_sm_else_688.;
wr_sm_else_688.:
      R12 = 0x42800000;                 // 64.0
      F1 = F0 * F12;
      R12 = 0x40000000;                 // 2.0
      F1 = F1 + F12;
      R1 = TRUNC F1, R7 = DM(7, I2);
      R12 = 0x2;
      COMP(R7, R12);
      IF EQ JUMP 0x83f292;                   // -> wr_sm_else_689.
      R13 = 0x1;
.GLOBAL wr_sm_else_689.;
wr_sm_else_689.:
      R2 = DM(2, I2);                   // pos
      R2 = PASS R2;
      IF GE JUMP 0x83f29a;                   // -> wr_sm_else_690.
      R13 = 0x1;
.GLOBAL wr_sm_else_690.;
wr_sm_else_690.:
      R14 = DM(0x2df730);
      R15 = DM(0x2df734);
      COMP(R2, R15);
      IF LT JUMP 0x83f2a6;                   // -> wr_sm_else_691.
      R13 = 0x1;
.GLOBAL wr_sm_else_691.;
wr_sm_else_691.:
      R9 = R15 - R14;
      R12 = 0x10;
      COMP(R9, R12);
      IF GE JUMP 0x83f2b0;                   // -> wr_sm_else_692.
      R13 = 0x1;
.GLOBAL wr_sm_else_692.;
wr_sm_else_692.:
.GLOBAL wr_sm_else_683.;
wr_sm_else_683.:
      R13 = PASS R13;
      IF NE JUMP 0x83f369;                   // -> wr_sm_else_693.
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
.GLOBAL wr_sm_piece_694.;
wr_sm_piece_694.:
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
      LCNTR = R11, DO wr_sm_hwend_695. UNTIL LCE;
      R0 = R4 * R5 (SSI), F4 = DM(I1, M6);
      R0 = R0 AND R6;
      F0 = FLOAT R0 BY R7;
.GLOBAL wr_sm_hwend_695.;
wr_sm_hwend_695.:
      R0 = PASS R0, DM(I0, 2) = R0;
      BIT CLR MODE1 0xA00000;
      NOP;
      R2 = PASS R14;
      R3 = PASS R3;
      IF NE JUMP 0x83f2d6;                   // -> wr_sm_piece_694.
      R9 = DM(2, I2);                   // pos
      R10 = DM(0x2df744);
      R7 = DM(7, I2);                   // mode
      R8 = -0x2;
      R12 = 0x2;
      COMP(R7, R12);
      IF LT JUMP 0x83f314;                   // -> wr_sm_else_696.
      R12 = 0x5;
      R10 = R10 - R12;
      R8 = 0x2;
.GLOBAL wr_sm_else_696.;
wr_sm_else_696.:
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
      I12 = 0x83f334;                        // return address - 1: wr_sm_ret_697. - 1
      JUMP 0x84115c;                         // -> wr_sm_sub_pair_kernel.
.GLOBAL wr_sm_ret_697.;
wr_sm_ret_697.:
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
      IF LT JUMP 0x83f364;                   // -> wr_sm_else_698.
      R15 = DM(5, I2);                  // hi
      R14 = DM(6, I2);                  // loop
      R14 = R15 - R14;
      COMP(R9, R15);
      IF LT JUMP 0x83f364;                   // -> wr_sm_else_699.
.GLOBAL wr_sm_piece_700.;
wr_sm_piece_700.:
      R9 = R9 - R14;
      R12 = 0x0;
      COMP(R9, R15);
      IF LT JUMP 0x83f360;                   // -> wr_sm_else_701.
      R12 = 0x1;
.GLOBAL wr_sm_else_701.;
wr_sm_else_701.:
      R12 = PASS R12;
      IF NE JUMP 0x83f357;                   // -> wr_sm_piece_700.
.GLOBAL wr_sm_else_699.;
wr_sm_else_699.:
.GLOBAL wr_sm_else_698.;
wr_sm_else_698.:
      DM(2, I2) = R9;                   // pos
      JUMP 0x83f453;                         // -> wr_sm_fi_702.
.GLOBAL wr_sm_else_693.;
wr_sm_else_693.:
      I3 = 0x2e5440;
      M3 = 0x0;
      R0 = 0x40;
      DM(0x2df704) = R0;
.GLOBAL wr_sm_loop_703.;
wr_sm_loop_703.:
      R0 = DM(0, I2);                   // on
      R0 = PASS R0;
      IF EQ JUMP 0x83f445;                   // -> wr_sm_else_704.
      R9 = DM(2, I2);                   // pos
      R14 = DM(0x2df730);
      R15 = DM(0x2df734);
      R6 = R15 - R14, R0 = DM(7, I2);
      R12 = 0x2;
      COMP(R0, R12);
      IF GE JUMP 0x83f394;                   // -> wr_sm_else_705.
      R12 = -0x5;
      R9 = R9 + R12;
      COMP(R9, R14);
      IF GE JUMP 0x83f392;                   // -> wr_sm_else_706.
      R9 = R9 + R6;
.GLOBAL wr_sm_else_706.;
wr_sm_else_706.:
      R9 = MAX(R9, R14);
.GLOBAL wr_sm_else_705.;
wr_sm_else_705.:
      R10 = DM(8, I2);                  // base
      I0 = 0x2e5860;
      R11 = 0x6;
.GLOBAL wr_sm_loop_707.;
wr_sm_loop_707.:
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
      IF LT JUMP 0x83f3ba;                   // -> wr_sm_else_708.
      R9 = R9 - R6;
.GLOBAL wr_sm_else_708.;
wr_sm_else_708.:
      R11 = R11 - 1;
      IF NE JUMP 0x83f39b;                   // -> wr_sm_loop_707.
      R10 = DM(3, I2);                  // frac
      R14 = DM(0x2df718);
      R9 = 0x2e5888;
      I0 = R9;
      R8 = 0x2;
      R2 = 0x1;
      I12 = 0x83f3d1;                        // return address - 1: wr_sm_ret_709. - 1
      JUMP 0x84115c;                         // -> wr_sm_sub_pair_kernel.
.GLOBAL wr_sm_ret_709.;
wr_sm_ret_709.:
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
      IF LT JUMP 0x83f419;                   // -> wr_sm_else_710.
      R12 = PASS R9;
      R9 = R12 + R5, R10 = DM(5, I2);
      COMP(R9, R10);
      IF LT JUMP 0x83f414;                   // -> wr_sm_else_711.
      R7 = DM(7, I2);                   // mode
      R12 = 0x2;
      COMP(R7, R12);
      IF NE JUMP 0x83f40d;                   // -> wr_sm_else_712.
      R12 = PASS R9;
      R9 = R12 - R10, R11 = DM(6, I2);
      R12 = PASS R11;
      R9 = R12 + R9;
      R12 = -0x1;
      R12 = R12 + R10;
      R9 = MIN(R9, R12);
      DM(2, I2) = R9;                   // pos
      JUMP 0x83f411;                         // -> wr_sm_fi_713.
.GLOBAL wr_sm_else_712.;
wr_sm_else_712.:
      R0 = 0x0;
      DM(0, I2) = R0;                   // on
.GLOBAL wr_sm_fi_713.;
wr_sm_fi_713.:
      JUMP 0x83f416;                         // -> wr_sm_fi_714.
.GLOBAL wr_sm_else_711.;
wr_sm_else_711.:
      DM(2, I2) = R9;                   // pos
.GLOBAL wr_sm_fi_714.;
wr_sm_fi_714.:
      JUMP 0x83f442;                         // -> wr_sm_fi_715.
.GLOBAL wr_sm_else_710.;
wr_sm_else_710.:
      R12 = PASS R9;
      R9 = R12 - R5, R10 = DM(12, I2);
      COMP(R9, R10);
      IF GE JUMP 0x83f440;                   // -> wr_sm_else_716.
      R7 = DM(7, I2);                   // mode
      R12 = 0x1;
      COMP(R7, R12);
      IF NE JUMP 0x83f439;                   // -> wr_sm_else_717.
      R12 = PASS R10;
      R9 = R12 - R9, R11 = DM(5, I2);
      R12 = -0x1;
      R12 = R12 + R11;
      R9 = R12 - R9;
      R9 = MAX(R9, R10);
      DM(2, I2) = R9;                   // pos
      JUMP 0x83f43d;                         // -> wr_sm_fi_718.
.GLOBAL wr_sm_else_717.;
wr_sm_else_717.:
      R0 = 0x0;
      DM(0, I2) = R0;                   // on
.GLOBAL wr_sm_fi_718.;
wr_sm_fi_718.:
      JUMP 0x83f442;                         // -> wr_sm_fi_719.
.GLOBAL wr_sm_else_716.;
wr_sm_else_716.:
      DM(2, I2) = R9;                   // pos
.GLOBAL wr_sm_fi_719.;
wr_sm_fi_719.:
.GLOBAL wr_sm_fi_715.;
wr_sm_fi_715.:
      JUMP 0x83f449;                         // -> wr_sm_fi_720.
.GLOBAL wr_sm_else_704.;
wr_sm_else_704.:
      R0 = 0x0;
      DM(I3, M6) = F0;
      DM(I3, M6) = F0;
.GLOBAL wr_sm_fi_720.;
wr_sm_fi_720.:
      R0 = DM(0x2df704);
      R0 = R0 - 1;
      DM(0x2df704) = R0;
      IF NE JUMP 0x83f373;                   // -> wr_sm_loop_703.
.GLOBAL wr_sm_fi_702.;
wr_sm_fi_702.:
      I0 = 0x2e5400;
      I1 = 0x2e5640;
      I12 = 0x83f45e;                        // return address - 1: wr_sm_ret_721. - 1
      JUMP 0x8411db;                         // -> wr_sm_sub_pair__before.
.GLOBAL wr_sm_ret_721.;
wr_sm_ret_721.:
      I0 = 0x2e5404;
      I1 = 0x2e5644;
      R12 = I5;
      R13 = 0x1fe04b80;
      R12 = R12 + R13;
      I5 = R12;
      I12 = 0x83f472;                        // return address - 1: wr_sm_ret_722. - 1
      JUMP 0x8411db;                         // -> wr_sm_sub_pair__before.
.GLOBAL wr_sm_ret_722.;
wr_sm_ret_722.:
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
      LCNTR = R6, DO wr_sm_hwend_723. UNTIL LCE;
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
.GLOBAL wr_sm_hwend_723.;
wr_sm_hwend_723.:
      F12 = F3 * F4, F8 = F11 + F12, DM(I3, M3) = F8;
      BIT CLR MODE1 0xA00000;
      NOP;
      R12 = DM(0x2e5860);
      I2 = R12;
      I0 = 0x2e5638;
      I1 = 0x2e5758;
      I12 = 0x83f514;                        // return address - 1: wr_sm_ret_724. - 1
      JUMP 0x8411f8;                         // -> wr_sm_sub_pair__after.
.GLOBAL wr_sm_ret_724.;
wr_sm_ret_724.:
      I0 = 0x2e563c;
      I1 = 0x2e575c;
      R12 = I5;
      R13 = 0x1fe04b80;
      R12 = R12 + R13;
      I5 = R12;
      I12 = 0x83f528;                        // return address - 1: wr_sm_ret_725. - 1
      JUMP 0x8411f8;                         // -> wr_sm_sub_pair__after.
.GLOBAL wr_sm_ret_725.;
wr_sm_ret_725.:
      R9 = DM(0x2df700);
      R5 = LSHIFT R9 BY 5;
      R6 = LSHIFT R9 BY 4;
      R12 = PASS R5;
      R5 = R12 + R6;
      R12 = 0x2dfd80;
      R5 = R12 + R5;
      I5 = R5;
      R12 = 0x83f6a4;                        // return address - 1: wr_sm_split_back_726. - 1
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
      IF EQ JUMP 0x83f560;                   // -> wr_sm_else_727.
      R9 = LSHIFT R9 BY -16;
.GLOBAL wr_sm_else_727.;
wr_sm_else_727.:
      R12 = 0xffff;
      R9 = R9 AND R12;
      R12 = 0xf;
      COMP(R9, R12);
      IF GT JUMP 0x83f5a9;                   // -> wr_sm_else_728.
      R12 = 0x31a880;
      R9 = LSHIFT R9 BY 2;
      R12 = R12 + R9;
      I1 = R12;
      R0 = DM(0, I1);
      R0 = PASS R0;
      IF NE JUMP 0x83f5a9;                   // -> wr_sm_else_729.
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
      IF EQ JUMP 0x83f595;                   // -> wr_sm_else_730.
      R9 = LSHIFT R9 BY -16;
.GLOBAL wr_sm_else_730.;
wr_sm_else_730.:
      R12 = 0xffff;
      R9 = R9 AND R12;
      R8 = 0x1;
      R12 = 0x7;
      R13 = 0xb;
      COMP(R9, R12);
      IF LT JUMP 0x83f5a9;                   // -> wr_sm_else_731.
      COMP(R9, R13);
      IF GT JUMP 0x83f5a9;                   // -> wr_sm_else_732.
      R8 = 0x0;
.GLOBAL wr_sm_else_732.;
wr_sm_else_732.:
.GLOBAL wr_sm_else_731.;
wr_sm_else_731.:
.GLOBAL wr_sm_else_729.;
wr_sm_else_729.:
.GLOBAL wr_sm_else_728.;
wr_sm_else_728.:
      R1 = 0x1;
      R12 = DM(0x2df700);
      R1 = LSHIFT R1 BY R12;
      R0 = DM(0x301c80);
      R2 = R0 AND R1;
      R8 = R8 OR R2;
      R8 = PASS R8;
      IF EQ JUMP 0x83f5e4;                   // -> wr_sm_else_733.
      R0 = R0 OR R1;
      DM(0x301c80) = R0;
      R9 = DM(0x2df700);
      R9 = LSHIFT R9 BY 7;
      R12 = 0x200e8800;
      R12 = R12 + R9;
      I3 = R12;
      R9 = DM(0x2df79c);
      R9 = PASS R9;
      IF EQ JUMP 0x83f5e1;                   // -> wr_sm_else_734.
      R2 = PASS R2;
      IF NE JUMP 0x83f5e1;                   // -> wr_sm_else_735.
      R12 = I4;
      I0 = R12;
      R11 = 0x20;
.GLOBAL wr_sm_loop_736.;
wr_sm_loop_736.:
      R0 = DM(I0, M6);
      DM(I3, M6) = F0;
      R11 = R11 - 1;
      IF NE JUMP 0x83f5db;                   // -> wr_sm_loop_736.
.GLOBAL wr_sm_else_735.;
wr_sm_else_735.:
.GLOBAL wr_sm_else_734.;
wr_sm_else_734.:
      JUMP 0x83f5fa;                         // -> wr_sm_fi_737.
.GLOBAL wr_sm_else_733.;
wr_sm_else_733.:
      R12 = 0x2e5760;
      I0 = R12;
      I3 = R12;
      R10 = 0x3f000000;                 // 0.5
      R9 = 0x20;
.GLOBAL wr_sm_loop_738.;
wr_sm_loop_738.:
      R0 = DM(I0, M6);
      R1 = DM(I0, M6);
      F0 = F0 + F1;
      F0 = F0 * F10;
      DM(I3, M6) = F0;
      DM(I3, M6) = F0;
      R9 = R9 - 1;
      IF NE JUMP 0x83f5f0;                   // -> wr_sm_loop_738.
.GLOBAL wr_sm_fi_737.;
wr_sm_fi_737.:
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
      IF EQ JUMP 0x83f668;                   // -> wr_sm_else_739.
      R9 = DM(22, I2);                  // fade
      R9 = PASS R9;
      IF EQ JUMP 0x83f633;                   // -> wr_sm_else_740.
      R12 = 0x2e5760;
      I0 = R12;
      I3 = R12;
      R10 = DM(23, I2);                 // fg
      R4 = PASS R10;
      R13 = -0x42fbdef8;                // -0.032258063554763794
      R2 = 0x10;
      I12 = 0x83f62c;                        // return address - 1: wr_sm_ret_741. - 1
      JUMP 0x841212;                         // -> wr_sm_sub_pair_ramp.
.GLOBAL wr_sm_ret_741.;
wr_sm_ret_741.:
      R12 = 0x0;                        // 0.0
      F10 = MAX(F10, F12);
      DM(23, I2) = R10;                 // fg
.GLOBAL wr_sm_else_740.;
wr_sm_else_740.:
      R9 = DM(28, I2);                  // fin
      R9 = PASS R9;
      IF EQ JUMP 0x83f655;                   // -> wr_sm_else_742.
      R12 = 0x2e5760;
      I0 = R12;
      I3 = R12;
      R10 = DM(29, I2);                 // fig
      R4 = PASS R10;
      R13 = 0x3d042108;                 // 0.032258063554763794
      R2 = 0x10;
      I12 = 0x83f64d;                        // return address - 1: wr_sm_ret_743. - 1
      JUMP 0x841212;                         // -> wr_sm_sub_pair_ramp.
.GLOBAL wr_sm_ret_743.;
wr_sm_ret_743.:
      R12 = 0x3f800000;                 // 1.0
      F10 = MIN(F10, F12);
      DM(29, I2) = R10;                 // fig
.GLOBAL wr_sm_else_742.;
wr_sm_else_742.:
      R12 = 0x2e5760;
      I0 = R12;
      I3 = R12;
      R9 = DM(0x2df700);
      R9 = LSHIFT R9 BY 7;
      R12 = 0x200e8800;
      R12 = R12 + R9;
      I3 = R12;
.GLOBAL wr_sm_else_739.;
wr_sm_else_739.:
      R9 = DM(0x2df79c);
      R9 = PASS R9;
      IF NE JUMP 0x83f683;                   // -> wr_sm_else_744.
      R12 = 0x20;
      LCNTR = R12, DO wr_sm_hwend_745. UNTIL LCE;
      R0 = DM(I0, M6);
      R1 = DM(I0, M6);
      DM(I4, M6) = F0;
.GLOBAL wr_sm_hwend_745.;
wr_sm_hwend_745.:
      DM(I3, M6) = F1;
      JUMP 0x83f69d;                         // -> wr_sm_fi_746.
.GLOBAL wr_sm_else_744.;
wr_sm_else_744.:
      R2 = 0x20;
      LCNTR = R2, DO wr_sm_hwend_747. UNTIL LCE;
      R0 = DM(I0, M6);
      R12 = DM(0, I4);
      F8 = F0 + F12, F1 = DM(I0, M6);
      R13 = DM(0, I3);
      F9 = F1 + F13;
      DM(I4, M6) = F8;
.GLOBAL wr_sm_hwend_747.;
wr_sm_hwend_747.:
      DM(I3, M6) = F9;
.GLOBAL wr_sm_fi_746.;
wr_sm_fi_746.:
      R12 = DM(0x2df7e8);
      I12 = R12;
      JUMP (M14, I12);
      NOP;
.GLOBAL wr_sm_split_back_726.;
wr_sm_split_back_726.:
      JUMP 0x83fa84;                         // -> wr_sm_fi_748.
.GLOBAL wr_sm_else_668.;
wr_sm_else_668.:
      R13 = 0x0;
      R0 = DM(0, I2);                   // on
      R0 = PASS R0;
      IF NE JUMP 0x83f6b2;                   // -> wr_sm_else_749.
      R13 = 0x1;
.GLOBAL wr_sm_else_749.;
wr_sm_else_749.:
      R0 = DM(3, I2);                   // frac
      R0 = PASS R0;
      IF GE JUMP 0x83f6ba;                   // -> wr_sm_else_750.
      R13 = 0x1;
.GLOBAL wr_sm_else_750.;
wr_sm_else_750.:
      R12 = 0x3f800000;
      COMP(R0, R12);
      IF LT JUMP 0x83f6c3;                   // -> wr_sm_else_751.
      R13 = 0x1;
.GLOBAL wr_sm_else_751.;
wr_sm_else_751.:
      R0 = DM(0x2df718);
      R0 = PASS R0;
      IF GE JUMP 0x83f6cc;                   // -> wr_sm_else_752.
      R13 = 0x1;
.GLOBAL wr_sm_else_752.;
wr_sm_else_752.:
      R12 = 0x412b8000;
      COMP(R0, R12);
      IF LT JUMP 0x83f6d5;                   // -> wr_sm_else_753.
      R13 = 0x1;
.GLOBAL wr_sm_else_753.;
wr_sm_else_753.:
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
      IF LT JUMP 0x83f70d;                   // -> wr_sm_else_754.
      COMP(R9, R14);
      IF GE JUMP 0x83f6f9;                   // -> wr_sm_else_755.
      R13 = 0x1;
.GLOBAL wr_sm_else_755.;
wr_sm_else_755.:
      R12 = 0x5;
      R12 = R12 + R9;
      R12 = R12 + R1;
      COMP(R12, R15);
      IF LT JUMP 0x83f703;                   // -> wr_sm_else_756.
      R13 = 0x1;
.GLOBAL wr_sm_else_756.;
wr_sm_else_756.:
      COMP(R12, R10);
      IF LT JUMP 0x83f709;                   // -> wr_sm_else_757.
      R13 = 0x1;
.GLOBAL wr_sm_else_757.;
wr_sm_else_757.:
      R2 = PASS R9;
      JUMP 0x83f72b;                         // -> wr_sm_fi_758.
.GLOBAL wr_sm_else_754.;
wr_sm_else_754.:
      COMP(R9, R15);
      IF LT JUMP 0x83f713;                   // -> wr_sm_else_759.
      R13 = 0x1;
.GLOBAL wr_sm_else_759.;
wr_sm_else_759.:
      COMP(R9, R10);
      IF LT JUMP 0x83f719;                   // -> wr_sm_else_760.
      R13 = 0x1;
.GLOBAL wr_sm_else_760.;
wr_sm_else_760.:
      R12 = PASS R9;
      R12 = R12 - R1;
      COMP(R12, R11);
      IF GE JUMP 0x83f721;                   // -> wr_sm_else_761.
      R13 = 0x1;
.GLOBAL wr_sm_else_761.;
wr_sm_else_761.:
      R3 = 0x5;
      R12 = R12 - R3;
      COMP(R12, R14);
      IF GE JUMP 0x83f72a;                   // -> wr_sm_else_762.
      R13 = 0x1;
.GLOBAL wr_sm_else_762.;
wr_sm_else_762.:
      R2 = PASS R12;
.GLOBAL wr_sm_fi_758.;
wr_sm_fi_758.:
      R13 = PASS R13;
      IF EQ JUMP 0x83f78e;                   // -> wr_sm_else_763.
      R13 = 0x0;
      R0 = DM(0, I2);                   // on
      R0 = PASS R0;
      IF NE JUMP 0x83f739;                   // -> wr_sm_else_764.
      R13 = 0x1;
.GLOBAL wr_sm_else_764.;
wr_sm_else_764.:
      R0 = DM(3, I2);                   // frac
      R0 = PASS R0;
      IF GE JUMP 0x83f741;                   // -> wr_sm_else_765.
      R13 = 0x1;
.GLOBAL wr_sm_else_765.;
wr_sm_else_765.:
      R12 = 0x3f800000;
      COMP(R0, R12);
      IF LT JUMP 0x83f74a;                   // -> wr_sm_else_766.
      R13 = 0x1;
.GLOBAL wr_sm_else_766.;
wr_sm_else_766.:
      R0 = DM(0x2df718);
      R0 = PASS R0;
      IF GE JUMP 0x83f753;                   // -> wr_sm_else_767.
      R13 = 0x1;
.GLOBAL wr_sm_else_767.;
wr_sm_else_767.:
      R12 = 0x412b8000;
      COMP(R0, R12);
      IF LT JUMP 0x83f75c;                   // -> wr_sm_else_768.
      R13 = 0x1;
.GLOBAL wr_sm_else_768.;
wr_sm_else_768.:
      R12 = 0x42800000;                 // 64.0
      F1 = F0 * F12;
      R12 = 0x40000000;                 // 2.0
      F1 = F1 + F12;
      R1 = TRUNC F1, R7 = DM(7, I2);
      R12 = 0x2;
      COMP(R7, R12);
      IF EQ JUMP 0x83f770;                   // -> wr_sm_else_769.
      R13 = 0x1;
.GLOBAL wr_sm_else_769.;
wr_sm_else_769.:
      R2 = DM(2, I2);                   // pos
      R2 = PASS R2;
      IF GE JUMP 0x83f778;                   // -> wr_sm_else_770.
      R13 = 0x1;
.GLOBAL wr_sm_else_770.;
wr_sm_else_770.:
      R14 = DM(0x2df730);
      R15 = DM(0x2df734);
      COMP(R2, R15);
      IF LT JUMP 0x83f784;                   // -> wr_sm_else_771.
      R13 = 0x1;
.GLOBAL wr_sm_else_771.;
wr_sm_else_771.:
      R9 = R15 - R14;
      R12 = 0x10;
      COMP(R9, R12);
      IF GE JUMP 0x83f78e;                   // -> wr_sm_else_772.
      R13 = 0x1;
.GLOBAL wr_sm_else_772.;
wr_sm_else_772.:
.GLOBAL wr_sm_else_763.;
wr_sm_else_763.:
      R13 = PASS R13;
      IF NE JUMP 0x83f8d8;                   // -> wr_sm_else_773.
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
.GLOBAL wr_sm_piece_774.;
wr_sm_piece_774.:
      R11 = R15 - R2;
      R11 = MIN(R11, R3);
      R3 = R3 - R11, R8 = DM(13, I2);
      R8 = PASS R8;
      IF EQ JUMP 0x83f808;                   // -> wr_sm_else_775.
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
      LCNTR = R12, DO wr_sm_hwend_776. UNTIL LCE;
      R0 = R4 * R5 (SSI), DM(I0, M6) = F9;
      R8 = R4 AND R6, R4 = DM(I1, M6);
      F0 = FLOAT R0 BY R7;
.GLOBAL wr_sm_hwend_776.;
wr_sm_hwend_776.:
      F9 = FLOAT R8 BY R7, DM(I0, M6) = F0;
      DM(I0, M6) = F9;
      R9 = DM(0x2df740);
      I0 = R9;
      DM(-1, I0) = R13;
      R8 = DM(0x2df73c);
      I0 = R8;
      JUMP 0x83f815;                         // -> wr_sm_fi_777.
.GLOBAL wr_sm_else_775.;
wr_sm_else_775.:
      R12 = LSHIFT R2 BY 2;
      R12 = R10 + R12;
      I1 = R12;
.GLOBAL wr_sm_loop_778.;
wr_sm_loop_778.:
      R0 = DM(I1, M6);
      DM(I0, M6) = F0;
      R11 = R11 - 1;
      IF NE JUMP 0x83f80f;                   // -> wr_sm_loop_778.
.GLOBAL wr_sm_fi_777.;
wr_sm_fi_777.:
      R2 = PASS R14;
      R3 = PASS R3;
      IF NE JUMP 0x83f7ac;                   // -> wr_sm_piece_774.
      R9 = DM(2, I2);                   // pos
      R10 = DM(0x2df744);
      R7 = DM(7, I2);                   // mode
      R8 = -0x1;
      R12 = 0x2;
      COMP(R7, R12);
      IF LT JUMP 0x83f82e;                   // -> wr_sm_else_779.
      R12 = 0x5;
      R10 = R10 - R12;
      R8 = 0x1;
.GLOBAL wr_sm_else_779.;
wr_sm_else_779.:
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
      LCNTR = R2, DO wr_sm_hwend_780. UNTIL LCE;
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
.GLOBAL wr_sm_hwend_780.;
wr_sm_hwend_780.:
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
      IF LT JUMP 0x83f8d3;                   // -> wr_sm_else_781.
      R15 = DM(5, I2);                  // hi
      R14 = DM(6, I2);                  // loop
      R14 = R15 - R14;
      COMP(R9, R15);
      IF LT JUMP 0x83f8d3;                   // -> wr_sm_else_782.
.GLOBAL wr_sm_piece_783.;
wr_sm_piece_783.:
      R9 = R9 - R14;
      R12 = 0x0;
      COMP(R9, R15);
      IF LT JUMP 0x83f8cf;                   // -> wr_sm_else_784.
      R12 = 0x1;
.GLOBAL wr_sm_else_784.;
wr_sm_else_784.:
      R12 = PASS R12;
      IF NE JUMP 0x83f8c6;                   // -> wr_sm_piece_783.
.GLOBAL wr_sm_else_782.;
wr_sm_else_782.:
.GLOBAL wr_sm_else_781.;
wr_sm_else_781.:
      DM(2, I2) = R9;                   // pos
      JUMP 0x83f96a;                         // -> wr_sm_fi_785.
.GLOBAL wr_sm_else_773.;
wr_sm_else_773.:
      I0 = 0x2e5420;
      R0 = 0x40;
      DM(0x2df704) = R0;
.GLOBAL wr_sm_loop_786.;
wr_sm_loop_786.:
      R0 = DM(0, I2);                   // on
      R0 = PASS R0;
      IF EQ JUMP 0x83f95d;                   // -> wr_sm_else_787.
      I12 = 0x83f8eb;                        // return address - 1: wr_sm_ret_788. - 1
      JUMP 0x841238;                         // -> wr_sm_sub_tick.
.GLOBAL wr_sm_ret_788.;
wr_sm_ret_788.:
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
      IF LT JUMP 0x83f931;                   // -> wr_sm_else_789.
      R12 = PASS R9;
      R9 = R12 + R5, R10 = DM(5, I2);
      COMP(R9, R10);
      IF LT JUMP 0x83f92c;                   // -> wr_sm_else_790.
      R7 = DM(7, I2);                   // mode
      R12 = 0x2;
      COMP(R7, R12);
      IF NE JUMP 0x83f925;                   // -> wr_sm_else_791.
      R12 = PASS R9;
      R9 = R12 - R10, R11 = DM(6, I2);
      R12 = PASS R11;
      R9 = R12 + R9;
      R12 = -0x1;
      R12 = R12 + R10;
      R9 = MIN(R9, R12);
      DM(2, I2) = R9;                   // pos
      JUMP 0x83f929;                         // -> wr_sm_fi_792.
.GLOBAL wr_sm_else_791.;
wr_sm_else_791.:
      R0 = 0x0;
      DM(0, I2) = R0;                   // on
.GLOBAL wr_sm_fi_792.;
wr_sm_fi_792.:
      JUMP 0x83f92e;                         // -> wr_sm_fi_793.
.GLOBAL wr_sm_else_790.;
wr_sm_else_790.:
      DM(2, I2) = R9;                   // pos
.GLOBAL wr_sm_fi_793.;
wr_sm_fi_793.:
      JUMP 0x83f95a;                         // -> wr_sm_fi_794.
.GLOBAL wr_sm_else_789.;
wr_sm_else_789.:
      R12 = PASS R9;
      R9 = R12 - R5, R10 = DM(12, I2);
      COMP(R9, R10);
      IF GE JUMP 0x83f958;                   // -> wr_sm_else_795.
      R7 = DM(7, I2);                   // mode
      R12 = 0x1;
      COMP(R7, R12);
      IF NE JUMP 0x83f951;                   // -> wr_sm_else_796.
      R12 = PASS R10;
      R9 = R12 - R9, R11 = DM(5, I2);
      R12 = -0x1;
      R12 = R12 + R11;
      R9 = R12 - R9;
      R9 = MAX(R9, R10);
      DM(2, I2) = R9;                   // pos
      JUMP 0x83f955;                         // -> wr_sm_fi_797.
.GLOBAL wr_sm_else_796.;
wr_sm_else_796.:
      R0 = 0x0;
      DM(0, I2) = R0;                   // on
.GLOBAL wr_sm_fi_797.;
wr_sm_fi_797.:
      JUMP 0x83f95a;                         // -> wr_sm_fi_798.
.GLOBAL wr_sm_else_795.;
wr_sm_else_795.:
      DM(2, I2) = R9;                   // pos
.GLOBAL wr_sm_fi_798.;
wr_sm_fi_798.:
.GLOBAL wr_sm_fi_794.;
wr_sm_fi_794.:
      JUMP 0x83f960;                         // -> wr_sm_fi_799.
.GLOBAL wr_sm_else_787.;
wr_sm_else_787.:
      R0 = 0x0;                         // 0.0
      DM(I0, M6) = F0;
.GLOBAL wr_sm_fi_799.;
wr_sm_fi_799.:
      R0 = DM(0x2df704);
      R0 = R0 - 1;
      DM(0x2df704) = R0;
      IF NE JUMP 0x83f8e0;                   // -> wr_sm_loop_786.
.GLOBAL wr_sm_fi_785.;
wr_sm_fi_785.:
      I0 = 0x2e5400;
      I1 = 0x2e5520;
      R12 = I5;
      R13 = 0xc;
      R12 = R12 + R13;
      I3 = R12;
      R13 = 0x4;
.GLOBAL wr_sm_loop_800.;
wr_sm_loop_800.:
      R1 = DM(8, I3);
      R2 = DM(4, I3);
      R0 = DM(I3, M7);
      DM(I0, M6) = F0;
      DM(I0, M6) = F1;
      DM(I1, M6) = F2;
      R13 = R13 - 1;
      IF NE JUMP 0x83f979;                   // -> wr_sm_loop_800.
      R10 = I4;
      R9 = DM(0x2df79c);
      R9 = PASS R9;
      IF EQ JUMP 0x83f991;                   // -> wr_sm_else_801.
      R10 = 0x2e5400;
.GLOBAL wr_sm_else_801.;
wr_sm_else_801.:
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
      LCNTR = R2, DO wr_sm_hwend_802. UNTIL LCE;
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
.GLOBAL wr_sm_hwend_802.;
wr_sm_hwend_802.:
      F14 = F1 * F7, F11 = F11 + F15, DM(I3, M6) = F12;
      M4 = 0x1;
      R12 = 0x83fa6b;                        // return address - 1: wr_sm_tail_back_803. - 1
      DM(0x2df7e8) = R12;
.GLOBAL wr_sm_tail.;
wr_sm_tail.:
      R9 = DM(22, I2);                  // fade
      R9 = PASS R9;
      IF EQ JUMP 0x83fa1a;                   // -> wr_sm_else_804.
      R12 = DM(0x2df744);
      I0 = R12;
      I3 = R12;
      R10 = DM(23, I2);                 // fg
      R4 = PASS R10;
      R13 = -0x42fbdef8;                // -0.032258063554763794
      R2 = 0x10;
      I12 = 0x83fa13;                        // return address - 1: wr_sm_ret_805. - 1
      JUMP 0x84174d;                         // -> wr_sm_sub_ramp.
.GLOBAL wr_sm_ret_805.;
wr_sm_ret_805.:
      R12 = 0x0;                        // 0.0
      F10 = MAX(F10, F12);
      DM(23, I2) = R10;                 // fg
.GLOBAL wr_sm_else_804.;
wr_sm_else_804.:
      R9 = DM(28, I2);                  // fin
      R9 = PASS R9;
      IF EQ JUMP 0x83fa3c;                   // -> wr_sm_else_806.
      R12 = DM(0x2df744);
      I0 = R12;
      I3 = R12;
      R10 = DM(29, I2);                 // fig
      R4 = PASS R10;
      R13 = 0x3d042108;                 // 0.032258063554763794
      R2 = 0x10;
      I12 = 0x83fa34;                        // return address - 1: wr_sm_ret_807. - 1
      JUMP 0x84174d;                         // -> wr_sm_sub_ramp.
.GLOBAL wr_sm_ret_807.;
wr_sm_ret_807.:
      R12 = 0x3f800000;                 // 1.0
      F10 = MIN(F10, F12);
      DM(29, I2) = R10;                 // fig
.GLOBAL wr_sm_else_806.;
wr_sm_else_806.:
      R9 = DM(0x2df79c);
      R9 = PASS R9;
      IF EQ JUMP 0x83fa64;                   // -> wr_sm_else_808.
      I0 = 0x2e5400;
      R12 = I4;
      I3 = R12;
      R2 = 0x10;
      F0 = DM(I0, M4);
      F12 = DM(0, I3);
      LCNTR = R2, DO wr_sm_hwend_809. UNTIL LCE;
      F9 = F0 + F12, F0 = DM(I0, M4);
      DM(I3, M6) = F9;
      F12 = DM(0, I3);
      F9 = F0 + F12, F0 = DM(I0, M4);
      DM(I3, M6) = F9;
.GLOBAL wr_sm_hwend_809.;
wr_sm_hwend_809.:
      F12 = DM(0, I3);
.GLOBAL wr_sm_else_808.;
wr_sm_else_808.:
      R12 = DM(0x2df7e8);
      I12 = R12;
      JUMP (M14, I12);
      NOP;
.GLOBAL wr_sm_tail_back_803.;
wr_sm_tail_back_803.:
      I0 = 0x2e551c;
      I1 = 0x2e55ac;
      R12 = I5;
      I3 = R12;
      R13 = 0x4;
.GLOBAL wr_sm_loop_810.;
wr_sm_loop_810.:
      R1 = DM(I0, M7);
      R0 = DM(I0, M7);
      R2 = DM(I1, M7);
      DM(8, I3) = R1;
      DM(4, I3) = R2;
      DM(I3, M6) = F0;
      R13 = R13 - 1;
      IF NE JUMP 0x83fa78;                   // -> wr_sm_loop_810.
.GLOBAL wr_sm_fi_748.;
wr_sm_fi_748.:
      R0 = 0x0;
      DM(28, I2) = R0;                  // fin
      R0 = DM(22, I2);                  // fade
      R0 = PASS R0;
      IF EQ JUMP 0x83fa92;                   // -> wr_sm_else_811.
      R0 = 0x0;
      DM(0, I2) = R0;                   // on
.GLOBAL wr_sm_else_811.;
wr_sm_else_811.:
.GLOBAL wr_sm_fi_655.;
wr_sm_fi_655.:
      R0 = DM(0x31bcb0);
      R0 = PASS R0;
      IF EQ JUMP 0x83facd;                   // -> wr_sm_else_812.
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
.GLOBAL wr_sm_loop_813.;
wr_sm_loop_813.:
      R0 = DM(0, I4);
      R1 = DM(I0, M6);
      F1 = F1 + F0, R2 = DM(0, I3);
      F2 = F2 + F0;
      DM(I4, M6) = F1;
      DM(I3, M6) = F2;
      R11 = R11 - 1;
      IF NE JUMP 0x83fabb;                   // -> wr_sm_loop_813.
      R0 = 0x0;
      DM(0x31bcb0) = R0;
.GLOBAL wr_sm_else_812.;
wr_sm_else_812.:
      JUMP 0x83fafa;                         // -> wr_sm_fi_814.
.GLOBAL wr_sm_else_228.;
wr_sm_else_228.:
      R0 = DM(0x2df79c);
      R0 = PASS R0;
      IF NE JUMP 0x83fafa;                   // -> wr_sm_else_815.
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
.GLOBAL wr_sm_loop_816.;
wr_sm_loop_816.:
      DM(I4, M6) = F6;
      R0 = DM(0x2df704);
      R0 = R0 - 1;
      DM(0x2df704) = R0;
      IF NE JUMP 0x83faef;                   // -> wr_sm_loop_816.
.GLOBAL wr_sm_else_815.;
wr_sm_else_815.:
.GLOBAL wr_sm_fi_814.;
wr_sm_fi_814.:
      JUMP 0x83fb27;                         // -> wr_sm_fi_817.
.GLOBAL wr_sm_else_217.;
wr_sm_else_217.:
      R0 = DM(0x2df79c);
      R0 = PASS R0;
      IF NE JUMP 0x83fb27;                   // -> wr_sm_else_818.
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
.GLOBAL wr_sm_loop_819.;
wr_sm_loop_819.:
      DM(I4, M6) = F6;
      R0 = DM(0x2df704);
      R0 = R0 - 1;
      DM(0x2df704) = R0;
      IF NE JUMP 0x83fb1c;                   // -> wr_sm_loop_819.
.GLOBAL wr_sm_else_818.;
wr_sm_else_818.:
.GLOBAL wr_sm_fi_817.;
wr_sm_fi_817.:
.GLOBAL wr_sm_else_216.;
wr_sm_else_216.:
      R0 = DM(0x2df7b4);
      R0 = PASS R0;
      IF NE JUMP 0x8402fb;                   // -> wr_sm_else_820.
      R0 = DM(0x2df70c);
      R0 = PASS R0;
      IF EQ JUMP 0x8401c5;                   // -> wr_sm_else_821.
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
      IF NE JUMP 0x83fb99;                   // -> wr_sm_else_822.
      R0 = 0x8;
.GLOBAL wr_sm_else_822.;
wr_sm_else_822.:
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
      IF EQ JUMP 0x83fbc1;                   // -> wr_sm_else_823.
      R4 = LSHIFT R4 BY -16;
.GLOBAL wr_sm_else_823.;
wr_sm_else_823.:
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
      IF EQ JUMP 0x83fbec;                   // -> wr_sm_else_824.
      R4 = LSHIFT R4 BY -16;
.GLOBAL wr_sm_else_824.;
wr_sm_else_824.:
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
      IF NE JUMP 0x8401c5;                   // -> wr_sm_else_825.
      R12 = 0x25c58a;
      R0 = R12 + R10;
      R12 = 0x2;
      R1 = R0 AND R12;
      R12 = -0x4;
      R0 = R0 AND R12;
      I1 = R0;
      R4 = DM(0, I1);
      R1 = PASS R1;
      IF EQ JUMP 0x83fc23;                   // -> wr_sm_else_826.
      R4 = LSHIFT R4 BY -16;
.GLOBAL wr_sm_else_826.;
wr_sm_else_826.:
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
      IF EQ JUMP 0x83fc4d;                   // -> wr_sm_else_827.
      R12 = -0x1;
      R4 = R12 + R4;
      R4 = LSHIFT R4 BY 17;
      R12 = 0x7f00000;
      R4 = R12 + R4;
      DM(0x2df748) = R4;
.GLOBAL wr_sm_else_827.;
wr_sm_else_827.:
      R0 = DM(-0x7bfffffc);
      R4 = DM(0x2df728);
      R12 = -0x1;
      R4 = R12 + R4;
      DM(0x2df728) = R4;
      R12 = 0x7b;
      COMP(R4, R12);
      IF LT JUMP 0x83fc62;                   // -> wr_sm_else_828.
      R0 = 0x90;
.GLOBAL wr_sm_else_828.;
wr_sm_else_828.:
      R4 = DM(0x2df748);
      R4 = PASS R4;
      IF EQ JUMP 0x83fc80;                   // -> wr_sm_else_829.
      R12 = -0x7c000000;
      R4 = R12 + R4;
      I1 = R4;
      R0 = DM(0, I1);
      R12 = 0x42504d53;
      COMP(R0, R12);
      IF NE JUMP 0x83fc7e;                   // -> wr_sm_else_830.
      R0 = DM(1, I1);
      JUMP 0x83fc80;                         // -> wr_sm_fi_831.
.GLOBAL wr_sm_else_830.;
wr_sm_else_830.:
      R0 = -0x1;
.GLOBAL wr_sm_fi_831.;
wr_sm_fi_831.:
.GLOBAL wr_sm_else_829.;
wr_sm_else_829.:
      R4 = DM(0x2df728);
      COMP(R4, R0);
      IF GE JUMP 0x8401c5;                   // -> wr_sm_else_832.
      R4 = DM(0x2df728);
      R4 = PASS R4;
      IF LT JUMP 0x8401c5;                   // -> wr_sm_else_833.
      R4 = DM(0x2df728);
      R13 = 0x0;
      R12 = 0x80;
      COMP(R4, R12);
      IF LT JUMP 0x83fcce;                   // -> wr_sm_else_834.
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
      JUMP 0x83fce5;                         // -> wr_sm_fi_835.
.GLOBAL wr_sm_else_834.;
wr_sm_else_834.:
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
.GLOBAL wr_sm_fi_835.;
wr_sm_fi_835.:
      DM(8, I2) = R5;                   // base
      DM(9, I2) = R6;                   // frames
      DM(10, I2) = R7;                  // rate
      DM(0x2df73c) = R13;
      R13 = 0x0;
      R12 = -0x7c000000;
      R10 = R5 - R12;
      R12 = 0x1000;
      COMP(R10, R12);
      IF GE JUMP 0x83fcfd;                   // -> wr_sm_else_836.
      R13 = 0x1;
.GLOBAL wr_sm_else_836.;
wr_sm_else_836.:
      R12 = 0x19000000;
      COMP(R10, R12);
      IF LT JUMP 0x83fd06;                   // -> wr_sm_else_837.
      R13 = 0x1;
.GLOBAL wr_sm_else_837.;
wr_sm_else_837.:
      R6 = PASS R6;
      IF GT JUMP 0x83fd0c;                   // -> wr_sm_else_838.
      R13 = 0x1;
.GLOBAL wr_sm_else_838.;
wr_sm_else_838.:
      R12 = 0x6400000;
      COMP(R6, R12);
      IF LE JUMP 0x83fd15;                   // -> wr_sm_else_839.
      R13 = 0x1;
.GLOBAL wr_sm_else_839.;
wr_sm_else_839.:
      R11 = LSHIFT R6 BY 1;
      R12 = 0xff;
      R9 = R8 AND R12;
      R9 = PASS R9;
      IF NE JUMP 0x83fd23;                   // -> wr_sm_else_840.
      R11 = LSHIFT R11 BY 1;
.GLOBAL wr_sm_else_840.;
wr_sm_else_840.:
      R12 = 0x2;
      COMP(R9, R12);
      IF NE JUMP 0x83fd2c;                   // -> wr_sm_else_841.
      R11 = LSHIFT R11 BY 1;
.GLOBAL wr_sm_else_841.;
wr_sm_else_841.:
      COMP(R9, R12);
      IF LE JUMP 0x83fd32;                   // -> wr_sm_else_842.
      R13 = 0x1;
.GLOBAL wr_sm_else_842.;
wr_sm_else_842.:
      R11 = R10 + R11;
      R12 = 0x19000000;
      COMP(R11, R12);
      IF LE JUMP 0x83fd3d;                   // -> wr_sm_else_843.
      R13 = 0x1;
.GLOBAL wr_sm_else_843.;
wr_sm_else_843.:
      R13 = PASS R13;
      IF EQ JUMP 0x83fd47;                   // -> wr_sm_else_844.
      R5 = 0x0;
      R6 = 0x0;
      R8 = 0x0;
.GLOBAL wr_sm_else_844.;
wr_sm_else_844.:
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
      IF EQ JUMP 0x83fd7b;                   // -> wr_sm_else_845.
      R4 = DM(0x2df728);
      R5 = LSHIFT R4 BY 9;
      R4 = LSHIFT R4 BY 8;
      R12 = PASS R5;
      R4 = R12 + R4;
      R12 = -0x74020000;
      R9 = R12 + R4;
      R4 = DM(0x2df748);
      R4 = PASS R4;
      IF EQ JUMP 0x83fd7b;                   // -> wr_sm_else_846.
      R12 = -0x7fdd000;
      R4 = R12 + R4;
      R9 = R9 + R4;
.GLOBAL wr_sm_else_846.;
wr_sm_else_846.:
.GLOBAL wr_sm_else_845.;
wr_sm_else_845.:
      R13 = DM(0x2df73c);
      R13 = PASS R13;
      IF EQ JUMP 0x83fd8b;                   // -> wr_sm_else_847.
      R12 = -0x80000000;
      R9 = R13 OR R12;
      R12 = 0x0;
      DM(30, I2) = R12;                 // nsl
.GLOBAL wr_sm_else_847.;
wr_sm_else_847.:
      R12 = LSHIFT R8 BY 14;
      R12 = PASS R12;
      IF GE JUMP 0x83fd96;                   // -> wr_sm_else_848.
      R12 = 0x40000000;
      R9 = R9 OR R12;
.GLOBAL wr_sm_else_848.;
wr_sm_else_848.:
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
      IF NE JUMP 0x83fed3;                   // -> wr_sm_else_849.
      R12 = 0x25c568;
      R0 = R12 + R10;
      R12 = 0x2;
      R1 = R0 AND R12;
      R12 = -0x4;
      R0 = R0 AND R12;
      I1 = R0;
      R4 = DM(0, I1);
      R1 = PASS R1;
      IF EQ JUMP 0x83fdcf;                   // -> wr_sm_else_850.
      R4 = LSHIFT R4 BY -16;
.GLOBAL wr_sm_else_850.;
wr_sm_else_850.:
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
      IF LT JUMP 0x83fdec;                   // -> wr_sm_else_851.
      R12 = 0x1;
      R5 = R12 + R5;
.GLOBAL wr_sm_else_851.;
wr_sm_else_851.:
      R12 = 0x30;
      COMP(R4, R12);
      IF LT JUMP 0x83fdf6;                   // -> wr_sm_else_852.
      R12 = 0x1;
      R5 = R12 + R5;
.GLOBAL wr_sm_else_852.;
wr_sm_else_852.:
      R12 = 0x48;
      COMP(R4, R12);
      IF LT JUMP 0x83fe00;                   // -> wr_sm_else_853.
      R12 = 0x1;
      R5 = R12 + R5;
.GLOBAL wr_sm_else_853.;
wr_sm_else_853.:
      R12 = 0x60;
      COMP(R4, R12);
      IF LT JUMP 0x83fe0a;                   // -> wr_sm_else_854.
      R12 = 0x1;
      R5 = R12 + R5;
.GLOBAL wr_sm_else_854.;
wr_sm_else_854.:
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
      IF EQ JUMP 0x83fe38;                   // -> wr_sm_else_855.
      R4 = LSHIFT R4 BY -16;
.GLOBAL wr_sm_else_855.;
wr_sm_else_855.:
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
      IF NE JUMP 0x83fe51;                   // -> wr_sm_else_856.
      R4 = 0x80;
.GLOBAL wr_sm_else_856.;
wr_sm_else_856.:
      R4 = LSHIFT R4 BY -1;
      R0 = 0x0;
      DM(26, I2) = R0;                  // fixed
      R4 = PASS R4;
      IF NE JUMP 0x83fe7c;                   // -> wr_sm_else_857.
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
      JUMP 0x83fe82;                         // -> wr_sm_fi_858.
.GLOBAL wr_sm_else_857.;
wr_sm_else_857.:
      R4 = MIN(R4, R6);
      R12 = -0x1;
      R4 = R12 + R4;
.GLOBAL wr_sm_fi_858.;
wr_sm_fi_858.:
      R12 = 0x25c592;
      R0 = R12 + R10;
      R12 = 0x2;
      R1 = R0 AND R12;
      R12 = -0x4;
      R0 = R0 AND R12;
      I1 = R0;
      R5 = DM(0, I1);
      R1 = PASS R1;
      IF EQ JUMP 0x83fe99;                   // -> wr_sm_else_859.
      R5 = LSHIFT R5 BY -16;
.GLOBAL wr_sm_else_859.;
wr_sm_else_859.:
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
      JUMP 0x84011e;                         // -> wr_sm_fi_860.
.GLOBAL wr_sm_else_849.;
wr_sm_else_849.:
      R0 = DM(0x2df714);
      R12 = 0x9;
      COMP(R0, R12);
      IF NE JUMP 0x83fee9;                   // -> wr_sm_else_861.
      R4 = 0x0;
      DM(4, I2) = R4;                   // lo
      DM(6, I2) = R4;                   // loop
      R5 = DM(9, I2);                   // frames
      DM(5, I2) = R5;                   // hi
      JUMP 0x84011e;                         // -> wr_sm_fi_862.
.GLOBAL wr_sm_else_861.;
wr_sm_else_861.:
      R0 = DM(0x2df714);
      R12 = 0xd;
      COMP(R0, R12);
      IF NE JUMP 0x84006b;                   // -> wr_sm_else_863.
      R4 = 0x0;
      DM(4, I2) = R4;                   // lo
      DM(6, I2) = R4;                   // loop
      R5 = DM(9, I2);                   // frames
      DM(5, I2) = R5;                   // hi
      R6 = DM(30, I2);                  // nsl
      R6 = PASS R6;
      IF LE JUMP 0x840068;                   // -> wr_sm_else_864.
      R12 = 0x25c58c;
      R0 = R12 + R10;
      R12 = 0x2;
      R1 = R0 AND R12;
      R12 = -0x4;
      R0 = R0 AND R12;
      I1 = R0;
      R4 = DM(0, I1);
      R1 = PASS R1;
      IF EQ JUMP 0x83ff19;                   // -> wr_sm_else_865.
      R4 = LSHIFT R4 BY -16;
.GLOBAL wr_sm_else_865.;
wr_sm_else_865.:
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
      IF NE JUMP 0x83ff32;                   // -> wr_sm_else_866.
      R4 = 0x80;
.GLOBAL wr_sm_else_866.;
wr_sm_else_866.:
      R4 = LSHIFT R4 BY -1;
      R6 = DM(30, I2);                  // nsl
      R4 = PASS R4;
      IF NE JUMP 0x83ff95;                   // -> wr_sm_else_867.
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
      IF GE JUMP 0x83ff84;                   // -> wr_sm_else_868.
      R12 = PASS R4;
      R4 = R12 + R6;
.GLOBAL wr_sm_else_868.;
wr_sm_else_868.:
      COMP(R4, R6);
      IF LT JUMP 0x83ff8b;                   // -> wr_sm_else_869.
      R12 = PASS R4;
      R4 = R12 - R6;
.GLOBAL wr_sm_else_869.;
wr_sm_else_869.:
      COMP(R4, R12);
      IF GE JUMP 0x83ff92;                   // -> wr_sm_else_870.
      R12 = PASS R4;
      R4 = R12 + R6;
.GLOBAL wr_sm_else_870.;
wr_sm_else_870.:
      JUMP 0x83ff9b;                         // -> wr_sm_fi_871.
.GLOBAL wr_sm_else_867.;
wr_sm_else_867.:
      R4 = MIN(R4, R6);
      R12 = -0x1;
      R4 = R12 + R4;
.GLOBAL wr_sm_fi_871.;
wr_sm_fi_871.:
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
      IF EQ JUMP 0x83ffc4;                   // -> wr_sm_else_872.
      R5 = LSHIFT R5 BY -16;
.GLOBAL wr_sm_else_872.;
wr_sm_else_872.:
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
      IF NE JUMP 0x83fff7;                   // -> wr_sm_else_873.
      R7 = LSHIFT R6 BY 1;
.GLOBAL wr_sm_else_873.;
wr_sm_else_873.:
      R12 = 0x3;
      R7 = R12 + R7;
      R12 = -0x4;
      R7 = R7 AND R12, R9 = DM(8, I2);
      R7 = R9 + R7, R9 = DM(31, I2);
      R9 = PASS R9;
      IF EQ JUMP 0x840008;                   // -> wr_sm_else_874.
      R7 = PASS R9;
.GLOBAL wr_sm_else_874.;
wr_sm_else_874.:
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
.GLOBAL wr_sm_else_864.;
wr_sm_else_864.:
      JUMP 0x84011e;                         // -> wr_sm_fi_875.
.GLOBAL wr_sm_else_863.;
wr_sm_else_863.:
      R12 = 0x25c568;
      R0 = R12 + R10;
      R12 = 0x2;
      R1 = R0 AND R12;
      R12 = -0x4;
      R0 = R0 AND R12;
      I1 = R0;
      R4 = DM(0, I1);
      R1 = PASS R1;
      IF EQ JUMP 0x840082;                   // -> wr_sm_else_876.
      R4 = LSHIFT R4 BY -16;
.GLOBAL wr_sm_else_876.;
wr_sm_else_876.:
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
      IF EQ JUMP 0x8400ac;                   // -> wr_sm_else_877.
      R4 = LSHIFT R4 BY -16;
.GLOBAL wr_sm_else_877.;
wr_sm_else_877.:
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
      IF EQ JUMP 0x8400f2;                   // -> wr_sm_else_878.
      R7 = LSHIFT R7 BY -16;
.GLOBAL wr_sm_else_878.;
wr_sm_else_878.:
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
      IF NE JUMP 0x84011e;                   // -> wr_sm_else_879.
      R4 = DM(4, I2);                   // lo
      DM(6, I2) = R4;                   // loop
.GLOBAL wr_sm_else_879.;
wr_sm_else_879.:
.GLOBAL wr_sm_fi_875.;
wr_sm_fi_875.:
.GLOBAL wr_sm_fi_862.;
wr_sm_fi_862.:
.GLOBAL wr_sm_fi_860.;
wr_sm_fi_860.:
      R4 = DM(4, I2);                   // lo
      R5 = DM(5, I2);                   // hi
      COMP(R4, R5);
      IF GE JUMP 0x8401c5;                   // -> wr_sm_else_880.
      R0 = DM(7, I2);                   // mode
      R12 = 0x2;
      COMP(R0, R12);
      IF LT JUMP 0x840135;                   // -> wr_sm_else_881.
      R4 = DM(4, I2);                   // lo
      DM(2, I2) = R4;                   // pos
      JUMP 0x84013d;                         // -> wr_sm_fi_882.
.GLOBAL wr_sm_else_881.;
wr_sm_else_881.:
      R5 = DM(5, I2);                   // hi
      R12 = -0x1;
      R5 = R12 + R5;
      DM(2, I2) = R5;                   // pos
.GLOBAL wr_sm_fi_882.;
wr_sm_fi_882.:
      R4 = DM(4, I2);                   // lo
      DM(12, I2) = R4;                  // low
      R0 = DM(7, I2);                   // mode
      R12 = 0x1;
      COMP(R0, R12);
      IF NE JUMP 0x84014d;                   // -> wr_sm_else_883.
      R4 = DM(6, I2);                   // loop
      DM(12, I2) = R4;                  // low
.GLOBAL wr_sm_else_883.;
wr_sm_else_883.:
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
      IF NE JUMP 0x84017a;                   // -> wr_sm_else_884.
      R0 = 0x1;
      DM(27, I2) = R0;                  // walive
      DM(0x2df7f0) = R0;
      R0 = 0x0;
      DM(0, I2) = R0;                   // on
.GLOBAL wr_sm_else_884.;
wr_sm_else_884.:
      R0 = 0x0;                         // 0.0
      DM(29, I2) = R0;                  // fig
      R0 = 0x1;
      DM(28, I2) = R0;                  // fin
      R0 = DM(0x2df714);
      R12 = 0x8;
      COMP(R0, R12);
      IF NE JUMP 0x8401c5;                   // -> wr_sm_else_885.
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
      IF EQ JUMP 0x8401b1;                   // -> wr_sm_else_886.
      R4 = LSHIFT R4 BY -16;
.GLOBAL wr_sm_else_886.;
wr_sm_else_886.:
      R12 = 0xffff;
      R4 = R4 AND R12;
      R12 = 0x0;
      R4 = MAX(R4, R12);
      R12 = 0x7800;
      R4 = MIN(R4, R12);
      R4 = PASS R4;
      IF NE JUMP 0x8401c5;                   // -> wr_sm_else_887.
      R0 = 0x0;
      DM(28, I2) = R0;                  // fin
.GLOBAL wr_sm_else_887.;
wr_sm_else_887.:
.GLOBAL wr_sm_else_885.;
wr_sm_else_885.:
.GLOBAL wr_sm_else_880.;
wr_sm_else_880.:
.GLOBAL wr_sm_else_833.;
wr_sm_else_833.:
.GLOBAL wr_sm_else_832.;
wr_sm_else_832.:
.GLOBAL wr_sm_else_825.;
wr_sm_else_825.:
.GLOBAL wr_sm_else_821.;
wr_sm_else_821.:
      R0 = DM(0x2df7f0);
      R0 = PASS R0;
      IF EQ JUMP 0x8402f0;                   // -> wr_sm_else_888.
      R0 = 0x0;
      DM(0x2df7f0) = R0;
      I12 = 0x8401d6;                        // return address - 1: wr_sm_ret_889. - 1
      JUMP 0x84030d;                         // -> wr_sm_sub_tempo.
.GLOBAL wr_sm_ret_889.;
wr_sm_ret_889.:
      R9 = DM(0x2df798);
      R7 = DM(19, I2);                  // seg
      R6 = DM(0x2df7a4);
      R7 = PASS R7;
      IF GE JUMP 0x8401f0;                   // -> wr_sm_else_890.
      R7 = 0x0;
      R9 = PASS R9;
      IF GE JUMP 0x8401ed;                   // -> wr_sm_else_891.
      R12 = -0x1;
      R7 = R12 + R6;
.GLOBAL wr_sm_else_891.;
wr_sm_else_891.:
      JUMP 0x8401f3;                         // -> wr_sm_fi_892.
.GLOBAL wr_sm_else_890.;
wr_sm_else_890.:
      R12 = PASS R7;
      R7 = R12 + R9;
.GLOBAL wr_sm_fi_892.;
wr_sm_fi_892.:
      R8 = 0x0;
      COMP(R7, R6);
      IF LT JUMP 0x8401fb;                   // -> wr_sm_else_893.
      R8 = 0x1;
.GLOBAL wr_sm_else_893.;
wr_sm_else_893.:
      R7 = PASS R7;
      IF GE JUMP 0x840201;                   // -> wr_sm_else_894.
      R8 = 0x1;
.GLOBAL wr_sm_else_894.;
wr_sm_else_894.:
      R0 = 0x1;
      DM(0x2df72c) = R0;
      R8 = PASS R8;
      IF EQ JUMP 0x84023c;                   // -> wr_sm_else_895.
      R0 = DM(0x2df724);
      R12 = 0x1;
      COMP(R0, R12);
      IF NE JUMP 0x840220;                   // -> wr_sm_else_896.
      R7 = 0x0;
      R9 = PASS R9;
      IF GE JUMP 0x84021d;                   // -> wr_sm_else_897.
      R12 = -0x1;
      R7 = R12 + R6;
.GLOBAL wr_sm_else_897.;
wr_sm_else_897.:
      JUMP 0x84023c;                         // -> wr_sm_fi_898.
.GLOBAL wr_sm_else_896.;
wr_sm_else_896.:
      R12 = 0x2;
      COMP(R0, R12);
      IF NE JUMP 0x840233;                   // -> wr_sm_else_899.
      R7 = 0x0;
      R9 = PASS R9;
      IF GE JUMP 0x840230;                   // -> wr_sm_else_900.
      R12 = -0x1;
      R7 = R12 + R6;
.GLOBAL wr_sm_else_900.;
wr_sm_else_900.:
      JUMP 0x84023c;                         // -> wr_sm_fi_901.
.GLOBAL wr_sm_else_899.;
wr_sm_else_899.:
      R0 = 0x0;
      DM(0x2df72c) = R0;
      DM(27, I2) = R0;                  // walive
      R7 = 0x0;
.GLOBAL wr_sm_fi_901.;
wr_sm_fi_901.:
.GLOBAL wr_sm_fi_898.;
wr_sm_fi_898.:
.GLOBAL wr_sm_else_895.;
wr_sm_else_895.:
      R0 = DM(0x2df72c);
      R0 = PASS R0;
      IF EQ JUMP 0x8402f0;                   // -> wr_sm_else_902.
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
      IF GE JUMP 0x84028d;                   // -> wr_sm_else_903.
      R12 = -0x1;
      R4 = R12 + R5;
.GLOBAL wr_sm_else_903.;
wr_sm_else_903.:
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
.GLOBAL wr_sm_else_902.;
wr_sm_else_902.:
.GLOBAL wr_sm_else_888.;
wr_sm_else_888.:
      R0 = DM(0x2df71c);
      DM(0x2df79c) = R0;
      R0 = 0x0;
      DM(0x2df71c) = R0;
.GLOBAL wr_sm_else_820.;
wr_sm_else_820.:
      R0 = 0x1;
      DM(0x2df7b4) = R0;
      R0 = DM(0x2df7b8);
      R0 = R0 - 1;
      DM(0x2df7b8) = R0;
      IF NE JUMP 0x83ca1c;                   // -> wr_sm_loop_215.
      JUMP 0xbdd9d1;                         // -> wr_sm_dt2_back.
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
      IF EQ JUMP 0x840333;                   // -> wr_sm_else_926.
      R4 = LSHIFT R4 BY -16;
.GLOBAL wr_sm_else_926.;
wr_sm_else_926.:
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
      IF LT JUMP 0x840350;                   // -> wr_sm_else_927.
      R12 = 0x1;
      R5 = R12 + R5;
.GLOBAL wr_sm_else_927.;
wr_sm_else_927.:
      R12 = 0x26;
      COMP(R4, R12);
      IF LT JUMP 0x84035a;                   // -> wr_sm_else_928.
      R12 = 0x1;
      R5 = R12 + R5;
.GLOBAL wr_sm_else_928.;
wr_sm_else_928.:
      R12 = 0x3f;
      COMP(R4, R12);
      IF LT JUMP 0x840364;                   // -> wr_sm_else_929.
      R12 = 0x1;
      R5 = R12 + R5;
.GLOBAL wr_sm_else_929.;
wr_sm_else_929.:
      R12 = 0x25c56e;
      R0 = R12 + R10;
      R12 = 0x2;
      R1 = R0 AND R12;
      R12 = -0x4;
      R0 = R0 AND R12;
      I1 = R0;
      R6 = DM(0, I1);
      R1 = PASS R1;
      IF EQ JUMP 0x84037b;                   // -> wr_sm_else_930.
      R6 = LSHIFT R6 BY -16;
.GLOBAL wr_sm_else_930.;
wr_sm_else_930.:
      R12 = 0xffff;
      R6 = R6 AND R12, R0 = DM(1, I2);
      R12 = 0x3;
      COMP(R5, R12);
      IF NE JUMP 0x8403a0;                   // -> wr_sm_else_931.
      R12 = 0x9;
      COMP(R0, R12);
      IF EQ JUMP 0x8403a0;                   // -> wr_sm_else_932.
      R12 = 0xff;
      R6 = R6 AND R12;
      R12 = 0xa5;
      COMP(R6, R12);
      IF NE JUMP 0x840398;                   // -> wr_sm_else_933.
      R5 = 0x4;
.GLOBAL wr_sm_else_933.;
wr_sm_else_933.:
      R12 = 0x5b;
      COMP(R6, R12);
      IF NE JUMP 0x8403a0;                   // -> wr_sm_else_934.
      R5 = 0x5;
.GLOBAL wr_sm_else_934.;
wr_sm_else_934.:
.GLOBAL wr_sm_else_932.;
wr_sm_else_932.:
.GLOBAL wr_sm_else_931.;
wr_sm_else_931.:
      DM(0x2df730) = R5;
      R8 = 0x1;
      F8 = FLOAT R8 BY R5;
      R12 = 0x4ea4cb80;                 // 1382400000.0
      F8 = F8 * F12, R11 = DM(31, I2);
      R11 = PASS R11;
      IF GE JUMP 0x8403ba;                   // -> wr_sm_else_935.
      R12 = 0x7fff;
      R11 = R11 AND R12;
      F8 = FLOAT R11;
      R12 = 0x4ca4cb80;                 // 86400000.0
      F8 = F8 * F12;
.GLOBAL wr_sm_else_935.;
wr_sm_else_935.:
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
      IF EQ JUMP 0x8403d3;                   // -> wr_sm_else_936.
      R6 = LSHIFT R6 BY -16;
.GLOBAL wr_sm_else_936.;
wr_sm_else_936.:
      R12 = 0xffff;
      R6 = R6 AND R12;
      R6 = PASS R6;
      IF NE JUMP 0x8403dd;                   // -> wr_sm_else_937.
      R6 = 0x3840;
.GLOBAL wr_sm_else_937.;
wr_sm_else_937.:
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
      IF NE JUMP 0x840421;                   // -> wr_sm_else_938.
      R4 = DM(9, I2);                   // frames
      R5 = 0x0;
.GLOBAL wr_sm_else_938.;
wr_sm_else_938.:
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
      IF EQ JUMP 0x840450;                   // -> wr_sm_else_939.
      R0 = LSHIFT R0 BY -16;
.GLOBAL wr_sm_else_939.;
wr_sm_else_939.:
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
      IF GE JUMP 0x840471;                   // -> wr_sm_else_940.
      R1 = -0x1;
.GLOBAL wr_sm_else_940.;
wr_sm_else_940.:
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
      IF EQ JUMP 0x84049a;                   // -> wr_sm_else_941.
      R4 = LSHIFT R4 BY -16;
.GLOBAL wr_sm_else_941.;
wr_sm_else_941.:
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
      IF LT JUMP 0x8404be;                   // -> wr_sm_else_942.
      R12 = -0x1;
      R5 = R12 + R5;
.GLOBAL wr_sm_else_942.;
wr_sm_else_942.:
      R12 = 0x50;
      COMP(R4, R12);
      IF LT JUMP 0x8404c8;                   // -> wr_sm_else_943.
      R12 = -0x1;
      R5 = R12 + R5;
.GLOBAL wr_sm_else_943.;
wr_sm_else_943.:
      R6 = 0x1;
      R6 = LSHIFT R6 BY R5;
      DM(0x2df7a4) = R6;
      R6 = 0x5265c00;
      R12 = 0x4;
      COMP(R5, R12);
      IF LT JUMP 0x8404db;                   // -> wr_sm_else_944.
      R6 = LSHIFT R6 BY -1;
.GLOBAL wr_sm_else_944.;
wr_sm_else_944.:
      R12 = 0x5;
      COMP(R5, R12);
      IF LT JUMP 0x8404e4;                   // -> wr_sm_else_945.
      R6 = LSHIFT R6 BY -1;
.GLOBAL wr_sm_else_945.;
wr_sm_else_945.:
      R12 = 0x6;
      COMP(R5, R12);
      IF LT JUMP 0x8404ed;                   // -> wr_sm_else_946.
      R6 = LSHIFT R6 BY -1;
.GLOBAL wr_sm_else_946.;
wr_sm_else_946.:
      R12 = 0x7;
      COMP(R5, R12);
      IF LT JUMP 0x8404f6;                   // -> wr_sm_else_947.
      R6 = LSHIFT R6 BY -1;
.GLOBAL wr_sm_else_947.;
wr_sm_else_947.:
      R12 = 0x8;
      COMP(R5, R12);
      IF LT JUMP 0x8404ff;                   // -> wr_sm_else_948.
      R6 = LSHIFT R6 BY -1;
.GLOBAL wr_sm_else_948.;
wr_sm_else_948.:
      DM(0x2df7ac) = R6;
      R6 = DM(0x2df7a8);
      R6 = LSHIFT R6 BY 4;
      R4 = DM(0x2df730);
      R12 = 0x1;
      COMP(R4, R12);
      IF LT JUMP 0x840514;                   // -> wr_sm_else_949.
      R6 = LSHIFT R6 BY -1;
.GLOBAL wr_sm_else_949.;
wr_sm_else_949.:
      R12 = 0x2;
      COMP(R4, R12);
      IF LT JUMP 0x84051d;                   // -> wr_sm_else_950.
      R6 = LSHIFT R6 BY -1;
.GLOBAL wr_sm_else_950.;
wr_sm_else_950.:
      R12 = 0x3;
      COMP(R4, R12);
      IF LT JUMP 0x840526;                   // -> wr_sm_else_951.
      R6 = LSHIFT R6 BY -1;
.GLOBAL wr_sm_else_951.;
wr_sm_else_951.:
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
      IF EQ JUMP 0x84054f;                   // -> wr_sm_else_952.
      R4 = LSHIFT R4 BY -16;
.GLOBAL wr_sm_else_952.;
wr_sm_else_952.:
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
      IF EQ JUMP 0x8405b6;                   // -> wr_sm_else_953.
      R8 = LSHIFT R8 BY -16;
.GLOBAL wr_sm_else_953.;
wr_sm_else_953.:
      R12 = 0xffff;
      R8 = R8 AND R12;
      R5 = 0x0;
      R6 = 0x45000000;                  // 2048.0
      R7 = 0x44800000;                  // 1024.0
      R9 = 0x3a800000;                  // 0.0009765625
      R12 = 0x25b;
      COMP(R8, R12);
      IF NE JUMP 0x8405d4;                   // -> wr_sm_else_954.
      R6 = 0x45200000;                  // 2560.0
      R7 = 0x45000000;                  // 2048.0
      R9 = 0x3a000000;                  // 0.00048828125
.GLOBAL wr_sm_else_954.;
wr_sm_else_954.:
      R12 = 0x15b;
      COMP(R8, R12);
      IF NE JUMP 0x8405dc;                   // -> wr_sm_else_955.
      R5 = 0x1;
.GLOBAL wr_sm_else_955.;
wr_sm_else_955.:
      R12 = 0x35b;
      COMP(R8, R12);
      IF NE JUMP 0x8405e4;                   // -> wr_sm_else_956.
      R5 = 0x2;
.GLOBAL wr_sm_else_956.;
wr_sm_else_956.:
      R12 = 0x45b;
      COMP(R8, R12);
      IF NE JUMP 0x8405ec;                   // -> wr_sm_else_957.
      R5 = 0x3;
.GLOBAL wr_sm_else_957.;
wr_sm_else_957.:
      R5 = PASS R5;
      IF NE JUMP 0x8405f5;                   // -> wr_sm_else_958.
      R0 = -0x40800000;                 // -1.0
      DM(20, I2) = R0;                  // wacc
.GLOBAL wr_sm_else_958.;
wr_sm_else_958.:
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
      IF EQ JUMP 0x840625;                   // -> wr_sm_else_959.
      F0 = FLOAT R9;
      R12 = DM(0x2e606c);
      F0 = F0 * F12;
      R0 = TRUNC F0;
      R0 = R0 * R1 (SSI);
      R9 = R9 - R0;
      R9 = PASS R9;
      IF GE JUMP 0x84061d;                   // -> wr_sm_else_960.
      R9 = R9 + R1;
.GLOBAL wr_sm_else_960.;
wr_sm_else_960.:
      COMP(R9, R1);
      IF LT JUMP 0x840622;                   // -> wr_sm_else_961.
      R9 = R9 - R1;
.GLOBAL wr_sm_else_961.;
wr_sm_else_961.:
      JUMP 0x84062f;                         // -> wr_sm_fi_962.
.GLOBAL wr_sm_else_959.;
wr_sm_else_959.:
      R12 = DM(0x2e6054);
      R9 = MAX(R9, R12);
      R12 = DM(0x2e6048);
      R9 = MIN(R9, R12);
.GLOBAL wr_sm_fi_962.;
wr_sm_fi_962.:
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
      IF NE JUMP 0x84068a;                   // -> wr_sm_else_963.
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
      IF LT JUMP 0x840668;                   // -> wr_sm_else_964.
      R0 = 0x1;
      DM(22, I2) = R0;                  // fade
.GLOBAL wr_sm_else_964.;
wr_sm_else_964.:
      R0 = DM(16, I2);                  // gp0
      F3 = F8 + F0;
      R0 = DM(0x2e605c);
      F0 = F0 * F2;
      F3 = F3 + F0;
      COMP(F3, F6);
      IF LT JUMP 0x840679;                   // -> wr_sm_else_965.
      R0 = 0x1;
      DM(22, I2) = R0;                  // fade
.GLOBAL wr_sm_else_965.;
wr_sm_else_965.:
      R4 = DM(0x2e6080);
      F2 = F4 + F2;
      F3 = F1 * F2;
      F3 = F3 + F8;
      COMP(F3, F6);
      IF LT JUMP 0x84068a;                   // -> wr_sm_else_966.
      R0 = 0x1;
      DM(0x2e6070) = R0;
.GLOBAL wr_sm_else_966.;
wr_sm_else_966.:
.GLOBAL wr_sm_else_963.;
wr_sm_else_963.:
      JUMP (M14, I12);
.GLOBAL wr_sm_sub_st_hits_attacks.;
wr_sm_sub_st_hits_attacks.:
      R0 = DM(20, I2);                  // wacc
      F0 = PASS F0;
      IF GE JUMP 0x840705;                   // -> wr_sm_else_967.
      R1 = 0x4e6e6b28;                  // 1000000000.0
      DM(14, I2) = R1;                  // spos
      DM(11, I2) = R1;                  // last
      R1 = 0x0;                         // 0.0
      DM(17, I2) = R1;                  // ph1
      DM(18, I2) = R1;                  // gp1
      DM(20, I2) = R1;                  // wacc
      R13 = DM(0x2df700);
      R13 = LSHIFT R13 BY 8;
      R12 = -0x6fffeee4;
      R12 = R12 + R13;
      I1 = R12;
      R0 = 0x1;
      DM(2, I1) = R0;
      R0 = 0x0;
      DM(4, I1) = R0;
      DM(16, I1) = R0;
      DM(18, I1) = R0;
      DM(55, I1) = R0;
      DM(14, I1) = R0;
      DM(15, I1) = R0;
      DM(20, I1) = R0;
      DM(22, I1) = R0;
      DM(23, I1) = R0;
      DM(24, I1) = R0;
      DM(25, I1) = R0;
      DM(26, I1) = R0;
      DM(27, I1) = R0;
      DM(28, I1) = R0;
      DM(29, I1) = R0;
      DM(30, I1) = R0;
      R0 = 0x3f800000;                  // 1.0
      DM(21, I1) = R0;
      R0 = -0x1;
      DM(35, I1) = R0;
      DM(36, I1) = R0;
      DM(37, I1) = R0;
      DM(38, I1) = R0;
      R0 = -0xf4240;
      DM(47, I1) = R0;
      DM(48, I1) = R0;
      DM(49, I1) = R0;
      DM(50, I1) = R0;
      DM(51, I1) = R0;
      DM(52, I1) = R0;
      DM(53, I1) = R0;
      DM(54, I1) = R0;
      R0 = DM(0x2df700);
      R12 = -0x61c88647;
      R0 = R0 * R12 (SSI);
      R12 = 0x2545f491;
      R0 = R12 + R0;
      DM(17, I1) = R0;
.GLOBAL wr_sm_else_967.;
wr_sm_else_967.:
      R0 = DM(16, I2);                  // gp0
      R1 = DM(0x2e6064);
      F0 = F0 + F1;
      R9 = TRUNC F0;
      R0 = DM(0x2e6060);
      R9 = R9 + R0;
      R13 = DM(0x2df700);
      R13 = LSHIFT R13 BY 8;
      R12 = -0x6fffeee4;
      R12 = R12 + R13;
      I1 = R12;
      R0 = DM(3, I1);
      DM(3, I1) = R9;
      R1 = 0x1;
      COMP(R9, R0);
      IF GE JUMP 0x840729;                   // -> wr_sm_else_968.
      DM(2, I1) = R1;
.GLOBAL wr_sm_else_968.;
wr_sm_else_968.:
      R0 = DM(2, I1);
      R0 = PASS R0;
      IF NE JUMP 0x840733;                   // -> wr_sm_else_969.
      R0 = 0x1;
      DM(2, I1) = R0;
.GLOBAL wr_sm_else_969.;
wr_sm_else_969.:
      R5 = DM(11, I2);                  // last
      R6 = 0x4cbebc20;                  // 100000000.0
      COMP(F5, F6);
      IF LE JUMP 0x8407b8;                   // -> wr_sm_else_970.
      R10 = 0x0;
      R4 = DM(14, I2);                  // spos
      R6 = 0x4cbebc20;                  // 100000000.0
      COMP(F4, F6);
      IF GE JUMP 0x840749;                   // -> wr_sm_else_971.
      R10 = TRUNC F4;
.GLOBAL wr_sm_else_971.;
wr_sm_else_971.:
      R11 = DM(0, I1);
      I0 = R11;
      R13 = DM(1, I0);
      R11 = DM(3, I0);
      R14 = DM(4, I2);                  // lo
      R12 = 0x48;
      R14 = R12 - R14;
      R14 = R14 - R9;
      R15 = 0x0;
      R8 = 0x8;
.GLOBAL wr_sm_loop_972.;
wr_sm_loop_972.:
      R0 = DM(2, I1);
      R15 = PASS R15;
      IF NE JUMP 0x840780;                   // -> wr_sm_else_973.
      COMP(R0, R13);
      IF GE JUMP 0x840780;                   // -> wr_sm_else_974.
      R12 = LSHIFT R0 BY 4;
      R12 = R12 + R11;
      I0 = R12;
      R2 = DM(0, I0);
      R2 = R14 + R2;
      COMP(R2, R10);
      IF LE JUMP 0x840776;                   // -> wr_sm_else_975.
      R15 = 0x1;
.GLOBAL wr_sm_else_975.;
wr_sm_else_975.:
      R15 = PASS R15;
      IF NE JUMP 0x840780;                   // -> wr_sm_else_976.
      R12 = 0x1;
      R0 = R12 + R0;
      DM(2, I1) = R0;
.GLOBAL wr_sm_else_976.;
wr_sm_else_976.:
.GLOBAL wr_sm_else_974.;
wr_sm_else_974.:
.GLOBAL wr_sm_else_973.;
wr_sm_else_973.:
      R8 = R8 - 1;
      IF NE JUMP 0x84075c;                   // -> wr_sm_loop_972.
      R15 = PASS R15;
      IF EQ JUMP 0x8407b8;                   // -> wr_sm_else_977.
      R0 = DM(2, I1);
      R12 = 0x1;
      R0 = R12 + R0;
      F2 = FLOAT R2, DM(2, I1) = R0;
      R4 = DM(14, I2);                  // spos
      R6 = 0x4cbebc20;                  // 100000000.0
      COMP(F4, F6);
      IF LE JUMP 0x8407b6;                   // -> wr_sm_else_978.
      DM(14, I2) = R2;                  // spos
      R0 = 0x0;
      DM(19, I2) = R0;                  // seg
      R0 = DM(0x2df700);
      R12 = 0x1;
      R0 = R12 + R0;
      R1 = DM(0x200a17c0);
      COMP(R0, R1);
      IF NE JUMP 0x8407b3;                   // -> wr_sm_else_979.
      R0 = 0x0;
      DM(0x200a17c0) = R0;
.GLOBAL wr_sm_else_979.;
wr_sm_else_979.:
      JUMP 0x8407b8;                         // -> wr_sm_fi_980.
.GLOBAL wr_sm_else_978.;
wr_sm_else_978.:
      DM(11, I2) = R2;                  // last
.GLOBAL wr_sm_fi_980.;
wr_sm_fi_980.:
.GLOBAL wr_sm_else_977.;
wr_sm_else_977.:
.GLOBAL wr_sm_else_970.;
wr_sm_else_970.:
      R15 = 0x0;
      JUMP (M14, I12);
.GLOBAL wr_sm_sub_st_scan_at.;
wr_sm_sub_st_scan_at.:
      R0 = DM(20, I2);                  // wacc
      F0 = PASS F0;
      IF GE JUMP 0x8407d0;                   // -> wr_sm_else_981.
      R1 = 0x4e6e6b28;                  // 1000000000.0
      DM(14, I2) = R1;                  // spos
      DM(11, I2) = R1;                  // last
      DM(17, I2) = R0;                  // ph1
      R1 = 0x0;                         // 0.0
      DM(18, I2) = R1;                  // gp1
.GLOBAL wr_sm_else_981.;
wr_sm_else_981.:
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
      IF LE JUMP 0x8407f4;                   // -> wr_sm_else_982.
      R10 = 0x8;
.GLOBAL wr_sm_else_982.;
wr_sm_else_982.:
      DM(0x2e6088) = R10;
      R12 = 0x45800000;                 // 4096.0
      R6 = 0x4cbebc20;                  // 100000000.0
      COMP(F4, F12);
      IF GT JUMP 0x840807;                   // -> wr_sm_else_983.
      COMP(F5, F6);
      IF LE JUMP 0x840807;                   // -> wr_sm_else_984.
      R15 = 0x20;
.GLOBAL wr_sm_else_984.;
wr_sm_else_984.:
.GLOBAL wr_sm_else_983.;
wr_sm_else_983.:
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
      LCNTR = R8, DO wr_sm_hwend_985. UNTIL LCE;
      COMP(R9, R2);
      IF GE R9 = R9 - R3;
      R12 = MIN(R9, R6);
      R12 = R12 * R5 (SSI);
      R12 = R12 + R7;
.GLOBAL wr_sm_hwend_985.;
wr_sm_hwend_985.:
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
      IF NE JUMP 0x8408dd;                   // -> wr_sm_else_986.
      LCNTR = R13, DO wr_sm_hwend_987. UNTIL LCE;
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
.GLOBAL wr_sm_hwend_987.;
wr_sm_hwend_987.:
      R12 = PASS R12, DM(I0, M3) = R11;
      JUMP 0x840910;                         // -> wr_sm_fi_988.
.GLOBAL wr_sm_else_986.;
wr_sm_else_986.:
      LCNTR = R13, DO wr_sm_hwend_989. UNTIL LCE;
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
.GLOBAL wr_sm_hwend_989.;
wr_sm_hwend_989.:
      R12 = PASS R12, DM(I0, M3) = R11;
.GLOBAL wr_sm_fi_988.;
wr_sm_fi_988.:
      JUMP (M14, I12);
.GLOBAL wr_sm_sub_floats.;
wr_sm_sub_floats.:
      R5 = 0x10000;
      R6 = -0x10000;
      R7 = -0x1f;
      R8 = LSHIFT R15 BY -1;
      R0 = DM(13, I2);                  // fmt
      R0 = PASS R0;
      IF EQ JUMP 0x840980;                   // -> wr_sm_else_990.
      R12 = 0x2;
      COMP(R0, R12);
      IF NE JUMP 0x84095a;                   // -> wr_sm_else_991.
      R7 = -0x20;
      S5 = R5;
      S6 = R6;
      S7 = R7;
      S8 = R8;
      I0 = R14;
      I3 = R14;
      BIT SET MODE1 0xA00000;
      NOP;
      LCNTR = R8, DO wr_sm_hwend_992. UNTIL LCE;
      R1 = PASS R1, R0 = DM(I0, 2);
      R2 = R0 * R5 (SSI);
      R3 = R0 AND R6;
      F2 = FLOAT R2 BY R7;
      F3 = FLOAT R3 BY R7;
      F2 = F2 + F3;
.GLOBAL wr_sm_hwend_992.;
wr_sm_hwend_992.:
      R2 = PASS R2, DM(I3, 2) = R2;
      BIT CLR MODE1 0xA00000;
      NOP;
      JUMP 0x84097d;                         // -> wr_sm_fi_993.
.GLOBAL wr_sm_else_991.;
wr_sm_else_991.:
      S5 = R5;
      S6 = R6;
      S7 = R7;
      S8 = R8;
      I0 = R14;
      I3 = R14;
      BIT SET MODE1 0xA00000;
      NOP;
      LCNTR = R8, DO wr_sm_hwend_994. UNTIL LCE;
      R1 = PASS R1, R0 = DM(I0, 2);
      R2 = R0 * R5 (SSI);
      F2 = FLOAT R2 BY R7;
.GLOBAL wr_sm_hwend_994.;
wr_sm_hwend_994.:
      R2 = PASS R2, DM(I3, 2) = R2;
      BIT CLR MODE1 0xA00000;
      NOP;
.GLOBAL wr_sm_fi_993.;
wr_sm_fi_993.:
      JUMP 0x840980;                         // -> wr_sm_fi_995.
.GLOBAL wr_sm_else_990.;
wr_sm_else_990.:
.GLOBAL wr_sm_fi_995.;
wr_sm_fi_995.:
      JUMP (M14, I12);
.GLOBAL wr_sm_sub_st_beats.;
wr_sm_sub_st_beats.:
      R15 = PASS R15;
      IF EQ JUMP 0x840a60;                   // -> wr_sm_else_996.
      I0 = R14;
      R5 = 0x0;                         // 0.0
      R6 = 0x0;                         // 0.0
      R1 = DM(I0, M6);
      R12 = 0x1f;
      LCNTR = R12, DO wr_sm_hwend_997. UNTIL LCE;
      R0 = DM(I0, M6);
      F2 = F0 - F1;
      F2 = ABS F2;
      F5 = MAX(F5, F2);
      F3 = ABS F0;
      F6 = MAX(F6, F3);
.GLOBAL wr_sm_hwend_997.;
wr_sm_hwend_997.:
      F1 = PASS F0;
      R7 = DM(20, I2);                  // wacc
      R8 = DM(21, I2);                  // rel
      F7 = PASS F7;
      IF GE JUMP 0x8409b4;                   // -> wr_sm_else_998.
      F7 = PASS F5;
      F8 = PASS F6;
.GLOBAL wr_sm_else_998.;
wr_sm_else_998.:
      R15 = 0x0;
      R12 = 0x40000000;                 // 2.0
      F9 = F8 * F12;
      R12 = 0x3ca3d70a;                 // 0.019999999552965164
      F9 = F9 + F12;
      COMP(F6, F9);
      IF LE JUMP 0x8409c9;                   // -> wr_sm_else_999.
      R15 = 0x1;
      R3 = 0x0;                         // 0.0
      F4 = PASS F6;
.GLOBAL wr_sm_else_999.;
wr_sm_else_999.:
      R12 = 0x40000000;                 // 2.0
      F9 = F7 * F12;
      R12 = 0x3c23d70a;                 // 0.009999999776482582
      F9 = F9 + F12;
      COMP(F5, F9);
      IF LE JUMP 0x8409dd;                   // -> wr_sm_else_1000.
      R15 = 0x1;
      R3 = 0x3f800000;                  // 1.0
      F4 = PASS F5;
.GLOBAL wr_sm_else_1000.;
wr_sm_else_1000.:
      R9 = DM(14, I2);                  // spos
      R12 = 0x4cbebc20;                 // 100000000.0
      COMP(F9, F12);
      IF LE JUMP 0x8409e8;                   // -> wr_sm_else_1001.
      R9 = DM(17, I2);                  // ph1
.GLOBAL wr_sm_else_1001.;
wr_sm_else_1001.:
      R11 = DM(18, I2);                 // gp1
      F9 = F11 - F9;
      R12 = 0x45160000;                 // 2400.0
      COMP(F9, F12);
      IF GT JUMP 0x8409f5;                   // -> wr_sm_else_1002.
      R15 = 0x0;
.GLOBAL wr_sm_else_1002.;
wr_sm_else_1002.:
      R10 = DM(0x2e6088);
      F10 = FLOAT R10;
      R12 = 0x7c;
      R14 = R14 + R12;
      I0 = R14;
      R14 = 0x0;
      R15 = PASS R15;
      IF EQ JUMP 0x840a49;                   // -> wr_sm_else_1003.
      R12 = 0x3e99999a;                 // 0.30000001192092896
      F4 = F4 * F12;
      R9 = 0x41f80000;                  // 31.0
      F13 = PASS F9;
      R15 = 0x3f800000;                 // 1.0
      R1 = PASS R1, R0 = DM(I0, -1);
      R12 = 0x1f;
      LCNTR = R12, DO wr_sm_hwend_1004. UNTIL LCE;
      R2 = PASS R2, R1 = DM(I0, -1);
      F2 = F1 * F3;
      F2 = F0 - F2;
      F2 = ABS F2;
      F2 = F2 - F4;
      IF GT F13 = PASS F9;
      F0 = PASS F1;
.GLOBAL wr_sm_hwend_1004.;
wr_sm_hwend_1004.:
      F9 = F9 - F15;
      F13 = F13 * F10;
      F13 = F13 + F11;
      R12 = 0x41c00000;                 // 24.0
      F13 = F13 - F12, R0 = DM(14, I2);
      R12 = 0x4cbebc20;                 // 100000000.0
      COMP(F0, F12);
      IF LE JUMP 0x840a47;                   // -> wr_sm_else_1005.
      DM(14, I2) = R13;                 // spos
      R14 = 0x1;
      JUMP 0x840a49;                         // -> wr_sm_fi_1006.
.GLOBAL wr_sm_else_1005.;
wr_sm_else_1005.:
      DM(11, I2) = R13;                 // last
.GLOBAL wr_sm_fi_1006.;
wr_sm_fi_1006.:
.GLOBAL wr_sm_else_1003.;
wr_sm_else_1003.:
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
      JUMP 0x840a62;                         // -> wr_sm_fi_1007.
.GLOBAL wr_sm_else_996.;
wr_sm_else_996.:
      R14 = 0x0;
.GLOBAL wr_sm_fi_1007.;
wr_sm_fi_1007.:
      R4 = DM(14, I2);                  // spos
      F4 = PASS F4;
      IF GT JUMP 0x840a76;                   // -> wr_sm_else_1008.
      DM(17, I2) = R4;                  // ph1
      R4 = DM(11, I2);                  // last
      DM(14, I2) = R4;                  // spos
      R1 = 0x4e6e6b28;                  // 1000000000.0
      DM(11, I2) = R1;                  // last
      R14 = 0x1;
.GLOBAL wr_sm_else_1008.;
wr_sm_else_1008.:
      R15 = 0x0;
      R7 = DM(0x2e605c);
      R12 = 0x43200000;                 // 160.0
      F5 = F7 * F12;
      R12 = 0x42400000;                 // 48.0
      F6 = F7 * F12, R0 = DM(24, I2);
      R0 = PASS R0;
      IF NE JUMP 0x840ad2;                   // -> wr_sm_else_1009.
      COMP(F4, F5);
      IF GE JUMP 0x840ad2;                   // -> wr_sm_else_1010.
      COMP(F4, F6);
      IF LT JUMP 0x840ad2;                   // -> wr_sm_else_1011.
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
      IF GE JUMP 0x840ac3;                   // -> wr_sm_else_1012.
      R13 = 0x3d000000;                 // 0.03125
.GLOBAL wr_sm_else_1012.;
wr_sm_else_1012.:
      R0 = MAX(R8, R1);
      R1 = R1 - R8;
      R0 = MAX(R0, R1);
      R12 = 0x1;
      COMP(R0, R12);
      IF LE JUMP 0x840ad2;                   // -> wr_sm_else_1013.
      R15 = 0x1;
      R14 = 0x1;
.GLOBAL wr_sm_else_1013.;
wr_sm_else_1013.:
.GLOBAL wr_sm_else_1011.;
wr_sm_else_1011.:
.GLOBAL wr_sm_else_1010.;
wr_sm_else_1010.:
.GLOBAL wr_sm_else_1009.;
wr_sm_else_1009.:
      R14 = PASS R14;
      IF EQ JUMP 0x840aed;                   // -> wr_sm_else_1014.
      R0 = 0x0;
      DM(19, I2) = R0;                  // seg
      R0 = DM(0x2df700);
      R12 = 0x1;
      R0 = R12 + R0;
      R1 = DM(0x200a17c0);
      COMP(R0, R1);
      IF NE JUMP 0x840aed;                   // -> wr_sm_else_1015.
      R0 = 0x0;
      DM(0x200a17c0) = R0;
.GLOBAL wr_sm_else_1015.;
wr_sm_else_1015.:
.GLOBAL wr_sm_else_1014.;
wr_sm_else_1014.:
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
      IF LE JUMP 0x840b50;                   // -> wr_sm_else_1016.
      COMP(F4, F7);
      IF LT JUMP 0x840b50;                   // -> wr_sm_else_1017.
      R1 = PASS R1;
      IF NE JUMP 0x840b50;                   // -> wr_sm_else_1018.
      R5 = DM(0x2e6070);
      R6 = DM(0x2e607c);
      COMP(F4, F6);
      IF LT JUMP 0x840b1a;                   // -> wr_sm_else_1019.
      R5 = 0x1;
.GLOBAL wr_sm_else_1019.;
wr_sm_else_1019.:
      R0 = DM(0x2e6078);
      R0 = PASS R0;
      IF EQ JUMP 0x840b4a;                   // -> wr_sm_else_1020.
      R4 = DM(14, I2);                  // spos
      R0 = DM(16, I2);                  // gp0
      F0 = F0 + F4;
      R7 = DM(0x2e6080);
      R12 = 0x42800000;                 // 64.0
      F1 = F7 + F12;
      R6 = DM(0x2e6058);
      F1 = F1 * F6;
      COMP(F0, F1);
      IF GT JUMP 0x840b38;                   // -> wr_sm_else_1021.
      R5 = 0x1;
.GLOBAL wr_sm_else_1021.;
wr_sm_else_1021.:
      R12 = 0x43200000;                 // 160.0
      F7 = F7 + F12;
      R6 = DM(0x2e605c);
      F7 = F7 * F6;
      COMP(F4, F7);
      IF GE JUMP 0x840b4a;                   // -> wr_sm_else_1022.
      R8 = PASS R8;
      IF EQ JUMP 0x840b4a;                   // -> wr_sm_else_1023.
      R5 = 0x0;
.GLOBAL wr_sm_else_1023.;
wr_sm_else_1023.:
.GLOBAL wr_sm_else_1022.;
wr_sm_else_1022.:
.GLOBAL wr_sm_else_1020.;
wr_sm_else_1020.:
      R5 = PASS R5;
      IF EQ JUMP 0x840b50;                   // -> wr_sm_else_1024.
      R15 = 0x1;
.GLOBAL wr_sm_else_1024.;
wr_sm_else_1024.:
.GLOBAL wr_sm_else_1018.;
wr_sm_else_1018.:
.GLOBAL wr_sm_else_1017.;
wr_sm_else_1017.:
.GLOBAL wr_sm_else_1016.;
wr_sm_else_1016.:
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
      LCNTR = R8, DO wr_sm_hwend_1025. UNTIL LCE;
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
.GLOBAL wr_sm_hwend_1025.;
wr_sm_hwend_1025.:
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
      IF LE JUMP 0x840be6;                   // -> wr_sm_else_1026.
      F13 = PASS F3;
.GLOBAL wr_sm_else_1026.;
wr_sm_else_1026.:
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
      IF NE JUMP 0x840c2c;                   // -> wr_sm_else_1027.
      F1 = F8 - F6;
      F1 = F1 * F9;
      F1 = F1 - F4;
      F5 = MIN(F5, F1);
.GLOBAL wr_sm_else_1027.;
wr_sm_else_1027.:
      R3 = DM(0x2e6078);
      R3 = PASS R3;
      IF EQ JUMP 0x840c45;                   // -> wr_sm_else_1028.
      R0 = DM(14, I2);                  // spos
      R1 = DM(16, I2);                  // gp0
      F1 = F1 + F0;
      R3 = DM(0x2e605c);
      F3 = F3 * F1;
      F0 = F0 * F7;
      COMP(F3, F0);
      IF GE JUMP 0x840c45;                   // -> wr_sm_else_1029.
      F1 = F1 * F9;
      F1 = F1 - F4;
      F5 = MIN(F5, F1);
.GLOBAL wr_sm_else_1029.;
wr_sm_else_1029.:
.GLOBAL wr_sm_else_1028.;
wr_sm_else_1028.:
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
      IF GT JUMP 0x840c66;                   // -> wr_sm_else_1030.
      F3 = PASS F4;
      F4 = PASS F6;
      COMP(F4, F8);
      IF GT JUMP 0x840c66;                   // -> wr_sm_else_1031.
      F3 = PASS F4;
      R4 = 0x4e6e6b28;                  // 1000000000.0
.GLOBAL wr_sm_else_1031.;
wr_sm_else_1031.:
.GLOBAL wr_sm_else_1030.;
wr_sm_else_1030.:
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
.GLOBAL wr_sm_loop_1032.;
wr_sm_loop_1032.:
      I0 = R2;
      I3 = R14;
      I5 = R10;
      BIT SET MODE1 0xA00000;
      NOP;
      F8 = PASS F7, R0 = DM(I0, 2);
      F9 = PASS F7, R4 = DM(I3, 2);
      F13 = PASS F7;
      LCNTR = R3, DO wr_sm_hwend_1033. UNTIL LCE;
      F12 = F0 * F4, F9 = F9 + F13, F5 = DM(I3, M3);
      F13 = F0 * F5, F8 = F8 + F12, F0 = DM(I0, M3);
      F12 = F0 * F5, F9 = F9 + F13, F4 = DM(I3, M3);
.GLOBAL wr_sm_hwend_1033.;
wr_sm_hwend_1033.:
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
      IF NE JUMP 0x840cb5;                   // -> wr_sm_loop_1032.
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
      LCNTR = R11, DO wr_sm_hwend_1034. UNTIL LCE;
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
.GLOBAL wr_sm_hwend_1034.;
wr_sm_hwend_1034.:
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
      IF EQ JUMP 0x840df7;                   // -> wr_sm_else_1035.
      R12 = 0x2;
      COMP(R0, R12);
      IF NE JUMP 0x840dd5;                   // -> wr_sm_else_1036.
      BIT SET MODE1 0xA00000;
      NOP;
      LCNTR = R11, DO wr_sm_hwend_1037. UNTIL LCE;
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
.GLOBAL wr_sm_hwend_1037.;
wr_sm_hwend_1037.:
      R3 = PASS R3, DM(I3, 2) = R3;
      BIT CLR MODE1 0xA00000;
      NOP;
      JUMP 0x840df4;                         // -> wr_sm_fi_1038.
.GLOBAL wr_sm_else_1036.;
wr_sm_else_1036.:
      S5 = R5;
      BIT SET MODE1 0xA00000;
      NOP;
      LCNTR = R11, DO wr_sm_hwend_1039. UNTIL LCE;
      R1 = PASS R1, R0 = DM(I0, 2);
      R2 = R0 * R5 (SSI);
      F2 = FLOAT R2 BY R7, R4 = DM(I0, 2);
      F2 = F2 * F4, R3 = DM(0, I3);
      F3 = F3 + F2;
.GLOBAL wr_sm_hwend_1039.;
wr_sm_hwend_1039.:
      R3 = PASS R3, DM(I3, 2) = R3;
      BIT CLR MODE1 0xA00000;
      NOP;
.GLOBAL wr_sm_fi_1038.;
wr_sm_fi_1038.:
      JUMP 0x840e11;                         // -> wr_sm_fi_1040.
.GLOBAL wr_sm_else_1035.;
wr_sm_else_1035.:
      BIT SET MODE1 0xA00000;
      NOP;
      LCNTR = R11, DO wr_sm_hwend_1041. UNTIL LCE;
      R1 = PASS R1, R0 = DM(I0, 2);
      R5 = PASS R5, R4 = DM(I0, 2);
      F2 = F0 * F4, R3 = DM(0, I3);
      F3 = F3 + F2;
.GLOBAL wr_sm_hwend_1041.;
wr_sm_hwend_1041.:
      R3 = PASS R3, DM(I3, 2) = R3;
      BIT CLR MODE1 0xA00000;
      NOP;
.GLOBAL wr_sm_fi_1040.;
wr_sm_fi_1040.:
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
      IF LT JUMP 0x840e2a;                   // -> wr_sm_else_1042.
      R0 = 0x0;
      DM(24, I2) = R0;                  // dg
.GLOBAL wr_sm_else_1042.;
wr_sm_else_1042.:
      R4 = DM(0x2e605c);
      R1 = DM(0x2e6058);
      F0 = F4 - F1;
      R12 = 0x42000000;                 // 32.0
      F0 = F0 * F12, R1 = DM(16, I2);
      F1 = F1 + F0;
      DM(16, I2) = R1;                  // gp0
      R0 = DM(0x2e6078);
      R0 = PASS R0;
      IF EQ JUMP 0x840e57;                   // -> wr_sm_else_1043.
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
.GLOBAL wr_sm_else_1043.;
wr_sm_else_1043.:
      JUMP (M14, I12);
.GLOBAL wr_sm_sub_hg_place.;
wr_sm_sub_hg_place.:
      R7 = DM(7, I1);
      F7 = FLOAT R7, R8 = DM(9, I1);
      F8 = FLOAT R8;
      R9 = DM(0x2e6058);
      F8 = F8 * F9;
      F8 = F7 - F8;
      R12 = 0x0;                        // 0.0
      F8 = MAX(F8, F12);
      R12 = 0x7ef311c7;
      R9 = R12 - R7;
      F10 = F7 * F9;
      R12 = 0x40000000;                 // 2.0
      F10 = F12 - F10;
      F9 = F9 * F10;
      F10 = F7 * F9;
      F10 = F12 - F10;
      F9 = F9 * F10;
      F10 = F7 * F9;
      F10 = F12 - F10;
      F9 = F9 * F10;
      F9 = F9 * F8, R0 = DM(3, I1);
      R12 = DM(4, I2);                  // lo
      R0 = R12 + R0, R1 = DM(5, I1);
      R0 = R0 - R1;
      R12 = 0x0;
      R0 = MAX(R0, R12);
      F0 = FLOAT R0;
      F0 = F0 * F9;
      R12 = 0x3f000000;                 // 0.5
      F0 = F0 + F12;
      R10 = TRUNC F0;
      R10 = R10 + R1;
      R15 = TRUNC F8;
      R15 = R15 + R1;
      R11 = 0x0;
      R14 = -0x1;
      R9 = 0x4;
.GLOBAL wr_sm_loop_1044.;
wr_sm_loop_1044.:
      R12 = 0xf0;
      COMP(R14, R12);
      IF GE JUMP 0x840ef6;                   // -> wr_sm_else_1045.
      R0 = DM(17, I1);
      R12 = 0x19660d;
      R0 = R0 * R12 (SSI);
      R12 = 0x3c6ef35f;
      R0 = R12 + R0;
      DM(17, I1) = R0;
      R1 = LSHIFT R0 BY -8;
      R12 = 0xffff;
      R1 = R1 AND R12;
      R12 = 0x301;
      R1 = R1 * R12 (SSI);
      R1 = LSHIFT R1 BY -16;
      R12 = -0x180;
      R1 = R12 + R1;
      R1 = R10 + R1, R2 = DM(5, I1);
      R1 = MAX(R1, R2);
      R1 = MIN(R1, R15), R4 = DM(7, I1);
      R5 = DM(18, I1);
      R12 = I1;
      R13 = 0x9c;
      R12 = R12 + R13;
      I3 = R12;
      R13 = 0x8;
.GLOBAL wr_sm_loop_1046.;
wr_sm_loop_1046.:
      R6 = DM(8, I3);
      R6 = R5 - R6, R2 = DM(I3, M6);
      R12 = 0x96;
      COMP(R6, R12);
      IF GE JUMP 0x840eec;                   // -> wr_sm_else_1047.
      R3 = R1 - R2;
      R2 = R2 - R1;
      R3 = MAX(R3, R2);
      R4 = MIN(R4, R3);
.GLOBAL wr_sm_else_1047.;
wr_sm_else_1047.:
      R13 = R13 - 1;
      IF NE JUMP 0x840eda;                   // -> wr_sm_loop_1046.
      COMP(R4, R14);
      IF LE JUMP 0x840ef6;                   // -> wr_sm_else_1048.
      R11 = PASS R1;
      R14 = PASS R4;
.GLOBAL wr_sm_else_1048.;
wr_sm_else_1048.:
.GLOBAL wr_sm_else_1045.;
wr_sm_else_1045.:
      R9 = R9 - 1;
      IF NE JUMP 0x840ea1;                   // -> wr_sm_loop_1044.
      R0 = DM(55, I1);
      R12 = I1;
      R1 = LSHIFT R0 BY 2;
      R12 = R12 + R1;
      I3 = R12;
      DM(39, I3) = R11;
      R1 = DM(18, I1);
      DM(47, I3) = R1;
      R0 = R0 + 1;
      R12 = 0x7;
      R0 = R0 AND R12;
      DM(55, I1) = R0;
      JUMP (M14, I12);
.GLOBAL wr_sm_sub_hg_read.;
wr_sm_sub_hg_read.:
      R5 = DM(9, I2);                   // frames
      R12 = -0x1;
      R5 = R12 + R5, R8 = DM(8, I2);
      R12 = 0x2e5760;
      I3 = R12;
      R0 = DM(13, I2);                  // fmt
      R0 = PASS R0;
      IF EQ JUMP 0x840f9c;                   // -> wr_sm_else_1049.
      R12 = 0x2;
      COMP(R0, R12);
      IF NE JUMP 0x840f64;                   // -> wr_sm_else_1050.
      R15 = 0x10000;
      R14 = -0x1f;
      R11 = -0x10000;
      R12 = 0x2e5764;
      I0 = R12;
      R13 = 0x20;
.GLOBAL wr_sm_loop_1051.;
wr_sm_loop_1051.:
      R0 = TRUNC F4;
      R0 = MIN(R0, R5);
      R0 = LSHIFT R0 BY 2;
      R0 = R8 + R0;
      I4 = R0;
      R1 = DM(0, I4);
      R6 = R1 * R15 (SSI);
      F6 = FLOAT R6 BY R14;
      R1 = R1 AND R11;
      F1 = FLOAT R1 BY R14;
      F6 = F6 * F2, R3 = DM(0, I3);
      F3 = F3 + F6;
      R3 = PASS R3, DM(I3, 2) = R3;
      F1 = F1 * F2, R3 = DM(0, I0);
      F3 = F3 + F1;
      R3 = PASS R3, DM(I0, 2) = R3;
      F2 = F2 + F9;
      F4 = F4 + F10;
      R13 = R13 - 1;
      IF NE JUMP 0x840f39;                   // -> wr_sm_loop_1051.
      JUMP 0x840f99;                         // -> wr_sm_fi_1052.
.GLOBAL wr_sm_else_1050.;
wr_sm_else_1050.:
      R11 = -0x4;
      R7 = 0x2;
      R6 = 0x0;
      R15 = 0x10000;
      R14 = -0x1f;
      R13 = 0x20;
.GLOBAL wr_sm_loop_1053.;
wr_sm_loop_1053.:
      R0 = TRUNC F4;
      R0 = MIN(R0, R5);
      R0 = LSHIFT R0 BY 1;
      R0 = R8 + R0;
      R1 = R0 AND R11;
      I4 = R1;
      R1 = DM(0, I4);
      R0 = R0 AND R7;
      R0 = LSHIFT R0 BY 3;
      R0 = R6 - R0;
      R1 = LSHIFT R1 BY R0;
      R1 = R1 * R15 (SSI);
      F1 = FLOAT R1 BY R14;
      F1 = F1 * F2, R3 = DM(0, I3);
      F3 = F3 + F1;
      R3 = PASS R3, DM(I3, 2) = R3;
      F2 = F2 + F9;
      F4 = F4 + F10;
      R13 = R13 - 1;
      IF NE JUMP 0x840f71;                   // -> wr_sm_loop_1053.
.GLOBAL wr_sm_fi_1052.;
wr_sm_fi_1052.:
      JUMP 0x840fb8;                         // -> wr_sm_fi_1054.
.GLOBAL wr_sm_else_1049.;
wr_sm_else_1049.:
      R13 = 0x20;
.GLOBAL wr_sm_loop_1055.;
wr_sm_loop_1055.:
      R0 = TRUNC F4;
      R0 = MIN(R0, R5);
      R0 = LSHIFT R0 BY 2;
      R0 = R8 + R0;
      I4 = R0;
      R1 = DM(0, I4);
      F1 = F1 * F2, R3 = DM(0, I3);
      F3 = F3 + F1;
      R3 = PASS R3, DM(I3, 2) = R3;
      F2 = F2 + F9;
      F4 = F4 + F10;
      R13 = R13 - 1;
      IF NE JUMP 0x840f9e;                   // -> wr_sm_loop_1055.
.GLOBAL wr_sm_fi_1054.;
wr_sm_fi_1054.:
      JUMP (M14, I12);
.GLOBAL wr_sm_sub_hk_cand.;
wr_sm_sub_hk_cand.:
      F3 = ABS F7;
      F14 = ABS F1;
      F14 = F14 + F3;
      R12 = 0xda24260;                  // 1.0000000031710769e-30
      F14 = F14 + F12;
      R12 = 0x7ef311c7;
      R15 = R12 - R14;
      F2 = F14 * F15;
      R12 = 0x40000000;                 // 2.0
      F2 = F12 - F2;
      F15 = F15 * F2;
      F2 = F14 * F15;
      F2 = F12 - F2;
      F15 = F15 * F2;
      F2 = F14 * F15;
      F2 = F12 - F2;
      F15 = F15 * F2;
      F3 = F3 * F15;
      R12 = 0x2;
      R2 = R9 - R12;
      F15 = FLOAT R2;
      F2 = F15 + F3;
      R0 = DM(78, I5);
      F0 = F2 - F0;
      R12 = 0x3f800000;                 // 1.0
      COMP(F0, F12);
      IF LT JUMP 0x8410d5;                   // -> wr_sm_else_1056.
      R0 = DM(0x2e5a00);
      F14 = F3 * F3;
      F15 = F14 * F3;
      F1 = F15 * F0;
      R12 = 0x40400000;                 // 3.0
      F0 = F15 * F12;
      R12 = 0x40c00000;                 // 6.0
      F12 = F14 * F12;
      F0 = F0 - F12;
      R12 = 0x40800000;                 // 4.0
      F0 = F0 + F12;
      F0 = F0 * F5;
      F1 = F1 + F0;
      F0 = F14 - F15;
      F0 = F0 + F3;
      R12 = 0x40400000;                 // 3.0
      F0 = F0 * F12;
      R12 = 0x3f800000;                 // 1.0
      F0 = F0 + F12;
      F0 = F0 * F6;
      F1 = F1 + F0;
      F0 = F12 - F3;
      F14 = F0 * F0;
      F0 = F14 * F0;
      F0 = F0 * F4;
      F1 = F1 + F0;
      R12 = 0x3e2aaaab;                 // 0.1666666716337204
      F1 = F1 * F12;
      F0 = F1 - F8;
      F0 = ABS F0;
      R12 = 0x3a83126f;                 // 0.0010000000474974513
      COMP(F0, F12);
      IF LE JUMP 0x8410d5;                   // -> wr_sm_else_1057.
      R3 = DM(78, I5);
      F3 = F2 - F3;
      R12 = 0x42800000;                 // 64.0
      COMP(F3, F12);
      IF LE JUMP 0x841094;                   // -> wr_sm_else_1058.
      R12 = 0x2;
      R3 = R9 - R12;
      R12 = 0x1;
      R10 = PASS R10;
      IF LT JUMP 0x841045;                   // -> wr_sm_else_1059.
      R3 = R10 - R12;
.GLOBAL wr_sm_else_1059.;
wr_sm_else_1059.:
      F3 = FLOAT R3;
      R0 = DM(78, I5);
      F0 = F3 - F0;
      R12 = 0x42800000;                 // 64.0
      COMP(F0, F12);
      IF LE JUMP 0x841094;                   // -> wr_sm_else_1060.
      F0 = F2 - F3;
      R12 = 0x3f800000;                 // 1.0
      COMP(F0, F12);
      IF LT JUMP 0x841094;                   // -> wr_sm_else_1061.
      R12 = 0x3c800000;                 // 0.015625
      F0 = F3 * F12;
      R14 = TRUNC F0;
      F15 = FLOAT R14;
      R12 = 0x1;
      COMP(F15, F0);
      IF GE JUMP 0x84106c;                   // -> wr_sm_else_1062.
      R14 = R14 + R12;
.GLOBAL wr_sm_else_1062.;
wr_sm_else_1062.:
      R0 = DM(80, I5);
      R15 = R14 - R0;
      R15 = PASS R15;
      IF LE JUMP 0x84108a;                   // -> wr_sm_else_1063.
      DM(80, I5) = R14;
      R0 = DM(81, I5);
      I0 = R0;
      R14 = DM(79, I5);
.GLOBAL wr_sm_loop_1064.;
wr_sm_loop_1064.:
      DM(I0, M6) = F14;
      R15 = R15 - 1;
      IF NE JUMP 0x841080;                   // -> wr_sm_loop_1064.
      R0 = I0;
      DM(81, I5) = R0;
.GLOBAL wr_sm_else_1063.;
wr_sm_else_1063.:
      R0 = DM(79, I5);
      R12 = 0x1;
      R0 = R12 + R0;
      DM(79, I5) = R0;
.GLOBAL wr_sm_else_1061.;
wr_sm_else_1061.:
.GLOBAL wr_sm_else_1060.;
wr_sm_else_1060.:
.GLOBAL wr_sm_else_1058.;
wr_sm_else_1058.:
      R12 = 0x3c800000;                 // 0.015625
      F0 = F2 * F12;
      R14 = TRUNC F0;
      F15 = FLOAT R14;
      R12 = 0x1;
      COMP(F15, F0);
      IF GE JUMP 0x8410a4;                   // -> wr_sm_else_1065.
      R14 = R14 + R12;
.GLOBAL wr_sm_else_1065.;
wr_sm_else_1065.:
      R0 = DM(80, I5);
      R15 = R14 - R0;
      R15 = PASS R15;
      IF LE JUMP 0x8410c2;                   // -> wr_sm_else_1066.
      DM(80, I5) = R14;
      R0 = DM(81, I5);
      I0 = R0;
      R14 = DM(79, I5);
.GLOBAL wr_sm_loop_1067.;
wr_sm_loop_1067.:
      DM(I0, M6) = F14;
      R15 = R15 - 1;
      IF NE JUMP 0x8410b8;                   // -> wr_sm_loop_1067.
      R0 = I0;
      DM(81, I5) = R0;
.GLOBAL wr_sm_else_1066.;
wr_sm_else_1066.:
      R0 = DM(79, I5);
      R12 = 0x1;
      R0 = R12 + R0;
      DM(79, I5) = R0;
      DM(78, I5) = R2;
      F8 = PASS F1;
      R11 = R9 - R12;
      R10 = -0x1;
.GLOBAL wr_sm_else_1057.;
wr_sm_else_1057.:
.GLOBAL wr_sm_else_1056.;
wr_sm_else_1056.:
      JUMP (M14, I12);
.GLOBAL wr_sm_sub_hb_level.;
wr_sm_sub_hb_level.:
      R12 = 0x2b8cbccc;                 // 9.999999960041972e-13
      F0 = MAX(F0, F12);
      R1 = LSHIFT R0 BY -23;
      R12 = 0x7fffff;
      R2 = R0 AND R12;
      R14 = -0x17;
      F2 = FLOAT R2 BY R14;
      R12 = 0x3eb1758e;                 // 0.3465999960899353
      F3 = F2 * F12;
      R12 = 0x3fac5d64;                 // 1.34660005569458
      F3 = F12 - F3;
      F3 = F3 * F2;
      R12 = 0x7f;
      R1 = R1 - R12;
      F1 = FLOAT R1;
      F1 = F1 + F3;
      R12 = 0x422a152d;                 // 42.52067947387695
      F1 = F1 + F12;
      R12 = 0x41c0a8c1;                 // 24.082399368286133
      F1 = F1 * F12;
      R0 = TRUNC F1;
      R12 = 0x0;
      R0 = MAX(R0, R12);
      R12 = 0x3ff;
      R0 = MIN(R0, R12);
      JUMP (M14, I12);
.GLOBAL wr_sm_sub_hb_offer.;
wr_sm_sub_hb_offer.:
      R9 = DM(45, I5);
      R10 = R8 - R9;
      R11 = 0x960;
      COMP(R10, R11);
      IF LT JUMP 0x84113c;                   // -> wr_sm_else_1068.
      DM(45, I5) = R8;
      R11 = 0xe0;
      COMP(R8, R11);
      IF LE JUMP 0x84113c;                   // -> wr_sm_else_1069.
      R9 = DM(44, I5);
      R10 = LSHIFT R9 BY 4;
      R13 = DM(52, I5);
      R13 = R13 + R10;
      I0 = R13;
      R14 = 0x60;
      R14 = R8 - R14;
      DM(0, I0) = R14;
      R14 = 0x0;
      DM(1, I0) = R14;
      DM(2, I0) = R14;
      DM(3, I0) = R14;
      R14 = 0x1;
      R9 = R9 + R14;
      DM(44, I5) = R9;
.GLOBAL wr_sm_else_1069.;
wr_sm_else_1069.:
.GLOBAL wr_sm_else_1068.;
wr_sm_else_1068.:
      JUMP (M14, I12);
.GLOBAL wr_sm_sub_hb_dot.;
wr_sm_sub_hb_dot.:
      R8 = 0x0;                         // 0.0
      R12 = 0x0;                        // 0.0
      R0 = DM(I0, M6);
      R4 = DM(I1, M6);
.GLOBAL wr_sm_loop_1070.;
wr_sm_loop_1070.:
      F8 = F0 * F4, F12 = F8 + F12, F0 = DM(I0, M6);
      R4 = DM(I1, M6);
      F8 = F0 * F4, F12 = F8 + F12, F0 = DM(I0, M6);
      R4 = DM(I1, M6);
      F8 = F0 * F4, F12 = F8 + F12, F0 = DM(I0, M6);
      R4 = DM(I1, M6);
      F8 = F0 * F4, F12 = F8 + F12, F0 = DM(I0, M6);
      R4 = DM(I1, M6);
      R14 = R14 - 1;
      IF NE JUMP 0x841144;                   // -> wr_sm_loop_1070.
      F9 = F8 + F12;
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
      LCNTR = R2, DO wr_sm_hwend_1071. UNTIL LCE;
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
.GLOBAL wr_sm_hwend_1071.;
wr_sm_hwend_1071.:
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
.GLOBAL wr_sm_loop_1072.;
wr_sm_loop_1072.:
      R1 = DM(8, I3);
      R2 = DM(4, I3);
      R0 = DM(I3, M7);
      R0 = PASS R0, DM(I0, 2) = R0;
      R1 = PASS R1, DM(I0, 2) = R1;
      R2 = PASS R2, DM(I1, 2) = R2;
      R13 = R13 - 1;
      IF NE JUMP 0x8411e4;                   // -> wr_sm_loop_1072.
      JUMP (M14, I12);
.GLOBAL wr_sm_sub_pair__after.;
wr_sm_sub_pair__after.:
      R12 = I5;
      I3 = R12;
      R13 = 0x4;
.GLOBAL wr_sm_loop_1073.;
wr_sm_loop_1073.:
      R2 = PASS R2, R1 = DM(I0, -2);
      R1 = PASS R1, R0 = DM(I0, -2);
      R3 = PASS R3, R2 = DM(I1, -2);
      DM(8, I3) = R1;
      DM(4, I3) = R2;
      DM(I3, M6) = F0;
      R13 = R13 - 1;
      IF NE JUMP 0x8411fe;                   // -> wr_sm_loop_1073.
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
      LCNTR = R2, DO wr_sm_hwend_1074. UNTIL LCE;
      F1 = F0 * F4, F10 = F10 + F13, F0 = DM(I0, M4);
      R4 = PASS R10, DM(I3, M3) = F1;
      F1 = F0 * F4, F10 = F10 + F13, F0 = DM(I0, M4);
.GLOBAL wr_sm_hwend_1074.;
wr_sm_hwend_1074.:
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
      IF GE JUMP 0x841272;                   // -> wr_sm_else_1075.
      R11 = -0x5;
.GLOBAL wr_sm_else_1075.;
wr_sm_else_1075.:
      R11 = R11 + R9;
      R13 = 0x0;
      COMP(R11, R14);
      IF GE JUMP 0x84127b;                   // -> wr_sm_else_1076.
      R13 = 0x1;
.GLOBAL wr_sm_else_1076.;
wr_sm_else_1076.:
      R12 = 0x5;
      R12 = R12 + R11;
      COMP(R12, R15);
      IF LT JUMP 0x841284;                   // -> wr_sm_else_1077.
      R13 = 0x1;
.GLOBAL wr_sm_else_1077.;
wr_sm_else_1077.:
      R13 = PASS R13;
      IF NE JUMP 0x841440;                   // -> wr_sm_else_1078.
      R8 = DM(13, I2);                  // fmt
      R8 = PASS R8;
      IF EQ JUMP 0x84138e;                   // -> wr_sm_else_1079.
      R12 = LSHIFT R11 BY 1;
      R12 = R10 + R12;
      R13 = 0x2;
      R13 = R12 AND R13;
      R14 = -0x4;
      R12 = R12 AND R14;
      R9 = DM(0x2e0098);
      R9 = PASS R9;
      IF EQ JUMP 0x84131f;                   // -> wr_sm_else_1080.
      R9 = DM(0x2e009c);
      R15 = R12 - R9;
      R9 = 0x50;
      R9 = R9 - R15;
      R2 = MIN(R15, R9);
      R2 = PASS R2;
      IF GE JUMP 0x841316;                   // -> wr_sm_else_1081.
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
.GLOBAL wr_sm_else_1081.;
wr_sm_else_1081.:
      R9 = 0x2e00a0;
      R15 = R15 + R9;
      I1 = R15;
      JUMP 0x841321;                         // -> wr_sm_fi_1082.
.GLOBAL wr_sm_else_1080.;
wr_sm_else_1080.:
      I1 = R12;
.GLOBAL wr_sm_fi_1082.;
wr_sm_fi_1082.:
      R0 = DM(I1, M6);
      R1 = DM(I1, M6);
      R2 = DM(I1, M6);
      R3 = DM(I1, M6);
      R8 = -0x1f;
      R14 = -0x10000;
      R13 = PASS R13;
      IF NE JUMP 0x84135e;                   // -> wr_sm_else_1083.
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
      JUMP 0x84138b;                         // -> wr_sm_fi_1084.
.GLOBAL wr_sm_else_1083.;
wr_sm_else_1083.:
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
.GLOBAL wr_sm_fi_1084.;
wr_sm_fi_1084.:
      JUMP 0x84143d;                         // -> wr_sm_fi_1085.
.GLOBAL wr_sm_else_1079.;
wr_sm_else_1079.:
      R12 = LSHIFT R11 BY 2;
      R12 = R10 + R12;
      R9 = DM(0x2e0098);
      R9 = PASS R9;
      IF EQ JUMP 0x841418;                   // -> wr_sm_else_1086.
      R9 = DM(0x2e009c);
      R15 = R12 - R9;
      R9 = 0x48;
      R9 = R9 - R15;
      R2 = MIN(R15, R9);
      R2 = PASS R2;
      IF GE JUMP 0x84140f;                   // -> wr_sm_else_1087.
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
.GLOBAL wr_sm_else_1087.;
wr_sm_else_1087.:
      R9 = 0x2e00a0;
      R15 = R15 + R9;
      I1 = R15;
      JUMP 0x84141a;                         // -> wr_sm_fi_1088.
.GLOBAL wr_sm_else_1086.;
wr_sm_else_1086.:
      I1 = R12;
.GLOBAL wr_sm_fi_1088.;
wr_sm_fi_1088.:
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
.GLOBAL wr_sm_fi_1085.;
wr_sm_fi_1085.:
      JUMP 0x841737;                         // -> wr_sm_fi_1089.
.GLOBAL wr_sm_else_1078.;
wr_sm_else_1078.:
      R0 = DM(7, I2);                   // mode
      R12 = 0x2;
      COMP(R0, R12);
      IF LT JUMP 0x8415bc;                   // -> wr_sm_else_1090.
      R8 = DM(13, I2);                  // fmt
      R8 = PASS R8;
      IF EQ JUMP 0x841470;                   // -> wr_sm_else_1091.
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
      IF NE JUMP 0x841465;                   // -> wr_sm_else_1092.
      R0 = LSHIFT R0 BY 16;
.GLOBAL wr_sm_else_1092.;
wr_sm_else_1092.:
      R12 = -0x10000;
      R0 = R0 AND R12;
      R12 = -0x1f;
      F0 = FLOAT R0 BY R12;
      JUMP 0x84147a;                         // -> wr_sm_fi_1093.
.GLOBAL wr_sm_else_1091.;
wr_sm_else_1091.:
      R12 = LSHIFT R9 BY 2;
      R13 = PASS R10;
      R12 = R13 + R12;
      I1 = R12;
      R0 = DM(0, I1);
.GLOBAL wr_sm_fi_1093.;
wr_sm_fi_1093.:
      R1 = DM(0, I3);
      F0 = F0 * F1;
      F7 = F7 + F0;
      R12 = 0x1;
      R9 = R12 + R9;
      COMP(R9, R15);
      IF LT JUMP 0x841487;                   // -> wr_sm_else_1094.
      R9 = R9 - R6;
.GLOBAL wr_sm_else_1094.;
wr_sm_else_1094.:
      R8 = DM(13, I2);                  // fmt
      R8 = PASS R8;
      IF EQ JUMP 0x8414af;                   // -> wr_sm_else_1095.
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
      IF NE JUMP 0x8414a4;                   // -> wr_sm_else_1096.
      R0 = LSHIFT R0 BY 16;
.GLOBAL wr_sm_else_1096.;
wr_sm_else_1096.:
      R12 = -0x10000;
      R0 = R0 AND R12;
      R12 = -0x1f;
      F0 = FLOAT R0 BY R12;
      JUMP 0x8414b9;                         // -> wr_sm_fi_1097.
.GLOBAL wr_sm_else_1095.;
wr_sm_else_1095.:
      R12 = LSHIFT R9 BY 2;
      R13 = PASS R10;
      R12 = R13 + R12;
      I1 = R12;
      R0 = DM(0, I1);
.GLOBAL wr_sm_fi_1097.;
wr_sm_fi_1097.:
      R1 = DM(1, I3);
      F0 = F0 * F1;
      F7 = F7 + F0;
      R12 = 0x1;
      R9 = R12 + R9;
      COMP(R9, R15);
      IF LT JUMP 0x8414c6;                   // -> wr_sm_else_1098.
      R9 = R9 - R6;
.GLOBAL wr_sm_else_1098.;
wr_sm_else_1098.:
      R8 = DM(13, I2);                  // fmt
      R8 = PASS R8;
      IF EQ JUMP 0x8414ee;                   // -> wr_sm_else_1099.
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
      IF NE JUMP 0x8414e3;                   // -> wr_sm_else_1100.
      R0 = LSHIFT R0 BY 16;
.GLOBAL wr_sm_else_1100.;
wr_sm_else_1100.:
      R12 = -0x10000;
      R0 = R0 AND R12;
      R12 = -0x1f;
      F0 = FLOAT R0 BY R12;
      JUMP 0x8414f8;                         // -> wr_sm_fi_1101.
.GLOBAL wr_sm_else_1099.;
wr_sm_else_1099.:
      R12 = LSHIFT R9 BY 2;
      R13 = PASS R10;
      R12 = R13 + R12;
      I1 = R12;
      R0 = DM(0, I1);
.GLOBAL wr_sm_fi_1101.;
wr_sm_fi_1101.:
      R1 = DM(2, I3);
      F0 = F0 * F1;
      F7 = F7 + F0;
      R12 = 0x1;
      R9 = R12 + R9;
      COMP(R9, R15);
      IF LT JUMP 0x841505;                   // -> wr_sm_else_1102.
      R9 = R9 - R6;
.GLOBAL wr_sm_else_1102.;
wr_sm_else_1102.:
      R8 = DM(13, I2);                  // fmt
      R8 = PASS R8;
      IF EQ JUMP 0x84152d;                   // -> wr_sm_else_1103.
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
      IF NE JUMP 0x841522;                   // -> wr_sm_else_1104.
      R0 = LSHIFT R0 BY 16;
.GLOBAL wr_sm_else_1104.;
wr_sm_else_1104.:
      R12 = -0x10000;
      R0 = R0 AND R12;
      R12 = -0x1f;
      F0 = FLOAT R0 BY R12;
      JUMP 0x841537;                         // -> wr_sm_fi_1105.
.GLOBAL wr_sm_else_1103.;
wr_sm_else_1103.:
      R12 = LSHIFT R9 BY 2;
      R13 = PASS R10;
      R12 = R13 + R12;
      I1 = R12;
      R0 = DM(0, I1);
.GLOBAL wr_sm_fi_1105.;
wr_sm_fi_1105.:
      R1 = DM(3, I3);
      F0 = F0 * F1;
      F7 = F7 + F0;
      R12 = 0x1;
      R9 = R12 + R9;
      COMP(R9, R15);
      IF LT JUMP 0x841544;                   // -> wr_sm_else_1106.
      R9 = R9 - R6;
.GLOBAL wr_sm_else_1106.;
wr_sm_else_1106.:
      R8 = DM(13, I2);                  // fmt
      R8 = PASS R8;
      IF EQ JUMP 0x84156c;                   // -> wr_sm_else_1107.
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
      IF NE JUMP 0x841561;                   // -> wr_sm_else_1108.
      R0 = LSHIFT R0 BY 16;
.GLOBAL wr_sm_else_1108.;
wr_sm_else_1108.:
      R12 = -0x10000;
      R0 = R0 AND R12;
      R12 = -0x1f;
      F0 = FLOAT R0 BY R12;
      JUMP 0x841576;                         // -> wr_sm_fi_1109.
.GLOBAL wr_sm_else_1107.;
wr_sm_else_1107.:
      R12 = LSHIFT R9 BY 2;
      R13 = PASS R10;
      R12 = R13 + R12;
      I1 = R12;
      R0 = DM(0, I1);
.GLOBAL wr_sm_fi_1109.;
wr_sm_fi_1109.:
      R1 = DM(4, I3);
      F0 = F0 * F1;
      F7 = F7 + F0;
      R12 = 0x1;
      R9 = R12 + R9;
      COMP(R9, R15);
      IF LT JUMP 0x841583;                   // -> wr_sm_else_1110.
      R9 = R9 - R6;
.GLOBAL wr_sm_else_1110.;
wr_sm_else_1110.:
      R8 = DM(13, I2);                  // fmt
      R8 = PASS R8;
      IF EQ JUMP 0x8415ab;                   // -> wr_sm_else_1111.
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
      IF NE JUMP 0x8415a0;                   // -> wr_sm_else_1112.
      R0 = LSHIFT R0 BY 16;
.GLOBAL wr_sm_else_1112.;
wr_sm_else_1112.:
      R12 = -0x10000;
      R0 = R0 AND R12;
      R12 = -0x1f;
      F0 = FLOAT R0 BY R12;
      JUMP 0x8415b5;                         // -> wr_sm_fi_1113.
.GLOBAL wr_sm_else_1111.;
wr_sm_else_1111.:
      R12 = LSHIFT R9 BY 2;
      R13 = PASS R10;
      R12 = R13 + R12;
      I1 = R12;
      R0 = DM(0, I1);
.GLOBAL wr_sm_fi_1113.;
wr_sm_fi_1113.:
      R1 = DM(5, I3);
      F0 = F0 * F1;
      F7 = F7 + F0;
      JUMP 0x841737;                         // -> wr_sm_fi_1114.
.GLOBAL wr_sm_else_1090.;
wr_sm_else_1090.:
      R8 = DM(13, I2);                  // fmt
      R8 = PASS R8;
      IF EQ JUMP 0x8415e4;                   // -> wr_sm_else_1115.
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
      IF NE JUMP 0x8415d9;                   // -> wr_sm_else_1116.
      R0 = LSHIFT R0 BY 16;
.GLOBAL wr_sm_else_1116.;
wr_sm_else_1116.:
      R12 = -0x10000;
      R0 = R0 AND R12;
      R12 = -0x1f;
      F0 = FLOAT R0 BY R12;
      JUMP 0x8415ee;                         // -> wr_sm_fi_1117.
.GLOBAL wr_sm_else_1115.;
wr_sm_else_1115.:
      R12 = LSHIFT R9 BY 2;
      R13 = PASS R10;
      R12 = R13 + R12;
      I1 = R12;
      R0 = DM(0, I1);
.GLOBAL wr_sm_fi_1117.;
wr_sm_fi_1117.:
      R1 = DM(5, I3);
      F0 = F0 * F1;
      F7 = F7 + F0;
      R12 = -0x1;
      R9 = R12 + R9;
      COMP(R9, R14);
      IF GE JUMP 0x8415fd;                   // -> wr_sm_else_1118.
      R12 = PASS R9;
      R9 = R12 + R6;
.GLOBAL wr_sm_else_1118.;
wr_sm_else_1118.:
      R8 = DM(13, I2);                  // fmt
      R8 = PASS R8;
      IF EQ JUMP 0x841625;                   // -> wr_sm_else_1119.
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
      IF NE JUMP 0x84161a;                   // -> wr_sm_else_1120.
      R0 = LSHIFT R0 BY 16;
.GLOBAL wr_sm_else_1120.;
wr_sm_else_1120.:
      R12 = -0x10000;
      R0 = R0 AND R12;
      R12 = -0x1f;
      F0 = FLOAT R0 BY R12;
      JUMP 0x84162f;                         // -> wr_sm_fi_1121.
.GLOBAL wr_sm_else_1119.;
wr_sm_else_1119.:
      R12 = LSHIFT R9 BY 2;
      R13 = PASS R10;
      R12 = R13 + R12;
      I1 = R12;
      R0 = DM(0, I1);
.GLOBAL wr_sm_fi_1121.;
wr_sm_fi_1121.:
      R1 = DM(4, I3);
      F0 = F0 * F1;
      F7 = F7 + F0;
      R12 = -0x1;
      R9 = R12 + R9;
      COMP(R9, R14);
      IF GE JUMP 0x84163e;                   // -> wr_sm_else_1122.
      R12 = PASS R9;
      R9 = R12 + R6;
.GLOBAL wr_sm_else_1122.;
wr_sm_else_1122.:
      R8 = DM(13, I2);                  // fmt
      R8 = PASS R8;
      IF EQ JUMP 0x841666;                   // -> wr_sm_else_1123.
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
      IF NE JUMP 0x84165b;                   // -> wr_sm_else_1124.
      R0 = LSHIFT R0 BY 16;
.GLOBAL wr_sm_else_1124.;
wr_sm_else_1124.:
      R12 = -0x10000;
      R0 = R0 AND R12;
      R12 = -0x1f;
      F0 = FLOAT R0 BY R12;
      JUMP 0x841670;                         // -> wr_sm_fi_1125.
.GLOBAL wr_sm_else_1123.;
wr_sm_else_1123.:
      R12 = LSHIFT R9 BY 2;
      R13 = PASS R10;
      R12 = R13 + R12;
      I1 = R12;
      R0 = DM(0, I1);
.GLOBAL wr_sm_fi_1125.;
wr_sm_fi_1125.:
      R1 = DM(3, I3);
      F0 = F0 * F1;
      F7 = F7 + F0;
      R12 = -0x1;
      R9 = R12 + R9;
      COMP(R9, R14);
      IF GE JUMP 0x84167f;                   // -> wr_sm_else_1126.
      R12 = PASS R9;
      R9 = R12 + R6;
.GLOBAL wr_sm_else_1126.;
wr_sm_else_1126.:
      R8 = DM(13, I2);                  // fmt
      R8 = PASS R8;
      IF EQ JUMP 0x8416a7;                   // -> wr_sm_else_1127.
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
      IF NE JUMP 0x84169c;                   // -> wr_sm_else_1128.
      R0 = LSHIFT R0 BY 16;
.GLOBAL wr_sm_else_1128.;
wr_sm_else_1128.:
      R12 = -0x10000;
      R0 = R0 AND R12;
      R12 = -0x1f;
      F0 = FLOAT R0 BY R12;
      JUMP 0x8416b1;                         // -> wr_sm_fi_1129.
.GLOBAL wr_sm_else_1127.;
wr_sm_else_1127.:
      R12 = LSHIFT R9 BY 2;
      R13 = PASS R10;
      R12 = R13 + R12;
      I1 = R12;
      R0 = DM(0, I1);
.GLOBAL wr_sm_fi_1129.;
wr_sm_fi_1129.:
      R1 = DM(2, I3);
      F0 = F0 * F1;
      F7 = F7 + F0;
      R12 = -0x1;
      R9 = R12 + R9;
      COMP(R9, R14);
      IF GE JUMP 0x8416c0;                   // -> wr_sm_else_1130.
      R12 = PASS R9;
      R9 = R12 + R6;
.GLOBAL wr_sm_else_1130.;
wr_sm_else_1130.:
      R8 = DM(13, I2);                  // fmt
      R8 = PASS R8;
      IF EQ JUMP 0x8416e8;                   // -> wr_sm_else_1131.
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
      IF NE JUMP 0x8416dd;                   // -> wr_sm_else_1132.
      R0 = LSHIFT R0 BY 16;
.GLOBAL wr_sm_else_1132.;
wr_sm_else_1132.:
      R12 = -0x10000;
      R0 = R0 AND R12;
      R12 = -0x1f;
      F0 = FLOAT R0 BY R12;
      JUMP 0x8416f2;                         // -> wr_sm_fi_1133.
.GLOBAL wr_sm_else_1131.;
wr_sm_else_1131.:
      R12 = LSHIFT R9 BY 2;
      R13 = PASS R10;
      R12 = R13 + R12;
      I1 = R12;
      R0 = DM(0, I1);
.GLOBAL wr_sm_fi_1133.;
wr_sm_fi_1133.:
      R1 = DM(1, I3);
      F0 = F0 * F1;
      F7 = F7 + F0;
      R12 = -0x1;
      R9 = R12 + R9;
      COMP(R9, R14);
      IF GE JUMP 0x841701;                   // -> wr_sm_else_1134.
      R12 = PASS R9;
      R9 = R12 + R6;
.GLOBAL wr_sm_else_1134.;
wr_sm_else_1134.:
      R8 = DM(13, I2);                  // fmt
      R8 = PASS R8;
      IF EQ JUMP 0x841729;                   // -> wr_sm_else_1135.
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
      IF NE JUMP 0x84171e;                   // -> wr_sm_else_1136.
      R0 = LSHIFT R0 BY 16;
.GLOBAL wr_sm_else_1136.;
wr_sm_else_1136.:
      R12 = -0x10000;
      R0 = R0 AND R12;
      R12 = -0x1f;
      F0 = FLOAT R0 BY R12;
      JUMP 0x841733;                         // -> wr_sm_fi_1137.
.GLOBAL wr_sm_else_1135.;
wr_sm_else_1135.:
      R12 = LSHIFT R9 BY 2;
      R13 = PASS R10;
      R12 = R13 + R12;
      I1 = R12;
      R0 = DM(0, I1);
.GLOBAL wr_sm_fi_1137.;
wr_sm_fi_1137.:
      R1 = DM(0, I3);
      F0 = F0 * F1;
      F7 = F7 + F0;
.GLOBAL wr_sm_fi_1114.;
wr_sm_fi_1114.:
.GLOBAL wr_sm_fi_1089.;
wr_sm_fi_1089.:
      R12 = 0x47000000;                 // 32768.0
      F7 = F7 * F12;
      R0 = TRUNC F7;
      F1 = FLOAT R0;
      COMP(F7, F1);
      IF GE JUMP 0x841747;                   // -> wr_sm_else_1138.
      R12 = -0x1;
      R0 = R12 + R0;
.GLOBAL wr_sm_else_1138.;
wr_sm_else_1138.:
      R12 = -0xf;
      F7 = FLOAT R0 BY R12;
      JUMP (M14, I12);
.GLOBAL wr_sm_sub_ramp.;
wr_sm_sub_ramp.:
      F0 = DM(I0, M4);
      LCNTR = R2, DO wr_sm_hwend_1139. UNTIL LCE;
      F1 = F0 * F4, F10 = F10 + F13, F0 = DM(I0, M4);
      R4 = PASS R10, DM(I3, M6) = F1;
      F1 = F0 * F4, F10 = F10 + F13, F0 = DM(I0, M4);
.GLOBAL wr_sm_hwend_1139.;
wr_sm_hwend_1139.:
      R4 = PASS R10, DM(I3, M6) = F1;
      JUMP (M14, I12);
