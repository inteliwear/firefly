// SPDX-License-Identifier: MIT
#pragma once
static void pg4_power_select(void) {
    // PG.4: both P-channel gates HIGH = off. Never enable both paths together.
    GPIOB->BSHR = GPIO_Pin_12;
    GPIOA->BSHR = GPIO_Pin_2;
    for (volatile unsigned i = 0; i < 16; ++i) __asm__ volatile ("nop");
    if (GPIOA->INDR & GPIO_Pin_6) GPIOB->BCR = GPIO_Pin_12;
    else GPIOA->BCR = GPIO_Pin_2;
}
