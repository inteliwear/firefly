#include <cassert>
#include <vector>
#include <cstdio>
struct Write { int port, reg; unsigned value; };
static std::vector<Write> writes;
struct Register {
    int port, reg;
    void operator=(unsigned value) { writes.push_back({port,reg,value}); }
};
struct Port {
    Register BSHR, BCR;
    unsigned INDR;
};
static Port a={{0,0},{0,1},0}, b={{1,0},{1,1},0};
#define GPIOA (&a)
#define GPIOB (&b)
#define GPIO_Pin_2 (1u<<2)
#define GPIO_Pin_6 (1u<<6)
#define GPIO_Pin_12 (1u<<12)
#include "../runtime/pg4_power.h"
int main() {
    // Exercise the actual firmware helper across insertion, removal, and repeated selection.
    for(unsigned sense:{0u,GPIO_Pin_6,GPIO_Pin_6,0u,0u,GPIO_Pin_6}) {
        a.INDR=sense;writes.clear();pg4_power_select();
        assert(writes.size()==3);
        assert(writes[0].port==1&&writes[0].reg==0&&writes[0].value==GPIO_Pin_12);
        assert(writes[1].port==0&&writes[1].reg==0&&writes[1].value==GPIO_Pin_2);
        assert(writes[2].reg==1);
        assert(writes[2].port==(sense?1:0));
        assert(writes[2].value==(sense?GPIO_Pin_12:GPIO_Pin_2));
    }
    puts("PG.4 power helper: both gates off before selecting exactly one USB/battery path");
}
