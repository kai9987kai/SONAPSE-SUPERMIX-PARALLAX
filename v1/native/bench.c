/* Benchmark harness only. Excluded from production code and memory.
   Every policy gets identical physical prefixes. Time a single call with a warm model. */
#ifndef _WIN32
#define _POSIX_C_SOURCE 200809L
#include <time.h>
#endif
#include "parallax.h"
#ifdef _WIN32
__declspec(dllimport) int __stdcall QueryPerformanceCounter(long long *);
__declspec(dllimport) int __stdcall QueryPerformanceFrequency(long long *);
static uint64_t now(void) {
    long long x;
    QueryPerformanceCounter(&x);
    return (uint64_t)x;
}
PX uint64_t px_frequency(void) {
    long long x;
    QueryPerformanceFrequency(&x);
    return (uint64_t)x;
}
#else
static uint64_t now(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC,&t);
    return (uint64_t)t.tv_sec*1000000000u+(uint64_t)t.tv_nsec;
}
PX uint64_t px_frequency(void) { return 1000000000u; }
#endif

PX int px_bench(const px_model *m,const uint8_t packet[4],const float *obs,size_t n,
                unsigned offset,uint64_t *ticks) {
    px_state state[3];
    px_work work;
    px_output out;
    size_t t;
    int j;
    for(j=0;j<3;++j) {
        px_init(&state[j],j);
        px_reset(&state[j],packet,4);
    }
    if(n>60) return -1;
    for(t=0;t<n;++t) {
        int prev=-1;
        const float *x=obs+55*t;
        for(j=0;j<4;++j) if(x[50+j]>.5f) prev=j;
        for(j=0;j<3;++j) {
            unsigned k=((unsigned)t+offset+(unsigned)j)%3;
            uint64_t a,b;
            int res;
            state[k].last=(int8_t)prev;
            a=now();
            res=px_step(&state[k],m,x,&work,&out);
            b=now();
            if(res<0) return -2;
            ticks[3*t+k]=b-a;
        }
    }
    return 0;
}
