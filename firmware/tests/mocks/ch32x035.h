// Test-only WCH register layout, reproduced from its CH32X035 SDK header.
#pragma once
#include <stdint.h>
#define __IO volatile
typedef struct
{
    __IO uint8_t  BASE_CTRL;
    __IO uint8_t  UDEV_CTRL;
    __IO uint8_t  INT_EN;
    __IO uint8_t  DEV_ADDR;
    uint8_t       RESERVED0;
    __IO uint8_t  MIS_ST;
    __IO uint8_t  INT_FG;
    __IO uint8_t  INT_ST;
    __IO uint32_t RX_LEN;
    __IO uint8_t  UEP4_1_MOD;
    __IO uint8_t  UEP2_3_MOD;
    __IO uint8_t  UEP567_MOD;
    uint8_t       RESERVED1;
    __IO uint32_t UEP0_DMA;
    __IO uint32_t UEP1_DMA;
    __IO uint32_t UEP2_DMA;
    __IO uint32_t UEP3_DMA;
    union{
        __IO uint32_t  UEP0_CTRL;
        struct{
            __IO uint16_t  UEP0_TX_LEN;
            __IO uint16_t  UEP0_CTRL_H;
        };
    };
    union{
        __IO uint32_t  UEP1_CTRL;
        struct{
            __IO uint16_t  UEP1_TX_LEN;
            __IO uint16_t  UEP1_CTRL_H;
        };
    };
    union{
        __IO uint32_t  UEP2_CTRL;
        struct{
            __IO uint16_t  UEP2_TX_LEN;
            __IO uint16_t  UEP2_CTRL_H;
        };
    };
    union{
        __IO uint32_t  UEP3_CTRL;
        struct{
            __IO uint16_t  UEP3_TX_LEN;
            __IO uint16_t  UEP3_CTRL_H;
        };
    };
    union{
        __IO uint32_t  UEP4_CTRL;
        struct{
            __IO uint16_t  UEP4_TX_LEN;
            __IO uint16_t  UEP4_CTRL_H;
        };
    };
    uint32_t      RESERVED2;
    uint32_t      RESERVED3;
    uint32_t      RESERVED4;
    uint32_t      RESERVED5;
    uint32_t      RESERVED6;
    uint32_t      RESERVED7;
    uint32_t      RESERVED8;
    uint32_t      RESERVED9;
    __IO uint32_t UEP5_DMA;
    __IO uint32_t UEP6_DMA;
    __IO uint32_t UEP7_DMA;
    uint32_t      RESERVED10;
    union{
        __IO uint32_t  UEP5_CTRL;
        struct{
            __IO uint16_t  UEP5_TX_LEN;
            __IO uint16_t  UEP5_CTRL_H;
        };
    };
    union{
        __IO uint32_t  UEP6_CTRL;
        struct{
            __IO uint16_t  UEP6_TX_LEN;
            __IO uint16_t  UEP6_CTRL_H;
        };
    };
    union{
        __IO uint32_t  UEP7_CTRL;
        struct{
            __IO uint16_t  UEP7_TX_LEN;
            __IO uint16_t  UEP7_CTRL_H;
        };
    };
    __IO uint32_t UEPX_MOD;
} USBFSD_TypeDef;
extern USBFSD_TypeDef usb_mock;
#define USBFSD (&usb_mock)
#define USBFS_IRQn 45
static inline void NVIC_EnableIRQ(int irq) {(void)irq;}
static inline void NVIC_DisableIRQ(int irq) {(void)irq;}
