/* Original implementation for the fixed Core28 and PARALLAX controller.
   The caller verifies the complete PICO hash before px_unpack. No heap allocation. */
#include "parallax.h"
#ifdef PX_FREESTANDING
extern float expf(float);
extern float tanhf(float);
extern void *memset(void *, int, size_t);
extern void *memcpy(void *, const void *, size_t);
#ifdef _WIN32
int _fltused = 0;
#endif
#else
#include <math.h>
#include <string.h>
#endif
#define CENTER (1u<<12)
#define FLAG (1u<<25)
#define W_I 0
#define W_H 4620
#define B_I 6972
#define B_H 7056
#define HEAD 7140
#define B_O 7252
static const uint8_t near_cell[4]={7,17,11,13};
static const int8_t delta[4]={-15,15,-1,1};
static const uint8_t convert[4]={0,3,1,2};

size_t px_size(unsigned k) {
    switch (k) {
        case 0: return sizeof(px_state);
        case 1: return sizeof(px_work);
        case 2: return sizeof(px_output);
        case 3: return sizeof(px_model);
        case 4: return sizeof(px_sender);
        case 5: return sizeof(px_evidence);
        default: return 0;
    }
}
static unsigned count(uint32_t v) {
    unsigned c=0;
    while(v) { v&=v-1u; ++c; }
    return c;
}
static float half(const uint8_t *p) {
    unsigned a=p[0]+256u*p[1], exponent=(a>>10)&31u;
    union { uint32_t u; float f; } x;
    if (!exponent) {
        x.f=(float)(a&1023u)*0x1p-24f;
    } else {
        x.u=((exponent+112u)<<23)|((a&1023u)<<13);
    }
    return (a&32768u)?-x.f:x.f;
}
static void matrix(float *w,const uint8_t *s,const uint8_t *p,unsigned rows,unsigned cols) {
    unsigned i;
    for(i=0;i<rows*cols;++i) {
        int q=(p[i/2]>>(4*(i%2)))&15;
        w[i]=(float)(q>7?q-16:q)*half(s+2*(i/cols));
    }
}
int px_unpack(px_model *m,const uint8_t *p,size_t n) {
    int i;
    if(!m||!p||n!=4888||p[0]!='P'||p[1]!='I'||p[2]!='C'||p[3]!='O'||
       p[4]!=1||p[5]||p[6]||p[7]||p[8]!=96||p[9]!=2||p[10]||p[11]) return -1;
    p+=624;
    matrix(m->w+W_I,p,p+168,84,55);
    matrix(m->w+W_H,p+2480,p+2648,84,28);
    matrix(m->w+HEAD,p+4160,p+4168,4,28);
    for(i=0;i<84;++i) {
        m->w[B_I+i]=half(p+3824+2*i);
        m->w[B_H+i]=half(p+3992+2*i);
    }
    for(i=0;i<4;++i) m->w[B_O+i]=half(p+4224+2*i);
    return 0;
}
int px_decode(const uint8_t *p,size_t n,uint32_t *mask) {
    uint32_t v;
    if(!mask) return PX_INVALID;
    *mask=PX_NONE;
    if(!p||n!=4) return PX_INVALID;
    v=(uint32_t)p[0]|((uint32_t)p[1]<<8)|((uint32_t)p[2]<<16)|((uint32_t)p[3]<<24);
    if(v==0) return PX_EMPTY;
    if((v>>25)!=1) return PX_INVALID;
    *mask=v&PX_FULL;
    return PX_VALID;
}
int px_encode(uint32_t mask,uint8_t out[4]) {
    unsigned i;
    uint32_t v;
    if(!out||(mask!=PX_NONE&&mask>PX_FULL)) return -1;
    v=mask==PX_NONE?0u:mask|FLAG;
    for(i=0;i<4;++i) out[i]=(uint8_t)(v>>(8*i));
    return 0;
}
static uint32_t edge(unsigned axis) { return axis?0xf7bdefu:0xfffffu; }
static uint32_t sig(uint32_t mask,unsigned a) {
    return (mask^(mask>>(a?1:5)))&edge(a);
}
static void restart(px_evidence *e,uint32_t raw) {
    e->axes=e->age[0]=e->age[1]=0;
    e->diff[0]=e->diff[1]=0;
    e->known=raw==PX_NONE?0:CENTER;
    e->bits=raw&e->known;
}
static int propagate(px_evidence *e,uint32_t raw) {
    uint32_t known=CENTER,bits=raw&CENTER;
    unsigned n,a;
    for(n=0;n<25;++n) {
        uint32_t before=known;
        for(a=0;a<2;++a) if(e->axes&(1u<<a)) {
            unsigned k=a?1:5;
            uint32_t l=(known&edge(a))<<k, r=(known>>k)&edge(a);
            uint32_t add=(((bits^e->diff[a])<<k)&l)|(((bits>>k)^e->diff[a])&r);
            bits|=add&~known;
            known|=l|r;
        }
        if(before==known||known==PX_FULL) break;
    }
    for(a=0;a<2;++a) if(e->axes&(1u<<a)) {
        if((sig(bits,a)^e->diff[a])&known&(known>>(a?1:5))) return -1;
    }
    e->bits=bits;
    e->known=known;
    return 0;
}
static void update(px_evidence *e,uint32_t raw,int cmd,uint32_t hint,uint32_t res,int executed) {
    uint32_t old=e->prev;
    unsigned a;
    int dirty=0;
    e->prev=raw;
    e->moved=e->mismatch=0;
    if(raw==PX_NONE) { restart(e,raw); return; }
    if(hint!=PX_NONE) e->mismatch=(uint8_t)(((raw^hint)&(res|CENTER))!=0);
    if(old==PX_NONE) { restart(e,raw); return; }
    if((raw^old)&CENTER) {
        ++e->conflicts; e->mismatch=1; restart(e,raw); return;
    }
    for(a=0;a<2;++a) if(e->axes&(1u<<a)) {
        ++e->age[a];
        if(!executed&&e->age[a]>16) {
            e->axes&=(uint8_t)~(1u<<a);
            e->diff[a]=0;
            dirty=1;
        }
    }
    if(cmd>=0&&(executed||old!=raw)) {
        uint32_t d,conflict;
        unsigned k;
        e->moved=1;
        a=(unsigned)cmd>>1;
        k=a?1:5;
        d=((cmd&1)?((old>>k)^raw):(old^(raw>>k)))&edge(a);
        if(hint!=PX_NONE&&d!=sig(hint,a)) e->mismatch=1;
        ++e->count[a];
        conflict=(e->axes&(1u<<a))?(d^e->diff[a]):0;
        if(conflict) {
            e->flags[a]|=conflict;
            e->conflicts=(uint16_t)(e->conflicts+count(conflict));
            restart(e,raw); return;
        }
        if(!(e->axes&(1u<<a))) {
            e->axes|=(uint8_t)(1u<<a);
            e->diff[a]=d;
            dirty=1;
        }
        e->age[a]=0;
    }
    if((dirty && propagate(e,raw)!=0)||((raw^e->bits)&res&e->known)) {
        ++e->conflicts; restart(e,raw);
    }
}
void px_sender_init(px_sender *s) {
    memset(s,0,sizeof(*s));
    s->ev.prev=PX_NONE;
}
int px_observe(px_sender *s,uint32_t raw,int motion) {
    if(!s||s->done||s->frames>=128||motion< -1||motion>3||raw>PX_FULL) return -1;
    update(&s->ev,raw,motion<0?-1:convert[motion],PX_NONE,0,1);
    ++s->frames;
    return 0;
}
int px_finish(px_sender *s,uint8_t out[4]) {
    if(!s||s->done||!out) return -1;
    s->done=1;
    return px_encode(s->ev.known==PX_FULL?s->ev.bits:PX_NONE,out);
}
static uint32_t local_mask(const px_evidence *e,uint32_t raw,uint32_t res) {
    uint32_t seed=e->bits,common=PX_FULL,base=e->bits|(raw&res),toggle[4];
    unsigned a,i,j,n=0;
    if(e->known==PX_FULL) return e->bits;
    if(!e->axes) return base;
    a=e->axes==2;
    for(i=0;i<5;++i) if(i!=2) {
        unsigned parity=0;
        toggle[n]=0;
        for(j=0;j<5;++j) {
            unsigned k=a?5*i+j:i+5*j;
            toggle[n]|=1u<<k;
            seed|=parity<<k;
            parity^=(e->diff[a]>>k)&1u;
        }
        ++n;
    }
    n=0;
    for(i=0;i<16;++i) {
        uint32_t m=seed;
        for(j=0;j<4;++j) if(i&(1u<<j)) m^=toggle[j];
        if((!m||count(m)==5)&&!((m^raw)&res)) {
            common&=m;
            ++n;
        }
    }
    return n?common:base;
}

/* Sliding egocentric map. A nibble stores 0..3 as unknown, wall, free or goal.
   During BFS, 4..7 and 8..11 are reached free and goal cells plus their first
   direction. Blocked and unknown cells are never enqueued. */
static unsigned cell_get(const uint8_t *map,int pos) {
    return (map[pos>>1]>>((pos&1)*4))&15u;
}
static void cell_set(uint8_t *map,int pos,unsigned v) {
    unsigned shift=(unsigned)(pos&1)*4;
    uint8_t *p=map+(pos>>1);
    *p=(uint8_t)((*p&~(15u<<shift))|(v<<shift));
}
static unsigned cell_type(unsigned v) {
    return v>=8?3u:(v>=4?2u:v);
}
static int inside(int cell,int a) {
    if(a==0) return cell>=15;
    if(a==1) return cell<210;
    if(a==2) return cell%15>0;
    return cell%15<14;
}
static int map_action(px_state *s,uint32_t walls,uint32_t resources,px_work *work) {
    int j,a,first,option=-1,head=0,tail=0;
    uint8_t *map=s->map,*q=work->queue;
    for(j=0;j<225;++j) {
        int i=(s->ev.moved&&delta[(int)s->last]<0)?224-j:j;
        if(s->ev.moved) {
            a=s->last;
            cell_set(map,i,inside(i,a)?cell_type(cell_get(map,i+delta[a])):0);
        } else cell_set(map,i,cell_type(cell_get(map,i)));
    }
    for(j=0;j<25;++j) {
        int idx=80+(j/5)*15+j%5;
        cell_set(map,idx,(resources&(1u<<j))?3u:((walls&(1u<<j))?1u:2u));
    }
    cell_set(map,112,4u);
    q[tail++]=112;
    while(head<tail) {
        int pos=q[head++];
        unsigned code=cell_get(map,pos);
        first=(pos==112)?-1:(int)(code&3u);
        if(code>=8&&first>=0) return first;
        for(a=0;a<4;++a) {
            int target=pos+delta[a];
            if(!inside(pos,a)) {
                if(first>=0&&option<0) option=first;
                continue;
            }
            code=cell_get(map,target);
            if(code>=4) continue;
            if(!code) {
                if(first>=0&&option<0) option=first;
            } else if(code!=1) {
                cell_set(map,target,(code==3?8u:4u)+(unsigned)(first>=0?first:a));
                q[tail++]=(uint8_t)target;
            }
        }
    }
    return option>=0?option:(s->tick/2)%4;
}
static float dot(const float *a,const float *b,int n) {
    int i;
    float val=0;
    for(i=0;i<n;++i) val+=a[i]*b[i];
    return val;
}
static float linear_input(const px_model *m,px_work *work,const float *obs,int r) {
    const float *w=m->w+W_I+55*r;
    float sum=dot(w,work->gru.wall,25);
    int i;
    for(i=25;i<55;++i) sum+=w[i]*obs[i];
    return sum+m->w[B_I+r];
}
static float recurrent(const px_model *m,const float *h,int r) {
    return dot(m->w+W_H+28*r,h,28)+m->w[B_H+r];
}
static int forward(float *h,const px_model *m,const float *obs,uint32_t word,
                   uint32_t missing,px_work *work,float *logits) {
    int i,best=0;
    for(i=0;i<25;++i) {
        work->gru.wall[i]=(missing&(1u<<i))?.5f:(float)((word>>i)&1u);
    }
    for(i=0;i<28;++i) {
        float r=1.0f/(1.0f+expf(-(linear_input(m,work,obs,i)+recurrent(m,h,i))));
        float z=1.0f/(1.0f+expf(-(linear_input(m,work,obs,i+28)+recurrent(m,h,i+28))));
        float n=tanhf(linear_input(m,work,obs,i+56)+r*recurrent(m,h,i+56));
        work->gru.next[i]=(1.0f-z)*n+z*h[i];
    }
    memcpy(h,work->gru.next,28*sizeof(float));
    for(i=0;i<4;++i) {
        logits[i]=dot(m->w+HEAD+28*i,h,28)+m->w[B_O+i];
        if(logits[i]>logits[best]) best=i;
    }
    return best;
}
static int select_move(px_state *s,px_output *out,uint32_t local,uint32_t donor,uint32_t resources) {
    int la=out->local_gru,da=out->donor;
    int a,priority=-1,best=-1,worth=0,disputed=0,any_gain=0;
    uint32_t rival=s->hint^s->ev.bits;
    uint32_t exits=(local^donor)&((1u<<near_cell[la])|(1u<<near_cell[da]));
    if(la==da) { out->reason=PX_AGREE; return la; }
    for(a=0;a<4;++a) {
        unsigned axis=(unsigned)a>>1;
        uint32_t bit=1u<<near_cell[a],d=sig(rival,axis);
        int unseen=!(s->ev.axes&(1u<<axis));
        int n=(int)count(d);
        int relevant=(int)count((d|(d<<(axis?1:5)))&exits);
        int gain=unseen*(4*relevant+(n<3?n:3));
        int probability=(resources&bit)?100:10+40*((!(local&bit))+(!(donor&bit)));
        int cost=(a==la?0:(a==da?1:2))+((resources&(1u<<near_cell[la]))&&a!=la?2:0);
        int score=(gain>0)*10000+unseen*5000+probability*32+(a==la)*8-cost;
        any_gain|=gain;
        if(score>priority) {
            priority=score; best=a; worth=probability*gain-70*cost; disputed=relevant;
        }
    }
    if(s->probes<2&&s->tick<8&&disputed&&worth>=35) {
        ++s->probes; out->probe=1; out->reason=PX_PROBE; return best;
    }
    out->reason=any_gain?PX_HINT:PX_LOCAL_GRU;
    return any_gain?da:la;
}
void px_init(px_state *s,int mode) {
    memset(s,0,sizeof(*s));
    s->mode=(uint8_t)mode;
    s->hint=s->ev.prev=PX_NONE;
    s->last=-1;
}
int px_reset(px_state *s,const uint8_t *p,size_t n) {
    if(!s) return -1;
    px_init(s,s->mode);
    s->status=(int8_t)px_decode(p,n,&s->hint);
    if(s->mode!=PX_BENEFIT) s->hint=PX_NONE;
    return s->status;
}
void px_copy(px_state *dest,const px_state *src) {
    if(dest!=src) memcpy(dest,src,sizeof(*src));
}
int px_step(px_state *s,const px_model *m,const float x[55],px_work *work,px_output *o) {
    uint32_t raw=0,res=0,missing=0,local,hint;
    int i,prev=-1;
    if(!s||!x||!work||!o||!m||s->tick>=60||s->mode>PX_BENEFIT) return -1;
    for(i=0;i<55;++i) {
        if(x[i]!=0.f&&x[i]!=1.f&&!(i<25&&x[i]==-1.f)) return -2;
        if(i<25) {
            if(x[i]==1.f) raw|=1u<<i;
            if(x[i]<0.f) missing|=1u<<i;
        } else if(i<50) {
            if(x[i]==1.f) res|=1u<<(i-25);
        } else if(i<54&&x[i]==1.f) {
            if(prev>=0) return -3;
            prev=i-50;
        }
    }
    if(prev!=s->last) return -4;
    memset(o,0,sizeof(*o));
    o->donor=o->local_gru=o->fallback=-1;
    if(s->mode==PX_BASE) {
        o->action=(int8_t)forward(s->h,m,x,raw,missing,work,o->scores);
        o->local_gru=o->action;
        o->calls=1;
    } else {
        hint=s->revoked?PX_NONE:s->hint;
        update(&s->ev,missing?PX_NONE:raw,prev,hint,res,0);
        o->known=s->ev.known;
        o->bits=s->ev.bits;
        o->axes=(int8_t)s->ev.axes;
        o->reject=(int8_t)(hint!=PX_NONE&&(s->ev.mismatch||missing||
                   (s->ev.known==PX_FULL&&s->ev.bits!=hint)));
        s->revoked|=(uint8_t)o->reject;
        o->active=(int8_t)(hint!=PX_NONE&&!s->revoked&&s->ev.known!=PX_FULL);
        local=(raw^(missing?0:local_mask(&s->ev,raw,res)))&~(CENTER|res);
        missing&=~(CENTER|res);
        o->fallback=(int8_t)map_action(s,local,res,work);
        if(s->mode==PX_BENEFIT) {
            if(o->active&&!s->used) memcpy(s->donor,s->h,sizeof(s->h));
            o->local_gru=(int8_t)forward(s->h,m,x,local,missing,work,o->scores);
            o->calls=1;
        }
        if(o->active) {
            s->used=1;
            o->donor=(int8_t)forward(s->donor,m,x,raw^hint,0,work,o->advice_scores);
            ++o->calls;
            o->action=(int8_t)select_move(s,o,local,raw^hint,res);
        } else {
            o->action=o->fallback;
            o->reason=o->reject?PX_REVOKE:(s->ev.known==PX_FULL?PX_SOLUTION:PX_LOCAL);
        }
    }
    ++s->tick;
    s->last=o->action;
    return o->action;
}
int px_replay(px_state *s,const px_model *m,const uint8_t packet[4],const float *obs,size_t n,
              unsigned reps,px_work *work,px_output *out) {
    unsigned r;
    size_t t;
    int acc=0;
    if(n>60||!n||!obs||reps>100000) return -1;
    for(r=0;r<reps;++r) {
        px_reset(s,packet,4);
        for(t=0;t<n;++t) {
            /* Timing harness only. Supply the same executed command history to every mode. */
            int j;
            s->last=-1;
            for(j=0;j<4;++j) if(obs[t*55+50+(size_t)j]>.5f) s->last=(int8_t)j;
            int a=px_step(s,m,obs+t*55,work,out);
            if(a<0) return a;
            acc+=a;
        }
    }
    return acc;
}
