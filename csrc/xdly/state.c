/* XDLY's page state, resident (2.2.0, POOL22: dnfw.waverider.cfparts): the page itself (ui.c) is wish-fx's ColdFire
 * module; what the base and the checks read stays in the base. load.c (the DSP load budget) and meter/ready.c (READY)
 * read dlt_state, fxpage/fxp.c the same; the gate reads all three by the C link's symbols. With the lamp absent they keep
 * their values here: TYPE not yet run (-1), the send stock's. */
typedef unsigned int u32;

int dlt_state = -1;   /* -1 not yet run, 0 stock, 1 XDLY */
u32 dlt_placed = 0;   /* times G was written */
int dlt_seen = -1;    /* TYPE as the page last drew it, -1 not yet */
