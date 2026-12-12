// SPDX-License-Identifier: MIT
#include "ff.h"
#include "abi.h"
#include "ch32x035.h"
#include "ch32x035_rcc.h"
#include "ch32x035_gpio.h"
#include "ch32x035_exti.h"
#include "ch32x035_pwr.h"
#include "ch32x035_awu.h"
#include "ch32x035_flash.h"
#include "ch32x035_iwdg.h"
#include "tusb.h"
static volatile uint32_t ticks;
static volatile int awu_woke, power_changed, app_wake_pending;
static int usb_on, app_running, in_app, app_ready, recover_only;
static uint32_t app_cookie __attribute__((section(".noinit")));
static uint32_t sleep_until;
static int sleeping_forever;
static int factory_pending;
static uint32_t factory_at;
#ifdef FF_PG4
uint32_t ff_pg4_reset_flags;
uint32_t ff_pg4_led[10]; // completed frames, timestamp, R/G/B for each LED
uint32_t ff_pg4_fault[4] __attribute__((section(".noinit")));
static void pg4_capture_fault(uint32_t reason) {
    ff_pg4_fault[0] = reason;
    __asm__ volatile ("csrr %0, mcause" : "=r" (ff_pg4_fault[1]));
    __asm__ volatile ("csrr %0, mepc" : "=r" (ff_pg4_fault[2]));
    __asm__ volatile ("csrr %0, mtval" : "=r" (ff_pg4_fault[3]));
    __asm__ volatile ("fence" ::: "memory");
}
#include "pg4_power.h"
#endif
#ifdef FF_REFERENCE_3V3
volatile uint32_t ff_usb_idle_allowed = 0;
#endif
void ff_request_factory(void) {
    if (!factory_pending) {
        factory_at = ticks + 50;
        factory_pending = 1;
    }
}
static GPIO_TypeDef *const ports[] = {GPIOB, GPIOB, GPIOA, GPIOA, GPIOA,
#ifdef FF_PG4
                                    GPIOA,
#else
                                    GPIOB,
#endif
                                    GPIOB, GPIOA
#ifdef FF_REFERENCE_3V3
                                    , GPIOB
#endif
};
static const uint16_t pins[] = {1u << 3, 1u << 0,
#ifdef FF_PG4
                                1u << 5, 1u << 3, 1u << 1, 1u << 0,
#else
                                1u << 6, 1u << 3, 1u << 2, 1u << 1,
#endif
                                1u << 11, 1u << 4
#ifdef FF_REFERENCE_3V3
                                , 1u << 12
#endif
};
#define FF_PIN_COUNT (sizeof(pins) / sizeof(pins[0]))
uint32_t ff_now(void) { return ticks; }
const uint8_t *ff_flash_ptr(uint32_t p) { return (const uint8_t *)(uintptr_t)p; }
void SysTick_Handler(void) __attribute__((interrupt("WCH-Interrupt-fast")));
void SysTick_Handler(void) {
    SysTick->SR = 0;
    ticks++;
}
void PVD_IRQHandler(void) __attribute__((interrupt("WCH-Interrupt-fast")));
void PVD_IRQHandler(void) {
    EXTI_ClearITPendingBit(EXTI_Line26);
    power_changed = 1;
}
void AWU_IRQHandler(void) __attribute__((interrupt("WCH-Interrupt-fast")));
void AWU_IRQHandler(void) {
    EXTI_ClearITPendingBit(EXTI_Line27);
    awu_woke = 1;
}
void EXTI7_0_IRQHandler(void) __attribute__((interrupt("WCH-Interrupt-fast")));
void EXTI7_0_IRQHandler(void) {
    uint32_t pending = EXTI->INTFR & 255u;
    EXTI_ClearITPendingBit(pending);
#ifdef FF_PG4
    if (pending & EXTI_Line6) { pg4_power_select(); power_changed = 1; }
    pending &= ~EXTI_Line6;
#endif
    if (pending) app_wake_pending = 1;
}
void HardFault_Handler(void) __attribute__((interrupt("WCH-Interrupt-fast")));
void HardFault_Handler(void) {
#ifdef FF_PG4
    pg4_capture_fault(0x48465254);
#endif
    NVIC_SystemReset();
    while (1) {
    }
}
void NMI_Handler(void) __attribute__((interrupt("WCH-Interrupt-fast")));
void NMI_Handler(void) {
#ifdef FF_PG4
    pg4_capture_fault(0x4e4d4921);
#endif
    NVIC_SystemReset();
    while (1) {
    }
}
static void tick_init(void) {
    SysTick->CTLR = 0;
    SysTick->SR = 0;
    SysTick->CNT = 0;
    SysTick->CMP = SystemCoreClock / 1000 - 1;
    SysTick->CTLR = 15;
    NVIC_EnableIRQ(SysTicK_IRQn);
}
int ff_usb_power(void) {
#ifdef FF_PG4
    return !!(GPIOA->INDR & GPIO_Pin_6);
#elif defined(FF_REFERENCE_3V3)
    // USB-powered bench board: regulated VDD cannot distinguish VBUS from a 3V cell.
    return 1;
#else
    return !(PWR->CSR & PWR_FLAG_PVDO);
#endif
}
static void pin_mode(uint32_t p, uint32_t mode) {
    if (p >= FF_PIN_COUNT)
        return;
    GPIO_InitTypeDef g = {0};
    g.GPIO_Pin = pins[p];
    g.GPIO_Speed = GPIO_Speed_50MHz;
    g.GPIO_Mode = mode == 1   ? GPIO_Mode_Out_PP
                  : mode == 2 ? GPIO_Mode_IPU
                  : mode == 3 ? GPIO_Mode_IPD
                              : GPIO_Mode_IN_FLOATING;
    GPIO_Init(ports[p], &g);
}
static void pin_write(uint32_t p, uint32_t v) {
    if (p < FF_PIN_COUNT) {
        if (v)
            ports[p]->BSHR = pins[p];
        else
            ports[p]->BCR = pins[p];
    }
}
static int32_t pin_read(uint32_t p) { return p < FF_PIN_COUNT ? !!(ports[p]->INDR & pins[p]) : -1; }
static void wake_on_pin(uint32_t p, uint32_t edge) {
    if (p >= 6 || edge > 3)
        return;
    unsigned line = 0;
    while (!(pins[p] & (1u << line)))
        line++;
    GPIO_EXTILineConfig(ports[p] == GPIOA ? GPIO_PortSourceGPIOA : GPIO_PortSourceGPIOB, line);
    EXTI_InitTypeDef e = {0};
    e.EXTI_Line = 1u << line;
    e.EXTI_Mode = EXTI_Mode_Interrupt;
    e.EXTI_Trigger = edge == 1   ? EXTI_Trigger_Rising_Falling
                     : edge == 2 ? EXTI_Trigger_Falling
                                 : EXTI_Trigger_Rising;
    e.EXTI_LineCmd = edge ? ENABLE : DISABLE;
    EXTI_Init(&e);
    NVIC_EnableIRQ(EXTI7_0_IRQn);
}
#include "ws2816.h"
#ifndef FF_REFERENCE_3V3
// Run the fixed instruction sequence from SRAM, avoiding flash wait-state jitter.
// At 48 MHz the intended widths are ~0.25/0.67 us and period ~1.3 us.
// Physical waveform/current measurements remain a bench validation item.
static __attribute__((section(".ramfunc"), noinline)) void
ws2816_send(GPIO_TypeDef *port, uint32_t pin, const uint8_t frame[8]) {
    uint32_t early_clear[64];
    for (unsigned bit = 0; bit < 64; ++bit)
        early_clear[bit] = frame[bit / 8] & (0x80u >> (bit % 8)) ? 0 : pin;
    // Enforce the >280 us reset low even if an app updates the same LED twice.
    port->BCR = pin;
    uint32_t latch = 1024;
    __asm__ volatile("1:\n .rept 12\n nop\n .endr\n addi %0,%0,-1\n bnez %0,1b"
                     : "+r"(latch) :: "memory");
    const uint32_t *cursor = early_clear, *end = early_clear + 64;
    uint32_t irq = __get_MSTATUS();
    __disable_irq();
    __asm__ volatile(
        ".option push\n .option norvc\n"
        "1:\n lw t0,0(%0)\n sw %2,0(%3)\n"
        ".rept 10\n nop\n .endr\n sw t0,0(%4)\n"
        ".rept 18\n nop\n .endr\n sw %2,0(%4)\n"
        "addi %0,%0,4\n .rept 22\n nop\n .endr\n bne %0,%1,1b\n"
        ".option pop\n"
        : "+&r"(cursor)
        : "r"(end), "r"(pin), "r"(&port->BSHR), "r"(&port->BCR)
        : "t0", "memory");
    __set_MSTATUS(irq);
}
#endif
static void rgb(uint32_t led, uint32_t r, uint32_t g, uint32_t b) {
#ifdef FF_REFERENCE_3V3
    // Do not drive unverified FireFLY LED pins on a different board.
    (void)led; (void)r; (void)g; (void)b;
    return;
#else
    if (led > 1)
        return;
    uint32_t p = 6 + led;
    pin_mode(p, 1);
    uint8_t frame[8];
    ws2816_frame(frame, r, g, b);
    ws2816_send(ports[p], pins[p], frame);
#ifdef FF_PG4
    uint32_t *trace = ff_pg4_led + 5 * led;
    trace[0]++; trace[1] = ticks;
    trace[2] = r & 255; trace[3] = g & 255; trace[4] = b & 255;
#endif
#endif
}
void ff_app_pause(void) {
    app_running = 0;
    app_ready = 0;
    rgb(0, 0, 0, 0);
    rgb(1, 0, 0, 0);
}
// All FPEC busy/program-buffer operations execute from SRAM, including buffer loads.
// No SDK/helper call or instruction fetch from the flash bank is allowed in this interval.
static __attribute__((always_inline)) inline int flash_wait_ram(void) {
    uint32_t timeout = 2000000;
    while ((FLASH->STATR & 1u) && --timeout) {}
    return timeout != 0;
}
static __attribute__((section(".ramfunc"), noinline)) int flash_program_ram(uint32_t physical,
                                                                         const uint32_t *page) {
    int ok = 0;
    FLASH->KEYR = 0x45670123; FLASH->KEYR = 0xCDEF89AB;
    FLASH->MODEKEYR = 0x45670123; FLASH->MODEKEYR = 0xCDEF89AB;
    FLASH->CTLR &= ~(0x20u | 2u | 4u | 0x10000u | 0x20000u);
    FLASH->CTLR |= 0x20000u;
    FLASH->ADDR = physical;
    FLASH->CTLR |= 0x40u;
    if (!flash_wait_ram()) goto done;
    FLASH->CTLR &= ~0x20000u;
    FLASH->CTLR |= 0x10000u;
    FLASH->CTLR |= 0x80000u;
    if (!flash_wait_ram()) goto done;
    for (unsigned i=0;i<64;i++) {
        *(volatile uint32_t *)(physical+i*4) = page[i];
        FLASH->CTLR |= 0x40000u;
        if (!flash_wait_ram()) goto done;
    }
    FLASH->ADDR = physical;
    FLASH->CTLR |= 0x40u;
    if (!flash_wait_ram()) goto done;
    ok = !(FLASH->STATR & 0x10u);
done:
    FLASH->CTLR &= ~(0x10000u | 0x20000u);
    FLASH->CTLR |= 0x8080u;
    return ok;
}
int ff_flash_page(uint32_t address, const uint8_t page[256]) {
    if (address < FF_APP_BASE || address > FF_META_BASE || (address & 255) || !ff_usb_power() ||
        in_app)
        return 0;
    uint32_t irq = __get_MSTATUS();
    __disable_irq();
    // Execution/read aliases start at zero, but FPEC programming uses FLASH_BASE.
    uint32_t physical = FLASH_BASE + address;
    __asm__ volatile("fence.i" ::: "memory");
    int programmed = flash_program_ram(physical, (const uint32_t *)page);
    __asm__ volatile("fence.i" ::: "memory");
    __set_MSTATUS(irq);
    IWDG_ReloadCounter();
    if (!programmed) return 0;
    for (unsigned i = 0; i < 256; i++)
        if (ff_flash_ptr(address)[i] != page[i])
            return 0;
    return 1;
}
static void sleep_request(uint32_t ms) {
    sleeping_forever = ms == ~0u;
    sleep_until = ticks + (ms > 0x7FFFFFFFu ? 0 : ms);
}
static uint32_t usb_connected(void) { return usb_on && tud_mounted(); }
static int32_t serial_read(void) {
    return usb_on && tud_cdc_available() ? tud_cdc_read_char() : -1;
}
static uint32_t serial_write(const uint8_t *p, uint32_t n) {
    // Only application RAM or its code/rodata may be passed through the ABI.
    uintptr_t a = (uintptr_t)p;
    int ram = a >= 0x20002000u && a <= FF_APP_RAM_END && n <= FF_APP_RAM_END - a;
    int flash = a >= FF_APP_BASE && a <= FF_APP_LIMIT && n <= FF_APP_LIMIT - a;
    if ((!ram && !flash) || !usb_on || !tud_cdc_connected())
        return 0;
    return tud_cdc_write(p, n);
}
static void service_request(void) {
} // Flash/USB tasks run only after loop returns, never on app's stack frame.
__attribute__((section(".ff_api"), used)) const ff_abi ff_api = {
    0x31494241,      1,          sizeof(ff_abi), ff_now,        pin_mode,    pin_write,
    pin_read,        rgb,        sleep_request,  usb_connected, serial_read, serial_write,
    service_request, wake_on_pin};
static void app_start(void) {
    if (!ff_app_valid() || recover_only)
        return;
    const ff_app_header *h = (const ff_app_header *)FF_APP_BASE;
    ff_copy((void *)(uintptr_t)h->data_dst, ff_flash_ptr(h->data_src), h->data_size);
    ff_zero((void *)(uintptr_t)h->bss_dst, h->bss_size);
    sleeping_forever = 0;
    sleep_until = ticks;
    app_ready = 1;
    app_running = 1;
    in_app = 1;
    app_cookie = 0x41505031;
    for (uint32_t p = h->init_start; p < h->init_end; p += 4)
        (*(void (**)(void))(uintptr_t)p)();
    ((void (*)(void))(uintptr_t)h->setup)();
    in_app = 0;
    app_cookie = 0;
}
static void usb_start(void) {
    ff_disk_reboot_reset();
    RCC_AHBPeriphClockCmd(RCC_AHBPeriph_USBFS, ENABLE);
    GPIO_InitTypeDef g = {0};
    g.GPIO_Pin = GPIO_Pin_16;
    g.GPIO_Mode = GPIO_Mode_IN_FLOATING;
    GPIO_Init(GPIOC, &g);
    g.GPIO_Pin = GPIO_Pin_17;
    g.GPIO_Mode = GPIO_Mode_IPU;
    GPIO_Init(GPIOC, &g);
#if defined(FF_REFERENCE_3V3) || defined(FF_PG4)
    AFIO->CTLR = (AFIO->CTLR & ~0x4FUL) | 0xCCUL;
#else
    AFIO->CTLR = (AFIO->CTLR & ~0x4FUL) | 0x88UL; // ordered unregulated VSYS revision, 5V PHY
#endif
    tusb_rhport_init_t init = {TUSB_ROLE_DEVICE, TUSB_SPEED_FULL};
    usb_on = tusb_init(0, &init);
}
static void usb_stop(void) {
    if (usb_on) {
        tud_disconnect();
        tud_deinit(0);
    }
    NVIC_DisableIRQ(USBFS_IRQn);
    NVIC_DisableIRQ(USBFSWakeUp_IRQn);
    USBFSD->INT_EN = 0;
    USBFSD->BASE_CTRL = 0;
    AFIO->CTLR &= ~0x8FUL;
    RCC_AHBPeriphClockCmd(RCC_AHBPeriph_USBFS, DISABLE);
    usb_on = 0;
}
static void power_init(void) {
#ifdef FF_REFERENCE_3V3
    RCC_APB2PeriphClockCmd(RCC_APB2Periph_AFIO | RCC_APB2Periph_GPIOB | RCC_APB2Periph_GPIOC, ENABLE);
    return;
#else
    RCC_APB2PeriphClockCmd(RCC_APB2Periph_AFIO | RCC_APB2Periph_GPIOA | RCC_APB2Periph_GPIOB |
                               RCC_APB2Periph_GPIOC,
                           ENABLE);
    RCC_APB1PeriphClockCmd(RCC_APB1Periph_PWR, ENABLE);
    // High-impedance analog mode for unclaimed pads; retain debug PC18/19.
    GPIO_InitTypeDef g = {0};
    g.GPIO_Mode = GPIO_Mode_AIN;
    g.GPIO_Pin = 0xFF;
    GPIO_Init(GPIOA, &g);
    g.GPIO_Pin = 0x180B;
    GPIO_Init(GPIOB, &g);
    g.GPIO_Pin = GPIO_Pin_14 | GPIO_Pin_15 | GPIO_Pin_16 | GPIO_Pin_17;
    GPIO_Init(GPIOC, &g);
    EXTI_InitTypeDef e = {0};
#ifdef FF_PG4
    // Preload inactive levels before enabling the gate outputs.
    GPIOB->BSHR = GPIO_Pin_12;
    GPIOA->BSHR = GPIO_Pin_2;
    g.GPIO_Mode = GPIO_Mode_Out_PP;
    g.GPIO_Speed = GPIO_Speed_50MHz;
    g.GPIO_Pin = GPIO_Pin_12; GPIO_Init(GPIOB, &g);
    g.GPIO_Pin = GPIO_Pin_2; GPIO_Init(GPIOA, &g);
    g.GPIO_Mode = GPIO_Mode_IN_FLOATING;
    g.GPIO_Pin = GPIO_Pin_6; GPIO_Init(GPIOA, &g);
    pg4_power_select();
    GPIO_EXTILineConfig(GPIO_PortSourceGPIOA, GPIO_PinSource6);
    e.EXTI_Line = EXTI_Line6;
#else
    PWR_PVDLevelConfig(PWR_PVDLevel_4V0);
    e.EXTI_Line = EXTI_Line26;
#endif
    e.EXTI_Mode = EXTI_Mode_Interrupt;
    e.EXTI_Trigger = EXTI_Trigger_Rising_Falling;
    e.EXTI_LineCmd = ENABLE;
    EXTI_Init(&e);
#ifdef FF_PG4
    NVIC_SetPriority(EXTI7_0_IRQn, 0);
    NVIC_EnableIRQ(EXTI7_0_IRQn);
#else
    NVIC_EnableIRQ(PVD_IRQn);
#endif
    e.EXTI_Line = EXTI_Line27;
    e.EXTI_Trigger = EXTI_Trigger_Falling;
    EXTI_Init(&e);
    NVIC_EnableIRQ(AWU_IRQn);
#endif
}
static void battery_stop(uint32_t requested) {
    // Short bounded STOP slices keep the watchdog active; PVD wakes immediately on USB insertion.
    if (!requested)
        return;
    uint32_t slice = requested > 250 ? 250 : requested;
    if (slice < 6) {
        __WFI();
        return;
    }
    AWU_SetPrescaler(AWU_Prescaler_256);
    uint32_t window = (slice * 46875u) / (256u * 1000u);
    if (!window)
        window = 1;
    AWU_SetWindowValue(window);
    awu_woke = 0;
    AutoWakeUpCmd(ENABLE);
    SysTick->CTLR = 0;
    IWDG_ReloadCounter();
    __disable_irq();
    // Recheck after masking interrupts to avoid sleeping past a just-arrived USB edge.
    if (!ff_usb_power() && !power_changed && !app_wake_pending)
        PWR_EnterSTOPMode(PWR_STOPEntry_WFI);
    SystemInit();
    SystemCoreClockUpdate();
    AutoWakeUpCmd(DISABLE);
    __enable_irq();
    if (awu_woke)
        ticks += (window * 256u * 1000u) / 46875u; // coarse low-power time, oscillator-dependent
    tick_init();
}
int main(void) {
#ifdef FF_PG4
    ff_pg4_reset_flags = RCC->RSTSCKR;
    if ((ff_pg4_reset_flags & RCC_PORRSTF) ||
        (ff_pg4_fault[0] != 0x48465254 && ff_pg4_fault[0] != 0x4e4d4921))
        for (unsigned i = 0; i < 4; ++i) ff_pg4_fault[i] = 0;
#endif
    SystemCoreClockUpdate();
    power_init();
    tick_init();
    // A hung application resets into recovery; the next full UF2 upload re-enables applications.
    recover_only = !!(RCC->RSTSCKR & RCC_IWDGRSTF) ||
                   (app_cookie == 0x41505031 && !(RCC->RSTSCKR & RCC_PORRSTF));
    app_cookie = 0;
    RCC_ClearFlag();
    IWDG_WriteAccessCmd(IWDG_WriteAccess_Enable);
    IWDG_SetPrescaler(IWDG_Prescaler_256);
    IWDG_SetReload(0xFFF);
    IWDG_ReloadCounter();
    IWDG_Enable();
    ff_update_reset();
    if (ff_usb_power())
        usb_start();
    app_start();
    while (1) {
        IWDG_ReloadCounter();
        if (app_wake_pending) {
            app_wake_pending = 0;
            sleeping_forever = 0;
            sleep_until = ticks;
        }
        if (power_changed || !!ff_usb_power() != usb_on) {
            power_changed = 0;
            if (ff_usb_power()) {
                if (!usb_on) {
                    ff_update_reset();
                    usb_start();
                }
                sleeping_forever = 0;
                sleep_until = ticks;
            } else {
                usb_stop();
                ff_update_abort();
                rgb(0, 0, 0, 0);
                rgb(1, 0, 0, 0);
            }
        }
        if (usb_on) {
            tud_task();
            if (tud_cdc_connected())
                tud_cdc_write_flush();
        }
        if (factory_pending && (int32_t)(ticks - factory_at) >= 0) {
            // The host must observe a real disconnect before ROM uses the same USB port.
            // Resetting immediately can leave its old CDC/MSC drivers bound to the ROM ISP.
            tud_disconnect();
            uint32_t disconnected_at = ticks;
            while ((uint32_t)(ticks - disconnected_at) < 25) {}
            usb_stop();
            SystemReset_StartMode(Start_Mode_BOOT);
            NVIC_SystemReset();
        }
        ff_update_poll(ticks);
        // Re-enumerate a clean virtual disk and start the committed application.
        // With USB attached, wait for successful WRITE10 completion and host quiet.
        if (!factory_pending && (ff_disk_reboot_due(ticks) ||
            (!usb_on && ff_up.state == FF_COMPLETE && (uint32_t)(ticks - ff_up.last_ms) > 750))) {
            tud_disconnect();
            uint32_t disconnected_at = ticks;
            while ((uint32_t)(ticks - disconnected_at) < 25) {}
            usb_stop();
            app_cookie = 0;
            SystemReset_StartMode(Start_Mode_USER);
            NVIC_SystemReset();
        }
        if (app_running && !sleeping_forever && (int32_t)(ticks - sleep_until) >= 0 &&
            !(usb_on && tud_suspended())) {
            in_app = 1;
            app_cookie = 0x41505031;
            ((void (*)(void))(uintptr_t)((const ff_app_header *)FF_APP_BASE)->loop)();
            in_app = 0;
            app_cookie = 0;
        }
        if (!usb_on) {
            uint32_t wait = sleeping_forever || !app_running
                                ? 250
                                : ((int32_t)(sleep_until - ticks) > 0 ? sleep_until - ticks : 0);
            battery_stop(wait);
        }
#ifdef FF_REFERENCE_3V3
        // Bench A/B control only: native tests show WFI corrupts USB DMA words.
        else if (ff_usb_idle_allowed)
            __WFI();
#endif
        // Service USB continuously while attached. Battery operation still uses STOP above.
    }
}
void tud_mount_cb(void) {
    sleeping_forever = 0;
    sleep_until = ticks;
}
void tud_suspend_cb(bool remote_wakeup_en) {
    (void)remote_wakeup_en;
    rgb(0, 0, 0, 0);
    rgb(1, 0, 0, 0);
}
void tud_resume_cb(void) {
    sleeping_forever = 0;
    sleep_until = ticks;
}
void tud_cdc_line_state_cb(uint8_t instance, bool dtr, bool rts) {
    (void)rts;
    if (instance != 0) return;
    cdc_line_coding_t coding;
    tud_cdc_n_get_line_coding(instance, &coding);
    if (!dtr && coding.bit_rate == 1200) {
        ff_request_factory();
    }
}
