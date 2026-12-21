/* PARALLAX v1. C99. Each live agent owns one px_state. Work may be reused serially. */
#ifndef PARALLAX_H
#define PARALLAX_H
#include <stdint.h>
#include <stddef.h>
#ifdef _WIN32
#define PX __declspec(dllexport)
#else
#define PX
#endif
#define PX_NONE UINT32_C(0xffffffff)
#define PX_FULL UINT32_C(0x1ffffff)
#define PX_WORDS 7256
enum px_mode { PX_BASE, PX_MAPPER, PX_BENEFIT };
enum px_why { PX_LOCAL, PX_REVOKE, PX_SOLUTION, PX_AGREE, PX_PROBE, PX_HINT, PX_LOCAL_GRU };
enum px_status { PX_INVALID=-1, PX_EMPTY=0, PX_VALID=1 };
typedef struct {
    uint32_t prev, known, bits, diff[2], flags[2];
    uint16_t conflicts;
    uint8_t axes, count[2], age[2], moved, mismatch;
} px_evidence;
typedef struct {
    float h[28], donor[28];
    px_evidence ev;
    uint32_t hint;
    uint8_t map[113], mode, tick, probes, revoked, used;
    int8_t last, status;
} px_state;
typedef union {
    struct { float wall[25], next[28]; } gru;
    uint8_t queue[225];
} px_work;
typedef struct {
    float scores[4], advice_scores[4];
    uint32_t known, bits;
    int8_t action, local_gru, donor, fallback, active, reject, probe, reason, calls, axes;
} px_output;
typedef struct { float w[PX_WORDS]; } px_model;
typedef struct {
    px_evidence ev;
    uint8_t done, frames;
} px_sender;

PX size_t px_size(unsigned part);
PX int px_unpack(px_model *m, const uint8_t *pico, size_t n);
PX int px_decode(const uint8_t *p, size_t n, uint32_t *mask);
PX int px_encode(uint32_t mask, uint8_t out[4]);
PX void px_sender_init(px_sender *s);
PX int px_observe(px_sender *s, uint32_t raw, int apex_motion);
PX int px_finish(px_sender *s, uint8_t out[4]);
PX void px_init(px_state *s, int mode);
PX int px_reset(px_state *s, const uint8_t *packet, size_t n);
PX void px_copy(px_state *dest, const px_state *src);
PX int px_step(px_state *s, const px_model *m, const float obs[55], px_work *work, px_output *out);
PX int px_replay(px_state *s, const px_model *m, const uint8_t packet[4],
                 const float *obs, size_t n, unsigned reps, px_work *work, px_output *out);
#endif
