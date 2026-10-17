"""Run actual core sources against host register/USB doubles, never hardware."""
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest

CORE = Path(__file__).resolve().parents[1] / 'hardware/firefly/ch32/cores/arduino'


def portable_source(path):
    # The host compiler cannot assemble WCH interrupt entry/exit instructions.
    return re.sub(r'__attribute__\(\(interrupt\("WCH-Interrupt-fast"\)\)\)', '', path.read_text())


class CoreTests(unittest.TestCase):
    def build_run(self, files, flags=()):
        compiler = shutil.which('clang++') or shutil.which('g++')
        self.assertIsNotNone(compiler)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name, content in files.items():
                (root / name).write_text(content)
            sources = [str(root / n) for n in files if n.endswith('.cpp')]
            result = subprocess.run([compiler, '-std=c++14', '-I', str(root), *flags,
                                     *sources, '-o', str(root / 'test')], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            subprocess.run([str(root / 'test')], check=True, capture_output=True)

    def test_micros_counts_up_pending_tick_and_wrap(self):
        mock = '''#pragma once
#include <stdint.h>
#define __IO volatile
#define WEAK __attribute__((weak))
struct Timer { volatile uint32_t CTLR, SR; volatile uint64_t CNT, CMP; };
extern Timer timer;
#define SysTick (&timer)
'''
        self.build_run({'clock.cpp': portable_source(CORE/'ch32/clock.c').replace('void osSystickHandler() __attribute__((weak, alias("noOsSystickHandler")));', 'void osSystickHandler() {}'),
                        'backup.h': mock, 'clock.h': '', 'core_riscv_ch32yyxx.h': '',
                        'ch32yyxx_rcc.h': '', 'test.cpp': '''
#include "backup.h"
#include <cassert>
Timer timer{};
extern "C" { uint32_t getCurrentMicros(); extern volatile uint64_t msTick; }
int main() {
 timer.CMP=47999; msTick=100; timer.SR=0;
 timer.CNT=0; assert(getCurrentMicros()==100000);
 timer.CNT=480; assert(getCurrentMicros()==100010);
 timer.CNT=960; assert(getCurrentMicros()==100020);
 timer.CNT=47999; assert(getCurrentMicros()==100999);
 timer.SR=1; assert(getCurrentMicros()==100999);
 timer.CNT=0; assert(getCurrentMicros()==101000);
 timer.CNT=480; assert(getCurrentMicros()==101010);
 timer.SR=0; msTick=101; assert(getCurrentMicros()==101010);
 msTick=4294967; timer.CNT=14400; uint32_t a=getCurrentMicros();
 timer.CNT=19200; uint32_t b=getCurrentMicros(); assert(uint32_t(b-a)==100);
 msTick=0xffffffffu; timer.CNT=47999; a=getCurrentMicros();
 msTick=0x100000000ull; timer.CNT=0; b=getCurrentMicros(); assert(uint32_t(b-a)==1);
}
'''}, ['-DCH32X035'])

    def test_usb_lifecycle_and_factory_boot_selection(self):
        arduino = '''#pragma once
#include <stdint.h>
#include <stddef.h>
#include "FireFLYUSB.h"
#define RCC_APB2Periph_AFIO 1
#define RCC_APB2Periph_GPIOC 2
#define RCC_AHBPeriph_USBFS 4
#define ENABLE 1
#define GPIO_Remap_SWJ_Disable 1
#define GPIO_Pin_16 (1u<<16)
#define GPIO_Pin_17 (1u<<17)
#define GPIO_Mode_IN_FLOATING 1
#define GPIO_Mode_IPU 2
#define USBFS_IRQn 1
#define USBFSWakeUp_IRQn 2
#define RCC_RMVF 1
#define Start_Mode_BOOT 0x4000u
#define CFG_TUD_CDC_TX_BUFSIZE 256
struct GPIO_InitTypeDef { uint32_t GPIO_Pin, GPIO_Mode; };
struct Regs { uint32_t CTLR=0, INT_EN=1, BASE_CTRL=1, RSTSCKR=0, KEYR=0, BOOT_MODEKEYR=0, STATR=0; };
extern Regs afio,usb,rcc,flash;
#define AFIO (&afio)
#define USBFSD (&usb)
#define RCC (&rcc)
#define FLASH (&flash)
#define GPIOC nullptr
extern uint32_t now, bootMode;
extern bool resetRequested, disconnected, irqDisabled;
inline uint32_t millis(){return now++;}
inline void RCC_APB2PeriphClockCmd(int,int){}
inline void RCC_AHBPeriphClockCmd(int,int){}
inline void GPIO_PinRemapConfig(int,int){}
inline void GPIO_Init(void*,GPIO_InitTypeDef*){}
inline void __disable_irq(){irqDisabled=true;}
inline void NVIC_DisableIRQ(int){}
inline void SystemReset_StartMode(uint32_t mode){bootMode=mode;}
inline void NVIC_SystemReset(){resetRequested=true;throw 1;}
'''
        stream = '''#pragma once
#include <stddef.h>
#include <stdint.h>
class Print { public: virtual size_t write(uint8_t)=0; virtual size_t write(const uint8_t*,size_t)=0; };
class Stream: public Print { public: virtual int available()=0; virtual int read()=0; virtual int peek()=0; virtual void flush()=0; };
'''
        tusb = '''#pragma once
#include "Arduino.h"
#define TUSB_ROLE_DEVICE 1
#define TUSB_SPEED_FULL 1
struct tusb_rhport_init_t { int role,speed; };
struct cdc_line_coding_t { uint32_t bit_rate; };
extern uint32_t baud; extern bool connected; extern unsigned starts,tasks;
inline void tud_int_handler(int){}
inline bool tusb_init(int,const tusb_rhport_init_t*){++starts;return true;}
inline void tud_disconnect(){disconnected=true;}
inline void tud_task(){++tasks;}
inline bool tud_cdc_connected(){return connected;}
inline unsigned tud_cdc_write_flush(){return 0;}
inline unsigned tud_cdc_write_available(){return 256;}
inline unsigned tud_cdc_available(){return 0;}
inline int tud_cdc_read_char(){return -1;}
inline bool tud_cdc_peek(uint8_t*){return false;}
inline size_t tud_cdc_write(const uint8_t*,size_t n){return n;}
inline void tud_cdc_n_get_line_coding(uint8_t,cdc_line_coding_t* c){c->bit_rate=baud;}
'''
        main = '''#include "Arduino.h"
#include "tusb.h"
#include <cassert>
Regs afio,usb,rcc,flash;
uint32_t now=100,bootMode=0,baud=115200;
bool resetRequested=false,disconnected=false,irqDisabled=false,connected=true;
unsigned starts=0,tasks=0;
extern "C" void tud_cdc_line_state_cb(uint8_t,bool,bool);
int main(){
 FireFLYUSB_begin(); FireFLYUSB_begin(); assert(starts==1);
#if FIREFLY_USB_SUPPLY_MV == 3300
 assert((afio.CTLR & 0xcf)==0xcc);
#else
 assert((afio.CTLR & 0xcf)==0x88);
#endif
 SerialUSB.end(); assert(bool(SerialUSB)); assert(tasks>0);
 const uint8_t message[]={1,2,3}; assert(SerialUSB.write(message,3)==3);
 connected=false; assert(SerialUSB.write(message,3)==0); connected=true;
 tud_cdc_line_state_cb(0,false,false); now+=50; FireFLYUSB_task(); assert(!resetRequested);
 baud=1200; tud_cdc_line_state_cb(0,true,false); now+=50; FireFLYUSB_task(); assert(!resetRequested);
 tud_cdc_line_state_cb(1,false,false); now+=50; FireFLYUSB_task(); assert(!resetRequested);
 tud_cdc_line_state_cb(0,false,false); FireFLYUSB_task(); assert(!resetRequested);
 now+=31;
 try {FireFLYUSB_task();assert(false);}catch(int){}
 assert(resetRequested && disconnected && irqDisabled);
 assert(bootMode==0x4000u); assert(usb.INT_EN==0 && usb.BASE_CTRL==0);
 assert((afio.CTLR & 0x8f)==0);
}
'''
        files={'usb.cpp':portable_source(CORE/'FireFLYUSB.cpp'),
               'FireFLYUSB.h':(CORE/'FireFLYUSB.h').read_text(),
               'Arduino.h':arduino,'Stream.h':stream,'tusb.h':tusb,'test.cpp':main}
        for supply in (3300,5000):
            with self.subTest(supply=supply):
                self.build_run(files,[f'-DFIREFLY_USB_SUPPLY_MV={supply}', '-DFIREFLY_CASTELLATED'])

if __name__ == '__main__': unittest.main()
