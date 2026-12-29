/* FDN8's page state, resident (2.2.0, POOL22: dnfw.waverider.cfparts): the page itself (ui.c) is wish-fx's ColdFire
 * module; what the base and the checks read stays in the base. load.c (the DSP load budget) and meter/ready.c (READY)
 * read rvt_state, fxpage/fxp.c the same; the gate reads all three by the C link's symbols. With the lamp absent they keep
 * their values here: TYPE not yet run (-1), the send stock's. */
typedef unsigned int u32;

int rvt_state = -1;   /* -1 not yet run, 0 stock, 1 FDN8 */
u32 rvt_placed = 0;   /* times G was written */
int rvt_seen = -1;    /* TYPE as the page last drew it (0 FDN8, 1 STOCK, 2 LONG), -1 not yet */
