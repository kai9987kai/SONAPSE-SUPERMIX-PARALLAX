/* Standalone C99 check of the shipped PARALLAX sender and receiver.
   Run from export/c99/verify. Check the file digests in README.md first. */
#include "../parallax.h"
#ifdef PX_FREESTANDING
/* Windows SDK-free test build. The normal C99 build uses the headers below. */
typedef void FILE;
extern FILE *fopen(const char *, const char *);
extern size_t fread(void *, size_t, size_t, FILE *);
extern int fgetc(FILE *);
extern int ferror(FILE *);
extern int fclose(FILE *);
extern int memcmp(const void *, const void *, size_t);
__declspec(dllimport) void __stdcall ExitProcess(unsigned);
#else
#include <stdio.h>
#include <string.h>
#endif

/* These are the test fixture and unpacked shared model, outside agent memory. */
static px_model weights;
static uint8_t model_bytes[4888];
enum { IO_ERROR=20, FORMAT=21, MODEL=22, PACKET=23, RESET=24,
       STEP=25, SNAPSHOT=26, DECISION=27, DIAGNOSTIC=28 };

static uint32_t little(const uint8_t b[4]) {
    return (uint32_t)b[0] | ((uint32_t)b[1]<<8) |
           ((uint32_t)b[2]<<16) | ((uint32_t)b[3]<<24);
}

static int sender(FILE *fp, uint8_t wire[4]) {
    px_sender s;
    int n, i;
    uint8_t expected[4], frame[5];
    if (fread(expected,1,4,fp)!=4) return FORMAT;
    n=fgetc(fp);
    if (n<1 || n>128) return FORMAT;
    px_sender_init(&s);
    for (i=0;i<n;++i) {
        if (fread(frame,1,5,fp)!=5 || frame[4]>4) return FORMAT;
        if (px_observe(&s,little(frame),frame[4]==4 ? -1 : (int)frame[4])) return PACKET;
    }
    if (px_finish(&s,wire) || memcmp(wire,expected,4)) return PACKET;
    return 0;
}

static int receiver(FILE *fp, const uint8_t wire[4], int mode) {
    px_state state, copy;
    px_work work;
    px_output out, again;
    int i, t, prev=-1, n=fgetc(fp);
    if (n<1 || n>60) return FORMAT;
    px_init(&state,mode);
    if (px_reset(&state,wire,4)!=(mode==PX_MAPPER ? PX_EMPTY : PX_VALID)) return RESET;
    for (t=0;t<n;++t) {
        uint8_t frame[27];
        float x[55]={0};
        uint32_t wall, erased, items;
        int cmd;
        if (fread(frame,1,sizeof frame,fp)!=sizeof frame) return FORMAT;
        wall=little(frame);
        erased=little(frame+4);
        items=little(frame+8);
        if ((wall|erased|items)>PX_FULL || (wall&erased) || frame[12]>1) return FORMAT;
        for (i=0;i<25;++i) {
            x[i]=(erased>>i)&1 ? -1.f : (float)((wall>>i)&1);
            x[25+i]=(float)((items>>i)&1);
        }
        /* The preceding actual return value supplies PICO's own command history. */
        if (prev>=0) x[50+prev]=1.f;
        x[54]=(float)frame[12];
        px_copy(&copy,&state);
        cmd=px_step(&state,&weights,x,&work,&out);
        if (cmd<0 || cmd>3 || cmd!=out.action) return STEP;
        if (cmd!=frame[13]) return DECISION;
        if (out.active!=frame[14] || out.probe!=frame[15] || out.reject!=frame[16] ||
            out.axes!=frame[17] || out.reason!=frame[18] || out.calls!=frame[19] ||
            (uint8_t)out.local_gru!=frame[20] || (uint8_t)out.donor!=frame[21] ||
            (uint8_t)out.fallback!=frame[22] || out.known!=little(frame+23)) return DIAGNOSTIC;
        if (px_step(&copy,&weights,x,&work,&again)!=cmd ||
            memcmp(&copy,&state,sizeof state) || memcmp(&again,&out,sizeof out)) return SNAPSHOT;
        prev=cmd;
    }
    return 0;
}

static int vectors(FILE *fp) {
    const uint8_t empty[4]={0,0,0,0};
    uint8_t header[6], wire[4];
    int i, code;
    if (fread(header,1,6,fp)!=6 || memcmp(header,"PXV1",4) ||
        header[4]!=32 || header[5]!=0) return FORMAT;
    for (i=0;i<32;++i) {
        code=sender(fp,wire);
        if (code) return code;
        code=receiver(fp,wire,PX_BENEFIT);
        if (code) return code;
        code=receiver(fp,empty,PX_MAPPER);
        if (code) return code;
    }
    return (fgetc(fp)>=0 || ferror(fp)) ? FORMAT : 0;
}

static int run(void) {
    int code;
    FILE *fp=fopen("../core28_v1.pico","rb");
    if (!fp) return IO_ERROR;
    code=(fread(model_bytes,1,sizeof model_bytes,fp)!=sizeof model_bytes ||
          fgetc(fp)>=0 || ferror(fp)) ? MODEL : 0;
    if (fclose(fp)) return IO_ERROR;
    if (code || px_unpack(&weights,model_bytes,sizeof model_bytes)) return MODEL;
    fp=fopen("replay.pxv","rb");
    if (!fp) return IO_ERROR;
    code=vectors(fp);
    return fclose(fp) ? IO_ERROR : code;
}

#ifdef PX_FREESTANDING
void px_entry(void) { ExitProcess((unsigned)run()); }
#else
int main(void) {
    int code=run();
    if (code) fprintf(stderr,"PARALLAX replay failed with code %d\n",code);
    else puts("Passed 32 packet replays, 64 receiver trajectories and all snapshots.");
    return code;
}
#endif
