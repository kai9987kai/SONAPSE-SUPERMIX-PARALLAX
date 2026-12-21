/* Windows ARM64 measurement driver. Only the controller and model are production data.
   Commands on a private pipe carry one factual episode or one donor observation trace. */
#include "parallax.h"
#ifndef _WIN32
#error This harness uses the Windows pipe and performance counter APIs.
#endif
typedef unsigned long DWORD;
typedef void *HANDLE;
__declspec(dllimport) HANDLE __stdcall GetStdHandle(DWORD);
__declspec(dllimport) int __stdcall ReadFile(HANDLE,void *,DWORD,DWORD *,void *);
__declspec(dllimport) int __stdcall WriteFile(HANDLE,const void *,DWORD,DWORD *,void *);
__declspec(dllimport) void __stdcall ExitProcess(unsigned);
extern int memcmp(const void *,const void *,size_t);
extern uint64_t px_frequency(void);
extern int px_bench(const px_model *,const uint8_t[4],const float *,size_t,unsigned,uint64_t *);
static HANDLE in_handle,out_handle;
static px_model model;
static uint8_t packed[4888];
static float views[60*55];
static uint64_t ticks[60*3];
static px_state live,saved,again;
static px_work work;
static px_sender sender;
static px_output decision,repeat;
static uint8_t results[60*276];

static void receive(void *buf,DWORD n) {
    uint8_t *p=(uint8_t *)buf;
    while(n) {
        DWORD got=0;
        if(!ReadFile(in_handle,p,n,&got,NULL)||!got) ExitProcess(11);
        p+=got;
        n-=got;
    }
}
static void send(const void *buf,DWORD n) {
    const uint8_t *p=(const uint8_t *)buf;
    while(n) {
        DWORD sent=0;
        if(!WriteFile(out_handle,p,n,&sent,NULL)||!sent) ExitProcess(12);
        p+=sent;
        n-=sent;
    }
}
static void transfer(uint8_t *q,const void *buf,unsigned n) {
    const uint8_t *p=(const uint8_t *)buf;
    unsigned i;
    for(i=0;i<n;++i) q[i]=p[i];
}
static void episode(unsigned mode,unsigned count,const uint8_t packet[4],unsigned n) {
    unsigned i;
    int32_t status;
    int err=0;
    if(count>60||!count||mode>2||n>5) ExitProcess(21);
    receive(views,count*220);
    px_init(&live,(int)mode);
    status=px_reset(&live,packet,n);
    for(i=0;i<count;++i) {
        const float *x=views+55*i;
        uint8_t *q=results+i*276;
        int a;
        if(i==2) px_copy(&saved,&live);
        a=px_step(&live,&model,x,&work,&decision);
        if(a<0) {err=a;break;}
        if(i==2) {
            px_copy(&again,&saved);
            if(a!=px_step(&again,&model,x,&work,&repeat)||
               memcmp(&live,&again,sizeof(live))||memcmp(&decision,&repeat,sizeof(decision)))
                ExitProcess(22);
        }
        transfer(q,&decision,sizeof(decision));
        transfer(q+52,live.h,sizeof(live.h));
        transfer(q+164,live.donor,sizeof(live.donor));
    }
    send(&status,4);
    send(&i,4);
    send(&err,4);
    send(results,276*i);
}
void px_entry(void) {
    uint32_t hdr[4];
    uint8_t packet[5];
    uint64_t metadata[7];
    unsigned i;
    in_handle=GetStdHandle((DWORD)-10);
    out_handle=GetStdHandle((DWORD)-11);
    receive(packed,sizeof(packed));
    if(sizeof(px_output)!=52||sizeof(int)!=4||sizeof(float)!=4||
       px_unpack(&model,packed,sizeof(packed))) ExitProcess(13);
    for(i=0;i<6;++i) metadata[i]=px_size(i);
    metadata[6]=px_frequency();
    send(metadata,sizeof(metadata));
    send(&model,sizeof(model));
    for(;;) {
        receive(hdr,sizeof(hdr));
        if(!hdr[0]) ExitProcess(0);
        if(hdr[0]==1) {
            int32_t pair[2];
            if(hdr[1]>128) ExitProcess(14);
            px_sender_init(&sender);
            for(i=0;i<hdr[1];++i) {
                receive(pair,sizeof(pair));
                if(px_observe(&sender,(uint32_t)pair[0],pair[1])) ExitProcess(15);
            }
            if(px_finish(&sender,packet)||px_observe(&sender,0,-1)!=-1) ExitProcess(16);
            send(packet,4);
        } else if(hdr[0]==2) {
            receive(packet,5);
            episode(hdr[1],hdr[2],packet,hdr[3]);
        } else if(hdr[0]==3) {
            if(!hdr[1]||hdr[1]>60) ExitProcess(17);
            receive(packet,4);
            receive(views,hdr[1]*220);
            if(px_bench(&model,packet,views,hdr[1],hdr[2],ticks)) ExitProcess(18);
            send(ticks,hdr[1]*24);
        } else ExitProcess(19);
    }
}
