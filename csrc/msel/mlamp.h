/* Lamps in MACHINE SEL and the short lists (mlamp.c) */
#ifndef MLAMP_H
#define MLAMP_H

struct ml_set {                                 /* a list's lamps (dnfw.waverider.msel *_lamps) */
    const char *const *name;                    /* each lamp's name */
    int n;                                      /* how many */
    const unsigned char *of;                    /* of[type]: the type's lamp, 255 none */
    int top;                                    /* of's length */
    const unsigned char *star;                  /* star[type] (top long): 1 = 16 voices do not fit (plugins.md 7.1) */
};

extern struct ml_set msel_mset;                 /* (its n: mgenie.c new_lamp adds RIFT and LAMPS) */
extern const char *msel_row_names[][3];         /* stock's machine names by type: long, short, third */
extern const struct ml_set msel_fset, msel_iset, msel_f2set, msel_sset;
extern unsigned int msel_list[];
extern unsigned int *msel_list_end;

int ml_lamp(const struct ml_set *s, int type);  /* TYPE's lamp, -1 none */
extern const char *ml_unknown;                  /* (item 8) the "?" row's text: "?NAME" or "?" (msel.c sets it) */
const char *mg_missing(unsigned int sound, int t);   /* mgenie.c: "?NAME" from SOUND's WT_GENIE, else "?" */
const unsigned char *mg_desc3(int t);               /* mgenie.c: (plugins.md 10.9 #6) type T's class 3 description, or 0 */
const char *mg3_rift_name(int t);                   /* mgenie.c: a RIFT type's whole name, lamp in or not; 0: T is none */
int mg3_rift_in(void);                              /* mgenie.c: 1 when a RIFT machine's lamp is in */
int mg_md_missing(void);                           /* mgenie.c: (2.0 stage 4) 1 when the md lamp is not in */
int msel_group(int type);                       /* stock's group(type): the lamp + 1, 0 none */
int msel_mrows_now(signed char *rows);          /* the machine page's rows as stock's (2 * MSEL_LIST_MAX room) */
/* FUNC + UP / DOWN: the first row of the lamp before (D < 0) / after AT's; AT when there is none */
int ml_jump(const signed char *rows, int n, int at, const struct ml_set *s, int d);
/* ROWS (N, dividers < 0) in two columns: the lamps, the cursor lamp's entries (NAME, ICON by type); AT the cursor's
 * row, MINE the track's type */
void ml_draw(void *c, const signed char *rows, int n, const char *const *name, const unsigned char (*icon)[5], int at,
             int mine, const struct ml_set *s);

#endif
