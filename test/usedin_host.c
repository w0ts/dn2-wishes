/* csrc/sampler/usedin.c on this computer (test/test_usedin.py): USEDIN_C is a copy of it whose frame counter is the name
 * below; the library, the identities and the +Drive are arrays here, the sidecars are read by the kit's own sidecar.c. */
#define __attribute__(x)
unsigned char host_ram[SMP_MIRROR_BYTES];
volatile unsigned int host_frames = 1;
#include USEDIN_C

int smp_lib_state = 2, smp_er_lock, host_busy;
static struct { u32 frames, sum, first; int fmt; } lib[MT_IDS_LIB];
int smp_lib_busy(void) { return host_busy; }
int smp_lib_used(int k) { return lib[k].frames != 0; }
int smp_lib_fmt(int k) { return lib[k].fmt; }
u32 smp_lib_sum(int k) { return lib[k].sum; }
u32 smp_lib_frames(int k) { return lib[k].frames; }
u32 smp_lib_first(int k) { return lib[k].first; }
struct mt_ids *smp_uin_ids(void) { return (struct mt_ids *)(SMP_MIRROR + 0x460000u); }
#define ARR(at) ((u32 *)((u8 *)smp_uin_ids() + (at)))
void smp_id_lib_put(int k, u32 hash)
{
    ARR(MT_IDS_IDH)[k] = hash;
    ARR(MT_IDS_IDT)[k] = lib[k].sum ^ lib[k].first * 0x9E3779B1u ^ lib[k].frames * 0x85EBCA6Bu;
    smp_uin_ids()->id_writes++;
}
void host_sample(int k, u32 frames, int fmt, u32 sum)
{
    lib[k].frames = frames, lib[k].fmt = fmt, lib[k].sum = sum, lib[k].first = 1000u + (u32)k;
}
void host_start(void)
{
    struct mt_ids *st = smp_uin_ids();
    st->id_state = 1;
    st->sp_last = -1;
    smp_uin_init();
}
void host_saved(int s) { smp_uin_ids()->sp_writes++, smp_uin_ids()->sp_last = s; }
void host_run(const struct mt_io *io, u32 ticks)              /* the UI loop for TICKS audio frames, a pass every 25 */
{
    for (u32 t = 0; t < ticks; t += 25u) {
        host_frames += 25u;
        smp_uin_poll(io, smp_uin_ids());
    }
}
