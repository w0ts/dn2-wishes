#ifndef SMP_DETENTS_H
#define SMP_DETENTS_H

/* A choice control's turns, counted (fmt.c smp_detents; 2026-12-25: one routine for the counts that were each written
 * out, which made the room OCT's code needs: .text must end below .rodata's window, cpage.HOT). DELTA detents turned on
 * the control KEY, NEED detents a choice -> the choices to move (the rest is kept). A turn back, a pause of 2 s or
 * another KEY starts the count again */
struct detents {
    int acc;
    unsigned int at, key;
};
int smp_detents(struct detents *c, int delta, unsigned int key, int need);

#endif
